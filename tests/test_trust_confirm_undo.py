"""UX-E trust flows: purge preview + confirm/undo helpers.

No live Discord: fake objects are used over messages/channels/members.
"""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
import Commands.administration.moderation as mod  # noqa: E402
import Commands.administration.setup as setup_mod  # noqa: E402

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)


def make_msg(age_days=0, pinned=False):
    return SimpleNamespace(created_at=NOW - timedelta(days=age_days), pinned=pinned)


class TestPurgePreviewCounts(unittest.TestCase):
    def test_counts_found_pinned_and_old(self):
        msgs = [make_msg(0), make_msg(20), make_msg(15, pinned=True), make_msg(1, pinned=True)]
        counts = mod.purge_preview_counts(msgs, now=NOW)
        self.assertEqual(counts, {"found": 4, "pinned": 2, "older_than_14d": 2})

    def test_empty_and_missing_attrs(self):
        self.assertEqual(
            mod.purge_preview_counts([], now=NOW),
            {"found": 0, "pinned": 0, "older_than_14d": 0},
        )
        self.assertEqual(
            mod.purge_preview_counts([SimpleNamespace()], now=NOW)["found"], 1
        )


class TestFormatPurgePreview(unittest.TestCase):
    def test_fallback_text_mentions_requested(self):
        text = mod.format_purge_preview(25, None)
        self.assertIn("25", text)
        self.assertIn("okunamadi", text)

    def test_counts_text_includes_old_and_pinned(self):
        text = mod.format_purge_preview(10, {"found": 7, "pinned": 2, "older_than_14d": 3})
        self.assertIn("7", text)
        self.assertIn("3", text)
        self.assertIn("14 gunden eski", text)
        self.assertIn("2", text)
        self.assertIn("sabitlenmis", text)

    def test_fewer_found_than_requested_says_so(self):
        text = mod.format_purge_preview(10, {"found": 4, "pinned": 0, "older_than_14d": 0})
        self.assertIn("daha fazla mesaj yok", text)


class TestChannelPurgePreview(unittest.IsolatedAsyncioTestCase):
    async def test_reads_history(self):
        msgs = [make_msg(0), make_msg(30)]

        class _Chan:
            id = 5

            def history(self, limit=100):
                async def _gen():
                    for m in msgs[:limit]:
                        yield m
                return _gen()

        counts = await mod.channel_purge_preview(_Chan(), 10)
        self.assertEqual(counts["found"], 2)
        self.assertEqual(counts["older_than_14d"], 1)

    async def test_no_history_returns_none(self):
        self.assertIsNone(await mod.channel_purge_preview(SimpleNamespace(id=1), 10))

    async def test_broken_history_returns_none_not_raise(self):
        class _Chan:
            id = 1

            def history(self, limit=100):
                raise RuntimeError("boom")

        self.assertIsNone(await mod.channel_purge_preview(_Chan(), 10))


def make_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user = MagicMock()
    interaction.user.id = user_id
    interaction.response = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()
    interaction.channel = MagicMock()
    interaction.guild = MagicMock()
    interaction.message = MagicMock()
    return interaction


def allow_panel():
    return patch.object(mod, "evaluate_kumiho_permissions", new=AsyncMock(return_value=True))


class TestModUndoView(unittest.IsolatedAsyncioTestCase):
    async def test_undo_executes_once(self):
        cog = mod.Moderation(MagicMock())
        on_undo = AsyncMock(return_value="geri alındı")
        view = mod.ModUndoView(cog, owner_id=111, on_undo=on_undo, summary="x")
        interaction = make_interaction(111)
        with allow_panel():
            await view.btn_undo.callback(interaction)
        on_undo.assert_called_once()
        # A second click cannot use it
        on_undo.reset_mock()
        with allow_panel():
            await view.btn_undo.callback(interaction)
        on_undo.assert_not_called()

    async def test_undo_other_user_blocked(self):
        cog = mod.Moderation(MagicMock())
        on_undo = AsyncMock(return_value="x")
        view = mod.ModUndoView(cog, owner_id=111, on_undo=on_undo, summary="x")
        with allow_panel():
            await view.btn_undo.callback(make_interaction(999))
        on_undo.assert_not_called()

    async def test_undo_failure_explained_not_swallowed(self):
        cog = mod.Moderation(MagicMock())
        on_undo = AsyncMock(side_effect=RuntimeError("api patladı"))
        view = mod.ModUndoView(cog, owner_id=111, on_undo=on_undo, summary="x")
        interaction = make_interaction(111)
        with allow_panel():
            await view.btn_undo.callback(interaction)
        sent = interaction.followup.send.call_args.args[0]
        self.assertIn("manuel", sent)
        # UX-I: the raw error text does not reach the user (the detail is only in the log)
        self.assertNotIn("api patladı", sent)


class TestBanAttachesUndo(unittest.IsolatedAsyncioTestCase):
    async def test_ban_success_offers_undo_and_undo_unbans(self):
        bot = MagicMock()
        bot.db.log_admin_event = AsyncMock()
        cog = mod.Moderation(bot)
        cog.bot = bot
        cog.unban = AsyncMock()

        author = SimpleNamespace(id=111, mention="<@111>",
                                 top_role=SimpleNamespace(position=10))
        guild = SimpleNamespace(
            id=42, owner_id=999,
            me=SimpleNamespace(top_role=SimpleNamespace(position=50)),
        )
        user = SimpleNamespace(id=222, mention="<@222>",
                               top_role=SimpleNamespace(position=1),
                               ban=AsyncMock())
        ctx = SimpleNamespace(
            bot=bot, guild=guild, author=author, channel=MagicMock(),
            defer=AsyncMock(), send=AsyncMock(), interaction=None,
            _kumiho_confirmed=True,  # execution path that passed the confirmation gate
        )
        await cog.ban.callback(cog, ctx, user, reason="spam")
        user.ban.assert_called_once()
        _, kwargs = ctx.send.call_args
        self.assertIsInstance(kwargs.get("view"), mod.ModUndoView)
        self.assertIn("Geri Al", kwargs["embed"].description)

        # Press Geri Al: unban must be called
        undo_ctx = SimpleNamespace(bot=bot, guild=guild, author=author)
        cog._panel_ctx = AsyncMock(return_value=undo_ctx)
        view = kwargs["view"]
        interaction = make_interaction(111)
        with allow_panel():
            await view.btn_undo.callback(interaction)
        cog.unban.assert_called_once()
        self.assertEqual(cog.unban.call_args.args[1], 222)


class TestDirectCommandGate(unittest.IsolatedAsyncioTestCase):
    def _setup(self):
        bot = MagicMock()
        bot.db.log_admin_event = AsyncMock()
        cog = mod.Moderation(bot)
        cog.bot = bot
        author = SimpleNamespace(id=111, mention="<@111>",
                                 top_role=SimpleNamespace(position=10))
        guild = SimpleNamespace(
            id=42, owner_id=999,
            me=SimpleNamespace(top_role=SimpleNamespace(position=50)),
        )
        return bot, cog, author, guild

    async def test_direct_purge_asks_confirm_without_deleting(self):
        bot, cog, author, guild = self._setup()
        channel = SimpleNamespace(
            id=100, mention="<#100>", purge=AsyncMock(return_value=list(range(6))),
        )
        ctx = SimpleNamespace(
            bot=bot, guild=guild, author=author, channel=channel,
            defer=AsyncMock(), send=AsyncMock(return_value=MagicMock(delete=AsyncMock())),
            interaction=None,
        )
        await cog.purge.callback(cog, ctx, 5)
        channel.purge.assert_not_called()
        _, kwargs = ctx.send.call_args
        view = kwargs.get("view")
        self.assertIsInstance(view, mod.ModConfirmView)
        self.assertEqual(view.action, "purge")
        self.assertEqual(view.cmd_name, "purge")
        self.assertIn("geri alınamaz", kwargs["embed"].description)

        # When confirmed, execution runs without a double confirmation
        ctx2 = SimpleNamespace(
            bot=bot, guild=guild, author=author, channel=channel,
            defer=AsyncMock(), send=AsyncMock(return_value=MagicMock(delete=AsyncMock())),
            interaction=None,
        )
        cog._panel_ctx = AsyncMock(return_value=ctx2)
        interaction = make_interaction(111)
        # discord.py Command.__call__ works correctly if the cog is bound; the test cog is
        # not registered on the bot, so we temporarily fake the binding and restore it.
        prev_cog = cog.purge.cog
        cog.purge.cog = cog
        try:
            with allow_panel():
                await view.btn_confirm.callback(interaction)
        finally:
            cog.purge.cog = prev_cog
        channel.purge.assert_called_once()
        self.assertTrue(ctx2._kumiho_confirmed)

    async def test_direct_ban_asks_confirm_without_banning(self):
        bot, cog, author, guild = self._setup()
        user = SimpleNamespace(id=222, mention="<@222>",
                               top_role=SimpleNamespace(position=1),
                               ban=AsyncMock())
        ctx = SimpleNamespace(
            bot=bot, guild=guild, author=author, channel=MagicMock(),
            defer=AsyncMock(), send=AsyncMock(), interaction=None,
        )
        await cog.ban.callback(cog, ctx, user, reason="spam")
        user.ban.assert_not_called()
        _, kwargs = ctx.send.call_args
        view = kwargs.get("view")
        self.assertIsInstance(view, mod.ModConfirmView)
        self.assertEqual(view.action, "ban")
        self.assertIn("Geri Al", kwargs["embed"].description)

    async def test_direct_clearwarn_asks_confirm_with_preview(self):
        bot, cog, author, guild = self._setup()
        bot.db.fetchone = AsyncMock(return_value={
            "user_id": 222, "mod_id": 333, "reason": "kufur"})
        ctx = SimpleNamespace(
            bot=bot, guild=guild, author=author, channel=MagicMock(),
            defer=AsyncMock(), send=AsyncMock(), interaction=None,
        )
        await cog.clearwarn.callback(cog, ctx, 7)
        bot.db.execute.assert_not_called()
        _, kwargs = ctx.send.call_args
        view = kwargs.get("view")
        self.assertIsInstance(view, mod.ModConfirmView)
        self.assertEqual(view.action, "clearwarn")
        self.assertIn("kufur", kwargs["embed"].description)

    async def test_confirm_dispatches_delete_channel_and_clearwarn(self):
        bot, cog, author, guild = self._setup()
        cog.delete_channel = AsyncMock()
        cog.clearwarn = AsyncMock()
        ctx = MagicMock()
        for action, payload in (
            ("delete_channel", {"channel": MagicMock()}),
            ("clearwarn", {"warn_id": 7}),
        ):
            view = mod.ModConfirmView(cog, owner_id=111, action=action, payload=payload)
            await view._execute(ctx)
        cog.delete_channel.assert_called_once()
        cog.clearwarn.assert_called_once()


class TestSetupResetConfirm(unittest.IsolatedAsyncioTestCase):
    def _interaction(self, user_id=111):
        interaction = MagicMock()
        interaction.user = MagicMock()
        interaction.user.id = user_id
        interaction.guild = SimpleNamespace(id=42)
        interaction.response = MagicMock()
        interaction.response.defer = AsyncMock()
        interaction.followup = MagicMock()
        interaction.followup.send = AsyncMock()
        interaction.edit_original_response = AsyncMock()
        interaction.message = SimpleNamespace(
            embeds=[discord.Embed(title="Panel", description="eski panel")])
        return interaction

    async def test_ask_shows_confirm_without_deleting(self):
        bot = MagicMock()
        bot.db.execute = AsyncMock()
        parent = SimpleNamespace(bot=bot)
        done = AsyncMock()
        interaction = self._interaction()
        view = await setup_mod._ask_reset_confirm(
            interaction, parent, done, "🗑️ Sıfırlansın mı?", "Ayarlar silinecek.")
        done.assert_not_called()
        _, kwargs = interaction.edit_original_response.call_args
        self.assertIsInstance(kwargs.get("view"), setup_mod.ResetConfirmView)
        self.assertIn("geri alınamaz", kwargs["embed"].description)

    async def test_confirm_executes_once(self):
        done = AsyncMock()
        view = setup_mod.ResetConfirmView(MagicMock(), owner_id=111, on_confirm=done)
        interaction = self._interaction(111)
        await view.btn_confirm.callback(interaction)
        done.assert_called_once()
        done.reset_mock()
        await view.btn_confirm.callback(interaction)
        done.assert_not_called()

    async def test_cancel_does_not_execute_and_restores(self):
        done = AsyncMock()
        parent = SimpleNamespace(bot=MagicMock())
        view = setup_mod.ResetConfirmView(MagicMock(), owner_id=111,
                                          on_confirm=done, parent_view=parent)
        interaction = self._interaction(111)
        await view.btn_cancel.callback(interaction)
        done.assert_not_called()
        _, kwargs = interaction.edit_original_response.call_args
        self.assertIs(kwargs.get("view"), parent)

    async def test_other_user_blocked(self):
        done = AsyncMock()
        view = setup_mod.ResetConfirmView(MagicMock(), owner_id=111, on_confirm=done)
        self.assertFalse(await view.interaction_check(self._interaction(999)))
        await view.btn_confirm.callback(self._interaction(999))
        done.assert_not_called()

    async def test_ticket_reset_asks_first(self):
        bot = MagicMock()
        bot.db.execute = AsyncMock()
        view = setup_mod.TicketSetupView(bot)
        interaction = self._interaction(111)
        await view.reset_setup.callback(interaction)
        bot.db.execute.assert_not_called()
        _, kwargs = interaction.edit_original_response.call_args
        self.assertIsInstance(kwargs.get("view"), setup_mod.ResetConfirmView)


if __name__ == "__main__":
    unittest.main()
