"""slash_slap output test — F541 format-safe fix regression.

Scope: the 5 slap templates of Commands/fun.py slash_slap; its old form was
``f"**{{author}}** ..."`` + trailing ``.format(author=..., target=...)``
Naively removing the ``f`` printed the ``{{author}}`` literal (bug); the correct
fix removes the ``f`` and turns ``{{author}}`` into ``{author}`` (likewise for target).
This test selects each template in turn and verifies that the output contains display_name + mention
and that no ``{author}``/``{target}``/``{{`` literals remain.

Pattern: tests/test_slash_eglence.py (fake Bot + _FakeInteraction +
command.callback). No network: get_reaction_gif is mocked on the instance.
"""
from __future__ import annotations

import ast
import asyncio
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import discord
from discord.ext import commands

REPO_ROOT = Path(__file__).resolve().parent.parent
FUN_PATH = REPO_ROOT / "Commands" / "fun.py"

GIF_URL = "https://example.invalid/slap.gif"

# Distinctive keywords distinguishing the templates in order (fun.py:1743-1747).
TEMPLATE_KEYWORDS = (
    "dev kokulu ıslak alabalıkla",
    "gıcırdayan lastik tavukla",
    "Madagaskar'a uçtu",
    "adalet ters tokadı",
    "kremalı turta fırlattı",
)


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
    """Minimal fake for running the callback without a real Discord connection."""

    def __init__(self) -> None:
        self.user = _FakeUser()
        self.response = SimpleNamespace(defer=AsyncMock(), is_done=lambda: False)
        self.followup = SimpleNamespace(send=AsyncMock())
        self.channel = SimpleNamespace(id=5, name="genel")
        self.guild = SimpleNamespace(id=99, name="Test Sunucu", get_member=lambda uid: None)


def _load_fun_bot():
    bot = commands.Bot(command_prefix="f.", intents=discord.Intents.none())
    setattr(bot, "db", _FakeDB())
    asyncio.run(bot.load_extension("Commands.fun"))
    return bot


class TestSlashSlapOutput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = _load_fun_bot()
        cls.cog = cls.bot.get_cog("Fun")
        cls.cog.get_reaction_gif = AsyncMock(return_value=GIF_URL)

    @classmethod
    def tearDownClass(cls):
        asyncio.run(cls.bot.close())

    async def _invoke(self, index: int, uye, sebep=None):
        """Calls slash_slap with random.choice pinned; returns (interaction, seen)."""
        seen = {}

        def pick(seq):
            seen["seq"] = list(seq)
            return seq[index]

        interaction = _FakeInteraction()
        command = self.cog.slash_slap
        with patch("Commands.fun.random.choice", side_effect=pick):
            await command.callback(self.cog, interaction, uye, sebep)
        return interaction, seen

    def test_all_templates_substitute_author_and_target(self):
        target = _FakeUser(2, "Hedef")
        for index, keyword in enumerate(TEMPLATE_KEYWORDS):
            with self.subTest(template=index):
                interaction, seen = asyncio.run(self._invoke(index, target, "spam"))
                interaction.response.defer.assert_awaited_once()
                self.assertEqual(len(seen["seq"]), len(TEMPLATE_KEYWORDS))

                embed = interaction.followup.send.await_args.kwargs.get("embed")
                self.assertIsNotNone(embed)
                self.assertEqual(embed.title, "👋 Tokat!")
                self.assertEqual(embed.image.url, GIF_URL)

                desc = embed.description
                self.assertIn("**TestKullanıcı**", desc)
                self.assertIn("**<@2>**", desc)
                self.assertEqual(target.mention, "<@2>")
                self.assertIn(keyword, desc)
                self.assertIn("\nSebep: *spam*", desc)
                # Acceptance criterion of the format-safe fix: no literal remnants.
                self.assertNotIn("{author}", desc)
                self.assertNotIn("{target}", desc)
                self.assertNotIn("{{", desc)
                self.assertNotIn("}}", desc)

    def test_no_sebep_line_when_reason_absent(self):
        target = _FakeUser(2, "Hedef")
        interaction, _ = asyncio.run(self._invoke(0, target))
        embed = interaction.followup.send.await_args.kwargs.get("embed")
        self.assertIsNotNone(embed)
        self.assertNotIn("Sebep:", embed.description)
        self.assertIn("**TestKullanıcı**", embed.description)
        self.assertIn(TEMPLATE_KEYWORDS[0], embed.description)

    def test_templates_are_plain_strings_not_fstrings(self):
        """F541 guard: slash_slap msgs items must not be JoinedStr (f-string),
        each must be a plain str Constant carrying the .format keys."""
        tree = ast.parse(FUN_PATH.read_text(encoding="utf-8"))
        fn = next(
            node for node in ast.walk(tree)
            if isinstance(node, ast.AsyncFunctionDef) and node.name == "slash_slap"
        )
        msgs_assign = next(
            node for node in fn.body
            if isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "msgs" for t in node.targets)
        )
        self.assertIsInstance(msgs_assign.value, ast.List)
        elts = msgs_assign.value.elts
        self.assertEqual(len(elts), len(TEMPLATE_KEYWORDS))
        for elt in elts:
            self.assertIsInstance(elt, ast.Constant, "msgs item must not be an f-string (F541)")
            self.assertIsInstance(elt.value, str)
            self.assertIn("{author}", elt.value)
            self.assertIn("{target}", elt.value)
            self.assertNotIn("{{", elt.value)


if __name__ == "__main__":
    unittest.main()
