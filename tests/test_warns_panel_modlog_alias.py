"""f.modlog alias + f.warns argümansız panel testleri (BOT DEPLOY kartı).

Canlı Discord yok: cog/interaction üzerinde AsyncMock.
Çalıştırma: python -m unittest tests.test_warns_panel_modlog_alias -v
"""
import os
import sys
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import Commands.administration.moderation as mod  # noqa: E402


def make_cog():
    bot = MagicMock()
    cog = mod.Moderation(bot)
    return cog, bot


def make_member(user_id=222, name="Hedef"):
    member = MagicMock(spec=discord.Member)
    member.id = user_id
    member.display_name = name
    member.mention = f"<@{user_id}>"
    return member


def make_ctx(cog_bot, member=None):
    ctx = MagicMock()
    ctx.author = MagicMock()
    ctx.author.id = 111
    ctx.guild = MagicMock()
    ctx.guild.id = 999
    ctx.guild.get_member = MagicMock(return_value=None)
    ctx.send = AsyncMock()
    # Slash göçü: handler'lar ilk satırda ctx.defer(ephemeral=True) çağırır.
    ctx.defer = AsyncMock()
    return ctx


def make_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user = MagicMock()
    interaction.user.id = user_id
    interaction.response = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.response.send_modal = AsyncMock()
    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()
    interaction.guild = MagicMock()
    interaction.guild.id = 999
    interaction.guild.get_member = MagicMock(return_value=None)
    return interaction


class TestModlogAlias(unittest.TestCase):
    def test_modlogs_has_modlog_and_history_aliases(self):
        cog, _bot = make_cog()
        # FINAL5-G1: modlogs artik /kayit liste yapragi; legacy prefix
        # shim'i (modlogs_prefix) `modlogs` adini + modlog/history alias'ini tasir.
        cmd = cog.modlogs
        self.assertEqual(cmd.name, "liste")
        self.assertIn("modlogs", cmd.aliases)
        self.assertIn("modlog", cmd.aliases)
        self.assertIn("history", cmd.aliases)
        shim = cog.modlogs_prefix
        self.assertEqual(shim.name, "modlogs")
        self.assertIn("modlog", shim.aliases)
        self.assertIn("history", shim.aliases)

    def test_modlog_alias_in_help_text(self):
        cog, _bot = make_cog()
        self.assertIn("`f.modlog`", cog.modlogs.help or "")


class TestWarnsPanel(unittest.IsolatedAsyncioTestCase):
    async def test_warns_no_arg_opens_member_select(self):
        cog, bot = make_cog()
        bot.db.fetchall = AsyncMock()
        ctx = make_ctx(bot)
        await cog.warns.callback(cog, ctx)
        ctx.send.assert_called_once()
        _, kwargs = ctx.send.call_args
        self.assertIsInstance(kwargs.get("view"), mod.MemberSelectView)
        self.assertTrue(kwargs.get("ephemeral"))
        select = kwargs["view"].children[0]
        self.assertEqual(select.action_type, "warns")
        bot.db.fetchall.assert_not_called()

    async def test_warns_with_user_sends_embed_no_rows(self):
        cog, bot = make_cog()
        bot.db.fetchall = AsyncMock(return_value=[])
        ctx = make_ctx(bot)
        member = make_member()
        await cog.warns.callback(cog, ctx, member)
        ctx.send.assert_called_once()
        _, kwargs = ctx.send.call_args
        self.assertIsNotNone(kwargs.get("embed"))
        self.assertIn("uyarısı yok", kwargs["embed"].description)

    async def test_warns_select_callback_sends_embed(self):
        cog, bot = make_cog()
        bot.db.fetchall = AsyncMock(return_value=[])
        select = mod.MemberSelect("warns", cog, owner_id=111)
        member = make_member()
        select._values = [member]  # discord.py UserSelect.values property'si _values'a bakar
        interaction = make_interaction()
        with patch.object(mod, "evaluate_kumiho_permissions", new=AsyncMock(return_value=True)):
            await select.callback(interaction)
        interaction.response.defer.assert_called_once()
        interaction.followup.send.assert_called_once()
        _, kwargs = interaction.followup.send.call_args
        self.assertIsNotNone(kwargs.get("embed"))
        self.assertTrue(kwargs.get("ephemeral"))

    async def test_warns_select_rejects_non_owner(self):
        cog, bot = make_cog()
        bot.db.fetchall = AsyncMock(return_value=[])
        select = mod.MemberSelect("warns", cog, owner_id=111)
        select._values = [make_member()]
        interaction = make_interaction(user_id=999)
        with patch.object(mod, "evaluate_kumiho_permissions", new=AsyncMock(return_value=True)):
            await select.callback(interaction)
        interaction.followup.send.assert_not_called()
        bot.db.fetchall.assert_not_called()


if __name__ == "__main__":
    unittest.main()
