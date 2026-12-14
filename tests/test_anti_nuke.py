"""GAP-B2 anti-nuke panic lock tests.

Contract pins:
- safe defaults (enabled, stop-actions, conservative thresholds);
- a single dangerous action never locks; crossing the per-action
  threshold inside the window locks exactly once;
- the guild owner's own actions are never counted;
- while locked, moderation commands are refused (cog gate);
- unlock is guild-owner-only and restores a stripped Administrator;
- strip mode never touches the bot's top role or any role above it
  (Discord hierarchy safety), falling back to stop-actions;
- lock notifications (mod-log post + owner DM) are best-effort.
"""
import asyncio
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = __file__.rsplit("/tests/", 1)[0].rsplit("\\tests\\", 1)[0]
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

from core.anti_nuke import (  # noqa: E402
    ACTION_BAN,
    ACTION_CHANNEL_DELETE,
    ACTION_KICK,
    ACTION_ROLE,
    MODE_STOP_ACTIONS,
    MODE_STRIP_ADMIN,
    ActionTracker,
    AntiNukeSettings,
    TRACKER,
    apply_panic_lock,
    fetch_anti_nuke_settings,
    is_guild_locked,
    release_panic_lock,
    should_lock,
    validate_thresholds,
)

GUILD_ID = 777001
OWNER_ID = 4242
ACTOR_ID = 3131


def run(coro):
    return asyncio.run(coro)


class FakeDB:
    """Accessor-level fake mirroring the Database anti-nuke methods."""

    def __init__(self, settings=None):
        self.settings = dict(settings or {})  # guild_id -> AntiNukeSettings
        self.admin_events = []
        self.lock_calls = []

    async def get_anti_nuke_settings(self, guild_id):
        return self.settings.get(str(guild_id))

    async def set_anti_nuke_settings(self, guild_id, settings):
        self.settings[str(guild_id)] = settings

    async def set_anti_nuke_lock_state(self, guild_id, locked, locked_by=None,
                                       locked_at_epoch=0, strip_role_id="__UNSET__"):
        self.lock_calls.append((str(guild_id), bool(locked), str(locked_by or ""), locked_at_epoch, strip_role_id))
        row = self.settings.setdefault(str(guild_id), AntiNukeSettings(guild_id=str(guild_id)))
        row.locked = bool(locked)
        row.locked_by = str(locked_by or "")
        row.locked_at_epoch = float(locked_at_epoch or 0)
        if strip_role_id != "__UNSET__":
            row.strip_role_id = str(strip_role_id) if strip_role_id else None

    async def log_admin_event(self, guild_id, admin_id, action_type, target_id, reason):
        self.admin_events.append((str(guild_id), str(admin_id), action_type, str(target_id), reason))

    async def fetchone(self, query, *args):
        if "log_settings" in query:
            return {"mod_channel": "555"}
        return None


class FakeRole:
    def __init__(self, rid, position, administrator=False, is_default=False):
        self.id = rid
        self.position = position
        self.is_default = is_default
        self.permissions = discord.Permissions(administrator=administrator, manage_messages=True)
        self.edit = AsyncMock(side_effect=self._apply_edit)

    async def _apply_edit(self, permissions=None, reason=None):
        self.permissions = permissions

    def __lt__(self, other):
        return self.position < other.position

    def __eq__(self, other):
        return isinstance(other, FakeRole) and self.id == other.id

    def __hash__(self):
        return hash(self.id)


class FakeChannel:
    def __init__(self, cid=555):
        self.id = cid
        self.send = AsyncMock()


def make_guild(roles=(), owner_id=OWNER_ID):
    top = FakeRole(900, 10, administrator=True)
    me = SimpleNamespace(top_role=top, roles=list(roles) + [top])
    owner = SimpleNamespace(id=owner_id, send=AsyncMock())
    channel = FakeChannel()
    guild = SimpleNamespace(
        id=GUILD_ID,
        owner_id=owner_id,
        owner=owner,
        me=me,
        get_channel=lambda cid: channel if int(cid) == channel.id else None,
        get_role=lambda rid: next((r for r in me.roles if r.id == int(rid)), None),
    )
    guild._channel = channel
    guild._top_role = top
    return guild


class PureDecisionTest(unittest.TestCase):
    def test_safe_defaults(self):
        s = AntiNukeSettings()
        self.assertTrue(s.enabled)
        self.assertEqual(s.mode, MODE_STOP_ACTIONS)
        self.assertEqual(s.window_seconds, 60)
        self.assertEqual((s.ban_threshold, s.kick_threshold, s.role_threshold, s.channel_delete_threshold), (5, 5, 10, 3))
        self.assertFalse(s.locked)

    def test_single_action_never_locks_but_threshold_does(self):
        s = AntiNukeSettings(ban_threshold=3)
        self.assertFalse(should_lock(s, ACTION_BAN, 1))
        self.assertFalse(should_lock(s, ACTION_BAN, 2))
        self.assertTrue(should_lock(s, ACTION_BAN, 3))

    def test_disabled_locked_and_zero_threshold_never_lock(self):
        self.assertFalse(should_lock(AntiNukeSettings(enabled=False), ACTION_BAN, 99))
        self.assertFalse(should_lock(AntiNukeSettings(locked=True), ACTION_BAN, 99))
        self.assertFalse(should_lock(AntiNukeSettings(ban_threshold=0), ACTION_BAN, 99))
        self.assertFalse(should_lock(None, ACTION_BAN, 99))
        self.assertFalse(should_lock(AntiNukeSettings(), "unknown", 99))

    def test_per_action_thresholds_are_independent(self):
        s = AntiNukeSettings(kick_threshold=2, ban_threshold=9)
        self.assertTrue(should_lock(s, ACTION_KICK, 2))
        self.assertFalse(should_lock(s, ACTION_BAN, 2))

    def test_from_row_tolerates_gaps_and_bad_mode(self):
        s = AntiNukeSettings.from_row({"guild_id": 1, "lock_mode": "bogus", "enabled": None, "ban_threshold": None})
        self.assertEqual(s.mode, MODE_STOP_ACTIONS)
        self.assertTrue(s.enabled)  # DB default 1 survives a NULL read
        self.assertEqual(s.ban_threshold, 5)
        self.assertEqual(AntiNukeSettings.from_row(None), AntiNukeSettings())


class TrackerTest(unittest.TestCase):
    def test_window_expiry(self):
        t = ActionTracker()
        self.assertEqual(t.record("g", "a", ACTION_BAN, 1000.0, 60), 1)
        self.assertEqual(t.record("g", "a", ACTION_BAN, 1030.0, 60), 2)
        # 61s after the first action: it falls out of the window.
        self.assertEqual(t.record("g", "a", ACTION_BAN, 1061.0, 60), 2)

    def test_actor_and_action_isolation(self):
        t = ActionTracker()
        t.record("g", "a", ACTION_BAN, 1000.0, 60)
        self.assertEqual(t.recent_count("g", "b", ACTION_BAN, 1000.0, 60), 0)
        self.assertEqual(t.recent_count("g", "a", ACTION_KICK, 1000.0, 60), 0)
        t.clear_actor("g", "a")
        self.assertEqual(t.recent_count("g", "a", ACTION_BAN, 1000.0, 60), 0)

    def test_validate_thresholds_ranges(self):
        self.assertIsNone(validate_thresholds(window_seconds=60, ban=5))
        self.assertEqual(validate_thresholds(window_seconds=5), "out_of_range")
        self.assertEqual(validate_thresholds(ban=101), "out_of_range")
        self.assertEqual(validate_thresholds(kick=-1), "out_of_range")


class FetchSettingsTest(unittest.TestCase):
    def test_missing_row_returns_safe_defaults(self):
        s = run(fetch_anti_nuke_settings(FakeDB(), GUILD_ID))
        self.assertTrue(s.enabled)
        self.assertFalse(s.locked)

    def test_fake_db_without_accessor_is_inert(self):
        self.assertIsNone(run(fetch_anti_nuke_settings(object(), GUILD_ID)))
        self.assertIsNone(run(fetch_anti_nuke_settings(None, GUILD_ID)))

    def test_is_guild_locked_fails_open(self):
        self.assertFalse(run(is_guild_locked(FakeDB(), GUILD_ID)))
        locked = AntiNukeSettings(guild_id=str(GUILD_ID), locked=True)
        self.assertTrue(run(is_guild_locked(FakeDB({str(GUILD_ID): locked}), GUILD_ID)))


class ApplyLockTest(unittest.TestCase):
    def test_lock_persists_logs_and_notifies(self):
        db = FakeDB()
        guild = make_guild()
        settings = AntiNukeSettings(guild_id=str(GUILD_ID))
        factory = lambda: discord.Embed(title="locked")  # noqa: E731
        newly = run(apply_panic_lock(db, guild, settings, actor_id=str(ACTOR_ID),
                                     embed_factory=factory, dm_text="panic!", now=2000.0))
        self.assertTrue(newly)
        self.assertTrue(settings.locked)
        self.assertEqual(db.lock_calls[0][1], True)
        self.assertEqual(db.lock_calls[0][2], str(ACTOR_ID))
        guild._channel.send.assert_awaited_once()
        guild.owner.send.assert_awaited_once_with("panic!")
        self.assertIn("ANTI_NUKE_LOCK", [e[2] for e in db.admin_events])
        # Second application is a no-op.
        self.assertFalse(run(apply_panic_lock(db, guild, settings, actor_id=str(ACTOR_ID), now=2001.0)))
        self.assertEqual(len(db.lock_calls), 1)

    def test_strip_mode_strips_editable_role_not_top_role(self):
        db = FakeDB()
        lower_admin = FakeRole(901, 5, administrator=True)
        guild = make_guild(roles=[lower_admin])
        settings = AntiNukeSettings(guild_id=str(GUILD_ID), mode=MODE_STRIP_ADMIN)
        self.assertTrue(run(apply_panic_lock(db, guild, settings, actor_id=str(ACTOR_ID), now=2000.0)))
        lower_admin.edit.assert_awaited_once()
        self.assertFalse(lower_admin.permissions.administrator)
        guild._top_role.edit.assert_not_awaited()
        self.assertEqual(settings.strip_role_id, "901")
        # Unlock restores the permission.
        self.assertTrue(run(release_panic_lock(db, guild, settings, by_id=str(OWNER_ID))))
        self.assertTrue(lower_admin.permissions.administrator)
        self.assertFalse(settings.locked)
        self.assertIsNone(settings.strip_role_id)

    def test_strip_mode_falls_back_when_admin_is_top_role(self):
        db = FakeDB()
        guild = make_guild()  # Administrator only on the bot's top role
        settings = AntiNukeSettings(guild_id=str(GUILD_ID), mode=MODE_STRIP_ADMIN)
        self.assertTrue(run(apply_panic_lock(db, guild, settings, actor_id=str(ACTOR_ID), now=2000.0)))
        guild._top_role.edit.assert_not_awaited()
        self.assertIsNone(settings.strip_role_id)
        self.assertTrue(settings.locked)  # still locked, stop-actions fallback

    def test_notification_failures_never_break_the_lock(self):
        db = FakeDB()
        guild = make_guild()
        guild.owner.send = AsyncMock(side_effect=RuntimeError("dm closed"))
        guild._channel.send = AsyncMock(side_effect=RuntimeError("no perms"))
        settings = AntiNukeSettings(guild_id=str(GUILD_ID))
        newly = run(apply_panic_lock(db, guild, settings, actor_id=str(ACTOR_ID),
                                     embed_factory=lambda: discord.Embed(title="x"), dm_text="x", now=1.0))
        self.assertTrue(newly)
        self.assertTrue(settings.locked)


class ModerationGateTest(unittest.TestCase):
    def _cog(self, db):
        from Commands.administration.moderation import Moderation

        return Moderation(SimpleNamespace(db=db))

    def test_cog_check_refuses_while_locked(self):
        from core.checks import CommandDisabled

        locked = AntiNukeSettings(guild_id=str(GUILD_ID), locked=True)
        cog = self._cog(FakeDB({str(GUILD_ID): locked}))
        ctx = SimpleNamespace(guild=SimpleNamespace(id=GUILD_ID))
        with self.assertRaises(CommandDisabled):
            run(cog.cog_check(ctx))
        interaction = SimpleNamespace(guild=SimpleNamespace(id=GUILD_ID))
        with self.assertRaises(CommandDisabled):
            run(cog.interaction_check(interaction))

    def test_cog_check_allows_when_unlocked_or_db_broken(self):
        cog = self._cog(FakeDB())
        ctx = SimpleNamespace(guild=SimpleNamespace(id=GUILD_ID))
        self.assertTrue(run(cog.cog_check(ctx)))

        class BoomDB:
            async def get_anti_nuke_settings(self, guild_id):
                raise RuntimeError("db down")

        cog = self._cog(BoomDB())
        self.assertTrue(run(cog.cog_check(ctx)))  # fail open

    def test_dm_context_never_gated(self):
        locked = AntiNukeSettings(guild_id=str(GUILD_ID), locked=True)
        cog = self._cog(FakeDB({str(GUILD_ID): locked}))
        self.assertTrue(run(cog.cog_check(SimpleNamespace(guild=None))))


class OwnerOnlyCheckTest(unittest.TestCase):
    def test_only_guild_owner_passes(self):
        from Commands.antinuke import _guild_owner_only
        from core.checks import CommandNotAllowed

        @_guild_owner_only()
        async def dummy(ctx):
            return True

        checks = dummy.__commands_checks__
        self.assertEqual(len(checks), 1)
        predicate = checks[0]
        owner_ctx = SimpleNamespace(guild=SimpleNamespace(owner_id=OWNER_ID), author=SimpleNamespace(id=OWNER_ID))
        admin_ctx = SimpleNamespace(guild=SimpleNamespace(owner_id=OWNER_ID), author=SimpleNamespace(id=ACTOR_ID))
        self.assertTrue(run(predicate(owner_ctx)))
        with self.assertRaises(CommandNotAllowed):
            run(predicate(admin_ctx))


class ListenerTrackingTest(unittest.TestCase):
    def setUp(self):
        TRACKER.clear_actor(GUILD_ID, ACTOR_ID)
        TRACKER.clear_actor(GUILD_ID, OWNER_ID)

    def _entry(self, guild, actor_id, action):
        return SimpleNamespace(
            action=action,
            guild=guild,
            user=SimpleNamespace(id=actor_id, mention=f"<@{actor_id}>"),
            target=SimpleNamespace(id=9999, mention="<@9999>"),
            after=SimpleNamespace(),
            reason=None,
        )

    def _cog_and_bot(self, db, guild):
        from Events.moderation_events import ModerationEvents

        bot = SimpleNamespace(db=db, user=SimpleNamespace(id=111))
        return ModerationEvents(bot), bot

    def test_threshold_breach_locks_and_notifies(self):
        settings = AntiNukeSettings(guild_id=str(GUILD_ID), ban_threshold=2, window_seconds=60)
        db = FakeDB({str(GUILD_ID): settings})
        guild = make_guild()
        cog, _bot = self._cog_and_bot(db, guild)
        entry = self._entry(guild, ACTOR_ID, discord.AuditLogAction.ban)
        run(cog.on_audit_log_entry_create(entry))
        self.assertFalse(settings.locked)
        self.assertEqual(db.lock_calls, [])
        run(cog.on_audit_log_entry_create(entry))
        self.assertTrue(settings.locked)
        self.assertEqual(len(db.lock_calls), 1)
        guild._channel.send.assert_awaited()
        guild.owner.send.assert_awaited()

    def test_owner_actions_never_count(self):
        settings = AntiNukeSettings(guild_id=str(GUILD_ID), ban_threshold=1, window_seconds=60)
        db = FakeDB({str(GUILD_ID): settings})
        guild = make_guild()
        cog, _bot = self._cog_and_bot(db, guild)
        entry = self._entry(guild, OWNER_ID, discord.AuditLogAction.ban)
        for _ in range(3):
            run(cog.on_audit_log_entry_create(entry))
        self.assertFalse(settings.locked)
        self.assertEqual(db.lock_calls, [])

    def test_single_actions_do_not_lock(self):
        settings = AntiNukeSettings(guild_id=str(GUILD_ID), ban_threshold=5, kick_threshold=5,
                                    role_threshold=10, channel_delete_threshold=3)
        db = FakeDB({str(GUILD_ID): settings})
        guild = make_guild()
        cog, _bot = self._cog_and_bot(db, guild)
        run(cog.on_audit_log_entry_create(self._entry(guild, ACTOR_ID, discord.AuditLogAction.ban)))
        run(cog.on_audit_log_entry_create(self._entry(guild, ACTOR_ID, discord.AuditLogAction.kick)))
        run(cog.on_audit_log_entry_create(self._entry(guild, ACTOR_ID, discord.AuditLogAction.member_role_update)))
        self.assertFalse(settings.locked)


class CommandSurfaceTest(unittest.TestCase):
    def test_commands_exist_with_owner_check(self):
        from Commands.antinuke import AntiNuke

        cog = AntiNuke(SimpleNamespace(db=FakeDB()))
        self.assertIsNotNone(cog.panic_lock)
        self.assertIsNotNone(cog.panic_unlock)
        self.assertIsNotNone(cog.antinuke_group)
        leaves = {c.name for c in cog.antinuke_group.commands}
        self.assertEqual(leaves, {"status", "enable", "disable", "mode", "thresholds"})

    def test_database_accessor_roundtrip_shape(self):
        # The real Database accessors build settings via from_row; pin the
        # row->settings mapping the SQL layer feeds into it.
        row = {
            "guild_id": str(GUILD_ID), "enabled": 1, "lock_mode": MODE_STRIP_ADMIN,
            "window_seconds": 120, "ban_threshold": 4, "kick_threshold": 6,
            "role_threshold": 8, "channel_delete_threshold": 2, "locked": 1,
            "locked_at_epoch": 123, "locked_by": "42", "strip_role_id": "901",
        }
        s = AntiNukeSettings.from_row(row)
        self.assertEqual(s.mode, MODE_STRIP_ADMIN)
        self.assertEqual(s.window_seconds, 120)
        self.assertTrue(s.locked)
        self.assertEqual(s.locked_by, "42")
        self.assertEqual(s.strip_role_id, "901")
        self.assertEqual(s.threshold_for(ACTION_CHANNEL_DELETE), 2)
        self.assertEqual(s.threshold_for(ACTION_KICK), 6)
        self.assertEqual(s.threshold_for(ACTION_ROLE), 8)


if __name__ == "__main__":
    unittest.main()
