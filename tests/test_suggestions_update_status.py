"""`Suggestions._update_status` fetch_message except dalı testleri.

`chan.fetch_message` başarısız olduğunda (Forbidden / HTTP 5xx / NotFound /
genel Exception):
- kullanıcıya ham hata metni içermeyen jenerik güvenli embed gider,
- hata `log.exception` ile (suggestion_id ile) loglanır,
- erken return korunur: DB status UPDATE çalışmaz.

Başarı yolu değişmedi: UPDATE + mesaj edit + başarı embed'i, log yok.
Ağ/DB çağrısı yapılmaz; chan/db/ctx mock'lanır.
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
    """fetch_outcome: exception örneği (raise) veya başarılı mesaj mock'ı."""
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
    # Jenerik, güvenli mesaj: ham hata metni ve eski yanıltıcı metin yok.
    assert GENERIC_HINT in text.lower(), text
    assert raw_text not in text
    assert RAW_MARKER not in text
    assert "Mesaj Bulunamadı" not in text
    # Hata loglandı, suggestion_id ile.
    mock_log.assert_called_once()
    args, _kwargs = mock_log.call_args
    assert "42" in str(args) or 42 in args
    # Erken return: status UPDATE çalışmadı.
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

    # DB UPDATE çalıştı, kart düzenlendi, başarı embed'i gitti; log yok.
    mock_log.assert_not_called()
    assert db.execute.await_count == 1
    sql = db.execute.await_args.args[0]
    assert "UPDATE suggestions SET status=?" in sql
    message.edit.assert_awaited_once()
    text = _sent_embed_text(ctx)
    assert "Öneri Durumu Güncellendi" in text
