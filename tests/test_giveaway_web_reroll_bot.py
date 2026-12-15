"""Bot-side web giveaway-reroll drain tests (flow12-givereroll).

The cog's check_active_giveaways tick drains per-request files
under Data/giveaway_requests/ with action="reroll" against the
matching HISTORY record (history-only, cross-guild guarded) when
FLOW_GIVEAWAY_WEB_REROLL_ENABLED is on: the real
_reroll_history_giveaway fetches the announcement + 🎉 reactions,
draws from the past-winner-excluding pool, pays a coin prize once
via paid_winners, appends the winner and announces. Unknown /
cross-guild / still-active requests are dropped; gate off is a
no-op leaving the queue intact; cancel/start drains are
unaffected. Fake-cog pattern:
tests/test_giveaway_web_cancel_bot.py (__new__ bypass).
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
ACTIVE_MESSAGE_ID = 777


def run(coro):
    return asyncio.run(coro)


def make_user(uid):
    return SimpleNamespace(id=uid, mention=f"<@{uid}>", bot=False)


class FakeReaction:
    emoji = "🎉"

    def __init__(self, users):
        self._users = users

    async def users(self):
        for user in self._users:
            yield user


class FakeMsg:
    def __init__(self, mid=MESSAGE_ID, entrants=()):
        self.id = mid
        self.reactions = [FakeReaction(list(entrants))]
        self.edited = []

    async def edit(self, **kw):
        self.edited.append(kw)
        return self


class FakeChannel:
    def __init__(self, cid=999):
        self.id = cid
        self.mention = f"<#{cid}>"
        self.sent = []
        self.msg = None

    async def send(self, *a, **kw):
        self.sent.append((a, kw))
        return SimpleNamespace(id=31337)

    async def fetch_message(self, mid):
        return self.msg


class FakeGuild:
    def __init__(self, gid=GUILD_ID):
        self.id = gid
        self.channels = {}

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
        self.channel = FakeChannel()
        self.guild.channels[self.channel.id] = self.channel
        self.eco = SimpleNamespace(add_wallet=mock.AsyncMock())
        cogs = {"Economy": self.eco}

        async def wait_until_ready():
            return None

        self.bot = SimpleNamespace(
            user=None, db=None,
            get_guild=lambda gid: self.guild if gid == self.guild.id else None,
            get_cog=lambda name: cogs.get(name),
            wait_until_ready=wait_until_ready,
        )
        self.cog = gw.Giveaways.__new__(gw.Giveaways)
        self.cog.bot = self.bot

    def tearDown(self):
        gw.DB_FILE = self._orig_db
        gw.REQUESTS_FILE = self._orig_req
        gw.REQUESTS_DIR = self._orig_req_dir
        self._tmpdir.cleanup()

    def _history_record(self, *, message_id=MESSAGE_ID, guild_id=GUILD_ID,
                        entrants=(), winners=(1001,), **overrides):
        rec = {
            "guild_id": guild_id, "channel_id": 999,
            "message_id": message_id,
            "end_time": time.time() - 60,
            "prize": "Nitro", "winners_count": 1,
            "created_at": time.time() - 3600, "duration_secs": 3540,
            "winners": list(winners),
        }
        rec.update(overrides)
        self.channel.msg = FakeMsg(mid=message_id, entrants=entrants)
        return rec

    def _active_record(self, *, message_id=ACTIVE_MESSAGE_ID):
        return {
            "guild_id": GUILD_ID, "channel_id": 999,
            "message_id": message_id,
            "end_time": time.time() + 3600,
            "prize": "Steam Key", "winners_count": 1,
            "created_at": time.time(), "duration_secs": 3600,
        }

    def _seed(self, active=(), history=()):
        gw.DB_FILE.write_text(
            json.dumps({"active": list(active), "history": list(history)}),
            encoding="utf-8")

    def _queue(self, requests):
        gw.REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
        for i, req in enumerate(requests):
            path = gw.REQUESTS_DIR / f"req-{i:013d}-seed{i}.json"
            path.write_text(json.dumps(req), encoding="utf-8")

    def _request(self, *, action="reroll", guild_id=GUILD_ID,
                 message_id=MESSAGE_ID):
        return {
            "guild_id": str(guild_id), "message_id": str(message_id),
            "action": action, "requested_by": "42",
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

    def _env(self, *, reroll=False, cancel=False, start=False):
        env = {}
        if reroll:
            env["FLOW_GIVEAWAY_WEB_REROLL_ENABLED"] = "1"
        if cancel:
            env["FLOW_GIVEAWAY_WEB_CANCEL_ENABLED"] = "1"
        if start:
            env["FLOW_GIVEAWAY_WEB_START_ENABLED"] = "1"
        return mock.patch.dict(os.environ, env, clear=True)


class TestWebRerollDrain(Base):
    def test_gate_on_rerolls_history_record_and_clears_queue(self):
        # Pool excludes past winner 1001; only 1002 remains.
        rec = self._history_record(entrants=[make_user(1001), make_user(1002)])
        self._seed(history=[rec])
        self._queue([self._request()])
        with self._env(reroll=True):
            self._tick()
        hist = self._read_db()["history"]
        self.assertEqual(len(hist), 1)
        self.assertEqual(hist[0]["winners"], [1001, 1002])
        # Announced in channel (reroll_msg), queue drained.
        self.assertEqual(len(self.channel.sent), 1)
        self.assertIn("<@1002>", str(self.channel.sent[0]))
        self.assertEqual(self._read_requests(), [])

    def test_gate_on_coin_prize_paid_once_via_paid_winners(self):
        rec = self._history_record(
            entrants=[make_user(1001), make_user(1002)],
            prize_type="coins", prize_amount=500)
        self._seed(history=[rec])
        self._queue([self._request()])
        with self._env(reroll=True):
            self._tick()
        hist = self._read_db()["history"][0]
        self.assertEqual(hist["winners"], [1001, 1002])
        self.assertEqual(hist["paid_winners"], [1002])
        self.eco.add_wallet.assert_awaited_once_with(GUILD_ID, 1002, 500)

    def test_fake_cog_reroll_callable_invoked(self):
        rec = self._history_record(entrants=[make_user(1002)])
        self._seed(history=[rec])
        calls = []

        async def fake_reroll(target, data):
            calls.append(target)
            return True

        self.cog._reroll_history_giveaway = fake_reroll
        self._queue([self._request()])
        with self._env(reroll=True):
            self._tick()
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["message_id"], MESSAGE_ID)
        self.assertEqual(self._read_requests(), [])

    def test_gate_off_is_noop_and_queue_untouched(self):
        rec = self._history_record(entrants=[make_user(1002)])
        self._seed(history=[rec])
        queued = [self._request()]
        self._queue(queued)
        with self._env():
            # Belt-and-braces: var truly absent.
            os.environ.pop("FLOW_GIVEAWAY_WEB_REROLL_ENABLED", None)
            self._tick()
        hist = self._read_db()["history"]
        self.assertEqual(hist[0]["winners"], [1001])
        self.assertEqual(self.channel.sent, [])
        self.assertEqual(self._read_requests(), queued)

    def test_unknown_message_id_ignored_and_dropped(self):
        rec = self._history_record(entrants=[make_user(1002)])
        self._seed(history=[rec])
        self._queue([self._request(message_id=999999)])
        with self._env(reroll=True):
            self._tick()
        self.assertEqual(self._read_db()["history"][0]["winners"], [1001])
        self.assertEqual(self._read_requests(), [])

    def test_cross_guild_request_ignored_and_dropped(self):
        # Same message_id exists in history, but under another guild:
        # the guild+message pair guard must not reroll it.
        rec = self._history_record(entrants=[make_user(1002)])
        self._seed(history=[rec])
        self._queue([self._request(guild_id=OTHER_GUILD_ID)])
        with self._env(reroll=True):
            self._tick()
        self.assertEqual(self._read_db()["history"][0]["winners"], [1001])
        self.assertEqual(self.channel.sent, [])
        self.assertEqual(self._read_requests(), [])

    def test_still_active_giveaway_not_rerolled(self):
        active = self._active_record()
        self._seed(active=[active], history=[])
        self._queue([self._request(message_id=ACTIVE_MESSAGE_ID)])
        with self._env(reroll=True):
            self._tick()
        data = self._read_db()
        self.assertEqual(len(data["active"]), 1)
        self.assertEqual(data["history"], [])
        self.assertEqual(self._read_requests(), [])

    def test_duplicate_requests_same_tick_reroll_once(self):
        rec = self._history_record(
            entrants=[make_user(1001), make_user(1002), make_user(1003)])
        self._seed(history=[rec])
        self._queue([self._request(), self._request()])
        with self._env(reroll=True):
            self._tick()
        hist = self._read_db()["history"][0]
        self.assertEqual(len(hist["winners"]), 2)  # draw + one reroll
        self.assertEqual(len(self.channel.sent), 1)
        self.assertEqual(self._read_requests(), [])

    def test_reroll_drain_leaves_cancel_and_start_files_untouched(self):
        rec = self._history_record(entrants=[make_user(1002)])
        self._seed(history=[rec])
        self._queue([
            self._request(action="cancel", message_id=111),
            self._request(),
            self._request(action="start", message_id=222),
        ])
        data = {"active": [], "history": [rec]}
        with self._env(reroll=True):
            rerolled = run(self.cog._drain_giveaway_web_reroll_requests(data))
        self.assertEqual(len(rerolled), 1)
        remaining = [r["action"] for r in self._read_requests()]
        self.assertEqual(remaining, ["cancel", "start"])

    def test_cancel_and_reroll_drains_both_run_in_tick(self):
        # Cancel ends the active giveaway through _end_giveaway;
        # reroll redraws the pre-existing history record. Neither
        # drain clobbers the other's queue files.
        hist = self._history_record(entrants=[make_user(1002)])
        active = self._active_record()
        # _end_giveaway fetches ACTIVE_MESSAGE_ID from the channel.
        self.channel.msg = FakeMsg(mid=ACTIVE_MESSAGE_ID, entrants=[])
        # Reroll fetches MESSAGE_ID; use one msg whose reactions serve
        # _end_giveaway's no-entrant path and reroll's pool: entrants
        # [1002] would draw in _end too -- fine either way, but keep
        # the assertions on records, not the draw.
        self.channel.msg = FakeMsg(mid=MESSAGE_ID, entrants=[make_user(1002)])
        self._seed(active=[active], history=[hist])
        self._queue([
            self._request(action="cancel", message_id=ACTIVE_MESSAGE_ID),
            self._request(),
        ])
        with self._env(reroll=True, cancel=True):
            self._tick()
        data = self._read_db()
        self.assertEqual(data["active"], [])
        by_mid = {g["message_id"]: g for g in data["history"]}
        self.assertEqual(len(by_mid), 2)
        self.assertIn(1002, by_mid[MESSAGE_ID]["winners"])
        self.assertNotEqual(by_mid[MESSAGE_ID]["winners"], [1001])
        self.assertEqual(self._read_requests(), [])

    def test_expiry_still_works_when_reroll_gate_off(self):
        expired = self._active_record()
        expired["end_time"] = time.time() - 1
        self._seed(active=[expired], history=[])
        self.channel.msg = FakeMsg(mid=ACTIVE_MESSAGE_ID, entrants=[])
        with self._env():
            self._tick()
        data = self._read_db()
        self.assertEqual(data["active"], [])
        self.assertEqual(len(data["history"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
