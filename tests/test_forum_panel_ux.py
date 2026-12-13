"""UX-K: forum deletion panel (ChannelSelect + confirmation) tests.

Prefix-only `f.forumpanel`: permission is re-checked on open/select/confirm,
a selection that is not a ForumChannel is rejected, nothing is deleted before
confirmation, and the legacy `f.forum sil` / `f.forum_sil` flow works exactly
as before.
No live Discord: AsyncMock on interaction/ctx.
"""
import os
import sys
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import Commands.forums as forums_mod  # noqa: E402
from core.checks import CommandNotAllowed  # noqa: E402
from Commands.forums import Forums  # noqa: E402


GUILD_ID = 555


def make_bot():
    bot = MagicMock()
    bot.user = None  # bot_thumbnail -> None, embed is fine
    return bot


def make_cog():
    bot = make_bot()
    cog = Forums(bot)
    cog.bot = bot
    return cog, bot


def allow():
    return patch.object(
        forums_mod, "evaluate_kumiho_permissions",
        new=AsyncMock(return_value=True),
    )


def deny():
    return patch.object(
        forums_mod, "evaluate_kumiho_permissions",
        new=AsyncMock(side_effect=CommandNotAllowed("yetki yok")),
    )


def make_ctx(user_id=111):
    ctx = MagicMock()
    ctx.bot = make_bot()
    ctx.author = MagicMock()
    ctx.author.id = user_id
    ctx.guild = MagicMock()
    ctx.guild.id = GUILD_ID
    ctx.defer = AsyncMock()
    ctx.send = AsyncMock()
    return ctx


def make_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user = MagicMock()
    interaction.user.id = user_id
    interaction.response = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()
    interaction.guild = MagicMock()
    interaction.guild.id = GUILD_ID
    interaction.client = make_bot()
    interaction.message = MagicMock()
    return interaction


def make_forum(name="duyurular", fid=9001, guild_id=GUILD_ID):
    forum = MagicMock(spec=discord.ForumChannel)
    forum.id = fid
    forum.name = name
    forum.mention = f"<#{fid}>"
    forum.guild = MagicMock()
    forum.guild.id = guild_id
    forum.delete = AsyncMock()
    return forum


def make_non_forum():
    ch = MagicMock(spec=discord.TextChannel)
    ch.id = 777
    ch.name = "genel"
    ch.guild = MagicMock()
    ch.guild.id = GUILD_ID
    ch.delete = AsyncMock()
    return ch


def sent_views(mock_send):
    views = []
    for c in mock_send.call_args_list:
        v = c.kwargs.get("view")
        if v is not None:
            views.append(v)
    return views


def sent_embeds(mock_send):
    embeds = []
    for c in mock_send.call_args_list:
        e = c.kwargs.get("embed")
        if e is not None:
            embeds.append(e)
    return embeds


class TestPanelCommandRegistration(unittest.TestCase):
    def test_command_exists_and_is_prefix_only_no_hybrid_node(self):
        cog_attr = Forums.__dict__.get("forum_panel")
        self.assertIsNotNone(cog_attr, "forum_panel command missing")
        self.assertIsInstance(cog_attr, commands.Command)
        self.assertNotIsInstance(cog_attr, commands.HybridCommand)
        self.assertEqual(cog_attr.name, "forumpanel")
        # must not register as a slash command
        self.assertFalse(getattr(cog_attr, "with_app_command", True) is True
                         and isinstance(cog_attr, commands.HybridCommand))

    def test_select_filtered_to_forum_only(self):
        cog, _ = make_cog()
        view = forums_mod.ForumDeletePanelView(cog, owner_id=111)
        selects = [c for c in view.children
                   if isinstance(c, discord.ui.ChannelSelect)]
        self.assertEqual(len(selects), 1)
        self.assertIn(discord.ChannelType.forum, selects[0].channel_types)


class TestPanelOpening(unittest.IsolatedAsyncioTestCase):
    async def test_opening_allowed_sends_panel_ephemeral(self):
        cog, _ = make_cog()
        ctx = make_ctx()
        with allow():
            await Forums.forum_panel.callback(cog, ctx)
        ctx.defer.assert_called_once()
        self.assertTrue(ctx.defer.call_args.kwargs.get("ephemeral"))
        views = sent_views(ctx.send)
        self.assertTrue(any(isinstance(v, forums_mod.ForumDeletePanelView)
                            for v in views))

    async def test_opening_denied_no_panel(self):
        cog, _ = make_cog()
        ctx = make_ctx()
        with deny():
            await Forums.forum_panel.callback(cog, ctx)
        ctx.defer.assert_called_once()
        views = sent_views(ctx.send)
        self.assertFalse(any(isinstance(v, forums_mod.ForumDeletePanelView)
                             for v in views))
        # a polite feedback message was sent
        self.assertTrue(sent_embeds(ctx.send))


class TestSelectStep(unittest.IsolatedAsyncioTestCase):
    def _view_with_select_value(self, cog, value):
        view = forums_mod.ForumDeletePanelView(cog, owner_id=111)
        select = [c for c in view.children
                  if isinstance(c, discord.ui.ChannelSelect)][0]
        select._values = [value]
        return view, select

    async def test_select_shows_confirm_no_delete_yet(self):
        cog, _ = make_cog()
        forum = make_forum()
        view, select = self._view_with_select_value(cog, forum)
        interaction = make_interaction()
        with allow():
            await select.callback(interaction)
        interaction.response.defer.assert_called_once()
        forum.delete.assert_not_called()
        views = sent_views(interaction.followup.send)
        confirms = [v for v in views
                    if isinstance(v, forums_mod.ForumDeleteConfirmView)]
        self.assertEqual(len(confirms), 1)
        self.assertEqual(confirms[0].forum.id, forum.id)
        # the channel name must appear in the confirmation text
        embeds = sent_embeds(interaction.followup.send)
        self.assertTrue(any("duyurular" in (e.description or "")
                            for e in embeds))
        # ephemeral
        for c in interaction.followup.send.call_args_list:
            self.assertTrue(c.kwargs.get("ephemeral"))

    async def test_select_rejects_non_forum_channel(self):
        cog, _ = make_cog()
        ch = make_non_forum()
        view, select = self._view_with_select_value(cog, ch)
        interaction = make_interaction()
        with allow():
            await select.callback(interaction)
        ch.delete.assert_not_called()
        views = sent_views(interaction.followup.send)
        self.assertFalse(any(isinstance(v, forums_mod.ForumDeleteConfirmView)
                             for v in views))
        self.assertTrue(sent_embeds(interaction.followup.send))

    async def test_select_rejects_other_guild_forum(self):
        cog, _ = make_cog()
        forum = make_forum(guild_id=999)
        view, select = self._view_with_select_value(cog, forum)
        interaction = make_interaction()
        with allow():
            await select.callback(interaction)
        forum.delete.assert_not_called()
        views = sent_views(interaction.followup.send)
        self.assertFalse(any(isinstance(v, forums_mod.ForumDeleteConfirmView)
                             for v in views))

    async def test_select_permission_revoked_no_confirm(self):
        cog, _ = make_cog()
        forum = make_forum()
        view, select = self._view_with_select_value(cog, forum)
        interaction = make_interaction()
        with deny():
            await select.callback(interaction)
        forum.delete.assert_not_called()
        views = sent_views(interaction.followup.send)
        self.assertFalse(any(isinstance(v, forums_mod.ForumDeleteConfirmView)
                             for v in views))

    async def test_panel_rejects_other_user(self):
        cog, _ = make_cog()
        view = forums_mod.ForumDeletePanelView(cog, owner_id=111)
        interaction = make_interaction(user_id=999)
        self.assertFalse(await view.interaction_check(interaction))


class TestConfirmStep(unittest.IsolatedAsyncioTestCase):
    async def test_confirm_deletes_via_helper(self):
        cog, _ = make_cog()
        forum = make_forum()
        view = forums_mod.ForumDeleteConfirmView(cog, owner_id=111, forum=forum)
        interaction = make_interaction()
        with allow():
            await view.confirm_btn.callback(interaction)
        interaction.response.defer.assert_called_once()
        forum.delete.assert_called_once()
        # ephemeral feedback
        self.assertTrue(sent_embeds(interaction.followup.send))

    async def test_confirm_cancel_does_not_delete(self):
        cog, _ = make_cog()
        forum = make_forum()
        view = forums_mod.ForumDeleteConfirmView(cog, owner_id=111, forum=forum)
        interaction = make_interaction()
        with allow():
            await view.cancel_btn.callback(interaction)
        forum.delete.assert_not_called()

    async def test_confirm_other_user_cannot_delete(self):
        cog, _ = make_cog()
        forum = make_forum()
        view = forums_mod.ForumDeleteConfirmView(cog, owner_id=111, forum=forum)
        interaction = make_interaction(user_id=999)
        with allow():
            await view.confirm_btn.callback(interaction)
        forum.delete.assert_not_called()

    async def test_confirm_permission_revoked_no_delete(self):
        cog, _ = make_cog()
        forum = make_forum()
        view = forums_mod.ForumDeleteConfirmView(cog, owner_id=111, forum=forum)
        interaction = make_interaction()
        with deny():
            await view.confirm_btn.callback(interaction)
        forum.delete.assert_not_called()
        self.assertTrue(sent_embeds(interaction.followup.send))

    async def test_confirm_rejects_non_forum_at_confirm_time(self):
        cog, _ = make_cog()
        ch = make_non_forum()
        view = forums_mod.ForumDeleteConfirmView(cog, owner_id=111, forum=ch)
        interaction = make_interaction()
        with allow():
            await view.confirm_btn.callback(interaction)
        ch.delete.assert_not_called()

    async def test_confirm_rejects_other_guild_at_confirm_time(self):
        cog, _ = make_cog()
        forum = make_forum(guild_id=999)
        view = forums_mod.ForumDeleteConfirmView(cog, owner_id=111, forum=forum)
        interaction = make_interaction()
        with allow():
            await view.confirm_btn.callback(interaction)
        forum.delete.assert_not_called()


class TestLegacyRegression(unittest.IsolatedAsyncioTestCase):
    async def test_prefix_forum_sil_still_calls_delete_helper(self):
        cog, _ = make_cog()
        cog._delete_forum = AsyncMock()
        ctx = make_ctx()
        forum = make_forum()
        await Forums.forum_sil.callback(cog, ctx, forum)
        cog._delete_forum.assert_called_once_with(ctx, forum)

    async def test_slash_forum_sil_sub_still_calls_delete_helper(self):
        cog, _ = make_cog()
        cog._delete_forum = AsyncMock()
        ctx = make_ctx()
        forum = make_forum()
        await Forums.forum_sil_sub.callback(cog, ctx, forum)
        cog._delete_forum.assert_called_once_with(ctx, forum)


if __name__ == "__main__":
    unittest.main()
