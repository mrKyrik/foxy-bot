"""Tests for logging the silent excepts in tickets.py transcript handling (risky area).

1. ``generate_html_transcript``: if ``channel.history`` raises, the function
   must continue the flow (return partial HTML with the closing tag) and log
   ``log.exception`` with the channel id context — the old ``except: pass``
   behaviour (swallow) is preserved, only visibility is added.
2. ``TicketConfirmCloseView.confirm_close``: if sending the owner a DM
   raises, the flow must continue (DB close + channel notification/delete
   must still run) and log ``log.warning`` with the ``ticket_id`` context.

The tests do not connect to Discord; no network/DB calls are made.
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

    # Swallowing behaviour unchanged: partial HTML returns with the closing tag.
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
            None,  # log_channel_id query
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

    # A DM error must not stop the flow: ticket close + channel flow continued.
    db.execute.assert_awaited_once()
    channel.send.assert_awaited_once()
    channel.delete.assert_awaited_once()

    records = [r for r in caplog.records if r.name == "Commands.tickets"]
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING
    assert "T-42" in records[0].getMessage()
    assert records[0].exc_info is not None
