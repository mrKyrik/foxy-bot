"""GAP-B2 join verification tests (G2 second slice).

Contract pins:
- verification applies only to filter-passing joins; filter-blocked
  members keep the exact hold/kick behavior from GAP-2;
- a pending member gets the gate-channel button message and the
  quarantine role, and welcome/restore stay suppressed;
- only the named member can complete via the persistent button;
  completion grants the verified role, clears pending/hold rows and
  writes a JOIN_GATE_VERIFY admin log;
- the sweep sends exactly one reminder DM and expires overdue
  pendings with a kick + JOIN_GATE_VERIFY_EXPIRE log;
- legacy DBs without the pending accessors fail open;
- /joingate verify and the setup wizard panel persist settings.
"""

import re
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import Events.members as members_mod
from core.join_gate import (
    JoinGateSettings,
    JoinSpikeTracker,
    pending_action_due,
    verification_active,
    verify_deadline_epoch,
)
from Events.members import Members, build_verify_view, handle_verify_click
from Events.members import JoinVerifyButtonItem
from core.i18n_store import invalidate_guild_locale, invalidate_user_locale

GUILD_ID = 555002
BOT_USER_ID = 999
CHANNEL_ID = 777001
VERIFIED_ROLE_ID = 888001
HOLD_ROLE_ID = 888002


def _settings(**kw):
    base = dict(
        guild_id=str(GUILD_ID), enabled=True, verify_enabled=True,
        verify_channel_id=str(CHANNEL_ID), verified_role_id=str(VERIFIED_ROLE_ID),
        verify_hold_seconds=86400, verify_remind_seconds=3600,
    )
    base.update(kw)
    return JoinGateSettings(**base)


class FakeVerifyDB:
    """Async fake exposing the join-gate + pending accessors used."""

    def __init__(self, settings=None):
        self.settings = settings
        self.pendings = {}
        self.holds = {}
        self.admin_events = []
        self.fetchone = AsyncMock(return_value=None)
        self.fetchall = AsyncMock(return_value=[])

    async def get_join_gate_settings(self, guild_id):
        return self.settings

    async def set_join_gate_settings(self, guild_id, settings):
        self.settings = settings

    async def record_join_verify_pending(self, guild_id, user_id, username, channel_id, message_id, created_at_epoch, deadline_epoch):
        key = (str(guild_id), str(user_id))
        reminded = self.pendings.get(key, {}).get("reminded_at_epoch", 0)
        self.pendings[key] = {
            "guild_id": str(guild_id), "user_id": str(user_id), "username": username,
            "channel_id": channel_id, "message_id": message_id,
            "created_at_epoch": created_at_epoch, "deadline_epoch": deadline_epoch,
            "reminded_at_epoch": reminded,
        }

    async def fetch_join_verify_pending(self, guild_id, user_id):
        row = self.pendings.get((str(guild_id), str(user_id)))
        return dict(row) if row else None

    async def delete_join_verify_pending(self, guild_id, user_id):
        self.pendings.pop((str(guild_id), str(user_id)), None)

    async def mark_join_verify_reminded(self, guild_id, user_id, epoch):
        row = self.pendings.get((str(guild_id), str(user_id)))
        if row:
            row["reminded_at_epoch"] = int(epoch)

    async def fetch_all_join_verify_pending(self):
        return [dict(r) for r in self.pendings.values()]

    async def record_join_gate_hold(self, guild_id, user_id, username, reasons, created_at_epoch):
        self.holds[(str(guild_id), str(user_id))] = reasons

    async def delete_join_gate_hold(self, guild_id, user_id):
        self.holds.pop((str(guild_id), str(user_id)), None)

    async def fetch_join_gate_hold(self, guild_id, user_id):
        reasons = self.holds.get((str(guild_id), str(user_id)))
        return {"user_id": str(user_id), "reasons": reasons} if reasons else None

    async def log_admin_event(self, guild_id, admin_id, action_type, target_id, reason=""):
        self.admin_events.append((str(action_type), str(target_id)))


def _role(role_id):
    return SimpleNamespace(id=role_id, mention=f"<@&{role_id}>")


def _member(*, age_days=365.0, user_id=424242, roles=None):
    channel = SimpleNamespace(id=CHANNEL_ID, send=AsyncMock(return_value=SimpleNamespace(id=555)))
    roles_by_id = {VERIFIED_ROLE_ID: _role(VERIFIED_ROLE_ID), HOLD_ROLE_ID: _role(HOLD_ROLE_ID)}
    guild = SimpleNamespace(
        id=GUILD_ID,
        get_channel=MagicMock(return_value=channel),
        fetch_channel=AsyncMock(return_value=channel),
        get_role=MagicMock(side_effect=lambda rid: roles_by_id.get(rid)),
    )
    member = SimpleNamespace(
        id=user_id, guild=guild, bot=False, name="regularuser",
        display_name="regularuser", global_name="regularuser",
        mention=f"<@{user_id}>",
        created_at=datetime.now(timezone.utc) - timedelta(days=age_days),
        avatar=object(), roles=list(roles or []),
        kick=AsyncMock(), add_roles=AsyncMock(), remove_roles=AsyncMock(), send=AsyncMock(),
    )
    member._channel = channel
    return member


def _cog(db, guild=None):
    bot = SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_USER_ID))
    if guild is not None:
        bot.get_guild = lambda gid: guild
    return Members(bot), bot


def _interaction(bot, guild, user):
    return SimpleNamespace(
        guild=guild, user=user, client=bot,
        response=SimpleNamespace(send_message=AsyncMock(), edit_message=AsyncMock()),
    )


class PureVerifyTest(unittest.TestCase):
    def test_from_row_verify_defaults_and_clamps(self):
        empty = JoinGateSettings.from_row(None)
        self.assertFalse(empty.verify_enabled)
        self.assertIsNone(empty.verify_channel_id)
        self.assertEqual(empty.verify_hold_seconds, 86400)
        self.assertEqual(empty.verify_remind_seconds, 3600)
        row = {
            "guild_id": "7", "verify_enabled": 1, "verify_channel_id": "123",
            "verified_role_id": "456", "verify_hold_seconds": 99999999,
            "verify_remind_seconds": -5,
        }
        parsed = JoinGateSettings.from_row(row)
        self.assertTrue(parsed.verify_enabled)
        self.assertEqual(parsed.verify_channel_id, "123")
        self.assertEqual(parsed.verified_role_id, "456")
        self.assertEqual(parsed.verify_hold_seconds, 2592000)
        self.assertEqual(parsed.verify_remind_seconds, 0)

    def test_verification_active_matrix(self):
        self.assertTrue(verification_active(_settings()))
        self.assertFalse(verification_active(_settings(enabled=False)))
        self.assertFalse(verification_active(_settings(verify_enabled=False)))
        self.assertFalse(verification_active(_settings(verify_channel_id=None)))
        self.assertFalse(verification_active(None))

    def test_deadline_zero_never_expires(self):
        self.assertEqual(verify_deadline_epoch(_settings(verify_hold_seconds=0), 1000.0), 0)
        self.assertEqual(verify_deadline_epoch(_settings(verify_hold_seconds=3600), 1000.0), 4600)

    def test_pending_action_due(self):
        base = {"deadline_epoch": 2000, "reminded_at_epoch": 0, "remind_at_epoch": 1500}
        self.assertEqual(pending_action_due(base, 2000.0), "expire")  # expiry wins
        self.assertEqual(pending_action_due(base, 1600.0), "remind")
        self.assertIsNone(pending_action_due(base, 1400.0))
        reminded = dict(base, reminded_at_epoch=1500)
        self.assertIsNone(pending_action_due(reminded, 1600.0))  # exactly once
        never = {"deadline_epoch": 0, "reminded_at_epoch": 0, "remind_at_epoch": None}
        self.assertIsNone(pending_action_due(never, 999999999.0))
        self.assertIsNone(pending_action_due(None, 1000.0))

    def test_build_verify_view_custom_id_and_disabled(self):
        view = build_verify_view(4242, loc="en")
        button = view.children[0]
        self.assertEqual(button.custom_id, "join_verify_4242")
        self.assertFalse(button.disabled)
        self.assertTrue(build_verify_view(4242, loc="en", disabled=True).children[0].disabled)

class DynamicItemTest(unittest.IsolatedAsyncioTestCase):
    def tearDown(self):
        # from_custom_id resolves the locale with db=None below; that
        # failure is negative-cached in i18n_store (user 4242 + guild
        # GUILD_ID, ERROR_TTL) and would shadow later tests that reuse
        # those ids with a real/fake DB. Drop both entries.
        invalidate_user_locale("4242")
        invalidate_guild_locale(GUILD_ID)

    async def test_dynamic_item_from_custom_id(self):
        match = re.match(r"join_verify_(?P<user>[0-9]+)", "join_verify_4242")
        interaction = SimpleNamespace(client=SimpleNamespace(db=None), guild=SimpleNamespace(id=GUILD_ID))
        item = await JoinVerifyButtonItem.from_custom_id(interaction, MagicMock(), match)
        self.assertEqual(item.user_id, "4242")
        self.assertEqual(item.item.custom_id, "join_verify_4242")


class PendingStartTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        members_mod.JOIN_SPIKE_TRACKER = JoinSpikeTracker()

    async def test_filter_passing_member_becomes_pending(self):
        db = FakeVerifyDB(_settings(hold_role_id=str(HOLD_ROLE_ID)))
        cog, _bot = _cog(db)
        member = _member()
        await cog.on_member_join(member)
        key = (str(GUILD_ID), str(member.id))
        self.assertIn(key, db.pendings)
        self.assertEqual(db.pendings[key]["channel_id"], str(CHANNEL_ID))
        member._channel.send.assert_awaited_once()
        view = member._channel.send.await_args.kwargs["view"]
        self.assertEqual(view.children[0].custom_id, f"join_verify_{member.id}")
        member.kick.assert_not_awaited()
        self.assertEqual(db.holds, {})
        db.fetchall.assert_not_awaited()  # restore suppressed while pending
        self.assertTrue(getattr(member, "_kumiho_join_gate_blocked"))
        self.assertIn(("JOIN_GATE_VERIFY_START", str(member.id)), db.admin_events)
        # quarantine role applied while pending
        member.add_roles.assert_awaited_once()
        self.assertEqual(member.add_roles.await_args.args[0].id, HOLD_ROLE_ID)

    async def test_verify_off_join_unaffected(self):
        db = FakeVerifyDB(_settings(verify_enabled=False))
        cog, _bot = _cog(db)
        member = _member()
        await cog.on_member_join(member)
        self.assertEqual(db.pendings, {})
        member._channel.send.assert_not_awaited()
        db.fetchall.assert_awaited()

    async def test_filter_blocked_member_still_held_not_pending(self):
        db = FakeVerifyDB(_settings(min_account_age_days=30))
        cog, _bot = _cog(db)
        member = _member(age_days=1.0)
        await cog.on_member_join(member)
        self.assertIn((str(GUILD_ID), str(member.id)), db.holds)
        self.assertEqual(db.pendings, {})
        member._channel.send.assert_not_awaited()
        self.assertIn(("JOIN_GATE_HOLD", str(member.id)), db.admin_events)

    async def test_unreachable_gate_channel_fails_open(self):
        db = FakeVerifyDB(_settings())
        cog, _bot = _cog(db)
        member = _member()
        member.guild.get_channel = MagicMock(return_value=None)
        member.guild.fetch_channel = AsyncMock(side_effect=RuntimeError("gone"))
        await cog.on_member_join(member)
        self.assertEqual(db.pendings, {})
        member.kick.assert_not_awaited()
        db.fetchall.assert_awaited()  # legacy path proceeded


class VerifyClickTest(unittest.IsolatedAsyncioTestCase):
    async def _pending_setup(self, roles=None):
        db = FakeVerifyDB(_settings(hold_role_id=str(HOLD_ROLE_ID)))
        cog, bot = _cog(db)
        member = _member(roles=roles)
        db.pendings[(str(GUILD_ID), str(member.id))] = {
            "guild_id": str(GUILD_ID), "user_id": str(member.id),
            "created_at_epoch": 1000, "deadline_epoch": 2000, "reminded_at_epoch": 0,
        }
        return db, cog, bot, member

    async def test_owner_click_grants_role_clears_pending_and_logs(self):
        hold_role = _role(HOLD_ROLE_ID)
        db, _cog_, bot, member = await self._pending_setup(roles=[hold_role])
        db.holds[(str(GUILD_ID), str(member.id))] = "awaiting verification"
        interaction = _interaction(bot, member.guild, member)
        await handle_verify_click(bot, interaction, str(member.id))
        member.add_roles.assert_awaited_once()
        self.assertEqual(member.add_roles.await_args.args[0].id, VERIFIED_ROLE_ID)
        member.remove_roles.assert_awaited_once()
        self.assertEqual(member.remove_roles.await_args.args[0].id, HOLD_ROLE_ID)
        self.assertEqual(db.pendings, {})
        self.assertEqual(db.holds, {})
        self.assertIn(("JOIN_GATE_VERIFY", str(member.id)), db.admin_events)
        interaction.response.edit_message.assert_awaited_once()
        view = interaction.response.edit_message.await_args.kwargs["view"]
        self.assertTrue(view.children[0].disabled)

    async def test_other_member_click_is_denied(self):
        db, _cog_, bot, member = await self._pending_setup()
        stranger = _member(user_id=777)
        interaction = _interaction(bot, member.guild, stranger)
        await handle_verify_click(bot, interaction, str(member.id))
        self.assertEqual(len(db.pendings), 1)
        stranger.add_roles.assert_not_awaited()
        interaction.response.send_message.assert_awaited_once()
        self.assertTrue(interaction.response.send_message.await_args.kwargs.get("ephemeral"))
        self.assertEqual(db.admin_events, [])

    async def test_click_without_pending_is_noop_denial(self):
        db = FakeVerifyDB(_settings())
        _cog_, bot = _cog(db)
        member = _member()
        interaction = _interaction(bot, member.guild, member)
        await handle_verify_click(bot, interaction, str(member.id))
        member.add_roles.assert_not_awaited()
        interaction.response.send_message.assert_awaited_once()
        self.assertEqual(db.admin_events, [])


class SweepTest(unittest.IsolatedAsyncioTestCase):
    async def _setup(self, *, created=1000, remind=3600, hold=86400):
        settings = _settings(verify_remind_seconds=remind, verify_hold_seconds=hold)
        db = FakeVerifyDB(settings)
        member = _member()
        guild = member.guild
        guild.get_member = MagicMock(return_value=member)
        cog, _bot = _cog(db, guild=guild)
        deadline = created + hold if hold else 0
        db.pendings[(str(GUILD_ID), str(member.id))] = {
            "guild_id": str(GUILD_ID), "user_id": str(member.id),
            "created_at_epoch": created, "deadline_epoch": deadline, "reminded_at_epoch": 0,
        }
        return db, cog, member

    async def test_reminder_sent_exactly_once(self):
        db, cog, member = await self._setup()
        await cog._sweep_pending_verifications(now=1000 + 3600)
        member.send.assert_awaited_once()
        row = db.pendings[(str(GUILD_ID), str(member.id))]
        self.assertEqual(row["reminded_at_epoch"], 4600)
        await cog._sweep_pending_verifications(now=1000 + 7200)
        member.send.assert_awaited_once()  # still exactly one DM
        member.kick.assert_not_awaited()

    async def test_not_due_yet_is_left_alone(self):
        db, cog, member = await self._setup()
        await cog._sweep_pending_verifications(now=2000.0)
        member.send.assert_not_awaited()
        member.kick.assert_not_awaited()
        self.assertEqual(len(db.pendings), 1)

    async def test_expiry_kicks_clears_and_logs(self):
        db, cog, member = await self._setup(created=1000, hold=1000)
        await cog._sweep_pending_verifications(now=2000.0)
        member.kick.assert_awaited_once()
        self.assertEqual(db.pendings, {})
        self.assertIn(("JOIN_GATE_VERIFY_EXPIRE", str(member.id)), db.admin_events)

    async def test_never_expires_when_hold_zero(self):
        db, cog, member = await self._setup(created=1000, hold=0, remind=3600)
        await cog._sweep_pending_verifications(now=999999999.0)
        member.kick.assert_not_awaited()
        self.assertEqual(len(db.pendings), 1)


class VerifyCommandTest(unittest.IsolatedAsyncioTestCase):
    def _ctx(self, bot):
        return SimpleNamespace(
            guild=SimpleNamespace(id=GUILD_ID, name="GateGuild", get_role=MagicMock(return_value=None)),
            author=SimpleNamespace(id=111, mention="<@111>"),
            bot=bot, interaction=None, defer=AsyncMock(), send=AsyncMock(),
        )

    async def test_verify_command_sets_all_fields(self):
        from Commands.joingate import JoinGate

        db = FakeVerifyDB(_settings(verify_enabled=False, verify_channel_id=None))
        bot = SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_USER_ID))
        cog = JoinGate(bot)
        ctx = self._ctx(bot)
        channel = SimpleNamespace(id=CHANNEL_ID, mention=f"<#{CHANNEL_ID}>")
        role = SimpleNamespace(id=VERIFIED_ROLE_ID, mention=f"<@&{VERIFIED_ROLE_ID}>")
        await cog.joingate_verify.callback(cog, ctx, "enable", channel, role, 7200, 600)
        self.assertTrue(db.settings.verify_enabled)
        self.assertEqual(db.settings.verify_channel_id, str(CHANNEL_ID))
        self.assertEqual(db.settings.verified_role_id, str(VERIFIED_ROLE_ID))
        self.assertEqual(db.settings.verify_hold_seconds, 7200)
        self.assertEqual(db.settings.verify_remind_seconds, 600)

    async def test_release_clears_pending_member(self):
        from Commands.joingate import JoinGate

        db = FakeVerifyDB(_settings())
        bot = SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_USER_ID))
        cog = JoinGate(bot)
        ctx = self._ctx(bot)
        member = _member()
        member.guild = ctx.guild
        db.pendings[(str(GUILD_ID), str(member.id))] = {
            "guild_id": str(GUILD_ID), "user_id": str(member.id),
            "created_at_epoch": 1000, "deadline_epoch": 0, "reminded_at_epoch": 0,
        }
        await cog.joingate_release.callback(cog, ctx, member)
        self.assertEqual(db.pendings, {})
        self.assertIn(("JOIN_GATE_RELEASE", str(member.id)), db.admin_events)


class SetupWizardVerifyTest(unittest.IsolatedAsyncioTestCase):
    def test_dropdown_offers_verify_panel(self):
        import Commands.administration.setup as setup_mod

        db = FakeVerifyDB(_settings())
        bot = SimpleNamespace(db=db)
        dropdown = setup_mod.SetupDropdown(bot, loc="en")
        self.assertIn("verify", [o.value for o in dropdown.options])

    async def test_wizard_save_persists_settings(self):
        import Commands.administration.setup as setup_mod

        db = FakeVerifyDB(_settings(verify_enabled=False, verify_channel_id=None, verified_role_id=None))
        bot = SimpleNamespace(db=db)
        view = setup_mod.JoinVerifySetupView(bot, loc="en")
        view.channel = SimpleNamespace(id=CHANNEL_ID, mention=f"<#{CHANNEL_ID}>")
        view.role = SimpleNamespace(id=VERIFIED_ROLE_ID, mention=f"<@&{VERIFIED_ROLE_ID}>")
        view.hold_seconds = "21600"
        interaction = SimpleNamespace(
            guild=SimpleNamespace(id=GUILD_ID),
            user=SimpleNamespace(id=111),
            response=SimpleNamespace(defer=AsyncMock(), edit_message=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
            edit_original_response=AsyncMock(),
            locale=SimpleNamespace(value="en"),
        )
        await view.save_callback(interaction)
        self.assertTrue(db.settings.verify_enabled)
        self.assertEqual(db.settings.verify_channel_id, str(CHANNEL_ID))
        self.assertEqual(db.settings.verified_role_id, str(VERIFIED_ROLE_ID))
        self.assertEqual(db.settings.verify_hold_seconds, 21600)

    async def test_load_current_restores_channel_role_and_hold(self):
        # P24 F2: reopening the panel must restore all three fields, and a
        # subsequent Save (without touching channel/role selects) must
        # preserve them instead of clearing them.
        import Commands.administration.setup as setup_mod

        db = FakeVerifyDB(_settings(verify_hold_seconds=21600))
        bot = SimpleNamespace(db=db)  # no get_guild: id-preservation path
        view = setup_mod.JoinVerifySetupView(bot, loc="en")
        await view.load_current(str(GUILD_ID))
        self.assertEqual(view.hold_seconds, "21600")
        self.assertEqual(view._loaded_channel_id, str(CHANNEL_ID))
        self.assertEqual(view._loaded_role_id, str(VERIFIED_ROLE_ID))
        embed_text = view.build_embed().description or ""
        self.assertIn(f"<#{CHANNEL_ID}>", embed_text)
        self.assertIn(f"<@&{VERIFIED_ROLE_ID}>", embed_text)

        interaction = SimpleNamespace(
            guild=SimpleNamespace(id=GUILD_ID),
            user=SimpleNamespace(id=111),
            response=SimpleNamespace(defer=AsyncMock(), edit_message=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
            edit_original_response=AsyncMock(),
            locale=SimpleNamespace(value="en"),
        )
        await view.save_callback(interaction)
        self.assertTrue(db.settings.verify_enabled)
        self.assertEqual(db.settings.verify_channel_id, str(CHANNEL_ID))
        self.assertEqual(db.settings.verified_role_id, str(VERIFIED_ROLE_ID))
        self.assertEqual(db.settings.verify_hold_seconds, 21600)
        self.assertTrue(db.settings.enabled)  # master gate preserved

    async def test_load_current_resolves_live_objects_when_available(self):
        import Commands.administration.setup as setup_mod

        db = FakeVerifyDB(_settings())
        channel = SimpleNamespace(id=CHANNEL_ID, mention=f"<#{CHANNEL_ID}>")
        role = _role(VERIFIED_ROLE_ID)
        guild = SimpleNamespace(
            get_channel=MagicMock(return_value=channel),
            get_role=MagicMock(return_value=role),
        )
        bot = SimpleNamespace(db=db, get_guild=MagicMock(return_value=guild))
        view = setup_mod.JoinVerifySetupView(bot, loc="en")
        await view.load_current(str(GUILD_ID))
        self.assertIs(view.channel, channel)
        self.assertIs(view.role, role)

    async def test_explicit_clear_still_clears_on_save(self):
        # Untouched preserves (above); an explicit select-clear clears.
        import Commands.administration.setup as setup_mod

        db = FakeVerifyDB(_settings())
        bot = SimpleNamespace(db=db)
        view = setup_mod.JoinVerifySetupView(bot, loc="en")
        await view.load_current(str(GUILD_ID))
        view._channel_select = SimpleNamespace(values=[])
        view._role_select = SimpleNamespace(values=[])
        interaction = SimpleNamespace(
            guild=SimpleNamespace(id=GUILD_ID),
            user=SimpleNamespace(id=111),
            response=SimpleNamespace(defer=AsyncMock(), edit_message=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
            edit_original_response=AsyncMock(),
            locale=SimpleNamespace(value="en"),
        )
        await view._channel_callback(interaction)
        await view._role_callback(interaction)
        await view.save_callback(interaction)
        self.assertIsNone(db.settings.verify_channel_id)
        self.assertIsNone(db.settings.verified_role_id)
        self.assertFalse(db.settings.verify_enabled)


if __name__ == "__main__":
    unittest.main()
