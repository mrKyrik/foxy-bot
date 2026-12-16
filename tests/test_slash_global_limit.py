"""FINAL-3: regression test for Discord's 100 global slash limit.

The total number of top-level slash commands exceeds 100; overflowing hybrid
commands must be captured while the cog loads and moved to guild scope
(prefix paths and cog loading must not be affected — in particular, the
Moderation cog must not fall over).

Cog loading runs in a subprocess so shared process state is not polluted;
the parent only verifies the printed JSON summary. No real Discord/DB.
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
            self.assertTrue(present, f"missing prefix command: {name}")
        self.assertLessEqual(result["global_top"], 100)
        # FINAL5 grouping landed at 55 top-level slots; CATPERM added
        # /category-permissions (+1) and I18N-S1 adds /language (+1), so
        # the integrated tree totals 57. GAP-2 adds /joingate (+1),
        # GAP-B1 adds /poll (+1), /starboard (+1) and /invite (+1) = 61.
        # GAP-B2 adds /panic-lock, /panic-unlock and /anti-nuke (+3) = 64.
        # GAP-B3 adds /voiceroles (+1) = 65.
        # GAP-G7R adds /snapshot and /restore (+2), GAP-G14 adds
        # /ozelkomut (+1), GAP-G17 adds /analytics (+1) and GAP-G20 adds
        # /rep (+1) = 70. FLOW10-FLOWHELP adds the natural-TR /akış
        # alias (+1) = 71. FLOW17 adds /quote (+1) = 72.
        # Nothing overflows to guild scope; /sync stays global (overflow
        # empty below, total = 72 after flow17 /quote).
        self.assertEqual(result["overflow"], [])
        self.assertEqual(result["guild_count"], 0)
        # Total top-level slash = global + overflow (no missing commands)
        self.assertEqual(result["global_top"] + len(result["overflow"]), 72)


if __name__ == "__main__":
    unittest.main()
