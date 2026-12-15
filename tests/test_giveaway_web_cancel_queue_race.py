"""Cross-process race regression tests for the giveaway web-cancel queue.

Verdict this file pins down (flow12-givequeue):

* OLD protocol (whole-file Data/giveaway_requests.json): the API
  did json_load -> append -> json_save under an in-process
  threading.Lock (useless across processes) and the bot tick did
  re-read -> filter drained -> json_save. core.utils.json_save is
  a plain in-place open("w") + json.dump -- NO temp file, NO
  rename -- so it is not atomic either. Sequencing the two
  writers' steps deterministically (test 1) loses an append that
  lands between the bot's re-read and its save, and resurrects
  drained requests in the mirror interleaving.

* NEW protocol (one immutable file per request under
  Data/giveaway_requests/req-<ts_ms>-<rand>.json): the API writes
  a unique temp file in the same dir and os.replace()s it to a
  unique final name -- writers never overwrite each other and no
  cross-process lock is needed. The bot snapshots (lists+reads)
  the files, drains them, and unlinks exactly the paths it read,
  so an append landing mid-drain survives for the next tick.

The interleavings are sequenced with the real writer/drainer
functions (no threads or sleeps): determinism comes from calling
the steps in the racing order explicitly.
"""

import asyncio
import json
import os
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.giveaways as gw  # noqa: E402
from core.utils import json_load, json_save  # noqa: E402
from web.api import main as api_main  # noqa: E402


def _record(message_id, requested_at=1.0):
    return {
        "guild_id": "111",
        "message_id": str(message_id),
        "action": "cancel",
        "requested_by": "42",
        "requested_at": requested_at,
    }


class QueueBase(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        root = Path(self._tmpdir.name)
        self.requests_dir = root / "giveaway_requests"
        self.legacy_file = root / "giveaway_requests.json"

        self._orig_dir = gw.REQUESTS_DIR
        self._orig_file = gw.REQUESTS_FILE
        gw.REQUESTS_DIR = self.requests_dir
        gw.REQUESTS_FILE = self.legacy_file
        self._dir_patch = mock.patch.object(
            api_main, "_giveaway_requests_dir", lambda: self.requests_dir)
        self._dir_patch.start()

    def tearDown(self):
        self._dir_patch.stop()
        gw.REQUESTS_DIR = self._orig_dir
        gw.REQUESTS_FILE = self._orig_file
        self._tmpdir.cleanup()

    def _queued_records(self):
        return gw._load_web_cancel_requests()


class TestOldProtocolRace(QueueBase):
    def test_whole_file_interleaving_loses_concurrent_append(self):
        # Replays the pre-hardening steps with the real
        # json_load/json_save: bot re-reads, API appends+saves,
        # bot saves its stale filtered list -> append lost.
        queue = Path(self._tmpdir.name) / "old_queue.json"
        json_save(queue, {"requests": [_record("111")]})

        bot_remaining = [
            r for r in json_load(queue)["requests"]
            if r["message_id"] != "111"
        ]
        api_data = json_load(queue)
        api_data["requests"].append(_record("222", requested_at=2.0))
        json_save(queue, api_data)  # API append lands after bot re-read
        json_save(queue, {"requests": bot_remaining})  # bot stale save

        final_ids = [r["message_id"] for r in json_load(queue)["requests"]]
        self.assertEqual(final_ids, [], "old protocol loses the 222 append")
        # The hardened per-request queue is untouched by this replay.
        self.assertEqual(self._queued_records(), [])


class TestPerRequestQueueRace(QueueBase):
    def test_append_between_bot_snapshot_and_clear_survives(self):
        # The exact window that lost requests under the old
        # protocol: bot has read its snapshot, API appends, bot
        # clears what it drained. New append must survive.
        api_main._append_giveaway_cancel_request(_record("111"))
        items = gw._load_web_cancel_request_items()
        self.assertEqual(len(items), 1)

        api_main._append_giveaway_cancel_request(
            _record("222", requested_at=2.0))

        gw._clear_drained_web_cancel_requests(
            [path for path, _req in items if path is not None],
            clear_legacy=any(path is None for path, _req in items),
        )

        remaining = self._queued_records()
        self.assertEqual([r["message_id"] for r in remaining], ["222"])

    def test_two_appends_distinct_files_no_temp_leftovers(self):
        api_main._append_giveaway_cancel_request(_record("111"))
        api_main._append_giveaway_cancel_request(
            _record("222", requested_at=2.0))

        files = sorted(self.requests_dir.iterdir())
        self.assertEqual(len(files), 2)
        for f in files:
            self.assertRegex(
                f.name, r"^req-\d{13}-[0-9a-f]{12}\.json$")
            json.loads(f.read_text(encoding="utf-8"))  # whole record
        self.assertEqual(
            [p for p in files if p.name.startswith(".tmp-")], [])
        self.assertEqual(
            sorted(r["message_id"] for r in self._queued_records()),
            ["111", "222"],
        )

    def test_corrupt_file_unlinked_and_valid_survives(self):
        # A torn/corrupt per-request file must be dropped by the
        # drainer's clear, not poison every later tick, and must
        # not take a valid neighbour down with it.
        self.requests_dir.mkdir(parents=True)
        corrupt = self.requests_dir / "req-0000000000001-corrupt00.json"
        corrupt.write_text("{not json", encoding="utf-8")
        api_main._append_giveaway_cancel_request(_record("111"))

        items = gw._load_web_cancel_request_items()
        gw._clear_drained_web_cancel_requests(
            [path for path, _req in items if path is not None],
            clear_legacy=False,
        )

        self.assertFalse(corrupt.exists())
        self.assertEqual(self._queued_records(), [])

    def test_append_during_async_drain_survives_to_next_tick(self):
        # Full drain path: a request queued *while* the bot is
        # ending giveaways (inside _end_giveaway) is not in the
        # snapshot, must not be unlinked by this tick's clear,
        # and must be drained by the next tick.
        gw_a = {"guild_id": 111, "channel_id": 999, "message_id": 555,
                "end_time": 9e18, "prize": "A", "winners_count": 1}
        gw_b = {"guild_id": 111, "channel_id": 999, "message_id": 666,
                "end_time": 9e18, "prize": "B", "winners_count": 1}
        data = {"active": [gw_a, gw_b], "history": []}
        api_main._append_giveaway_cancel_request(_record("555"))

        cog = gw.Giveaways.__new__(gw.Giveaways)
        ended = []

        async def fake_end(self, target, data):
            ended.append(target["message_id"])
            data["history"].append(target)
            if target["message_id"] == 555:
                # Web user cancels B while the bot is mid-drain.
                api_main._append_giveaway_cancel_request(
                    _record("666", requested_at=2.0))

        cog._end_giveaway = types.MethodType(fake_end, cog)

        env = mock.patch.dict(
            os.environ, {"FLOW_GIVEAWAY_WEB_CANCEL_ENABLED": "1"})

        async def drain():
            return await cog._drain_giveaway_web_cancel_requests(data)

        with env:
            asyncio.run(drain())
            self.assertEqual(ended, [555])
            self.assertEqual(
                [r["message_id"] for r in self._queued_records()],
                ["666"], "mid-drain append survived tick 1 clear")

            asyncio.run(drain())
        self.assertEqual(ended, [555, 666])
        self.assertEqual(self._queued_records(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
