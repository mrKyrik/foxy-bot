"""NEXT-B (E5-B2/B3/B6): modpanel history button + warn Undo + log period filter."""
import os
import sys
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import Commands.administration.moderation as mod  # noqa: E402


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
    interaction.channel = MagicMock()
    interaction.guild = MagicMock()
    interaction.message = MagicMock()
    return interaction


def allow_panel():
    return patch.object(mod, "evaluate_kumiho_permissions", new=AsyncMock(return_value=True))


def make_cog(db=None):
    bot = MagicMock()
    bot.db = db
    cog = mod.Moderation(bot)
    cog.bot = bot
    return cog, bot


def make_member():
    member = MagicMock(spec=discord.Member)
    member.id = 222
    member.display_name = "Hedef"
    member.mention = "<@222>"
    member.is_timed_out.return_value = False
    return member


class TestPanelHistoryButton(unittest.IsolatedAsyncioTestCase):
    async def test_history_button_opens_member_select(self):
        cog, bot = make_cog()
        view = mod.ModPanelView(cog, owner_id=111, loc="tr")
        self.assertIn("Geçmiş", [c.label for c in view.children])
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await view.btn_history.callback(interaction)
        _, kwargs = interaction.followup.send.call_args
        select_view = kwargs.get("view")
        self.assertIsInstance(select_view, mod.MemberSelectView)
        self.assertEqual(select_view.children[0].action_type, "history")

    async def test_member_select_history_sends_modlogs_embed(self):
        # Fake DB: fetch_admin_events returns one row; panel path must reuse
        # the shared _modlogs_embed (target = selected member).
        db = MagicMock()
        db.fetch_admin_events = AsyncMock(return_value=[{
            "admin_id": "999", "action_type": "KICK", "target_id": "222",
            "reason": "spam", "timestamp": "2026-12-13 10:00:00",
        }])
        cog, bot = make_cog(db=db)
        member = make_member()
        select = mod.MemberSelect("history", cog, owner_id=111)
        select._values = [member]
        interaction = make_interaction(user_id=111)
        interaction.guild.get_member.return_value = None
        with allow_panel():
            await select.callback(interaction)
        interaction.response.defer.assert_called()
        _, kwargs = interaction.followup.send.call_args
        embed = kwargs.get("embed")
        self.assertIsNotNone(embed)
        self.assertIn("Mod Log", embed.title)
        self.assertIn("KICK", embed.description)
        # the query must target the member (same filter as the log list)
        _, qkwargs = db.fetch_admin_events.call_args
        self.assertEqual(qkwargs.get("target_id"), 222)


class TestWarnUndoWiring(unittest.IsolatedAsyncioTestCase):
    def set_input(self, modal, attr, val):
        setattr(modal, attr, SimpleNamespace(value=val))

    async def test_reason_modal_warn_confirm_is_reversible(self):
        cog, bot = make_cog()
        cog.warn = AsyncMock()
        member = make_member()
        modal = mod.ReasonModal("warn", member, cog)
        self.set_input(modal, 'reason', "spam")
        interaction = make_interaction(user_id=111)
        with allow_panel():
            await modal.on_submit(interaction)
        _, kwargs = interaction.followup.send.call_args
        embed = kwargs.get("embed")
        # irreversible=False -> "Geri Al" (Undo) will be offered (confirm_reversible)
        self.assertIn("Geri Al", embed.description)
        self.assertNotIn("geri alınamaz", embed.description)

    async def test_warn_sends_undo_view_and_undo_deletes_row(self):
        db = MagicMock()
        db.execute = AsyncMock()
        db.fetchall = AsyncMock(return_value=[{"warn_id": 41}, {"warn_id": 42}])
        db.log_admin_event = AsyncMock()
        cog, bot = make_cog(db=db)
        bot.dispatch = MagicMock()

        member = make_member()
        member.top_role.position = 1
        author = MagicMock()
        author.id = 111
        author.mention = "<@111>"
        author.top_role.position = 10
        guild = MagicMock()
        guild.id = 555
        guild.owner_id = 999
        guild.me.top_role.position = 20

        ctx = MagicMock()
        ctx.bot = bot
        ctx.guild = guild
        ctx.author = author
        ctx.defer = AsyncMock()
        ctx.send = AsyncMock()
        with patch.object(cog, "can_moderate", new=AsyncMock(return_value=True)):
            await cog.warn.callback(cog, ctx, member, reason="spam")
        _, kwargs = ctx.send.call_args
        view = kwargs.get("view")
        self.assertIsInstance(view, mod.ModUndoView)
        self.assertEqual(view.cmd_name, "warn")

        # Undo path: the latest warn_id (42) must be deleted
        undo_ctx = MagicMock()
        undo_ctx.bot = bot
        undo_ctx.guild = guild
        undo_ctx.author = author
        bot.get_context = AsyncMock(return_value=undo_ctx)
        interaction = make_interaction(user_id=111)
        result = await view.on_undo(interaction)
        self.assertIn("42", result)
        delete_calls = [c for c in db.execute.call_args_list if "DELETE FROM warns" in str(c)]
        self.assertEqual(len(delete_calls), 1)
        self.assertEqual(delete_calls[0].args[1], 42)


class TestModlogPeriod(unittest.IsolatedAsyncioTestCase):
    def test_parse_period_values(self):
        p = mod.parse_modlog_period
        self.assertEqual(p("7g"), 7)
        self.assertEqual(p("30g"), 30)
        self.assertEqual(p("7"), 7)
        self.assertEqual(p("7gun"), 7)
        self.assertEqual(p("7gün"), 7)
        self.assertEqual(p("14d"), 14)
        self.assertEqual(p(7), 7)
        self.assertEqual(p("bu hafta"), 7)
        self.assertEqual(p("bu ay"), 30)
        self.assertIsNone(p("hepsi"))
        self.assertIsNone(p("all"))
        self.assertIsNone(p(""))
        self.assertIsNone(p(None))
        self.assertIsNone(p("bilinmeyen"))

    def test_parse_period_strict_sentinel(self):
        s = mod.parse_modlog_period_strict
        inv = mod.MODLOG_PERIOD_INVALID
        # Accepted spellings preserved (hafta/7g/7gun parse).
        self.assertEqual(s("hafta"), 7)
        self.assertEqual(s("7g"), 7)
        self.assertEqual(s("7gun"), 7)
        self.assertEqual(s("10"), 10)
        self.assertIsNone(s("hepsi"))
        self.assertIsNone(s(""))
        self.assertIsNone(s(None))
        # Unknown values are the sentinel, not silent hepsi.
        self.assertIs(s("xyzqq"), inv)
        self.assertIs(s("bilinmeyen"), inv)
        self.assertIs(s("0"), inv)
        self.assertIs(s(0), inv)
        self.assertIs(s(True), inv)
        # Legacy parser contract unchanged: unknown still None.
        self.assertIsNone(mod.parse_modlog_period("xyzqq"))

    async def test_embed_unknown_donem_names_valid_values(self):
        db = MagicMock()
        db.fetch_admin_events = AsyncMock(return_value=[])
        cog, bot = make_cog(db=db)
        guild = MagicMock()
        guild.id = 555
        embed = await cog._modlogs_embed(
            guild, make_member(), "tr", limit=10, donem="xyzqq")
        db.fetch_admin_events.assert_not_called()
        self.assertIn("xyzqq", embed.description)
        self.assertIn("7g", embed.description)
        self.assertIn("30g", embed.description)
        self.assertIn("hepsi", embed.description)

    async def test_embed_hafta_donem_still_valid(self):
        db = MagicMock()
        db.fetch_admin_events = AsyncMock(return_value=[])
        cog, bot = make_cog(db=db)
        guild = MagicMock()
        guild.id = 555
        embed = await cog._modlogs_embed(
            guild, make_member(), "tr", limit=10, donem="hafta")
        db.fetch_admin_events.assert_called()
        self.assertIn("7", embed.description)

    def test_modlog_since_cutoff(self):
        from datetime import datetime, timezone
        now = datetime(2026, 12, 13, 12, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(mod.modlog_since("7g", now=now), "2026-12-06 12:00:00")
        self.assertEqual(mod.modlog_since("30g", now=now), "2026-11-13 12:00:00")
        self.assertIsNone(mod.modlog_since("hepsi", now=now))

    def test_filter_rows_drops_old_keeps_new_and_unknown_ts(self):
        rows = [
            {"timestamp": "2026-12-12 10:00:00", "action_type": "NEW"},
            {"timestamp": "2026-01-01 10:00:00", "action_type": "OLD"},
            {"action_type": "NOTS"},
        ]
        kept = mod.filter_modlog_rows(rows, "2026-12-06 12:00:00")
        self.assertEqual([r["action_type"] for r in kept], ["NEW", "NOTS"])
        self.assertEqual(len(mod.filter_modlog_rows(rows, None)), 3)

    async def test_db_fetch_admin_events_since_query(self):
        from core.database import Database
        db = Database.__new__(Database)
        captured = {}
        async def fake_fetchall(query, *args):
            captured["q"] = query
            captured["args"] = args
            return []
        db.fetchall = fake_fetchall
        await db.fetch_admin_events(555, target_id=222, limit=10, since="2026-12-06 12:00:00")
        self.assertIn("timestamp >= ?", captured["q"])
        self.assertIn("target_id = ?", captured["q"])
        self.assertEqual(captured["args"], ("555", "222", "2026-12-06 12:00:00"))
        # Without since, old behavior: no timestamp condition
        await db.fetch_admin_events(555)
        self.assertNotIn("timestamp >=", captured["q"])
        self.assertEqual(captured["args"], ("555",))

    def _handler_ctx(self, cog):
        ctx = MagicMock()
        ctx.bot = cog.bot
        ctx.guild = MagicMock()
        ctx.guild.id = 555
        ctx.guild.get_member.return_value = None
        ctx.author = MagicMock()
        ctx.author.id = 111
        ctx.defer = AsyncMock()
        ctx.send = AsyncMock()
        return ctx

    async def test_handler_donem_filters_rows_and_passes_since(self):
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc)
        recent = (now - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")
        old = (now - timedelta(days=40)).strftime("%Y-%m-%d %H:%M:%S")
        db = MagicMock()
        # Fake that ignores since: the filter must be applied handler-side
        db.fetch_admin_events = AsyncMock(return_value=[
            {"admin_id": "999", "action_type": "RECENT", "target_id": "222",
             "reason": "r", "timestamp": recent},
            {"admin_id": "999", "action_type": "OLDONE", "target_id": "222",
             "reason": "r", "timestamp": old},
        ])
        cog, bot = make_cog(db=db)
        ctx = self._handler_ctx(cog)
        await cog.modlogs.callback(cog, ctx, None, 10, "7g")
        _, qkwargs = db.fetch_admin_events.call_args
        self.assertIsNotNone(qkwargs.get("since"))
        embed = ctx.send.call_args.kwargs["embed"]
        self.assertIn("RECENT", embed.description)
        self.assertNotIn("OLDONE", embed.description)
        self.assertIn("Son 7 gün", embed.title)

    async def test_handler_donem_fallback_without_since_kwarg(self):
        # Fake with the old signature (does not accept since): TypeError fallback + filter
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc)
        recent = (now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        old = (now - timedelta(days=90)).strftime("%Y-%m-%d %H:%M:%S")
        class LegacyDB:
            async def fetch_admin_events(self, guild_id=None, target_id=None, limit=10):
                return [
                    {"admin_id": "999", "action_type": "RECENT", "target_id": "222",
                     "reason": "r", "timestamp": recent},
                    {"admin_id": "999", "action_type": "OLDONE", "target_id": "222",
                     "reason": "r", "timestamp": old},
                ]
        cog, bot = make_cog(db=LegacyDB())
        ctx = self._handler_ctx(cog)
        await cog.modlogs.callback(cog, ctx, None, 10, donem="30g")
        embed = ctx.send.call_args.kwargs["embed"]
        self.assertIn("RECENT", embed.description)
        self.assertNotIn("OLDONE", embed.description)

    async def test_handler_empty_period_text_and_default_unchanged(self):
        db = MagicMock()
        db.fetch_admin_events = AsyncMock(return_value=[])
        cog, bot = make_cog(db=db)
        ctx = self._handler_ctx(cog)
        await cog.modlogs.callback(cog, ctx, None, 10, "7g")
        embed = ctx.send.call_args.kwargs["embed"]
        self.assertIn("Son 7 günde kayıt bulunamadı", embed.description)
        # Old behavior without parameters: generic empty text
        ctx2 = self._handler_ctx(cog)
        await cog.modlogs.callback(cog, ctx2, None, 10)
        embed2 = ctx2.send.call_args.kwargs["embed"]
        self.assertIn("Hiçbir kayıt", embed2.description)


if __name__ == "__main__":
    unittest.main()
