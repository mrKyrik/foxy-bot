"""Bot-side web poll-end drain tests (flow12-pollend).

The cog's check_polls tick drains Data/poll_requests/req-*.json
through the existing _finalize_poll(cancelled=False) path when
FLOW_POLL_WEB_END_ENABLED is on: matching active poll ends
(history move + removal from active, like `poll end`/expiry),
unknown/other-guild/corrupt requests are unlinked and dropped,
and with the gate off the tick is a no-op that leaves the queue
files intact. Vote counting on surviving polls is unaffected.
Fake-cog pattern: tests/test_giveaway_web_cancel_bot.py.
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

import Commands.polls as polls  # noqa: E402

GUILD_ID = 111
OTHER_GUILD_ID = 222
MESSAGE_ID = 555
OTHER_MESSAGE_ID = 666


def run(coro):
    return asyncio.run(coro)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_db = polls.DB_FILE
        self._orig_req_dir = polls.REQUESTS_DIR
        self._orig_finalize = polls._finalize_poll
        polls.DB_FILE = Path(self._tmpdir.name) / "polls.json"
        polls.REQUESTS_DIR = Path(self._tmpdir.name) / "poll_requests"
        polls.REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
        self.finalize_calls = []

        async def fake_finalize(bot, data, record, cancelled=False):
            self.finalize_calls.append({
                "record": record, "cancelled": cancelled})
            record["status"] = "cancelled" if cancelled else "ended"
            data.setdefault("history", []).append(record)
            return "announced"

        polls._finalize_poll = fake_finalize

        async def wait_until_ready():
            return None

        self.bot = SimpleNamespace(
            db=None, wait_until_ready=wait_until_ready,
            get_guild=lambda gid: None,
        )
        self.cog = polls.Polls.__new__(polls.Polls)
        self.cog.bot = self.bot

    def tearDown(self):
        polls.DB_FILE = self._orig_db
        polls.REQUESTS_DIR = self._orig_req_dir
        polls._finalize_poll = self._orig_finalize
        self._tmpdir.cleanup()

    def _rec(self, *, message_id=MESSAGE_ID, guild_id=GUILD_ID,
             end_time=None, votes=None):
        return {
            "guild_id": guild_id, "channel_id": 999,
            "message_id": message_id, "author_id": 42,
            "question": "Q?", "options": ["a", "b"],
            "votes": votes or {},
            "created_at": time.time(),
            "end_time": time.time() + 3600 if end_time is None else end_time,
            "duration_secs": 3600, "status": "active",
        }

    def _seed(self, records):
        polls.DB_FILE.write_text(
            json.dumps({"active": records, "history": []}), encoding="utf-8")

    def _queue(self, req, name="req-test.json"):
        path = polls.REQUESTS_DIR / name
        path.write_text(
            req if isinstance(req, str) else json.dumps(req), encoding="utf-8")
        return path

    def _request(self, *, guild_id=GUILD_ID, message_id=MESSAGE_ID,
                 action="end"):
        return {
            "guild_id": str(guild_id), "message_id": str(message_id),
            "action": action, "requested_by": "42",
            "requested_at": 123.0,
        }

    def _read_db(self):
        return json.loads(polls.DB_FILE.read_text(encoding="utf-8"))

    def _queued_files(self):
        return sorted(polls.REQUESTS_DIR.glob("req-*.json"))

    def _tick(self):
        async def _run_loop():
            await self.cog.check_polls.coro(self.cog)

        run(_run_loop())

    def _env(self, enabled):
        return mock.patch.dict(
            os.environ,
            {"FLOW_POLL_WEB_END_ENABLED": "1"} if enabled else {},
            clear=not enabled,
        )


class TestWebEndDrain(Base):
    def test_gate_on_drain_ends_matching_poll_and_unlinks_file(self):
        self._seed([self._rec()])
        path = self._queue(self._request())
        with self._env(True):
            self._tick()
        self.assertEqual(len(self.finalize_calls), 1)
        self.assertFalse(self.finalize_calls[0]["cancelled"])
        self.assertEqual(self.finalize_calls[0]["record"]["message_id"],
                         MESSAGE_ID)
        data = self._read_db()
        self.assertEqual(data["active"], [])
        self.assertEqual(len(data["history"]), 1)
        self.assertEqual(data["history"][0]["status"], "ended")
        self.assertFalse(path.exists())

    def test_gate_off_is_noop_and_files_untouched(self):
        self._seed([self._rec()])
        path = self._queue(self._request())
        with mock.patch.dict(os.environ, {}, clear=True):
            self._tick()
        self.assertEqual(self.finalize_calls, [])
        data = self._read_db()
        self.assertEqual(len(data["active"]), 1)
        self.assertEqual(data["history"], [])
        self.assertTrue(path.exists())

    def test_unknown_message_id_dropped_and_unlinked(self):
        self._seed([self._rec()])
        path = self._queue(self._request(message_id=999999))
        with self._env(True):
            self._tick()
        self.assertEqual(self.finalize_calls, [])
        self.assertEqual(len(self._read_db()["active"]), 1)
        self.assertFalse(path.exists())

    def test_other_guild_request_dropped(self):
        self._seed([self._rec()])
        path = self._queue(self._request(guild_id=OTHER_GUILD_ID))
        with self._env(True):
            self._tick()
        self.assertEqual(self.finalize_calls, [])
        self.assertEqual(len(self._read_db()["active"]), 1)
        self.assertFalse(path.exists())

    def test_corrupt_file_dropped_and_valid_request_still_ends(self):
        self._seed([self._rec()])
        bad = self._queue("{not json", name="req-aaa.json")
        good = self._queue(self._request(), name="req-bbb.json")
        with self._env(True):
            self._tick()
        self.assertEqual(len(self.finalize_calls), 1)
        self.assertFalse(bad.exists())
        self.assertFalse(good.exists())
        self.assertEqual(self._read_db()["active"], [])

    def test_wrong_action_dropped(self):
        self._seed([self._rec()])
        path = self._queue(self._request(action="cancel"))
        with self._env(True):
            self._tick()
        self.assertEqual(self.finalize_calls, [])
        self.assertEqual(len(self._read_db()["active"]), 1)
        self.assertFalse(path.exists())

    def test_request_with_no_active_polls_drained_without_error(self):
        self._seed([])
        path = self._queue(self._request(message_id=424242))
        with self._env(True):
            self._tick()
        self.assertEqual(self.finalize_calls, [])
        self.assertFalse(path.exists())
        self.assertEqual(self._read_db()["active"], [])

    def test_duplicate_requests_end_poll_once(self):
        self._seed([self._rec()])
        self._queue(self._request(), name="req-a.json")
        self._queue(self._request(), name="req-b.json")
        with self._env(True):
            self._tick()
        self.assertEqual(len(self.finalize_calls), 1)
        self.assertEqual(self._queued_files(), [])
        self.assertEqual(len(self._read_db()["history"]), 1)

    def test_expiry_still_ends_when_gate_off_no_requests(self):
        self._seed([self._rec(end_time=time.time() - 1)])
        with mock.patch.dict(os.environ, {}, clear=True):
            self._tick()
        self.assertEqual(len(self.finalize_calls), 1)
        self.assertFalse(self.finalize_calls[0]["cancelled"])
        data = self._read_db()
        self.assertEqual(data["active"], [])
        self.assertEqual(len(data["history"]), 1)

    def test_vote_counting_unaffected_for_surviving_poll(self):
        target = self._rec(message_id=MESSAGE_ID)
        survivor = self._rec(message_id=OTHER_MESSAGE_ID)
        self._seed([target, survivor])
        self._queue(self._request())
        with self._env(True):
            self._tick()
        data = self._read_db()
        self.assertEqual([r["message_id"] for r in data["active"]],
                         [OTHER_MESSAGE_ID])
        # Voting still counts (once per member) on the survivor.
        record = data["active"][0]
        self.assertEqual(polls.cast_vote(record, 1001, 0), "counted")
        self.assertEqual(polls.cast_vote(record, 1001, 1), "already_voted")
        self.assertEqual(polls.cast_vote(record, 1002, 1), "counted")
        self.assertEqual(polls.compute_counts(record["options"],
                                              record["votes"]), [1, 1])
        self.assertTrue(polls.is_poll_live(record))


if __name__ == "__main__":
    unittest.main(verbosity=2)
