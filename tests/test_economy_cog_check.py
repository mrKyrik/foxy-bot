"""FIX-EMU-A2: Economy cog_check is side-effect-free.

Pins: DM branch and ban branch raise keyed CommandNotAllowed and send
nothing (respond/ctx.send never called), so help `filter_commands`
(can_run swallows CheckFailure -> False) cannot spam one embed per
economy command. A clean guild user still passes (True).
"""
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from core.checks import CommandNotAllowed
from Commands.economy import Economy


def _cog(db_row=None):
    cog = Economy.__new__(Economy)
    calls = []

    async def fetchone(sql, *args):
        calls.append((sql, args))
        return db_row

    cog.bot = SimpleNamespace(db=SimpleNamespace(fetchone=fetchone))
    cog._db_calls = calls
    return cog


def _ctx(guild=True):
    send = AsyncMock(side_effect=AssertionError("cog_check must not send"))
    ctx = SimpleNamespace(
        guild=SimpleNamespace(id=999) if guild else None,
        author=SimpleNamespace(id=111),
        send=send,
    )
    return ctx, send


class TestEconomyCogCheck(unittest.TestCase):
    def test_dm_raises_keyed_guild_required_without_sending(self):
        cog = _cog()
        ctx, send = _ctx(guild=False)
        with self.assertRaises(CommandNotAllowed) as cm:
            asyncio.run(cog.cog_check(ctx))
        self.assertEqual(cm.exception.key, "economy.cog_guild_required_body")
        send.assert_not_called()
        # DM short-circuits before the ban lookup.
        self.assertEqual(cog._db_calls, [])

    def test_banned_raises_keyed_banned_without_sending(self):
        cog = _cog(db_row=(1,))
        ctx, send = _ctx(guild=True)
        with self.assertRaises(CommandNotAllowed) as cm:
            asyncio.run(cog.cog_check(ctx))
        self.assertEqual(cm.exception.key, "economy.cog_banned_body")
        send.assert_not_called()

    def test_clean_guild_user_passes(self):
        cog = _cog(db_row=None)
        ctx, send = _ctx(guild=True)
        self.assertTrue(asyncio.run(cog.cog_check(ctx)))
        send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
