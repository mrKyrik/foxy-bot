"""Bot-side web role-menu publish drain tests (flow12-rolemenuweb2).

The RoleMenus cog's 10-second drain loop reads
Data/role_menu_requests/req-*.json files (patched to a temp dir here)
and calls publish_role_menu with only the currently-eligible roles
when FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED is on: unknown guild/channel,
cross-guild channels, malformed and corrupt requests are dropped and
unlinked; gate off = no-op, queue untouched. Fake-cog pattern:
tests/test_giveaway_web_start_bot.py (__new__ bypass).
"""

import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.role_menus as rm  # noqa: E402

GUILD_ID = 111
OTHER_GUILD_ID = 222
CHANNEL_ID = 999
ROLE_ID = 41
MANAGED_ROLE_ID = 42
HIERARCHY_ROLE_ID = 43
MISSING_ROLE_ID = 44
REQUESTED_BY = 42


def run(coro):
    return asyncio.run(coro)


def make_role(rid, name=None, position=1, managed=False):
    return SimpleNamespace(
        id=rid, name=name or f"role-{rid}", position=position,
        managed=managed,
        permissions=SimpleNamespace(administrator=False),
        is_default=lambda: False,
    )


class FakeChannel:
    def __init__(self, cid=CHANNEL_ID, guild=None):
        self.id = cid
        self.guild = guild

    async def send(self, *a, **kw):
        raise AssertionError("send must not be called; publish is mocked")


class FakeGuild:
    def __init__(self, gid=GUILD_ID):
        self.id = gid
        self.me = SimpleNamespace(top_role=SimpleNamespace(position=10))
        self.channel = FakeChannel(guild=self)
        self.roles = {
            ROLE_ID: make_role(ROLE_ID),
            MANAGED_ROLE_ID: make_role(MANAGED_ROLE_ID, managed=True),
            HIERARCHY_ROLE_ID: make_role(HIERARCHY_ROLE_ID, position=10),
        }

    def get_channel(self, cid):
        return self.channel if cid == CHANNEL_ID else None

    def get_role(self, rid):
        return self.roles.get(rid)

    def get_member(self, uid):
        return SimpleNamespace(id=uid, locale=None) if uid == REQUESTED_BY else None


class Base(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_dir = rm.REQUESTS_DIR
        rm.REQUESTS_DIR = Path(self._tmpdir.name) / "role_menu_requests"
        self.guild = FakeGuild()
        self.other_guild = FakeGuild(OTHER_GUILD_ID)
        self.publish_mock = mock.AsyncMock(return_value=("menu1", object()))

        async def wait_until_ready():
            return None

        async def fetch_channel(cid):
            # Channel exists, but belongs to another guild.
            return FakeChannel(cid, guild=self.other_guild)

        self.bot = SimpleNamespace(
            db=None,
            get_guild=lambda gid: self.guild if gid == self.guild.id else None,
            fetch_channel=fetch_channel,
            wait_until_ready=wait_until_ready,
        )
        self.cog = rm.RoleMenus.__new__(rm.RoleMenus)
        self.cog.bot = self.bot

    def tearDown(self):
        rm.REQUESTS_DIR = self._orig_dir
        self._tmpdir.cleanup()

    def _queue(self, requests, raw_names=None):
        rm.REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
        for i, req in enumerate(requests):
            name = (raw_names or {}).get(i, f"req-{i:013d}-seed{i}.json")
            path = rm.REQUESTS_DIR / name
            if isinstance(req, str):
                path.write_text(req, encoding="utf-8")
            else:
                path.write_text(json.dumps(req), encoding="utf-8")

    def _request(self, **over):
        req = {
            "guild_id": str(GUILD_ID), "channel_id": str(CHANNEL_ID),
            "role_ids": [str(ROLE_ID)], "mode": "select",
            "action": "publish", "requested_by": str(REQUESTED_BY),
            "requested_at": 123.0,
        }
        req.update(over)
        return req

    def _read_requests(self):
        if not rm.REQUESTS_DIR.is_dir():
            return []
        return sorted(p.name for p in rm.REQUESTS_DIR.glob("req-*.json"))

    def _drain(self):
        async def _run():
            with mock.patch.object(rm, "publish_role_menu", self.publish_mock):
                return await self.cog._drain_role_menu_web_publish_requests()

        return run(_run())

    def _env_on(self):
        return mock.patch.dict(
            os.environ, {"FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED": "1"}, clear=False)

    def _env_off(self):
        return mock.patch.dict(os.environ, {}, clear=True)


class TestWebPublishDrain(Base):
    def test_gate_on_publishes_with_eligible_roles_only_and_clears(self):
        self._queue([self._request(
            role_ids=[str(ROLE_ID), str(MANAGED_ROLE_ID),
                      str(HIERARCHY_ROLE_ID), str(MISSING_ROLE_ID)])])
        with self._env_on():
            published = self._drain()
        self.assertEqual(len(published), 1)
        self.assertEqual(self.publish_mock.await_count, 1)
        args, kwargs = self.publish_mock.await_args
        self.assertIs(args[0], self.bot)
        self.assertIs(args[1], self.guild)
        self.assertIs(args[2], self.guild.channel)
        self.assertEqual([r.id for r in args[3]], [ROLE_ID])
        self.assertEqual(kwargs["mode"], "select")
        self.assertEqual(kwargs["created_by"], REQUESTED_BY)
        self.assertEqual(kwargs["loc"], "en")
        self.assertEqual(self._read_requests(), [])

    def test_loop_tick_drains(self):
        self._queue([self._request()])

        async def _run():
            with mock.patch.object(rm, "publish_role_menu", self.publish_mock):
                await self.cog.drain_role_menu_publish_requests.coro(self.cog)

        with self._env_on():
            run(_run())
        self.assertEqual(self.publish_mock.await_count, 1)
        self.assertEqual(self._read_requests(), [])

    def test_gate_off_is_noop_and_queue_untouched(self):
        self._queue([self._request()])
        with self._env_off():
            published = self._drain()
        self.assertEqual(published, [])
        self.publish_mock.assert_not_awaited()
        self.assertEqual(len(self._read_requests()), 1)

    def test_unknown_guild_dropped_and_cleared(self):
        self._queue([self._request(guild_id=str(OTHER_GUILD_ID))])
        with self._env_on():
            self._drain()
        self.publish_mock.assert_not_awaited()
        self.assertEqual(self._read_requests(), [])

    def test_unknown_channel_dropped_and_cleared(self):
        # fetch_channel returns a channel from another guild: the
        # cross-guild guard must drop it, never publish into it.
        self._queue([self._request(channel_id="424242")])
        with self._env_on():
            self._drain()
        self.publish_mock.assert_not_awaited()
        self.assertEqual(self._read_requests(), [])

    def test_corrupt_file_dropped_and_cleared(self):
        self._queue(["{not json"])
        with self._env_on():
            self._drain()
        self.publish_mock.assert_not_awaited()
        self.assertEqual(self._read_requests(), [])

    def test_no_eligible_roles_dropped(self):
        self._queue([self._request(role_ids=[str(MANAGED_ROLE_ID)])])
        with self._env_on():
            self._drain()
        self.publish_mock.assert_not_awaited()
        self.assertEqual(self._read_requests(), [])

    def test_buttons_over_five_eligible_dropped(self):
        role_ids = []
        for i in range(6):
            rid = 100 + i
            self.guild.roles[rid] = make_role(rid)
            role_ids.append(str(rid))
        self._queue([self._request(mode="buttons", role_ids=role_ids)])
        with self._env_on():
            self._drain()
        self.publish_mock.assert_not_awaited()
        self.assertEqual(self._read_requests(), [])

    def test_malformed_requests_dropped_without_publishing(self):
        bad_requests = [
            self._request(mode="radio"),
            self._request(channel_id="abc"),
            self._request(role_ids=[]),
            self._request(role_ids=[str(i) for i in range(26)]),
            self._request(role_ids=["abc"]),
            self._request(role_ids=[str(GUILD_ID)]),
        ]
        for bad in bad_requests:
            self._queue([bad])
            with self._env_on():
                self._drain()
            self.publish_mock.assert_not_awaited()
            self.assertEqual(self._read_requests(), [], bad)


if __name__ == "__main__":
    unittest.main(verbosity=2)
