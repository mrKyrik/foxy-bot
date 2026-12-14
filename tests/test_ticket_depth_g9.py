"""Pin tests for GAP-B2 ticket depth (G9 first slice).

Covers: closed-ticket archive write + recent-history listing, the
one-shot 1-5 satisfaction rating (owner-only, stored exactly once),
the one-shot stale-ticket reminder, the per-guild depth settings
commands, the real Database accessors (with stubbed fetch/execute),
and locale parity for the 33 new ticket keys. No Discord/network.
"""
import asyncio
import json
import os
import re
import sys
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for path in (PROJECT_ROOT, os.path.dirname(__file__)):
    if path not in sys.path:
        sys.path.insert(0, path)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)

from Commands.tickets import (  # noqa: E402
    TicketConfirmCloseView,
    Tickets,
    _archive_closed_ticket,
    _handle_ticket_rating,
    format_duration,
    is_stale_ticket,
)
from core.database import TABLE_PRIMARY_KEYS, Database  # noqa: E402


# ── Stub DB implementing the depth accessors with real semantics ─────────────

class StubDepthDB:
    def __init__(self):
        self.archive = {}
        self.reminders = set()
        self.settings = {}
        self.rating_message = {}
        self.fetchone_queue = []

    async def archive_ticket(self, guild_id, ticket_id, channel_id, owner_id,
                             closer_id, category_name, reason,
                             opened_at_epoch, closed_at_epoch):
        duration = None
        if opened_at_epoch is not None and closed_at_epoch is not None:
            duration = int(closed_at_epoch - opened_at_epoch)
        self.archive[(str(guild_id), str(ticket_id))] = {
            "ticket_id": str(ticket_id), "channel_id": channel_id,
            "owner_id": owner_id, "closer_id": closer_id,
            "category_name": category_name, "reason": reason,
            "opened_at_epoch": opened_at_epoch,
            "closed_at_epoch": closed_at_epoch,
            "duration_seconds": duration, "rating": None,
        }

    async def get_recent_tickets(self, guild_id, limit=10):
        rows = [v for (g, _), v in self.archive.items() if g == str(guild_id)]
        rows.sort(key=lambda r: r["closed_at_epoch"] or 0, reverse=True)
        return rows[:limit]

    async def set_ticket_rating_message(self, guild_id, ticket_id, message_id):
        self.rating_message[str(message_id)] = (str(guild_id), str(ticket_id))

    async def get_ticket_by_rating_message(self, message_id):
        key = self.rating_message.get(str(message_id))
        if key is None:
            return None
        row = self.archive.get(key)
        if row is None:
            return None
        return {"guild_id": key[0], "ticket_id": key[1],
                "owner_id": row["owner_id"], "rating": row["rating"]}

    async def rate_ticket(self, guild_id, ticket_id, owner_id, rating):
        row = self.archive.get((str(guild_id), str(ticket_id)))
        if row is None or row["rating"] is not None:
            return False
        if str(row["owner_id"]) != str(owner_id):
            return False
        row["rating"] = int(rating)
        return True

    async def record_ticket_reminder(self, guild_id, ticket_id, channel_id, epoch):
        key = (str(guild_id), str(ticket_id))
        if key in self.reminders:
            return False
        self.reminders.add(key)
        return True

    async def get_ticket_depth_settings(self, guild_id):
        return dict(self.settings.get(str(guild_id),
                                      {"rating_enabled": True, "reminder_hours": 0}))

    async def set_ticket_depth_settings(self, guild_id, rating_enabled=None,
                                        reminder_hours=None):
        current = self.settings.setdefault(
            str(guild_id), {"rating_enabled": True, "reminder_hours": 0})
        if rating_enabled is not None:
            current["rating_enabled"] = bool(rating_enabled)
        if reminder_hours is not None:
            current["reminder_hours"] = int(reminder_hours)

    async def fetchone(self, query, *args):
        if self.fetchone_queue:
            return self.fetchone_queue.pop(0)
        return None

    async def fetchall(self, query, *args):
        return []

    async def execute(self, query, *args):
        return SimpleNamespace(rowcount=1)

    async def log_db_event(self, **kwargs):
        return None


def _db_with_database_stub():
    """Real Database object with fetch/execute replaced by recorders."""
    db = Database.__new__(Database)
    calls = {"execute": [], "fetchone": [], "fetchall": []}
    state = {"fetchone": None, "fetchall": [], "rowcount": 1}

    async def fake_execute(query, *args):
        calls["execute"].append((query, args))
        return SimpleNamespace(rowcount=state["rowcount"])

    async def fake_fetchone(query, *args):
        calls["fetchone"].append((query, args))
        return state["fetchone"]

    async def fake_fetchall(query, *args):
        calls["fetchall"].append((query, args))
        return state["fetchall"]

    db.execute = fake_execute
    db.fetchone = fake_fetchone
    db.fetchall = fake_fetchall
    return db, calls, state


def _fake_channel(*, channel_id=555, created_epoch=None, category_name="Destek"):
    channel = Mock()
    channel.id = channel_id
    channel.name = "ticket-42"
    channel.topic = None
    category = Mock()
    category.name = category_name
    channel.category = category
    if created_epoch is None:
        channel.created_at.timestamp.side_effect = TypeError("no ts")
    else:
        channel.created_at.timestamp = Mock(return_value=created_epoch)
    return channel


# ── Pure helpers ──────────────────────────────────────────────────────────────

def test_is_stale_ticket_boundaries():
    assert is_stale_ticket(0, 72 * 3600, 72) is True
    assert is_stale_ticket(0, 72 * 3600 - 1, 72) is False
    assert is_stale_ticket(0, 10 ** 9, 0) is False  # 0 disables
    assert is_stale_ticket(None, 10 ** 9, 72) is False
    assert is_stale_ticket("bad", 10 ** 9, 72) is False


def test_format_duration_buckets():
    assert format_duration(2 * 86400 + 3 * 3600, "en") == "2d 3h"
    assert format_duration(3 * 3600 + 5 * 60, "en") == "3h 5m"
    assert format_duration(7 * 60, "en") == "7m"
    assert format_duration(None, "en") == "0m"


# ── Real Database accessors ───────────────────────────────────────────────────

def test_database_archive_ticket_duration_and_null_open():
    db, calls, _ = _db_with_database_stub()
    asyncio.run(db.archive_ticket("999", "T-1", "555", "111", "222",
                                  "Destek", "yardım", 1000.0, 4600.0))
    args = calls["execute"][0][1]
    assert args[-3:] == (1000.0, 4600.0, 3600)
    assert "INSERT OR REPLACE INTO ticket_archive" in calls["execute"][0][0]

    db2, calls2, _ = _db_with_database_stub()
    asyncio.run(db2.archive_ticket("999", "T-2", "555", "111", "222",
                                   None, None, None, 4600.0))
    assert calls2["execute"][0][1][-1] is None  # duration unknown


def test_database_rate_ticket_one_shot_and_range():
    db, calls, state = _db_with_database_stub()
    state["rowcount"] = 1
    assert asyncio.run(db.rate_ticket("999", "T-1", "111", 5)) is True
    assert "rating IS NULL" in calls["execute"][0][0]
    state["rowcount"] = 0  # already rated / wrong owner -> no row updated
    assert asyncio.run(db.rate_ticket("999", "T-1", "111", 1)) is False
    calls["execute"].clear()
    assert asyncio.run(db.rate_ticket("999", "T-1", "111", 0)) is False
    assert asyncio.run(db.rate_ticket("999", "T-1", "111", 6)) is False
    assert calls["execute"] == []  # out-of-range never reaches SQL


def test_database_record_ticket_reminder_existence_first():
    db, calls, state = _db_with_database_stub()
    state["fetchone"] = {"ticket_id": "T-1"}
    assert asyncio.run(db.record_ticket_reminder("999", "T-1", "555", 123.0)) is False
    assert calls["execute"] == []
    state["fetchone"] = None
    assert asyncio.run(db.record_ticket_reminder("999", "T-1", "555", 123.0)) is True
    assert len(calls["execute"]) == 1


def test_database_depth_settings_sentinel_merge():
    db, calls, state = _db_with_database_stub()
    state["fetchone"] = {"rating_enabled": 1, "reminder_hours": 24}
    asyncio.run(db.set_ticket_depth_settings("999", reminder_hours=48))
    # rating_enabled left as _UNSET keeps the stored value (1); the G9R
    # auto-close fields keep their defaults (0 / 24).
    assert calls["execute"][0][1] == ("999", 1, 48, 0, 24)
    settings = asyncio.run(db.get_ticket_depth_settings("999"))
    assert settings == {"rating_enabled": True, "reminder_hours": 24,
                        "autoclose_hours": 0, "autoclose_grace_hours": 24}
    state["fetchone"] = None
    assert asyncio.run(db.get_ticket_depth_settings("999")) == {
        "rating_enabled": True, "reminder_hours": 0,
        "autoclose_hours": 0, "autoclose_grace_hours": 24}


def test_database_recent_tickets_parsing_and_pk_map():
    db, calls, state = _db_with_database_stub()
    state["fetchall"] = [{
        "ticket_id": "T-9", "channel_id": "555", "owner_id": "111",
        "closer_id": "222", "category_name": "Destek", "reason": "x",
        "opened_at_epoch": 10.0, "closed_at_epoch": 20.0,
        "duration_seconds": 10, "rating": 4,
    }]
    rows = asyncio.run(db.get_recent_tickets("999", limit=500))
    assert rows[0]["ticket_id"] == "T-9" and rows[0]["rating"] == 4
    assert "LIMIT 50" in calls["fetchall"][0][0]  # clamped
    assert TABLE_PRIMARY_KEYS["ticket_archive"] == ["guild_id", "ticket_id"]
    assert TABLE_PRIMARY_KEYS["ticket_reminders"] == ["guild_id", "ticket_id"]
    assert TABLE_PRIMARY_KEYS["ticket_depth_settings"] == ["guild_id"]


def test_ensure_ticket_depth_tables_swallows_00955():
    db, calls, state = _db_with_database_stub()

    async def boom(query, *args):
        raise RuntimeError("ORA-00955: name is already used")

    db.execute = boom
    asyncio.run(db._ensure_ticket_depth_tables())  # must not raise


# ── Archive helper ────────────────────────────────────────────────────────────

def test_archive_helper_records_category_and_open_time():
    stub = StubDepthDB()
    guild = SimpleNamespace(id=999)
    channel = _fake_channel(created_epoch=1000.0)
    ok = asyncio.run(_archive_closed_ticket(
        stub, guild, channel, "T-42", 111, 222, "yardım"))
    assert ok is True
    row = stub.archive[("999", "T-42")]
    assert row["category_name"] == "Destek"
    assert row["opened_at_epoch"] == 1000.0
    assert row["closer_id"] == "222"


def test_archive_helper_skips_plain_mock_db_silently():
    guild = SimpleNamespace(id=999)
    channel = _fake_channel(created_epoch=1000.0)
    # Plain Mock accessors are not coroutine functions -> silent skip,
    # no exception, no execute (keeps transcript pins intact).
    assert asyncio.run(_archive_closed_ticket(
        Mock(), guild, channel, "T-42", 111, 222, None)) is False


# ── Close flow: archive + rating DM ───────────────────────────────────────────

def _run_confirm_close(*, rating_enabled=True):
    stub = StubDepthDB()
    stub.settings["999"] = {"rating_enabled": rating_enabled, "reminder_hours": 0}
    stub.fetchone_queue = [
        {"owner_id": "111", "ticket_id": "T-42", "reason": "yardım"},
        None,  # log_channel_id query
    ]
    bot = Mock()
    bot.db = stub
    cog = Mock()
    cog.bot = bot
    view = TicketConfirmCloseView(cog)

    rating_msg = SimpleNamespace(id=4242)
    owner = Mock()
    owner.send = AsyncMock(return_value=rating_msg)

    guild = Mock()
    guild.id = 999
    guild.name = "TestGuild"
    guild.icon = None
    guild.get_member = Mock(return_value=owner)
    guild.get_channel = Mock(return_value=None)

    channel = _fake_channel(created_epoch=1000.0)

    async def _empty_history(**kwargs):
        return
        yield  # pragma: no cover

    channel.history = lambda **kw: _empty_history(**kw)
    channel.send = AsyncMock()
    channel.delete = AsyncMock()

    interaction = Mock()
    interaction.channel = channel
    interaction.guild = guild
    interaction.response.defer = AsyncMock()
    interaction.user.id = 222
    interaction.user.name = "Kapatan"
    interaction.user.mention = "<@222>"

    with patch("Commands.tickets.asyncio.sleep", AsyncMock()):
        asyncio.run(view.confirm_close.callback(interaction))
    return stub, owner, channel


def test_confirm_close_archives_and_offers_rating():
    stub, owner, channel = _run_confirm_close(rating_enabled=True)
    assert ("999", "T-42") in stub.archive
    row = stub.archive[("999", "T-42")]
    assert row["owner_id"] == "111" and row["closer_id"] == "222"
    assert row["category_name"] == "Destek"
    # transcript DM + rating DM
    assert owner.send.await_count == 2
    assert stub.rating_message.get("4242") == ("999", "T-42")
    channel.delete.assert_awaited_once()


def test_confirm_close_rating_disabled_skips_dm_but_archives():
    stub, owner, _ = _run_confirm_close(rating_enabled=False)
    assert ("999", "T-42") in stub.archive
    assert owner.send.await_count == 1  # transcript only
    assert stub.rating_message == {}


# ── Rating handler: owner-only, exactly once ──────────────────────────────────

def _rating_interaction(*, user_id, message_id=4242):
    interaction = Mock()
    interaction.user.id = user_id
    interaction.message.id = message_id
    interaction.message.edit = AsyncMock()
    interaction.response.send_message = AsyncMock()
    return interaction


def test_rating_handler_owner_votes_once():
    stub = StubDepthDB()
    stub.archive[("999", "T-42")] = {
        "ticket_id": "T-42", "owner_id": "111", "rating": None,
        "closed_at_epoch": 1.0, "duration_seconds": 5,
    }
    stub.rating_message["4242"] = ("999", "T-42")
    bot = SimpleNamespace(db=stub)

    ix = _rating_interaction(user_id=111)
    asyncio.run(_handle_ticket_rating(bot, ix, 5))
    assert stub.archive[("999", "T-42")]["rating"] == 5
    saved_text = ix.response.send_message.await_args.args[0]
    assert "5/5" in saved_text

    # Second vote: already-rated answer, stored value untouched.
    ix2 = _rating_interaction(user_id=111)
    asyncio.run(_handle_ticket_rating(bot, ix2, 1))
    assert stub.archive[("999", "T-42")]["rating"] == 5


def test_rating_handler_rejects_non_owner_and_unknown_message():
    stub = StubDepthDB()
    stub.archive[("999", "T-42")] = {
        "ticket_id": "T-42", "owner_id": "111", "rating": None,
        "closed_at_epoch": 1.0, "duration_seconds": 5,
    }
    stub.rating_message["4242"] = ("999", "T-42")
    bot = SimpleNamespace(db=stub)

    ix = _rating_interaction(user_id=999)
    asyncio.run(_handle_ticket_rating(bot, ix, 4))
    assert stub.archive[("999", "T-42")]["rating"] is None

    ix2 = _rating_interaction(user_id=111, message_id=1)
    asyncio.run(_handle_ticket_rating(bot, ix2, 4))
    assert stub.archive[("999", "T-42")]["rating"] is None


# ── Stale reminder pass: exactly once ─────────────────────────────────────────

def test_remind_stale_tickets_only_once():
    stub = StubDepthDB()
    stub.settings["999"] = {"rating_enabled": True, "reminder_hours": 72}
    now = time.time()
    stale_channel = _fake_channel(channel_id=555, created_epoch=now - 100 * 3600)
    fresh_channel = _fake_channel(channel_id=556, created_epoch=now - 3600)
    fresh_channel.name = "ticket-43"
    stale_channel.send = AsyncMock()
    fresh_channel.send = AsyncMock()

    guild = Mock()
    guild.get_channel = Mock(side_effect=lambda cid: {555: stale_channel, 556: fresh_channel}[cid])

    rows = [
        {"channel_id": "555", "guild_id": "999", "ticket_id": "T-42", "owner_id": "111"},
        {"channel_id": "556", "guild_id": "999", "ticket_id": "T-43", "owner_id": "112"},
    ]

    async def fake_fetchall(query, *args):
        return rows

    async def fake_fetchone(query, *args):
        return {"support_role_id": '["777"]'}

    stub.fetchall = fake_fetchall
    stub.fetchone = fake_fetchone

    bot = Mock()
    bot.db = stub
    bot.get_guild = Mock(return_value=guild)
    cog = Tickets(bot)

    asyncio.run(cog._remind_stale_tickets())
    assert stale_channel.send.await_count == 1
    assert fresh_channel.send.await_count == 0
    assert "72" in stale_channel.send.await_args.args[0]

    # Second pass: reminder already recorded -> never repeated.
    asyncio.run(cog._remind_stale_tickets())
    assert stale_channel.send.await_count == 1


def test_remind_stale_tickets_disabled_by_default():
    stub = StubDepthDB()  # reminder_hours defaults to 0
    stale_channel = _fake_channel(created_epoch=time.time() - 1000 * 3600)
    stale_channel.send = AsyncMock()
    guild = Mock()
    guild.get_channel = Mock(return_value=stale_channel)

    async def fake_fetchall(query, *args):
        return [{"channel_id": "555", "guild_id": "999",
                 "ticket_id": "T-42", "owner_id": "111"}]

    stub.fetchall = fake_fetchall
    bot = Mock()
    bot.db = stub
    bot.get_guild = Mock(return_value=guild)
    cog = Tickets(bot)
    asyncio.run(cog._remind_stale_tickets())
    assert stale_channel.send.await_count == 0


# ── Subcommands ───────────────────────────────────────────────────────────────

def _fake_ctx(bot, *, staff=True):
    ctx = Mock()
    ctx.bot = bot
    ctx.interaction = None
    ctx.prefix = "f."
    ctx.defer = AsyncMock()
    ctx.send = AsyncMock()
    author = Mock()
    author.id = 222
    author.guild_permissions.administrator = staff
    author.guild_permissions.manage_channels = False
    author.roles = []
    ctx.author = author
    guild = Mock()
    guild.id = 999
    ctx.guild = guild
    return ctx


def _cog_with_stub(stub):
    bot = Mock()
    bot.db = stub
    bot.add_view = Mock()
    return Tickets(bot), bot


def test_history_command_staff_lists_archive():
    stub = StubDepthDB()
    stub.archive[("999", "T-42")] = {
        "ticket_id": "T-42", "owner_id": "111", "closer_id": "222",
        "category_name": "Destek", "reason": "x",
        "opened_at_epoch": 0.0, "closed_at_epoch": 90000.0,
        "duration_seconds": 90000, "rating": 5,
    }
    cog, bot = _cog_with_stub(stub)
    ctx = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_history.callback(cog, ctx, 10))
    embed = ctx.send.await_args.kwargs["embed"]
    assert "T-42" in embed.description
    assert "5/5" in embed.description


def test_history_command_non_staff_rejected():
    stub = StubDepthDB()
    cog, bot = _cog_with_stub(stub)
    ctx = _fake_ctx(bot, staff=False)
    asyncio.run(cog.ticket_history.callback(cog, ctx, 10))
    embed = ctx.send.await_args.kwargs["embed"]
    assert "T-42" not in (embed.description or "")
    assert stub.archive == {}


def test_rating_and_reminder_setting_commands():
    stub = StubDepthDB()
    cog, bot = _cog_with_stub(stub)

    ctx = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_rating_setting.callback(cog, ctx, "off"))
    assert stub.settings["999"]["rating_enabled"] is False

    ctx2 = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_reminder_setting.callback(cog, ctx2, 72))
    assert stub.settings["999"]["reminder_hours"] == 72

    # Out-of-range hours rejected without writing.
    ctx3 = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_reminder_setting.callback(cog, ctx3, 99999))
    assert stub.settings["999"]["reminder_hours"] == 72

    ctx4 = _fake_ctx(bot, staff=False)
    asyncio.run(cog.ticket_reminder_setting.callback(cog, ctx4, 1))
    assert stub.settings["999"]["reminder_hours"] == 72


# ── Locale parity ─────────────────────────────────────────────────────────────

EXPECTED_NEW_KEYS = {
    "cmd_history_description", "cmd_rating_description", "cmd_reminder_description",
    "depth_rating_set_body", "depth_rating_set_title", "depth_reminder_disabled",
    "depth_reminder_set", "depth_reminder_set_title", "depth_state_off",
    "depth_state_on", "duration_days", "duration_hours", "duration_minutes",
    "history_description", "history_empty_body", "history_empty_title",
    "history_entry", "history_limit_param", "history_no_rating", "history_title",
    "rating_already", "rating_choice_off", "rating_choice_on",
    "rating_dm_description", "rating_dm_title", "rating_only_owner",
    "rating_saved", "rating_status_param", "rating_unavailable",
    "reminder_hours_param", "reminder_invalid_body", "reminder_invalid_title",
    "reminder_message",
}


def test_locale_keys_present_in_all_four_languages():
    catalogues = {}
    for lang in ("en", "tr", "de", "fr"):
        with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
                  encoding="utf-8") as fh:
            catalogues[lang] = json.load(fh)["ticket"]
    for key in EXPECTED_NEW_KEYS:
        for lang, catalogue in catalogues.items():
            assert key in catalogue, f"{lang} missing ticket.{key}"
    # Placeholder sets must match across languages.
    for key in EXPECTED_NEW_KEYS:
        sets = {
            lang: set(re.findall(r"\{(\w+)\}", catalogues[lang][key]))
            for lang in catalogues
        }
        assert len({frozenset(s) for s in sets.values()}) == 1, (key, sets)
