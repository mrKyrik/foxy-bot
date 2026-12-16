"""Level-reward mode (stack vs sequential) bot grant tests (flow13).

Fake-cog harness mirrors tests/test_level_reward_hierarchy.py: the
stub DB serves a profile that levels up on every ``add_xp`` call, the
reward rows the grant-time cache refresh reads, and the per-guild
mode the grant path reads directly. Member/role/guild are plain
namespaces whose ``add_roles``/``remove_roles`` mutate ``roles``.
"""
import asyncio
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
ROLE_A = 1001  # level 1 reward
ROLE_B = 1002  # level 2 reward
ROLE_UNRELATED = 2001


class _StubDB:
    """Profile/Apollo stub: always enough XP to level up once per call."""

    def __init__(self, rewards, mode="sequential", profile_level=1):
        self._rewards = list(rewards)  # [(level, role_id), ...]
        self.mode = mode
        self.profile_level = profile_level
        self.executed = []

    async def execute(self, *args, **kwargs):
        self.executed.append(args)

    async def fetchall(self, *args, **kwargs):
        return []

    async def fetchone(self, *args, **kwargs):
        return {"xp": 100000, "level": self.profile_level}

    async def get_level_rewards(self, guild_id):
        return list(self._rewards)

    async def get_level_reward_mode(self, guild_id):
        return self.mode


def _role(role_id, position=1, managed=False):
    return SimpleNamespace(
        id=role_id, position=position, managed=managed,
        mention=f"<@&{role_id}>", name=f"role{role_id}",
    )


def _make_cog(rewards, mode, profile_level=1):
    bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
    bot.db = _StubDB(rewards, mode=mode, profile_level=profile_level)
    cog = Leveling(bot)
    return cog


def _member(cog_roles, held, add_roles_impl=None, bot_top=99):
    by_id = {r.id: r for r in cog_roles}
    guild = SimpleNamespace(
        id=GUILD_ID,
        me=SimpleNamespace(top_role=SimpleNamespace(position=bot_top)),
        get_role=lambda rid: by_id.get(rid),
        roles=list(cog_roles),
        get_channel=lambda cid: None,
    )
    member = SimpleNamespace(
        id=999, mention="<@999>", guild=guild, roles=list(held),
        display_avatar=SimpleNamespace(replace=lambda **kw: None),
    )

    async def add_roles(role, reason=None):
        if add_roles_impl is not None:
            await add_roles_impl(role)
        if all(r.id != role.id for r in member.roles):
            member.roles.append(role)

    async def remove_roles(role, reason=None):
        member.roles[:] = [r for r in member.roles if r.id != role.id]

    member.add_roles = add_roles
    member.remove_roles = remove_roles
    return member


def _held_ids(member):
    return sorted(r.id for r in member.roles)


class TestLevelRewardModeGrant(unittest.TestCase):
    def _setup(self, mode, profile_level=1, held_ids=(ROLE_A,), bot_top=99):
        role_a = _role(ROLE_A)
        role_b = _role(ROLE_B)
        unrelated = _role(ROLE_UNRELATED)
        cog = _make_cog([(1, ROLE_A), (2, ROLE_B)], mode, profile_level=profile_level)
        held = [{ROLE_A: role_a, ROLE_B: role_b, ROLE_UNRELATED: unrelated}[i] for i in held_ids]
        member = _member([role_a, role_b, unrelated], held, bot_top=bot_top)
        return cog, member, role_a, role_b, unrelated

    def test_stack_keeps_previous_reward_role(self):
        cog, member, *_ = self._setup("stack")
        asyncio.run(cog.add_xp(member, 10))
        self.assertEqual(_held_ids(member), [ROLE_A, ROLE_B])

    def test_sequential_removes_previous_reward_keeps_unrelated(self):
        cog, member, *_ = self._setup("sequential", held_ids=(ROLE_A, ROLE_UNRELATED))
        asyncio.run(cog.add_xp(member, 10))
        self.assertEqual(_held_ids(member), [ROLE_B, ROLE_UNRELATED])

    def test_sequential_first_level_just_grants(self):
        cog, member, *_ = self._setup(
            "sequential", profile_level=0, held_ids=(ROLE_UNRELATED,))
        asyncio.run(cog.add_xp(member, 10))
        self.assertEqual(_held_ids(member), [ROLE_A, ROLE_UNRELATED])

    def test_sequential_grant_failure_keeps_previous_and_does_not_crash(self):
        cog, member, role_a, role_b, _ = self._setup("sequential")
        sent = []

        async def _send(*args, **kwargs):
            sent.append((args, kwargs))

        async def _boom(role):
            raise discord.Forbidden(
                SimpleNamespace(status=403, reason="Forbidden"),
                "Missing Permissions",
            )

        member.add_roles = _boom
        channel = SimpleNamespace(send=_send)
        with self.assertLogs("Commands.leveling", level="WARNING"):
            asyncio.run(cog.add_xp(member, 10, fallback_channel=channel))
        # Grant-first ordering: the previous role survives a failed grant.
        self.assertEqual(_held_ids(member), [ROLE_A])

    def test_sequential_removal_skips_role_at_or_above_bot(self):
        cog, member, *_ = self._setup("sequential", bot_top=5)
        member.roles[0].position = 9  # ROLE_A now above the bot
        asyncio.run(cog.add_xp(member, 10))
        # ROLE_B granted; un-removable previous role kept, no crash.
        self.assertEqual(_held_ids(member), [ROLE_A, ROLE_B])

    def test_default_stack_when_db_has_no_mode_accessor(self):
        cog, member, *_ = self._setup("stack")
        cog.bot.db.get_level_reward_mode = None  # shadow accessor -> 'stack' fallback
        asyncio.run(cog.add_xp(member, 10))
        self.assertEqual(_held_ids(member), [ROLE_A, ROLE_B])


class TestRemoveOtherRewardRolesHelper(unittest.IsolatedAsyncioTestCase):
    async def test_skips_everyone_and_managed_and_current(self):
        cog = _make_cog([], "sequential")
        everyone = _role(GUILD_ID)
        managed = _role(ROLE_A, managed=True)
        current = _role(ROLE_B)
        member = _member([everyone, managed, current], [everyone, managed, current])
        removed = await cog._remove_other_level_reward_roles(
            member, {GUILD_ID, ROLE_A, ROLE_B}, ROLE_B)
        self.assertEqual(removed, [])
        self.assertEqual(_held_ids(member), [GUILD_ID, ROLE_A, ROLE_B])


if __name__ == "__main__":
    unittest.main()
