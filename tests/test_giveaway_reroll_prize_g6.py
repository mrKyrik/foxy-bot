"""GAP-B1 (G6): giveaway reroll exclusion, coin/XP prize types, status lock.

Pins:
- Reroll never re-picks a past winner (draw winners + earlier reroll
  winners are excluded); when the pool is exhausted the command answers
  with `reroll_pool_empty_*` and changes nothing.
- A coin/XP prize is paid exactly once per winner through the existing
  Economy (`add_wallet`) / Leveling (`_apply_xp_delta`) helpers; the
  `paid_winners` list makes repeat attempts no-ops, and a failed payment
  is not marked paid.
- Legacy records without prize fields stay text-only and unchanged.
- Status lock: edit/end on a finished giveaway are rejected, reroll on
  a still-active one is rejected.

Run: python -m unittest tests.test_giveaway_reroll_prize_g6 -v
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
from core.i18n import t  # noqa: E402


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
    def __init__(self, mid=555, entrants=()):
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
    def __init__(self, gid=111):
        self.id = gid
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
        self.eco = SimpleNamespace(add_wallet=mock.AsyncMock())
        self.leveling = SimpleNamespace(_apply_xp_delta=mock.AsyncMock(return_value=(500, 2)))
        cogs = {"Economy": self.eco, "Leveling": self.leveling}
        self.bot = SimpleNamespace(
            user=None,
            db=None,
            get_guild=lambda gid: self.guild if gid == self.guild.id else None,
            get_cog=lambda name: cogs.get(name),
        )

        async def wait_until_ready():
            return None

        self.bot.wait_until_ready = wait_until_ready
        self.cog = gw.Giveaways.__new__(gw.Giveaways)
        self.cog.bot = self.bot
        self.author = make_user(42)
        self.ctx = FakeCtx(self.bot, self.author, self.channel, self.guild)

    def tearDown(self):
        gw.DB_FILE = self._orig_db_file
        self._tmpdir.cleanup()

    def _record(self, **overrides):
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
        return rec

    def _seed(self, active=(), history=()):
        gw.DB_FILE.write_text(
            json.dumps({"active": list(active), "history": list(history)}),
            encoding="utf-8",
        )

    def _read(self):
        return json.loads(gw.DB_FILE.read_text(encoding="utf-8"))

    def _embed(self):
        return self.ctx.sent[-1]["embed"]


class TestPureHelpers(Base):
    def test_normalize_prize_type(self):
        self.assertEqual(gw.normalize_prize_type(None), "text")
        self.assertEqual(gw.normalize_prize_type(""), "text")
        self.assertEqual(gw.normalize_prize_type("COIN"), "coins")
        self.assertEqual(gw.normalize_prize_type("xp"), "xp")
        self.assertIsNone(gw.normalize_prize_type("gold"))

    def test_prize_spec_legacy_record_is_text_zero(self):
        self.assertEqual(gw.prize_spec({"prize": "Nitro"}), ("text", 0))
        self.assertEqual(gw.prize_spec({"prize_type": "coins", "prize_amount": 250}), ("coins", 250))
        self.assertEqual(gw.prize_spec({"prize_type": "text", "prize_amount": 250}), ("text", 0))
        self.assertEqual(gw.prize_spec({"prize_type": "bogus", "prize_amount": "x"}), ("text", 0))

    def test_reroll_pool_excludes_past_winners_and_duplicates(self):
        users = [make_user(1001), make_user(1002), make_user(1002), make_user(1003)]
        pool = gw.reroll_pool(users, {"winners": [1001]})
        self.assertEqual([u.id for u in pool], [1002, 1003])

    def test_parse_prize_bonus(self):
        self.assertEqual(gw.parse_prize_bonus(""), ("text", 0))
        self.assertEqual(gw.parse_prize_bonus(None), ("text", 0))
        self.assertEqual(gw.parse_prize_bonus("coins:500"), ("coins", 500))
        self.assertEqual(gw.parse_prize_bonus("XP:250"), ("xp", 250))
        self.assertEqual(gw.parse_prize_bonus("500 coins"), ("coins", 500))
        self.assertEqual(gw.parse_prize_bonus("250 xp"), ("xp", 250))
        self.assertIsNone(gw.parse_prize_bonus("coins:0"))
        self.assertIsNone(gw.parse_prize_bonus("gold"))
        self.assertIsNone(gw.parse_prize_bonus("coins:abc"))


class TestRerollExclusion(Base):
    def _seed_history(self, entrants, **gw_overrides):
        self.channel.msg = FakeMsg(entrants=entrants)
        rec = self._record(**gw_overrides)
        self._seed(history=[rec])
        return rec

    def _reroll(self, message_id=555):
        run(self.cog.giveaway_reroll.callback(self.cog, self.ctx, message_id))

    def test_reroll_never_repicks_past_winner(self):
        # 1002 already won the draw; only 1003/1004 may be picked.
        self._seed_history(
            [make_user(1002), make_user(1003), make_user(1004), make_user(1002)],
            winners=[1002],
        )
        with mock.patch.object(gw.random, "choice", wraps=gw.random.choice) as choice:
            self._reroll()
        picked = choice.call_args[0][0]
        self.assertNotIn(1002, [u.id for u in picked])
        winner_id = self._read()["history"][0]["winners"][-1]
        self.assertIn(winner_id, (1003, 1004))
        self.assertEqual(self._read()["history"][0]["winners"][0], 1002)

    def test_reroll_pool_exhausted_is_clear_error_and_changes_nothing(self):
        self._seed_history([make_user(1002)], winners=[1002])
        self._reroll()
        embed = self._embed()
        self.assertEqual(embed.title, t("giveaway.reroll_pool_empty_title", "tr"))
        self.assertIn(t("giveaway.reroll_pool_empty_body", "tr", message_id=555), embed.description)
        self.assertEqual(self._read()["history"][0]["winners"], [1002])
        self.assertEqual(self.channel.sent, [])  # no winner announcement

    def test_second_reroll_excludes_first_reroll_winner_too(self):
        self._seed_history([make_user(1001), make_user(1002), make_user(1003)], winners=[1001])
        self._reroll()
        first = self._read()["history"][0]["winners"][-1]
        self.assertIn(first, (1002, 1003))
        run(self.cog.giveaway_reroll.callback(self.cog, self.ctx, 555))
        winners = self._read()["history"][0]["winners"]
        other = 1003 if first == 1002 else 1002
        self.assertEqual(winners, [1001, first, other])

    def test_legacy_history_without_winners_rerolls_from_all_entrants(self):
        self._seed_history([make_user(1001), make_user(1002)])
        self._reroll()
        winners = self._read()["history"][0]["winners"]
        self.assertEqual(len(winners), 1)
        self.assertIn(winners[0], (1001, 1002))


class TestPrizePayment(Base):
    def test_pay_prize_once_is_idempotent(self):
        record = self._record(prize_type="coins", prize_amount=500)
        paid = run(gw._pay_prize_once(self.bot, record, [1002]))
        self.assertEqual(paid, [1002])
        paid_again = run(gw._pay_prize_once(self.bot, record, [1002]))
        self.assertEqual(paid_again, [])
        self.eco.add_wallet.assert_awaited_once_with(111, 1002, 500)
        self.assertEqual(record["paid_winners"], [1002])

    def test_xp_prize_pays_through_leveling_helper(self):
        record = self._record(prize_type="xp", prize_amount=250)
        paid = run(gw._pay_prize_once(self.bot, record, [1002]))
        self.assertEqual(paid, [1002])
        self.leveling._apply_xp_delta.assert_awaited_once_with("111", "1002", 250)

    def test_failed_payment_is_not_marked_paid(self):
        self.eco.add_wallet = mock.AsyncMock(side_effect=RuntimeError("db down"))
        record = self._record(prize_type="coins", prize_amount=500)
        paid = run(gw._pay_prize_once(self.bot, record, [1002]))
        self.assertEqual(paid, [])
        self.assertEqual(record.get("paid_winners"), [])

    def test_text_prize_never_pays(self):
        record = self._record()
        paid = run(gw._pay_prize_once(self.bot, record, [1002]))
        self.assertEqual(paid, [])
        self.eco.add_wallet.assert_not_called()
        self.leveling._apply_xp_delta.assert_not_called()

    def test_end_pays_each_winner_once(self):
        entrants = [make_user(1002), make_user(1003)]
        self.channel.msg = FakeMsg(entrants=entrants)
        record = self._record(prize_type="coins", prize_amount=500, winners_count=2)
        self._seed(active=[record])
        data = gw._load()
        run(self.cog._end_giveaway(data["active"][0], data))
        self.assertEqual(sorted(data["history"][0]["winners"]), [1002, 1003])
        self.assertEqual(sorted(data["history"][0]["paid_winners"]), [1002, 1003])
        self.assertEqual(self.eco.add_wallet.await_count, 2)
        # A repeat payment attempt for the same winners pays nobody again.
        again = run(gw._pay_prize_once(self.bot, data["history"][0], [1002, 1003]))
        self.assertEqual(again, [])
        self.assertEqual(self.eco.add_wallet.await_count, 2)

    def test_reroll_pays_new_winner_once(self):
        entrants = [make_user(1002), make_user(1003)]
        self.channel.msg = FakeMsg(entrants=entrants)
        record = self._record(
            prize_type="xp", prize_amount=250, winners=[1002], paid_winners=[1002]
        )
        self._seed(history=[record])
        run(self.cog.giveaway_reroll.callback(self.cog, self.ctx, 555))
        saved = self._read()["history"][0]
        self.assertEqual(saved["winners"], [1002, 1003])
        self.assertEqual(saved["paid_winners"], [1002, 1003])
        self.leveling._apply_xp_delta.assert_awaited_once_with("111", "1003", 250)

    def test_legacy_end_records_winners_without_payment(self):
        entrants = [make_user(1002)]
        self.channel.msg = FakeMsg(entrants=entrants)
        self._seed(active=[self._record()])
        data = gw._load()
        run(self.cog._end_giveaway(data["active"][0], data))
        self.assertEqual(data["history"][0]["winners"], [1002])
        self.assertNotIn("paid_winners", data["history"][0])
        self.eco.add_wallet.assert_not_called()
        self.leveling._apply_xp_delta.assert_not_called()


class TestStartValidation(Base):
    def _start(self, **kw):
        # ctx.channel.send returns the announcement; keep the record in memory.
        self.channel.send = mock.AsyncMock(return_value=SimpleNamespace(id=777, add_reaction=mock.AsyncMock()))
        defaults = dict(duration="10m", prize="Nitro")
        defaults.update(kw)
        run(self.cog.giveaway_start.callback(self.cog, self.ctx, **defaults))
        return self.ctx.sent[-1]["embed"] if self.ctx.sent else None

    def test_coin_prize_requires_positive_amount(self):
        embed = self._start(prize_type="coins", prize_amount=0)
        self.assertEqual(embed.title, t("giveaway.prize_amount_invalid_title", "tr"))
        self.assertFalse(gw.DB_FILE.exists())

    def test_invalid_prize_type_rejected(self):
        embed = self._start(prize_type="gold", prize_amount=100)
        self.assertEqual(embed.title, t("giveaway.prize_type_invalid_title", "tr"))
        self.assertFalse(gw.DB_FILE.exists())

    def test_coin_prize_record_carries_type_and_amount(self):
        self._start(prize_type="coins", prize_amount=500)
        saved = self._read()
        self.assertEqual(saved["active"][0]["prize_type"], "coins")
        self.assertEqual(saved["active"][0]["prize_amount"], 500)


class TestStatusLock(Base):
    """Finished giveaway: edit/end rejected, reroll allowed. Active: reroll rejected."""

    def test_edit_finished_giveaway_rejected(self):
        self._seed(history=[self._record(winners=[1002])])
        run(self.cog.giveaway_edit.callback(self.cog, self.ctx, 555, prize="New"))
        embed = self._embed()
        self.assertEqual(embed.title, t("giveaway.edit_finished_title", "tr"))
        self.assertEqual(self._read()["history"][0]["prize"], "Nitro")

    def test_end_finished_giveaway_rejected(self):
        record = self._record(winners=[1002])
        self._seed(history=[record])
        run(self.cog.giveaway_end.callback(self.cog, self.ctx, 555))
        embed = self._embed()
        self.assertEqual(embed.title, t("giveaway.end_not_found_title", "tr"))
        saved = self._read()
        self.assertEqual(saved["history"][0]["winners"], [1002])
        self.assertEqual(saved["active"], [])

    def test_reroll_active_giveaway_rejected(self):
        self._seed(active=[self._record()])
        run(self.cog.giveaway_reroll.callback(self.cog, self.ctx, 555))
        embed = self._embed()
        self.assertEqual(embed.title, t("giveaway.reroll_still_active_title", "tr"))
        self.assertEqual(len(self._read()["active"]), 1)

    def test_edit_active_giveaway_can_set_coin_prize(self):
        msg = FakeMsg()
        msg.embeds = [SimpleNamespace(
            footer=SimpleNamespace(text="Kumiho • Çekiliş Sistemi • Ev sahibi: <@42>"),
            fields=[],
        )]
        self.channel.msg = msg
        self._seed(active=[self._record()])
        run(self.cog.giveaway_edit.callback(
            self.cog, self.ctx, 555, prize_type="coins", prize_amount=750))
        saved = self._read()["active"][0]
        self.assertEqual(saved["prize_type"], "coins")
        self.assertEqual(saved["prize_amount"], 750)


class TestLocales(Base):
    def test_new_keys_exist_in_all_locales_with_same_placeholders(self):
        keys = (
            "param_prize_type", "param_prize_amount",
            "prize_type_text", "prize_type_coins", "prize_type_xp",
            "prize_type_invalid_title", "prize_type_invalid_body",
            "prize_amount_invalid_title", "prize_amount_invalid_body",
            "prize_bonus_coins", "prize_bonus_xp",
            "reroll_pool_empty_title", "reroll_pool_empty_body",
            "modal_prize_bonus_label", "modal_prize_bonus_placeholder",
        )
        for loc in ("tr", "en", "de", "fr"):
            with open(os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8") as fh:
                giveaway = json.load(fh)["giveaway"]
            for key in keys:
                self.assertTrue(giveaway.get(key, "").strip(), (loc, key))
            self.assertIn("{amount}", giveaway["prize_bonus_coins"], loc)
            self.assertIn("{amount}", giveaway["prize_bonus_xp"], loc)
            self.assertIn("{message_id}", giveaway["reroll_pool_empty_body"], loc)


if __name__ == "__main__":
    unittest.main()
