"""flow10-tail flowhelp reconstruction pins.

The original night/flow10-flowhelp commit (based on old flow6-guide4)
was not present in this repo when integrating, so its four semantic
hunks were re-applied against current main:

- Flows cog gets its own help category (Otomasyon ve Akışlar) with a
  localized help.category_otomasyon_akis key in all 5 locales.
- MyHelp.command_callback strips a double prefix (`f.help f.flow`,
  `/help /flow`) from the first token before resolving.
- The akıs group accepts the natural Turkish spelling `akış` as an
  alias (prefix and slash).
- flows.help puts the templates/preset line right after the Manage
  line in every locale (TR keeps the Şablonlar wording), not buried
  at the tail.
"""
import asyncio
import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")
os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef")

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import main  # noqa: E402
from core.i18n import has_key, t  # noqa: E402

LOCALES = ("tr", "en", "de", "es", "fr")


def run(coro):
    return asyncio.run(coro)


def load_locale(lang):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


class _CaptureDest:
    def __init__(self, store):
        self.store = store

    async def send(self, content=None, embed=None, **kw):
        self.store.append({"content": content, "embed": embed, "kw": kw})


class TestFlowhelpLocales(unittest.TestCase):
    def test_category_key_all_locales(self):
        self.assertEqual(
            main._HELP_CATEGORY_KEYS.get("Otomasyon ve Akışlar"),
            "help.category_otomasyon_akis")
        for loc in LOCALES:
            self.assertTrue(
                has_key("help.category_otomasyon_akis", loc), loc)
            self.assertEqual(
                main._help_category_name("Otomasyon ve Akışlar", loc),
                t("help.category_otomasyon_akis", loc), loc)

    def test_flows_cog_category_is_automation(self):
        import Commands.flows as flows_mod
        self.assertEqual(flows_mod._CATEGORY, "Otomasyon ve Akışlar")
        self.assertIn(flows_mod._CATEGORY, main._HELP_CATEGORY_KEYS)

    def test_templates_line_position_and_tr_wording(self):
        for loc in LOCALES:
            lines = load_locale(loc)["flows"]["help"].split("\n")
            tpl = [i for i, l in enumerate(lines)
                   if "templates" in l and "from=" in l]
            self.assertEqual(len(tpl), 1, loc)
            # Right after the Manage line (index 5), well before tail.
            self.assertEqual(tpl[0], 6, f"{loc}:{lines[tpl[0]][:60]}")
        tr_lines = load_locale("tr")["flows"]["help"].split("\n")
        self.assertTrue(tr_lines[6].startswith("Şablonlar:"), tr_lines[6][:60])


class TestAksAliasAndDoublePrefix(unittest.TestCase):
    def _setup(self):
        async def _go():
            bot = commands.Bot(
                command_prefix="f.", intents=discord.Intents.default())
            store = []
            # load_extension re-execs Commands.flows into a fresh module
            # object; remember the original so tests can restore it in
            # finally (later suites patch Commands.flows.* by name and
            # would otherwise patch the orphaned re-exec'd module).
            orig = sys.modules.get("Commands.flows")
            await bot.load_extension("Commands.flows")
            return bot, store, orig
        return _go

    @staticmethod
    def _restore(orig):
        if orig is not None:
            sys.modules["Commands.flows"] = orig

    def test_akis_turkish_alias_registered(self):
        async def _go():
            bot, _store, orig = await self._setup()()
            try:
                cmd = bot.get_command("akış")
                self.assertIsNotNone(cmd)
                self.assertEqual(cmd.name, "akıs")
                self.assertIn("akış", cmd.aliases)
            finally:
                await bot.close()
                self._restore(orig)
        run(_go())

    def test_help_double_prefix_and_akis_spelling(self):
        async def _go():
            bot, store, orig = await self._setup()()
            try:
                for query in ("f.flow", "/akış", "f.akış templates"):
                    store.clear()
                    help_cmd = main.MyHelp()
                    help_cmd._locale = AsyncMock(return_value="tr")
                    ctx = SimpleNamespace(
                        bot=bot, clean_prefix="f.", prefix="f.",
                        author=SimpleNamespace(id=1), guild=None,
                        command=None)
                    help_cmd.context = ctx
                    help_cmd.get_destination = lambda: _CaptureDest(store)
                    await help_cmd.command_callback(ctx, command=query)
                    self.assertTrue(store, query)
                    embed = store[-1]["embed"]
                    self.assertIsNotNone(embed, query)
                    self.assertIn("AKIS", (embed.title or "").upper(), query)
            finally:
                await bot.close()
                self._restore(orig)
        run(_go())


if __name__ == "__main__":
    unittest.main()
