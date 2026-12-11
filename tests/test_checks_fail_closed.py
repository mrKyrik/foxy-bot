import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import core.checks as checks
from core.checks import CommandDisabled, CommandNotAllowed, evaluate_kumiho_permissions

BOT_OWNER_ID = 999
GUILD_OWNER_ID = 555
ADMIN_ID = 111
USER_ID = 222


def make_ctx(user_id=USER_ID, *, is_admin=False, is_guild_owner=False, in_guild=True, fetchone=None):
    user = SimpleNamespace(
        id=user_id,
        guild_permissions=SimpleNamespace(administrator=is_admin),
        roles=[],
    )
    guild = None
    if in_guild:
        guild = SimpleNamespace(id=123, owner_id=GUILD_OWNER_ID if is_guild_owner else 424242)
    bot = SimpleNamespace(db=SimpleNamespace(fetchone=fetchone or AsyncMock(return_value=None)))
    return SimpleNamespace(author=user, guild=guild, bot=bot)


class TestChecksFailClosed(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._orig_owners = checks.OWNER_IDS_RAW
        checks.OWNER_IDS_RAW = str(BOT_OWNER_ID)

    def tearDown(self):
        checks.OWNER_IDS_RAW = self._orig_owners

    async def test_db_exception_rejects_non_owner_admin(self):
        ctx = make_ctx(is_admin=True, fetchone=AsyncMock(side_effect=RuntimeError("db down")))
        with self.assertRaises(CommandNotAllowed):
            await evaluate_kumiho_permissions(ctx, "some_cmd", "owner")

    async def test_db_exception_rejects_regular_user_public(self):
        ctx = make_ctx(fetchone=AsyncMock(side_effect=RuntimeError("db down")))
        with self.assertRaises(CommandNotAllowed):
            await evaluate_kumiho_permissions(ctx, "some_cmd", "public")

    async def test_is_enabled_zero_disables(self):
        ctx = make_ctx(fetchone=AsyncMock(return_value=(0, "[]")))
        with self.assertRaises(CommandDisabled):
            await evaluate_kumiho_permissions(ctx, "cmd", "public")

    async def test_is_enabled_false_disables(self):
        ctx = make_ctx(fetchone=AsyncMock(return_value=(False, "[]")))
        with self.assertRaises(CommandDisabled):
            await evaluate_kumiho_permissions(ctx, "cmd", "public")

    async def test_is_enabled_string_zero_disables(self):
        ctx = make_ctx(fetchone=AsyncMock(return_value=("0", "[]")))
        with self.assertRaises(CommandDisabled):
            await evaluate_kumiho_permissions(ctx, "cmd", "public")

    async def test_is_enabled_float_zero_disables(self):
        ctx = make_ctx(fetchone=AsyncMock(return_value=(0.0, "[]")))
        with self.assertRaises(CommandDisabled):
            await evaluate_kumiho_permissions(ctx, "cmd", "public")

    async def test_is_enabled_none_fails_closed(self):
        ctx = make_ctx(fetchone=AsyncMock(return_value=(None, "[]")))
        with self.assertRaises(CommandNotAllowed):
            await evaluate_kumiho_permissions(ctx, "cmd", "public")

    async def test_is_enabled_one_admin_allowed(self):
        ctx = make_ctx(is_admin=True, fetchone=AsyncMock(return_value=(1, "[]")))
        self.assertTrue(await evaluate_kumiho_permissions(ctx, "cmd", "owner"))

    async def test_bot_owner_bypasses_db_outage(self):
        ctx = make_ctx(user_id=BOT_OWNER_ID, fetchone=AsyncMock(side_effect=RuntimeError("db down")))
        self.assertTrue(await evaluate_kumiho_permissions(ctx, "cmd", "owner"))

    async def test_guild_owner_bypasses_db_outage(self):
        ctx = make_ctx(user_id=GUILD_OWNER_ID, is_guild_owner=True,
                       fetchone=AsyncMock(side_effect=RuntimeError("db down")))
        self.assertTrue(await evaluate_kumiho_permissions(ctx, "cmd", "owner"))

    async def test_dm_bot_owner_allowed_without_db(self):
        fetchone = AsyncMock(side_effect=AssertionError("DB must not be queried in DM"))
        ctx = make_ctx(user_id=BOT_OWNER_ID, in_guild=False, fetchone=fetchone)
        self.assertTrue(await evaluate_kumiho_permissions(ctx, "cmd", "owner"))
        fetchone.assert_not_called()

    async def test_dm_non_owner_rejected_for_owner_cmd(self):
        fetchone = AsyncMock(side_effect=AssertionError("DB must not be queried in DM"))
        ctx = make_ctx(user_id=USER_ID, in_guild=False, fetchone=fetchone)
        with self.assertRaises(CommandNotAllowed):
            await evaluate_kumiho_permissions(ctx, "cmd", "owner")

    async def test_dm_public_allowed(self):
        ctx = make_ctx(user_id=USER_ID, in_guild=False)
        self.assertTrue(await evaluate_kumiho_permissions(ctx, "cmd", "public"))


if __name__ == "__main__":
    unittest.main()
