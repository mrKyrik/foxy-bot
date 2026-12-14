"""SLASH leveling+role_sync regression tests (t_47a1ec8f).

1. Registration: Leveling + RoleSync load onto a real Bot; every node must land in
   the slash tree with a Turkish description, every parameter with a description;
   prefix names/aliases must be preserved.
2. Defer/Embed (AST): the first executable line in every handler is ctx.defer(...);
   handlers must not use discord.Embed directly (EmbedBuilder factories).
3. Behavior: with a fake ctx/db, error paths (invalid multiplier/XP/hex) must send
   an error embed without writing to the DB; the valid path must write; sync_roles
   must not scan while the switch is off.
No connection to Discord; no network/DB calls are made.
"""
import ast
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
if TESTS_DIR not in sys.path:
    sys.path.insert(0, TESTS_DIR)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

from Commands.leveling import Leveling  # noqa: E402
from Commands.role_sync import RoleSync  # noqa: E402

# FINAL5-G3: /rankpanel and /sync_roles are no longer top-level slash
# nodes; the leaderboard is one /leaderboard group (xp|voice).
# EN-CLEAN-1: descriptions are app_commands.locale_str catalog keys
# (resolved by KumihoTranslator at sync); expectations pin the keys.
EXPECTED_DESCRIPTIONS = {
    "rank": "cmd.rank.help",
    "level": "cmd.level.help",
    "leaderboard": "cmd.leaderboard.help",
}

EXPECTED_LEADERBOARD_SUBS = {
    "xp": "cmd.leaderboard-xp.help",
    "voice": "cmd.leaderboard-voice.help",
}

EXPECTED_LEVEL_SUBS = {
    "reward_add": "cmd.level-reward_add.help",
    "reward_remove": "cmd.level-reward_remove.help",
    "reward_list": "cmd.level-reward_list.help",
    "multiplier_add": "cmd.level-multiplier_add.help",
    "multiplier_remove": "cmd.level-multiplier_remove.help",
    "multiplier_list": "cmd.level-multiplier_list.help",
    "ignore_add": "cmd.level-ignore_add.help",
    "ignore_remove": "cmd.level-ignore_remove.help",
    "channel_set": "cmd.level-channel_set.help",
    "channel_remove": "cmd.level-channel_remove.help",
    "xp_rate_set": "cmd.level-xp_rate_set.help",
    "rank_bg": "cmd.rank_bg.help",
    "rank_color": "cmd.rank_color.help",
    "add": "cmd.level-add.help",
    "remove": "cmd.level-remove.help",
}

ADMIN_SUBS = {
    "reward_add", "reward_remove", "reward_list",
    "multiplier_add", "multiplier_remove", "multiplier_list",
    "ignore_add", "ignore_remove", "add", "remove",
}

EXPECTED_PREFIX = {
    "rank",
    "level", "leaderboard",
    "sync_roles", "rol_senkronize", "rolesync",
}
EXPECTED_PREFIX_SUBS = {
    "reward", "add_reward", "remove_reward", "rewards", "ignore", "unignore",
}


class _StubDB:
    """Empty results for the cog_load caches; writes are recorded."""

    def __init__(self):
        self.executed = []
        self.fetchall_result = []
        self.fetchone_result = None

    async def fetchall(self, *args, **kwargs):
        return self.fetchall_result

    async def fetchone(self, *args, **kwargs):
        return self.fetchone_result

    async def execute(self, *args, **kwargs):
        self.executed.append(args)


class TestSlashRegistration(unittest.TestCase):
    def test_leveling_and_role_sync_registered(self):
        async def _build():
            bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
            bot.db = _StubDB()
            await bot.add_cog(Leveling(bot))
            await bot.add_cog(RoleSync(bot))
            return bot

        bot = asyncio.run(_build())
        tree = {c.name: c for c in bot.tree.get_commands()}

        for name, desc in EXPECTED_DESCRIPTIONS.items():
            self.assertIn(name, tree, f"/{name} missing from the slash tree")
            self.assertEqual(tree[name].description, desc)

        lvl = tree["level"]
        subs = {c.name: c for c in lvl.commands}
        for name, desc in EXPECTED_LEVEL_SUBS.items():
            self.assertIn(name, subs, f"/level {name} missing")
            self.assertEqual(subs[name].description, desc, name)

        lb_subs = {c.name: c for c in tree["leaderboard"].commands}
        for name, desc in EXPECTED_LEADERBOARD_SUBS.items():
            self.assertIn(name, lb_subs, f"/leaderboard {name} missing")
            self.assertEqual(lb_subs[name].description, desc, name)

        for name in ADMIN_SUBS:
            perms = subs[name].default_permissions
            self.assertIsNotNone(perms, f"/level {name} missing default_permissions")
            self.assertTrue(perms.administrator, name)
        # FINAL5-G3: sync_roles is prefix-only now (no slash slot).
        self.assertNotIn("sync_roles", tree)

        # Parameter descriptions must be non-empty
        def _check_params(cmd, path):
            for p in getattr(cmd, "parameters", []):
                self.assertTrue(p.description and p.description.strip(),
                                  f"{path} parameter {p.name} has no description")
            for sub in getattr(cmd, "commands", []):
                _check_params(sub, f"{path} {sub.name}")

        for cmd in tree.values():
            _check_params(cmd, f"/{cmd.name}")

        # Prefix backward compatibility
        for name in EXPECTED_PREFIX:
            self.assertIsNotNone(bot.get_command(name), f"prefix command missing: {name}")
        for name in EXPECTED_PREFIX_SUBS:
            self.assertIsNotNone(bot.get_command(f"level {name}"), f"prefix subcommand missing: {name}")
        self.assertIsNotNone(bot.get_command("level channel_set"))
        self.assertIsNotNone(bot.get_command("level xp_rate_set"))


# ── AST: defer first line + embed standard ─────────────────────────────────────

HANDLERS = {
    "Commands/leveling.py": ("Leveling", [
        "rank", "level_group",
        "level_reward_add", "level_reward_remove", "level_reward_list",
        "level_multiplier_add", "level_multiplier_remove", "level_multiplier_list",
        "level_ignore_add", "level_ignore_remove",
        "level_channel_set", "level_channel_remove",
        "level_xp_rate_set",
        "level_rank_bg", "level_rank_color",
        "lb_xp", "lb_vc", "addxp_cmd", "removexp_cmd",
    ]),
    "Commands/role_sync.py": ("RoleSync", []),  # FINAL5-G3: sync_roles is prefix-only (no slash defer contract)
}


def _find_func(tree, func_name, class_name):
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == func_name:
                    return child
    return None


class TestDeferAndEmbedStandard(unittest.TestCase):
    def test_first_statement_is_defer_and_no_direct_embed(self):
        for rel, (class_name, funcs) in HANDLERS.items():
            with open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for name in funcs:
                node = _find_func(tree, name, class_name)
                self.assertIsNotNone(node, f"{rel}:{name} not found")
                first = next(
                    (s for s in node.body
                     if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)
                             and isinstance(s.value.value, str))),
                    None,
                )
                self.assertIsInstance(first, ast.Expr, f"{name}: first statement is not defer")
                call = first.value
                self.assertIsInstance(call, ast.Await, f"{name}: defer must be awaited")
                func = call.value.func
                self.assertEqual(getattr(func, "attr", None), "defer", f"{name}: first call must be defer")
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
                        if sub.func.attr == "Embed" and isinstance(sub.func.value, ast.Name) \
                                and sub.func.value.id == "discord":
                            self.fail(f"{name}: discord.Embed used directly (use EmbedBuilder/a factory)")


# ── Behavior: fake ctx ────────────────────────────────────────────────────────

class _FakeMsg:
    def __init__(self):
        self.edits = []

    async def edit(self, **kwargs):
        self.edits.append(kwargs)
        return self


class _FakeCtx:
    def __init__(self, cog):
        self._cog = cog
        self.bot = getattr(cog, "bot", None)
        self.interaction = None
        self.deferred = []
        self.sent = []
        self.guild = SimpleNamespace(
            id=111, name="Test", members=[],
            get_role=lambda rid: SimpleNamespace(id=rid, name="Rol", mention=f"<@&{rid}>"),
            get_member=lambda uid: None,
        )
        self.author = SimpleNamespace(
            id=999, bot=False,
            guild_permissions=SimpleNamespace(administrator=True),
        )
        self.channel = SimpleNamespace(id=222, mention="<#222>")
        self.prefix = "f."

    async def defer(self, *, ephemeral=False):
        self.deferred.append(ephemeral)

    async def send(self, *args, **kwargs):
        self.sent.append((args, kwargs))
        return _FakeMsg()

    def _call(self, qualified):
        return self._cog.bot.get_command(qualified) if hasattr(self._cog, "bot") and self._cog.bot else None


def _get_callback(bot, qualified):
    cmd = bot.get_command(qualified)
    assert cmd is not None, qualified
    return cmd.callback


class TestHandlerBehavior(unittest.TestCase):
    def setUp(self):
        self.bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
        self.bot.db = _StubDB()
        self.cog = Leveling(self.bot)
        # Instead of registering commands on the bot without running cog_load, we take the callback directly;
        # callbacks can be called independently of the bot.
        self.ctx = _FakeCtx(self.cog)

    def _run(self, coro):
        return asyncio.run(coro)

    def test_multiplier_add_invalid_no_db_write(self):
        cog, ctx = self.cog, self.ctx
        role = SimpleNamespace(id=5, name="VIP", mention="<@&5>")
        cb = _get_callback_for_cog(cog, "level multiplier_add")
        self._run(cb(cog, ctx, role, 0.0))
        self.assertEqual(ctx.deferred, [True])
        self.assertEqual(self.bot.db.executed, [])
        embed = ctx.sent[0][1]["embed"]
        self.assertIn("Geçersiz", embed.title)
        self.assertEqual(embed.footer.text, "Kumiho • /level multiplier_add")

    def test_multiplier_add_valid_writes(self):
        cog, ctx = self.cog, self.ctx
        role = SimpleNamespace(id=5, name="VIP", mention="<@&5>")
        cb = _get_callback_for_cog(cog, "level multiplier_add")
        self._run(cb(cog, ctx, role, 1.5))
        self.assertEqual(len(self.bot.db.executed), 1)
        embed = ctx.sent[0][1]["embed"]
        self.assertIn("Çarpan Ayarlandı", embed.title)

    def test_rank_color_invalid_hex_no_db_write(self):
        cog, ctx = self.cog, self.ctx
        cb = _get_callback_for_cog(cog, "level rank_color")
        self._run(cb(cog, ctx, "ZZZ"))
        self.assertEqual(self.bot.db.executed, [])
        self.assertIn("Geçersiz HEX", ctx.sent[0][1]["embed"].title)

    def test_xp_rate_invalid_no_db_write(self):
        cog, ctx = self.cog, self.ctx
        cb = _get_callback_for_cog(cog, "level xp_rate_set")
        self._run(cb(cog, ctx, 10, 5))
        self.assertEqual(self.bot.db.executed, [])
        self.assertIn("Geçersiz XP", ctx.sent[0][1]["embed"].title)

    def test_lb_xp_empty_neutral_embed(self):
        cog, ctx = self.cog, self.ctx
        self.bot.db.fetchall_result = []
        cb = _get_callback_for_cog(cog, "leaderboard xp")
        self._run(cb(cog, ctx))
        self.assertEqual(ctx.deferred, [False])
        self.assertIn("Sıralama Boş", ctx.sent[0][1]["embed"].title)


def _get_callback_for_cog(cog, qualified):
    """Callback of the command registered on the Bot; if not registered, resolve it from the cog class."""
    bot = getattr(cog, "bot", None)
    if bot is not None:
        cmd = bot.get_command(qualified)
        if cmd is not None:
            return cmd.callback
    # Bot not registered: find it in the cog's command list
    for cmd in cog.__cog_commands__:
        if cmd.qualified_name == qualified:
            return cmd.callback
    raise AssertionError(f"command not found: {qualified}")


class TestRoleSyncBehavior(unittest.TestCase):
    def test_sync_roles_switch_off_stops(self):
        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())

        class _DB(_StubDB):
            async def fetchone(self, *a, **k):
                return {"mod_role_on": 0}
            async def update_user_cache(self, *a, **k):
                raise AssertionError("must not scan while the switch is off")

        bot.db = _DB()
        cog = RoleSync(bot)
        ctx = _FakeCtx(cog)
        cb = _get_callback_for_cog(cog, "sync_roles")
        asyncio.run(cb(cog, ctx))
        self.assertEqual(ctx.deferred, [True])
        # the first send should be progress, the edit should be the closing notice
        self.assertEqual(len(ctx.sent), 1)
        msg = ctx.sent[0]
        self.assertIn("Senkronize Ediliyor", msg[1]["embed"].title)


class TestRankLocalizedUsage(unittest.TestCase):
    """E31: in rank usage, the TR parameter name must not leak into the EN surface."""

    def test_docstring_uses_param_name_not_turkish_placeholder(self):
        doc = Leveling.rank.callback.__doc__ or ""
        self.assertNotIn("[@üye]", doc)
        self.assertIn("[@member]", doc)

    def test_usage_line_and_param_keys_localized(self):
        from core.i18n import has_key, t

        for loc, marker in (("tr", "@member"), ("en", "@member"), ("de", "@Mitglied")):
            self.assertTrue(has_key("leveling.rank.usage_line", loc), loc)
            self.assertTrue(has_key("leveling.rank.param_member", loc), loc)
            self.assertIn(marker, t("leveling.rank.usage_line", loc, prefix="/"))


class TestRewardMultiplierDescribeLocaleStr(unittest.TestCase):
    """E4-2 (R4FIX2): reward/multiplier parameter descriptions must be locale_str;
    fixed Turkish text must not be printed on the EN surface, keys must exist in 3 languages."""

    EXPECTED = {
        "reward_add": {
            "level": "leveling.reward.param_level",
            "role": "leveling.reward.param_role",
        },
        "reward_remove": {
            "level": "leveling.reward.param_level_remove",
        },
        "multiplier_add": {
            "role": "leveling.multiplier.param_role",
            "multiplier": "leveling.multiplier.param_multiplier",
        },
        "multiplier_remove": {
            "role": "leveling.multiplier.param_role_remove",
        },
    }

    @classmethod
    def setUpClass(cls):
        async def _build():
            bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
            bot.db = _StubDB()
            try:
                await bot.add_cog(Leveling(bot))
                for cmd in bot.tree.get_commands():
                    if cmd.name == "level":
                        return {sub.name: sub for sub in getattr(cmd, "commands", [])}
                return {}
            finally:
                await bot.close()

        cls.subs = asyncio.run(_build())

    def test_describe_keys_are_locale_str_in_three_languages(self):
        from core.i18n import has_key, t

        for sub_name, params in self.EXPECTED.items():
            self.assertIn(sub_name, self.subs, sub_name)
            by_name = {p.name: p for p in self.subs[sub_name].parameters}
            for pname, expected_key in params.items():
                self.assertIn(pname, by_name, f"{sub_name}.{pname}")
                desc = by_name[pname].description
                # If it is a LocaleStr, use .key; if the translator resolved it, the plain key text is returned.
                key = getattr(desc, "key", None) or (desc if isinstance(desc, str) else None)
                self.assertEqual(key, expected_key, f"{sub_name}.{pname}: {desc!r}")
                for loc in ("tr", "en", "de"):
                    self.assertTrue(has_key(expected_key, loc), f"{expected_key} missing: {loc}")
                # Must not print a Turkish literal on the EN surface
                self.assertNotEqual(t(expected_key, "en"), t(expected_key, "tr"))


if __name__ == "__main__":
    unittest.main()
