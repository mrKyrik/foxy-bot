"""UX-L giveaway panel tests (t_9ff187ee) — unittest, stub interaction/channel/bot.

Run: python -m unittest tests.test_giveaway_panel -v
"""
import ast
import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import Commands.giveaways as gw


# ── Fake objects ─────────────────────────────────────────────────────────

class FakeResponse:
    def __init__(self):
        self.calls = []  # [(kind, kwargs)]

    async def defer(self, **kw):
        self.calls.append(("defer", kw))

    async def send_message(self, *a, **kw):
        self.calls.append(("send_message", kw))

    async def send_modal(self, modal):
        self.calls.append(("send_modal", {"modal": modal}))

    def kinds(self):
        return [k for k, _ in self.calls]


class FakeFollowup:
    def __init__(self):
        self.sent = []

    async def send(self, *a, **kw):
        self.sent.append(kw)
        return SimpleNamespace(id=777)


class FakeMsg:
    def __init__(self, mid=555):
        self.id = mid
        self.reactions_added = []

    async def add_reaction(self, emoji):
        self.reactions_added.append(emoji)

    async def delete(self):
        self.deleted = True


class FakeChannel:
    def __init__(self, guild):
        self.id = 999
        self.mention = "<#999>"
        self.guild = guild
        self.sent = []
        self.msg = FakeMsg()

    async def send(self, **kw):
        self.sent.append(kw)
        return self.msg


class FakeDB:
    async def fetchone(self, sql, *args):
        return None


def make_env(owner_id=42, clicker_id=42, guild_owner_id=42):
    guild = SimpleNamespace(id=111, owner_id=guild_owner_id)
    user = SimpleNamespace(
        id=clicker_id,
        mention="<@%s>" % clicker_id,
        roles=[],
        guild_permissions=SimpleNamespace(administrator=False),
    )
    channel = FakeChannel(guild)
    bot = SimpleNamespace(user=None, db=FakeDB())
    inter = SimpleNamespace(
        user=user,
        author=user,  # evaluate_kumiho_permissions uses the ctx branch on a fake interaction
        guild=guild,
        channel=channel,
        client=bot,
        bot=bot,
        response=FakeResponse(),
        followup=FakeFollowup(),
    )

    async def edit_original_response(**kw):
        inter.edited = kw

    inter.edit_original_response = edit_original_response
    inter.edited = None
    return guild, user, channel, bot, inter


class FakeCtx:
    def __init__(self, bot, author, channel, guild):
        self.bot = bot
        self.author = author
        self.channel = channel
        self.guild = guild
        self.prefix = "f."
        self.interaction = None
        self.message = FakeMsg(mid=1234)
        self.deferred = False
        self.sent = []

    async def defer(self, **kw):
        self.deferred = True

    async def send(self, **kw):
        self.sent.append(kw)
        return SimpleNamespace(id=321)


def run(coro):
    return asyncio.run(coro)


def set_input(modal, attr, value):
    """TextInput.value is read-only; replace the input as in the modpanel tests."""
    setattr(modal, attr, SimpleNamespace(value=value))


# ── Duration parsing ────────────────────────────────────────────────────────

class TestParsePanelDuration(unittest.TestCase):
    def test_valid(self):
        cases = {"10m": 600, "30s": 30, "2h": 7200, "1d": 86400, "10": 600,
                 "1h30m": 5400, "2h 15m": 8100, " 15m ": 900}
        for text, expected in cases.items():
            self.assertEqual(gw.parse_panel_duration(text), expected, text)

    def test_invalid(self):
        for text in (None, "", "   ", "abc", "0m", "0", "10x", "-5m", "m10", "onm"):
            self.assertIsNone(gw.parse_panel_duration(text), repr(text))

    def test_format(self):
        self.assertEqual(gw.format_panel_duration(600), "10dk")
        self.assertEqual(gw.format_panel_duration(90000), "1g 1sa")
        self.assertEqual(gw.format_panel_duration(0), "0sn")


class Base(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_db_file = gw.DB_FILE
        gw.DB_FILE = Path(self._tmpdir.name) / "giveaways.json"

    def tearDown(self):
        gw.DB_FILE = self._orig_db_file
        self._tmpdir.cleanup()

    def _active_records(self):
        if not gw.DB_FILE.exists():
            return []
        return json.loads(gw.DB_FILE.read_text(encoding="utf-8")).get("active", [])


# ── Panel -> modal (button step) ───────────────────────────────────────────

class TestPanelButton(Base):
    def test_owner_opens_modal_with_duration_and_prize(self):
        _g, _u, channel, bot, inter = make_env()
        view = gw.GiveawayStartPanelView(bot, owner_id=42, channel=channel)
        run(view.btn_start.callback(inter))
        self.assertEqual(inter.response.kinds(), ["send_modal"])
        modal = inter.response.calls[0][1]["modal"]
        self.assertIsInstance(modal, gw.GiveawayStartModal)
        labels = {c.label for c in modal.children}
        self.assertEqual(labels, {"Süre", "Ödül", "Coin/XP ödülü (isteğe bağlı)"})  # duration+prize+optional bonus in the same modal

    def test_non_owner_denied_at_check_and_handler(self):
        _g, _u, channel, bot, inter = make_env(clicker_id=999)
        view = gw.GiveawayStartPanelView(bot, owner_id=42, channel=channel)
        self.assertFalse(run(view.interaction_check(inter)))
        run(view.btn_start.callback(inter))
        self.assertNotIn("send_modal", inter.response.kinds())

    def test_owner_without_permission_denied(self):
        # Panel owner but without command permission (not guild owner, not admin)
        _g, _u, channel, bot, inter = make_env(clicker_id=42, guild_owner_id=7)
        view = gw.GiveawayStartPanelView(bot, owner_id=42, channel=channel)
        run(view.btn_start.callback(inter))
        self.assertNotIn("send_modal", inter.response.kinds())
        kw = inter.response.calls[0][1]
        self.assertIn("Yetkisiz", kw["embed"].title)


# ── Modal submission: invalid duration / valid duration ─────────────────────────

class TestModalSubmit(Base):
    def _submit(self, inter, bot, channel, duration, prize):
        modal = gw.GiveawayStartModal(bot, owner_id=inter.user.id, channel=channel)
        set_input(modal, "duration_input", duration)
        set_input(modal, "prize_input", prize)
        run(modal.on_submit(inter))
        return modal

    def test_invalid_duration_polite_error_and_retry(self):
        _g, _u, channel, bot, inter = make_env()
        self._submit(inter, bot, channel, "yarin-aksam", "Nitro")
        self.assertEqual(inter.response.kinds()[0], "defer")  # first line is defer
        kw = inter.followup.sent[0]
        self.assertTrue(kw["ephemeral"])
        self.assertIn("Geçersiz", kw["embed"].title)
        self.assertIsInstance(kw["view"], gw.GiveawayRetryView)
        self.assertEqual(self._active_records(), [])
        self.assertEqual(channel.sent, [])

    def test_retry_button_reopens_modal(self):
        _g, _u, channel, bot, inter = make_env()
        self._submit(inter, bot, channel, "abc", "Nitro")
        retry_view = inter.followup.sent[0]["view"]
        inter.response.calls.clear()
        run(retry_view.btn_retry.callback(inter))
        self.assertEqual(inter.response.kinds(), ["send_modal"])
        self.assertIsInstance(inter.response.calls[0][1]["modal"], gw.GiveawayStartModal)

    def test_blank_prize_rejected(self):
        _g, _u, channel, bot, inter = make_env()
        modal = gw.GiveawayStartModal(bot, owner_id=42, channel=channel)
        set_input(modal, "duration_input", "10m")
        set_input(modal, "prize_input", "   ")
        run(modal.on_submit(inter))
        self.assertIn("Geçersiz", inter.followup.sent[0]["embed"].title)
        self.assertEqual(self._active_records(), [])

    def test_valid_shows_confirm_without_creating(self):
        _g, _u, channel, bot, inter = make_env()
        self._submit(inter, bot, channel, "10m", "Nitro")
        self.assertEqual(inter.response.kinds()[0], "defer")
        kw = inter.followup.sent[0]
        self.assertIsInstance(kw["view"], gw.GiveawayConfirmView)
        self.assertIn("Nitro", kw["embed"].description)
        self.assertIn("10dk", kw["embed"].description)
        # Nothing starts before confirmation
        self.assertEqual(self._active_records(), [])
        self.assertEqual(channel.sent, [])

    def test_modal_submit_denied_without_permission(self):
        _g, _u, channel, bot, inter = make_env(clicker_id=42, guild_owner_id=7)
        self._submit(inter, bot, channel, "10m", "Nitro")
        self.assertIn("Yetkisiz", inter.followup.sent[0]["embed"].title)
        self.assertEqual(self._active_records(), [])


# ── Confirm step ──────────────────────────────────────────────────────────

class TestConfirmFlow(Base):
    def _confirm_view(self, bot, channel, inter):
        modal = gw.GiveawayStartModal(bot, owner_id=inter.user.id, channel=channel)
        set_input(modal, "duration_input", "10m")
        set_input(modal, "prize_input", "Nitro")
        run(modal.on_submit(inter))
        return inter.followup.sent[0]["view"]

    def test_confirm_creates_giveaway_once(self):
        _g, _u, channel, bot, inter = make_env()
        view = self._confirm_view(bot, channel, inter)
        inter.response.calls.clear()
        inter.edited = None
        run(view.btn_confirm.callback(inter))
        self.assertEqual(inter.response.kinds()[0], "defer")  # first line is defer
        self.assertEqual(len(channel.sent), 1)
        self.assertEqual(channel.msg.reactions_added, ["🎉"])
        records = self._active_records()
        self.assertEqual(len(records), 1)
        rec = records[0]
        # Same record schema via the typed path
        self.assertEqual(set(rec), {"guild_id", "channel_id", "message_id", "end_time", "prize", "prize_type", "prize_amount", "winners_count", "created_at", "duration_secs"})
        self.assertEqual((rec["prize_type"], rec["prize_amount"]), ("text", 0))
        self.assertEqual((rec["guild_id"], rec["channel_id"], rec["prize"]), (111, 999, "Nitro"))
        self.assertIn("Başlatıldı", inter.edited["embed"].title)
        self.assertTrue(all(c.disabled for c in view.children))
        # Second click: no duplicate record
        run(view.btn_confirm.callback(inter))
        self.assertEqual(len(self._active_records()), 1)
        self.assertEqual(len(channel.sent), 1)

    def test_confirm_denied_without_permission_creates_nothing(self):
        _g, _u, channel, bot, inter = make_env()
        view = self._confirm_view(bot, channel, inter)
        # Permission revoked: no longer the guild owner
        inter.guild = SimpleNamespace(id=111, owner_id=7)
        run(view.btn_confirm.callback(inter))
        self.assertEqual(self._active_records(), [])
        self.assertEqual(channel.sent, [])
        self.assertIn("Yetkisiz", inter.followup.sent[-1]["embed"].title)

    def test_cancel_creates_nothing(self):
        _g, _u, channel, bot, inter = make_env()
        view = self._confirm_view(bot, channel, inter)
        inter.response.calls.clear()
        run(view.btn_cancel.callback(inter))
        self.assertEqual(inter.response.kinds()[0], "defer")
        self.assertEqual(self._active_records(), [])
        self.assertEqual(channel.sent, [])
        self.assertIn("İptal", inter.edited["embed"].title)

    def test_interaction_check_owner_only(self):
        _g, _u, channel, bot, inter = make_env()
        view = self._confirm_view(bot, channel, inter)
        other = SimpleNamespace(user=SimpleNamespace(id=999))
        self.assertTrue(run(view.interaction_check(inter)))
        self.assertFalse(run(view.interaction_check(other)))


# ── Typed (prefix/hybrid) path regression ───────────────────────────────────

class TestTypedPathUnchanged(Base):
    def _cog(self, bot):
        cog = gw.Giveaways.__new__(gw.Giveaways)
        cog.bot = bot
        return cog

    def test_typed_start_creates_same_record(self):
        guild, user, channel, bot, _inter = make_env()
        cog = self._cog(bot)
        ctx = FakeCtx(bot, user, channel, guild)
        run(cog.giveaway_start.callback(cog, ctx, "10m", prize="Nitro"))
        records = self._active_records()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["prize"], "Nitro")
        self.assertEqual(len(channel.sent), 1)
        self.assertTrue(getattr(ctx.message, "deleted", False))  # prefix message cleanup
        self.assertIn("Başlatıldı", ctx.sent[-1]["embed"].title)

    def test_typed_start_invalid_duration_no_record(self):
        guild, user, channel, bot, _inter = make_env()
        cog = self._cog(bot)
        ctx = FakeCtx(bot, user, channel, guild)
        run(cog.giveaway_start.callback(cog, ctx, "abc", prize="Nitro"))
        self.assertEqual(self._active_records(), [])
        self.assertIn("Geçersiz", ctx.sent[-1]["embed"].title)

    def test_start_without_args_sends_panel(self):
        guild, user, channel, bot, _inter = make_env()
        cog = self._cog(bot)
        ctx = FakeCtx(bot, user, channel, guild)
        run(cog.giveaway_start.callback(cog, ctx, None, prize=None))
        self.assertEqual(self._active_records(), [])
        view = ctx.sent[-1].get("view")
        self.assertIsInstance(view, gw.GiveawayStartPanelView)

    def test_registry_names_unchanged_and_panel_added(self):
        cog = gw.Giveaways.__new__(gw.Giveaways)
        names = {c.name for c in cog.__cog_commands__}
        for expected in ("giveaway", "start", "edit", "end", "reroll", "list", "giveawaypanel"):
            self.assertIn(expected, names)
        panel = next(c for c in cog.__cog_commands__ if c.name == "giveawaypanel")
        self.assertIn("cekilispanel", panel.aliases)
        # No new slash node: the prefix-only command carries no app_commands
        self.assertFalse(hasattr(panel, "app_commands"))


# ── Defer order (AST) ─────────────────────────────────────────────────────

class TestDeferOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(PROJECT_ROOT) / "Commands" / "giveaways.py"
        cls.src = path.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.src)

    def _func(self, class_name, func_name):
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ClassDef) and node.name == class_name:
                for child in node.body:
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == func_name:
                        return child
        self.fail(f"{class_name}.{func_name} not found")

    def test_first_statement_is_defer(self):
        for cls_name, fn in [
            ("GiveawayStartModal", "on_submit"),
            ("GiveawayConfirmView", "btn_confirm"),
            ("GiveawayConfirmView", "btn_cancel"),
        ]:
            func = self._func(cls_name, fn)
            first = func.body[0]
            segment = ast.get_source_segment(self.src, first) or ""
            self.assertIn("defer(ephemeral=True)", segment, f"{cls_name}.{fn}")

    def test_modal_openers_open_modal_after_permission(self):
        # Buttons that open a modal call the helper that leads to send_modal as
        # their first response; the permission check runs inside the helper before send_modal.
        helper = None
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "_open_start_modal":
                helper = node
        self.assertIsNotNone(helper)
        segment = ast.get_source_segment(self.src, helper) or ""
        self.assertLess(segment.index("_panel_can_start"), segment.index("send_modal"))


class TestGiveawayEndRequiredParam(unittest.TestCase):
    """E26: the /giveaway end message_id parameter must be required (square
    brackets must not imply 'optional'); the id source must be stated in help."""

    def test_end_message_id_required_in_slash_tree(self):
        async def _build():
            bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
            try:
                await bot.add_cog(gw.Giveaways(bot))
                for cmd in bot.tree.get_commands():
                    if cmd.name == "giveaway":
                        return {s.name: s for s in cmd.commands}
                return {}
            finally:
                await bot.close()

        subs = asyncio.run(_build())
        self.assertIn("end", subs)
        by_name = {p.name: p for p in subs["end"].parameters}
        self.assertTrue(by_name["message_id"].required)

    def test_end_docstring_names_id_source(self):
        doc = gw.Giveaways.giveaway_end.callback.__doc__ or ""
        self.assertIn("required", doc)
        self.assertIn("/giveaway list", doc)

    def test_param_description_key_within_limit_and_localized(self):
        from core.i18n import t

        for loc in ("en", "tr", "de"):
            text = t("giveaway.param_message_id_end", loc)
            self.assertLessEqual(len(text), 100, loc)
            self.assertTrue(text.startswith(("Required", "Zorunlu", "Erforderlich")), text)


if __name__ == "__main__":
    unittest.main()
