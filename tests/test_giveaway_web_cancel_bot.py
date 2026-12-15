"""Bot-side web giveaway-cancel drain tests (flow12-givecancel).

The cog's check_active_giveaways tick drains the per-request
files under Data/giveaway_requests/ (plus any legacy whole-file
Data/giveaway_requests.json entries) through the existing
_end_giveaway path when FLOW_GIVEAWAY_WEB_CANCEL_ENABLED is on:
matching active giveaway ends (draw/edit/history via the real
_end_giveaway against fakes), unknown/other-guild requests are
ignored and dropped, and with the gate off the tick is a no-op
that leaves the queue intact.
Fake-cog pattern: tests/test_giveaway_edit.py (__new__ bypass).
"""

import asyncio
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.giveaways as gw  # noqa: E402

GUILD_ID = 111
OTHER_GUILD_ID = 222
MESSAGE_ID = 555


def run(coro):
    return asyncio.run(coro)


class FakeMsg:
    def __init__(self, mid=MESSAGE_ID):
        self.id = mid
        self.reactions = []  # no entrants -> _end_giveaway no-entry path
        self.edited = []

    async def edit(self, **kw):
        self.edited.append(kw)
        return self


class FakeChannel:
    def __init__(self, cid=999):
        self.id = cid
        self.sent = []
        self.msg = FakeMsg()

    async def send(self, *a, **kw):
        self.sent.append(kw)
        return SimpleNamespace(id=31337)

    async def fetch_message(self, mid):
        self.msg.id = mid
        return self.msg


class FakeGuild:
    def __init__(self, gid=GUILD_ID):
        self.id = gid
        self.channels = {999: FakeChannel()}

    def get_channel(self, cid):
        return self.channels.get(cid)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_db = gw.DB_FILE
        self._orig_req = gw.REQUESTS_FILE
        self._orig_req_dir = gw.REQUESTS_DIR
        gw.DB_FILE = Path(self._tmpdir.name) / "giveaways.json"
        gw.REQUESTS_FILE = Path(self._tmpdir.name) / "giveaway_requests.json"
        gw.REQUESTS_DIR = Path(self._tmpdir.name) / "giveaway_requests"
        self.guild = FakeGuild()
        self.channel = self.guild.channels[999]

        async def wait_until_ready():
            return None

        self.bot = SimpleNamespace(
            user=None, db=None,
            get_guild=lambda gid: self.guild if gid == self.guild.id else None,
            wait_until_ready=wait_until_ready,
        )
        self.cog = gw.Giveaways.__new__(gw.Giveaways)
        self.cog.bot = self.bot

    def tearDown(self):
        gw.DB_FILE = self._orig_db
        gw.REQUESTS_FILE = self._orig_req
        gw.REQUESTS_DIR = self._orig_req_dir
        self._tmpdir.cleanup()

    def _seed_active(self, *, end_time=None, message_id=MESSAGE_ID,
                       guild_id=GUILD_ID):
        rec = {
            "guild_id": guild_id, "channel_id": 999,
            "message_id": message_id,
            "end_time": time.time() + 3600 if end_time is None else end_time,
            "prize": "Nitro", "winners_count": 1,
            "created_at": time.time(), "duration_secs": 3600,
        }
        gw.DB_FILE.write_text(
            json.dumps({"active": [rec], "history": []}), encoding="utf-8")
        return rec

    def _queue(self, requests):
        # Per-request files, as the API writes them (deterministic
        # names so sorted-glob order matches insertion order).
        gw.REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
        for i, req in enumerate(requests):
            path = gw.REQUESTS_DIR / f"req-{i:013d}-seed{i}.json"
            path.write_text(json.dumps(req), encoding="utf-8")

    def _queue_legacy(self, requests):
        gw.REQUESTS_FILE.write_text(
            json.dumps({"requests": requests}), encoding="utf-8")

    def _request(self, *, guild_id=GUILD_ID, message_id=MESSAGE_ID):
        return {
            "guild_id": str(guild_id), "message_id": str(message_id),
            "action": "cancel", "requested_by": "42",
            "requested_at": 123.0,
        }

    def _read_db(self):
        return json.loads(gw.DB_FILE.read_text(encoding="utf-8"))

    def _read_requests(self):
        return [
            req for req in gw._load_web_cancel_requests()
            if isinstance(req, dict)
        ]

    def _tick(self):
        async def _run_loop():
            await self.cog.check_active_giveaways.coro(self.cog)

        run(_run_loop())

    def _env(self, enabled):
        return mock.patch.dict(
            os.environ,
            {"FLOW_GIVEAWAY_WEB_CANCEL_ENABLED": "1"} if enabled else {},
            clear=False,
        )


class TestWebCancelDrain(Base):
    def test_gate_on_drain_ends_matching_giveaway_and_clears_queue(self):
        self._seed_active()
        self._queue([self._request()])
        with self._env(True):
            self._tick()
        data = self._read_db()
        self.assertEqual(data["active"], [])
        self.assertEqual(len(data["history"]), 1)
        self.assertEqual(data["history"][0]["message_id"], MESSAGE_ID)
        self.assertEqual(len(self.channel.msg.edited), 1)  # real _end ran
        self.assertEqual(self._read_requests(), [])

    def test_gate_off_is_noop_and_queue_untouched(self):
        self._seed_active()
        queued = [self._request()]
        self._queue(queued)
        with mock.patch.dict(os.environ, {}, clear=True):
            self._tick()
        data = self._read_db()
        self.assertEqual(len(data["active"]), 1)
        self.assertEqual(data["history"], [])
        self.assertEqual(len(self.channel.msg.edited), 0)
        self.assertEqual(self._read_requests(), queued)

    def test_unknown_message_id_ignored_and_dropped(self):
        self._seed_active()
        self._queue([self._request(message_id=999999)])
        with self._env(True):
            self._tick()
        data = self._read_db()
        self.assertEqual(len(data["active"]), 1)
        self.assertEqual(data["history"], [])
        self.assertEqual(self._read_requests(), [])

    def test_other_guild_request_ignored_and_dropped(self):
        self._seed_active()
        self._queue([self._request(guild_id=OTHER_GUILD_ID)])
        with self._env(True):
            self._tick()
        data = self._read_db()
        self.assertEqual(len(data["active"]), 1)
        self.assertEqual(data["history"], [])
        self.assertEqual(self._read_requests(), [])

    def test_request_with_no_active_giveaways_drained_without_error(self):
        gw.DB_FILE.write_text(
            json.dumps({"active": [], "history": []}), encoding="utf-8")
        self._queue([self._request(message_id=424242)])
        with self._env(True):
            self._tick()
        self.assertEqual(self._read_requests(), [])
        self.assertEqual(self._read_db()["active"], [])

    def test_legacy_whole_file_queue_drained_and_removed(self):
        # Pre-upgrade API queued into Data/giveaway_requests.json;
        # the hardened drainer must still process those entries
        # and then remove the legacy file.
        self._seed_active()
        self._queue_legacy([self._request()])
        with self._env(True):
            self._tick()
        data = self._read_db()
        self.assertEqual(data["active"], [])
        self.assertEqual(len(data["history"]), 1)
        self.assertFalse(gw.REQUESTS_FILE.exists())
        self.assertEqual(self._read_requests(), [])

    def test_expiry_still_ends_when_gate_off_no_requests(self):
        # Regression: the pre-drain early return / changed logic must
        # not break the normal expiry path.
        self._seed_active(end_time=time.time() - 1)
        with mock.patch.dict(os.environ, {}, clear=True):
            self._tick()
        data = self._read_db()
        self.assertEqual(data["active"], [])
        self.assertEqual(len(data["history"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
