"""FLOW6-BURST pin tests: msg_burst / message_velocity_at_least.

Message-velocity condition on message_created: in-memory rolling
window per (guild, actor) in the cog, monotonic injectable clock,
caps count<=100 / window<=600s, FLOW_BURST_CONDITIONS_ENABLED
default OFF, timestamps only (never content), crossing-only firing.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import Flows, MessageBurstTracker, parse_add_rest  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "900000000000000001"
GUILD2_ID = "900000000000000099"
ACTOR_ID = "900000000000000003"
ACTOR2_ID = "900000000000000004"
ROLE_ID = "900000000000000010"
SECRET = "s3cr3t-ayan-marker-7f3a"


class FakeClock:
    def __init__(self, start=1000.0):
        self.now = float(start)

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def ceiling_ctx(**overrides):
    ctx = {
        "owner_is_member": True, "owner_is_guild_owner": False,
        "owner_top_position": 10, "owner_role_ids": {ROLE_ID},
        "snapshot_owner_role_ids": {ROLE_ID},
        "owner_permissions": {"manage_roles", "moderate_members", "manage_nicknames"},
        "bot_top_position": 20,
        "bot_permissions": {"manage_roles", "moderate_members", "manage_nicknames",
                            "add_reactions", "send_messages", "view_channel"},
        "target_role_position": 5, "target_role_permissions": set(),
        "target_is_guild_owner": False, "target_member_present": True,
        "target_member_id": ACTOR_ID, "target_is_bot": False,
        "target_top_position": 3, "panic_locked": False,
        "reward_daily_total": 0, "reward_weekly_total": 0,
        "reward_already_paid": False,
    }
    ctx.update(overrides)
    return ctx


def make_event(**overrides):
    event = {
        "type": "message_created", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(), "channel_id": "20",
        "level": 0, "old_level": 0, "trace_id": "trace-burst", "depth": 0,
        "origin": "user", "is_command_invocation": False,
        "values": {"user_id": ACTOR_ID, "user_name": "Actor",
                   "server_name": "Server", "channel_id": "20",
                   "channel_name": "general"},
    }
    event.update(overrides)
    return event


def make_rule(**overrides):
    rule = {
        "id": "rule-burst", "name": "Burst rule", "event_type": "message_created",
        "guild_id": GUILD_ID,
        "conditions": [{"kind": "msg_burst", "count": 3, "window_seconds": 60}],
        "actions": [{"kind": "send_message", "template": "slow down",
                     "channel_id": None}],
        "state": "enabled", "created_by": "900000000000000002",
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
    }
    rule.update(overrides)
    return rule


def decide(event, rules, **kwargs):
    kwargs.setdefault("ctx_for", lambda rule, action, ev: ceiling_ctx())
    kwargs.setdefault("limiter", fc.FlowLimiter())
    kwargs.setdefault("panic_locked", False)
    kwargs.setdefault("burst_feature_off", False)
    kwargs.setdefault("content_feature_off", True)
    decisions, _ = fc.dispatch_decisions(event, rules, **kwargs)
    return decisions


def bare_cog(tracker):
    cog = object.__new__(Flows)
    cog.burst_tracker = tracker
    return cog


class TestBurstTracker(unittest.TestCase):
    def test_crossing_prev_current_counts(self):
        clock = FakeClock()
        tracker = MessageBurstTracker(clock=clock)
        prev, curr = tracker.record(GUILD_ID, ACTOR_ID, [60])
        self.assertEqual((prev, curr), ({60: 0}, {60: 1}))
        prev, curr = tracker.record(GUILD_ID, ACTOR_ID, [60])
        self.assertEqual((prev, curr), ({60: 1}, {60: 2}))
        prev, curr = tracker.record(GUILD_ID, ACTOR_ID, [60])
        self.assertEqual((prev, curr), ({60: 2}, {60: 3}))

    def test_expire_with_fake_clock(self):
        clock = FakeClock()
        tracker = MessageBurstTracker(clock=clock)
        for _ in range(3):
            tracker.record(GUILD_ID, ACTOR_ID, [60])
        self.assertEqual(tracker.count(GUILD_ID, ACTOR_ID, 60), 3)
        clock.advance(61)
        self.assertEqual(tracker.count(GUILD_ID, ACTOR_ID, 60), 0)
        # After expiry the next messages re-count from zero.
        prev, curr = tracker.record(GUILD_ID, ACTOR_ID, [60])
        self.assertEqual((prev, curr), ({60: 0}, {60: 1}))

    def test_isolation_per_guild_and_actor(self):
        clock = FakeClock()
        tracker = MessageBurstTracker(clock=clock)
        tracker.record(GUILD_ID, ACTOR_ID, [60])
        tracker.record(GUILD_ID, ACTOR_ID, [60])
        tracker.record(GUILD_ID, ACTOR2_ID, [60])
        tracker.record(GUILD2_ID, ACTOR_ID, [60])
        self.assertEqual(tracker.count(GUILD_ID, ACTOR_ID, 60), 2)
        self.assertEqual(tracker.count(GUILD_ID, ACTOR2_ID, 60), 1)
        self.assertEqual(tracker.count(GUILD2_ID, ACTOR_ID, 60), 1)
        self.assertEqual(tracker.count(GUILD2_ID, ACTOR2_ID, 60), 0)

    def test_memory_bound_actor_lru_and_per_actor_cap(self):
        clock = FakeClock()
        tracker = MessageBurstTracker(clock=clock, max_actors=3, max_per_actor=5)
        for i in range(10):
            tracker.record(GUILD_ID, f"actor-{i}", [60])
        self.assertEqual(len(tracker), 3)
        self.assertEqual(tracker.count(GUILD_ID, "actor-0", 60), 0)  # evicted
        self.assertEqual(tracker.count(GUILD_ID, "actor-9", 60), 1)
        for _ in range(20):
            tracker.record(GUILD_ID, ACTOR_ID, [600])
        stamps = tracker.timestamps(GUILD_ID, ACTOR_ID)
        self.assertEqual(len(stamps), 5)
        # Default caps follow core constants.
        default = MessageBurstTracker(clock=clock)
        self.assertEqual(default.max_per_actor, fc.BURST_MAX_COUNT)

    def test_stores_timestamps_only_never_content(self):
        clock = FakeClock()
        tracker = MessageBurstTracker(clock=clock)
        cog = bare_cog(tracker)
        rule = make_rule()
        for _ in range(3):
            event = make_event(content=SECRET, _content_match_view=SECRET)
            with patch.dict(os.environ, {"FLOW_BURST_CONDITIONS_ENABLED": "1"}):
                cog._apply_burst_counts(event, None, None, [rule])
        stamps = tracker.timestamps(GUILD_ID, ACTOR_ID)
        self.assertEqual(len(stamps), 3)
        self.assertTrue(all(isinstance(ts, float) for ts in stamps))
        self.assertNotIn(SECRET, repr(stamps))
        # The fed event carries counts only, no retained content keys added.
        self.assertEqual(event["_burst_counts"], {60: 3})


class TestBurstMatching(unittest.TestCase):
    COND = {"kind": "msg_burst", "count": 3, "window_seconds": 60}

    def _ev(self, prev, curr, **over):
        return make_event(_burst_prev_counts={60: prev}, _burst_counts={60: curr}, **over)

    def test_crossing_only(self):
        self.assertTrue(fc.condition_matches(self.COND, self._ev(2, 3)))
        self.assertFalse(fc.condition_matches(self.COND, self._ev(0, 2)))   # below
        self.assertFalse(fc.condition_matches(self.COND, self._ev(3, 4)))   # already over
        self.assertFalse(fc.condition_matches(self.COND, self._ev(4, 5)))   # later in window
        self.assertTrue(fc.condition_matches(self.COND, self._ev(0, 3)))    # jump crosses

    def test_missing_or_wrong_shape_counts_fail_closed(self):
        self.assertFalse(fc.condition_matches(self.COND, make_event()))
        self.assertFalse(fc.condition_matches(
            self.COND, make_event(_burst_counts={60: 3})))  # no prev
        self.assertFalse(fc.condition_matches(self.COND, self._ev(2, "x")))
        self.assertFalse(fc.condition_matches(self.COND, self._ev(-1, 3)))
        self.assertFalse(fc.condition_matches(self.COND, self._ev(2, 3, type="level_up")))
        self.assertFalse(fc.condition_matches(self.COND, self._ev(2, 3, guild_id=None)))
        self.assertFalse(fc.condition_matches(self.COND, self._ev(2, 3, internal_hop=True)))
        # String keys (serialised shape) still work.
        ev = make_event(_burst_prev_counts={"60": 2}, _burst_counts={"60": 3})
        self.assertTrue(fc.condition_matches(self.COND, ev))

    def test_cog_driven_cross_expire_recross(self):
        clock = FakeClock()
        cog = bare_cog(MessageBurstTracker(clock=clock))
        rule = make_rule()
        cond = rule["conditions"][0]
        fired = []
        with patch.dict(os.environ, {"FLOW_BURST_CONDITIONS_ENABLED": "1"}):
            for i in range(4):
                ev = make_event()
                cog._apply_burst_counts(ev, None, None, [rule])
                fired.append(fc.condition_matches(cond, ev))
            self.assertEqual(fired, [False, False, True, False])
            clock.advance(61)  # window expires; count drops below threshold
            fired = []
            for _ in range(3):
                ev = make_event()
                cog._apply_burst_counts(ev, None, None, [rule])
                fired.append(fc.condition_matches(cond, ev))
            self.assertEqual(fired, [False, False, True])

    def test_cog_isolation(self):
        clock = FakeClock()
        cog = bare_cog(MessageBurstTracker(clock=clock))
        rule = make_rule()
        cond = rule["conditions"][0]
        with patch.dict(os.environ, {"FLOW_BURST_CONDITIONS_ENABLED": "1"}):
            for actor in (ACTOR_ID, ACTOR2_ID, ACTOR_ID, ACTOR2_ID):
                ev = make_event(actor_id=actor)
                cog._apply_burst_counts(ev, None, None, [rule])
                self.assertFalse(fc.condition_matches(cond, ev))
            ev = make_event(actor_id=ACTOR_ID)
            cog._apply_burst_counts(ev, None, None, [rule])
            self.assertTrue(fc.condition_matches(cond, ev))


class TestBurstValidationParserGraph(unittest.TestCase):
    def _validate(self, conditions, event_type="message_created"):
        return fc.validate_rule({
            "event_type": event_type, "conditions": conditions,
            "actions": [{"kind": "send_message", "template": "hi"}]})

    def test_valid_and_defaults_and_alias_normalises(self):
        ok, reason, norm = self._validate(
            [{"kind": "msg_burst", "count": 20, "window_seconds": 180}])
        self.assertTrue(ok, reason)
        self.assertEqual(norm["conditions"][0],
                         {"kind": "msg_burst", "count": 20, "window_seconds": 180})
        ok, _, norm = self._validate(
            [{"kind": "message_velocity_at_least", "count": 5, "window_seconds": 90}])
        self.assertTrue(ok)
        self.assertEqual(norm["conditions"][0]["kind"], "msg_burst")
        ok, _, norm = self._validate([{"kind": "msg_burst"}])
        self.assertTrue(ok)
        self.assertEqual(norm["conditions"][0]["count"], fc.BURST_DEFAULT_COUNT)
        self.assertEqual(norm["conditions"][0]["window_seconds"],
                         fc.BURST_DEFAULT_WINDOW_SECONDS)

    def test_only_on_message_created(self):
        ok, reason, _ = self._validate(
            [{"kind": "msg_burst", "count": 3, "window_seconds": 60}],
            event_type="level_up")
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_condition")

    def test_tampered_params_rejected_and_never_match(self):
        bads = [
            {"kind": "msg_burst", "count": 0, "window_seconds": 60},
            {"kind": "msg_burst", "count": 101, "window_seconds": 60},
            {"kind": "msg_burst", "count": True, "window_seconds": 60},
            {"kind": "msg_burst", "count": 3.0, "window_seconds": 60},
            {"kind": "msg_burst", "count": "3x", "window_seconds": 60},
            {"kind": "msg_burst", "count": 3, "window_seconds": 0},
            {"kind": "msg_burst", "count": 3, "window_seconds": 601},
            {"kind": "msg_burst", "count": 3, "window_seconds": False},
            {"kind": "msg_burst", "count": 3, "window_seconds": 60.5},
            {"kind": "msg_burst", "count": -1, "window_seconds": 60},
        ]
        ev = make_event(_burst_prev_counts={60: 2}, _burst_counts={60: 3})
        for bad in bads:
            ok, reason, _ = self._validate([bad])
            self.assertFalse(ok, bad)
            self.assertEqual(reason, "bad_condition")
            self.assertFalse(fc.condition_matches(bad, ev), bad)

    def test_parser_valid_forms(self):
        cases = {
            "msg_burst=20/3m": (20, 180),
            "msg_burst=5/90s": (5, 90),
            "msg_burst=5/90": (5, 90),
            "msg_burst=7": (7, 180),
            "msg_burst=100/600s": (100, 600),
            "msg_burst=1/1s": (1, 1),
            "message_velocity_at_least=4/2m": (4, 120),
        }
        for segment, (count, window) in cases.items():
            data, err = parse_add_rest(
                f"B | on=message_created | {segment} | action=send_message text=hi",
                guild_id=GUILD_ID)
            self.assertEqual(err, "", segment)
            self.assertEqual(data["conditions"][0],
                             {"kind": "msg_burst", "count": count,
                              "window_seconds": window}, segment)
            ok, reason, _ = fc.validate_rule(data)
            self.assertTrue(ok, (segment, reason))

    def test_parser_rejects_bad_burst_and_split_grammar(self):
        for segment in ("msg_burst=0/10s", "msg_burst=101/10s", "msg_burst=20/601",
                        "msg_burst=20/11m", "msg_burst=20/x", "msg_burst=/10s",
                        "msg_burst=20/", "msg_burst=20/10x", "msg_burst=-5/10s",
                        "msg_burst=1.5/10s", "msg_burst=20/10s/5", "msg_burst=",
                        "msg_burst=20 / 3m", "msg_burst=20/0s"):
            data, err = parse_add_rest(
                f"B | on=message_created | {segment} | action=send_message text=hi",
                guild_id=GUILD_ID)
            self.assertIsNone(data, segment)
            self.assertEqual(err, "bad_burst", segment)
        # Split grammar deliberately not accepted.
        data, err = parse_add_rest(
            "B | on=message_created | burst_count=20 | action=send_message text=hi",
            guild_id=GUILD_ID)
        self.assertIsNone(data)
        self.assertEqual(err, "unknown_option")

    def test_graph_round_trip_and_alias(self):
        ok, reason, norm = self._validate(
            [{"kind": "msg_burst", "count": 3, "window_seconds": 60}])
        self.assertTrue(ok, reason)
        record = {"event_type": "message_created", "conditions": norm["conditions"],
                  "actions": [{"kind": "send_message", "template": "hi"}]}
        # rule_to_graph needs a record shaped like a stored rule.
        stored = {"event_type": "message_created", "name": "B",
                  "conditions": norm["conditions"],
                  "actions": [{"kind": "send_message", "template": "hi"}]}
        graph = fc.rule_to_graph(stored)
        ok_g, reason_g, _ = fc.validate_graph(graph)
        self.assertTrue(ok_g, reason_g)
        ok2, reason2, norm2 = fc.graph_to_rule(graph)
        self.assertTrue(ok2, reason2)
        self.assertEqual(norm2["conditions"], stored["conditions"])
        # Alias kind in a graph node validates and normalises via conversion.
        alias_graph = fc.rule_to_graph(stored)
        for node in alias_graph["nodes"]:
            if node["type"] == "condition":
                node["kind"] = "message_velocity_at_least"
        ok_g, reason_g, _ = fc.validate_graph(alias_graph)
        self.assertTrue(ok_g, reason_g)
        ok2, reason2, norm2 = fc.graph_to_rule(alias_graph)
        self.assertTrue(ok2, reason2)
        self.assertEqual(norm2["conditions"][0]["kind"], "msg_burst")


class TestBurstFeatureGate(unittest.TestCase):
    def _crossing_event(self):
        return make_event(_burst_prev_counts={60: 2}, _burst_counts={60: 3})

    def test_default_off_from_env(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(fc.burst_conditions_enabled())
        with patch.dict(os.environ, {"FLOW_BURST_CONDITIONS_ENABLED": "1"}):
            self.assertTrue(fc.burst_conditions_enabled())
        with patch.dict(os.environ, {"FLOW_ENABLED": "1"}, clear=True):
            self.assertFalse(fc.burst_conditions_enabled())

    def test_feature_off_denies_feature_off(self):
        decisions = decide(self._crossing_event(), [make_rule()],
                           burst_feature_off=True)
        self.assertEqual(len(decisions), 1)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "feature_off"))

    def test_env_default_off_denies_via_dispatcher(self):
        with patch.dict(os.environ, {"FLOW_ENABLED": "1"}, clear=True):
            decisions, _ = fc.dispatch_decisions(
                self._crossing_event(), [make_rule()],
                ctx_for=lambda r, a, e: ceiling_ctx(),
                limiter=fc.FlowLimiter(), panic_locked=False,
                content_feature_off=True)
        self.assertEqual(decisions[0]["reason"], "feature_off")

    def test_enabled_crossing_executes(self):
        decisions = decide(self._crossing_event(), [make_rule()])
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0]["outcome"], "executed")

    def test_feature_off_cog_does_not_record(self):
        clock = FakeClock()
        tracker = MessageBurstTracker(clock=clock)
        cog = bare_cog(tracker)
        rule = make_rule()
        with patch.dict(os.environ, {}, clear=True):
            ev = make_event()
            cog._apply_burst_counts(ev, None, None, [rule])
        self.assertNotIn("_burst_counts", ev)
        self.assertEqual(len(tracker), 0)

    def test_bot_and_hop_events_never_record(self):
        clock = FakeClock()
        tracker = MessageBurstTracker(clock=clock)
        cog = bare_cog(tracker)
        rule = make_rule()
        with patch.dict(os.environ, {"FLOW_BURST_CONDITIONS_ENABLED": "1"}):
            for over in ({"actor_is_bot": True}, {"origin": "bot"},
                         {"origin": "flow"}, {"internal_hop": True}):
                cog._apply_burst_counts(make_event(**over), None, None, [rule])
        self.assertEqual(len(tracker), 0)

    def test_dry_run_synthesises_crossing_without_recording(self):
        clock = FakeClock()
        tracker = MessageBurstTracker(clock=clock)
        cog = bare_cog(tracker)
        ev = make_event()
        cog._apply_burst_counts(ev, None, None, [make_rule()], dry_run=True)
        self.assertEqual(ev["_burst_prev_counts"], {60: 2})
        self.assertEqual(ev["_burst_counts"], {60: 3})
        self.assertEqual(len(tracker), 0)
        self.assertTrue(fc.condition_matches(make_rule()["conditions"][0], ev))


if __name__ == "__main__":
    unittest.main()
