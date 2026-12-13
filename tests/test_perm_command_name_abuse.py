"""Command-name free-text abuse tests (UX-G t_b91e1683).

1. Prefix confusion: permissions commands take free text; if a subcommand
   name is written (`level reward`) the permission row must be written
   with the root key (`level`) — core/checks checks by root key, a
   qualified name would silently be ineffective.
2. Injection: raw input in the not-found message must not escape the
   code span via backtick/newline.
3. No fuzzy reflection: CommandNotFound never reflects the input (fixed text).
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

# main.py requires TOKEN at import time (test_on_ready_guard pattern)
os.environ.setdefault("TOKEN", "dummy-token-for-test")
import main as bot_main  # noqa: E402
from Commands.administration.permissions import (  # noqa: E402
    Permissions,
    _canonical_command_name,
    _display_command_name,
)


def _fake_cmd(qualified, root_qualified=None):
    cmd = SimpleNamespace(name=qualified.split()[-1], qualified_name=qualified)
    if root_qualified:
        cmd.root_parent = SimpleNamespace(name=root_qualified,
                                          qualified_name=root_qualified)
    else:
        cmd.root_parent = None
    return cmd


class _FakeBot:
    def __init__(self, prefix_cmds=None, slash_names=()):
        self._cmds = prefix_cmds or {}
        self._slash = [SimpleNamespace(name=n) for n in slash_names]
        self.tree = SimpleNamespace(get_commands=lambda: self._slash)
        self.db = MagicMock()
        self.db.fetchone = AsyncMock(return_value=None)
        self.db.fetchall = AsyncMock(return_value=[])
        self.db.execute = AsyncMock()

    def get_command(self, name):
        return self._cmds.get(name)


def _interaction():
    itx = MagicMock()
    itx.response.defer = AsyncMock()
    itx.response.send_message = AsyncMock()
    itx.followup.send = AsyncMock()
    # G1 hybrid handlers call await ctx.defer(ephemeral=True) as their first line;
    # the mock passed as ctx to callbacks must have an awaitable defer.
    itx.defer = AsyncMock()
    # _send() uses ctx.interaction.followup.send (not ctx.followup);
    # bind the same AsyncMock to both paths.
    itx.interaction = SimpleNamespace(followup=SimpleNamespace(send=itx.followup.send))
    itx.guild.id = 111
    return itx


def _execute_args(bot):
    return [c.args for c in bot.db.execute.call_args_list]


class TestCanonicalName(unittest.TestCase):
    def test_subcommand_maps_to_root(self):
        bot = _FakeBot({"level reward": _fake_cmd("level reward", "level")})
        self.assertEqual(_canonical_command_name(bot, "level reward"), "level")

    def test_root_command_unchanged(self):
        bot = _FakeBot({"ping": _fake_cmd("ping")})
        self.assertEqual(_canonical_command_name(bot, "ping"), "ping")

    def test_slash_only_top_level(self):
        bot = _FakeBot({}, slash_names=("form_olustur",))
        self.assertEqual(_canonical_command_name(bot, "form_olustur"), "form_olustur")

    def test_unknown_returns_none(self):
        bot = _FakeBot({}, slash_names=("ping",))
        self.assertIsNone(_canonical_command_name(bot, "ping; DROP"))


class TestDisplayName(unittest.TestCase):
    def test_backtick_and_newline_neutralized(self):
        out = _display_command_name("@everyone`x\nSECRETINJECT")
        self.assertNotIn("`", out)
        self.assertNotIn("\n", out)
        self.assertNotIn("\r", out)

    def test_truncated(self):
        self.assertEqual(len(_display_command_name("a" * 500)), 100)


class TestPermCommandsNormalize(unittest.IsolatedAsyncioTestCase):
    async def test_yetki_ekle_subcommand_stores_root_key(self):
        bot = _FakeBot({"level reward": _fake_cmd("level reward", "level")})
        cog = Permissions(bot)
        cog.bot = bot
        itx = _interaction()
        rol = SimpleNamespace(id=777, mention="<@&777>")
        await Permissions.yetki_ekle.callback(cog, itx, "level reward", rol)
        inserts = [a for a in _execute_args(bot) if "INSERT INTO command_permissions" in a[0]]
        self.assertTrue(inserts)
        self.assertEqual(inserts[0][2], "level")  # command_name root key

    async def test_komut_kapat_unknown_injection_not_echoed_raw(self):
        bot = _FakeBot({})
        cog = Permissions(bot)
        cog.bot = bot
        itx = _interaction()
        evil = "@everyone`kapat\nherkesi"
        await Permissions.komut_kapat.callback(cog, itx, evil)
        itx.followup.send.assert_called_once()
        text = itx.followup.send.call_args.kwargs["content"]
        self.assertNotIn("\nherkesi", text)  # no line injection
        self.assertEqual(text.count("`"), 2)  # only the wrapping pair of backticks
        bot.db.execute.assert_not_called()

    async def test_komut_ac_subcommand_stores_root_key(self):
        bot = _FakeBot({"level reward": _fake_cmd("level reward", "level")})
        cog = Permissions(bot)
        cog.bot = bot
        itx = _interaction()
        await Permissions.komut_ac.callback(cog, itx, "level reward")
        inserts = [a for a in _execute_args(bot) if "INSERT INTO command_permissions" in a[0]]
        self.assertTrue(inserts)
        self.assertEqual(inserts[0][2], "level")


class TestCommandNotFoundNoEcho(unittest.IsolatedAsyncioTestCase):
    async def test_unknown_command_input_never_echoed(self):
        ctx = MagicMock()
        ctx.send = AsyncMock()
        err = commands.CommandNotFound(
            message="@everyone `f.gizli` SECRETINJECT")
        await bot_main._handle_command_error(ctx, err)
        ctx.send.assert_called_once_with("❌ Komut bulunamadı!")


if __name__ == "__main__":
    unittest.main()
