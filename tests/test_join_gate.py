"""GAP-2 join gate tests: pure filters, spike pause, members-listener
application (hold/kick + mod-log), onboarding welcome suppression, and
the /joingate command settings cycle.

Contract pins:
- a disabled gate (or no settings row) allows every join untouched;
- each filter blocks on its own (age / default avatar / name pattern);
- a join spike pauses later joins and is logged once;
- every rejection writes a mod-log (admin event) record;
- hold records a reviewable hold row, kick calls member.kick;
- settings read failures fail OPEN (normal join proceeds);
- held/kicked members never receive the welcome.
"""

import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import Events.members as members_mod
from core.join_gate import (
    JoinGateSettings,
    JoinSpikeTracker,
    evaluate_join_gate,
    validate_name_pattern,
)
from Events.members import Members
from Events.onboarding import OnboardingEvents

GUILD_ID = 555001
BOT_USER_ID = 999


def _settings(**kw):
    base = dict(guild_id=str(GUILD_ID), enabled=True)
    base.update(kw)
    return JoinGateSettings(**base)


def _evaluate(settings, **kw):
    facts = dict(account_age_days=365.0, has_default_avatar=False, name_texts=["regularuser"])
    facts.update(kw)
    return evaluate_join_gate(settings, now=1000.0, **facts)


class PureFilterTest(unittest.TestCase):
    def test_disabled_gate_allows_everything(self):
        settings = _settings(enabled=False, min_account_age_days=30, block_default_avatar=True)
        decision = _evaluate(settings, account_age_days=0.0, has_default_avatar=True, name_texts=["discord.gg/x"])
        self.assertFalse(decision.blocked)

    def test_account_age_below_threshold_blocks(self):
        decision = _evaluate(_settings(min_account_age_days=30), account_age_days=2.0)
        self.assertTrue(decision.blocked)
        self.assertIn("account_age", decision.reasons)

    def test_account_age_at_threshold_allows(self):
        decision = _evaluate(_settings(min_account_age_days=30), account_age_days=30.0)
        self.assertFalse(decision.blocked)

    def test_unknown_age_skips_age_filter(self):
        decision = _evaluate(_settings(min_account_age_days=30), account_age_days=None)
        self.assertFalse(decision.blocked)

    def test_default_avatar_filter(self):
        settings = _settings(block_default_avatar=True)
        self.assertTrue(_evaluate(settings, has_default_avatar=True).blocked)
        self.assertFalse(_evaluate(settings, has_default_avatar=False).blocked)
        # Unknown avatar fact never blocks.
        self.assertFalse(_evaluate(settings, has_default_avatar=None).blocked)

    def test_custom_name_pattern_blocks(self):
        settings = _settings(name_patterns=[r"^raidbot\d+$"])
        decision = _evaluate(settings, name_texts=["raidbot42"])
        self.assertIn("name_pattern", decision.reasons)

    def test_builtin_advertising_pattern_blocks(self):
        decision = _evaluate(_settings(), name_texts=["join my server discord.gg/abc"])
        self.assertIn("name_pattern", decision.reasons)
        decision = _evaluate(_settings(), name_texts=["FREE NITRO here"])
        self.assertIn("name_pattern", decision.reasons)

    def test_invalid_stored_pattern_is_ignored_not_blocking(self):
        settings = _settings(name_patterns=["([unclosed"])
        self.assertFalse(_evaluate(settings, name_texts=["anything"]).blocked)

    def test_normal_join_unaffected(self):
        settings = _settings(
            min_account_age_days=7, block_default_avatar=True,
            name_patterns=[r"spam"], spike_enabled=True, spike_threshold=5,
        )
        self.assertFalse(_evaluate(settings).blocked)

    def test_spike_triggers_at_threshold(self):
        settings = _settings(spike_enabled=True, spike_threshold=3, spike_window_seconds=60)
        decision = _evaluate(settings, recent_joins=[990.0, 995.0, 1000.0])
        self.assertTrue(decision.blocked)
        self.assertTrue(decision.spike_triggered)
        below = _evaluate(settings, recent_joins=[990.0, 1000.0])
        self.assertFalse(below.spike_triggered)
        stale = _evaluate(settings, recent_joins=[100.0, 200.0, 1000.0])
        self.assertFalse(stale.spike_triggered)

    def test_active_pause_blocks_clean_member_and_expired_pause_allows(self):
        paused = _settings(spike_enabled=True, paused_until_epoch=2000.0)
        decision = _evaluate(paused)
        self.assertTrue(decision.blocked)
        self.assertIn("join_spike", decision.reasons)
        self.assertFalse(decision.spike_triggered)
        expired = _settings(spike_enabled=True, paused_until_epoch=500.0)
        self.assertFalse(_evaluate(expired).blocked)

    def test_validate_name_pattern_codes(self):
        self.assertEqual(validate_name_pattern("  "), "empty")
        self.assertEqual(validate_name_pattern("([bad"), "invalid_regex")
        self.assertEqual(validate_name_pattern("x" * 201), "too_long")
        self.assertIsNone(validate_name_pattern(r"^bot\d+$"))

    def test_from_row_defaults_and_clamps(self):
        empty = JoinGateSettings.from_row(None)
        self.assertFalse(empty.enabled)
        self.assertEqual(empty.action, "hold")
        row = {
            "guild_id": "7", "enabled": 1, "min_account_age_days": "14",
            "block_default_avatar": 1, "name_patterns": '["a+", "b+"]',
            "action": "KICK", "spike_enabled": 1, "spike_threshold": 0,
            "paused_until_epoch": 123,
        }
        parsed = JoinGateSettings.from_row(row)
        self.assertTrue(parsed.enabled)
        self.assertEqual(parsed.min_account_age_days, 14)
        self.assertEqual(parsed.name_patterns, ["a+", "b+"])
        self.assertEqual(parsed.action, "kick")
        self.assertEqual(parsed.spike_threshold, 1)  # clamped to >= 1
        bad = JoinGateSettings.from_row({"guild_id": "7", "action": "ban", "name_patterns": "{nope"})
        self.assertEqual(bad.action, "hold")
        self.assertEqual(bad.name_patterns, [])

    def test_tracker_prunes_outside_window(self):
        tracker = JoinSpikeTracker()
        tracker.record("g", 100.0, 60)
        tracker.record("g", 150.0, 60)
        recent = tracker.record("g", 200.0, 60)
        self.assertEqual(recent, [150.0, 200.0])


class FakeGateDB:
    """Async fake exposing exactly the join-gate accessors Members uses."""

    def __init__(self, settings=None, raise_on_read=False):
        self.settings = settings
        self.raise_on_read = raise_on_read
        self.holds = {}
        self.paused_until = []
        self.admin_events = []
        self.fetchone = AsyncMock(return_value=None)   # mod-log channel lookup -> None
        self.fetchall = AsyncMock(return_value=[])     # saved_roles -> none
        self.execute = AsyncMock()

    async def get_join_gate_settings(self, guild_id):
        if self.raise_on_read:
            raise RuntimeError("db down")
        return self.settings

    async def record_join_gate_hold(self, guild_id, user_id, username, reasons, created_at_epoch):
        self.holds[(str(guild_id), str(user_id))] = reasons

    async def set_join_gate_paused_until(self, guild_id, epoch):
        self.paused_until.append((str(guild_id), epoch))
        if self.settings is not None:
            self.settings.paused_until_epoch = float(epoch)

    async def log_admin_event(self, guild_id, admin_id, action_type, target_id, reason=""):
        self.admin_events.append((str(action_type), str(target_id)))

    async def set_join_gate_settings(self, guild_id, settings):
        self.settings = settings

    async def fetch_join_gate_holds(self, guild_id):
        return [
            {"user_id": uid, "reasons": reasons}
            for (gid, uid), reasons in self.holds.items() if gid == str(guild_id)
        ]

    async def fetch_join_gate_hold(self, guild_id, user_id):
        reasons = self.holds.get((str(guild_id), str(user_id)))
        return {"user_id": str(user_id), "reasons": reasons} if reasons else None

    async def delete_join_gate_hold(self, guild_id, user_id):
        self.holds.pop((str(guild_id), str(user_id)), None)


def _member(*, age_days=365.0, default_avatar=False, name="regularuser", guild_id=GUILD_ID, bot=False):
    guild = SimpleNamespace(id=guild_id, get_role=MagicMock(return_value=None))
    return SimpleNamespace(
        id=424242,
        guild=guild,
        bot=bot,
        name=name,
        display_name=name,
        global_name=name,
        mention="<@424242>",
        created_at=datetime.now(timezone.utc) - timedelta(days=age_days),
        avatar=None if default_avatar else object(),
        roles=[],
        kick=AsyncMock(),
        add_roles=AsyncMock(),
        remove_roles=AsyncMock(),
        send=AsyncMock(),
    )


def _cog(db):
    bot = SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_USER_ID))
    return Members(bot), bot


class MembersGateIntegrationTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        members_mod.JOIN_SPIKE_TRACKER = JoinSpikeTracker()

    async def test_young_account_held_logged_and_restore_skipped(self):
        db = FakeGateDB(_settings(min_account_age_days=30))
        cog, _bot = _cog(db)
        member = _member(age_days=1.0)
        await cog.on_member_join(member)
        member.kick.assert_not_awaited()
        self.assertIn((str(GUILD_ID), "424242"), db.holds)
        self.assertIn(("JOIN_GATE_HOLD", "424242"), db.admin_events)
        db.fetchall.assert_not_awaited()  # saved-role restore never ran
        self.assertTrue(getattr(member, "_kumiho_join_gate_blocked"))

    async def test_normal_join_unaffected_and_restore_runs(self):
        db = FakeGateDB(_settings(min_account_age_days=30, block_default_avatar=True))
        cog, _bot = _cog(db)
        member = _member(age_days=400.0)
        await cog.on_member_join(member)
        member.kick.assert_not_awaited()
        self.assertEqual(db.holds, {})
        self.assertEqual(db.admin_events, [])
        db.fetchall.assert_awaited()  # legacy restore path ran

    async def test_kick_action_kicks_and_logs_without_hold(self):
        db = FakeGateDB(_settings(action="kick", block_default_avatar=True))
        cog, _bot = _cog(db)
        member = _member(default_avatar=True)
        await cog.on_member_join(member)
        member.kick.assert_awaited_once()
        self.assertEqual(db.holds, {})
        self.assertIn(("JOIN_GATE_KICK", "424242"), db.admin_events)

    async def test_failed_kick_falls_back_to_hold(self):
        import discord as _discord

        db = FakeGateDB(_settings(action="kick", block_default_avatar=True))
        cog, _bot = _cog(db)
        member = _member(default_avatar=True)
        member.kick = AsyncMock(side_effect=_discord.Forbidden(MagicMock(status=403, reason="Forbidden", headers={}), "no"))
        await cog.on_member_join(member)
        self.assertIn((str(GUILD_ID), "424242"), db.holds)
        self.assertIn(("JOIN_GATE_HOLD", "424242"), db.admin_events)

    async def test_spike_pauses_subsequent_joins_with_one_spike_log(self):
        db = FakeGateDB(_settings(spike_enabled=True, spike_threshold=3, spike_window_seconds=60, spike_pause_seconds=300))
        cog, _bot = _cog(db)
        results = []
        for i in range(4):
            member = _member()
            member.id = 1000 + i
            await cog.on_member_join(member)
            results.append((str(GUILD_ID), str(member.id)) in db.holds)
        # joins 1-2 pass, the threshold join (3rd) triggers the pause and
        # is itself held, the 4th is held by the active pause.
        self.assertEqual(results, [False, False, True, True])
        self.assertEqual(len(db.paused_until), 1)  # persisted exactly once
        self.assertEqual([a for a, _ in db.admin_events].count("JOIN_GATE_SPIKE"), 1)
        self.assertEqual([a for a, _ in db.admin_events].count("JOIN_GATE_HOLD"), 2)

    async def test_settings_read_failure_fails_open(self):
        db = FakeGateDB(raise_on_read=True)
        cog, _bot = _cog(db)
        member = _member(age_days=0.0, default_avatar=True, name="discord.gg/x")
        await cog.on_member_join(member)  # must not raise
        member.kick.assert_not_awaited()
        db.fetchall.assert_awaited()  # legacy path proceeded

    async def test_bot_member_never_gated(self):
        db = FakeGateDB(_settings(min_account_age_days=36500))
        cog, _bot = _cog(db)
        member = _member(age_days=0.0, bot=True)
        await cog.on_member_join(member)
        member.kick.assert_not_awaited()
        self.assertEqual(db.holds, {})

    async def test_disabled_gate_member_passes(self):
        db = FakeGateDB(_settings(enabled=False, min_account_age_days=36500))
        cog, _bot = _cog(db)
        member = _member(age_days=0.0)
        await cog.on_member_join(member)
        self.assertEqual(db.holds, {})
        db.fetchall.assert_awaited()


class WelcomeSuppressionTest(unittest.IsolatedAsyncioTestCase):
    async def test_gate_blocked_member_gets_no_welcome(self):
        db = FakeGateDB(_settings(min_account_age_days=30))
        bot = SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_USER_ID))
        cog = OnboardingEvents(bot)
        member = _member(age_days=1.0)
        await cog.on_member_join(member)
        member.send.assert_not_awaited()

    async def test_flagged_member_gets_no_welcome(self):
        db = FakeGateDB(None)
        bot = SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_USER_ID))
        cog = OnboardingEvents(bot)
        member = _member()
        member._kumiho_join_gate_blocked = True
        await cog.on_member_join(member)
        member.send.assert_not_awaited()


class JoinGateCommandTest(unittest.IsolatedAsyncioTestCase):
    def _ctx(self, cog_bot):
        return SimpleNamespace(
            guild=SimpleNamespace(id=GUILD_ID, name="GateGuild", get_role=MagicMock(return_value=None)),
            author=SimpleNamespace(id=111, mention="<@111>"),
            bot=cog_bot,
            interaction=None,
            defer=AsyncMock(),
            send=AsyncMock(),
        )

    async def test_age_then_enable_then_status_cycle(self):
        from Commands.joingate import JoinGate

        db = FakeGateDB(None)
        bot = SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_USER_ID))
        cog = JoinGate(bot)
        ctx = self._ctx(bot)
        await cog.joingate_age.callback(cog, ctx, 14)
        self.assertEqual(db.settings.min_account_age_days, 14)
        await cog.joingate_enable.callback(cog, ctx)
        self.assertTrue(db.settings.enabled)
        await cog.joingate_avatar.callback(cog, ctx, "enable")
        self.assertTrue(db.settings.block_default_avatar)
        await cog.joingate_action.callback(cog, ctx, "kick")
        self.assertEqual(db.settings.action, "kick")

    async def test_pattern_add_invalid_and_release_cycle(self):
        from Commands.joingate import JoinGate

        db = FakeGateDB(_settings(enabled=True))
        bot = SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_USER_ID))
        cog = JoinGate(bot)
        ctx = self._ctx(bot)
        await cog.joingate_pattern.callback(cog, ctx, "add", r"^raid\d+$")
        self.assertEqual(db.settings.name_patterns, [r"^raid\d+$"])
        await cog.joingate_pattern.callback(cog, ctx, "add", "([bad")
        self.assertEqual(db.settings.name_patterns, [r"^raid\d+$"])  # unchanged
        held = _member()
        db.holds[(str(GUILD_ID), str(held.id))] = "account younger than 30 days"
        await cog.joingate_release.callback(cog, ctx, held)
        self.assertEqual(db.holds, {})
        self.assertIn(("JOIN_GATE_RELEASE", str(held.id)), db.admin_events)


if __name__ == "__main__":
    unittest.main()
