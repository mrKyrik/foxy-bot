"""P1-1: main.py on_ready re-run guard test (mock smoke).

discord.py 2.x fires on_ready on every READY/reconnect. The first call must
do the full synchronization (cache sync + presence + owner DM + command
registry); later calls must return early without producing DB writes / DMs /
sync tasks. No real Discord/DB connection: all network/DB calls on the bot
are mocked.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# main.py requires TOKEN at import time and reads OWNER_IDS_RAW from env.
os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ["OWNER_ID"] = "123456789"

import main  # noqa: E402


class _FakeLoop:
    """Client.loop property is unreachable on a bot with no connection; fake
    loop delegating to the real running loop (actually runs the bg_sync_cache task)."""

    def create_task(self, coro):
        return asyncio.get_running_loop().create_task(coro)


def _fake_guild():
    role = SimpleNamespace(id=111, name="role-a")
    channel = SimpleNamespace(id=222, name="chan-a")
    member = SimpleNamespace(
        id=333, name="member-a",
        display_avatar=SimpleNamespace(url="http://x/a.png"),
    )
    return SimpleNamespace(id=999, roles=[role], channels=[channel], members=[member])


def _fake_cmd():
    return SimpleNamespace(
        hidden=False,
        cog=SimpleNamespace(category="Test"),
        short_doc="doc",
        qualified_name="ping",
        callback=lambda: None,
    )


class TestOnReadyGuard(unittest.TestCase):
    def setUp(self):
        self.bot = main.bot
        self._saved = {
            "guilds": getattr(self.bot, "guilds", None),
            "user": getattr(self.bot, "user", None),
            "db": getattr(self.bot, "db", None),
            "change_presence": self.bot.change_presence,
            "fetch_user": self.bot.fetch_user,
            "walk_commands": self.bot.walk_commands,
            "_ready_done": getattr(self.bot, "_ready_done", None),
        }
        self.owner_user = MagicMock()
        self.owner_user.send = AsyncMock()
        db = MagicMock()
        db.execute = AsyncMock()
        db.update_role_cache = AsyncMock()
        db.bulk_sync_channel_cache = AsyncMock()
        db.update_user_cache = AsyncMock()
        self.bot.db = db
        # guilds/user are setter-less properties in discord.py -> patch at class level
        self._patchers = [
            patch.object(main.KumihoBot, "guilds",
                         new_callable=PropertyMock, return_value=[_fake_guild()]),
            patch.object(main.KumihoBot, "user",
                         new_callable=PropertyMock,
                         return_value=SimpleNamespace(name="Kumiho")),
        ]
        for p in self._patchers:
            p.start()
        self.bot._ready_done = False
        # UX-I: OWNER_IDS_RAW is fixed at import time; if another test
        # imported main first, OWNER_ID in env may have stayed empty, do not
        # create an ordering dependency (send was called 0 times in full-suite runs).
        self._saved_owner_ids_raw = main.OWNER_IDS_RAW
        main.OWNER_IDS_RAW = "123456789"
        # in discord.py 2.7 Client.loop is special via __getattr__; set instance attrs
        self.bot.loop = _FakeLoop()
        self.bot.change_presence = AsyncMock()
        self.bot.fetch_user = AsyncMock(return_value=self.owner_user)
        self.bot.walk_commands = lambda: iter([_fake_cmd()])

    def tearDown(self):
        main.OWNER_IDS_RAW = self._saved_owner_ids_raw
        for p in getattr(self, "_patchers", []):
            p.stop()
        if "loop" in vars(self.bot):
            del self.bot.loop
        self.bot.change_presence = self._saved["change_presence"]
        self.bot.fetch_user = self._saved["fetch_user"]
        self.bot.walk_commands = self._saved["walk_commands"]
        if self._saved["_ready_done"] is None:
            if hasattr(self.bot, "_ready_done"):
                del self.bot._ready_done
        else:
            self.bot._ready_done = self._saved["_ready_done"]
        if self._saved["db"] is None:
            if hasattr(self.bot, "db"):
                del self.bot.db
        else:
            self.bot.db = self._saved["db"]

    def test_first_ready_runs_full_sync_and_second_is_guarded(self):
        async def _run():
            await main.on_ready()
            # wait for the background bg_sync_cache task to finish
            await asyncio.sleep(0.1)

            # first READY: full behavior
            self.assertTrue(getattr(self.bot, "_ready_done", False))
            self.bot.db.execute.assert_awaited()  # registry CREATE/DELETE/INSERT
            self.assertGreater(self.bot.db.execute.await_count, 0)
            self.bot.db.bulk_sync_channel_cache.assert_awaited()
            self.bot.db.update_role_cache.assert_awaited()
            self.bot.db.update_user_cache.assert_awaited()
            self.bot.change_presence.assert_awaited_once()
            self.owner_user.send.assert_awaited_once()

            exec_count = self.bot.db.execute.await_count
            bulk_count = self.bot.db.bulk_sync_channel_cache.await_count
            presence_count = self.bot.change_presence.await_count

            # second READY (reconnect): no heavy work may repeat
            await main.on_ready()
            await asyncio.sleep(0.05)

            self.assertEqual(self.bot.db.execute.await_count, exec_count)
            self.assertEqual(
                self.bot.db.bulk_sync_channel_cache.await_count, bulk_count
            )
            self.assertEqual(self.bot.change_presence.await_count, presence_count)
            self.owner_user.send.assert_awaited_once()  # DM is one-time-only
            self.bot.fetch_user.assert_awaited_once()

        asyncio.run(_run())


if __name__ == "__main__":
    unittest.main()
