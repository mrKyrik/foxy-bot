"""FIX-R2-A4: `f.help kayit uyari-sil` must show the leaf usage line.

Root (R2-09): the registered production help command is
``_help_slash_callback`` (a HybridCommand). Its ``command`` parameter
was a plain positional ``str``, so the prefix transform consumed only
the first token ("kayit") and dropped the leaf token; MyHelp then
rendered the group page. The parameter is now keyword-only (rest),
which the prefix transform consumes whole while the slash
app-command still exposes a single ``command`` option.

These pins exercise the actual parsing layer (Command.transform over
a StringView, exactly what bot.invoke does for prefix messages) plus
the end-to-end callback with the real Moderation ``kayit`` group.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402
from discord.ext.commands.view import StringView  # noqa: E402

import main  # noqa: E402
from core.i18n import t  # noqa: E402


def run(coro):
    return asyncio.run(coro)


def _bot_with_kayit():
    from Commands.administration.moderation import Moderation

    bot = commands.Bot(command_prefix="f.", intents=discord.Intents.default())
    cog = Moderation.__new__(Moderation)
    bot.add_command(cog.kayit_group)
    return bot


def _fake_ctx(bot, sent):
    async def _send(**kwargs):
        sent.append(kwargs.get("embed"))
        return SimpleNamespace(id=1)

    return SimpleNamespace(
        bot=bot,
        prefix="f.",
        clean_prefix="f.",
        author=SimpleNamespace(id=1),
        guild=None,
        interaction=None,
        command=None,
        defer=AsyncMock(),
        send=_send,
    )


class TestHelpLeafRestParsing(unittest.TestCase):
    def test_slash_option_still_exposed(self):
        # Regression guard: kwonly rest must not drop the slash option.
        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.default())
        self.assertTrue(main.register_help_slash_command(bot))
        cmd = bot.get_command("help")
        self.assertIsInstance(cmd, commands.HybridCommand)
        self.assertEqual([p.name for p in cmd.app_command.parameters], ["command"])

    def test_prefix_transform_captures_full_leaf_rest(self):
        # The pin that fails pre-fix: positional str yielded "kayit".
        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.default())
        main.register_help_slash_command(bot)
        cmd = bot.get_command("help")
        param = cmd.clean_params["command"]
        ctx = SimpleNamespace(
            prefix="f.", clean_prefix="f.",
            author=SimpleNamespace(id=1), bot=bot, guild=None, interaction=None,
        )

        async def _probe(text):
            ctx.view = StringView(text)
            return await cmd.transform(ctx, param, [])

        self.assertEqual(run(_probe("kayit uyari-sil")), "kayit uyari-sil")
        self.assertEqual(run(_probe("kayit liste")), "kayit liste")
        self.assertEqual(run(_probe("kayit")), "kayit")
        self.assertIsNone(run(_probe("")))

    def test_empty_rest_normalizes_to_none(self):
        # Bare `f.help` (empty rest) must open bot help (command=None),
        # not a command_not_found for "".
        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.default())
        ctx = _fake_ctx(bot, [])
        captured = []

        async def _fake_cb(self, _ctx, *, command=None):
            captured.append(command)

        with patch.object(main.MyHelp, "command_callback", _fake_cb):
            run(main._help_slash_callback(ctx, command="   "))
        self.assertEqual(captured, [None])


class TestLeafHelpEndToEnd(unittest.TestCase):
    def test_help_kayit_uyari_sil_shows_leaf_usage(self):
        # Acceptance: `f.help kayit uyari-sil` shows the leaf usage line.
        bot = _bot_with_kayit()
        sent = []
        ctx = _fake_ctx(bot, sent)
        run(main._help_slash_callback(ctx, command="kayit uyari-sil"))
        self.assertEqual(len(sent), 1)
        embed = sent[0]
        self.assertIn("kayit uyari-sil", embed.title)
        self.assertNotEqual(embed.title.strip("📜 ").strip(), "KAYIT")
        syntax_field = embed.fields[0].value
        self.assertIn("<warn_id>", syntax_field)
        self.assertIn("f.kayit", syntax_field)
        # Localized leaf summary + permission line (R1-F1/F2 detail path).
        self.assertIn(t("cmd.uyari-sil.help", "tr"), embed.description)
        self.assertIn(t("help.permission_admin_or_owner", "tr"), embed.description)

    def test_help_kayit_group_page_unchanged(self):
        # Regression: bare group help still renders the group page with
        # its leaf list (filter stubbed to the real leaves, as in
        # tests/test_i18n_surfaces.py; can_run needs a live ctx).
        bot = _bot_with_kayit()
        kayit = bot.get_command("kayit")
        sent = []
        ctx = _fake_ctx(bot, sent)
        leaves = sorted(kayit.commands, key=lambda c: c.name)
        with patch.object(
            main.MyHelp, "filter_commands",
            AsyncMock(return_value=leaves),
        ):
            run(main._help_slash_callback(ctx, command="kayit"))
        self.assertEqual(len(sent), 1)
        embed = sent[0]
        self.assertEqual(embed.title, "📜 KAYIT 📜")
        sub_field = embed.fields[1].value
        self.assertIn("`kayit uyari-sil`", sub_field)
        self.assertIn("`kayit liste`", sub_field)
        self.assertIn("`kayit uyarilar`", sub_field)


if __name__ == "__main__":
    unittest.main()
