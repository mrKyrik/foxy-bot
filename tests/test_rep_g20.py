"""GAP-G20 reputation system pin tests.

Scope: pure give/cooldown decisions (self-rep and bot rejection,
rolling daily limit, same-pair window with its exact boundary), the
literal ``+rep`` pattern parsing, threshold-role earning math,
leaderboard ordering (total desc, user id asc tiebreak), real
``Database`` accessor parsing against stubbed fetch/execute, the
``/rep`` command surface over a dict-backed fake DB (give, count,
leaderboard, reward add/remove/list with hierarchy/@everyone/managed
rejections, retroactive sweep, Forbidden logged-never-raised), and
4-language locale parity.
"""
import asyncio
import logging
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord

from Commands.reputation import Reputation
from core import rep as rep_core
from core.database import TABLE_PRIMARY_KEYS, Database


def run(coro):
    return asyncio.run(coro)


def _forbidden():
    resp = SimpleNamespace(status=403, reason="Forbidden", message="Forbidden", code=50013)
    return discord.Forbidden(resp, "Missing Access")


class FakeRole:
    def __init__(self, rid, position=1, name=None, managed=False, is_default=False, guild=None):
        self.id = rid
        self.position = position
        self.name = name or f"role-{rid}"
        self.managed = managed
        self.is_default = is_default
        self.guild = guild
        self.mention = f"<@&{rid}>"


class FakeGuild:
    def __init__(self, gid=999, bot_top=10):
        self.id = gid
        self.me = SimpleNamespace(top_role=SimpleNamespace(position=bot_top))
        self._roles = {}
        self._members = {}

    def add_role(self, role):
        role.guild = self
        self._roles[role.id] = role
        return role

    def get_role(self, rid):
        return self._roles.get(int(rid))

    def add_member(self, member):
        self._members[member.id] = member
        return member

    def get_member(self, mid):
        return self._members.get(int(mid))


class FakeMember:
    def __init__(self, guild, mid=222, name=None, bot=False, roles=()):
        self.id = mid
        self.bot = bot
        self.name = name or f"member-{mid}"
        self.display_name = self.name
        self.guild = guild
        self.mention = f"<@{mid}>"
        self.roles = list(roles)
        self.guild_permissions = SimpleNamespace(manage_guild=True)
        self.add_roles = AsyncMock(side_effect=self._add)
        self.fail_add = None

    async def _add(self, role, **_kwargs):
        if self.fail_add is not None:
            raise self.fail_add
        if role not in self.roles:
            self.roles.append(role)

    def role_ids(self):
        return {str(r.id) for r in self.roles}


class FakeChannel:
    def __init__(self, cid=555):
        self.id = cid
        self.send = AsyncMock()


class FakeDB:
    """Dict-backed mirror of the real Database rep accessors."""

    def __init__(self):
        self.events = []  # (giver_id, target_id, given_at_epoch)
        self.rewards = {}  # min_rep -> role_id (str)

    async def record_rep(self, guild_id, giver_id, target_id, given_at_epoch):
        self.events.append((str(giver_id), str(target_id), int(given_at_epoch)))

    async def get_rep_total(self, guild_id, user_id):
        return sum(1 for _g, t, _e in self.events if t == str(user_id))

    async def get_rep_given_count(self, guild_id, giver_id, since_epoch):
        return sum(
            1 for g, _t, e in self.events
            if g == str(giver_id) and e >= int(since_epoch)
        )

    async def get_last_rep_at(self, guild_id, giver_id, target_id):
        stamps = [
            e for g, t, e in self.events
            if g == str(giver_id) and t == str(target_id)
        ]
        return max(stamps) if stamps else None

    async def get_rep_leaderboard(self, guild_id, limit=10):
        totals = {}
        for _g, t, _e in self.events:
            totals[t] = totals.get(t, 0) + 1
        return rep_core.sort_leaderboard(list(totals.items()))[:limit]

    async def set_rep_reward(self, guild_id, min_rep, role_id):
        self.rewards[int(min_rep)] = str(role_id)

    async def remove_rep_reward(self, guild_id, min_rep):
        return self.rewards.pop(int(min_rep), None) is not None

    async def get_rep_rewards(self, guild_id):
        return [(k, self.rewards[k]) for k in sorted(self.rewards)]


def fake_ctx(guild, db, author, *, manage=True):
    ctx = SimpleNamespace()
    ctx.guild = guild
    author.guild_permissions = SimpleNamespace(manage_guild=manage)
    ctx.author = author
    ctx.bot = SimpleNamespace(db=db)
    ctx.interaction = None
    ctx.send = AsyncMock()
    return ctx


def sent_text(send_mock):
    if not send_mock.call_args_list:
        return ""
    args, kwargs = send_mock.call_args_list[-1]
    if kwargs.get("embed") is not None:
        embed = kwargs["embed"]
        return (embed.title or "") + "\n" + (embed.description or "")
    return args[0] if args else ""


NOW = 1_800_000_000


class RepWorld(unittest.TestCase):
    def setUp(self):
        self.guild = FakeGuild()
        self.giver = self.guild.add_member(FakeMember(self.guild, 111, "giver"))
        self.target = self.guild.add_member(FakeMember(self.guild, 222, "target"))
        self.role = self.guild.add_role(FakeRole(501, position=2))
        self.db = FakeDB()
        self.bot = SimpleNamespace(db=self.db)
        self.cog = Reputation(self.bot)
        self.clock = [NOW]
        self.cog.now_fn = lambda: self.clock[0]

    def ctx(self, author=None, *, manage=True):
        return fake_ctx(self.guild, self.db, author or self.giver, manage=manage)

    def give(self, giver, target, ctx=None):
        run(self.cog.rep_group.callback(self.cog, ctx or self.ctx(giver), target))


class TestPureDecisions(unittest.TestCase):
    def test_self_rep_rejected_mixed_types(self):
        self.assertEqual(rep_core.decide_rep(giver_id=111, target_id="111"), "self")
        self.assertEqual(rep_core.decide_rep(giver_id=None, target_id=222), "self")

    def test_bot_target_rejected(self):
        self.assertEqual(
            rep_core.decide_rep(giver_id=1, target_id=2, target_is_bot=True), "bot"
        )

    def test_daily_limit_boundary(self):
        self.assertEqual(
            rep_core.decide_rep(giver_id=1, target_id=2, daily_given_count=4), "ok"
        )
        self.assertEqual(
            rep_core.decide_rep(giver_id=1, target_id=2, daily_given_count=5),
            "daily_limit",
        )

    def test_same_pair_window_and_exact_boundary(self):
        self.assertEqual(
            rep_core.decide_rep(giver_id=1, target_id=2, seconds_since_last_pair=100),
            "same_target_cooldown",
        )
        self.assertEqual(
            rep_core.decide_rep(
                giver_id=1, target_id=2,
                seconds_since_last_pair=rep_core.SAME_TARGET_COOLDOWN_SECONDS,
            ),
            "ok",
        )
        self.assertEqual(
            rep_core.decide_rep(giver_id=1, target_id=2, seconds_since_last_pair=None),
            "ok",
        )

    def test_daily_limit_checked_before_pair_window(self):
        verdict = rep_core.decide_rep(
            giver_id=1, target_id=2, daily_given_count=99,
            seconds_since_last_pair=1,
        )
        self.assertEqual(verdict, "daily_limit")

    def test_parse_plus_rep(self):
        self.assertEqual(rep_core.parse_plus_rep("+rep <@123> thanks"), "123")
        self.assertEqual(rep_core.parse_plus_rep("+rep <@!42>"), "42")
        self.assertEqual(rep_core.parse_plus_rep("+rep"), "")
        self.assertEqual(rep_core.parse_plus_rep("+rep no mention here"), "")
        self.assertIsNone(rep_core.parse_plus_rep("+reputation <@1>"))
        self.assertIsNone(rep_core.parse_plus_rep("f.rep <@1>"))
        self.assertIsNone(rep_core.parse_plus_rep("just chatting"))
        self.assertIsNone(rep_core.parse_plus_rep(None))
        self.assertIsNone(rep_core.parse_plus_rep(123))

    def test_earned_and_next_reward(self):
        rewards = [(5, "501"), (10, "502"), (20, "503")]
        self.assertEqual(rep_core.earned_role_ids(10, rewards), ["501", "502"])
        self.assertEqual(
            rep_core.earned_role_ids(10, rewards, held_role_ids={"501"}), ["502"]
        )
        self.assertEqual(rep_core.earned_role_ids(4, rewards), [])
        self.assertEqual(rep_core.next_reward(10, rewards), (20, "503"))
        self.assertIsNone(rep_core.next_reward(20, rewards))

    def test_leaderboard_sort_tiebreak(self):
        rows = [("9", 5), ("3", 5), ("7", 9), ("1", 0)]
        self.assertEqual(
            rep_core.sort_leaderboard(rows),
            [("7", 9), ("3", 5), ("9", 5), ("1", 0)],
        )


class TestGiveFlow(RepWorld):
    def test_give_ok_records_and_reports_total(self):
        ctx = self.ctx()
        self.give(self.giver, self.target, ctx)
        self.assertEqual(self.db.events, [("111", "222", NOW)])
        text = sent_text(ctx.send)
        self.assertIn("<@222>", text)
        self.assertIn("1", text)

    def test_self_rep_rejected_no_event(self):
        ctx = self.ctx()
        self.give(self.giver, self.giver, ctx)
        self.assertEqual(self.db.events, [])
        self.assertIn("<@111>", sent_text(ctx.send))

    def test_bot_target_rejected_no_event(self):
        bot_member = self.guild.add_member(FakeMember(self.guild, 999, "botty", bot=True))
        ctx = self.ctx()
        self.give(self.giver, bot_member, ctx)
        self.assertEqual(self.db.events, [])
        self.assertTrue(sent_text(ctx.send))

    def test_same_target_cooldown_then_boundary_allowed(self):
        self.give(self.giver, self.target)
        self.clock[0] = NOW + 3600
        ctx = self.ctx()
        self.give(self.giver, self.target, ctx)
        self.assertEqual(len(self.db.events), 1)  # blocked inside the window
        self.assertIn("<@222>", sent_text(ctx.send))
        self.clock[0] = NOW + rep_core.SAME_TARGET_COOLDOWN_SECONDS
        self.give(self.giver, self.target)
        self.assertEqual(len(self.db.events), 2)  # exact boundary allowed

    def test_daily_limit_blocks_sixth_gift(self):
        targets = [
            self.guild.add_member(FakeMember(self.guild, 300 + i, f"t{i}"))
            for i in range(6)
        ]
        for target in targets[:5]:
            self.give(self.giver, target)
        self.assertEqual(len(self.db.events), 5)
        ctx = self.ctx()
        self.give(self.giver, targets[5], ctx)
        self.assertEqual(len(self.db.events), 5)  # sixth gift refused
        self.assertIn("<@305>", sent_text(ctx.send))

    def test_threshold_role_granted_once_at_total(self):
        run(self.db.set_rep_reward(999, 2, 501))
        other = self.guild.add_member(FakeMember(self.guild, 333, "other"))
        self.give(self.giver, self.target)
        self.assertEqual(self.target.role_ids(), set())
        ctx = self.ctx(other)
        self.give(other, self.target, ctx)
        self.assertEqual(self.target.role_ids(), {"501"})
        self.assertIn("<@&501>", sent_text(ctx.send))
        # A later gift does not re-grant a role already held.
        calls_before = self.target.add_roles.await_count
        third = self.guild.add_member(FakeMember(self.guild, 444, "third"))
        self.give(third, self.target)
        self.assertEqual(self.target.add_roles.await_count, calls_before)

    def test_hierarchy_role_skipped_and_logged(self):
        top_role = self.guild.add_role(FakeRole(502, position=10))  # == bot top
        run(self.db.set_rep_reward(999, 1, 502))
        ctx = self.ctx()
        with self.assertLogs("Commands.reputation", level="WARNING") as cm:
            self.give(self.giver, self.target, ctx)
        self.assertIn("502", "\n".join(cm.output))
        self.assertEqual(self.target.role_ids(), set())
        self.assertEqual(len(self.db.events), 1)  # the rep itself still landed

    def test_forbidden_grant_logged_rep_still_lands(self):
        run(self.db.set_rep_reward(999, 1, 501))
        self.target.fail_add = _forbidden()
        with self.assertLogs("Commands.reputation", level="WARNING") as cm:
            self.give(self.giver, self.target)
        self.assertIn("501", "\n".join(cm.output))
        self.assertEqual(len(self.db.events), 1)
        self.assertEqual(self.target.role_ids(), set())

    def test_count_shows_total_and_next_reward(self):
        run(self.db.set_rep_reward(999, 5, 501))
        self.give(self.giver, self.target)
        ctx = self.ctx()
        run(self.cog.rep_count.callback(self.cog, ctx, self.target))
        text = sent_text(ctx.send)
        self.assertIn("target", text)
        self.assertIn("<@&501>", text)  # next threshold role is named

    def test_bare_rep_shows_own_count(self):
        self.give(self.giver, self.target)
        other = self.guild.add_member(FakeMember(self.guild, 333, "downvoted"))
        ctx = self.ctx(other)
        run(self.cog.rep_group.callback(self.cog, ctx))
        self.assertIn("downvoted", sent_text(ctx.send))

    def test_leaderboard_ordering(self):
        a = self.guild.add_member(FakeMember(self.guild, 900, "zeta"))
        b = self.guild.add_member(FakeMember(self.guild, 800, "alpha"))
        c = self.guild.add_member(FakeMember(self.guild, 700, "mid"))
        for giver_id, target_id in ((1, 900), (2, 900), (3, 800), (4, 800), (5, 700)):
            run(self.db.record_rep(999, giver_id, target_id, NOW))
        self.assertIsNotNone(a and b and c)
        ctx = self.ctx()
        run(self.cog.rep_leaderboard.callback(self.cog, ctx))
        text = sent_text(ctx.send)
        # Equal totals (2 rep each) break by user id ascending: 800 before 900.
        self.assertLess(text.index("alpha"), text.index("zeta"))
        self.assertLess(text.index("zeta"), text.index("mid"))

    def test_leaderboard_empty_state(self):
        ctx = self.ctx()
        run(self.cog.rep_leaderboard.callback(self.cog, ctx))
        self.assertTrue(sent_text(ctx.send))


class TestPlusRepListener(RepWorld):
    def _message(self, content, author=None, guild="guild"):
        channel = FakeChannel()
        message = SimpleNamespace(
            content=content,
            author=author or self.giver,
            guild=self.guild if guild == "guild" else guild,
            channel=channel,
        )
        return message, channel

    def test_plus_rep_gives_rep(self):
        message, channel = self._message("+rep <@222> nice help")
        run(self.cog.on_message(message))
        self.assertEqual(self.db.events, [("111", "222", NOW)])
        self.assertTrue(sent_text(channel.send))

    def test_plus_rep_self_rejected(self):
        message, channel = self._message("+rep <@111>")
        run(self.cog.on_message(message))
        self.assertEqual(self.db.events, [])
        self.assertTrue(sent_text(channel.send))

    def test_plus_rep_without_mention_sends_usage_no_event(self):
        message, channel = self._message("+rep")
        run(self.cog.on_message(message))
        self.assertEqual(self.db.events, [])
        self.assertTrue(sent_text(channel.send))

    def test_plus_rep_unknown_member_no_event(self):
        message, channel = self._message("+rep <@424242>")
        run(self.cog.on_message(message))
        self.assertEqual(self.db.events, [])
        self.assertTrue(sent_text(channel.send))

    def test_lookalike_and_plain_messages_ignored(self):
        for content in ("+reputation <@222>", "thanks a lot", "f.rep <@222>"):
            message, channel = self._message(content)
            run(self.cog.on_message(message))
            channel.send.assert_not_awaited()
        self.assertEqual(self.db.events, [])

    def test_bot_author_and_dm_ignored(self):
        bot_author = FakeMember(self.guild, 111, "giver", bot=True)
        message, channel = self._message("+rep <@222>", author=bot_author)
        run(self.cog.on_message(message))
        channel.send.assert_not_awaited()
        message2, channel2 = self._message("+rep <@222>", guild=None)
        run(self.cog.on_message(message2))
        channel2.send.assert_not_awaited()
        self.assertEqual(self.db.events, [])


class TestRewardAdmin(RepWorld):
    def _add(self, ctx, threshold, role):
        run(self.cog.rep_reward_add.callback(self.cog, ctx, threshold, role))

    def test_add_ok_and_retroactive_sweep(self):
        run(self.db.record_rep(999, 111, 222, NOW))
        run(self.db.record_rep(999, 333, 222, NOW))
        ctx = self.ctx()
        self._add(ctx, 2, self.role)
        self.assertEqual(await_rewards(self.db), [(2, "501")])
        self.assertEqual(self.target.role_ids(), {"501"})  # swept immediately
        self.assertIn("<@&501>", sent_text(ctx.send))

    def test_add_missing_and_invalid_threshold(self):
        ctx = self.ctx()
        self._add(ctx, None, self.role)
        self._add(ctx, 0, self.role)
        self.assertEqual(await_rewards(self.db), [])

    def test_add_rejects_hierarchy_everyone_managed_foreign(self):
        everywhere = self.guild.add_role(FakeRole(999, position=1, is_default=True))
        managed = self.guild.add_role(FakeRole(601, position=1, managed=True))
        top = self.guild.add_role(FakeRole(602, position=10))
        other_guild = FakeGuild(888)
        foreign = other_guild.add_role(FakeRole(603, position=1))
        ctx = self.ctx()
        with self.assertLogs("Commands.reputation", level="WARNING"):
            self._add(ctx, 5, top)
        self._add(ctx, 5, everywhere)
        self._add(ctx, 5, managed)
        self._add(ctx, 5, foreign)
        self.assertEqual(await_rewards(self.db), [])

    def test_remove_and_not_defined(self):
        ctx = self.ctx()
        self._add(ctx, 3, self.role)
        run(self.cog.rep_reward_remove.callback(self.cog, ctx, 3))
        self.assertEqual(await_rewards(self.db), [])
        run(self.cog.rep_reward_remove.callback(self.cog, ctx, 3))
        self.assertTrue(sent_text(ctx.send))  # not-defined reported, no crash

    def test_list_rewards(self):
        ctx = self.ctx()
        self._add(ctx, 3, self.role)
        run(self.cog.rep_reward_list.callback(self.cog, ctx))
        text = sent_text(ctx.send)
        self.assertIn("3", text)
        self.assertIn("<@&501>", text)

    def test_no_permission_rejected(self):
        ctx = self.ctx(manage=False)
        self._add(ctx, 3, self.role)
        self.assertEqual(await_rewards(self.db), [])
        self.assertTrue(sent_text(ctx.send))


def await_rewards(db):
    return run(db.get_rep_rewards(999))


class TestDatabaseAccessors(unittest.TestCase):
    def _db(self):
        return Database.__new__(Database)

    def test_pk_map_entries(self):
        self.assertEqual(
            TABLE_PRIMARY_KEYS["rep_events"],
            ["guild_id", "giver_id", "target_id", "given_at_epoch"],
        )
        self.assertEqual(TABLE_PRIMARY_KEYS["rep_rewards"], ["guild_id", "min_rep"])

    def test_record_and_reads_sql_shape(self):
        db = self._db()
        calls = []

        async def _execute(query, *args):
            calls.append((query, args))
            return SimpleNamespace(rowcount=1)

        db.execute = _execute
        run(db.record_rep(999, 111, 222, NOW))
        self.assertIn("INSERT INTO rep_events", calls[0][0])
        self.assertEqual(calls[0][1], ("999", "111", "222", NOW))

        db.fetchone = AsyncMock(return_value={"rep_total": 7})
        self.assertEqual(run(db.get_rep_total(999, 222)), 7)
        db.fetchone = AsyncMock(return_value=(3,))
        self.assertEqual(run(db.get_rep_given_count(999, 111, NOW - 10)), 3)
        db.fetchone = AsyncMock(return_value={"last_at": NOW})
        self.assertEqual(run(db.get_last_rep_at(999, 111, 222)), NOW)
        db.fetchone = AsyncMock(return_value={"last_at": None})
        self.assertIsNone(run(db.get_last_rep_at(999, 111, 222)))

    def test_leaderboard_and_reward_rows(self):
        db = self._db()
        db.fetchall = AsyncMock(return_value=[
            {"target_id": 222, "rep_total": 9}, ("111", 4),
        ])
        self.assertEqual(
            run(db.get_rep_leaderboard(999, limit=10)), [("222", 9), ("111", 4)]
        )
        query = db.fetchall.call_args[0][0]
        self.assertIn("GROUP BY target_id", query)
        self.assertIn("ORDER BY rep_total DESC, target_id ASC", query)

        db.fetchall = AsyncMock(return_value=[(5, 501), {"min_rep": 10, "role_id": "502"}])
        self.assertEqual(run(db.get_rep_rewards(999)), [(5, "501"), (10, "502")])

        calls = []

        async def _execute(query, *args):
            calls.append((query, args))
            return SimpleNamespace(rowcount=1)

        db.execute = _execute
        run(db.set_rep_reward(999, 5, 501))
        self.assertIn("INSERT OR REPLACE INTO rep_rewards", calls[0][0])
        self.assertTrue(run(db.remove_rep_reward(999, 5)))
        self.assertIn("DELETE FROM rep_rewards", calls[-1][0])

    def test_ensure_swallows_00955_never_raises(self):
        db = self._db()
        ddl = []

        async def _execute(query, *args):
            ddl.append(query)
            if "rep_events" in query:
                raise Exception("ORA-00955: name is already used by existing object")
            return SimpleNamespace(rowcount=0)

        db.execute = _execute
        run(db._ensure_rep_tables())  # must not raise
        self.assertEqual(len(ddl), 2)
        self.assertTrue(any("rep_events" in q for q in ddl))
        self.assertTrue(any("rep_rewards" in q for q in ddl))

        async def _boom(query, *args):
            raise Exception("connection lost")

        db.execute = _boom
        with self.assertLogs("core.database", level="ERROR"):
            run(db._ensure_rep_tables())  # logged, still no raise


class TestLocales(unittest.TestCase):
    def test_rep_key_parity_alpha_and_placeholders(self):
        import json
        import re

        base = None
        en_block = None
        for lang in ("en", "tr", "de", "fr"):
            with open(f"locales/{lang}.json", encoding="utf-8") as fh:
                data = json.load(fh)
            block = data["rep"]
            self.assertEqual(list(block), sorted(block), lang)
            for sub in ("count", "leaderboard", "reward"):
                self.assertEqual(
                    list(block[sub]), sorted(block[sub]), (lang, sub)
                )
            flat = {}

            def _flatten(node, prefix=""):
                for key, value in node.items():
                    name = f"{prefix}.{key}" if prefix else key
                    if isinstance(value, dict):
                        _flatten(value, name)
                    else:
                        flat[name] = value

            _flatten(block)
            if base is None:
                base = set(flat)
                en_block = flat
            self.assertEqual(set(flat), base, lang)
            for key, value in flat.items():
                self.assertEqual(
                    sorted(re.findall(r"\{(\w+)\}", value)),
                    sorted(re.findall(r"\{(\w+)\}", en_block[key])),
                    (lang, key),
                )


if __name__ == "__main__":
    unittest.main()
