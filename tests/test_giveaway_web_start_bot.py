"""Bot-side web giveaway-start drain tests (flow12-givestart).

The cog's check_active_giveaways tick drains Data/giveaway_requests.json
action=start requests through the existing _create_giveaway path when
FLOW_GIVEAWAY_WEB_START_ENABLED is on: announcement sent + reaction
seeded + active record written with the queued prize/winners/duration,
queue entry cleared. Gate off = no-op, queue untouched. Start drains
before the tick's _load() so a same-tick expiry/cancel save cannot
clobber the new record (its own _load/json_save would otherwise race
the tick snapshot). Fake-cog pattern: tests/test_giveaway_web_cancel_bot.py
(__new__ bypass).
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
CHANNEL_ID = 999
REQUESTED_BY = 42


def run(coro):
    return asyncio.run(coro)


class FakeMember:
    def __init__(self, uid=REQUESTED_BY):
        self.id = uid
        self.mention = f"<@{uid}>"

    def __str__(self):
        return self.mention


class FakeMsg:
    def __init__(self, mid):
        self.id = mid
        self.reactions = []
        self.added_reactions = []
        self.edited = []

    async def add_reaction(self, emoji):
        self.added_reactions.append(emoji)

    async def edit(self, **kw):
        self.edited.append(kw)
        return self


class FakeChannel:
    def __init__(self, cid=CHANNEL_ID):
        self.id = cid
        self.sent = []
        self.messages = []
        self.msg = FakeMsg(555)  # announcement fetched by _end_giveaway
        self._next_id = 7000

    async def send(self, *a, **kw):
        self.sent.append(kw)
        self._next_id += 1
        msg = FakeMsg(self._next_id)
        self.messages.append(msg)
        return msg

    async def fetch_message(self, mid):
        self.msg.id = mid
        return self.msg


class FakeGuild:
    def __init__(self, gid=GUILD_ID):
        self.id = gid
        self.channels = {CHANNEL_ID: FakeChannel()}

    def get_channel(self, cid):
        return self.channels.get(cid)

    def get_member(self, uid):
        return FakeMember(uid) if uid == REQUESTED_BY else None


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
        self.channel = self.guild.channels[CHANNEL_ID]

        async def wait_until_ready():
            return None

        self.bot = SimpleNamespace(
            user=None, db=None,
            get_guild=lambda gid: self.guild if gid == self.guild.id else None,
            get_user=lambda uid: None,
            wait_until_ready=wait_until_ready,
        )
        self.cog = gw.Giveaways.__new__(gw.Giveaways)
        self.cog.bot = self.bot

    def tearDown(self):
        gw.DB_FILE = self._orig_db
        gw.REQUESTS_FILE = self._orig_req
        gw.REQUESTS_DIR = self._orig_req_dir
        self._tmpdir.cleanup()

    def _seed_db(self, active=None):
        gw.DB_FILE.write_text(
            json.dumps({"active": active or [], "history": []}),
            encoding="utf-8")

    def _seed_active(self, *, end_time=None, message_id=555,
                     guild_id=GUILD_ID):
        rec = {
            "guild_id": guild_id, "channel_id": CHANNEL_ID,
            "message_id": message_id,
            "end_time": time.time() + 3600 if end_time is None else end_time,
            "prize": "Old", "winners_count": 1,
            "created_at": time.time(), "duration_secs": 3600,
        }
        self._seed_db([rec])
        return rec

    def _queue(self, requests):
        # Per-request files, as the API writes them (deterministic
        # names so sorted-glob order matches insertion order).
        gw.REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
        for i, req in enumerate(requests):
            path = gw.REQUESTS_DIR / f"req-{i:013d}-seed{i}.json"
            path.write_text(json.dumps(req), encoding="utf-8")

    def _start_request(self, **over):
        req = {
            "guild_id": str(GUILD_ID), "channel_id": str(CHANNEL_ID),
            "prize": "Nitro", "winners_count": 2, "duration_minutes": 60,
            "action": "start", "requested_by": str(REQUESTED_BY),
            "requested_at": 123.0,
        }
        req.update(over)
        return req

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

    def _env(self, *, start=False, cancel=False):
        env = {}
        if start:
            env["FLOW_GIVEAWAY_WEB_START_ENABLED"] = "1"
        if cancel:
            env["FLOW_GIVEAWAY_WEB_CANCEL_ENABLED"] = "1"
        return mock.patch.dict(os.environ, env, clear=False)

    def _env_off(self):
        return mock.patch.dict(os.environ, {}, clear=True)


class TestWebStartDrain(Base):
    def test_gate_on_creates_giveaway_and_clears_queue(self):
        self._seed_db()
        self._queue([self._start_request()])
        with self._env(start=True):
            self._tick()
        data = self._read_db()
        self.assertEqual(len(data["active"]), 1)
        rec = data["active"][0]
        self.assertEqual(rec["guild_id"], GUILD_ID)
        self.assertEqual(rec["channel_id"], CHANNEL_ID)
        self.assertEqual(rec["prize"], "Nitro")
        self.assertEqual(rec["winners_count"], 2)
        self.assertEqual(rec["duration_secs"], 3600)
        self.assertGreater(rec["end_time"], time.time())
        self.assertEqual(len(self.channel.sent), 1)
        self.assertEqual(self.channel.messages[0].added_reactions, ["🎉"])
        self.assertEqual(rec["message_id"], self.channel.messages[0].id)
        self.assertEqual(self._read_requests(), [])

    def test_create_called_with_right_args(self):
        self._seed_db()
        self._queue([self._start_request()])
        real_create = gw._create_giveaway
        calls = []

        async def spy(bot, channel, guild_id, author, secs, prize,
                      winners_count=1, **kw):
            calls.append({
                "bot": bot, "channel": channel, "guild_id": guild_id,
                "author": author, "secs": secs, "prize": prize,
                "winners_count": winners_count, "kw": kw,
            })
            return await real_create(
                bot, channel, guild_id, author, secs, prize,
                winners_count, **kw)

        with self._env(start=True), mock.patch.object(
                gw, "_create_giveaway", spy):
            self._tick()
        self.assertEqual(len(calls), 1)
        call = calls[0]
        self.assertIs(call["bot"], self.bot)
        self.assertIs(call["channel"], self.channel)
        self.assertEqual(call["guild_id"], GUILD_ID)
        self.assertEqual(call["secs"], 60 * 60)
        self.assertEqual(call["prize"], "Nitro")
        self.assertEqual(call["winners_count"], 2)
        self.assertEqual(call["author"].mention, f"<@{REQUESTED_BY}>")
        self.assertEqual(len(self._read_db()["active"]), 1)

    def test_gate_off_is_noop_and_queue_untouched(self):
        self._seed_db()
        queued = [self._start_request()]
        self._queue(queued)
        with self._env_off():
            self._tick()
        self.assertEqual(self._read_db()["active"], [])
        self.assertEqual(self.channel.sent, [])
        self.assertEqual(self._read_requests(), queued)

    def test_unknown_guild_dropped_and_cleared(self):
        self._seed_db()
        self._queue([self._start_request(guild_id=str(OTHER_GUILD_ID))])
        with self._env(start=True):
            self._tick()
        self.assertEqual(self._read_db()["active"], [])
        self.assertEqual(self.channel.sent, [])
        self.assertEqual(self._read_requests(), [])

    def test_unknown_channel_dropped_and_cleared(self):
        self._seed_db()
        self._queue([self._start_request(channel_id="424242")])
        with self._env(start=True):
            self._tick()
        self.assertEqual(self._read_db()["active"], [])
        self.assertEqual(self.channel.sent, [])
        self.assertEqual(self._read_requests(), [])

    def test_malformed_requests_dropped_without_creating(self):
        self._seed_db()
        bad_requests = [
            self._start_request(prize=""),
            self._start_request(prize="x" * 101),
            self._start_request(winners_count=0),
            self._start_request(winners_count=21),
            self._start_request(duration_minutes=0),
            self._start_request(duration_minutes=10081),
            self._start_request(channel_id="abc"),
        ]
        for bad in bad_requests:
            self._queue([bad])
            with self._env(start=True):
                self._tick()
            self.assertEqual(self._read_db()["active"], [], bad)
            self.assertEqual(self.channel.sent, [], bad)
            self.assertEqual(self._read_requests(), [], bad)

    def test_start_survives_same_tick_expiry(self):
        # Drain-before-_load ordering: the expired record moves to
        # history and the tick's save must not clobber the new one.
        self._seed_active(end_time=time.time() - 1)
        self._queue([self._start_request()])
        with self._env(start=True):
            self._tick()
        data = self._read_db()
        self.assertEqual(len(data["history"]), 1)
        self.assertEqual(data["history"][0]["prize"], "Old")
        self.assertEqual(len(data["active"]), 1)
        self.assertEqual(data["active"][0]["prize"], "Nitro")

    def test_start_gate_independent_of_cancel_gate(self):
        # Start on, cancel off: start is created, the queued cancel
        # stays queued (cancel drain is a no-op, its keys untouched).
        self._seed_active()
        cancel_req = {
            "guild_id": str(GUILD_ID), "message_id": "555",
            "action": "cancel", "requested_by": str(REQUESTED_BY),
            "requested_at": 124.0,
        }
        self._queue([self._start_request(), cancel_req])
        with self._env(start=True), mock.patch.dict(
                os.environ, {}, clear=False):
            os.environ.pop("FLOW_GIVEAWAY_WEB_CANCEL_ENABLED", None)
            self._tick()
        data = self._read_db()
        self.assertEqual(len(data["active"]), 2)  # old + new
        self.assertEqual(data["history"], [])
        self.assertEqual(self._read_requests(), [cancel_req])

    def test_start_and_cancel_both_drain_same_tick(self):
        self._seed_active()
        cancel_req = {
            "guild_id": str(GUILD_ID), "message_id": "555",
            "action": "cancel", "requested_by": str(REQUESTED_BY),
            "requested_at": 124.0,
        }
        self._queue([self._start_request(), cancel_req])
        with self._env(start=True, cancel=True):
            self._tick()
        data = self._read_db()
        self.assertEqual(len(data["history"]), 1)
        self.assertEqual(data["history"][0]["prize"], "Old")
        self.assertEqual(len(data["active"]), 1)
        self.assertEqual(data["active"][0]["prize"], "Nitro")
        self.assertEqual(self._read_requests(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
