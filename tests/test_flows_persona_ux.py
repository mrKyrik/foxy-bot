"""FLOW4 persona-UX pin tests (persona report defects 1, 4, 5).

- D1: the dedicated ``f.help akis`` page (group body + subcommand
  descriptions) renders from locale keys in every locale instead of
  the English cog docstrings.
- D4: bare ``f.flow`` is gated for non-managers/DMs with a short
  ask-an-admin notice, and the manager usage is multi-line with the
  L0/L1/L2 tiers defined.
- D5: ``f.help flows`` (plural) opens the dedicated akis page, the
  tour gains a flows entry, and the unknown-subcommand reply lists
  the working aliases plus a did-you-mean suggestion.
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

import core.onboarding as ob  # noqa: E402
import main  # noqa: E402
from Commands.flows import Flows, _suggest_flow_subcommand  # noqa: E402
import Commands.flows as _flows_module  # noqa: E402
from core.i18n import t  # noqa: E402

LOCALES = ("tr", "en", "de", "fr", "es")
AKIS_SUBCOMMANDS = (
    "ekle", "liste", "sil", "test", "enable", "disable", "istatistik", "son")


def run(coro):
    return asyncio.run(coro)


def load_locale(lang):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


class TestDedicatedHelpPageLocales(unittest.TestCase):
    """D1: cmd.akıs* keys drive the dedicated page body/descriptions."""

    def test_group_and_subcommand_keys_ship_in_all_locales(self):
        for lang in LOCALES:
            cmd = load_locale(lang)["cmd"]
            self.assertTrue(cmd["akıs"]["help"].strip(), lang)
            self.assertLessEqual(len(cmd["akıs"]["desc"]), 90, lang)
            for sub in AKIS_SUBCOMMANDS:
                value = cmd[f"akıs-{sub}"]["help"]
                self.assertTrue(value.strip(), f"{lang}:{sub}")
                self.assertLessEqual(len(value), 100, f"{lang}:{sub}")

    def test_non_english_help_is_not_the_english_docstring(self):
        en_body = t("cmd.akıs.help", "en")
        for lang in ("tr", "de", "fr", "es"):
            self.assertNotEqual(t("cmd.akıs.help", lang), en_body, lang)
            self.assertNotIn(
                "Logic flows: event", t("cmd.akıs.help", lang), lang)
            self.assertNotEqual(
                t("cmd.akıs-ekle.help", lang), t("cmd.akıs-ekle.help", "en"),
                lang)

    def test_localized_help_summary_uses_catalog(self):
        # Real command-shaped fakes: the parented candidate order must
        # resolve cmd.akıs.help / cmd.akıs-<sub>.help, never short_doc.
        group = SimpleNamespace(
            name="akıs", parent=None, short_doc="Logic flows (EN docstring)")
        sub = SimpleNamespace(
            name="ekle", parent=group,
            short_doc="Create a draft rule (EN docstring)")
        for lang in LOCALES:
            self.assertEqual(
                main._localized_cmd_help(group, lang),
                t("cmd.akıs.help", lang), lang)
            self.assertEqual(
                main._cmd_help_summary(sub, lang),
                t("cmd.akıs-ekle.help", lang), lang)


class _CaptureDest:
    def __init__(self, store):
        self.store = store

    async def send(self, content=None, embed=None, **kw):
        self.store.append({"content": content, "embed": embed, "kw": kw})


class TestHelpFlowsPlural(unittest.TestCase):
    """D5: `f.help flows` opens the akis group page, not the cog page."""

    def test_help_flows_opens_dedicated_page(self):
        async def _go():
            bot = commands.Bot(
                command_prefix="f.", intents=discord.Intents.default())
            store = []
            try:
                await bot.load_extension("Commands.flows")
                help_cmd = main.MyHelp()
                help_cmd._locale = AsyncMock(return_value="tr")
                ctx = SimpleNamespace(
                    bot=bot, clean_prefix="f.", prefix="f.",
                    author=SimpleNamespace(id=1), guild=None, command=None)
                help_cmd.context = ctx
                help_cmd.get_destination = lambda: _CaptureDest(store)
                await help_cmd.command_callback(ctx, command="flows")
            finally:
                # load_extension re-execs Commands.flows into a fresh
                # module object and replaces sys.modules["Commands.flows"]
                # (its ContextVars/classes are new objects); unload pops
                # the entry without restoring the original. Restore the
                # import-time module so later tests that bound Flows /
                # _FLOW_IN_FLIGHT at import keep toggling/reading the
                # same objects the cog under test uses — otherwise a
                # runtime `from Commands.flows import _FLOW_IN_FLIGHT`
                # grabs the fresh ContextVar, the in-flight guard is
                # missed, and the nested dispatch deadlocks on the
                # guild lock already held.
                try:
                    await bot.unload_extension("Commands.flows")
                except Exception:
                    pass
                if _flows_module is not None:
                    sys.modules["Commands.flows"] = _flows_module
                else:
                    sys.modules.pop("Commands.flows", None)
            return store

        store = run(_go())
        self.assertEqual(len(store), 1)
        embed = store[0]["embed"]
        self.assertIsNotNone(embed)
        self.assertIn("AKIS", (embed.title or "").upper().replace("ı", "I"))
        self.assertEqual(embed.description, t("cmd.akıs.help", "tr"))
        values = " ".join(f.value for f in embed.fields)
        self.assertIn(t("cmd.akıs-ekle.help", "tr"), values)
        self.assertIn(t("cmd.akıs-son.help", "tr"), values)
        self.assertNotIn("Create a draft rule", values)


def _bare_ctx(*, manage_guild, in_guild=True):
    sent = []

    async def _send(content=None, **kwargs):
        sent.append(content)

    ctx = SimpleNamespace(
        guild=SimpleNamespace(id=3001) if in_guild else None,
        author=SimpleNamespace(
            id=1002, guild_permissions=SimpleNamespace(
                manage_guild=manage_guild)),
        bot=SimpleNamespace(db=None),
    )
    ctx.send = _send
    cog = Flows(SimpleNamespace(db=None))
    return cog, ctx, sent


class TestBareFlowGate(unittest.TestCase):
    """D4: bare f.flow grammar is admin-only; manager text is scannable."""

    def test_non_manager_gets_short_ask_admin_notice(self):
        cog, ctx, sent = _bare_ctx(manage_guild=False)
        run(cog.akis.callback(cog, ctx, rest=""))
        self.assertEqual(sent, [t("flows.bare_no_permission", "tr")])
        self.assertIn("yöneticiye sor", sent[0])
        self.assertNotIn("min_level", sent[0])
        self.assertLess(len(sent[0]), 260)

    def test_dm_gets_guild_only_notice(self):
        cog, ctx, sent = _bare_ctx(manage_guild=True, in_guild=False)
        run(cog.akis.callback(cog, ctx, rest=""))
        self.assertEqual(sent, [t("flows.guild_only", "tr")])

    def test_manager_gets_multiline_usage_with_tiers_defined(self):
        cog, ctx, sent = _bare_ctx(manage_guild=True)
        run(cog.akis.callback(cog, ctx, rest=""))
        self.assertEqual(len(sent), 1)
        text = sent[0]
        self.assertGreaterEqual(text.count("\n"), 5)
        for tier in ("L0", "L1", "L2"):
            self.assertIn(tier, text)
        self.assertIn("yalnızca send_message", text)

    def test_tier_definitions_ship_in_all_locales(self):
        for lang in LOCALES:
            help_text = load_locale(lang)["flows"]["help"]
            self.assertGreaterEqual(help_text.count("\n"), 5, lang)
            for tier in ("L0", "L1", "L2"):
                self.assertIn(tier, help_text, f"{lang}:{tier}")
            self.assertIn("send_message", help_text, lang)
            self.assertIn("timeout", help_text, lang)

    def test_unknown_subcommand_is_also_gated_for_non_managers(self):
        cog, ctx, sent = _bare_ctx(manage_guild=False)
        run(cog.akis.callback(cog, ctx, rest="eneble X"))
        self.assertEqual(sent, [t("flows.bare_no_permission", "tr")])


class TestUnknownSubcommandDiscoverability(unittest.TestCase):
    """D5: aliases listed + did-you-mean for near-miss spellings."""

    def test_suggest_flow_subcommand(self):
        self.assertEqual(_suggest_flow_subcommand("eneble"), "enable")
        self.assertEqual(_suggest_flow_subcommand("lists"), "list")
        self.assertEqual(_suggest_flow_subcommand("bilmedigim"), "")
        self.assertEqual(_suggest_flow_subcommand("enable"), "")
        self.assertEqual(_suggest_flow_subcommand(""), "")

    def test_unknown_reply_lists_aliases_and_suggests(self):
        cog, ctx, sent = _bare_ctx(manage_guild=True)
        run(cog.akis.callback(cog, ctx, rest="eneble X"))
        self.assertEqual(len(sent), 1)
        self.assertIn("**eneble**", sent[0])
        self.assertIn("add/create/kur", sent[0])
        self.assertIn("stats/counters/sayac", sent[0])
        self.assertIn("recent/executions/gecmis", sent[0])
        self.assertIn(
            t("flows.did_you_mean", "tr", suggestion="enable"), sent[0])

    def test_new_flow_keys_ship_in_all_locales(self):
        for lang in LOCALES:
            flows = load_locale(lang)["flows"]
            self.assertTrue(flows["bare_no_permission"].strip(), lang)
            self.assertIn("{suggestion}", flows["did_you_mean"], lang)
            self.assertIn("add/create/kur", flows["unknown_subcommand"], lang)
            self.assertIn("{name}", flows["unknown_subcommand"], lang)


class TestTourFlowsEntry(unittest.TestCase):
    """D5: the guided tour surfaces flows in Moderasyon."""

    def test_tour_lists_flow_entry(self):
        usages = [u for u, _ in ob.get_category("moderasyon")["entries"]]
        self.assertIn("f.flow", usages)

    def test_tour_flow_entry_localized_all_locales(self):
        for lang in LOCALES:
            tour = load_locale(lang)["tour"]
            value = tour["entry_flow"]
            self.assertTrue(value.strip(), lang)
            self.assertTrue(value.endswith("."), (lang, value))
        embed = ob.build_category_embed("moderasyon", locale="tr")
        fields = {f.name: f.value for f in embed.fields}
        self.assertEqual(fields["`f.flow`"], t("tour.entry_flow", "tr"))
        self.assertNotEqual(fields["`f.flow`"], "tour.entry_flow")


if __name__ == "__main__":
    unittest.main()
