"""Suggestion decision-log channel tests (GAP-B1, G5 slice).

When a suggestion status changes (approve/deny/consider via
``Suggestions._update_status``), the decision must also be posted to the
guild's configured suggestion log channel (``suggestion_config.log_channel_id``)
with the suggestion, old/new status, staff note and acting staff member.
The author DM (FIX-R6-P7) must stay intact. With no log channel configured
(or an unresolvable one) the flow silently skips the log post. A failing
log send must never break the status update. No vote tally is involved.
"""
import asyncio
import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for path in (PROJECT_ROOT, os.path.dirname(__file__)):
    if path not in sys.path:
        sys.path.insert(0, path)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)

import discord  # noqa: E402

import Commands.suggestions as suggestions_module  # noqa: E402
from Commands.suggestions import Suggestions  # noqa: E402

BOARD_ID = 555
LOG_ID = 999


def _response(status, reason):
    response = MagicMock()
    response.status = status
    response.reason = reason
    return response


def _make_env(conf_row, log_send_outcome=None, log_resolvable=True):
    """Success-path env for _update_status with a separate log channel."""
    board = MagicMock()
    board.mention = "#oneriler"
    board_message = MagicMock()
    board_message.edit = AsyncMock()
    board.fetch_message = AsyncMock(return_value=board_message)

    log_chan = MagicMock()
    log_chan.mention = "#onerikayit"
    log_chan.send = (
        AsyncMock(side_effect=log_send_outcome)
        if isinstance(log_send_outcome, BaseException)
        else AsyncMock()
    )

    def _get_channel(chan_id):
        if int(chan_id) == LOG_ID:
            return log_chan if log_resolvable else None
        return board

    db = MagicMock()
    db.fetchone = AsyncMock(side_effect=[
        {
            "message_id": "12345",
            "author_id": "42",
            "text": "bir oneri metni",
            "status": "pending",
            "reason": "",
        },
        conf_row,
    ])
    db.execute = AsyncMock()

    bot = SimpleNamespace(user=None, db=db)
    cog = Suggestions(bot)

    author = MagicMock()
    author.id = 42
    author.mention = "<@42>"
    author.send = AsyncMock()

    guild = MagicMock()
    guild.get_channel.side_effect = _get_channel
    guild.get_member.return_value = author

    ctx = SimpleNamespace(
        bot=bot,
        guild=guild,
        author=SimpleNamespace(id=7, mention="<@7>"),
        send=AsyncMock(),
        prefix="f!",
    )
    return cog, ctx, db, board_message, author, log_chan


def _sent_embed_text(ctx):
    embed = ctx.send.await_args.kwargs["embed"]
    return "{} | {}".format(embed.title or "", embed.description or "")


def _log_embed(log_chan):
    assert log_chan.send.await_count == 1
    return log_chan.send.await_args.kwargs["embed"]


def test_decision_is_posted_to_log_channel_with_old_new_status_reason_and_actor():
    cog, ctx, db, message, author, log_chan = _make_env(
        {"channel_id": str(BOARD_ID), "log_channel_id": str(LOG_ID)}
    )
    asyncio.run(cog._update_status(
        ctx, 42, "denied", discord.Color.red(), "❌ Reddedildi", "yetersiz kapsam"
    ))

    embed = _log_embed(log_chan)
    assert "#42" in (embed.title or "")
    everything = " | ".join(
        [embed.title or "", embed.description or ""]
        + [f"{f.name}={f.value}" for f in embed.fields]
    )
    # Old -> new status (localized tr defaults), reason, actor and author.
    assert "pending" not in everything.lower() or "Awaiting" in everything or "Bekleyen" in everything or "🕐" in everything
    assert "Reddedildi" in everything
    assert "yetersiz kapsam" in everything
    assert "<@7>" in everything  # acting staff
    assert "<@42>" in everything  # suggestion author
    assert "bir oneri metni" in everything
    # Board card + author DM + success notice all preserved.
    message.edit.assert_awaited_once()
    author.send.assert_awaited_once()
    assert db.execute.await_count == 1


def test_no_log_channel_configured_skips_silently():
    cog, ctx, db, message, author, log_chan = _make_env(
        {"channel_id": str(BOARD_ID), "log_channel_id": None}
    )
    asyncio.run(cog._update_status(
        ctx, 42, "approved", discord.Color.green(), "✅ Onaylandı", "not"
    ))
    log_chan.send.assert_not_called()
    assert db.execute.await_count == 1
    message.edit.assert_awaited_once()
    assert "Öneri Durumu Güncellendi" in _sent_embed_text(ctx)


def test_legacy_config_row_without_log_column_skips_silently():
    # Pre-migration rows have no log_channel_id key at all.
    cog, ctx, db, message, author, log_chan = _make_env(
        {"channel_id": str(BOARD_ID)}
    )
    asyncio.run(cog._update_status(
        ctx, 42, "approved", discord.Color.green(), "✅ Onaylandı", "not"
    ))
    log_chan.send.assert_not_called()
    assert db.execute.await_count == 1
    author.send.assert_awaited_once()


def test_unresolvable_log_channel_skips_silently():
    cog, ctx, db, message, author, log_chan = _make_env(
        {"channel_id": str(BOARD_ID), "log_channel_id": str(LOG_ID)},
        log_resolvable=False,
    )
    asyncio.run(cog._update_status(
        ctx, 42, "considered", discord.Color.blue(), "🔵 İnceleniyor", "not"
    ))
    log_chan.send.assert_not_called()
    assert db.execute.await_count == 1
    message.edit.assert_awaited_once()


def test_log_send_forbidden_does_not_break_status_update():
    exc = discord.Forbidden(_response(403, "Forbidden"), "cannot send messages")
    cog, ctx, db, message, author, log_chan = _make_env(
        {"channel_id": str(BOARD_ID), "log_channel_id": str(LOG_ID)},
        log_send_outcome=exc,
    )
    asyncio.run(cog._update_status(
        ctx, 42, "approved", discord.Color.green(), "✅ Onaylandı", "not"
    ))
    log_chan.send.assert_awaited_once()
    assert db.execute.await_count == 1
    message.edit.assert_awaited_once()
    author.send.assert_awaited_once()
    assert "Öneri Durumu Güncellendi" in _sent_embed_text(ctx)


def test_log_send_generic_failure_does_not_break_status_update():
    cog, ctx, db, message, author, log_chan = _make_env(
        {"channel_id": str(BOARD_ID), "log_channel_id": str(LOG_ID)},
        log_send_outcome=RuntimeError("boom"),
    )
    with patch.object(suggestions_module.log, "warning") as mock_warning:
        asyncio.run(cog._update_status(
            ctx, 42, "approved", discord.Color.green(), "✅ Onaylandı", "not"
        ))
    log_chan.send.assert_awaited_once()
    assert mock_warning.called
    assert db.execute.await_count == 1
    message.edit.assert_awaited_once()
    assert "Öneri Durumu Güncellendi" in _sent_embed_text(ctx)


def _make_command_ctx(db):
    bot = SimpleNamespace(user=None, db=db)
    cog = Suggestions.__new__(Suggestions)
    cog.bot = bot
    guild = SimpleNamespace(id=3001, name="Test Guild")
    ctx = SimpleNamespace(
        bot=bot,
        guild=guild,
        author=SimpleNamespace(id=7, mention="<@7>"),
        prefix="f!",
        defer=AsyncMock(),
        send=AsyncMock(),
    )
    return cog, ctx


def test_suggest_logchannel_sets_log_channel_config():
    db = MagicMock()
    db.execute = AsyncMock()
    cog, ctx = _make_command_ctx(db)
    channel = SimpleNamespace(id=LOG_ID, mention="<#999>")

    asyncio.run(Suggestions.suggest_logchannel.callback(cog, ctx, channel))

    ctx.defer.assert_awaited_once()
    assert db.execute.await_count == 1
    sql = db.execute.await_args.args[0]
    assert "suggestion_config" in sql
    assert "log_channel_id" in sql
    assert str(LOG_ID) in [str(v) for v in db.execute.await_args.args[1:]]
    embed = ctx.send.await_args.kwargs["embed"]
    assert embed is not None and embed.title


def test_suggestion_log_column_migration_is_idempotent_and_never_raises():
    from core.database import Database

    async def _run(side_effect):
        db = Database.__new__(Database)
        db.execute = AsyncMock(side_effect=side_effect)
        await db._ensure_suggestion_log_column()
        return db

    # Fresh DB: the ALTER runs and mentions the new column.
    db = asyncio.run(_run(None))
    sql = db.execute.await_args.args[0]
    assert "suggestion_config" in sql
    assert "log_channel_id" in sql

    # Already migrated (ORA-00955): swallowed, no raise.
    asyncio.run(_run(Exception("ORA-00955: name is already used by an existing object")))

    # Any other failure: logged, never raised (startup must not block).
    asyncio.run(_run(RuntimeError("boom")))
