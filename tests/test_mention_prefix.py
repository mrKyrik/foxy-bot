"""DEC-D1: mention prefix (`when_mentioned_or("f.")`) resolution tests.

Pins that the product prefix callable resolves to the bot mentions
plus the unchanged "f." prefix. No network or real Discord
connection is involved.

The end-to-end dispatch pins live in tests/test_ux_emulator.py
(test_dec_d1_*): they must run on the emulator handle that file
loads, not earlier — tests/test_on_ready_guard.py replaces
`main.bot.loop` and would break an already-loaded handle.
"""
import os
import sys
from types import SimpleNamespace

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ.setdefault("OWNER_ID", "123456789")

import discord  # noqa: E402
import main  # noqa: E402
from discord.ext import commands  # noqa: E402


class TestPrefixResolution:
    """The product prefix callable resolves to mentions + "f."."""

    def test_main_bot_prefix_is_the_when_mentioned_or_callable(self):
        # A plain "f." string would mean the DEC-D1 change regressed.
        assert callable(main.bot.command_prefix)

    def test_resolved_prefixes_include_mentions_and_f(self):
        import asyncio

        async def _resolve():
            fresh = commands.Bot(
                command_prefix=main.bot.command_prefix,
                intents=discord.Intents.default(),
            )
            fresh._connection.user = SimpleNamespace(id=424242)
            try:
                return await fresh.get_prefix(SimpleNamespace())
            finally:
                await fresh.close()

        prefixes = asyncio.run(_resolve())
        assert "<@424242> " in prefixes
        assert "<@!424242> " in prefixes
        assert "f." in prefixes
