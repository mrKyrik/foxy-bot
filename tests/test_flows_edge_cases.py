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


if __name__ == "__main__":
    unittest.main()
