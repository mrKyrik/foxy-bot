"""DEC-D1/CONF-1: mention prefix resolution tests.

Pins that the product prefix callable resolves to the mention
forms (including the mention-plus-"f." double prefix), plus the
unchanged "f." prefix, longest-first so "@bot f.help" parses the
command as "help". No network or real Discord connection is
involved.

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

    def test_resolved_prefixes_include_double_prefix_longest_first(self):
        # CONF-1: "@bot f.help" must parse as command "help". discord.py
        # takes the first matching prefix, so the mention+"f." variants
        # have to precede the plain mention variants.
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
        assert prefixes == [
            "<@424242> f.",
            "<@!424242> f.",
            "<@424242> ",
            "<@!424242> ",
            "f.",
        ]

    def test_no_bot_user_falls_back_to_plain_f_prefix(self):
        # Before login bot.user is None; when_mentioned would raise on
        # .id, so the callable must degrade to just "f.".
        import asyncio

        async def _resolve():
            fresh = commands.Bot(
                command_prefix=main.bot.command_prefix,
                intents=discord.Intents.default(),
            )
            try:
                assert fresh.user is None
                return await fresh.get_prefix(SimpleNamespace())
            finally:
                await fresh.close()

        assert asyncio.run(_resolve()) == ["f."]
