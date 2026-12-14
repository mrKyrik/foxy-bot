"""Commands/economy.py slash migration — contract and regression tests.

Scope (docs/slash-migration/PLAN.md §4, F2):
  • all 36 nodes are hybrid (slash + prefix)
  • Turkish descriptions and parameter descriptions
  • first-line defer, embed factories, autocomplete registrations
  • prefix names/aliases preserved
  • core/responses, core/embeds and checks root-normalization
"""

import ast
import asyncio
import inspect
import os
import sys
import textwrap
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from discord.ext import commands  # noqa: E402

import Commands.economy as economy_module  # noqa: E402
from core import checks as checks_module  # noqa: E402
from core.embeds import error, success  # noqa: E402
from core.responses import defer, respond  # noqa: E402

# FINAL5-G2 onwards the economy tree: 11 hybrid roots + econpanel (prefix-only)
# + 28 leaves = 40 nodes. Roots: perk, wallet, earn, market, inventory,
# gamble, social, farm, daily, work, pay.
TOP_LEVEL_NAMES = {
    "perk", "wallet", "earn", "market", "inventory", "gamble", "social",
    "farm", "daily", "work", "pay",
}
SUBCOMMAND_NAMES = {
    "perk": {"color", "title"},
    "wallet": {"profile", "deposit", "withdraw", "cooldowns", "leaderboard"},
    "earn": {"beg", "crime", "fish", "hunt", "mine"},
    "market": {"buy", "sell"},
    "inventory": {"use"},
    "gamble": {"gamble", "slots", "roulette", "blackjack", "highlow", "scratch"},
    "social": {"marry", "divorce", "rob"},
    "farm": {"plant", "water", "status", "harvest"},
}
EXPECTED_ALIASES = {
    "wallet": {"balance", "bal"},
    "wallet profile": {"prof"},
    "wallet deposit": {"dep"},
    "wallet withdraw": {"with"},
    "wallet leaderboard": {"lb", "richest"},
    "wallet cooldowns": {"cd"},
    "market": {"shop", "store"},
    "inventory": {"inv"},
    "gamble gamble": {"cfg"},
    "gamble blackjack": {"bj"},
    "gamble highlow": {"hl"},
    "social rob": {"steal"},
    "pay": {"give"},
}
EXPECTED_AUTOCOMPLETE = {
    "wallet deposit": {"miktar"},
    "wallet withdraw": {"miktar"},
    "market buy": {"esya"},
    "market sell": {"esya"},
    "inventory use": {"esya"},
    "gamble slots": {"bahis"},
    "gamble gamble": {"bahis"},
    "gamble roulette": {"tahmin", "bahis"},
    "gamble blackjack": {"bahis"},
    "gamble highlow": {"bahis"},
    "farm plant": {"urun"},
}


def _walk(cog_class):
    """Root commands + subcommands; each node once."""
    seen = []
    seen_ids = set()

    def add(command):
        if id(command) in seen_ids:
            return
        seen_ids.add(id(command))
        seen.append(command)
        for child in getattr(command, "commands", []):
            add(child)

    for command in cog_class.__cog_commands__:
        if command.parent is None:
            add(command)
    return seen


def _first_statement_is_defer(command):
    source = textwrap.dedent(inspect.getsource(command.callback))
    tree = ast.parse(source)
    body = tree.body[0].body
    if not body:
        return False
    index = 0
    if isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        index = 1  # first executable line after the docstring
    if len(body) <= index:
        return False
    first = body[index]
    if not isinstance(first, ast.Expr) or not isinstance(first.value, ast.Await):
        return False
    call = first.value.value
    return isinstance(call, ast.Call) and getattr(call.func, "id", None) == "defer"


class TestEconomySlashContract(unittest.TestCase):
    def setUp(self):
        self.commands = _walk(economy_module.Economy)
        self.by_path = {command.qualified_name: command for command in self.commands}

    def test_all_36_nodes_exist_as_hybrid(self):
        # FINAL5-G2: 40 nodes (11 hybrid roots + econpanel prefix-only + 28 leaves).
        # Due to the slash limit (100 global) the panel is deliberately not hybrid.
        self.assertEqual(len(self.commands), 40, sorted(self.by_path))
        expected_paths = set(TOP_LEVEL_NAMES) | {"econpanel"} | {
            f"{root} {leaf}"
            for root, leaves in SUBCOMMAND_NAMES.items()
            for leaf in leaves
        }
        self.assertEqual(set(self.by_path), expected_paths)
        for command in self.commands:
            if command.qualified_name == "econpanel":
                self.assertNotIsInstance(command, commands.HybridCommand)
                self.assertIsNone(getattr(command, "app_command", None))
                continue
            self.assertIsInstance(
                command, (commands.HybridCommand, commands.HybridGroup),
                f"{command.qualified_name} is not hybrid: {type(command).__name__}",
            )
            app_command = getattr(command, "app_command", None)
            self.assertIsNotNone(app_command, f"{command.qualified_name} has no slash registration")

    def test_turkish_descriptions_are_valid(self):
        from core.i18n import t as _t

        for command in self.commands:
            description = command.description or ""
            if description.startswith("cmd."):
                description = _t(description, "en")
            self.assertGreaterEqual(len(description), 10, command.qualified_name)
            self.assertLessEqual(len(description), 100, command.qualified_name)
            self.assertTrue(description.endswith("."), command.qualified_name)
            self.assertNotIn("işlemini güvenli", description, command.qualified_name)
            self.assertNotIn("Kullanım:", description, command.qualified_name)
            # FINAL5-G2: docstring first lines are in English (card rule),
            # slash descriptions remain Turkish — equality no longer holds;
            # a non-empty docstring (prefix help fallback) is sufficient.
            first_doc_line = (command.callback.__doc__ or "").strip().splitlines()
            self.assertTrue(first_doc_line and first_doc_line[0].strip(),
                            command.qualified_name)

    def test_parameter_descriptions_are_complete(self):
        for command in self.commands:
            app_command = getattr(command, "app_command", None)
            params = getattr(app_command, "_params", None) or {}
            for name, param in params.items():
                self.assertTrue(param.description, f"{command.qualified_name}.{name} has no description")

    def test_autocomplete_registrations(self):
        for path, expected in EXPECTED_AUTOCOMPLETE.items():
            command = self.by_path[path]
            params = command.app_command._params
            for name in expected:
                self.assertIsNotNone(
                    params[name].autocomplete,
                    f"{path}.{name} has no autocomplete registered",
                )

    def test_defer_is_first_statement_everywhere(self):
        for command in self.commands:
            if command.qualified_name == "econpanel":
                continue  # prefix-only panel; defer pattern is in the View callbacks (see test_econ_panel_ux)
            self.assertTrue(
                _first_statement_is_defer(command),
                f"{command.qualified_name} has no defer as its first line",
            )

    def test_prefix_parity_names_and_aliases(self):
        for path, aliases in EXPECTED_ALIASES.items():
            command = self.by_path[path]
            self.assertEqual(command.qualified_name, path)
            self.assertEqual(set(command.aliases), aliases, path)

    def test_no_direct_embed_or_embed_color(self):
        source = inspect.getsource(economy_module)
        self.assertNotIn("discord.Embed(", source)
        self.assertNotIn("color=discord.Color", source)
        self.assertIn("from core.embeds import", source)

    def test_ephemeral_decisions(self):
        for command_name in ("wallet", "wallet profile", "inventory", "wallet cooldowns"):
            command = self.by_path[command_name]
            segment = textwrap.dedent(inspect.getsource(command.callback))
            self.assertIn("await defer(ctx, ephemeral=True)", segment, command_name)
            self.assertIn("ephemeral=True", segment, command_name)

    def test_parse_amount_supports_all_half_and_suffixes(self):
        parse = economy_module.Economy._parse_amount
        self.assertEqual(parse("all", 1500), 1500)
        self.assertEqual(parse("half", 1501), 750)
        self.assertEqual(parse("1k", 5000), 1000)
        self.assertEqual(parse("1,250", 5000), 1250)
        self.assertIsNone(parse("abc", 5000))
        self.assertIsNone(parse(None, 5000))


class _FakeResponse:
    def __init__(self):
        self.done = False
        self.sent = []
        self.deferred = []

    def is_done(self):
        return self.done

    async def send_message(self, **kwargs):
        self.done = True
        self.sent.append(kwargs)

    async def defer(self, **kwargs):
        self.done = True
        self.deferred.append(kwargs)


class TestResponsesAndEmbeds(unittest.TestCase):
    def test_respond_prefix_uses_channel_send(self):
        ctx = SimpleNamespace(interaction=None)
        ctx.send = AsyncMock(return_value="message")
        result = asyncio.run(respond(ctx, embed=success("Başlık", "Açıklama")))
        self.assertEqual(result, "message")
        ctx.send.assert_awaited_once()

    def test_respond_interaction_first_and_followup(self):
        response = _FakeResponse()
        followup = SimpleNamespace(send=AsyncMock(return_value="followup"))
        interaction = SimpleNamespace(
            response=response,
            followup=followup,
            original_response=AsyncMock(return_value="original"),
        )
        ctx = SimpleNamespace(interaction=interaction)

        result = asyncio.run(respond(ctx, content="ilk"))
        self.assertEqual(result, "original")
        self.assertEqual(response.sent[0]["content"], "ilk")

        result = asyncio.run(respond(ctx, content="ikinci", ephemeral=True))
        self.assertEqual(result, "followup")
        self.assertEqual(followup.send.await_args.kwargs["content"], "ikinci")
        self.assertTrue(followup.send.await_args.kwargs["ephemeral"])

    def test_defer_is_noop_for_prefix_and_idempotent(self):
        ctx = SimpleNamespace(interaction=None)
        self.assertFalse(asyncio.run(defer(ctx)))

        response = _FakeResponse()
        ctx = SimpleNamespace(interaction=SimpleNamespace(response=response))
        self.assertTrue(asyncio.run(defer(ctx, ephemeral=True)))
        self.assertFalse(asyncio.run(defer(ctx)))
        self.assertEqual(len(response.deferred), 1)

    def test_embed_factories_use_palette_footer_and_timestamp(self):
        ok = success("Tamam", "Sonuç", command="balance")
        self.assertTrue(ok.title.startswith("✅"))
        self.assertEqual(ok.color.value, 0x2ECC71)
        self.assertEqual(ok.footer.text, "Kumiho • /balance")
        self.assertIsNotNone(ok.timestamp)

        bad = error("Hata", "Neden")
        self.assertTrue(bad.title.startswith("❌"))
        self.assertEqual(bad.color.value, 0xE74C3C)


class TestPermissionKeyNormalization(unittest.TestCase):
    def test_subcommand_normalizes_to_root(self):
        root = SimpleNamespace(qualified_name="perk", name="perk")
        child = SimpleNamespace(qualified_name="perk color", name="color", root_parent=root)
        self.assertEqual(checks_module._permission_key(child), "perk")

    def test_top_level_and_missing(self):
        command = SimpleNamespace(qualified_name="balance", name="balance", root_parent=None)
        self.assertEqual(checks_module._permission_key(command), "balance")
        self.assertEqual(checks_module._permission_key(None), "unknown")


class TestEconomyLifecycle(unittest.TestCase):
    def _ctx(self, path):
        response = _FakeResponse()

        async def _followup_send(**kwargs):
            response.sent.append(kwargs)
            return "followup"

        followup = SimpleNamespace(send=_followup_send)
        return SimpleNamespace(
            author=SimpleNamespace(id=42),
            interaction=SimpleNamespace(response=response, followup=followup),
            command=SimpleNamespace(qualified_name=path),
        ), response

    def test_before_invoke_defers_before_lock_and_releases(self):
        cog = economy_module.Economy(SimpleNamespace())
        ctx, response = self._ctx("wallet profile")
        asyncio.run(cog.cog_before_invoke(ctx))
        self.assertTrue(response.deferred[0]["ephemeral"])
        self.assertTrue(cog._get_lock(42).locked())
        asyncio.run(cog.cog_after_invoke(ctx))
        self.assertFalse(cog._get_lock(42).locked())

    def test_public_game_defers_non_ephemeral(self):
        cog = economy_module.Economy(SimpleNamespace())
        ctx, response = self._ctx("gamble slots")
        asyncio.run(cog.cog_before_invoke(ctx))
        self.assertFalse(response.deferred[0]["ephemeral"])
        asyncio.run(cog.cog_after_invoke(ctx))

    def test_error_path_releases_lock(self):
        cog = economy_module.Economy(SimpleNamespace())
        ctx, response = self._ctx("wallet profile")
        asyncio.run(cog.cog_before_invoke(ctx))
        asyncio.run(cog.cog_command_error(ctx, RuntimeError("beklenmeyen")))
        self.assertFalse(cog._get_lock(42).locked())
        # Rendering is central (tree/on_command_error); cog releases lock only.
        self.assertEqual(response.sent, [])


if __name__ == "__main__":
    unittest.main()
