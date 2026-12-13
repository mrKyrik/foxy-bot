"""UX-B: behaviour tests for main.py on_command_error / tree.error.

Before: on cooldown + CheckFailure + generic errors the user received no
message at all, and on NotOwner/slash errors raw str(error) was sent.
Now: every error produces a Turkish embed + ❓ Help button, with no raw text.
No real Discord connection; ctx/interaction are fake objects.
"""
import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
from discord import app_commands
from discord.ext import commands

os.environ.setdefault("TOKEN", "dummy-token-for-test")
# main freezes OWNER_ID at first import; set the same value up front as
# test_on_ready_guard so import order does not break the test.
os.environ.setdefault("OWNER_ID", "123456789")

import main  # noqa: E402
from core.checks import CommandDisabled  # noqa: E402

SECRET = "HAM-HATA-SENTINEL-xyz"


async def _kick_cb(ctx, member: discord.Member, reason: str = ""):
    raise NotImplementedError


def _fake_ctx():
    kick = commands.Command(_kick_cb, name="kick")
    ctx = SimpleNamespace(prefix="f.", command=kick)
    ctx.sent = []

    async def _send(**kwargs):
        ctx.sent.append(kwargs)
        return MagicMock()

    ctx.send = _send
    return ctx


def _sent_text(ctx):
    parts = []
    for kw in ctx.sent:
        if kw.get("content"):
            parts.append(kw["content"])
        emb = kw.get("embed")
        if emb is not None:
            parts.append(f"{emb.title}\n{emb.description}")
        view = kw.get("view")
        if view is not None:
            parts.append(getattr(view, "help_text", ""))
    return "\n".join(parts)


class _FakeResponse:
    def __init__(self, done=False):
        self._done = done
        self.sent = []
        self.is_done = lambda: self._done

    async def send_message(self, **kwargs):
        self.sent.append(kwargs)


def _fake_interaction(done=False):
    cmd = SimpleNamespace(
        name="kick",
        qualified_name="kick",
        parameters=[SimpleNamespace(name="member", required=True)],
    )
    interaction = SimpleNamespace(command=cmd)
    interaction.response = _FakeResponse(done=done)
    interaction.followups = []

    async def _followup(**kwargs):
        interaction.followups.append(kwargs)

    interaction.followup = SimpleNamespace(send=_followup)
    return interaction


class TestPrefixHandler(unittest.TestCase):
    def test_cooldown_now_sends_turkish_message(self):
        ctx = _fake_ctx()
        err = commands.CommandOnCooldown(1, 30, commands.BucketType.user)
        err.retry_after = 7.0
        asyncio.run(main._handle_command_error(ctx, err))
        self.assertEqual(len(ctx.sent), 1)
        text = _sent_text(ctx)
        self.assertIn("saniye", text)
        self.assertNotIn(SECRET, text)
        self.assertIsNotNone(ctx.sent[0].get("view"))

    def test_check_failure_now_sends_message(self):
        ctx = _fake_ctx()
        asyncio.run(main._handle_command_error(ctx, commands.CheckFailure(SECRET)))
        self.assertEqual(len(ctx.sent), 1)
        self.assertNotIn(SECRET, _sent_text(ctx))

    def test_unexpected_now_sends_generic(self):
        ctx = _fake_ctx()
        err = commands.CommandInvokeError(RuntimeError(SECRET))
        asyncio.run(main._handle_command_error(ctx, err))
        self.assertEqual(len(ctx.sent), 1)
        text = _sent_text(ctx)
        self.assertIn("ters gitti", text)
        self.assertNotIn(SECRET, text)

    def test_not_owner_no_raw_text(self):
        ctx = _fake_ctx()
        asyncio.run(main._handle_command_error(ctx, commands.NotOwner(SECRET)))
        self.assertEqual(len(ctx.sent), 1)
        self.assertNotIn(SECRET, _sent_text(ctx))

    def test_missing_argument_example(self):
        ctx = _fake_ctx()
        param = ctx.command.params["member"]
        asyncio.run(main._handle_command_error(ctx, commands.MissingRequiredArgument(param)))
        text = _sent_text(ctx)
        self.assertIn("f.kick <member>", text)


class TestSlashHandler(unittest.TestCase):
    def test_disabled_no_raw_text(self):
        interaction = _fake_interaction()
        asyncio.run(main.on_app_command_error(interaction, CommandDisabled(SECRET)))
        self.assertEqual(len(interaction.response.sent), 1)
        kw = interaction.response.sent[0]
        self.assertTrue(kw.get("ephemeral"))
        text = f"{kw['embed'].title}\n{kw['embed'].description}"
        self.assertNotIn(SECRET, text)
        self.assertIsNotNone(kw.get("view"))

    def test_app_cooldown_message(self):
        interaction = _fake_interaction()
        err = app_commands.CommandOnCooldown.__new__(app_commands.CommandOnCooldown)
        err.retry_after = 65.0
        asyncio.run(main.on_app_command_error(interaction, err))
        kw = interaction.response.sent[0]
        self.assertIn("1 dakika 5 saniye", kw["embed"].description)

    def test_already_responded_uses_followup(self):
        interaction = _fake_interaction(done=True)
        err = app_commands.CommandInvokeError(SimpleNamespace(name="kick"), RuntimeError(SECRET))
        asyncio.run(main.on_app_command_error(interaction, err))
        self.assertEqual(len(interaction.followups), 1)
        text = interaction.followups[0]["embed"].description
        self.assertNotIn(SECRET, text)


if __name__ == "__main__":
    unittest.main()
