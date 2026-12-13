"""Events/server.py _send_log: HTTPException is swallowed + log.warning; Forbidden is preserved."""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord

from Events.server import ServerEvents


def _exc(cls, status, reason, message="boom"):
    return cls(SimpleNamespace(status=status, reason=reason), message)


def _channel(side_effect=None):
    return SimpleNamespace(id=12345, send=AsyncMock(side_effect=side_effect))


class TestSendLogHttpException(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.cog = ServerEvents(SimpleNamespace())

    async def test_http_exception_swallowed_and_warned(self):
        channel = _channel(_exc(discord.HTTPException, 500, "Internal Server Error"))
        with self.assertLogs("Events.server", level="WARNING") as cm:
            await self.cog._send_log(channel, embed=object())  # must not raise
        joined = "\n".join(cm.output)
        self.assertIn("12345", joined)
        self.assertIn("500", joined)

    async def test_forbidden_still_swallowed_and_warned(self):
        channel = _channel(_exc(discord.Forbidden, 403, "Forbidden"))
        with self.assertLogs("Events.server", level="WARNING") as cm:
            await self.cog._send_log(channel, embed=object())
        self.assertIn("12345", "\n".join(cm.output))

    async def test_success_path_sends(self):
        channel = _channel()
        await self.cog._send_log(channel, embed=SimpleNamespace())
        channel.send.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
