"""Persistent suggestion vote counter tests (GAP-G5R).

Pins the G5 remainder: 👍/👎 reactions increment/decrement persistent
per-suggestion counters (one vote per member, double votes rejected),
the live tally rewrites the board card, the counters survive a new cog
instance over the same DB store (restart), and the final tally at
decision time is identical on the board card, the author DM and the
decision-log embed.
"""
import asyncio
import json
import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for path in (PROJECT_ROOT, os.path.dirname(__file__)):
    if path not in sys.path:
        sys.path.insert(0, path)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)

import discord  # noqa: E402

from Commands.suggestions import Suggestions, _suggestion_embed, _vote_count_line  # noqa: E402
from core.suggestion_votes import (  # noqa: E402
    apply_outcome,
    emoji_choice,
    parse_counts_row,
    vote_decision,
)

GUILD_ID = 3001
BOARD_ID = 555
LOG_ID = 999
MESSAGE_ID = 12345
BOT_ID = 9999


def run(coro):
    return asyncio.run(coro)


# -- pure policy ----------------------------------------------------------


def test_emoji_choice_mapping():
    assert emoji_choice("👍") == "yes"
    assert emoji_choice("👎") == "no"
    assert emoji_choice("❤️") is None
    assert emoji_choice(None) is None
    assert emoji_choice(SimpleNamespace(name="👍")) == "yes"


def test_vote_decision_matrix():
    # add: fresh vote counts, duplicate is already, opposite is rejected
    assert vote_decision(None, "add", "yes") == "counted"
    assert vote_decision("yes", "add", "yes") == "already"
    assert vote_decision("yes", "add", "no") == "rejected"
    assert vote_decision("no", "add", "yes") == "rejected"
    # remove: only the recorded choice withdraws
    assert vote_decision("yes", "remove", "yes") == "removed"
    assert vote_decision("yes", "remove", "no") == "ignored"
    assert vote_decision(None, "remove", "yes") == "ignored"
    # garbage in, ignored out
    assert vote_decision(None, "add", "maybe") == "ignored"
    assert vote_decision(None, "explode", "yes") == "ignored"
    assert vote_decision("bogus", "add", "yes") == "counted"


def test_apply_outcome_floors_at_zero():
    assert apply_outcome(0, 0, "counted", "yes") == (1, 0)
    assert apply_outcome(0, 0, "counted", "no") == (0, 1)
    assert apply_outcome(2, 3, "removed", "no") == (2, 2)
    assert apply_outcome(0, 0, "removed", "yes") == (0, 0)  # never negative
    assert apply_outcome(2, 3, "rejected", "yes") == (2, 3)
    assert apply_outcome(2, 3, "already", "yes") == (2, 3)


def test_parse_counts_row_shapes():
    assert parse_counts_row(None) == (0, 0)
    assert parse_counts_row({"yes_count": 4, "no_count": 2}) == (4, 2)
    assert parse_counts_row((4, 2)) == (4, 2)
    assert parse_counts_row((None, None)) == (0, 0)


def test_vote_count_line_per_locale():
    assert "3" in _vote_count_line("en", (3, 1)) and "1" in _vote_count_line("en", (3, 1))
    for loc in ("tr", "de", "fr"):
        line = _vote_count_line(loc, (3, 1))
        assert "3" in line and "1" in line


# -- Database accessors (stubbed fetch/execute) ---------------------------


def _bare_db():
    from core.database import Database

    db = Database.__new__(Database)
    db.execute = AsyncMock()
    return db


def test_cast_vote_counted_writes_vote_row_and_increments():
    db = _bare_db()
    db.get_suggestion_vote_counts = AsyncMock(return_value=(2, 1))
    db._fetch_suggestion_vote_choice = AsyncMock(return_value=None)
    db._write_suggestion_vote_counts = AsyncMock()

    outcome, yes, no = run(db.cast_suggestion_vote(GUILD_ID, 7, 42, "yes"))

    assert (outcome, yes, no) == ("counted", 3, 1)
    sql = db.execute.await_args.args[0]
    assert "INSERT INTO suggestion_votes" in sql
    assert db.execute.await_args.args[1:] == (str(GUILD_ID), 7, "42", "yes")
    db._write_suggestion_vote_counts.assert_awaited_once_with(GUILD_ID, 7, 3, 1)


def test_cast_vote_double_and_opposite_are_rejected_without_writes():
    for existing, expected in (("yes", "already"), ("no", "rejected")):
        db = _bare_db()
        db.get_suggestion_vote_counts = AsyncMock(return_value=(5, 5))
        db._fetch_suggestion_vote_choice = AsyncMock(return_value=existing)
        db._write_suggestion_vote_counts = AsyncMock()

        outcome, yes, no = run(db.cast_suggestion_vote(GUILD_ID, 7, 42, "yes"))

        assert (outcome, yes, no) == (expected, 5, 5)
        db.execute.assert_not_called()
        db._write_suggestion_vote_counts.assert_not_called()


def test_remove_vote_matching_deletes_and_decrements_only():
    db = _bare_db()
    db.get_suggestion_vote_counts = AsyncMock(return_value=(4, 2))
    db._fetch_suggestion_vote_choice = AsyncMock(return_value="no")
    db._write_suggestion_vote_counts = AsyncMock()

    outcome, yes, no = run(db.remove_suggestion_vote(GUILD_ID, 7, 42, "no"))

    assert (outcome, yes, no) == ("removed", 4, 1)
    assert "DELETE FROM suggestion_votes" in db.execute.await_args.args[0]
    db._write_suggestion_vote_counts.assert_awaited_once_with(GUILD_ID, 7, 4, 1)

    db2 = _bare_db()
    db2.get_suggestion_vote_counts = AsyncMock(return_value=(4, 2))
    db2._fetch_suggestion_vote_choice = AsyncMock(return_value="yes")
    db2._write_suggestion_vote_counts = AsyncMock()
    outcome, yes, no = run(db2.remove_suggestion_vote(GUILD_ID, 7, 42, "no"))
    assert (outcome, yes, no) == ("ignored", 4, 2)
    db2.execute.assert_not_called()


def test_write_counts_insert_then_update():
    db = _bare_db()
    db.fetchone = AsyncMock(return_value=None)
    run(db._write_suggestion_vote_counts(GUILD_ID, 7, 1, 0))
    assert "INSERT INTO suggestion_vote_counts" in db.execute.await_args.args[0]

    db2 = _bare_db()
    db2.fetchone = AsyncMock(return_value={"yes_count": 1})
    run(db2._write_suggestion_vote_counts(GUILD_ID, 7, 2, 0))
    assert "UPDATE suggestion_vote_counts" in db2.execute.await_args.args[0]
    assert db2.execute.await_args.args[1:] == (2, 0, str(GUILD_ID), 7)


def test_ensure_vote_tables_creates_both_and_never_raises():
    async def scenario(side_effects):
        db = _bare_db()
        db.execute = AsyncMock(side_effect=side_effects)
        await db._ensure_suggestion_vote_tables()
        return db

    db = run(scenario([None, None]))
    sqls = [call.args[0] for call in db.execute.await_args_list]
    assert any("suggestion_vote_counts" in s for s in sqls)
    assert any("suggestion_votes" in s for s in sqls)

    # ORA-00955 swallowed; any other failure logged, never raised
    run(scenario([Exception("ORA-00955: name is already used"), RuntimeError("boom")]))


# -- listener integration ---------------------------------------------------


class FakeVoteDB:
    """In-memory DB double implementing the vote accessors via the pure policy."""

    def __init__(self, row):
        self.row = row
        self.votes = {}   # (suggestion_id, user_id) -> choice
        self.counts = {}  # suggestion_id -> (yes, no)
        self.cast_calls = []

    async def fetchone(self, sql, *args):
        if "FROM suggestions" in sql:
            if self.row is None:
                return None
            # the real query keys by (guild_id, message_id)
            if len(args) >= 2 and str(args[1]) != str(self.row.get("message_id", MESSAGE_ID)):
                return None
            return self.row
        return None

    async def cast_suggestion_vote(self, guild_id, suggestion_id, user_id, choice):
        self.cast_calls.append(("add", user_id, choice))
        key = (suggestion_id, str(user_id))
        outcome = vote_decision(self.votes.get(key), "add", choice)
        yes, no = self.counts.get(suggestion_id, (0, 0))
        yes, no = apply_outcome(yes, no, outcome, choice)
        if outcome == "counted":
            self.votes[key] = choice
            self.counts[suggestion_id] = (yes, no)
        return outcome, yes, no

    async def remove_suggestion_vote(self, guild_id, suggestion_id, user_id, choice):
        self.cast_calls.append(("remove", user_id, choice))
        key = (suggestion_id, str(user_id))
        outcome = vote_decision(self.votes.get(key), "remove", choice)
        yes, no = self.counts.get(suggestion_id, (0, 0))
        yes, no = apply_outcome(yes, no, outcome, choice)
        if outcome == "removed":
            del self.votes[key]
            self.counts[suggestion_id] = (yes, no)
        return outcome, yes, no

    async def get_suggestion_vote_counts(self, guild_id, suggestion_id):
        return self.counts.get(suggestion_id, (0, 0))


def _listener_env(row=None, db=None):
    if row is None:
        row = {
            "suggestion_id": 7,
            "status": "pending",
            "text": "bir oneri metni",
            "author_id": "42",
            "reason": "",
        }
    fake_db = db if db is not None else FakeVoteDB(row)

    message = MagicMock()
    message.edit = AsyncMock()
    message.remove_reaction = AsyncMock()
    author = MagicMock()
    author.id = 42
    author.name = "oneri-sahibi"
    author.mention = "<@42>"
    author.display_avatar = SimpleNamespace(url=None)
    guild = MagicMock()
    guild.get_member.return_value = author
    message.guild = guild

    channel = MagicMock()
    channel.guild = guild
    channel.fetch_message = AsyncMock(return_value=message)

    bot = SimpleNamespace(
        db=fake_db,
        user=SimpleNamespace(id=BOT_ID),
        get_channel=lambda chan_id: channel if int(chan_id) == BOARD_ID else None,
        fetch_channel=AsyncMock(return_value=channel),
    )
    cog = Suggestions.__new__(Suggestions)
    cog.bot = bot
    cog.category = "Genel Araçlar"
    cog.category_emoji = "💡"
    return cog, fake_db, message, channel, author


def _payload(user_id=100, emoji="👍", guild_id=GUILD_ID, message_id=MESSAGE_ID, bot_flag=False):
    return SimpleNamespace(
        guild_id=guild_id,
        channel_id=BOARD_ID,
        message_id=message_id,
        user_id=user_id,
        emoji=emoji,
        member=SimpleNamespace(id=user_id, bot=bot_flag),
    )


def _last_card_vote_value(message):
    embed = message.edit.await_args.kwargs["embed"]
    values = {f.name: f.value for f in embed.fields}
    return values


def test_listener_counts_increment_decrement_and_rejects_double_vote():
    cog, db, message, _channel, _author = _listener_env()

    # user 100 votes yes -> counted, live card shows 1/0
    run(cog.on_raw_reaction_add(_payload(100, "👍")))
    assert db.counts[7] == (1, 0)
    message.edit.assert_awaited()
    assert "1" in str(_last_card_vote_value(message).values())

    edits_after_first = message.edit.await_count
    # same user, opposite emoji -> rejected, reaction removed, no new edit
    run(cog.on_raw_reaction_add(_payload(100, "👎")))
    assert db.counts[7] == (1, 0)
    message.remove_reaction.assert_awaited_once()
    assert message.edit.await_count == edits_after_first

    # duplicate yes -> already, still no edit
    run(cog.on_raw_reaction_add(_payload(100, "👍")))
    assert db.counts[7] == (1, 0)
    assert message.edit.await_count == edits_after_first

    # another member votes no -> counted
    run(cog.on_raw_reaction_add(_payload(101, "👎")))
    assert db.counts[7] == (1, 1)

    # removing the non-recorded emoji is ignored
    run(cog.on_raw_reaction_remove(_payload(100, "👎")))
    assert db.counts[7] == (1, 1)

    # removing the recorded yes decrements and rewrites the card
    run(cog.on_raw_reaction_remove(_payload(100, "👍")))
    assert db.counts[7] == (0, 1)
    fields = _last_card_vote_value(message)
    joined = " ".join(str(v) for v in fields.values())
    assert "0" in joined and "1" in joined

    # removing again is ignored (no negative counters)
    run(cog.on_raw_reaction_remove(_payload(100, "👍")))
    assert db.counts[7] == (0, 1)


def test_listener_inert_cases():
    cog, db, message, _channel, _author = _listener_env()

    run(cog.on_raw_reaction_add(_payload(100, "👍", guild_id=None)))       # DM
    run(cog.on_raw_reaction_add(_payload(100, "❤️")))                      # wrong emoji
    run(cog.on_raw_reaction_add(_payload(BOT_ID, "👍")))                   # bot's seeded vote
    run(cog.on_raw_reaction_add(_payload(200, "👍", bot_flag=True)))       # bot member
    run(cog.on_raw_reaction_add(_payload(100, "👍", message_id=999999)))   # not a suggestion card
    assert db.cast_calls == []
    message.edit.assert_not_called()


def test_listener_unknown_message_and_decided_suggestion_are_inert():
    # unknown suggestion message: fetchone returns None
    cog, db, message, _channel, _author = _listener_env(db=FakeVoteDB(None))
    run(cog.on_raw_reaction_add(_payload(100, "👍")))
    assert db.cast_calls == []
    message.edit.assert_not_called()

    # decided suggestion: tally frozen, accessor never called
    decided = {
        "suggestion_id": 7, "status": "approved", "text": "x",
        "author_id": "42", "reason": "",
    }
    cog2, db2, message2, _c, _a = _listener_env(row=decided)
    run(cog2.on_raw_reaction_add(_payload(100, "👍")))
    assert db2.cast_calls == []
    message2.edit.assert_not_called()


def test_listener_magicmock_db_stays_inert():
    mock_db = MagicMock()  # no coroutine vote accessors
    mock_db.fetchone = AsyncMock()
    cog, _db, message, _channel, _author = _listener_env(db=mock_db)
    run(cog.on_raw_reaction_add(_payload(100, "👍")))
    mock_db.fetchone.assert_not_called()
    message.edit.assert_not_called()


def test_counts_survive_new_cog_instance_over_same_db():
    cog, db, _message, _channel, _author = _listener_env()
    run(cog.on_raw_reaction_add(_payload(100, "👍")))
    run(cog.on_raw_reaction_add(_payload(101, "👍")))

    # simulated restart: brand-new cog + bot shell, same DB store
    cog2, db2, message2, _c, _a = _listener_env(db=db)
    assert db2 is db
    run(cog2.on_raw_reaction_add(_payload(102, "👎")))
    assert run(db.get_suggestion_vote_counts(GUILD_ID, 7)) == (2, 1)
    joined = " ".join(
        str(v) for v in _last_card_vote_value(message2).values()
    )
    assert "2" in joined and "1" in joined


# -- decision-time consistency (card == DM == log) --------------------------


def _decision_env(counts):
    board = MagicMock()
    board.mention = "#oneriler"
    board_message = MagicMock()
    board_message.edit = AsyncMock()
    board.fetch_message = AsyncMock(return_value=board_message)

    log_chan = MagicMock()
    log_chan.send = AsyncMock()

    def _get_channel(chan_id):
        return log_chan if int(chan_id) == LOG_ID else board

    db = MagicMock()
    db.fetchone = AsyncMock(side_effect=[
        {"message_id": str(MESSAGE_ID), "author_id": "42",
         "text": "bir oneri metni", "status": "pending", "reason": ""},
        {"channel_id": str(BOARD_ID), "log_channel_id": str(LOG_ID)},
    ])
    db.execute = AsyncMock()
    db.get_suggestion_vote_counts = AsyncMock(return_value=counts)

    bot = SimpleNamespace(user=None, db=db)
    cog = Suggestions.__new__(Suggestions)
    cog.bot = bot

    author = MagicMock()
    author.id = 42
    author.name = "oneri-sahibi"
    author.mention = "<@42>"
    author.send = AsyncMock()
    author.display_avatar = SimpleNamespace(url=None)

    guild = MagicMock()
    guild.get_channel.side_effect = _get_channel
    guild.get_member.return_value = author

    ctx = SimpleNamespace(
        bot=bot, guild=guild,
        author=SimpleNamespace(id=7, mention="<@7>"),
        send=AsyncMock(), prefix="f!",
    )
    return cog, ctx, db, board_message, author, log_chan


def test_decision_tally_identical_on_card_dm_and_log():
    cog, ctx, db, board_message, author, log_chan = _decision_env((3, 1))
    run(cog._update_status(
        ctx, 7, "approved", discord.Color.green(), "✅ Onaylandı", "not"
    ))

    def tally(embed):
        for field in embed.fields:
            if "👍" in str(field.value) and "👎" in str(field.value):
                return str(field.value)
        return None

    card_embed = board_message.edit.await_args.kwargs["embed"]
    dm_embed = author.send.await_args.kwargs["embed"]
    log_embed = log_chan.send.await_args.kwargs["embed"]

    card_tally = tally(card_embed)
    assert card_tally is not None and "3" in card_tally and "1" in card_tally
    assert tally(dm_embed) == card_tally
    assert tally(log_embed) == card_tally


def test_card_embed_without_votes_keeps_static_hint():
    embed = _suggestion_embed(1, "metin", None, locale="en")
    values = " ".join(str(f.value) for f in embed.fields)
    assert "support" in values  # legacy card_vote_line
    embed2 = _suggestion_embed(1, "metin", None, locale="en", votes=(2, 5))
    values2 = " ".join(str(f.value) for f in embed2.fields)
    assert "2" in values2 and "5" in values2


# -- locales ------------------------------------------------------------------


def test_vote_locale_keys_parity_alphabetical_placeholders():
    for loc in ("en", "tr", "de", "fr"):
        path = os.path.join(PROJECT_ROOT, "locales", f"{loc}.json")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        block = data["suggestions"]
        assert block["field_votes"]
        line = block["vote_count_line"]
        assert "{yes}" in line and "{no}" in line
        keys = list(block.keys())
        assert keys == sorted(keys), f"{loc} suggestions block not alphabetical"
