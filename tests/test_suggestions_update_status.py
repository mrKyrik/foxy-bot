"""`Suggestions._update_status` fetch_message except-branch tests.

When `chan.fetch_message` fails (Forbidden / HTTP 5xx / NotFound /
generic Exception):
- the user gets a generic safe embed containing no raw error text,
- the error is logged with `log.exception` (with suggestion_id),
- the early return is preserved: the DB status UPDATE does not run.

Success path unchanged: UPDATE + message edit + success embed, no log.
No network/DB calls are made; chan/db/ctx are mocked.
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

RAW_MARKER = "RAW-LEAK-MARKER-9f3a"
GENERIC_HINT = "ulaşılamadı"


def _response(status, reason):
    response = MagicMock()
    response.status = status
    response.reason = reason
    return response


def _make_env(fetch_outcome):
    """fetch_outcome: an exception instance (raised) or a successful message mock."""
    chan = MagicMock()
    chan.mention = "#oneriler"
    chan.fetch_message = AsyncMock(side_effect=fetch_outcome) if isinstance(
        fetch_outcome, BaseException
    ) else AsyncMock(return_value=fetch_outcome)

    db = MagicMock()
    db.fetchone = AsyncMock(side_effect=[
        {"message_id": "12345", "author_id": "42", "text": "bir oneri"},
        {"channel_id": "555"},
    ])
    db.execute = AsyncMock()

    bot = SimpleNamespace(user=None, db=db)
    cog = Suggestions(bot)

    guild = MagicMock()
    guild.get_channel.return_value = chan
    guild.get_member.return_value = None

    ctx = SimpleNamespace(
        bot=bot,
        guild=guild,
        author=SimpleNamespace(id=7, mention="<@7>"),
        send=AsyncMock(),
    )
    return cog, ctx, db, chan


def _sent_embed_text(ctx):
    embed = ctx.send.await_args.kwargs["embed"]
    return "{} | {}".format(embed.title or "", embed.description or "")


def _run_failure(exc):
    cog, ctx, db, chan = _make_env(exc)
    with patch.object(suggestions_module.log, "exception") as mock_log:
        asyncio.run(cog._update_status(
            ctx, 42, "approved", discord.Color.green(), "✅ Onaylandı", "not"
        ))
    return ctx, db, mock_log


def _assert_failure_safely_handled(ctx, db, mock_log, raw_text):
    text = _sent_embed_text(ctx)
    # Generic, safe message: no raw error text and no old misleading text.
    assert GENERIC_HINT in text.lower(), text
    assert raw_text not in text
    assert RAW_MARKER not in text
    assert "Mesaj Bulunamadı" not in text
    # Error was logged, with suggestion_id.
    mock_log.assert_called_once()
    args, _kwargs = mock_log.call_args
    assert "42" in str(args) or 42 in args
    # Early return: the status UPDATE did not run.
    db.execute.assert_not_called()


def test_forbidden_generic_message_logged_no_db_update():
    exc = discord.Forbidden(_response(403, "Forbidden"), RAW_MARKER)
    ctx, db, mock_log = _run_failure(exc)
    _assert_failure_safely_handled(ctx, db, mock_log, RAW_MARKER)


def test_http_5xx_generic_message_logged_no_db_update():
    exc = discord.HTTPException(_response(502, "Bad Gateway"), RAW_MARKER)
    ctx, db, mock_log = _run_failure(exc)
    _assert_failure_safely_handled(ctx, db, mock_log, RAW_MARKER)


def test_not_found_generic_message_logged_no_db_update():
    exc = discord.NotFound(_response(404, "Not Found"), RAW_MARKER)
    ctx, db, mock_log = _run_failure(exc)
    _assert_failure_safely_handled(ctx, db, mock_log, RAW_MARKER)


def test_generic_exception_generic_message_logged_no_db_update():
    ctx, db, mock_log = _run_failure(RuntimeError(RAW_MARKER))
    _assert_failure_safely_handled(ctx, db, mock_log, RAW_MARKER)


def test_success_path_unchanged():
    message = MagicMock()
    message.edit = AsyncMock()
    cog, ctx, db, chan = _make_env(message)
    with patch.object(suggestions_module.log, "exception") as mock_log:
        asyncio.run(cog._update_status(
            ctx, 42, "approved", discord.Color.green(), "✅ Onaylandı", "not"
        ))

    # DB UPDATE ran, the card was edited, the success embed was sent; no log.
    mock_log.assert_not_called()
    assert db.execute.await_count == 1
    sql = db.execute.await_args.args[0]
    assert "UPDATE suggestions SET status=?" in sql
    message.edit.assert_awaited_once()
    text = _sent_embed_text(ctx)
    assert "Öneri Durumu Güncellendi" in text


def _make_env_with_author_dm(send_outcome):
    """Success-path env where the guild resolves the suggestion author.

    ``send_outcome`` is an exception instance (the author's ``send`` raises
    it) or ``None`` (the DM is delivered).
    """
    message = MagicMock()
    message.edit = AsyncMock()
    cog, ctx, db, chan = _make_env(message)
    author = MagicMock()
    author.id = 42
    author.send = AsyncMock(side_effect=send_outcome) if isinstance(
        send_outcome, BaseException
    ) else AsyncMock()
    ctx.guild.get_member.return_value = author
    return cog, ctx, db, message, author


def test_status_change_dms_author_with_status_and_reason():
    cog, ctx, db, message, author = _make_env_with_author_dm(None)
    asyncio.run(cog._update_status(
        ctx, 42, "denied", discord.Color.red(), "❌ Reddedildi", "yetersiz kapsam"
    ))

    # The status change itself still applied end to end.
    assert db.execute.await_count == 1
    message.edit.assert_awaited_once()
    # The author received exactly one DM naming the suggestion, the new
    # status and the staff reason.
    author.send.assert_awaited_once()
    embed = author.send.await_args.kwargs["embed"]
    assert "#42" in (embed.description or "")
    assert "Reddedildi" in (embed.description or "")
    field_values = " | ".join(f.value or "" for f in embed.fields)
    assert "yetersiz kapsam" in field_values


def test_status_change_survives_closed_dms():
    # Closed DMs (Forbidden): silent skip — the flow and success notice stay intact.
    exc = discord.Forbidden(_response(403, "Forbidden"), "cannot send messages")
    cog, ctx, db, message, author = _make_env_with_author_dm(exc)
    asyncio.run(cog._update_status(
        ctx, 42, "approved", discord.Color.green(), "✅ Onaylandı", "not"
    ))

    author.send.assert_awaited_once()
    assert db.execute.await_count == 1
    message.edit.assert_awaited_once()
    assert "Öneri Durumu Güncellendi" in _sent_embed_text(ctx)


def test_status_change_survives_dm_send_failure():
    cog, ctx, db, message, author = _make_env_with_author_dm(RuntimeError("boom"))
    with patch.object(suggestions_module.log, "warning") as mock_warning:
        asyncio.run(cog._update_status(
            ctx, 42, "approved", discord.Color.green(), "✅ Onaylandı", "not"
        ))

    author.send.assert_awaited_once()
    mock_warning.assert_called_once()
    assert "42" in str(mock_warning.call_args.args)
    assert db.execute.await_count == 1
    message.edit.assert_awaited_once()
    assert "Öneri Durumu Güncellendi" in _sent_embed_text(ctx)
