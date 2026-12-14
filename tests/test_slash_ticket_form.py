"""Slash migration regression tests — ticket/form/forum/suggestion/giveaway slice.

Three layers are verified:

1. **Registration (runtime):** Five cogs are loaded onto a real ``commands.Bot``;
   every command must appear in Discord's tree as both slash (``app_commands``)
   and prefix, and slash descriptions and parameter descriptions must not be empty.
2. **Defer order (AST):** In every interaction handler, ``ctx.defer(...)`` must be
   called before the first response (``send``/``send_message``) — the 3-second
   first-response window rule.
3. **Visual standard (AST):** Handlers must use ``core.embed`` helpers
   (standard/success/error/usage_embed) instead of ``discord.Embed``.

Tests do not connect to Discord; no network/DB calls are made.
"""
import ast
import asyncio
import importlib
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for path in (PROJECT_ROOT, os.path.dirname(__file__)):
    if path not in sys.path:
        sys.path.insert(0, path)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

MODULES = [
    "Commands.tickets",
    "Commands.forms",
    "Commands.forums",
    "Commands.suggestions",
    "Commands.giveaways",
]

FILES = {
    "tickets": "Commands/tickets.py",
    "forms": "Commands/forms.py",
    "forums": "Commands/forums.py",
    "suggestions": "Commands/suggestions.py",
    "giveaways": "Commands/giveaways.py",
}

# Commands that must be present in the slash tree (group + subcommands)
# FINAL5-G5: form leaves live under /form (olustur|sil|mesaj); forum leaves
# are create|post|delete; suggest's send leaf keeps "gonder" as prefix alias.
EXPECTED_SLASH = {
    "ticket": {"setup", "add", "remove", "history", "rating", "reminder"},
    "form": {"olustur", "sil", "mesaj"},
    "forum": {"create", "post", "delete"},
    "suggest": {"send", "channel", "logchannel", "approve", "deny", "consider"},
    "giveaway": {"start", "edit", "end", "reroll", "list"},
}

# Backward compatibility: prefix command names must be preserved
# FINAL5-G5: EN primaries (form_create/forum_create/...) with the legacy
# Turkish names kept as aliases, so get_command() still resolves them.
EXPECTED_PREFIX = {
    "ticket": {"setup", "add", "remove", "history", "rating", "reminder"},
    "form": {"olustur", "sil", "mesaj"},
    "form_olustur": set(),
    "form_sil": set(),
    "form_mesaji_gonder": set(),
    "forum": {"create", "post", "delete"},
    "forum_olustur": set(),
    "forum_mesaj": set(),
    "forum_sil": set(),
    "suggest": {"channel", "logchannel", "approve", "deny", "consider", "send"},
    "giveaway": {"start", "edit", "end", "reroll", "list"},
}

# Handlers subject to the defer rule: (file key, class, function)
DEFER_TARGETS = [
    ("tickets", "Tickets", "ticket_group"),
    ("tickets", "Tickets", "ticket_setup"),
    ("tickets", "Tickets", "ticket_add"),
    ("tickets", "Tickets", "ticket_remove"),
    ("tickets", "Tickets", "ticket_history"),
    ("tickets", "Tickets", "ticket_rating_setting"),
    ("tickets", "Tickets", "ticket_reminder_setting"),
    ("forms", "FormsCog", "form_group"),
    ("forms", "FormsCog", "form_olustur"),
    ("forms", "FormsCog", "form_sil"),
    ("forms", "FormsCog", "form_mesaji_gonder"),
    ("forums", "Forums", "_create_forum"),
    ("forums", "Forums", "_post_forum"),
    ("forums", "Forums", "_delete_forum"),
    ("forums", "Forums", "forum_group"),
    ("suggestions", "Suggestions", "suggest"),
    ("suggestions", "Suggestions", "suggest_gonder"),
    ("suggestions", "Suggestions", "suggest_channel"),
    ("suggestions", "Suggestions", "suggest_logchannel"),
    ("suggestions", "Suggestions", "suggest_approve"),
    ("suggestions", "Suggestions", "suggest_deny"),
    ("suggestions", "Suggestions", "suggest_consider"),
    ("giveaways", "Giveaways", "giveaway_group"),
    ("giveaways", "Giveaways", "giveaway_start"),
    ("giveaways", "Giveaways", "giveaway_edit"),
    ("giveaways", "Giveaways", "giveaway_end"),
    ("giveaways", "Giveaways", "giveaway_reroll"),
    ("giveaways", "Giveaways", "giveaway_list"),
]

# Helpers that produce responses but are called by the deferring side: excluded
# from the defer rule, included in the embed/docstring rules.
HELPER_TARGETS = [
    ("suggestions", "Suggestions", "_submit_suggestion"),
    ("suggestions", "Suggestions", "_update_status"),
]

# Thin wrappers that only defer and delegate execution to a helper:
# they produce no embeds, so they are excluded from the embed/docstring rule.
WRAPPER_TARGETS = [
    ("suggestions", "Suggestions", "suggest_gonder"),
]

EMBED_TARGETS = [
    target for target in DEFER_TARGETS + HELPER_TARGETS if target not in WRAPPER_TARGETS
]

RESPONSE_ATTRS = {"send", "send_message", "send_modal", "edit_original_response"}


# ---------------------------------------------------------------------------
# AST helpers
# ---------------------------------------------------------------------------

def _parse(rel_path):
    with open(os.path.join(PROJECT_ROOT, rel_path), encoding="utf-8") as fh:
        return ast.parse(fh.read(), filename=rel_path)


def _find_func(tree, class_name, func_name):
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == func_name:
                    return child
    return None


def _call_lines(func_node, attrs):
    """Line numbers of calls such as ``.defer(...)`` / ``.send(...)``."""
    lines = []
    for node in ast.walk(func_node):
        if not isinstance(node, ast.Call):
            continue
        target = node.func
        name = target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", None)
        if name in attrs:
            lines.append(node.lineno)
    return lines


def _is_await_stmt(stmt):
    return isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Await)


# ---------------------------------------------------------------------------
# 1) Runtime registration tests
# ---------------------------------------------------------------------------

class TestSlashRegistration(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = {key: _parse(path) for key, path in FILES.items()}

    async def asyncSetUp(self):
        self.bot = commands.Bot(command_prefix="f.", intents=discord.Intents.none())
        self.loaded = []
        for module in MODULES:
            await self.bot.load_extension(module)
            self.loaded.append(module)

    async def asyncTearDown(self):
        for module in reversed(self.loaded):
            try:
                await self.bot.unload_extension(module)
            except Exception:
                pass
        await self.bot.close()

    def test_01_expected_slash_commands_registered(self):
        for name, subs in EXPECTED_SLASH.items():
            cmd = self.bot.tree.get_command(name)
            self.assertIsNotNone(cmd, f"/{name} missing from the slash tree")
            registered = {c.name for c in getattr(cmd, "commands", [])}
            self.assertTrue(
                subs.issubset(registered),
                f"/{name} missing subcommands: expected {sorted(subs)}, found {sorted(registered)}",
            )

    def test_02_every_slash_target_has_turkish_description(self):
        def walk(cmd, path):
            desc = (cmd.description or "").strip()
            self.assertTrue(desc, f"description empty for {path}")
            self.assertGreaterEqual(len(desc), 10, f"description too short for {path}: {desc!r}")
            for p in getattr(cmd, "parameters", []):
                self.assertTrue(
                    (p.description or "").strip(),
                    f"parameter '{p.name}' of {path} has no description",
                )
            for sub in getattr(cmd, "commands", []):
                walk(sub, f"{path} {sub.name}")

        for cmd in self.bot.tree.get_commands():
            walk(cmd, f"/{cmd.name}")

    def test_03_slash_and_prefix_names_are_valid(self):
        valid = set("abcdefghijklmnopqrstuvwxyz-_0123456789")
        for cmd in self.bot.tree.get_commands():
            self.assertTrue(
                set(cmd.name) <= valid,
                f"invalid slash name: {cmd.name}",
            )

    def test_04_prefix_commands_preserved(self):
        for name, subs in EXPECTED_PREFIX.items():
            cmd = self.bot.get_command(name)
            self.assertIsNotNone(cmd, f"prefix command lost: {name}")
            registered = {c.name for c in getattr(cmd, "commands", [])}
            self.assertTrue(
                subs.issubset(registered),
                f"prefix '{name}' missing subcommands: expected {sorted(subs)}, found {sorted(registered)}",
            )

    def test_05_legacy_prefix_aliases_kept(self):
        aliases = {
            "forum_create": {"forumkur", "createforum", "forum_olustur"},
            "forum_post": {"forum_mesaj", "forumpost"},
            "forum_delete": {"forumkapat", "deleteforum", "forum_sil"},
            "giveaway": {"gway", "cekilis"},
            "suggest": {"oneri"},
        }
        for name, expected in aliases.items():
            cmd = self.bot.get_command(name)
            self.assertIsNotNone(cmd, name)
            self.assertTrue(
                expected.issubset(set(cmd.aliases)),
                f"aliases of {name} were not preserved: {cmd.aliases}",
            )

    def test_06_no_duplicate_slash_names(self):
        names = [c.name for c in self.bot.tree.get_commands()]
        self.assertEqual(len(names), len(set(names)), f"duplicate slash command registration: {names}")

    def test_07_hybrid_commands_carry_permission_checks(self):
        """kumiho_check must run on both the prefix and slash paths in hybrid commands."""
        cases = {
            "Commands.tickets": ("Tickets", ["ticket_group", "ticket_setup"]),
            "Commands.forms": ("FormsCog", ["form_group", "form_olustur", "form_sil", "form_mesaji_gonder"]),
            "Commands.forums": ("Forums", ["forum_group", "forum_olustur_sub", "forum_mesaj_sub", "forum_sil_sub"]),
            "Commands.suggestions": ("Suggestions", ["suggest_channel", "suggest_logchannel", "suggest_approve", "suggest_deny", "suggest_consider"]),
            "Commands.giveaways": ("Giveaways", ["giveaway_start", "giveaway_edit", "giveaway_end", "giveaway_reroll"]),
        }
        for module_name, (class_name, funcs) in cases.items():
            module = importlib.import_module(module_name)
            cog_cls = getattr(module, class_name)
            for func_name in funcs:
                with self.subTest(module=module_name, func=func_name):
                    cmd = getattr(cog_cls, func_name)
                    self.assertIsInstance(
                        cmd,
                        (commands.HybridCommand, commands.HybridGroup),
                        f"{func_name} is not a hybrid command/group",
                    )
                    self.assertTrue(
                        cmd.checks, f"no permission check (kumiho_check) on {func_name}"
                    )
                    self.assertIsNotNone(
                        cmd.app_command, f"{func_name} produced no slash variant"
                    )
        # ticket add/remove intentionally carry no kumiho_check: the handler's
        # _can_manage_ticket is the shared command+panel gate (N15 parity).
        # The GAP-B2 history/rating/reminder leaves likewise carry no
        # kumiho_check: each handler gates on _member_is_staff itself.
        # The group root and setup above stay owner-gated.
        tickets_mod = importlib.import_module("Commands.tickets")
        for func_name in ("ticket_add", "ticket_remove", "ticket_history",
                          "ticket_rating_setting", "ticket_reminder_setting"):
            with self.subTest(module="Commands.tickets", func=func_name):
                cmd = getattr(tickets_mod.Tickets, func_name)
                self.assertIsInstance(cmd, commands.HybridCommand)
                self.assertEqual(list(cmd.checks), [])
                self.assertIsNotNone(cmd.app_command)
        # The bare giveaway group intentionally carries no kumiho_check
        # (FIX-R7-P24/P-R7-4): it is a read-only menu for non-managers,
        # while every mutating leaf above stays owner-gated and the
        # group callback itself withholds the action view from
        # non-managers.
        giveaways_mod = importlib.import_module("Commands.giveaways")
        with self.subTest(module="Commands.giveaways", func="giveaway_group"):
            cmd = giveaways_mod.Giveaways.giveaway_group
            self.assertIsInstance(cmd, commands.HybridGroup)
            self.assertEqual(list(cmd.checks), [])
            self.assertIsNotNone(cmd.app_command)


# ---------------------------------------------------------------------------
# 2) Defer order
# ---------------------------------------------------------------------------

class TestDeferOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trees = {key: _parse(path) for key, path in FILES.items()}

    def test_01_defer_before_first_response(self):
        for key, class_name, func_name in DEFER_TARGETS:
            with self.subTest(func=f"{class_name}.{func_name}"):
                func = _find_func(self.trees[key], class_name, func_name)
                self.assertIsNotNone(func, f"{class_name}.{func_name} not found")

                # skip the docstring
                body = list(func.body)
                if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                    body = body[1:]

                defer_lines = _call_lines(func, {"defer"})
                response_lines = _call_lines(func, RESPONSE_ATTRS)

                self.assertTrue(defer_lines, f"no ctx.defer in {class_name}.{func_name}")
                if response_lines:
                    self.assertLess(
                        min(defer_lines),
                        min(response_lines),
                        f"{class_name}.{func_name}: defer after the first response "
                        f"(defer {min(defer_lines)}, response {min(response_lines)})",
                    )

    def test_02_defer_uses_ephemeral(self):
        """Responses must be private to the user: defer(ephemeral=True)."""
        for key, class_name, func_name in DEFER_TARGETS:
            with self.subTest(func=f"{class_name}.{func_name}"):
                func = _find_func(self.trees[key], class_name, func_name)
                self.assertIsNotNone(func)
                ephemeral_calls = 0
                for node in ast.walk(func):
                    if (
                        isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr == "defer"
                    ):
                        for kw in node.keywords:
                            if kw.arg == "ephemeral" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                                ephemeral_calls += 1
                self.assertTrue(
                    ephemeral_calls,
                    f"{class_name}.{func_name}: defer(ephemeral=True) not used",
                )

    def test_03_handlers_do_not_call_send_message_directly(self):
        """Command handlers must use ctx.send instead of interaction.response.send_message."""
        offenders = []
        for key, class_name, func_name in DEFER_TARGETS + HELPER_TARGETS:
            func = _find_func(self.trees[key], class_name, func_name)
            self.assertIsNotNone(func, f"{class_name}.{func_name}")
            for node in ast.walk(func):
                if isinstance(node, ast.Attribute) and node.attr == "send_message":
                    offenders.append(f"{FILES[key]}:{node.lineno} ({func_name})")
        self.assertEqual(offenders, [], f"direct send_message usage: {offenders}")


# ---------------------------------------------------------------------------
# 3) Visual standard + documentation
# ---------------------------------------------------------------------------

class TestEmbedStandard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trees = {key: _parse(path) for key, path in FILES.items()}

    def test_01_modules_import_core_embed_helpers(self):
        allowed = {"standard_embed", "success_embed", "error_embed", "usage_embed"}
        for key in FILES:
            with self.subTest(module=key):
                imported = set()
                for node in ast.walk(self.trees[key]):
                    if isinstance(node, ast.ImportFrom) and node.module == "core.embed":
                        imported.update(alias.name for alias in node.names)
                self.assertTrue(
                    allowed & imported,
                    f"{key} does not import core.embed helpers: {imported}",
                )

    def test_02_target_handlers_use_standard_embeds(self):
        allowed = {"standard_embed", "success_embed", "error_embed", "usage_embed"}
        for key, class_name, func_name in EMBED_TARGETS:
            with self.subTest(func=f"{class_name}.{func_name}"):
                func = _find_func(self.trees[key], class_name, func_name)
                self.assertIsNotNone(func)
                used = {
                    node.func.id
                    for node in ast.walk(func)
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                }
                self.assertTrue(
                    allowed & used,
                    f"{class_name}.{func_name} does not use a standard embed: {sorted(used)}",
                )

    def test_03_docstrings_show_slash_usage(self):
        """Every target handler docstring must show the slash form."""
        for key, class_name, func_name in EMBED_TARGETS:
            with self.subTest(func=f"{class_name}.{func_name}"):
                func = _find_func(self.trees[key], class_name, func_name)
                self.assertIsNotNone(func)
                doc = ast.get_docstring(func) or ""
                self.assertIn("/", doc, f"no slash usage in the docstring of {class_name}.{func_name}")


class TestTreeSync(unittest.TestCase):
    def test_main_calls_tree_sync_in_setup_hook(self):
        tree = _parse("main.py")
        setup_hook = None
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == "KumihoBot":
                for child in node.body:
                    if isinstance(child, ast.AsyncFunctionDef) and child.name == "setup_hook":
                        setup_hook = child
        self.assertIsNotNone(setup_hook, "KumihoBot.setup_hook not found")
        sync_lines = _call_lines(setup_hook, {"sync"})
        self.assertTrue(sync_lines, "no tree.sync call in setup_hook")


class TestEmbedBuilderHelpers(unittest.TestCase):
    def test_standard_embed_shape(self):
        from core.embed import error_embed, standard_embed, success_embed, usage_embed

        embed = standard_embed("Başlık", "Açıklama", thumbnail_url="https://x/y.png")
        self.assertEqual(embed.title, "Başlık")
        self.assertEqual(embed.description, "Açıklama")
        self.assertIsNotNone(embed.footer.text)
        self.assertIsNotNone(embed.timestamp)
        self.assertEqual(embed.thumbnail.url, "https://x/y.png")

        for helper in (success_embed, error_embed):
            built = helper("T", "D")
            self.assertIsNotNone(built.colour)
            self.assertIsNotNone(built.footer.text)

        usage = usage_embed("/ticket add member:@uye")
        self.assertTrue(usage.fields)
        self.assertIn("/ticket add", usage.fields[0].value)

    def test_standard_embed_accepts_fields(self):
        from core.embed import standard_embed

        embed = standard_embed("T", "D", fields=[("Ad", "Değer", True)])
        self.assertEqual(len(embed.fields), 1)
        self.assertEqual(embed.fields[0].name, "Ad")
        self.assertTrue(embed.fields[0].inline)


# ---------------------------------------------------------------------------
# 4) Handler execution (fake ctx/db) — is an embed really produced?
# ---------------------------------------------------------------------------

class _FakeUser:
    id = 1
    name = "test"
    display_name = "test"
    mention = "<@1>"

    class _Avatar:
        url = "https://cdn.example/avatar.png"

    display_avatar = _Avatar()


class _FakeGuild:
    id = 42
    name = "Test Sunucu"
    icon = None
    owner_id = 1

    def __init__(self, permissions=None):
        self._permissions = permissions or _FakePerms()

    @property
    def permissions(self):
        return self._permissions

    def get_channel(self, _id):
        return None

    def get_role(self, _id):
        return None

    def get_member(self, _id):
        return None


class _FakePerms:
    administrator = True
    manage_channels = True
    manage_guild = True


class _FakeBot:
    user = None

    def __init__(self, db=None):
        self.db = db


class _FakeCtx:
    """Minimal Context mimicking the prefix path (interaction=None)."""

    interaction = None

    def __init__(self, bot, guild=None, author=None):
        self.bot = bot
        self.guild = guild or _FakeGuild()
        self.author = author or _FakeUser()
        self.prefix = "f."
        self.channel = _FakeChannel()
        self.message = None
        self.deferred = False
        self.sent = []

    async def defer(self, *, ephemeral: bool = False):
        self.deferred = True

    async def send(self, content=None, *, embed=None, view=None, ephemeral=False, **kwargs):
        self.sent.append({"content": content, "embed": embed, "view": view})
        return None


class _FakeChannel:
    id = 100
    name = "genel"
    mention = "<#100>"
    topic = None
    permissions_for = None

    async def set_permissions(self, *args, **kwargs):
        return None

    async def send(self, *args, **kwargs):
        return None


class _FakeDB:
    def __init__(self, row=None):
        self.row = row
        self.executed = []

    async def fetchone(self, *args, **kwargs):
        return self.row

    async def fetchall(self, *args, **kwargs):
        return []

    async def execute(self, *args, **kwargs):
        self.executed.append(args)


class TestHandlerRuntime(unittest.TestCase):
    def test_01_ticket_remove_without_member_returns_usage_embed(self):
        from Commands.tickets import Tickets

        cog = Tickets(_FakeBot(_FakeDB()))
        ctx = _FakeCtx(cog.bot)
        asyncio.run(cog.ticket_remove.callback(cog, ctx, None))

        self.assertTrue(ctx.deferred, "defer was not called")
        self.assertEqual(len(ctx.sent), 1)
        embed = ctx.sent[0]["embed"]
        self.assertIsNotNone(embed)
        self.assertTrue(embed.title)
        self.assertIn("f.ticket", embed.fields[0].value)

    def test_02_form_sil_unknown_form_returns_error_embed(self):
        from Commands.forms import FormsCog

        cog = FormsCog.__new__(FormsCog)
        cog.bot = _FakeBot(_FakeDB(row=None))
        ctx = _FakeCtx(cog.bot)
        asyncio.run(FormsCog.form_sil.callback(cog, ctx, "yok"))

        self.assertTrue(ctx.deferred)
        embed = ctx.sent[-1]["embed"]
        self.assertIsNotNone(embed)
        self.assertIn("Bulunamadı", embed.title)

    def test_03_giveaway_list_reports_no_active(self):
        import tempfile
        from pathlib import Path

        import Commands.giveaways as gw_module

        original = gw_module.DB_FILE
        tmpdir = tempfile.mkdtemp()
        gw_module.DB_FILE = Path(tmpdir) / "giveaways.json"
        try:
            cog = gw_module.Giveaways.__new__(gw_module.Giveaways)
            cog.bot = _FakeBot()
            ctx = _FakeCtx(cog.bot)
            asyncio.run(gw_module.Giveaways.giveaway_list.callback(cog, ctx))

            self.assertTrue(ctx.deferred)
            embed = ctx.sent[-1]["embed"]
            self.assertIsNotNone(embed)
            self.assertIn("Aktif Çekiliş", embed.title)
        finally:
            gw_module.DB_FILE = original

    def test_04_suggest_channel_sets_config(self):
        from Commands.suggestions import Suggestions

        db = _FakeDB()
        cog = Suggestions.__new__(Suggestions)
        cog.bot = _FakeBot(db)
        ctx = _FakeCtx(cog.bot)
        channel = _FakeChannel()

        asyncio.run(Suggestions.suggest_channel.callback(cog, ctx, channel))

        self.assertTrue(ctx.deferred)
        self.assertTrue(db.executed, "suggestion_config was not written")
        embed = ctx.sent[-1]["embed"]
        self.assertIn("Ayarlandı", embed.title)

    def test_05_forum_create_posts_standard_embed(self):
        from Commands.forums import Forums

        cog = Forums.__new__(Forums)
        cog.bot = _FakeBot()
        ctx = _FakeCtx(cog.bot)
        ctx.guild.create_forum_channel = _make_forum_factory()
        asyncio.run(Forums.forum_olustur.callback(cog, ctx, isim="duyurular"))

        self.assertTrue(ctx.deferred)
        embed = ctx.sent[-1]["embed"]
        self.assertIn("Forum Oluşturuldu", embed.title)


def _make_forum_factory():
    class _ForumChannel:
        id = 999
        mention = "<#999>"

    async def _create_forum_channel(*args, **kwargs):
        return _ForumChannel()

    return _create_forum_channel


if __name__ == "__main__":
    unittest.main()
