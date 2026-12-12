import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.owner as owner_module
from Commands.owner import Owner
from discord.ext import commands

USER_ID = 424242


def make_ctx(*, slash=True):
    interaction = None
    if slash:
        interaction = SimpleNamespace(
            response=SimpleNamespace(send_message=AsyncMock())
        )
    return SimpleNamespace(
        author=SimpleNamespace(id=USER_ID),
        interaction=interaction,
    )


class TestOwnerCogCheckLogException(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._orig_allowed = owner_module._ALLOWED_IDS
        self._orig_owner_id = os.environ.get("OWNER_ID")
        owner_module._ALLOWED_IDS = frozenset()
        os.environ["OWNER_ID"] = ""
        self.mock_log: MagicMock = MagicMock()
        self._orig_log = owner_module.log
        owner_module.log = self.mock_log  # type: ignore[assignment]

    def tearDown(self):
        owner_module._ALLOWED_IDS = self._orig_allowed
        if self._orig_owner_id is None:
            os.environ.pop("OWNER_ID", None)
        else:
            os.environ["OWNER_ID"] = self._orig_owner_id
        owner_module.log = self._orig_log

    def make_cog(self, is_owner):
        bot = SimpleNamespace(is_owner=is_owner)
        return Owner(bot)  # type: ignore[arg-type]

    async def test_is_owner_raise_slash_returns_false_and_logs(self):
        cog = self.make_cog(AsyncMock(side_effect=RuntimeError("boom")))
        result = await cog.cog_check(make_ctx(slash=True))
        self.assertFalse(result)
        self.mock_log.exception.assert_called_once()

    async def test_is_owner_raise_prefix_raises_notowner_and_logs(self):
        cog = self.make_cog(AsyncMock(side_effect=RuntimeError("boom")))
        with self.assertRaises(commands.NotOwner):
            await cog.cog_check(make_ctx(slash=False))
        self.mock_log.exception.assert_called_once()

    async def test_is_owner_true_returns_true_no_log(self):
        cog = self.make_cog(AsyncMock(return_value=True))
        result = await cog.cog_check(make_ctx(slash=True))
        self.assertTrue(result)
        self.mock_log.exception.assert_not_called()

    async def test_is_owner_false_slash_returns_false_no_log(self):
        cog = self.make_cog(AsyncMock(return_value=False))
        result = await cog.cog_check(make_ctx(slash=True))
        self.assertFalse(result)
        self.mock_log.exception.assert_not_called()


if __name__ == "__main__":
    unittest.main()
