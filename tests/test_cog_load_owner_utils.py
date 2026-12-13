"""Regresyon: Commands.utils 'owner' alias cakismasi (canli bulgu 2026-12-13).

FINAL5-G6 `/owner` hybrid grubunu (Commands/owner.py, prefix adi da
`owner`) ekledi; Commands/utils.py'deki prefix `owners` komutu
`aliases=["owner"]` tasiyordu. Iki cog da ayni bot'ta yuklenince
CommandRegistrationError firliyordu ve yukleme sirasi ne olursa olsun
ikinci cog dusuyordu (canlida fallback loader Utils'i alias'i elle
tirpanlayarak kurtariyordu).

Mevcut tests/test_slash_final5_g6.py bu yuzden geciyordu: Owner'i dogrudan
import edip (module-level _drop_utils_owner_alias paylasilan Utils
sinifindaki alias'i siliyor) add_cog ile yukluyordu; gercek extension
loader yolu (bot.load_extension, modulu taze exec eder) hic denenmiyordu.

Bu test gercek yukleme yolunu kullanir: her senaryoda Commands.owner /
Commands.utils sys.modules'tan dusurulup (taze surec taklidi)
bot.load_extension ile, HER IKI SIRADA da yuklenir.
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
                ok, f"{order} load_extension ile yuklenemedi (bkz. hata loglari)"
            )
            self.assertIn("Owner", bot.cogs)
            self.assertIn("Utils", bot.cogs)

            owner_cmd = bot.get_command("owner")
            self.assertIsNotNone(owner_cmd, "prefix f.owner (hybrid grup) yok")
            self.assertEqual(owner_cmd.cog_name, "Owner")

            owners_cmd = bot.get_command("owners")
            self.assertIsNotNone(owners_cmd, "prefix f.owners yok")
            self.assertEqual(owners_cmd.cog_name, "Utils")
            self.assertNotIn("owner", list(owners_cmd.aliases or []))

            slash = _tree_qualified_names(bot)
            self.assertIn("owner", slash, "/owner slash grubu yok")
            self.assertIn("bot owners", slash, "/bot owners slash komutu yok")
        finally:
            asyncio.run(bot.close())
            _fresh(("Commands.owner", "Commands.utils"))

    def test_owner_then_utils_loads_via_extension_loader(self):
        self._run_scenario(["Commands.owner", "Commands.utils"])

    def test_utils_then_owner_loads_via_extension_loader(self):
        self._run_scenario(["Commands.utils", "Commands.owner"])


if __name__ == "__main__":
    unittest.main()
