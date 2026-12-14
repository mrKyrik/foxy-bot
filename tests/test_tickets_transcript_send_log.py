"""Tests for the silent loss when sending the tickets.py transcript to the log channel.

``TicketConfirmCloseView.confirm_close``: if sending the transcript to
the log channel raises, the flow must continue (DB closed + channel
notification/delete must still run) and must write ``log.warning`` with
``ticket_id`` + ``log_chan`` context. The old ``except: pass`` behavior
(swallow) is preserved; only visibility is added. No connection to
Discord; no network/DB.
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

from Commands.tickets import TicketConfirmCloseView  # noqa: E402


async def _empty_history(**kwargs):
    return
    yield  # pragma: no cover - async generator marker


def test_transcript_log_send_failure_logs_warning_and_continues(caplog):
    db = Mock()
    db.fetchone = AsyncMock(
        side_effect=[
            {"owner_id": "111", "ticket_id": "T-42"},  # active_ticket
            {"log_channel_id": "888"},  # log_channel_id query
        ]
    )
    db.execute = AsyncMock()
    db.log_db_event = AsyncMock()

    bot = Mock()
    bot.db = db
    cog = Mock()
    cog.bot = bot
    view = TicketConfirmCloseView(cog)

    log_chan = Mock()
    log_chan.id = 888
    log_chan.send = AsyncMock(side_effect=RuntimeError("log kanali yok/yetki yok"))

    guild = Mock()
    guild.id = 999
    guild.name = "TestGuild"
    guild.icon = None
    guild.get_member = Mock(return_value=None)
    guild.get_channel = Mock(return_value=log_chan)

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

    # A log-send failure must not stop the flow: DB close + channel flow continued.
    log_chan.send.assert_awaited_once()
    db.execute.assert_awaited_once()
    channel.send.assert_awaited_once()
    channel.delete.assert_awaited_once()

    records = [r for r in caplog.records if r.name == "Commands.tickets"]
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING
    assert "T-42" in records[0].getMessage()
    assert "888" in records[0].getMessage()
    assert records[0].exc_info is not None
    assert records[0].exc_info[0] is RuntimeError
