"""Slash migration — F1 slice (fun / nsfw / utils) regression tests.

Rules (docs/slash-migration/PLAN.md §4.1):
- Every prefix command has a slash counterpart; prefix commands were not removed.
- Every slash command has a Turkish description of 1-100 characters and a
  description for every option.
- The first executable line of every slash callback is ``interaction.response.defer``.
- Every command produces a visual embed (``build_*_embed`` / ``EmbedBuilder``).
- ``guild_only`` on server-bound commands; ``nsfw=True`` on NSFW commands.

Tests use no network/DB: cogs are loaded onto a fake ``Bot`` object.
"""
from __future__ import annotations

import ast
import asyncio
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
from discord.ext import commands

REPO_ROOT = Path(__file__).resolve().parent.parent
SLICE_FILES = (
    REPO_ROOT / "Commands" / "fun.py",
    REPO_ROOT / "Commands" / "utils.py",
    REPO_ROOT / "Commands" / "nsfw.py",
)
TURKISH_CHARS = set("çğıöşüÇĞİÖŞÜ")
ENGLISH_STOPWORDS = {
    "the", "and", "your", "you", "this", "with", "from", "for", "show", "get",
    "random", "about", "user", "server", "list", "image", "command", "commands",
}
NAME_RE = re.compile(r"^[a-z0-9_-]{1,32}$")

FUN_PREFIX = {
    "8ball", "say", "joke", "mock", "love", "rage", "howgay", "howaustic", "iq",
    "meme", "cat", "dog", "coinflip", "roll", "rps", "choose", "fact", "trivia",
    "slap", "hug", "pat", "kiss", "cuddle", "bite", "punch", "poke", "lick",
    "boop", "tickle", "wave", "highfive", "cry", "laugh", "blush", "yeet", "dance",
    "funpanel",  # UX-D (t_70768248): prefix-only fun panel
    "quote",
}
# rage prefix subset expanded with parity in G4: {add, list, remove, set}
FUN_RAGE_PREFIX = {"add", "list", "remove", "set"}
UTILS_PREFIX = {"ping", "owners", "banner", "avatar", "about", "userinfo"}
NSFW_PREFIX = {"bdsm", "hentai", "feet", "rule34"}

# FINAL5-G4: fun slash roots grouped (etkilesim/olcu/rastgele/rage);
# remaining direct roots: 8ball, say, meme, cat, dog, coinflip, roll, rps,
# choose, trivia.
FUN_SLASH = {
    "8ball", "say", "meme", "cat", "dog", "coinflip", "roll", "rps", "choose",
    "trivia", "etkilesim", "olcu", "rastgele", "quote",
}
FUN_SLASH_GROUPS = {
    "etkilesim": {
        "slap", "hug", "pat", "kiss", "cuddle", "bite", "punch", "poke",
        "lick", "boop", "tickle", "wave", "highfive", "cry", "laugh",
        "blush", "yeet", "dance",
    },
    "olcu": {"love", "howgay", "howaustic", "iq"},
    "rastgele": {"joke", "mock", "fact"},
}
FUN_RAGE_SLASH = {"add", "list", "remove", "set"}
# After FINAL5-G4, utils: ping/userinfo are plain roots; avatar/banner are in
# the profil group, owners/about are in the bot group.
UTILS_SLASH = {"ping", "userinfo", "profil", "bot"}
UTILS_SLASH_GROUPS = {
    "profil": {"avatar", "banner"},
    "bot": {"owners", "about"},
}
NSFW_SLASH = {"bdsm", "hentai", "feet", "rule34"}

EXPECTED_TOTAL_NODES = 57  # 20 roots (15 fun + 4 utils + nsfw) + 37 subcommands
EXPECTED_CALLBACKS = 49  # 39 fun + 6 utils + 4 nsfw (group nodes have no body)


class _FakeDB:
    async def fetchone(self, *args, **kwargs):
        return None

    async def fetchall(self, *args, **kwargs):
        return []

    async def execute(self, *args, **kwargs):
        return None


class _FakeUser:
    def __init__(self, uid: int = 1, name: str = "TestKullanıcı") -> None:
        self.id = uid
        self.display_name = name
        self.mention = f"<@{uid}>"
        self.display_avatar = SimpleNamespace(url="https://example.invalid/avatar.png")


class _FakeInteraction:
    """Minimal fake interaction for running callbacks without a real Discord connection."""

    def __init__(self) -> None:
        self.user = _FakeUser()
        self.response = SimpleNamespace(defer=AsyncMock(), is_done=lambda: False)
        self.followup = SimpleNamespace(send=AsyncMock())
        self.channel = SimpleNamespace(id=5, name="genel")
        self.guild = SimpleNamespace(id=99, name="Test Sunucu", get_member=lambda uid: None)


def _walk(command, acc):
    acc.append(command)
    if isinstance(command, discord.app_commands.Group):
        for child in command.commands:
            _walk(child, acc)
    return acc


def _slash_nodes():
    bot = commands.Bot(command_prefix="f.", intents=discord.Intents.none())
    setattr(bot, "db", _FakeDB())

    async def _load():
        for ext in ("Commands.fun", "Commands.utils", "Commands.nsfw"):
            await bot.load_extension(ext)

    asyncio.run(_load())
    nodes = {}
    for root in bot.tree.get_commands():
        for cmd in _walk(root, []):
            nodes[cmd.qualified_name] = cmd
    return bot, nodes


# ── AST helpers ──────────────────────────────────────────────────────────────


def _parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _slash_callbacks(tree: ast.Module) -> dict[str, ast.AsyncFunctionDef]:
    """Returns slash command callbacks (excluding prefix @commands.command)."""
    found = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.AsyncFunctionDef):
            continue
        for dec in node.decorator_list:
            if not isinstance(dec, ast.Call) or not isinstance(dec.func, ast.Attribute):
                continue
            root = dec.func.value
            root_name = root.id if isinstance(root, ast.Name) else ""
            if root_name == "commands":  # prefix decorator
                continue
            if dec.func.attr == "command" and (
                root_name == "app_commands" or root_name.endswith("_slash")
            ):
                found[node.name] = node
    return found


def _first_executable(fn: ast.AsyncFunctionDef) -> ast.stmt | None:
    body = list(fn.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]
    return body[0] if body else None


def _is_defer(stmt: ast.stmt) -> bool:
    if not isinstance(stmt, ast.Expr) or not isinstance(stmt.value, ast.Await):
        return False
    call = stmt.value.value
    return (
        isinstance(call, ast.Call)
        and isinstance(call.func, ast.Attribute)
        and call.func.attr == "defer"
        and isinstance(call.func.value, ast.Attribute)
        and call.func.value.attr == "response"
    )


def _call_names(fn: ast.AST) -> set[str]:
    names = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute):
                names.add(func.attr)
            elif isinstance(func, ast.Name):
                names.add(func.id)
    return names


def _uses_embed(fn: ast.AST) -> bool:
    return any(n.startswith("build_") or n == "EmbedBuilder" for n in _call_names(fn))


def _app_check_level(fn: ast.AsyncFunctionDef) -> str | None:
    for dec in fn.decorator_list:
        if not isinstance(dec, ast.Call) or not isinstance(dec.func, ast.Name):
            continue
        if dec.func.id != "kumiho_app_check":
            continue
        if dec.args and isinstance(dec.args[0], ast.Constant):
            return str(dec.args[0].value)
        return "public"
    return None


# ── Tests ────────────────────────────────────────────────────────────────────


class TestSlashEglence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot, cls.nodes = _slash_nodes()
        cls.trees = {path: _parse(path) for path in SLICE_FILES}
        cls.callbacks = {}
        for path, tree in cls.trees.items():
            for name, fn in _slash_callbacks(tree).items():
                cls.callbacks[name] = (path, fn)

    @classmethod
    def tearDownClass(cls):
        asyncio.run(cls.bot.close())

    # 1) Prefix commands are retained (backward compatibility)
    def test_prefix_commands_retained(self):
        fun = {c.name for c in self.bot.get_cog("Fun").get_commands()}
        utils = {c.name for c in self.bot.get_cog("Utils").get_commands()}
        nsfw = {c.name for c in self.bot.get_cog("Nsfw").get_commands()}

        self.assertEqual(fun, FUN_PREFIX)
        self.assertEqual(utils, UTILS_PREFIX)
        self.assertEqual(nsfw, {"nsfw"})

        fun_cog = self.bot.get_cog("Fun")
        rage = discord.utils.get(fun_cog.get_commands(), name="rage")
        self.assertEqual({c.name for c in rage.commands}, FUN_RAGE_PREFIX)
        nsfw_cog = self.bot.get_cog("Nsfw")
        nsfw_group = discord.utils.get(nsfw_cog.get_commands(), name="nsfw")
        self.assertEqual({c.name for c in nsfw_group.commands}, NSFW_PREFIX)

    # 2) Slash parity: every slice command has a slash registration
    def test_slash_parity(self):
        roots = {c.name for c in self.bot.tree.get_commands()}
        self.assertTrue(FUN_SLASH | {"rage"} <= roots)
        self.assertTrue(UTILS_SLASH <= roots)
        self.assertTrue("nsfw" in roots)

        for base in FUN_SLASH:
            self.assertIn(base, self.nodes, f"/{base} missing")
        for group, leaves in FUN_SLASH_GROUPS.items():
            for name in leaves:
                self.assertIn(f"{group} {name}", self.nodes)
        for name in FUN_RAGE_SLASH:
            self.assertIn(f"rage {name}", self.nodes)
        for name in UTILS_SLASH:
            self.assertIn(name, self.nodes)
        for group, leaves in UTILS_SLASH_GROUPS.items():
            for name in leaves:
                self.assertIn(f"{group} {name}", self.nodes)
        for name in NSFW_SLASH:
            self.assertIn(f"nsfw {name}", self.nodes)

        self.assertEqual(len(self.nodes), EXPECTED_TOTAL_NODES)

    # 3) Descriptions are Turkish and within Discord limits
    def test_descriptions_turkish_and_bounded(self):
        for qualified, cmd in self.nodes.items():
            desc = cmd.description or ""
            self.assertTrue(1 <= len(desc) <= 100, f"description length for /{qualified}: {len(desc)}")
            words = set(re.findall(r"[a-zçğıöşü]+", desc.lower()))
            looks_turkish = any(ch in TURKISH_CHARS for ch in desc) or (
                len(words) >= 2 and not (words & ENGLISH_STOPWORDS)
            )
            self.assertTrue(
                looks_turkish,
                f"description of /{qualified} does not look Turkish: {desc!r}",
            )
            self.assertNotIn("{prefix}", desc)
            self.assertNotIn("<", desc)

    # 4) Name contract and no collisions
    def test_slash_names_valid_and_unique(self):
        seen = {}
        for qualified, cmd in self.nodes.items():
            leaf = qualified.split()[-1]
            self.assertRegex(leaf, NAME_RE, f"invalid slash name: {qualified}")
            self.assertNotIn(qualified, seen, f"duplicate registration: {qualified}")
            seen[qualified] = cmd

        roots = [c.name for c in self.bot.tree.get_commands()]
        self.assertEqual(len(roots), len(set(roots)), f"root name collision: {roots}")

    # 5) Every option has a description, order follows Discord rules
    def test_options_described_and_ordered(self):
        checked = 0
        for qualified, cmd in self.nodes.items():
            optional_seen = False
            for param in getattr(cmd, "parameters", []):
                self.assertRegex(param.name, NAME_RE, f"option name for /{qualified}: {param.name}")
                self.assertTrue(
                    (param.description or "").strip(),
                    f"option '{param.name}' of /{qualified} has an empty description",
                )
                if param.required:
                    self.assertFalse(
                        optional_seen,
                        f"/{qualified}: required '{param.name}' after an optional option",
                    )
                    checked += 1
                else:
                    optional_seen = True
            self.assertLessEqual(len(getattr(cmd, "parameters", [])), 25)
        self.assertGreaterEqual(checked, 6, "fewer options scanned than expected")

    # 6) Defer: first executable line of every slash callback
    def test_defer_is_first_statement(self):
        self.assertEqual(len(self.callbacks), EXPECTED_CALLBACKS,
                         "AST scan did not find the expected number of commands")
        for name, (path, fn) in self.callbacks.items():
            first = _first_executable(fn)
            self.assertIsNotNone(first, f"{path.name}:{name} has an empty body")
            assert first is not None
            self.assertTrue(
                _is_defer(first),
                f"first line of {path.name}:{name} is not interaction.response.defer",
            )

    # 7) Visual embed: directly or via a helper (_slash_*)
    def test_every_command_produces_embed(self):
        for path, tree in self.trees.items():
            helpers = {
                node.name
                for node in ast.walk(tree)
                if isinstance(node, ast.AsyncFunctionDef)
                and node.name.startswith("_slash")
                and _uses_embed(node)
            }
            for name, fn in _slash_callbacks(tree).items():
                ok = _uses_embed(fn) or bool(_call_names(fn) & helpers)
                self.assertTrue(ok, f"{path.name}:{name} produces no embed")

    # 8) Permission level same as prefix
    def test_app_check_levels_match_prefix(self):
        expected_owner = {"slash_say"}
        for name, (path, fn) in self.callbacks.items():
            level = _app_check_level(fn)
            self.assertIn(level, {"public", "owner"}, f"{path.name}:{name} has no kumiho_app_check")
            if name in expected_owner:
                self.assertEqual(level, "owner", f"{name} must be owner")
            else:
                self.assertEqual(level, "public", f"{name} must be public")

    # 9) Server context and NSFW flags
    def test_guild_only_and_nsfw_flags(self):
        for qualified in ("rage add", "rage list", "rage remove", "rage set", "trivia",
                          "profil banner", "profil avatar", "userinfo"):
            self.assertTrue(self.nodes[qualified].guild_only, f"/{qualified} is not guild_only")

        self.assertTrue(self.nodes["nsfw"].nsfw, "/nsfw does not have nsfw=True")
        for name in NSFW_SLASH:
            node = self.nodes[f"nsfw {name}"]
            self.assertTrue(node.nsfw, f"/nsfw {name} does not have nsfw=True")
            self.assertTrue(node.guild_only, f"/nsfw {name} is not guild_only")

    # 10) No collision with slash names outside this slice
    def test_no_collision_with_other_slash_modules(self):
        slice_names = set(FUN_SLASH) | {"rage"} | UTILS_SLASH | {"nsfw"}
        pattern = re.compile(r"app_commands\.(?:command|Group)\(\s*name=\"([a-z0-9_-]+)\"")
        others = set()
        for path in (REPO_ROOT / "Commands").rglob("*.py"):
            if path in SLICE_FILES:
                continue
            others.update(pattern.findall(path.read_text(encoding="utf-8")))
        self.assertEqual(slice_names & others, set(), "slash name collides with another module")

    # 11) Behavior smoke: is defer + embed really sent?
    async def _invoke(self, cog_name, attr, *args):
        cog = self.bot.get_cog(cog_name)
        command = getattr(cog, attr)
        interaction = _FakeInteraction()
        await command.callback(cog, interaction, *args)
        return interaction

    def test_smoke_8ball_defers_and_sends_embed(self):
        interaction = asyncio.run(self._invoke("Fun", "slash_8ball", "Kumiho gerçek mi?"))
        interaction.response.defer.assert_awaited_once()
        embed = interaction.followup.send.await_args.kwargs.get("embed")
        self.assertIsNotNone(embed)
        self.assertIn("8-Top", embed.title)
        self.assertIn("Kumiho • Eğlence", embed.footer.text)
        self.assertIsNotNone(embed.timestamp)

    def test_smoke_rage_ver_writes_points_and_embeds(self):
        interaction = asyncio.run(self._invoke("Fun", "slash_rage_ver", _FakeUser(42, "Hedef")))
        interaction.response.defer.assert_awaited_once()
        embed = interaction.followup.send.await_args.kwargs.get("embed")
        self.assertIsNotNone(embed)
        self.assertIn("Rage Puanı Eklendi", embed.title)
        self.assertEqual(embed.fields[0].value, "`5 pts`")

    def test_smoke_nsfw_troll_is_ephemeral_embed(self):
        interaction = asyncio.run(self._invoke("Nsfw", "slash_nsfw_bdsm"))
        interaction.response.defer.assert_awaited_once_with(ephemeral=True)
        kwargs = interaction.followup.send.await_args.kwargs
        self.assertTrue(kwargs.get("ephemeral"))
        self.assertIn("Horny Jail", kwargs["embed"].title)
        self.assertIn("Kumiho • 18+", kwargs["embed"].footer.text)

    def test_smoke_utils_ping_defers_and_sends_embed(self):
        interaction = asyncio.run(self._invoke("Utils", "slash_ping"))
        interaction.response.defer.assert_awaited_once()
        embed = interaction.followup.send.await_args.kwargs.get("embed")
        self.assertIsNotNone(embed)
        self.assertIn("Pong", embed.title)
        self.assertIn("Kumiho • Araçlar", embed.footer.text)


if __name__ == "__main__":
    unittest.main()
