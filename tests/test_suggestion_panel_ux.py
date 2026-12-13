"""UX-J: tests for the suggestion approve/reject/consider panel (Select, no ID typing).

No live Discord connection: AsyncMock + fake DB around interaction/cog.
Scope: f.oneripanel prefix-only entry, pending suggestions via Select,
Approve/Reject/Consider -> reason modal -> existing _update_status path.
Preservation of the legacy f.suggest approve <id> flow is also verified.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.suggestions as sug  # noqa: E402
from core.checks import CommandNotAllowed  # noqa: E402
import discord  # noqa: E402
from discord.ext import commands  # noqa: E402


def make_interaction(user_id=111):
    interaction = MagicMock()
    interaction.user = MagicMock()
    interaction.user.id = user_id
    interaction.response = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.response.send_message = AsyncMock()
    interaction.response.send_modal = AsyncMock()
    interaction.edit_original_response = AsyncMock()
    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()
    interaction.channel = MagicMock()
    interaction.guild = MagicMock()
    interaction.guild.id = 999
    interaction.guild.owner_id = 4242
    interaction.message = MagicMock()
    interaction.client = MagicMock()
    return interaction


def make_cog():
    bot = SimpleNamespace(user=None)
    cog = sug.Suggestions(bot)
    # panel-path ctx factory: return a fake ctx
    panel_ctx = MagicMock()
    panel_ctx.author = MagicMock()
    panel_ctx.guild = MagicMock()
    panel_ctx.bot = bot
    cog.bot = bot
    bot.get_context = AsyncMock(return_value=panel_ctx)
    bot.db = MagicMock()
    cog._update_status = AsyncMock()
    return cog, bot, panel_ctx


def allow_panel():
    return patch.object(
        sug, "evaluate_kumiho_permissions", new=AsyncMock(return_value=True)
    )


def deny_panel():
    return patch.object(
        sug,
        "evaluate_kumiho_permissions",
        new=AsyncMock(side_effect=CommandNotAllowed("yetki yok")),
    )


ROWS = [
    {"suggestion_id": 7, "text": "Park cevresi guvenligi"},
    {"suggestion_id": 8, "text": "Kutuphane calisma saatleri"},
]


class TestPanelOpen(unittest.IsolatedAsyncioTestCase):
    async def test_empty_pending_polite_message_no_view(self):
        cog, bot, _ = make_cog()
        bot.db.fetchall = AsyncMock(return_value=[])
        ctx = MagicMock()
        ctx.guild.id = 999
        ctx.author.id = 111
        ctx.defer = AsyncMock()
        ctx.send = AsyncMock()
        ctx.bot = bot
        await sug.Suggestions.oneripanel.callback(cog, ctx)
        self.assertEqual(ctx.defer.call_count, 1)
        bot.db.fetchall.assert_awaited_once()
        query = bot.db.fetchall.call_args.args[0]
        self.assertIn("status='pending'", query)
        self.assertEqual(bot.db.fetchall.call_args.args[1], "999")
        ctx.send.assert_awaited_once()
        _, kwargs = ctx.send.call_args
        self.assertIsNone(kwargs.get("view"))
        self.assertIn("Bekleyen Öneri Yok", kwargs["embed"].title)

    async def test_panel_opened_with_pending_rows(self):
        cog, bot, _ = make_cog()
        bot.db.fetchall = AsyncMock(return_value=ROWS)
        ctx = MagicMock()
        ctx.guild.id = 999
        ctx.author.id = 111
        ctx.defer = AsyncMock()
        ctx.send = AsyncMock()
        ctx.bot = bot
        await sug.Suggestions.oneripanel.callback(cog, ctx)
        _, kwargs = ctx.send.call_args
        view = kwargs["view"]
        self.assertIsInstance(view, sug.SuggestionReviewPanel)
        self.assertEqual(view.owner_id, 111)
        self.assertIs(view.cog, cog)


class TestPanelStructure(unittest.IsolatedAsyncioTestCase):
    def test_select_values_are_real_suggestion_ids(self):
        cog, _, _ = make_cog()
        view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
        select = next(
            c for c in view.children if isinstance(c, sug.SuggestionReviewSelect)
        )
        self.assertEqual([o.value for o in select.options], ["7", "8"])
        for opt in select.options:
            self.assertTrue(opt.value.isdigit())
            self.assertNotIn("Park", opt.value)
        labels = [c.label for c in view.children if isinstance(c, discord.ui.Button)]
        for expected in ("✅ Onayla", "❌ Reddet", "🔵 Değerlendir"):
            self.assertIn(expected, labels)

    async def test_no_new_hybrid_node(self):
        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.none())
        try:
            await bot.load_extension("Commands.suggestions")
            names = [c.name for c in bot.walk_commands()]
            self.assertIn("oneripanel", names)
            tree_names = [c.name for c in bot.tree.get_commands()]
            self.assertNotIn("oneripanel", tree_names)
            cmd = next(c for c in bot.walk_commands() if c.name == "oneripanel")
            self.assertNotIsInstance(cmd, commands.HybridCommand)
            self.assertTrue(cmd.checks, "kumiho_check checks missing")
            # legacy hybrid group/subcommands remain unchanged
            for expected in ("suggest",):
                self.assertIn(expected, names)
        finally:
            try:
                await bot.unload_extension("Commands.suggestions")
            except Exception:
                pass

    async def test_interaction_check_owner_only(self):
        cog, _, _ = make_cog()
        view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
        self.assertTrue(await view.interaction_check(make_interaction(111)))
        other = make_interaction(999)
        self.assertFalse(await view.interaction_check(other))
        other.response.send_message.assert_awaited()
        _, kwargs = other.response.send_message.call_args
        self.assertTrue(kwargs.get("ephemeral"))


class TestSelectCallback(unittest.IsolatedAsyncioTestCase):
    async def _select(self, view, interaction):
        select = next(
            c for c in view.children if isinstance(c, sug.SuggestionReviewSelect)
        )
        select._values = ["8"]
        await select.callback(interaction)

    async def test_select_sets_selected_id_and_enables_buttons(self):
        cog, _, _ = make_cog()
        view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
        with allow_panel():
            await self._select(view, make_interaction(111))
        self.assertEqual(view.selected_id, 8)
        buttons = [c for c in view.children if isinstance(c, discord.ui.Button)]
        self.assertTrue(all(not b.disabled for b in buttons))

    async def test_select_other_user_rejected_selection_unchanged(self):
        cog, _, _ = make_cog()
        view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
        interaction = make_interaction(999)
        with allow_panel():
            await self._select(view, interaction)
        self.assertIsNone(view.selected_id)
        interaction.response.send_message.assert_awaited()

    async def test_select_permission_denied_rejected(self):
        cog, _, _ = make_cog()
        view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
        interaction = make_interaction(111)
        with deny_panel():
            await self._select(view, interaction)
        self.assertIsNone(view.selected_id)
        interaction.response.send_message.assert_awaited()
        _, kwargs = interaction.response.send_message.call_args
        self.assertTrue(kwargs.get("ephemeral"))


class TestButtonFlow(unittest.IsolatedAsyncioTestCase):
    def _view_with_selection(self, cog):
        view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
        view.selected_id = 7
        for c in view.children:
            c.disabled = False
        return view

    async def test_button_without_selection_no_modal(self):
        cog, _, _ = make_cog()
        view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
        interaction = make_interaction(111)
        with allow_panel():
            await view.btn_approve.callback(interaction)
        interaction.response.send_modal.assert_not_called()
        interaction.response.send_message.assert_awaited()

    async def test_button_permission_denied_no_modal(self):
        cog, _, _ = make_cog()
        view = self._view_with_selection(cog)
        interaction = make_interaction(111)
        with deny_panel():
            await view.btn_deny.callback(interaction)
        interaction.response.send_modal.assert_not_called()
        interaction.response.send_message.assert_awaited()

    async def test_button_other_user_no_modal(self):
        cog, _, _ = make_cog()
        view = self._view_with_selection(cog)
        interaction = make_interaction(999)
        with allow_panel():
            await view.btn_consider.callback(interaction)
        interaction.response.send_modal.assert_not_called()

    async def test_button_opens_reason_modal_for_action(self):
        cog, _, _ = make_cog()
        view = self._view_with_selection(cog)
        interaction = make_interaction(111)
        with allow_panel():
            await view.btn_approve.callback(interaction)
        interaction.response.send_modal.assert_awaited_once()
        modal = interaction.response.send_modal.call_args.args[0]
        self.assertIsInstance(modal, sug.SuggestionReasonModal)
        self.assertEqual(modal.action, "approve")
        self.assertIs(modal.panel_message, interaction.message)


class TestReasonModal(unittest.IsolatedAsyncioTestCase):
    async def _submit(self, cog, view, interaction, action="approve", reason="uygun"):
        modal = sug.SuggestionReasonModal(
            view, action, panel_message=interaction.message
        )
        modal.reason = SimpleNamespace(value=reason)
        with allow_panel():
            await modal.on_submit(interaction)
        return modal

    async def test_modal_approve_calls_update_status_exact_mapping(self):
        cog, _, panel_ctx = make_cog()
        view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
        view.selected_id = 7
        interaction = make_interaction(111)
        await self._submit(cog, view, interaction)
        self.assertEqual(interaction.response.defer.call_count, 1)
        cog._update_status.assert_awaited_once()
        args = cog._update_status.call_args.args
        self.assertIs(args[0], panel_ctx)
        self.assertEqual(args[1], 7)
        self.assertEqual(args[2], "approved")
        self.assertEqual(args[3], discord.Color.green())
        self.assertEqual(args[4], "✅ Onaylandı")
        self.assertEqual(args[5], "uygun")

    async def test_modal_deny_and_consider_mappings(self):
        cases = [
            ("deny", "denied", discord.Color.red(), "❌ Reddedildi"),
            ("consider", "considered", discord.Color.blue(), "🔵 Değerlendiriliyor"),
        ]
        for action, status, color, text in cases:
            cog, _, _ = make_cog()
            view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
            view.selected_id = 8
            interaction = make_interaction(111)
            await self._submit(cog, view, interaction, action=action, reason="")
            args = cog._update_status.call_args.args
            self.assertEqual(args[1:5], (8, status, color, text), action)
            self.assertEqual(args[5], "")

    async def test_modal_permission_denied_no_update(self):
        cog, _, _ = make_cog()
        view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
        view.selected_id = 7
        interaction = make_interaction(111)
        modal = sug.SuggestionReasonModal(
            view, "approve", panel_message=interaction.message
        )
        modal.reason = SimpleNamespace(value="x")
        with deny_panel():
            await modal.on_submit(interaction)
        cog._update_status.assert_not_awaited()

    async def test_modal_other_user_no_update(self):
        cog, _, _ = make_cog()
        view = sug.SuggestionReviewPanel(cog, owner_id=111, rows=ROWS)
        view.selected_id = 7
        interaction = make_interaction(999)
        await self._submit(cog, view, interaction)
        cog._update_status.assert_not_awaited()


class TestLegacyFlowRegression(unittest.IsolatedAsyncioTestCase):
    """The legacy f.suggest approve|deny|consider <id> flow must remain unchanged."""

    async def _run_legacy(self, name, sid=42, reason="not"):
        cog, _, _ = make_cog()
        ctx = MagicMock()
        ctx.defer = AsyncMock()
        ctx.bot = cog.bot
        cb = getattr(sug.Suggestions, name).callback
        await cb(cog, ctx, sid, reason=reason)
        return cog

    async def test_legacy_approve_mapping(self):
        cog = await self._run_legacy("suggest_approve")
        args = cog._update_status.call_args.args
        self.assertEqual(args[1:], (42, "approved", discord.Color.green(),
                                    "✅ Onaylandı", "not"))

    async def test_legacy_deny_mapping(self):
        cog = await self._run_legacy("suggest_deny")
        args = cog._update_status.call_args.args
        self.assertEqual(args[1:], (42, "denied", discord.Color.red(),
                                    "❌ Reddedildi", "not"))

    async def test_legacy_consider_mapping(self):
        cog = await self._run_legacy("suggest_consider")
        args = cog._update_status.call_args.args
        self.assertEqual(args[1:], (42, "considered", discord.Color.blue(),
                                    "🔵 Değerlendiriliyor", "not"))


class _FakeDB:
    def __init__(self):
        self.executed = []

    async def fetchone(self, query, *args):
        if "FROM suggestions" in query:
            return {
                "suggestion_id": args[1],
                "text": "Gercek oneri metni",
                "author_id": "222",
                "message_id": "5555",
                "status": "pending",
                "reason": "",
            }
        if "suggestion_config" in query:
            return {"channel_id": "777"}
        return None

    async def execute(self, query, *args):
        self.executed.append((query, args))


class TestUpdateStatusRegression(unittest.IsolatedAsyncioTestCase):
    async def test_update_status_db_and_card_rewrite(self):
        db = _FakeDB()
        bot = SimpleNamespace(user=None, db=db)
        cog = sug.Suggestions.__new__(sug.Suggestions)
        cog.bot = bot

        msg = MagicMock()
        msg.edit = AsyncMock()
        chan = MagicMock()
        chan.id = 777
        chan.mention = "<#777>"
        chan.fetch_message = AsyncMock(return_value=msg)
        member_avatar = SimpleNamespace(url="https://cdn.example/a.png")
        member = SimpleNamespace(
            id=222, name="onerisahibi", display_avatar=member_avatar
        )
        guild = MagicMock()
        guild.id = 999
        guild.get_channel = MagicMock(return_value=chan)
        guild.get_member = MagicMock(return_value=member)

        ctx = MagicMock()
        ctx.bot = bot
        ctx.guild = guild
        ctx.author = SimpleNamespace(id=111, mention="<@111>")
        ctx.send = AsyncMock()

        await sug.Suggestions._update_status(
            cog, ctx, 42, "approved", discord.Color.green(),
            "✅ Onaylandı", "tesekkurler",
        )
        updates = [a for q, a in db.executed if q.startswith("UPDATE suggestions")]
        self.assertEqual(updates, [("approved", "tesekkurler", 42)])
        msg.edit.assert_awaited_once()
        embed = msg.edit.call_args.kwargs["embed"]
        self.assertEqual(embed.title, "💡 Öneri #42")
        fields = {f.name: f.value for f in embed.fields}
        self.assertEqual(fields["Durum"], "✅ Onaylandı")
        self.assertEqual(fields["Yetkili Notu"], "tesekkurler")
        ctx.send.assert_awaited_once()
        self.assertIn("Güncellendi", ctx.send.call_args.kwargs["embed"].title)


class TestBareSuggestHelpDistinction(unittest.TestCase):
    """E25: the help text must mention the bare /suggest distinction."""

    def test_help_key_mentions_bare_command_split(self):
        from core.i18n import t

        tr = t("cmd.suggest.help", "tr")
        self.assertIn("metinsiz", tr)
        self.assertIn("kurulum panelini", tr)
        en = t("cmd.suggest.help", "en")
        self.assertIn("bare", en)
        self.assertIn("setup panel", en)

    def test_docstring_mentions_bare_command_split(self):
        doc = (sug.Suggestions.suggest.callback.__doc__ or "")
        self.assertIn("Bare `/suggest`", doc)
        self.assertIn("Manage Server", doc)


if __name__ == "__main__":
    unittest.main()
