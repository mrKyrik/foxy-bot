"""Role hierarchy check tests (t_1f4f7875, F3-R3/E3-3).

A role the bot cannot grant (above/equal to the bot's top role) must be
rejected WITHOUT being saved on both registration paths (command
`level_reward_add`, modal `RankRewardModal`); at grant time an `add_roles`
error must not stay only in the log — the user must see a visible notification.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
if TESTS_DIR not in sys.path:
    sys.path.insert(0, TESTS_DIR)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

from Commands.leveling import Leveling, _role_above_bot  # noqa: E402

GUILD_ID = 111
ROLE_ID = 777


class _StubDB:
    def __init__(self):
        self.executed = []

    async def execute(self, *args, **kwargs):
        self.executed.append(args)

    async def fetchall(self, *args, **kwargs):
        return []

    async def fetchone(self, *args, **kwargs):
        return {"xp": 150, "level": 0}


def _make_cog():
    bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
    bot.db = _StubDB()
    cog = Leveling(bot)
    cog.level_rewards = {str(GUILD_ID): {1: ROLE_ID}}
    return cog


def _role(position, role_id=ROLE_ID):
    return SimpleNamespace(id=role_id, position=position, mention=f"<@&{role_id}>")


def _guild(bot_top_position, role):
    return SimpleNamespace(
        id=GUILD_ID,
        me=SimpleNamespace(top_role=SimpleNamespace(position=bot_top_position)),
        get_role=lambda rid: role if rid == role.id else None,
        roles=[role],
        get_channel=lambda cid: None,
    )


class TestRoleAboveBotHelper(unittest.TestCase):
    def test_above_and_equal_blocked_below_allowed(self):
        guild = _guild(5, _role(9))
        self.assertTrue(_role_above_bot(guild, _role(9)))
        self.assertTrue(_role_above_bot(guild, _role(5)))  # same position: bot cannot grant it
        self.assertFalse(_role_above_bot(guild, _role(4)))

    def test_unknown_hierarchy_does_not_block(self):
        self.assertFalse(_role_above_bot(SimpleNamespace(id=1), _role(9)))
        self.assertFalse(_role_above_bot(_guild(5, _role(9)), SimpleNamespace(id=1)))
        no_top = SimpleNamespace(me=SimpleNamespace())
        self.assertFalse(_role_above_bot(no_top, _role(9)))


class TestCommandPath(unittest.IsolatedAsyncioTestCase):
    async def _run_add(self, cog, ctx, role):
        await cog.level_reward_add.callback(cog, ctx, 5, role)

    def _ctx(self, cog, guild):
        sent = []

        async def _send(**kwargs):
            sent.append(kwargs)

        ctx = SimpleNamespace(
            guild=guild,
            author=SimpleNamespace(id=555),
            defer=AsyncMock(),
            send=_send,
        )
        return ctx, sent

    async def test_role_above_bot_rejected_before_save(self):
        cog = _make_cog()
        role = _role(9)
        ctx, sent = self._ctx(cog, _guild(5, role))
        with self.assertLogs("Commands.leveling", level="WARNING"):
            await self._run_add(cog, ctx, role)
        self.assertFalse(
            any("level_rewards" in str(a[0]) for a in cog.bot.db.executed),
            "a role the bot cannot grant must not be saved",
        )
        self.assertEqual(len(sent), 1)
        embed = sent[0]["embed"]
        text = f"{embed.title} {embed.description}"
        self.assertIn("Botun Üstünde", text)  # Turkish default: above_bot_title

    async def test_role_equal_to_bot_top_rejected_before_save(self):
        cog = _make_cog()
        role = _role(5)
        ctx, _sent = self._ctx(cog, _guild(5, role))
        with self.assertLogs("Commands.leveling", level="WARNING"):
            await self._run_add(cog, ctx, role)
        self.assertFalse(any("level_rewards" in str(a[0]) for a in cog.bot.db.executed))

    async def test_role_below_bot_saved(self):
        cog = _make_cog()
        role = _role(4)
        ctx, sent = self._ctx(cog, _guild(5, role))
        await self._run_add(cog, ctx, role)
        self.assertTrue(any("level_rewards" in str(a[0]) for a in cog.bot.db.executed))
        self.assertIn("Tanımlandı", sent[0]["embed"].title)


class TestModalPath(unittest.IsolatedAsyncioTestCase):
    def _interaction(self, cog, guild):
        return SimpleNamespace(
            user=SimpleNamespace(
                id=555,
                guild_permissions=SimpleNamespace(administrator=True),
            ),
            guild=guild,
            client=SimpleNamespace(db=cog.bot.db),
            response=SimpleNamespace(
                send_message=AsyncMock(), defer=AsyncMock()
            ),
            followup=SimpleNamespace(send=AsyncMock()),
        )

    async def test_role_above_bot_rejected_before_confirm(self):
        cog = _make_cog()
        cog.bot.db.execute = AsyncMock()
        role = _role(9)
        guild = _guild(5, role)
        modal = LevelingModal(cog)
        ix = self._interaction(cog, guild)
        with self.assertLogs("Commands.leveling", level="WARNING"):
            await modal.on_submit(ix)
        cog.bot.db.execute.assert_not_awaited()
        ix.followup.send.assert_not_awaited()  # confirmation embed was not opened
        ix.response.send_message.assert_awaited_once()
        _args, kwargs = ix.response.send_message.call_args
        msg = kwargs.get("content") or ix.response.send_message.call_args[0][0]
        self.assertIn(role.mention, msg)
        self.assertIn("kaydedilmedi", msg)  # Turkish: reward_role_above_bot_msg

    async def test_role_below_bot_reaches_confirm(self):
        cog = _make_cog()
        cog.bot.db.execute = AsyncMock()
        role = _role(4)
        guild = _guild(5, role)
        modal = LevelingModal(cog)
        ix = self._interaction(cog, guild)
        await modal.on_submit(ix)
        cog.bot.db.execute.assert_not_awaited()  # still at the confirmation step
        _args, kwargs = ix.followup.send.call_args
        self.assertIsInstance(kwargs["view"], RankConfirmView)


def LevelingModal(cog):
    from Commands.leveling import RankRewardModal
    modal = RankRewardModal(cog)
    modal.level_input = SimpleNamespace(value="5")
    modal.role_input = SimpleNamespace(value=str(ROLE_ID))
    return modal


from Commands.leveling import RankConfirmView  # noqa: E402


class TestGrantFailureVisible(unittest.TestCase):
    def test_add_roles_failure_notifies_channel_and_logs(self):
        cog = _make_cog()
        sent = []

        async def _boom(role, reason=None):
            raise discord.Forbidden(
                SimpleNamespace(status=403, reason="Forbidden"),
                "Missing Permissions",
            )

        async def _send(*args, **kwargs):
            sent.append((args, kwargs))

        role = SimpleNamespace(id=ROLE_ID, mention=f"<@&{ROLE_ID}>")
        guild = _guild(1, role)
        guild.get_role = lambda rid: role if rid == ROLE_ID else None
        member = SimpleNamespace(
            id=999,
            mention="<@999>",
            roles=[],
            guild=guild,
            add_roles=_boom,
        )
        channel = SimpleNamespace(send=_send)
        with self.assertLogs("Commands.leveling", level="WARNING") as cm:
            asyncio.run(cog.add_xp(member, 10, fallback_channel=channel))
        joined = "\n".join(cm.output)
        self.assertIn(str(ROLE_ID), joined)  # existing log.warning preserved
        contents = [
            (a[0] if a else k.get("content", ""))
            for a, k in sent
        ]
        self.assertTrue(
            any("seviye ödülü rolünü" in str(c) and "<@999>" in str(c) for c in contents),
            f"expected a visible grant-failed notification, sent={contents!r}",
        )


if __name__ == "__main__":
    unittest.main()
