"""tickets.py transcript sessiz except'leri loglama testleri (riskli alan).

1. ``generate_html_transcript``: ``channel.history`` raise ederse fonksiyon
   akışı sürdürmeli (kısmi HTML + kapanış etiketiyle dönmeli) ve kanal id
   bağlamıyla ``log.exception`` yazmalı — eski ``except: pass`` davranışı
   (swallow) korunur, yalnızca görünürlük eklenir.
2. ``TicketConfirmCloseView.confirm_close``: sahibin DM gönderimi raise
   ederse akış sürmeli (DB kapatma + kanal bildirimi/delete yine çalışmalı)
   ve ``ticket_id`` bağlamıyla ``log.warning`` yazmalı.

Testler Discord'a bağlanmaz; ağ/DB çağrısı yapılmaz.
"""
import asyncio
import logging
import os
import sys
from unittest.mock import AsyncMock, Mock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for path in (PROJECT_ROOT, os.path.dirname(__file__)):
    if path not in sys.path:
        sys.path.insert(0, path)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)

from Commands.tickets import TicketConfirmCloseView, generate_html_transcript  # noqa: E402


class _FailingChannel:
    name = "ticket-42"
    id = 777

    def history(self, **kwargs):
        async def _gen():
            raise RuntimeError("history boom")
            yield  # pragma: no cover - async generator marker

        return _gen()


def test_transcript_history_failure_logs_and_continues(caplog):
    with caplog.at_level(logging.ERROR, logger="Commands.tickets"):
        html = asyncio.run(generate_html_transcript(_FailingChannel(), None))

    # Swallow davranışı aynı: kısmi HTML kapanış etiketiyle dönüyor.
    assert "Ticket Transcript: ticket-42" in html
    assert html.rstrip().endswith("</body></html>")

    records = [r for r in caplog.records if r.name == "Commands.tickets"]
    assert len(records) == 1
    assert records[0].levelno == logging.ERROR
    assert "777" in records[0].getMessage()
    assert records[0].exc_info is not None
    assert records[0].exc_info[0] is RuntimeError


async def _empty_history(**kwargs):
    return
    yield  # pragma: no cover - async generator marker


def test_transcript_dm_failure_logs_warning_and_continues(caplog):
    db = Mock()
    db.fetchone = AsyncMock(
        side_effect=[
            {"owner_id": "111", "ticket_id": "T-42"},  # active_ticket
            None,  # log_channel_id sorgusu
        ]
    )
    db.execute = AsyncMock()
    db.log_db_event = AsyncMock()

    bot = Mock()
    bot.db = db
    cog = Mock()
    cog.bot = bot
    view = TicketConfirmCloseView(cog)

    owner = Mock()
    owner.send = AsyncMock(side_effect=RuntimeError("DM kapali"))

    guild = Mock()
    guild.id = 999
    guild.name = "TestGuild"
    guild.icon = None
    guild.get_member = Mock(return_value=owner)

    channel = Mock()
    channel.id = 555
    channel.name = "ticket-42"
    channel.topic = None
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

    with caplog.at_level(logging.WARNING, logger="Commands.tickets"):
        with patch("Commands.tickets.asyncio.sleep", AsyncMock()):
            asyncio.run(view.confirm_close.callback(interaction))

    # DM hatası akışı durdurmamalı: ticket kapatma + kanal akışı sürdü.
    db.execute.assert_awaited_once()
    channel.send.assert_awaited_once()
    channel.delete.assert_awaited_once()

    records = [r for r in caplog.records if r.name == "Commands.tickets"]
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING
    assert "T-42" in records[0].getMessage()
    assert records[0].exc_info is not None
