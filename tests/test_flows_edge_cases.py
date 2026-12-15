"""FLOW-NIGHT-6 edge-case hardening pins (core layer).

Covers: dangling target references failing soft as ``denied_target``
(role/channel deleted, member left, guild unavailable), the
target-missing breaker streak, limiter/breaker persistence primitives
(seed + snapshot/restore used across restarts), and level-up burst
semantics (one fire per rule per crossing / per batch).
"""
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from core import flows as fc  # noqa: E402

GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
ROLE_ID = "900000000000000010"
CHANNEL_ID = "900000000000000020"


def ceiling_ctx(**overrides):
    ctx = {
        "owner_is_member": True,
        "owner_is_guild_owner": False,
        "owner_top_position": 10,
        "owner_role_ids": {ROLE_ID},
        "snapshot_owner_role_ids": {ROLE_ID},
        "owner_permissions": {"manage_roles", "moderate_members"},
        "bot_top_position": 20,
        "bot_permissions": {"manage_roles", "moderate_members",
                            "send_messages", "view_channel"},
        "target_role_position": 5,
        "target_role_permissions": set(),
        "target_is_guild_owner": False,
        "panic_locked": False,
    }
    ctx.update(overrides)
    return ctx


def make_event(**overrides):
    event = {
        "type": "level_up", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(),
        "channel_id": CHANNEL_ID, "level": 15, "old_level": 14,
        "trace_id": "trace-1", "depth": 0, "origin": "user",
        "values": {
            "user_id": ACTOR_ID, "user_name": "Actor",
            "server_name": "Server", "channel_id": CHANNEL_ID,
            "channel_name": "general", "level": 15,
        },
    }
    event.update(overrides)
    return event


def make_rule(**overrides):
    rule = {
        "id": "rule-1", "name": "Level 15 reward", "event_type": "level_up",
        "conditions": [{"kind": "level_at_least", "level": 15}],
        "actions": [{"kind": "grant_role", "role_id": ROLE_ID}],
        "state": "enabled", "created_by": OWNER_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
    }
    rule.update(overrides)
    return rule


def decide(event, rules, ctx=None, limiter=None, **kwargs):
    kwargs.setdefault("ctx_for", lambda rule, action, ev: dict(ctx or ceiling_ctx()))
    kwargs.setdefault("limiter", limiter or fc.FlowLimiter())
    kwargs.setdefault("panic_locked", False)  # L-1: dispatcher arg is authoritative
    decisions, _ = fc.dispatch_decisions(event, rules, **kwargs)
    return decisions


class TestTargetDenialCore(unittest.TestCase):
    def test_role_missing_is_denied_target_not_ceiling(self):
        decisions = decide(make_event(), [make_rule()],
                           ctx=ceiling_ctx(target_role_missing=True,
                                           target_role_position=None))
        self.assertEqual(decisions[0]["outcome"], "denied_target")
        self.assertEqual(decisions[0]["reason"], "target_role_missing")
        self.assertFalse(decisions[0]["suspend_rule"])

    def test_channel_missing_is_denied_target_not_ceiling(self):
        rule = make_rule(event_type="voice_join", conditions=[],
                         actions=[{"kind": "send_message", "template": "hi",
                                   "channel_id": CHANNEL_ID}])
        decisions = decide(make_event(type="voice_join", level=0, old_level=0),
                           [rule], ctx=ceiling_ctx(target_channel_missing=True,
                                                     bot_permissions=set()))
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "target_channel_missing"))

    def test_member_left_is_denied_target(self):
        rule = make_rule(event_type="voice_leave", conditions=[],
                         actions=[{"kind": "timeout_member", "minutes": 30}])
        decisions = decide(make_event(type="voice_leave", level=0, old_level=0),
                           [rule], ctx=ceiling_ctx(member_not_in_guild=True))
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "member_not_in_guild"))

    def test_guild_unavailable_dominates(self):
        decisions = decide(make_event(), [make_rule()],
                           ctx=ceiling_ctx(guild_unavailable=True,
                                           member_not_in_guild=True,
                                           target_role_missing=True))
        self.assertEqual(decisions[0]["reason"], "guild_unavailable")

    def test_member_flag_ignored_for_send_message(self):
        rule = make_rule(event_type="voice_join", conditions=[],
                         actions=[{"kind": "send_message", "template": "hi"}])
        decisions = decide(make_event(type="voice_join", level=0, old_level=0),
                           [rule], ctx=ceiling_ctx(member_not_in_guild=True))
        self.assertEqual(decisions[0]["outcome"], "executed")

    def test_target_denial_helper_direct(self):
        action = {"kind": "revoke_role", "role_id": ROLE_ID}
        self.assertEqual(fc.target_denial(action, {"target_role_missing": True}),
                         "target_role_missing")
        self.assertIsNone(fc.target_denial(action, {}))
        self.assertIsNone(fc.target_denial(action, None))


class TestBreakerTargetStreakAndPersistence(unittest.TestCase):
    def test_target_missing_trips_at_threshold_and_resets_on_ok(self):
        tracker = fc.BreakerTracker()
        self.assertFalse(tracker.record_target_missing("r1"))
        self.assertFalse(tracker.record_target_missing("r1"))
        tracker.record_target_ok("r1")
        self.assertFalse(tracker.record_target_missing("r1"))
        self.assertFalse(tracker.record_target_missing("r1"))
        self.assertTrue(tracker.record_target_missing("r1"))

    def test_snapshot_restore_roundtrip(self):
        now = [1000.0]
        clock = lambda: now[0]
        src = fc.BreakerTracker(clock=clock)
        for _ in range(3):
            src.record_denial("r1")
        src.record_error("r1")
        src.record_error("r1")
        src.record_target_missing("r1")
        snap = src.snapshot("r1")
        dst = fc.BreakerTracker(clock=clock)
        dst.restore("r1", snap)
        self.assertEqual(dst.snapshot("r1")["error_streak"], 2)
        self.assertEqual(dst.snapshot("r1")["target_streak"], 1)
        # Two more denials reach 3 stamps... window count is 50-based;
        # assert the restored stamps survived by counting via snapshot.
        self.assertEqual(len(dst.snapshot("r1")["denial_stamps"]), 3)
        dst.record_denial("r1")
        self.assertEqual(len(dst.snapshot("r1")["denial_stamps"]), 4)

    def test_snapshot_prunes_expired_denials(self):
        now = [1000.0]
        src = fc.BreakerTracker(clock=lambda: now[0])
        src.record_denial("r1")
        now[0] = 1000.0 + fc.DENIAL_BREAKER_WINDOW + 1
        self.assertEqual(src.snapshot("r1")["denial_stamps"], [])
        dst = fc.BreakerTracker(clock=lambda: now[0])
        dst.restore("r1", {"denial_stamps": [1.0, now[0]], "error_streak": 0,
                           "target_streak": 0})
        self.assertEqual(dst.snapshot("r1")["denial_stamps"], [now[0]])


class TestLimiterPersistencePrimitives(unittest.TestCase):
    def test_seed_restores_cooldown_after_restart(self):
        now = [5000.0]
        limiter = fc.FlowLimiter(clock=lambda: now[0])
        limiter.seed_actor_stamp(GUILD_ID, "rule-1", ACTOR_ID, 4999.0)
        allowed, reason = limiter.check(
            guild_id=GUILD_ID, rule_id="rule-1", actor_id=ACTOR_ID,
            min_interval=3600)
        self.assertFalse(allowed)
        self.assertEqual(reason, "rate_rule_actor")

    def test_seed_never_overwrites_fresher_memory_stamp(self):
        now = [5000.0]
        limiter = fc.FlowLimiter(clock=lambda: now[0])
        allowed, _ = limiter.check(guild_id=GUILD_ID, rule_id="rule-1",
                                   actor_id=ACTOR_ID, min_interval=5)
        self.assertTrue(allowed)
        self.assertFalse(limiter.seed_actor_stamp(
            GUILD_ID, "rule-1", ACTOR_ID, 1000.0))
        self.assertEqual(limiter.actor_stamp(GUILD_ID, "rule-1", ACTOR_ID), 5000.0)

    def test_actor_stamp_getter(self):
        now = [5000.0]
        limiter = fc.FlowLimiter(clock=lambda: now[0])
        self.assertIsNone(limiter.actor_stamp(GUILD_ID, "rule-1", ACTOR_ID))
        limiter.check(guild_id=GUILD_ID, rule_id="rule-1",
                      actor_id=ACTOR_ID, min_interval=5)
        self.assertEqual(limiter.actor_stamp(GUILD_ID, "rule-1", ACTOR_ID), 5000.0)


class TestLevelUpBurst(unittest.TestCase):
    def test_multi_level_jump_in_one_event_fires_once(self):
        decisions = decide(make_event(level=20, old_level=10), [make_rule()])
        executed = [d for d in decisions if d["outcome"] == "executed"]
        self.assertEqual(len(executed), 1)

    def test_per_level_burst_fires_only_at_crossing(self):
        rule = make_rule()
        fired = 0
        for old, new in ((14, 15), (15, 16), (16, 17)):
            decisions = decide(
                make_event(level=new, old_level=old, trace_id=f"t{new}"),
                [rule], limiter=fc.FlowLimiter())
            fired += sum(1 for d in decisions if d["outcome"] == "executed")
        self.assertEqual(fired, 1)

    def test_conditionless_level_rule_burst_throttled_by_actor_floor(self):
        # A rule with no level condition still fires at most once per
        # batch window: the 5s per-(rule,actor) floor is always applied
        # (cooldown_seconds=0 falls back to RULE_ACTOR_MIN_INTERVAL).
        now = [7000.0]
        limiter = fc.FlowLimiter(clock=lambda: now[0])
        rule = make_rule(conditions=[])
        outcomes = []
        for step in range(3):
            decisions = decide(
                make_event(level=15 + step, old_level=14 + step,
                           trace_id=f"b{step}"),
                [rule], limiter=limiter)
            outcomes.append(decisions[0]["outcome"])
        self.assertEqual(outcomes, ["executed", "denied_rate", "denied_rate"])


# ---------------------------------------------------------------------------
# Cog-level pins: dangling refs, mid-flight re-check, serialization,
# restart persistence. Fakes mirror tests/test_flows_impl1.py shapes.
# ---------------------------------------------------------------------------
import asyncio  # noqa: E402
import time as _time  # noqa: E402
from types import SimpleNamespace  # noqa: E402
from unittest.mock import AsyncMock, patch  # noqa: E402

from Commands.flows import Flows  # noqa: E402

OWNER_ID2 = OWNER_ID


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


class FakeChannel:
    def __init__(self, channel_id=CHANNEL_ID):
        self.id = int(channel_id)
        self.name = "general"
        self.send = AsyncMock()
        self.permissions_for = lambda member: perms(
            send_messages=True, view_channel=True)


class FakeGuild:
    def __init__(self, *, owner_moderate=True):
        self.id = int(GUILD_ID)
        self.name = "Server"
        self.owner_id = int(OWNER_ID2)
        self._role = SimpleNamespace(
            id=int(ROLE_ID), position=5, permissions=perms())
        self.roles = {ROLE_ID: self._role}
        self._channel = FakeChannel()
        self.channels = {CHANNEL_ID: self._channel}
        self._owner = SimpleNamespace(
            id=int(OWNER_ID2), top_role=SimpleNamespace(position=10),
            roles=[self._role],
            guild_permissions=perms(
                manage_guild=True, manage_roles=True,
                moderate_members=owner_moderate))
        self.me = SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(manage_roles=True, moderate_members=True,
                                    send_messages=True, view_channel=True))
        self.members = {OWNER_ID2: self._owner}

    def get_member(self, member_id):
        return self.members.get(str(member_id))

    def get_role(self, role_id):
        return self.roles.get(str(role_id))

    def get_channel(self, channel_id):
        return self.channels.get(str(channel_id))


def fake_actor(actor_id=ACTOR_ID):
    return SimpleNamespace(
        id=int(actor_id), bot=False, display_name="Actor", roles=[],
        top_role=SimpleNamespace(position=1),
        add_roles=AsyncMock(), remove_roles=AsyncMock(), timeout=AsyncMock())


class FakeFlowDB:
    """FakeDB with guard-state persistence + a mid-flight hook."""

    def __init__(self, rules=()):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.audit = []
        self.actor_stamps = {}   # (rule_id, actor_id) -> ts
        self.breaker_states = {}  # rule_id -> snapshot dict
        self.on_get_flow_rule = None  # optional sync hook(rule_id)
        # FLOW-LOAD: decisions reuse the event's loaded rules, so
        # get_flow_rule no longer fires mid-event. The actor-stamp
        # persist is the remaining real await between dispatch and the
        # execution recheck; mid-flight tests flip state there instead.
        self.on_upsert_actor_stamp = None  # optional sync hook(rule_id)

    async def get_flow_rules(self, guild_id, states=None):
        rows = list(self.rules.values())
        if states:
            rows = [r for r in rows if r["state"] in states]
        return [dict(r) for r in rows]

    async def get_flow_rule(self, guild_id, rule_id):
        if self.on_get_flow_rule is not None:
            self.on_get_flow_rule(str(rule_id))
        row = self.rules.get(str(rule_id))
        return dict(row) if row else None

    async def record_flow_execution(self, guild_id, row):
        self.audit.append(dict(row))

    async def count_flow_executions_today(self, guild_id):
        return 0

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return sum(1 for a in self.audit
                   if a.get("outcome") == "dry_run" and a.get("rule_id") == rule_id)

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules[str(rule_id)] = dict(record)

    async def get_flow_actor_stamps(self, guild_id, actor_id):
        return {rule_id: ts for (rule_id, aid), ts in self.actor_stamps.items()
                if aid == str(actor_id)}

    async def upsert_flow_actor_stamp(self, guild_id, rule_id, actor_id, stamp_ts):
        if self.on_upsert_actor_stamp is not None:
            self.on_upsert_actor_stamp(str(rule_id))
        self.actor_stamps[(str(rule_id), str(actor_id))] = float(stamp_ts)

    async def get_flow_breaker_states(self, guild_id):
        return {k: dict(v) for k, v in self.breaker_states.items()}

    async def upsert_flow_breaker_state(self, guild_id, rule_id, stamps,
                                        error_streak, target_streak):
        self.breaker_states[str(rule_id)] = {
            "denial_stamps": list(stamps),
            "error_streak": int(error_streak),
            "target_streak": int(target_streak),
        }


def run_coro(coro):
    return asyncio.run(coro)


class TestCogEdgeCases(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def _handle(self, cog, event, guild, actor, channel=None, *, rules=None):
        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                return await cog.handle_event(
                    event, guild, actor, channel, rules=rules)
        return run_coro(_run())

    def _cog(self, db):
        return Flows(SimpleNamespace(db=db))

    def _register(self, guild, actor):
        guild.members[str(actor.id)] = actor
        return actor

    def test_dangling_role_denied_target_and_suspends_after_3(self):
        guild = FakeGuild()
        guild.roles.clear()  # role deleted after rule creation
        rule = make_rule()
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        first_actor = None
        for index in range(3):
            actor = self._register(guild, fake_actor(f"90000000000000010{index}"))
            first_actor = actor
            decisions = self._handle(
                cog, make_event(trace_id=f"dangle-{index}", actor_id=str(actor.id),
                                values={"user_id": str(actor.id),
                                        "user_name": "Actor", "server_name": "Server",
                                        "channel_id": CHANNEL_ID,
                                        "channel_name": "general", "level": 15}),
                guild, actor, rules=[rule])
            self.assertEqual(decisions[0]["outcome"], "denied_target")
            self.assertEqual(decisions[0]["reason"], "target_role_missing")
            actor.add_roles.assert_not_awaited()
        self.assertEqual([a["outcome"] for a in db.audit[:2]],
                         ["denied_target", "denied_target"])
        self.assertEqual(db.audit[2]["outcome"], "breaker_trip")
        self.assertEqual(db.audit[2]["reason_code"], "target_missing")
        self.assertEqual(db.rules["rule-1"]["state"], "suspended")
        self.assertIsNotNone(first_actor)

    def test_dangling_channel_send_denied_target(self):
        guild = FakeGuild()
        guild.channels.clear()  # channel deleted after rule creation
        rule = make_rule(event_type="voice_join", conditions=[],
                         actions=[{"kind": "send_message", "template": "meow",
                                   "channel_id": CHANNEL_ID}])
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        actor = self._register(guild, fake_actor())
        decisions = self._handle(
            cog, make_event(type="voice_join", level=0, old_level=0),
            guild, actor, rules=[rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "target_channel_missing"))
        self.assertEqual(db.audit[0]["outcome"], "denied_target")

    def test_permission_loss_between_dispatch_and_execute(self):
        guild = FakeGuild()
        rule = make_rule()
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        actor = self._register(guild, fake_actor())

        def flip(_rule_id):
            guild.me.guild_permissions.manage_roles = False

        db.on_upsert_actor_stamp = flip
        self._handle(cog, make_event(), guild, actor, rules=[rule])
        actor.add_roles.assert_not_awaited()
        self.assertEqual(db.audit[-1]["outcome"], "denied_ceiling")
        self.assertEqual(db.audit[-1]["reason_code"], "ceiling_bot_lost")

    def test_timeout_permission_loss_rechecked_at_execution(self):
        guild = FakeGuild()
        rule = make_rule(event_type="voice_leave", conditions=[],
                         actions=[{"kind": "timeout_member", "minutes": 30}])
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        actor = self._register(guild, fake_actor())

        def flip(_rule_id):
            guild.me.guild_permissions.moderate_members = False

        db.on_upsert_actor_stamp = flip
        self._handle(cog, make_event(type="voice_leave", level=0, old_level=0),
                     guild, actor, rules=[rule])
        actor.timeout.assert_not_awaited()
        self.assertEqual(db.audit[-1]["outcome"], "denied_ceiling")
        self.assertEqual(db.audit[-1]["reason_code"], "ceiling_bot_lost")

    def test_member_left_between_dispatch_and_execute(self):
        guild = FakeGuild()
        rule = make_rule()
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        actor = self._register(guild, fake_actor())
        db.on_upsert_actor_stamp = lambda _rid: guild.members.pop(str(actor.id), None)
        self._handle(cog, make_event(), guild, actor, rules=[rule])
        actor.add_roles.assert_not_awaited()
        self.assertEqual(db.audit[-1]["outcome"], "denied_target")
        self.assertEqual(db.audit[-1]["reason_code"], "member_not_in_guild")

    def test_guild_kill_switch_flips_midflight(self):
        guild = FakeGuild()
        rule = make_rule()
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        actor = self._register(guild, fake_actor())

        def flip(_rule_id):
            os.environ["FLOW_SUSPENDED_GUILDS"] = GUILD_ID

        db.on_upsert_actor_stamp = flip
        with patch.dict(os.environ, {"FLOW_SUSPENDED_GUILDS": ""}):
            self._handle(cog, make_event(), guild, actor, rules=[rule])
        actor.add_roles.assert_not_awaited()
        self.assertEqual(db.audit[-1]["outcome"], "denied_ceiling")
        self.assertEqual(db.audit[-1]["reason_code"], "kill_switch_guild")

    def test_concurrent_burst_grants_at_most_once(self):
        guild = FakeGuild()
        rule = make_rule()
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        actor = self._register(guild, fake_actor())

        async def slow_grant(*args, **kwargs):
            await asyncio.sleep(0.05)

        actor.add_roles = AsyncMock(side_effect=slow_grant)

        async def burst():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                return await asyncio.gather(*[
                    cog.handle_event(
                        make_event(trace_id=f"burst-{i}"), guild, actor,
                        rules=[rule])
                    for i in range(10)])

        results = run_coro(burst())
        self.assertEqual(actor.add_roles.await_count, 1)
        outcomes = [a["outcome"] for a in db.audit]
        self.assertEqual(outcomes.count("executed"), 1)
        self.assertEqual(outcomes.count("denied_rate"), 9)
        self.assertEqual(len(results), 10)

    def test_restart_restores_actor_cooldown(self):
        guild = FakeGuild()
        rule = make_rule(event_type="voice_leave", conditions=[],
                         actions=[{"kind": "timeout_member", "minutes": 30}])
        db = FakeFlowDB([rule])
        actor = self._register(guild, fake_actor())
        event = make_event(type="voice_leave", level=0, old_level=0)
        cog1 = self._cog(db)
        self._handle(cog1, event, guild, actor, rules=[rule])
        actor.timeout.assert_awaited_once()
        self.assertIn(("rule-1", ACTOR_ID), db.actor_stamps)
        # Simulate restart: brand-new cog (fresh limiter/breakers),
        # same DB. The >=1h timeout floor must still deny.
        cog2 = self._cog(db)
        self._handle(cog2, make_event(type="voice_leave", level=0, old_level=0,
                                      trace_id="after-restart"),
                     guild, actor, rules=[rule])
        self.assertEqual(actor.timeout.await_count, 1)
        self.assertEqual(db.audit[-1]["outcome"], "denied_rate")

    def test_restart_restores_breaker_denials(self):
        guild = FakeGuild(owner_moderate=False)
        guild.owner_id = 900000000000000099  # rule owner is not guild owner
        rule = make_rule(event_type="voice_leave", conditions=[],
                         actions=[{"kind": "timeout_member", "minutes": 30}])
        db = FakeFlowDB([rule])
        now = _time.time()
        db.breaker_states["rule-1"] = {
            "denial_stamps": [now] * (fc.DENIAL_BREAKER_COUNT - 1),
            "error_streak": 0, "target_streak": 0,
        }
        cog = self._cog(db)
        actor = self._register(guild, fake_actor())
        self._handle(cog, make_event(type="voice_leave", level=0, old_level=0),
                     guild, actor, rules=[rule])
        actor.timeout.assert_not_awaited()
        self.assertEqual(db.audit[-1]["outcome"], "breaker_trip")
        self.assertEqual(db.rules["rule-1"]["state"], "suspended")


class TestGuardStateKeys(unittest.TestCase):
    def test_actor_and_breaker_key_helpers_exist(self):
        # Regression (FLOW-SEC-REVIEW H-1): the guard-state upserts
        # called module helpers that were never defined, so stamps
        # silently never persisted (NameError swallowed by the cog).
        from core.database import _flow_actor_state_key, _flow_breaker_state_key
        self.assertEqual(_flow_actor_state_key(111, "r1", 222), "a:111:r1:222")
        self.assertEqual(_flow_breaker_state_key(111, "r1"), "b:111:r1")

    def test_upsert_actor_stamp_uses_state_key(self):
        import asyncio
        from core.database import Database
        db = Database.__new__(Database)
        seen = {}

        async def fake_execute(sql, *params):
            seen["params"] = params
            return SimpleNamespace(rowcount=1)

        db.execute = fake_execute
        asyncio.run(db.upsert_flow_actor_stamp(111, "r1", 222, 123.5))
        self.assertEqual(seen["params"][0], "a:111:r1:222")


if __name__ == "__main__":
    unittest.main()