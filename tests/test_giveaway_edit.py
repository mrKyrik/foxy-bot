"""DEC-D2 giveaway edit tests (t_6fd3b178) — unittest, stub bot/channel/ctx.

Pinned semantics: the edit `duration` value is the new TOTAL duration
measured from creation; a total that would already have ended is rejected
atomically instead of ending the giveaway immediately.

Run: python -m unittest tests.test_giveaway_edit -v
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

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import Commands.giveaways as gw  # noqa: E402


def run(coro):
    return asyncio.run(coro)


def make_snowflake(ts: float) -> int:
    """Build a Discord snowflake whose timestamp is `ts` (epoch seconds)."""
    return int((ts - 1420070400) * 1000) << 22


class FakeGiveawayMsg:
    def __init__(self, mid=555):
        self.id = mid
        self.reactions = []
        self.embeds = [
            SimpleNamespace(
                footer=SimpleNamespace(text="Kumiho • Çekiliş Sistemi • Ev sahibi: <@42>"),
                fields=[
                    SimpleNamespace(name="Süre", value="60 dk"),
                    SimpleNamespace(name="Ev Sahibi", value="<@42>"),
                    SimpleNamespace(name="Ödül", value="Eski Ödül"),
                ],
            )
        ]
        self.edited = []
        self.fail_edit = False

    async def edit(self, **kw):
        if self.fail_edit:
            raise discord.HTTPException(SimpleNamespace(status=500, reason="boom"), "boom")
        self.edited.append(kw)
        return self


class FakeChannel:
    def __init__(self, cid=999):
        self.id = cid
        self.mention = f"<#{cid}>"
        self.sent = []
        self.msg = None
        self.fetch_error = None

    async def send(self, *a, **kw):
        self.sent.append(kw)
        return SimpleNamespace(id=31337)

    async def fetch_message(self, mid):
        if self.fetch_error is not None:
            raise self.fetch_error
        self.msg.id = mid
        return self.msg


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
        self.message = SimpleNamespace(delete=self._delete)
        self.deleted = False
        self.sent = []

    async def _delete(self):
        self.deleted = True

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
        self.msg = FakeGiveawayMsg()
        self.channel.msg = self.msg
        self.author = SimpleNamespace(id=42, mention="<@42>", bot=False)
        self.bot = SimpleNamespace(user=None, db=None, get_guild=lambda gid: self.guild if gid == self.guild.id else None)

        async def wait_until_ready():
            return None

        self.bot.wait_until_ready = wait_until_ready
        self.cog = gw.Giveaways.__new__(gw.Giveaways)
        self.cog.bot = self.bot
        self.ctx = FakeCtx(self.bot, self.author, self.channel, self.guild)

    def tearDown(self):
        gw.DB_FILE = self._orig_db_file
        self._tmpdir.cleanup()

    def _write(self, active=None, history=None):
        data = {"active": active or [], "history": history or []}
        gw.DB_FILE.write_text(json.dumps(data), encoding="utf-8")
        return data

    def _read(self):
        return json.loads(gw.DB_FILE.read_text(encoding="utf-8"))

    def _seed(self, **overrides):
        now = time.time()
        rec = {
            "guild_id": 111,
            "channel_id": 999,
            "message_id": self.msg.id,
            "end_time": now + 1800,
            "prize": "Eski Ödül",
            "winners_count": 1,
            "created_at": now - 1800,
            "duration_secs": 3600,
        }
        rec.update(overrides)
        self._write(active=[rec])
        return rec

    def _edit(self, message_id=555, duration=None, winners_count=None, prize=None):
        run(
            self.cog.giveaway_edit.callback(
                self.cog, self.ctx, message_id,
                duration=duration, winners_count=winners_count, prize=prize,
            )
        )
        return self.ctx.sent[-1]

    def _last_embed(self):
        return self.ctx.sent[-1]["embed"]


class TestEditApplies(Base):
    def test_prize_and_winners_edit_renders_new_embed_and_record(self):
        rec = self._seed()
        kw = self._edit(winners_count=3, prize="Yeni Ödül")
        self.assertIn("Güncellendi", kw["embed"].title)
        saved = self._read()["active"][0]
        self.assertEqual(saved["prize"], "Yeni Ödül")
        self.assertEqual(saved["winners_count"], 3)
        self.assertEqual(saved["end_time"], rec["end_time"])  # untouched
        self.assertEqual(len(self.msg.edited), 1)
        embed = self.msg.edited[0]["embed"]
        self.assertIn("Yeni Ödül", embed.description)
        self.assertIn("**3**", embed.description)  # winners count in body
        fields = {f.name: f.value for f in embed.fields}
        self.assertEqual(fields["Ödül"], "Yeni Ödül")
        self.assertEqual(fields["Süre"], "60 dk")  # total duration unchanged
        self.assertEqual(fields["Ev Sahibi"], "<@42>")  # preserved from old embed
        self.assertIn("<@42>", embed.footer.text)  # host footer preserved

    def test_duration_edit_sets_total_from_creation(self):
        rec = self._seed()
        kw = self._edit(duration="45m")
        self.assertIn("Güncellendi", kw["embed"].title)
        saved = self._read()["active"][0]
        self.assertAlmostEqual(saved["end_time"], rec["created_at"] + 2700, delta=2)
        self.assertEqual(saved["duration_secs"], 2700)
        embed = self.msg.edited[0]["embed"]
        fields = {f.name: f.value for f in embed.fields}
        self.assertEqual(fields["Süre"], "45 dk")

    def test_loop_ends_giveaway_at_new_end_time_only(self):
        rec = self._seed()
        self._edit(duration="45m")
        new_end = self._read()["active"][0]["end_time"]

        async def run_loop():
            await self.cog.check_active_giveaways.coro(self.cog)

        with mock.patch.object(gw.time, "time", return_value=new_end - 10):
            run(run_loop())
        self.assertEqual(len(self._read()["active"]), 1)  # still running

        with mock.patch.object(gw.time, "time", return_value=new_end + 1):
            run(run_loop())
        data = self._read()
        self.assertEqual(data["active"], [])
        self.assertEqual(len(data["history"]), 1)
        self.assertEqual(data["history"][0]["message_id"], self.msg.id)

    def test_legacy_record_uses_snowflake_creation_time(self):
        now = time.time()
        created = now - 1800
        self.msg.id = make_snowflake(created)
        self._seed(message_id=self.msg.id, end_time=created + 3600, created_at=None, duration_secs=None)
        # remove the keys entirely, as pre-DEC-D2 records were written
        saved = self._read()["active"][0]
        saved.pop("created_at")
        saved.pop("duration_secs")
        self._write(active=[saved])
        kw = self._edit(message_id=self.msg.id, duration="2h")
        self.assertIn("Güncellendi", kw["embed"].title)
        out = self._read()["active"][0]
        self.assertAlmostEqual(out["end_time"], created + 7200, delta=2)
        self.assertAlmostEqual(out["created_at"], created, delta=2)

    def test_legacy_record_with_fake_id_falls_back_to_now(self):
        rec = self._seed(created_at=None, duration_secs=None)
        saved = self._read()["active"][0]
        saved.pop("created_at")
        saved.pop("duration_secs")
        self._write(active=[saved])
        before = time.time()
        kw = self._edit(duration="1h")
        self.assertIn("Güncellendi", kw["embed"].title)
        out = self._read()["active"][0]
        self.assertGreaterEqual(out["end_time"], before + 3590)
        self.assertLessEqual(out["end_time"], time.time() + 3600)


class TestEditRejections(Base):
    def test_shortening_into_the_past_is_rejected_atomically(self):
        rec = self._seed()  # created 1800s ago; "10m" total already elapsed
        kw = self._edit(duration="10m", prize="Yeni Ödül", winners_count=5)
        self.assertIn("Süre Zaten Doldu", kw["embed"].title)
        self.assertEqual(self._read()["active"][0], rec)  # nothing changed
        self.assertEqual(self.msg.edited, [])

    def test_finished_giveaway_in_history_is_rejected(self):
        rec = self._seed()
        self._write(active=[], history=[rec])
        kw = self._edit(prize="Yeni Ödül")
        self.assertIn("Zaten Sona Erdi", kw["embed"].title)
        self.assertEqual(self._read()["history"][0], rec)
        self.assertEqual(self.msg.edited, [])

    def test_due_but_unswept_giveaway_is_rejected(self):
        rec = self._seed(end_time=time.time() - 5)
        kw = self._edit(prize="Yeni Ödül")
        self.assertIn("Zaten Sona Erdi", kw["embed"].title)
        self.assertEqual(self._read()["active"][0], rec)

    def test_unknown_and_cross_guild_ids_are_not_found(self):
        rec = self._seed()
        kw = self._edit(message_id=987654, prize="X")
        self.assertIn("Bulunamadı", kw["embed"].title)
        other = dict(rec, guild_id=222)
        self._write(active=[other])
        kw = self._edit(prize="X")
        self.assertIn("Bulunamadı", kw["embed"].title)
        self.assertEqual(self._read()["active"][0], other)

    def test_no_fields_shows_usage(self):
        rec = self._seed()
        kw = self._edit()
        self.assertIn("giveaway edit", str(kw["embed"].to_dict()))
        self.assertEqual(self._read()["active"][0], rec)
        self.assertEqual(self.msg.edited, [])

    def test_invalid_winners_empty_prize_and_bad_duration_rejected(self):
        rec = self._seed()
        for kwargs in ({"winners_count": 0}, {"winners_count": 21}, {"prize": "   "}, {"duration": "abc"}):
            self.ctx.sent.clear()
            self._edit(**kwargs)
            self.assertEqual(self._read()["active"][0], rec, kwargs)
            self.assertEqual(self.msg.edited, [], kwargs)

    def test_missing_channel_and_failed_embed_edit_are_atomic(self):
        rec = self._seed()
        self.guild.channels.clear()
        kw = self._edit(prize="Yeni Ödül")
        self.assertIn("Bulunamadı", kw["embed"].title)
        self.assertEqual(self._read()["active"][0], rec)

        self.guild.channels[self.channel.id] = self.channel
        self.msg.fail_edit = True
        kw = self._edit(prize="Yeni Ödül")
        self.assertIn("Başarısız", kw["embed"].title)
        self.assertEqual(self._read()["active"][0], rec)


class TestEditRegistryAndSchema(Base):
    def test_edit_registered_with_owner_gate_and_help(self):
        cog = gw.Giveaways.__new__(gw.Giveaways)
        names = {c.name for c in cog.__cog_commands__}
        self.assertIn("edit", names)
        cmd = gw.Giveaways.giveaway_edit
        self.assertTrue(cmd.checks)  # same kumiho_check("owner") gate as start
        self.assertIsNotNone(cmd.app_command)
        doc = cmd.callback.__doc__ or ""
        self.assertIn("{prefix}giveaway edit", doc)
        self.assertIn("TOTAL", doc)
        self.assertIn("/giveaway list", doc)

    def test_edit_slash_params_and_required_message_id(self):
        async def build():
            bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
            try:
                await bot.add_cog(gw.Giveaways(bot))
                for top in bot.tree.get_commands():
                    if top.name == "giveaway":
                        return {s.name: s for s in top.commands}
                return {}
            finally:
                await bot.close()

        subs = asyncio.run(build())
        self.assertIn("edit", subs)
        by_name = {p.name: p for p in subs["edit"].parameters}
        self.assertEqual(set(by_name), {"message_id", "duration", "winners_count", "prize", "prize_type", "prize_amount"})
        self.assertTrue(by_name["message_id"].required)
        self.assertFalse(by_name["prize"].required)
        self.assertFalse(by_name["prize_type"].required)
        self.assertFalse(by_name["prize_amount"].required)

    def test_create_stores_creation_anchor_fields(self):
        kw = {}
        channel = self.channel

        async def _react(emoji):
            kw["reaction"] = emoji

        async def send_and_react(**send_kw):
            channel.sent.append(send_kw)
            return SimpleNamespace(id=4242, add_reaction=_react)

        channel.send = send_and_react
        msg, end_time = run(
            gw._create_giveaway(self.bot, channel, 111, self.author, 600, "Nitro", 2, loc="tr")
        )
        rec = self._read()["active"][0]
        self.assertEqual(rec["duration_secs"], 600)
        self.assertAlmostEqual(rec["created_at"] + 600, end_time, delta=2)

    def test_edit_locale_keys_full_sentences_in_all_locales(self):
        from core.i18n import t

        keys = [
            "giveaway.edit_done_title", "giveaway.edit_done_body",
            "giveaway.edit_not_found_title", "giveaway.edit_not_found_body",
            "giveaway.edit_finished_title", "giveaway.edit_finished_body",
            "giveaway.edit_past_duration_title", "giveaway.edit_past_duration_body",
            "giveaway.edit_empty_prize_title", "giveaway.edit_empty_prize_body",
            "giveaway.edit_invalid_winners_title", "giveaway.edit_invalid_winners_body",
            "giveaway.edit_failed_title", "giveaway.edit_failed_body",
            "giveaway.field_edit_cmd", "giveaway.edit_usage_line",
        ]
        for loc in ("en", "tr", "de", "fr"):
            for key in keys:
                text = t(key, loc)
                self.assertNotEqual(text, key, (loc, key))  # key exists
                self.assertTrue(text.strip(), (loc, key))
                if key.endswith("_body"):
                    # full-sentence discipline applies to body texts
                    self.assertTrue(text.strip().endswith((".", "!", "…", "`")), (loc, key, text))
        for loc in ("en", "tr", "de", "fr"):
            self.assertLessEqual(len(t("giveaway.param_message_id_edit", loc)), 100, loc)


if __name__ == "__main__":
    unittest.main()
