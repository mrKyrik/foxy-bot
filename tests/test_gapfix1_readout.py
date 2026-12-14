"""GAPFIX-1 pin tests: readout roundtrip, ticket rating toggle, poll
vote/list consistency, and target-less invite count.

Root-cause context: the emulator FakeDB (docs/night-shift/ux-sim/
fixtures.py) answers every unknown attribute with a silent no-op
coroutine, so product code that probes for typed DB accessors with
``getattr`` + ``iscoroutinefunction`` mistakes the no-op for a real
accessor: writes vanish and reads fall back to defaults. These tests
pin the roundtrip on that exact SQL-only surface (plus the invite
count guard that crashed on a ``None`` rewards list).
"""
from __future__ import annotations

import asyncio
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
UXSIM_DIR = os.path.join(
    PROJECT_ROOT, "docs", "night-shift", "ux-sim")
if UXSIM_DIR not in sys.path:
    sys.path.insert(0, UXSIM_DIR)

os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ.setdefault("OWNER_ID", "123456789")
os.environ.setdefault("JWT_SECRET", "kumiho-test-jwt-secret")

import fixtures as fx  # noqa: E402  (emu FakeDB: SQL surface + __getattr__ no-op)

import Commands.polls as polls  # noqa: E402
import Commands.voiceroles as vr  # noqa: E402
from Commands.antinuke import AntiNuke  # noqa: E402
from Commands.joingate import JoinGate  # noqa: E402
from Commands.tickets import Tickets  # noqa: E402
import Commands.tickets as _tickets_mod  # noqa: E402

parse_ticket_rating_toggle = getattr(_tickets_mod, "parse_ticket_rating_toggle", None)
from core.anti_nuke import fetch_anti_nuke_settings  # noqa: E402

GUILD_ID = 424242


def run(coro):
    return asyncio.run(coro)


def _fake_db():
    return fx.FakeDB(locale="en")


def _ctx(db, guild_id=GUILD_ID):
    guild = SimpleNamespace(id=guild_id, name="Test Guild")
    return SimpleNamespace(guild=guild, bot=SimpleNamespace(db=db))


# ── (a) joingate setter -> status roundtrip on a SQL-only DB ────────────────


class TestJoinGateRoundtrip(unittest.TestCase):
    def test_enable_and_age_visible_after_reload(self):
        db = _fake_db()
        cog = JoinGate(SimpleNamespace(db=db))
        ctx = _ctx(db)
        settings = run(cog._load_settings(GUILD_ID))
        settings.enabled = True
        settings.min_account_age_days = 7
        self.assertTrue(run(cog._save_settings(ctx, settings)))

        reloaded = run(cog._load_settings(GUILD_ID))
        self.assertTrue(reloaded.enabled)
        self.assertEqual(reloaded.min_account_age_days, 7)


# ── (a) anti-nuke thresholds + lock state roundtrip ─────────────────────────


class TestAntiNukeRoundtrip(unittest.TestCase):
    def test_thresholds_and_lock_visible_after_reload(self):
        db = _fake_db()
        cog = AntiNuke(SimpleNamespace(db=db))
        settings = run(cog._load_settings(GUILD_ID))
        settings.window_seconds = 60
        settings.ban_threshold = 2
        settings.kick_threshold = 2
        settings.role_threshold = 2
        settings.channel_delete_threshold = 1
        settings.locked = True
        settings.locked_by = "999"
        self.assertTrue(run(cog._save_settings(GUILD_ID, settings)))

        reloaded = run(fetch_anti_nuke_settings(db, GUILD_ID))
        self.assertIsNotNone(reloaded)
        self.assertEqual(
            (
                reloaded.ban_threshold,
                reloaded.kick_threshold,
                reloaded.role_threshold,
                reloaded.channel_delete_threshold,
            ),
            (2, 2, 2, 1),
        )
        self.assertTrue(reloaded.locked)


# ── (a) voiceroles toggle + mapping roundtrip ───────────────────────────────


class TestVoiceRolesRoundtrip(unittest.TestCase):
    def test_disable_sticks_and_mapping_roundtrips(self):
        db = _fake_db()
        run(vr._set_enabled(db, GUILD_ID, False))
        self.assertFalse(run(vr._get_enabled(db, GUILD_ID)))

        self.assertTrue(run(vr._add_mapping(db, GUILD_ID, 9002, 4004)))
        self.assertEqual(
            run(vr._get_mappings(db, GUILD_ID)),
            [{"channel_id": "9002", "role_id": "4004"}],
        )
        # Exact duplicates are reported, not stored twice.
        self.assertFalse(run(vr._add_mapping(db, GUILD_ID, 9002, 4004)))
        self.assertTrue(run(vr._remove_mapping(db, GUILD_ID, 9002, 4004)))
        self.assertEqual(run(vr._get_mappings(db, GUILD_ID)), [])


# ── (b) ticket rating toggle table ──────────────────────────────────────────


class TestTicketRatingToggle(unittest.TestCase):
    def test_on_spellings(self):
        for value in ("on", "ac", "aç", "true", "enable", "1", "ON", "Enable"):
            self.assertIs(parse_ticket_rating_toggle(value), True, value)

    def test_off_spellings(self):
        for value in ("off", "kapat", "false", "disable", "0", "OFF", "Kapat"):
            self.assertIs(parse_ticket_rating_toggle(value), False, value)

    def test_invalid_rejected(self):
        for value in ("", "maybe", "2", "onoff", None):
            self.assertIsNone(parse_ticket_rating_toggle(value), value)

    def test_command_rejects_invalid_without_writing(self):
        stub = SimpleNamespace(
            settings={},
        )

        async def _setter(guild_id, rating_enabled=None, reminder_hours=None):
            stub.settings[str(guild_id)] = {"rating_enabled": rating_enabled}

        stub.set_ticket_depth_settings = _setter
        stub.fetchone = AsyncMock(return_value=None)
        bot = Mock()
        bot.db = stub
        bot.add_view = Mock()
        cog = Tickets(bot)

        author = SimpleNamespace(
            id=111,
            guild_permissions=SimpleNamespace(administrator=True, manage_channels=False),
            roles=[],
        )
        ctx = SimpleNamespace(
            bot=bot, author=author, guild=SimpleNamespace(id=999),
            interaction=SimpleNamespace(), defer=AsyncMock(), send=AsyncMock(),
        )
        run(cog.ticket_rating_setting.callback(cog, ctx, "enable"))
        self.assertEqual(stub.settings["999"]["rating_enabled"], True)

        ctx2 = SimpleNamespace(
            bot=bot, author=author, guild=SimpleNamespace(id=999),
            interaction=SimpleNamespace(), defer=AsyncMock(), send=AsyncMock(),
        )
        run(cog.ticket_rating_setting.callback(cog, ctx2, "banana"))
        # Invalid value: no second write, and the reply is an error embed.
        self.assertEqual(stub.settings["999"]["rating_enabled"], True)
        embed = ctx2.send.await_args.kwargs["embed"]
        self.assertNotIn("now **on**", embed.description or "")
        self.assertNotIn("artık **kapalı**", embed.description or "")


# ── (c) poll vote/list consistency ──────────────────────────────────────────


def _record(**overrides):
    record = {
        "guild_id": 111, "channel_id": 222, "message_id": 999,
        "author_id": 333, "question": "Which day?",
        "options": ["Friday", "Saturday"], "votes": {},
        "created_at": 1000.0, "end_time": 2000.0,
        "duration_secs": 1000, "locale": "en", "status": "active",
    }
    record.update(overrides)
    return record


class TestPollConsistency(unittest.TestCase):
    def test_unexpired_vote_counted(self):
        record = _record()
        self.assertEqual(polls.cast_vote(record, 42, 0, now=1500.0), "counted")
        self.assertEqual(record["votes"], {"42": 0})

    def test_expired_vote_rejected(self):
        record = _record()
        self.assertEqual(polls.cast_vote(record, 42, 0, now=2000.0), "closed")
        self.assertEqual(record["votes"], {})

    def test_find_active_matches_string_message_id(self):
        data = {"active": [_record(message_id=999)], "history": []}
        self.assertIsNotNone(polls._find_active(data, "999"))
        self.assertIsNotNone(polls._find_active(data, 999))
        self.assertIsNone(polls._find_active(data, "1000"))

    def test_list_excludes_expired_polls(self):
        with tempfile.TemporaryDirectory() as tmp:
            orig = polls.DB_FILE
            polls.DB_FILE = os.path.join(tmp, "polls.json")
            try:
                import core.utils

                live = _record(message_id=1, question="Live?", end_time=9_999_999_999.0)
                dead = _record(message_id=2, question="Dead?", end_time=10.0)
                core.utils.json_save(polls.DB_FILE, {"active": [live, dead], "history": []})

                guild = SimpleNamespace(id=111, get_channel=lambda cid: None)
                ctx = SimpleNamespace(
                    bot=SimpleNamespace(), guild=guild,
                    interaction=SimpleNamespace(), defer=AsyncMock(),
                    send=AsyncMock(), prefix="f.",
                )
                cog = object.__new__(polls.Polls)
                run(cog.poll_list.callback(cog, ctx))
                embed = ctx.send.await_args.kwargs["embed"]
                # The question is the field name; the list count (1) is
                # in the body. The expired poll must appear nowhere.
                field_names = "\n".join(f.name for f in embed.fields)
                field_values = "\n".join(f.value for f in embed.fields)
                self.assertIn("Live?", field_names)
                self.assertNotIn("Dead?", field_names + field_values)
            finally:
                polls.DB_FILE = orig


# ── (d) invite count without a target = own count, never crashes ────────────


class TestInviteCountOwn(unittest.TestCase):
    def test_count_with_none_rewards_does_not_crash(self):
        from Commands.invites import Invites

        class NoneDB:
            async def get_invite_count(self, guild_id, inviter_id):
                return 3

            async def get_invite_rewards(self, guild_id):
                return None  # the emu no-op surface answers None

        cog = Invites(SimpleNamespace(db=NoneDB()))
        member = SimpleNamespace(
            id=777, display_name="Alex", bot=False,
            guild_permissions=SimpleNamespace(administrator=False),
        )
        ctx = SimpleNamespace(
            author=member, guild=SimpleNamespace(id=555, get_role=lambda rid: None),
            interaction=None, defer=AsyncMock(), send=AsyncMock(),
        )
        # No member argument: the callback defaults the target to the author.
        run(cog.invite_count.callback(cog, ctx, None))
        embed = ctx.send.await_args.kwargs["embed"]
        self.assertIn("3", embed.description)
        self.assertIn("Alex", embed.description)


if __name__ == "__main__":
    unittest.main()
