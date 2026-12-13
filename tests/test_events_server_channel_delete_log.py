"""Events/server on_guild_channel_delete: a soft-delete failure must be logged.

If mark_channel_deleted raises, the handler must behave best-effort (not raise)
and log the channel id + error info via log.warning.
"""
from __future__ import annotations

import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import Events.server as server_module
from Events.server import ServerEvents


class TestChannelDeleteSoftDeleteLog(unittest.IsolatedAsyncioTestCase):
    async def test_mark_deleted_failure_warns_and_does_not_raise(self):
        err = RuntimeError("db down")
        bot = SimpleNamespace(
            db=SimpleNamespace(
                mark_channel_deleted=AsyncMock(side_effect=err),
                fetchone=AsyncMock(return_value=None),
            )
        )
        cog = ServerEvents(bot)
        channel = SimpleNamespace(
            id=12345,
            guild=SimpleNamespace(id=999),
            name="genel",
            mention="<#12345>",
        )
        # Best-effort: the handler must complete without raising (fetchone=None ->
        # get_log_settings returns None, db_on/discord_on False -> early return).
        with patch.object(server_module, "log") as mock_log:
            await cog.on_guild_channel_delete(channel)

        bot.db.mark_channel_deleted.assert_awaited_once_with("12345")
        mock_log.warning.assert_called_once()
        flat = " ".join(str(a) for a in mock_log.warning.call_args.args)
        self.assertIn("12345", flat)
        self.assertIn("db down", flat)

    async def test_mark_deleted_success_does_not_warn(self):
        bot = SimpleNamespace(
            db=SimpleNamespace(
                mark_channel_deleted=AsyncMock(return_value=None),
                fetchone=AsyncMock(return_value=None),
            )
        )
        cog = ServerEvents(bot)
        channel = SimpleNamespace(
            id=67890,
            guild=SimpleNamespace(id=999),
            name="genel",
            mention="<#67890>",
        )
        with patch.object(server_module, "log") as mock_log:
            await cog.on_guild_channel_delete(channel)

        bot.db.mark_channel_deleted.assert_awaited_once_with("67890")
        mock_log.warning.assert_not_called()


if __name__ == "__main__":
    unittest.main()
