"""Bot-side web role-menu edit drain tests (flow13-rolemenuedit).

The RoleMenus cog's 10-second drain also handles action=edit queue
records: it resolves the stored menu by menu_id+guild_id, fetches the
panel message from the stored channel/message ids, rebuilds
embed+view with the new roles/mode, edits the message, then calls
db.update_role_menu. Wrong-guild menus and deleted messages are
logged, dropped and cleared with the stored row untouched. Fake-cog
pattern: tests/test_role_menu_web_publish_bot.py.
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
MESSAGE_ID = 777
MENU_ID = "menu1"
ROLE_ID = 41
ROLE2_ID = 45
REQUESTED_BY = 42


def run(coro):
    return asyncio.run(coro)


def make_role(rid, name=None, position=1):
    return SimpleNamespace(
        id=rid, name=name or f"role-{rid}", position=position,
        managed=False,
        permissions=SimpleNamespace(administrator=False),
        is_default=lambda: False,
    )


class FakeMessage:
    def __init__(self, mid=MESSAGE_ID):
        self.id = mid
        self.edit = mock.AsyncMock(return_value=None)


class FakeChannel:
    def __init__(self, cid=CHANNEL_ID, guild=None, message=None, deleted=False):
        self.id = cid
        self.guild = guild
        self._message = message
        self._deleted = deleted

    async def fetch_message(self, mid):
        if self._deleted:
            raise RuntimeError("Unknown Message")
        assert mid == MESSAGE_ID
        return self._message


class FakeGuild:
    def __init__(self, gid=GUILD_ID, channel=None):
        self.id = gid
        self.me = SimpleNamespace(top_role=SimpleNamespace(position=10))
        self.channel = channel if channel is not None else FakeChannel(guild=self, message=FakeMessage())
        if self.channel.guild is None:
            self.channel.guild = self
        self.roles = {ROLE_ID: make_role(ROLE_ID), ROLE2_ID: make_role(ROLE2_ID)}

    def get_channel(self, cid):
        return self.channel if cid == CHANNEL_ID else None

    def get_role(self, rid):
        return self.roles.get(rid)

    def get_member(self, uid):
        return SimpleNamespace(id=uid, locale=None) if uid == REQUESTED_BY else None


class FakeDB:
    def __init__(self, menus):
        # menus: {(menu_id, guild_id_str): dict}
        self.menus = {k: dict(v) for k, v in menus.items()}
        self.update_calls = []

    async def get_role_menu(self, menu_id, guild_id):
        row = self.menus.get((str(menu_id), str(guild_id)))
        return dict(row) if row is not None else None

    async def update_role_menu(self, menu_id, guild_id, role_ids, menu_mode):
        self.update_calls.append((str(menu_id), str(guild_id), list(role_ids), str(menu_mode)))
        row = self.menus.get((str(menu_id), str(guild_id)))
        if row is None:
            return False
        row["role_ids"] = [str(r) for r in role_ids]
        row["mode"] = str(menu_mode)
        row["menu_mode"] = str(menu_mode)
        return True


def stored_menu(guild_id=GUILD_ID, mode="select", role_ids=(str(ROLE_ID),)):
    return {
        "menu_id": MENU_ID, "guild_id": str(guild_id),
        "channel_id": str(CHANNEL_ID), "message_id": str(MESSAGE_ID),
        "mode": mode, "menu_mode": mode, "role_ids": list(role_ids),
    }


class Base(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_dir = rm.REQUESTS_DIR
        rm.REQUESTS_DIR = Path(self._tmpdir.name) / "role_menu_requests"
        self.guild = FakeGuild()
        self.db = FakeDB({(MENU_ID, str(GUILD_ID)): stored_menu()})
        self.publish_mock = mock.AsyncMock(return_value=("x", object()))

        async def wait_until_ready():
            return None

        self.bot = SimpleNamespace(
            db=self.db,
            get_guild=lambda gid: self.guild if gid == self.guild.id else None,
            wait_until_ready=wait_until_ready,
        )
        self.cog = rm.RoleMenus.__new__(rm.RoleMenus)
        self.cog.bot = self.bot

    def tearDown(self):
        rm.REQUESTS_DIR = self._orig_dir
        self._tmpdir.cleanup()

    def _queue(self, req):
        rm.REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
        path = rm.REQUESTS_DIR / "req-0000000000001-seed0.json"
        path.write_text(json.dumps(req), encoding="utf-8")

    def _request(self, **over):
        req = {
            "guild_id": str(GUILD_ID), "menu_id": MENU_ID,
            "role_ids": [str(ROLE_ID)], "mode": "buttons",
            "action": "edit", "requested_by": str(REQUESTED_BY),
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
        return mock.patch.dict(os.environ, {"FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED": "1"}, clear=False)

    def _env_off(self):
        return mock.patch.dict(os.environ, {}, clear=True)


class TestWebEditDrain(Base):
    def test_gate_on_edits_message_and_updates_row_and_clears(self):
        self._queue(self._request(role_ids=[str(ROLE2_ID)]))
        with self._env_on():
            handled = self._drain()
        self.assertEqual(len(handled), 1)
        self.publish_mock.assert_not_awaited()
        message = self.guild.channel._message
        message.edit.assert_awaited_once()
        _args, kwargs = message.edit.await_args
        self.assertIsNotNone(kwargs["embed"])
        children = list(kwargs["view"].children)
        self.assertEqual(len(children), 1)
        self.assertEqual(children[0].custom_id, f"role_btn_{MENU_ID}_{ROLE2_ID}")
        self.assertEqual(self.db.update_calls, [(MENU_ID, str(GUILD_ID), [ROLE2_ID], "buttons")])
        row = self.db.menus[(MENU_ID, str(GUILD_ID))]
        self.assertEqual(row["role_ids"], [str(ROLE2_ID)])
        self.assertEqual(row["menu_mode"], "buttons")
        # Channel/message identity never changes.
        self.assertEqual(row["channel_id"], str(CHANNEL_ID))
        self.assertEqual(row["message_id"], str(MESSAGE_ID))
        self.assertEqual(self._read_requests(), [])

    def test_wrong_guild_menu_dropped_row_untouched(self):
        other = stored_menu(guild_id=OTHER_GUILD_ID)
        self.db.menus = {(MENU_ID, str(OTHER_GUILD_ID)): dict(other)}
        self._queue(self._request())
        with self._env_on():
            handled = self._drain()
        self.assertEqual(handled, [])
        self.guild.channel._message.edit.assert_not_awaited()
        self.assertEqual(self.db.update_calls, [])
        self.assertEqual(self.db.menus[(MENU_ID, str(OTHER_GUILD_ID))], other)
        self.assertEqual(self._read_requests(), [])

    def test_deleted_message_dropped_row_untouched_and_cleared(self):
        self.guild.channel = FakeChannel(guild=self.guild, message=None, deleted=True)
        self._queue(self._request())
        with self._env_on():
            handled = self._drain()
        self.assertEqual(handled, [])
        self.assertEqual(self.db.update_calls, [])
        row = self.db.menus[(MENU_ID, str(GUILD_ID))]
        self.assertEqual(row["role_ids"], [str(ROLE_ID)])
        self.assertEqual(row["menu_mode"], "select")
        self.assertEqual(self._read_requests(), [])

    def test_gate_off_is_noop_and_queue_untouched(self):
        self._queue(self._request())
        with self._env_off():
            handled = self._drain()
        self.assertEqual(handled, [])
        self.guild.channel._message.edit.assert_not_awaited()
        self.assertEqual(self.db.update_calls, [])
        self.assertEqual(len(self._read_requests()), 1)

    def test_malformed_edit_dropped_without_touching_row(self):
        for bad in (
            self._request(menu_id="bad id!"),
            self._request(menu_id=""),
            self._request(mode="radio"),
            self._request(role_ids=[]),
            self._request(role_ids=[str(GUILD_ID)]),
        ):
            self._queue(bad)
            with self._env_on():
                self._drain()
            self.assertEqual(self._read_requests(), [], bad)
            self.guild.channel._message.edit.assert_not_awaited()
            self.assertEqual(self.db.update_calls, [], bad)


if __name__ == "__main__":
    unittest.main(verbosity=2)
