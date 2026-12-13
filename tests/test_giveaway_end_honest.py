"""FIX-R7-P24 / P-R7-2: giveaway end must not claim a winner was announced
when the announcement message could not be fetched.

Pins:
- ``_end_giveaway`` returns ``"announcement_missing"`` on fetch failure
  (NotFound and generic errors) and on missing guild/channel, while the
  record still moves to history.
- The ``end`` command confirmation on fetch failure uses the honest
  ``end_announcement_missing_*`` copy and never the ``end_done_*`` copy
  (which claims a winner was announced).
- On the success path the ``end`` confirmation is unchanged.

Run: python -m unittest tests.test_giveaway_end_honest -v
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

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import Commands.giveaways as gw  # noqa: E402
from core.i18n import t  # noqa: E402


def run(coro):
    return asyncio.run(coro)


class _FakeResponse:
    status = 404
    reason = "Not Found"


class FakeChannel:
    def __init__(self, cid=999):
        self.id = cid
        self.mention = f"<#{cid}>"
        self.sent = []
        self.fetch_exc = None
        self.msg = None

    async def send(self, *a, **kw):
        self.sent.append(kw)
        return SimpleNamespace(id=31337)

    async def fetch_message(self, mid):
        if self.fetch_exc is not None:
            raise self.fetch_exc
        return self.msg


class FakeMsg:
    def __init__(self, mid=555):
        self.id = mid
        self.reactions = []
        self.edited = []

    async def edit(self, **kw):
        self.edited.append(kw)
        return self


class FakeGuild:
    def __init__(self, gid=111):
        self.id = gid
        self.owner_id = 42
        self.channels = {}

    def get_channel(self, cid):
        return self.channels.get(cid)


class FakeCtx:
    def __init__(self, bot, author, channel, guild):
        self.bot = bot
        self.author = author
        self.channel = channel
        self.guild = guild
        self.prefix = "f."
        self.interaction = None
        self.sent = []

    async def defer(self, **kw):
        self.deferred = True

    async def send(self, **kw):
        self.sent.append(kw)
        return SimpleNamespace(id=321)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_db_file = gw.DB_FILE
        gw.DB_FILE = Path(self._tmpdir.name) / "giveaways.json"
        self.guild = FakeGuild()
        self.channel = FakeChannel()
        self.guild.channels[self.channel.id] = self.channel
        self.msg = FakeMsg()
        self.channel.msg = self.msg
        self.author = SimpleNamespace(id=42, mention="<@42>", bot=False)
        self.bot = SimpleNamespace(
            user=None,
            db=None,
            get_guild=lambda gid: self.guild if gid == self.guild.id else None,
        )

        async def wait_until_ready():
            return None

        self.bot.wait_until_ready = wait_until_ready
        self.cog = gw.Giveaways.__new__(gw.Giveaways)
        self.cog.bot = self.bot
        self.ctx = FakeCtx(self.bot, self.author, self.channel, self.guild)

    def tearDown(self):
        gw.DB_FILE = self._orig_db_file
        self._tmpdir.cleanup()

    def _seed(self, **overrides):
        rec = {
            "guild_id": 111,
            "channel_id": 999,
            "message_id": 555,
            "end_time": time.time() + 1800,
            "prize": "Nitro",
            "winners_count": 1,
            "created_at": time.time() - 60,
            "duration_secs": 1860,
        }
        rec.update(overrides)
        gw.DB_FILE.write_text(
            json.dumps({"active": [rec], "history": []}), encoding="utf-8"
        )
        return rec

    def _read(self):
        return json.loads(gw.DB_FILE.read_text(encoding="utf-8"))


class TestEndGiveawayOutcome(Base):
    def test_fetch_notfound_returns_announcement_missing_and_keeps_history(self):
        self._seed()
        self.channel.fetch_exc = discord.NotFound(_FakeResponse(), "deleted")
        data = gw._load()
        outcome = run(self.cog._end_giveaway(data["active"][0], data))
        self.assertEqual(outcome, "announcement_missing")
        self.assertEqual(len(data["history"]), 1)

    def test_fetch_generic_error_returns_announcement_missing(self):
        self._seed()
        self.channel.fetch_exc = RuntimeError("boom")
        data = gw._load()
        outcome = run(self.cog._end_giveaway(data["active"][0], data))
        self.assertEqual(outcome, "announcement_missing")
        self.assertEqual(len(data["history"]), 1)

    def test_missing_guild_returns_announcement_missing(self):
        self._seed(guild_id=999999)
        data = gw._load()
        outcome = run(self.cog._end_giveaway(data["active"][0], data))
        self.assertEqual(outcome, "announcement_missing")
        self.assertEqual(len(data["history"]), 1)

    def test_missing_channel_returns_announcement_missing(self):
        self._seed(channel_id=888888)
        data = gw._load()
        outcome = run(self.cog._end_giveaway(data["active"][0], data))
        self.assertEqual(outcome, "announcement_missing")
        self.assertEqual(len(data["history"]), 1)

    def test_reached_no_entry_path_does_not_return_missing(self):
        self._seed()
        data = gw._load()
        outcome = run(self.cog._end_giveaway(data["active"][0], data))
        self.assertIsNone(outcome)
        self.assertEqual(len(data["history"]), 1)


class TestEndCommandHonestConfirmation(Base):
    def _end(self, message_id=555):
        run(self.cog.giveaway_end.callback(self.cog, self.ctx, message_id))
        return self.ctx.sent[-1]["embed"]

    def test_fetch_failure_confirmation_is_honest(self):
        self._seed()
        self.channel.fetch_exc = discord.NotFound(_FakeResponse(), "deleted")
        embed = self._end()
        loc = "tr"  # fake bot has no locale store; legacy default is tr
        self.assertEqual(embed.title, t("giveaway.end_announcement_missing_title", loc))
        self.assertIn(t("giveaway.end_announcement_missing_body", loc, message_id=555), embed.description)
        # Never the old copy that claims a winner was announced.
        self.assertNotEqual(embed.title, t("giveaway.end_done_title", loc))
        self.assertNotIn("kazanan açıklandı", embed.description)
        saved = self._read()
        self.assertEqual(saved["active"], [])
        self.assertEqual(len(saved["history"]), 1)
        self.assertEqual(saved["history"][0]["message_id"], 555)

    def test_success_confirmation_unchanged_when_announcement_reached(self):
        self._seed()
        embed = self._end()
        self.assertEqual(embed.title, t("giveaway.end_done_title", "tr"))
        saved = self._read()
        self.assertEqual(saved["active"], [])
        self.assertEqual(len(saved["history"]), 1)

    def test_missing_keys_exist_in_all_locales(self):
        for loc in ("tr", "en", "de", "fr"):
            with open(os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8") as fh:
                giveaway = json.load(fh)["giveaway"]
            for key in ("end_announcement_missing_title", "end_announcement_missing_body"):
                value = giveaway.get(key, "")
                self.assertTrue(value.strip(), (loc, key))
            self.assertTrue(giveaway["end_announcement_missing_body"].endswith("."), loc)


if __name__ == "__main__":
    unittest.main()
