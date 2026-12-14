"""Log test for the level-reward role-grant failure (t_e6f85f25).

If member.add_roles(role) blows up when add_xp levels up, behaviour must
stay the same (the error is swallowed, flow continues) but instead of a
silent `pass`, guild/member/role ids + exc_info must be visible via
log.warning.
"""
import asyncio
import logging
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

GUILD_ID = 111
MEMBER_ID = 999
ROLE_ID = 777


class _StubDB:
    def __init__(self):
        self.executed = []
        self.fetchone_result = {"xp": 150, "level": 0}

    async def fetchone(self, *args, **kwargs):
        return self.fetchone_result

    async def execute(self, *args, **kwargs):
        self.executed.append(args)


def _make_cog():
    bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
    bot.db = _StubDB()
    cog = Leveling(bot)
    cog.level_rewards = {str(GUILD_ID): {1: ROLE_ID}}
    return bot, cog


def _make_member(add_roles):
    role = SimpleNamespace(id=ROLE_ID)
    guild = SimpleNamespace(id=GUILD_ID, get_role=lambda rid: role if rid == ROLE_ID else None)
    return SimpleNamespace(id=MEMBER_ID, roles=[], guild=guild, add_roles=add_roles)


class TestLevelRewardRoleFailureLogged(unittest.TestCase):
    def test_add_roles_forbidden_logged_and_flow_continues(self):
        _bot, cog = _make_cog()
        calls = []

        async def boom(role, reason=None):
            calls.append((role.id, reason))
            raise discord.Forbidden(
                SimpleNamespace(status=403, reason="Forbidden"),
                "Missing Permissions",
            )

        member = _make_member(boom)
        with self.assertLogs("Commands.leveling", level="WARNING") as cm:
            result = asyncio.run(cog.add_xp(member, 10))

        self.assertIsNone(result)
        self.assertEqual(calls, [(ROLE_ID, "Level role reward")])
        joined = "\n".join(cm.output)
        for token in (str(GUILD_ID), str(MEMBER_ID), str(ROLE_ID)):
            self.assertIn(token, joined)
        self.assertTrue(
            any(r.exc_info and r.exc_info[0] is discord.Forbidden for r in cm.records),
            "log record must carry exc_info",
        )
        # Flow continued: the level UPDATE was executed.
        self.assertTrue(
            any("level = ?" in str(a[0]) for a in cog.bot.db.executed),
            "expected a level UPDATE",
        )

    def test_add_roles_generic_exception_logged_and_flow_continues(self):
        _bot, cog = _make_cog()

        async def boom(role, reason=None):
            raise RuntimeError("role hierarchy boom")

        member = _make_member(boom)
        with self.assertLogs("Commands.leveling", level="WARNING") as cm:
            result = asyncio.run(cog.add_xp(member, 10))

        self.assertIsNone(result)
        joined = "\n".join(cm.output)
        self.assertIn("role hierarchy boom", joined)
        self.assertTrue(
            any(r.levelno == logging.WARNING for r in cm.records),
            "expected a WARNING-level log",
        )


if __name__ == "__main__":
    unittest.main()
