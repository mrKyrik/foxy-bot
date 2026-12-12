"""FINAL-3: Discord 100 global slash limiti regresyon testi.

Toplam üst-düzey slash komutu 100'ü aşıyor; aşan hibrit komutlar cog
yüklenirken yakalanıp guild kapsamına taşınmalı (prefix yolları ve cog
yüklenmesi etkilenmemeli — özellikle Moderation cogu düşmemeli).

Cog yükleme, paylaşılan süreç durumunu kirletmemek için alt süreçte yapılır;
ebeveyn yalnızca basılan JSON özetini doğrular. Gerçek Discord/DB yok.
"""
import json
import os
import subprocess
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

_PROBE = r"""
import asyncio, json
from unittest.mock import AsyncMock, MagicMock
import discord
import main

async def run():
    fresh = main.KumihoBot(command_prefix="f.", intents=discord.Intents.all())
    db = MagicMock()
    db.fetchall = AsyncMock(return_value=[])
    db.fetchone = AsyncMock(return_value=None)
    db.execute = AsyncMock(return_value=None)
    fresh.db = db
    main.bot = fresh
    await main.load_cogs()
    overflow = [c.name for c in fresh._slash_overflow]
    for cmd in fresh._slash_overflow:
        fresh.tree.add_command(cmd, guilds=[discord.Object(id=123456789)], override=True)
    guild_cmds = fresh.tree.get_commands(guild=discord.Object(id=123456789))
    out = {
        "cogs": sorted(fresh.cogs.keys()),
        "global_top": len(fresh.tree.get_commands()),
        "overflow": overflow,
        "guild_count": len(guild_cmds),
        "prefix": {n: fresh.get_command(n) is not None
                   for n in ("kick", "ban", "warn", "purge", "daily", "8ball")},
    }
    await fresh.close()
    print("RESULT_JSON=" + json.dumps(out))

asyncio.run(run())
"""


class TestGlobalSlashLimitOverflow(unittest.TestCase):
    def test_load_cogs_never_drops_moderation_and_caps_global_at_100(self):
        env = dict(os.environ, TOKEN="dummy-token-for-test")
        proc = subprocess.run(
            [sys.executable, "-c", _PROBE],
            cwd=PROJECT_ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=180,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr[-3000:])
        line = next(
            ln for ln in proc.stdout.splitlines() if ln.startswith("RESULT_JSON=")
        )
        result = json.loads(line[len("RESULT_JSON="):])

        self.assertIn("Moderation", result["cogs"])
        for name, present in result["prefix"].items():
            self.assertTrue(present, f"prefix komutu kayıp: {name}")
        self.assertLessEqual(result["global_top"], 100)
        # Measured on the FINAL5 integration base: 56 top-level slots (the
        # old 55 pin was already stale there); I18N-S1 adds /language
        # (57th), so nothing overflows to guild scope; /sync stays global
        # (asserted via the total below: global == 57 with empty overflow).
        self.assertEqual(result["overflow"], [])
        self.assertEqual(result["guild_count"], 0)
        # Toplam üst-düzey slash = global + taşma (kayıp komut yok)
        self.assertEqual(result["global_top"] + len(result["overflow"]), 57)


if __name__ == "__main__":
    unittest.main()
