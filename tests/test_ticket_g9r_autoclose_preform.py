"""Pin tests for GAP-G9R (G9 remainder): ticket pre-form + auto-close.

Covers: the per-category pre-form opening chain (bound form runs
before the reason modal and its answers land in the ticket channel;
formless categories keep the historical direct reason modal), the
inactivity auto-close narrative (one warning, grace period, close
only on elapsed inactivity, fresh activity resets the clock,
unknown activity never closes, archive record written), the new
staff commands, the real Database accessors, and locale parity for
the 25 new ticket keys. No Discord/network.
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
    TicketOpenView,
    TicketPreFormContinueView,
    TicketPreFormModal,
    TicketReasonModal,
    Tickets,
    _channel_last_activity_epoch,
    _load_ticket_pre_form,
    is_inactive_ticket,
)
from core.database import TABLE_PRIMARY_KEYS, Database  # noqa: E402


# ── Stub DB with real G9R semantics ───────────────────────────────────────────

class StubG9RDB:
    def __init__(self):
        self.archive = {}
        # (guild_id, ticket_id) -> reminded_at_epoch (real DB semantics)
        self.autoclose_reminders = {}
        self.settings = {}
        self.pre_forms = {}  # (guild_id, category_id) -> form_id
        self.forms = {}      # form_id -> {"title": ..., "questions": [...]}
        self.ticket_category_id = "777"
        self.executed = []
        self.log_events = []

    async def get_ticket_depth_settings(self, guild_id):
        return dict(self.settings.get(str(guild_id), {
            "rating_enabled": True, "reminder_hours": 0,
            "autoclose_hours": 0, "autoclose_grace_hours": 24}))

    async def set_ticket_depth_settings(self, guild_id, rating_enabled=None,
                                        reminder_hours=None, autoclose_hours=None,
                                        autoclose_grace_hours=None):
        # Keyword sentinel in the real DB is _UNSET; tests always pass the
        # fields they mean, mirroring the command call sites.
        current = self.settings.setdefault(str(guild_id), {
            "rating_enabled": True, "reminder_hours": 0,
            "autoclose_hours": 0, "autoclose_grace_hours": 24})
        if rating_enabled is not None:
            current["rating_enabled"] = bool(rating_enabled)
        if reminder_hours is not None:
            current["reminder_hours"] = int(reminder_hours)
        if autoclose_hours is not None:
            current["autoclose_hours"] = int(autoclose_hours)
        if autoclose_grace_hours is not None:
            current["autoclose_grace_hours"] = int(autoclose_grace_hours)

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

    async def record_ticket_autoclose_reminder(self, guild_id, ticket_id,
                                               channel_id, epoch):
        key = (str(guild_id), str(ticket_id))
        if key in self.autoclose_reminders:
            return False
        self.autoclose_reminders[key] = float(epoch)
        return True

    async def get_ticket_pre_form(self, guild_id, category_id):
        return self.pre_forms.get((str(guild_id), str(category_id)))

    async def set_ticket_pre_form(self, guild_id, category_id, form_id=None):
        key = (str(guild_id), str(category_id))
        if form_id in (None, ""):
            self.pre_forms.pop(key, None)
        else:
            self.pre_forms[key] = str(form_id)

    async def fetchone(self, query, *args):
        if "ticket_autoclose_reminders" in query:
            epoch = self.autoclose_reminders.get((str(args[0]), str(args[1])))
            if epoch is None:
                return None
            return {"reminded_at_epoch": epoch}
        if "custom_forms" in query:
            form = self.forms.get(str(args[0]))
            if form is None:
                return None
            return {"form_id": str(args[0]), "title": form["title"]}
        if "category_id" in query:
            if self.ticket_category_id is None:
                return None
            return {"category_id": self.ticket_category_id}
        if "log_channel_id" in query:
            return {"log_channel_id": None}
        if "support_role_id" in query:
            return {"support_role_id": '["888"]'}
        return None

    async def fetchall(self, query, *args):
        if "form_questions" in query:
            form = self.forms.get(str(args[0])) or {}
            return [{"question_text": q} for q in form.get("questions", [])]
        if "active_tickets" in query:
            return list(getattr(self, "open_rows", []))
        return []

    async def execute(self, query, *args):
        self.executed.append((query, args))
        if "DELETE FROM ticket_autoclose_reminders" in query:
            self.autoclose_reminders.pop((str(args[0]), str(args[1])), None)
        return SimpleNamespace(rowcount=1)

    async def log_db_event(self, **kwargs):
        self.log_events.append(kwargs)


def _db_with_database_stub():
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


def _fake_message(epoch, *, author_id=111, bot=False):
    message = Mock()
    message.created_at.timestamp = Mock(return_value=epoch)
    message.author.id = author_id
    message.author.bot = bot
    return message


def _fake_channel(*, channel_id=555, last_activity_epoch=None,
                  created_epoch=None, category_name="Destek",
                  history_raises=False, messages=None, bot_id=9999):
    channel = Mock()
    channel.id = channel_id
    channel.name = "ticket-42"
    channel.topic = "111"
    channel.guild.me.id = bot_id
    if messages is None:
        messages = ([_fake_message(last_activity_epoch)]
                    if last_activity_epoch is not None else [])
    # Newest-first, mutable: channel.send appends a bot message the
    # way real Discord history would show it on the next pass.
    channel.test_messages = messages
    category = Mock()
    category.name = category_name
    channel.category = category
    if created_epoch is None:
        channel.created_at.timestamp.side_effect = TypeError("no ts")
    else:
        channel.created_at.timestamp = Mock(return_value=created_epoch)

    def _history(limit=1, oldest_first=True):
        async def _gen():
            if history_raises:
                raise RuntimeError("history unavailable")
            ordered = list(messages) if not oldest_first else list(reversed(messages))
            for message in ordered[:limit]:
                yield message
        return _gen()

    channel.history = _history

    async def _send(*args, **kwargs):
        sent = _fake_message(time.time(), author_id=bot_id, bot=True)
        messages.insert(0, sent)
        return sent

    channel.send = AsyncMock(side_effect=_send)
    channel.delete = AsyncMock()
    return channel


# ── Pure helpers ──────────────────────────────────────────────────────────────

def test_is_inactive_ticket_boundaries():
    assert is_inactive_ticket(0, 72 * 3600, 72) is True
    assert is_inactive_ticket(0, 72 * 3600 - 1, 72) is False
    assert is_inactive_ticket(0, 10 ** 9, 0) is False  # 0 disables
    assert is_inactive_ticket(None, 10 ** 9, 72) is False
    assert is_inactive_ticket("bad", 10 ** 9, 72) is False


def test_last_activity_from_history_and_fail_closed():
    channel = _fake_channel(last_activity_epoch=1234.0, created_epoch=100.0)
    assert asyncio.run(_channel_last_activity_epoch(channel)) == 1234.0

    empty = _fake_channel(created_epoch=100.0)
    assert asyncio.run(_channel_last_activity_epoch(empty)) == 100.0

    broken = _fake_channel(history_raises=True, created_epoch=100.0)
    assert asyncio.run(_channel_last_activity_epoch(broken)) is None


def test_last_activity_skips_bot_warning_and_pin_messages():
    # Newest-first: bot warning (bot flag), bot pin (bot id only),
    # then the last human message. Bot messages must not reset
    # the inactivity clock.
    channel = _fake_channel(created_epoch=100.0, messages=[
        _fake_message(3000.0, author_id=9999, bot=True),
        _fake_message(2900.0, author_id=9999, bot=False),
        _fake_message(2000.0, author_id=111, bot=False),
        _fake_message(1000.0, author_id=111, bot=False),
    ])
    assert asyncio.run(_channel_last_activity_epoch(channel)) == 2000.0
    assert asyncio.run(
        _channel_last_activity_epoch(channel, bot_id=9999)) == 2000.0

    # Bot-only history falls back to channel creation, like empty.
    bot_only = _fake_channel(created_epoch=100.0, messages=[
        _fake_message(3000.0, author_id=9999, bot=True)])
    assert asyncio.run(_channel_last_activity_epoch(bot_only)) == 100.0


# ── Real Database accessors ───────────────────────────────────────────────────

def test_database_depth_settings_new_defaults_and_legacy_row():
    db, calls, state = _db_with_database_stub()
    state["fetchone"] = None
    assert asyncio.run(db.get_ticket_depth_settings("999")) == {
        "rating_enabled": True, "reminder_hours": 0,
        "autoclose_hours": 0, "autoclose_grace_hours": 24}

    # Legacy 2-column dict row: new fields fall back to their defaults,
    # and a stored rating_enabled=0 must read back as False.
    state["fetchone"] = {"rating_enabled": 0, "reminder_hours": 24}
    settings = asyncio.run(db.get_ticket_depth_settings("999"))
    assert settings["rating_enabled"] is False
    assert settings["autoclose_hours"] == 0
    assert settings["autoclose_grace_hours"] == 24

    # Full 4-column tuple row.
    state["fetchone"] = (1, 24, 72, 12)
    assert asyncio.run(db.get_ticket_depth_settings("999")) == {
        "rating_enabled": True, "reminder_hours": 24,
        "autoclose_hours": 72, "autoclose_grace_hours": 12}

    # Sentinel merge: only autoclose_hours named -> the rest keep values.
    asyncio.run(db.set_ticket_depth_settings("999", autoclose_hours=48))
    assert calls["execute"][0][1] == ("999", 1, 24, 48, 12)


def test_database_pre_form_and_autoclose_reminder_accessors():
    db, calls, state = _db_with_database_stub()
    state["fetchone"] = {"form_id": "onboarding"}
    assert asyncio.run(db.get_ticket_pre_form("999", "777")) == "onboarding"
    assert asyncio.run(db.get_ticket_pre_form("999", None)) is None

    asyncio.run(db.set_ticket_pre_form("999", "777", "onboarding"))
    assert "INSERT OR REPLACE INTO ticket_pre_forms" in calls["execute"][0][0]
    assert calls["execute"][0][1] == ("999", "777", "onboarding")
    asyncio.run(db.set_ticket_pre_form("999", "777", None))
    assert calls["execute"][1][0].startswith("DELETE FROM ticket_pre_forms")

    state["fetchone"] = {"ticket_id": "T-1"}
    assert asyncio.run(
        db.record_ticket_autoclose_reminder("999", "T-1", "555", 1.0)) is False
    executed_before = len(calls["execute"])
    state["fetchone"] = None
    assert asyncio.run(
        db.record_ticket_autoclose_reminder("999", "T-1", "555", 2.0)) is True
    assert len(calls["execute"]) == executed_before + 1
    assert "ticket_autoclose_reminders" in calls["execute"][-1][0]

    assert TABLE_PRIMARY_KEYS["ticket_pre_forms"] == ["guild_id", "category_id"]
    assert TABLE_PRIMARY_KEYS["ticket_autoclose_reminders"] == ["guild_id", "ticket_id"]


def test_ensure_ticket_g9r_tables_swallows_00955():
    db, calls, state = _db_with_database_stub()

    async def boom(query, *args):
        raise RuntimeError("ORA-00955: name is already used")

    db.execute = boom
    asyncio.run(db._ensure_ticket_g9r_tables())  # must not raise


# ── Pre-form loading ──────────────────────────────────────────────────────────

def test_load_pre_form_variants():
    stub = StubG9RDB()
    # No binding -> plain opening flow.
    assert asyncio.run(_load_ticket_pre_form(stub, "999", "777")) is None
    # Plain mock DB without the accessor -> plain opening flow.
    assert asyncio.run(_load_ticket_pre_form(Mock(), "999", "777")) is None

    stub.pre_forms[("999", "777")] = "onboarding"
    stub.forms["onboarding"] = {
        "title": "Onboarding", "questions": [f"Q{i}" for i in range(7)]}
    loaded = asyncio.run(_load_ticket_pre_form(stub, "999", "777"))
    assert loaded["title"] == "Onboarding"
    assert loaded["questions"] == [f"Q{i}" for i in range(5)]  # modal cap

    # Bound form deleted from the forms engine -> plain opening flow.
    stub.forms.clear()
    assert asyncio.run(_load_ticket_pre_form(stub, "999", "777")) is None

    # Bound form without questions -> plain opening flow.
    stub.forms["onboarding"] = {"title": "Empty", "questions": []}
    assert asyncio.run(_load_ticket_pre_form(stub, "999", "777")) is None


# ── Opening flow ──────────────────────────────────────────────────────────────

def _open_interaction(stub, *, user_id=111):
    guild = Mock()
    guild.id = 999
    category = Mock()
    guild.get_channel = Mock(return_value=category)
    interaction = Mock()
    interaction.guild = guild
    interaction.user.id = user_id
    interaction.response.send_modal = AsyncMock()
    cog = SimpleNamespace(bot=SimpleNamespace(db=stub))
    settings = {
        "category_id": "777", "support_role_id": None,
        "ticket_counter": 41,
    }
    return cog, guild, category, interaction, settings


def test_open_with_pre_form_shows_pre_form_modal_first():
    stub = StubG9RDB()
    stub.pre_forms[("999", "777")] = "onboarding"
    stub.forms["onboarding"] = {"title": "Onboarding", "questions": ["Adın?"]}
    cog, guild, category, interaction, settings = _open_interaction(stub)

    async def fake_fetchone(query, *args):
        return settings

    stub.fetchone = fake_fetchone
    view = TicketOpenView(cog)
    asyncio.run(view.open_ticket.callback(interaction))
    modal = interaction.response.send_modal.await_args.args[0]
    assert isinstance(modal, TicketPreFormModal)
    assert modal.questions == ["Adın?"]


def test_open_without_pre_form_keeps_reason_modal():
    stub = StubG9RDB()  # nothing bound: historical flow, unchanged
    cog, guild, category, interaction, settings = _open_interaction(stub)

    async def fake_fetchone(query, *args):
        return settings

    stub.fetchone = fake_fetchone
    view = TicketOpenView(cog)
    asyncio.run(view.open_ticket.callback(interaction))
    modal = interaction.response.send_modal.await_args.args[0]
    assert isinstance(modal, TicketReasonModal)
    assert modal.pre_form_answers == []


def test_pre_form_chain_carries_answers_to_reason_modal():
    stub = StubG9RDB()
    cog, guild, category, interaction, _ = _open_interaction(stub)
    pre_form = {"form_id": "onboarding", "title": "Onboarding",
                "questions": ["Adın?", "Sorunun ne?"]}
    modal = TicketPreFormModal(cog, guild, category, [], [], [], 41,
                               pre_form, locale="en")
    modal.inputs = [SimpleNamespace(value="Ada"),
                    SimpleNamespace(value="Yardım lazım")]
    interaction.response.defer = AsyncMock()
    interaction.followup.send = AsyncMock()
    asyncio.run(modal.on_submit(interaction))

    view = interaction.followup.send.await_args.kwargs["view"]
    assert isinstance(view, TicketPreFormContinueView)
    assert view.answers == [("Adın?", "Ada"), ("Sorunun ne?", "Yardım lazım")]

    # A different user cannot continue someone else's opening.
    other = Mock()
    other.user.id = 999
    other.response.send_message = AsyncMock()
    assert asyncio.run(view.interaction_check(other)) is False
    other.response.send_message.assert_awaited_once()

    # The owner continues into the reason modal with answers attached.
    cont_ix = Mock()
    cont_ix.user.id = 111
    cont_ix.response.send_modal = AsyncMock()
    asyncio.run(view.continue_to_reason.callback(cont_ix))
    reason_modal = cont_ix.response.send_modal.await_args.args[0]
    assert isinstance(reason_modal, TicketReasonModal)
    assert reason_modal.pre_form_answers == view.answers
    assert reason_modal.pre_form_title == "Onboarding"


def test_reason_modal_posts_pre_form_answers_into_channel():
    stub = StubG9RDB()
    stub.open_rows = []

    async def fake_fetchall(query, *args):
        return []

    stub.fetchall = fake_fetchall
    ticket_channel = Mock()
    ticket_channel.id = 555
    ticket_channel.mention = "<#555>"
    ticket_channel.send = AsyncMock()
    guild = Mock()
    guild.id = 999
    guild.me = Mock()
    guild.create_text_channel = AsyncMock(return_value=ticket_channel)
    cog = SimpleNamespace(bot=SimpleNamespace(db=stub))
    modal = TicketReasonModal(
        cog, guild, Mock(name="cat"), [], [], [], 41, locale="en",
        pre_form_answers=[("Adın?", "Ada")], pre_form_title="Onboarding")
    modal.reason = SimpleNamespace(value="yardım")

    interaction = Mock()
    interaction.user.id = 111
    interaction.user.name = "ada"
    interaction.user.mention = "<@111>"
    interaction.user.display_avatar.url = "http://x/y.png"
    interaction.response.defer = AsyncMock()
    interaction.followup.send = AsyncMock()
    asyncio.run(modal.on_submit(interaction))

    assert ticket_channel.send.await_count == 2
    answers_embed = ticket_channel.send.await_args_list[1].kwargs["embed"]
    assert "Onboarding" in answers_embed.title
    assert answers_embed.fields[0].name == "Adın?"
    assert answers_embed.fields[0].value == "Ada"


# ── Auto-close narrative ──────────────────────────────────────────────────────

def _autoclose_setup(*, idle_hours, autoclose=72, grace=24):
    stub = StubG9RDB()
    stub.settings["999"] = {
        "rating_enabled": True, "reminder_hours": 0,
        "autoclose_hours": autoclose, "autoclose_grace_hours": grace}
    now = time.time()
    channel = _fake_channel(last_activity_epoch=now - idle_hours * 3600,
                            created_epoch=now - 500 * 3600)
    stub.open_rows = [{
        "channel_id": "555", "guild_id": "999", "ticket_id": "T-42",
        "owner_id": "111", "reason": "yardım",
    }]
    owner = Mock()
    owner.send = AsyncMock()
    guild = Mock()
    guild.id = 999
    guild.name = "TestGuild"
    guild.icon = None
    guild.me = SimpleNamespace(id=9999)
    guild.get_channel = Mock(return_value=channel)
    guild.get_member = Mock(return_value=owner)
    bot = Mock()
    bot.db = stub
    bot.get_guild = Mock(return_value=guild)
    cog = Tickets(bot)
    return stub, cog, guild, channel, owner


def test_autoclose_warns_once_then_closes_after_grace_with_archive():
    stub, cog, guild, channel, owner = _autoclose_setup(idle_hours=200)
    with patch("Commands.tickets.asyncio.sleep", AsyncMock()):
        # Pass 1: warning only, never a close on the warning pass.
        # The fake send appends the bot warning to history, exactly
        # like real Discord would show it on the next pass.
        asyncio.run(cog._autoclose_inactive_tickets())
        assert channel.send.await_count == 1
        assert "72" in channel.send.await_args.args[0]
        channel.delete.assert_not_awaited()
        assert stub.archive == {}
        assert channel.test_messages[0].author.bot is True

        # Pass 2 immediately: 200h idle already exceeds 72+24, but
        # grace runs from the warning timestamp, so no close yet
        # (and the bot warning in history neither resets the clock
        # nor earns a second warning).
        asyncio.run(cog._autoclose_inactive_tickets())
        channel.delete.assert_not_awaited()
        assert stub.archive == {}
        assert channel.send.await_count == 1

        # Simulate grace elapsing since the warning: warned 25h ago
        # (> 24h grace), last human message 200h ago. The bot
        # warning sits newest in history and must be skipped.
        warned_at = time.time() - 25 * 3600
        stub.autoclose_reminders[("999", "T-42")] = warned_at
        channel.test_messages[0].created_at.timestamp.return_value = warned_at

        # Pass 3: grace from warning elapsed -> closed/archived/reaped.
        asyncio.run(cog._autoclose_inactive_tickets())
        assert ("999", "T-42") in stub.archive
        row = stub.archive[("999", "T-42")]
        assert row["owner_id"] == "111"
        assert row["closer_id"] == "9999"  # the bot itself
        assert row["reason"] == "yardım"
        channel.delete.assert_awaited_once()
        assert any("status='closed'" in q for q, _ in stub.executed)
        kinds = [e["event_type"] for e in stub.log_events]
        assert "ticket_close" in kinds


def test_autoclose_warning_never_repeats_and_grace_not_reached():
    stub, cog, guild, channel, owner = _autoclose_setup(idle_hours=80)
    with patch("Commands.tickets.asyncio.sleep", AsyncMock()):
        asyncio.run(cog._autoclose_inactive_tickets())
        asyncio.run(cog._autoclose_inactive_tickets())
        asyncio.run(cog._autoclose_inactive_tickets())
        assert channel.send.await_count == 1  # exactly one warning
        channel.delete.assert_not_awaited()   # 80h < 72+24: stays open
        assert stub.archive == {}


def test_autoclose_fresh_activity_resets_the_clock_and_rearms_warning():
    stub, cog, guild, channel, owner = _autoclose_setup(idle_hours=200)
    with patch("Commands.tickets.asyncio.sleep", AsyncMock()):
        asyncio.run(cog._autoclose_inactive_tickets())
        assert channel.send.await_count == 1
        assert ("999", "T-42") in stub.autoclose_reminders

        # A human reply lands after the warning: no close, and the
        # warning claim is cleared (new silence episode).
        reply = _fake_message(time.time() + 1, author_id=111, bot=False)
        channel.test_messages.insert(0, reply)
        asyncio.run(cog._autoclose_inactive_tickets())
        channel.delete.assert_not_awaited()
        assert stub.archive == {}
        assert channel.send.await_count == 1  # no second warning yet
        assert ("999", "T-42") not in stub.autoclose_reminders

        # The reply goes silent again for 100h (time travel via the
        # fake timestamp): a fresh warning is sent for the new
        # episode, and still no close on the warning pass.
        reply.created_at.timestamp.return_value = time.time() - 100 * 3600
        asyncio.run(cog._autoclose_inactive_tickets())
        channel.delete.assert_not_awaited()
        assert stub.archive == {}
        assert channel.send.await_count == 2  # second episode warned
        assert ("999", "T-42") in stub.autoclose_reminders


def test_autoclose_disabled_by_default_and_unknown_activity_safe():
    # Default guild: autoclose_hours=0 -> pass is a no-op.
    stub, cog, guild, channel, owner = _autoclose_setup(idle_hours=5000,
                                                        autoclose=0)
    asyncio.run(cog._autoclose_inactive_tickets())
    assert channel.send.await_count == 0
    assert stub.archive == {}

    # Enabled but history is broken: unknown activity never closes.
    stub2, cog2, guild2, channel2, owner2 = _autoclose_setup(idle_hours=5000)
    channel2.history = _fake_channel(history_raises=True).history
    asyncio.run(cog._autoclose_inactive_tickets())
    assert channel2.send.await_count == 0
    channel2.delete.assert_not_awaited()
    assert stub2.archive == {}


# ── Commands ──────────────────────────────────────────────────────────────────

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


def test_autoclose_and_preform_commands():
    stub = StubG9RDB()
    stub.forms["onboarding"] = {"title": "Onboarding", "questions": ["Adın?"]}
    cog, bot = _cog_with_stub(stub)

    ctx = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_autoclose_setting.callback(cog, ctx, 72, 24))
    assert stub.settings["999"]["autoclose_hours"] == 72
    assert stub.settings["999"]["autoclose_grace_hours"] == 24

    # Invalid values rejected without writing.
    ctx2 = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_autoclose_setting.callback(cog, ctx2, 99999, 24))
    assert stub.settings["999"]["autoclose_hours"] == 72

    # Non-staff rejected.
    ctx3 = _fake_ctx(bot, staff=False)
    asyncio.run(cog.ticket_autoclose_setting.callback(cog, ctx3, 1, 1))
    assert stub.settings["999"]["autoclose_hours"] == 72

    # 0 disables.
    ctx4 = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_autoclose_setting.callback(cog, ctx4, 0, 24))
    assert stub.settings["999"]["autoclose_hours"] == 0

    # Pre-form bind / clear / unknown form / non-staff.
    ctx5 = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_preform_setting.callback(cog, ctx5, "onboarding"))
    assert stub.pre_forms[("999", "777")] == "onboarding"

    ctx6 = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_preform_setting.callback(cog, ctx6, "missing"))
    assert stub.pre_forms[("999", "777")] == "onboarding"

    ctx7 = _fake_ctx(bot, staff=False)
    asyncio.run(cog.ticket_preform_setting.callback(cog, ctx7, "off"))
    assert stub.pre_forms[("999", "777")] == "onboarding"

    ctx8 = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_preform_setting.callback(cog, ctx8, "off"))
    assert ("999", "777") not in stub.pre_forms


def test_preform_command_requires_ticket_category():
    stub = StubG9RDB()
    stub.ticket_category_id = None
    stub.forms["onboarding"] = {"title": "Onboarding", "questions": ["Adın?"]}
    cog, bot = _cog_with_stub(stub)
    ctx = _fake_ctx(bot, staff=True)
    asyncio.run(cog.ticket_preform_setting.callback(cog, ctx, "onboarding"))
    assert stub.pre_forms == {}


# ── Locale parity ─────────────────────────────────────────────────────────────

EXPECTED_G9R_KEYS = {
    "autoclose_closer", "autoclose_closed_message", "autoclose_grace_param",
    "autoclose_hours_param", "autoclose_invalid_body", "autoclose_invalid_title",
    "autoclose_log_closed", "autoclose_warning_message",
    "cmd_autoclose_description", "cmd_preform_description",
    "depth_autoclose_disabled", "depth_autoclose_set",
    "depth_autoclose_set_title", "preform_answers_title",
    "preform_cleared_body", "preform_continue_body", "preform_continue_button",
    "preform_form_param", "preform_no_category_body",
    "preform_no_category_title", "preform_not_found_body",
    "preform_not_found_title", "preform_only_owner", "preform_set_body",
    "preform_set_title",
}


def test_locale_keys_present_sorted_with_matching_placeholders():
    catalogues = {}
    for lang in ("en", "tr", "de", "fr"):
        with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
                  encoding="utf-8") as fh:
            catalogue = json.load(fh)["ticket"]
        catalogues[lang] = catalogue
        keys = list(catalogue.keys())
        assert keys == sorted(keys), f"{lang} ticket keys out of order"
    for key in EXPECTED_G9R_KEYS:
        for lang, catalogue in catalogues.items():
            assert key in catalogue, f"{lang} missing ticket.{key}"
            assert catalogue[key].strip(), f"{lang} empty ticket.{key}"
        sets = {
            lang: set(re.findall(r"\{(\w+)\}", catalogues[lang][key]))
            for lang in catalogues
        }
        assert len({frozenset(s) for s in sets.values()}) == 1, (key, sets)
