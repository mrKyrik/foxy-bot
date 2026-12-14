"""Regression: the Commands.utils 'owner' alias conflict (live finding 2026-12-13).

FINAL5-G6 added the `/owner` hybrid group (Commands/owner.py, whose
prefix name is also `owner`); the prefix `owners` command in
Commands/utils.py carried `aliases=["owner"]`. When both cogs were
loaded into the same bot, a CommandRegistrationError was raised and,
regardless of load order, the second cog failed (in production the
fallback loader rescued Utils by manually trimming the alias).

The existing tests/test_slash_final5_g6.py passed for this reason: it
imported Owner directly (module-level _drop_utils_owner_alias deletes
the alias on the shared Utils class) and loaded it with add_cog; the
real extension-loader path (bot.load_extension, which execs the module
fresh) was never exercised.

This test uses the real loading path: in each scenario
Commands.owner / Commands.utils are dropped from sys.modules (a fresh
process imitation) and loaded via bot.load_extension, in BOTH ORDERS.
"""
import asyncio
import sys
import unittest

import discord
from discord.ext import commands


def _fresh(pair):
    for name in pair:
        sys.modules.pop(name, None)


async def _load_in_order(order):
    _fresh(("Commands.owner", "Commands.utils"))
    bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
    try:
        for ext in order:
            await bot.load_extension(ext)
        return bot, True
    except Exception:
        return bot, False


def _tree_qualified_names(bot):
    names = set()

    def walk(cmds, prefix=""):
        for c in cmds:
            qname = f"{prefix}{c.name}"
            names.add(qname)
            sub = getattr(c, "commands", None)
            if sub:
                walk(list(sub), prefix=f"{qname} ")

    walk(bot.tree.get_commands())
    return names


class TestOwnerUtilsCoLoad(unittest.TestCase):
    def _run_scenario(self, order):
        bot, ok = asyncio.run(_load_in_order(order))
        try:
            self.assertTrue(
                ok, f"{order} could not be loaded via load_extension (see error logs)"
            )
            self.assertIn("Owner", bot.cogs)
            self.assertIn("Utils", bot.cogs)

            owner_cmd = bot.get_command("owner")
            self.assertIsNotNone(owner_cmd, "no prefix f.owner (hybrid group)")
            self.assertEqual(owner_cmd.cog_name, "Owner")

            owners_cmd = bot.get_command("owners")
            self.assertIsNotNone(owners_cmd, "no prefix f.owners")
            self.assertEqual(owners_cmd.cog_name, "Utils")
            self.assertNotIn("owner", list(owners_cmd.aliases or []))

            slash = _tree_qualified_names(bot)
            self.assertIn("owner", slash, "no /owner slash group")
            self.assertIn("bot owners", slash, "no /bot owners slash command")
        finally:
            asyncio.run(bot.close())
            _fresh(("Commands.owner", "Commands.utils"))

    def test_owner_then_utils_loads_via_extension_loader(self):
        self._run_scenario(["Commands.owner", "Commands.utils"])

    def test_utils_then_owner_loads_via_extension_loader(self):
        self._run_scenario(["Commands.utils", "Commands.owner"])


if __name__ == "__main__":
    unittest.main()
