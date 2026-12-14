"""FLOW-NIGHT-4 owner-visible observability pin tests.

Scope: counter derivation from audit rows (raw and SQL-grouped) under
red-team flood patterns (RES-1 §5 R3/R9/R16 shapes: denial storms must
not inflate fires), recent-limit clamping, notice rate limiting
(breaker trip + kill-switch flood coalesce to one notice), mod-log /
owner-DM notice destinations, the Manage-Server gate on the new
``son``/``istatistik`` surfaces, and the DB read-query shapes.
All Discord objects are fakes; no live gateway is touched.
"""
import asyncio
import logging
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

import discord  # noqa: E402

from Commands.flows import Flows  # noqa: E402
from core import flows as fc  # noqa: E402
from core.database import Database  # noqa: E402


def run(coro):
    return asyncio.run(coro)


GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
ROLE_ID = "900000000000000010"
MODLOG_ID = "900000000000000030"


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def make_rule(**overrides):
    rule = {
        "id": "rule-1", "name": "L15 reward", "event_type": "level_up",
        "conditions": [{"kind": "level_at_least", "level": 15}],
        "actions": [{"kind": "grant_role", "role_id": ROLE_ID}],
        "state": "enabled", "created_by": OWNER_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "tier": "L1",
        "version": "v1", "cooldown_seconds": 0,
    }
    rule.update(overrides)
    return rule


def make_event(**overrides):
    event = {
        "type": "level_up", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(), "channel_id": None,
        "level": 15, "old_level": 14, "trace_id": "t-1", "depth": 0,
        "origin": "user",
        "values": {"user_id": ACTOR_ID, "user_name": "Actor",
                   "server_name": "Server", "level": 15},
    }
    event.update(overrides)
    return event


class FakeObsDB:
    """FakeDB with the observability read accessors over stored audit rows."""

    def __init__(self, rules=(), audit=(), mod_channel=None):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.audit = [dict(a) for a in audit]
        self.mod_channel = mod_channel

    async def get_flow_rules(self, guild_id, states=None):
        rows = list(self.rules.values())
        if states:
            rows = [r for r in rows if r["state"] in states]
        return [dict(r) for r in rows]

    async def get_flow_rule(self, guild_id, rule_id):
        row = self.rules.get(str(rule_id))
        return dict(row) if row else None

    async def get_flow_rule_by_name(self, guild_id, name):
        for row in self.rules.values():
            if row.get("name") == name:
                return dict(row)
        return None

    async def record_flow_execution(self, guild_id, row):
        self.audit.append(dict(row))

    async def count_flow_executions_today(self, guild_id):
        return 0

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return sum(1 for a in self.audit
                   if a.get("outcome") == "dry_run" and a.get("rule_id") == rule_id)

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules[str(rule_id)] = dict(record)

    async def fetchone(self, sql, *params):
        if self.mod_channel:
            return {"mod_channel": self.mod_channel}
        return None

    async def get_recent_flow_executions(self, guild_id, limit=10, rule_id=None):
        rows = list(reversed(self.audit))
        if rule_id:
            rows = [r for r in rows if str(r.get("rule_id")) == str(rule_id)]
        return rows[:fc.clamp_recent_limit(limit)]

    async def get_flow_rule_counters(self, guild_id, rule_id=None):
        grouped = {}
        for row in self.audit:
            if rule_id and str(row.get("rule_id")) != str(rule_id):
                continue
            key = (row.get("rule_id"), row.get("outcome"), row.get("reason_code"))
            entry = grouped.setdefault(key, {
                "rule_id": key[0], "outcome": key[1], "reason_code": key[2],
                "n": 0, "last_at": row.get("created_at"),
            })
            entry["n"] += 1
            stamp = row.get("created_at")
            if stamp and (entry["last_at"] is None or str(stamp) > str(entry["last_at"])):
                entry["last_at"] = stamp
        return list(grouped.values())


class FakeChannel:
    def __init__(self, channel_id):
        self.id = int(channel_id)
        self.name = "mod-log"
        self.send = AsyncMock()


class FakeGuild:
    def __init__(self):
        self.id = int(GUILD_ID)
        self.name = "Server"
        self.owner_id = int(OWNER_ID)
        self._role = SimpleNamespace(
            id=int(ROLE_ID), position=5, permissions=perms(manage_roles=True))
        self._owner = SimpleNamespace(
            id=int(OWNER_ID), top_role=SimpleNamespace(position=10),
            roles=[self._role],
            guild_permissions=perms(manage_guild=True, manage_roles=True,
                                    moderate_members=True),
            send=AsyncMock())
        self.me = SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(manage_roles=True, moderate_members=True,
                                    send_messages=True, view_channel=True))
        self.modlog = FakeChannel(MODLOG_ID)

    def get_member(self, member_id):
        return self._owner if str(member_id) == OWNER_ID else None

    def get_role(self, role_id):
        return self._role if str(role_id) == ROLE_ID else None

    def get_channel(self, channel_id):
        return self.modlog if str(channel_id) == MODLOG_ID else None


def fake_actor():
    return SimpleNamespace(
        id=int(ACTOR_ID), bot=False, display_name="Actor", roles=[],
        add_roles=AsyncMock(), remove_roles=AsyncMock(), timeout=AsyncMock())


def make_ctx(db, guild, *, manage=True):
    sent = []

    async def _send(*args, **kwargs):
        sent.append((args, kwargs))

    ctx = SimpleNamespace(
        guild=guild,
        author=SimpleNamespace(
            id=int(OWNER_ID), guild_permissions=perms(manage_guild=manage)),
        bot=SimpleNamespace(db=db),
        send=AsyncMock(side_effect=_send),
        channel=FakeChannel(MODLOG_ID),
    )
    return ctx, sent


# ---------------------------------------------------------------------------
# Counter derivation (pure)
# ---------------------------------------------------------------------------

class TestSummarizeCounters(unittest.TestCase):
    def test_flood_denials_do_not_inflate_fires(self):
        # R3/R9 shape: 1000 rate denials from flapping, 3 real fires.
        rows = []
        for i in range(1000):
            rows.append({"rule_id": "r1", "outcome": "denied_rate",
                         "reason_code": "rate_rule_actor",
                         "created_at": f"2026-01-01 00:{i % 60:02d}:00"})
        for i in range(3):
            rows.append({"rule_id": "r1", "outcome": "executed",
                         "reason_code": "ok",
                         "created_at": f"2026-01-02 00:00:0{i}"})
        rows.append({"rule_id": "r1", "outcome": "breaker_trip",
                     "reason_code": "rate_rule",
                     "created_at": "2026-01-03 00:00:00"})
        rows.append({"rule_id": "r1", "outcome": "dry_run",
                     "reason_code": "ok", "created_at": "2026-01-01 01:00:00"})
        rows.append({"rule_id": "r2", "outcome": "discord_error",
                     "reason_code": "discord_error",
                     "created_at": "2026-01-04 00:00:00"})
        counters = fc.summarize_execution_rows(rows)
        r1 = counters["r1"]
        self.assertEqual(r1["fires"], 3)
        self.assertEqual(r1["dry_runs"], 1)
        self.assertEqual(r1["denials"], 1001)  # breaker_trip counts as its denial
        self.assertEqual(r1["denials_by_reason"],
                         {"rate_rule_actor": 1000, "rate_rule": 1})
        self.assertEqual(r1["breaker_trips"], 1)
        self.assertEqual(r1["last_fire_at"], "2026-01-02 00:00:02")
        self.assertEqual(r1["last_activity_at"], "2026-01-03 00:00:00")
        self.assertEqual(counters["r2"]["discord_errors"], 1)
        self.assertEqual(counters["r2"]["fires"], 0)
        self.assertIsNone(counters["r2"]["last_fire_at"])

    def test_grouped_rows_match_raw_derivation(self):
        raw = [
            {"rule_id": "r1", "outcome": "executed", "reason_code": "ok",
             "created_at": "2026-01-01 00:00:01"},
            {"rule_id": "r1", "outcome": "executed", "reason_code": "ok",
             "created_at": "2026-01-01 00:00:05"},
            {"rule_id": "r1", "outcome": "denied_ceiling",
             "reason_code": "kill_switch_global",
             "created_at": "2026-01-01 00:00:03"},
        ]
        grouped = [
            {"rule_id": "r1", "outcome": "executed", "reason_code": "ok",
             "n": 2, "last_at": "2026-01-01 00:00:05"},
            {"rule_id": "r1", "outcome": "denied_ceiling",
             "reason_code": "kill_switch_global", "n": 1,
             "last_at": "2026-01-01 00:00:03"},
        ]
        self.assertEqual(fc.summarize_execution_rows(raw),
                         fc.summarize_execution_rows(grouped))

    def test_empty_and_unknown_outcomes(self):
        self.assertEqual(fc.summarize_execution_rows([]), {})
        self.assertEqual(fc.summarize_execution_rows(None), {})
        out = fc.summarize_execution_rows([
            {"rule_id": "r", "outcome": "suppressed_bot_origin",
             "reason_code": "bot_origin", "created_at": "2026-01-01 00:00:00"},
            {"rule_id": "r", "outcome": "queue_full",
             "reason_code": "event_rule_cap", "created_at": "2026-01-01 00:00:01"},
            {"rule_id": "r", "outcome": "mystery", "reason_code": "",
             "created_at": "2026-01-01 00:00:02"},
            {"outcome": "executed", "created_at": "2026-01-01 00:00:03"},
        ])
        entry = out["r"]
        self.assertEqual(entry["suppressed"], 1)
        self.assertEqual(entry["queue_full"], 1)
        self.assertEqual(entry["other"], 1)
        self.assertEqual(entry["fires"], 0)

    def test_clamp_recent_limit(self):
        self.assertEqual(fc.clamp_recent_limit(0), 10)
        self.assertEqual(fc.clamp_recent_limit("junk"), 10)
        self.assertEqual(fc.clamp_recent_limit(5), 5)
        self.assertEqual(fc.clamp_recent_limit(999), 25)
        self.assertEqual(fc.clamp_recent_limit(-3), 10)


# ---------------------------------------------------------------------------
# Notice rate limiter (pure)
# ---------------------------------------------------------------------------

class TestNoticeRateLimiter(unittest.TestCase):
    def test_one_per_key_per_window(self):
        clock = {"now": 1000.0}
        limiter = fc.NoticeRateLimiter(clock=lambda: clock["now"], window=600)
        key = (GUILD_ID, "breaker", "breaker_denials", "rule-1")
        self.assertTrue(limiter.allow(key))
        # Flood inside the window: coalesced.
        for _ in range(50):
            self.assertFalse(limiter.allow(key))
        # Different rule / guild / kind keys are independent.
        self.assertTrue(limiter.allow((GUILD_ID, "breaker", "breaker_denials", "rule-2")))
        self.assertTrue(limiter.allow(("999", "breaker", "breaker_denials", "rule-1")))
        self.assertTrue(limiter.allow((GUILD_ID, "kill_switch", "kill_switch:kill_switch_global", "")))
        # After the window the same key may notify again.
        clock["now"] += 601
        self.assertTrue(limiter.allow(key))
        self.assertFalse(limiter.allow(key))


# ---------------------------------------------------------------------------
# Cog surfaces: gating, recent, stats, notices
# ---------------------------------------------------------------------------

class TestObservabilityCog(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def _handle(self, cog, event, guild, actor, **kwargs):
        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                return await cog.handle_event(event, guild, actor, **kwargs)
        return run(_run())

    def _sent_text(self, sent):
        parts = []
        for args, kwargs in sent:
            if args and args[0]:
                parts.append(str(args[0]))
            embed = kwargs.get("embed")
            if embed is not None:
                parts.append(embed.title or "")
                parts.append(embed.description or "")
        return "\n".join(parts)

    def test_recent_command_gate_and_content(self):
        audit = [
            {"rule_id": "rule-1", "trigger_type": "level_up",
             "action_kind": "grant_role", "outcome": "executed",
             "reason_code": "ok", "created_at": "2026-01-01 00:00:01"},
            {"rule_id": "rule-1", "trigger_type": "level_up",
             "action_kind": "grant_role", "outcome": "denied_rate",
             "reason_code": "rate_rule_actor",
             "created_at": "2026-01-01 00:00:02"},
        ]
        db = FakeObsDB([make_rule()], audit)
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()

        # Non-manager: gated, nothing leaked.
        ctx, sent = make_ctx(db, guild, manage=False)
        run(cog.akis_son.callback(cog, ctx, rest=""))
        text = self._sent_text(sent)
        self.assertNotIn("denied_rate", text)
        self.assertNotIn("L15 reward", text)

        # Manager: sees rule, outcome and denial reason.
        ctx, sent = make_ctx(db, guild, manage=True)
        run(cog.akis_son.callback(cog, ctx, rest=""))
        text = self._sent_text(sent)
        self.assertIn("L15 reward", text)
        self.assertIn("denied_rate", text)
        self.assertIn("rate_rule_actor", text)
        self.assertIn("executed", text)
        # Newest first.
        self.assertLess(text.index("denied_rate"), text.index("executed"))

    def test_recent_limit_and_rule_filter(self):
        audit = [
            {"rule_id": "rule-1", "trigger_type": "level_up",
             "action_kind": "grant_role", "outcome": "executed",
             "reason_code": "ok", "created_at": f"2026-01-01 00:00:{i:02d}"}
            for i in range(10)
        ]
        db = FakeObsDB([make_rule()], audit)
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        ctx, sent = make_ctx(db, guild, manage=True)
        run(cog.akis_son.callback(cog, ctx, rest="3"))
        text = self._sent_text(sent)
        self.assertEqual(text.count("executed"), 3)
        # Unknown rule filter reports not-found instead of leaking rows.
        ctx, sent = make_ctx(db, guild, manage=True)
        run(cog.akis_son.callback(cog, ctx, rest="2 nosuchrule"))
        self.assertNotIn("executed", self._sent_text(sent))

    def test_stats_command_gate_and_counters(self):
        audit = (
            [{"rule_id": "rule-1", "outcome": "executed", "reason_code": "ok",
              "created_at": "2026-01-01 00:00:01"}] * 2
            + [{"rule_id": "rule-1", "outcome": "denied_rate",
                "reason_code": "rate_rule_actor",
                "created_at": "2026-01-01 00:00:02"}] * 4
            + [{"rule_id": "rule-1", "outcome": "breaker_trip",
                "reason_code": "rate_rule", "created_at": "2026-01-01 00:00:03"}]
        )
        db = FakeObsDB([make_rule()], audit)
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()

        ctx, sent = make_ctx(db, guild, manage=False)
        run(cog.akis_istatistik.callback(cog, ctx, name=""))
        self.assertNotIn("fires", self._sent_text(sent).lower()
                         if "fires" in self._sent_text(sent) else self._sent_text(sent))
        self.assertNotIn("rate_rule_actor", self._sent_text(sent))

        ctx, sent = make_ctx(db, guild, manage=True)
        run(cog.akis_istatistik.callback(cog, ctx, name="L15 reward"))
        text = self._sent_text(sent)
        self.assertIn("L15 reward", text)
        self.assertIn("rate_rule_actor", text)
        self.assertIn("4", text)  # denial count by reason

        ctx, sent = make_ctx(db, guild, manage=True)
        run(cog.akis_istatistik.callback(cog, ctx, name=""))
        text = self._sent_text(sent)
        self.assertIn("L15 reward", text)

    def test_breaker_notice_to_modlog_rate_limited(self):
        db = FakeObsDB([make_rule()], mod_channel=MODLOG_ID)
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        rule = make_rule()

        async def _suspend_twice():
            await cog._suspend_rule(guild, rule, "breaker_denials")
            await cog._suspend_rule(guild, rule, "breaker_denials")

        run(_suspend_twice())
        guild.modlog.send.assert_awaited_once()
        kwargs = guild.modlog.send.await_args.kwargs
        self.assertFalse(kwargs["allowed_mentions"].everyone)
        self.assertFalse(kwargs["allowed_mentions"].users)
        self.assertFalse(kwargs["allowed_mentions"].roles)
        self.assertIn("breaker_denials", kwargs["content"])
        self.assertEqual(db.rules["rule-1"]["state"], "suspended")

    def test_kill_switch_notice_dm_fallback_and_flood_coalescing(self):
        db = FakeObsDB([make_rule()])  # no mod_channel configured
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule()
        db.rules["rule-1"] = dict(rule)
        with patch.dict(os.environ, {"FLOW_ENABLED": ""}, clear=True):
            for i in range(5):
                decisions = self._handle(
                    cog, make_event(trace_id=f"ks-{i}"), guild, actor,
                    rules=[rule])
                self.assertEqual(decisions[0]["reason"], "kill_switch_global")
        # Flood of 5 kill-switch denials -> exactly one owner DM.
        guild._owner.send.assert_awaited_once()
        kwargs = guild._owner.send.await_args.kwargs
        self.assertIn("kill_switch_global", kwargs["content"])
        self.assertFalse(kwargs["allowed_mentions"].everyone)
        # Every denial still audited.
        self.assertEqual(
            sum(1 for a in db.audit if a.get("reason_code") == "kill_switch_global"), 5)

    def test_dry_run_kill_switch_never_notifies(self):
        db = FakeObsDB([make_rule()])
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule(state="testing")
        with patch.dict(os.environ, {"FLOW_ENABLED": ""}, clear=True):
            self._handle(cog, make_event(trace_id="dry-ks"), guild, actor,
                         dry_run=True, rules=[rule])
        guild._owner.send.assert_not_awaited()
        guild.modlog.send.assert_not_awaited()

    def test_notice_name_sanitized(self):
        db = FakeObsDB([make_rule()], mod_channel=MODLOG_ID)
        cog = Flows(SimpleNamespace(db=db))
        guild = FakeGuild()
        rule = make_rule(name="evil @everyone\ninjected")
        run(cog._suspend_rule(guild, rule, "breaker_discord_errors"))
        content = guild.modlog.send.await_args.kwargs["content"]
        self.assertNotIn("@everyone", content)
        self.assertNotIn("\ninjected", content.replace("** ⚠", "**⚠"))


# ---------------------------------------------------------------------------
# DB read-query shapes
# ---------------------------------------------------------------------------

class TestDbObservabilityQueries(unittest.TestCase):
    def _db_with_capture(self, rows=()):
        db = Database.__new__(Database)
        calls = []

        async def fake_fetchall(sql, *params):
            calls.append((sql, params))
            return list(rows)

        db.fetchall = fake_fetchall
        return db, calls

    def test_recent_clamps_limit_and_filters_rule(self):
        db, calls = self._db_with_capture()
        run(db.get_recent_flow_executions(GUILD_ID, 999, rule_id="rule-1"))
        sql, params = calls[0]
        self.assertIn("FETCH FIRST 25 ROWS ONLY", sql)
        self.assertIn("rule_id = ?", sql)
        self.assertEqual(params, (GUILD_ID, "rule-1"))

        db, calls = self._db_with_capture()
        run(db.get_recent_flow_executions(GUILD_ID, 0))
        sql, params = calls[0]
        self.assertIn("FETCH FIRST 10 ROWS ONLY", sql)
        self.assertEqual(params, (GUILD_ID,))

    def test_counters_group_by_shape(self):
        db, calls = self._db_with_capture()
        run(db.get_flow_rule_counters(GUILD_ID, rule_id="rule-1"))
        sql, params = calls[0]
        self.assertIn("GROUP BY rule_id, outcome, reason_code", sql)
        self.assertIn("COUNT(*) AS n", sql)
        self.assertIn("MAX(created_at) AS last_at", sql)
        self.assertEqual(params, (GUILD_ID, "rule-1"))

    def test_execution_record_mapper_tuple_row(self):
        row = ("e1", "rule-1", "v1", "level_up", ACTOR_ID, OWNER_ID,
               "grant_role", "L1", ACTOR_ID, None, ROLE_ID, "executed",
               "ok", "Actor", "2026-01-01 00:00:00")
        record = Database._flow_execution_record(row)
        self.assertEqual(record["outcome"], "executed")
        self.assertEqual(record["trigger_type"], "level_up")
        self.assertIsNone(Database._flow_execution_record(None))


if __name__ == "__main__":
    unittest.main()
