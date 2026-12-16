"""FLOW21 gate-backend pins: execution semantics for gate-compiled shapes.

The dashboard graph editor's visual AND/OR/NOT gates compile to the
existing boolean-group structures in ``core.flows`` (no new condition
kinds, no ``"and"`` op):

- OR gate  -> ``{"op": "or", "children": [<entry>, ...]}`` (any-group)
- NOT gate -> ``{"op": "not", "children": [<one entry>]}`` (not-wrapper)
- AND gate -> the top-level conditions list itself (all-must-match
  conjunction; ``conditions_match`` ANDs entries with one shared leaf
  budget)

These tests pin that truth table through the real dispatch path
(``dispatch_decisions(..., dry_run=True)``) with fake fixtures in the
``test_flows_bool6`` style, plus save-time validation for the depth
and leaf caps, the graph round-trip mirror (``validate_graph`` /
``graph_to_rule`` -> ``validate_rule``), and the tree-walk proof that a
feature-gated leaf nested inside OR/NOT still fails closed
(``feature_off`` denial) when its per-feature gate is off.

Caps pinned here: ``MAX_BOOL_GROUP_DEPTH == 2`` group nestings and
``MAX_LEAF_CONDITIONS_PER_RULE == 3`` leaves total across the rule.
"""
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from core import flows as fc  # noqa: E402

GUILD_ID = "900000000000000101"
ROLE_A = "900000000000000110"
ROLE_B = "900000000000000111"
ROLE_C = "900000000000000112"
CHANNEL_ID = "900000000000000120"
OTHER_CHANNEL = "900000000000000121"
ACTOR_ID = "900000000000000103"

ACTION = {"kind": "send_message", "template": "hi {user}"}


def make_event(**overrides):
    event = {
        "type": "voice_join", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": {ROLE_A},
        "channel_id": CHANNEL_ID, "level": 15, "old_level": 14,
        "trace_id": "trace-gatebackend21", "depth": 0, "origin": "user",
        "values": {"user_id": ACTOR_ID, "user_name": "Actor",
                   "server_name": "Server", "channel_id": CHANNEL_ID,
                   "channel_name": "general"},
    }
    event.update(overrides)
    return event


def validate(conditions, event_type="voice_join"):
    return fc.validate_rule({
        "event_type": event_type, "conditions": conditions,
        "actions": [ACTION],
    })


def has(role):
    return {"kind": "actor_has_role", "role_id": role}


def chan(channel_id=CHANNEL_ID):
    return {"kind": "channel_is", "channel_id": channel_id}


def NOT(entry):
    return {"op": "not", "children": [entry]}


def OR(*entries):
    return {"op": "or", "children": list(entries)}


class GateDispatchCase(unittest.TestCase):
    """Shared dry-run dispatch harness (fake ceiling ctx, bool6 style)."""

    def _rule(self, conditions, event_type="voice_join", state="testing"):
        return {"id": "rule-gatebackend21", "name": "GateBackend",
                "event_type": event_type, "conditions": conditions,
                "actions": [dict(ACTION)], "state": state,
                "created_by": ACTOR_ID, "guild_id": GUILD_ID,
                "owner_role_ids_snapshot": [ROLE_A], "cooldown_seconds": 0}

    def _decide(self, rule, event, **dispatch_kwargs):
        ctx = {
            "owner_is_member": True, "owner_is_guild_owner": False,
            "owner_top_position": 10, "owner_role_ids": {ROLE_A},
            "snapshot_owner_role_ids": {ROLE_A},
            "owner_permissions": {"manage_roles", "moderate_members",
                                  "manage_nicknames"},
            "bot_top_position": 20,
            "bot_permissions": {"manage_roles", "moderate_members",
                                "manage_nicknames", "add_reactions",
                                "send_messages", "view_channel"},
            "target_role_position": 5, "target_role_permissions": set(),
            "target_is_guild_owner": False, "target_member_present": True,
            "target_member_id": ACTOR_ID, "target_is_bot": False,
            "target_top_position": 3, "panic_locked": False,
            "reward_daily_total": 0, "reward_weekly_total": 0,
            "reward_guild_daily_total": 0, "reward_already_paid": False,
        }
        kwargs = {"content_feature_off": False,
                  "burst_feature_off": False,
                  "voice_time_feature_off": False}
        kwargs.update(dispatch_kwargs)
        decisions, _ = fc.dispatch_decisions(
            event, [rule], ctx_for=lambda r, a, e: dict(ctx),
            limiter=fc.FlowLimiter(), dry_run=True, panic_locked=False,
            **kwargs)
        return decisions

    def assertGate(self, conditions, event, expected, event_type="voice_join",
                   **dispatch_kwargs):
        """Validate at save time, then pin the dry-run verdict."""
        ok, reason, norm = validate(conditions, event_type=event_type)
        self.assertTrue(ok, (reason, conditions))
        decisions = self._decide(self._rule(norm["conditions"], event_type),
                                 event, **dispatch_kwargs)
        fired = any(d["outcome"] == "dry_run" for d in decisions)
        self.assertEqual(fired, expected, (conditions, event, decisions))
        # conditions_match must agree with the dispatch verdict.
        self.assertEqual(
            fc.conditions_match(norm["conditions"], event), expected,
            (conditions, event))


class TestOrGate(GateDispatchCase):
    def test_or_matches_when_any_child_matches(self):
        conds = [OR(has(ROLE_B), has(ROLE_A))]
        table = [
            (set(), False),
            ({ROLE_A}, True),
            ({ROLE_B}, True),
            ({ROLE_A, ROLE_B}, True),
            ({ROLE_C}, False),
        ]
        for roles, expected in table:
            with self.subTest(roles=roles):
                self.assertGate(conds, make_event(actor_role_ids=roles),
                                expected)


class TestNotGate(GateDispatchCase):
    def test_not_inverts_its_child(self):
        conds = [NOT(has(ROLE_B))]
        table = [
            (set(), True),
            ({ROLE_A}, True),
            ({ROLE_B}, False),
            ({ROLE_A, ROLE_B}, False),
        ]
        for roles, expected in table:
            with self.subTest(roles=roles):
                self.assertGate(conds, make_event(actor_role_ids=roles),
                                expected)


class TestAndGate(GateDispatchCase):
    """AND = top-level conjunction (there is no ``and`` group op)."""

    def test_and_requires_every_child(self):
        conds = [has(ROLE_A), chan(), NOT(has(ROLE_B))]
        cases = [
            # (roles, channel, expected)
            ({ROLE_A}, CHANNEL_ID, True),
            (set(), CHANNEL_ID, False),
            ({ROLE_B}, CHANNEL_ID, False),
            ({ROLE_A, ROLE_B}, CHANNEL_ID, False),
            ({ROLE_A}, OTHER_CHANNEL, False),
            (set(), OTHER_CHANNEL, False),
        ]
        for roles, channel, expected in cases:
            with self.subTest(roles=roles, channel=channel):
                self.assertGate(
                    conds,
                    make_event(actor_role_ids=roles, channel_id=channel),
                    expected)

    def test_and_op_is_not_a_condition_kind(self):
        # The gate editor must never emit {"op": "and"}: the backend has
        # no such kind, validation rejects it, and a tampered row carrying
        # it fails closed at fire time instead of matching.
        bad = [{"op": "and", "children": [has(ROLE_A), chan()]}]
        ok, reason, _ = validate(bad)
        self.assertEqual((ok, reason), (False, "bad_condition"))
        decisions = self._decide(self._rule(bad), make_event())
        self.assertFalse(any(d["outcome"] == "dry_run" for d in decisions),
                         decisions)
        self.assertFalse(fc.conditions_match(bad, make_event()))


class TestNestedGateEquivalents(GateDispatchCase):
    def test_not_over_or(self):
        conds = [NOT(OR(has(ROLE_A), has(ROLE_B)))]
        table = [
            (set(), True),
            ({ROLE_C}, True),
            ({ROLE_A}, False),
            ({ROLE_B}, False),
            ({ROLE_A, ROLE_B}, False),
        ]
        for roles, expected in table:
            with self.subTest(roles=roles):
                self.assertGate(conds, make_event(actor_role_ids=roles),
                                expected)

    def test_or_inside_top_level_and(self):
        # OR over AND-shaped siblings: A AND (B OR channel_is) — the OR
        # gate sits as one entry of the top-level AND conjunction.
        conds = [has(ROLE_A), OR(has(ROLE_B), chan())]
        cases = [
            ({ROLE_A}, CHANNEL_ID, True),          # channel satisfies OR
            ({ROLE_A, ROLE_B}, OTHER_CHANNEL, True),
            ({ROLE_A}, OTHER_CHANNEL, False),      # neither OR child
            ({ROLE_B}, CHANNEL_ID, False),         # AND sibling A missing
            (set(), CHANNEL_ID, False),
        ]
        for roles, channel, expected in cases:
            with self.subTest(roles=roles, channel=channel):
                self.assertGate(
                    conds,
                    make_event(actor_role_ids=roles, channel_id=channel),
                    expected)

    def test_or_over_not_children(self):
        # OR(NOT A, B) == implication A -> B: depth 2, within cap.
        conds = [OR(NOT(has(ROLE_A)), has(ROLE_B))]
        table = [
            (set(), True),
            ({ROLE_A}, False),
            ({ROLE_B}, True),
            ({ROLE_A, ROLE_B}, True),
        ]
        for roles, expected in table:
            with self.subTest(roles=roles):
                self.assertGate(conds, make_event(actor_role_ids=roles),
                                expected)


class TestCapsAtValidation(GateDispatchCase):
    def test_depth_two_accepted_depth_three_rejected(self):
        self.assertEqual(fc.MAX_BOOL_GROUP_DEPTH, 2)
        ok, reason, _ = validate([NOT(OR(has(ROLE_A), has(ROLE_B)))])
        self.assertTrue(ok, reason)
        depth3 = [
            NOT(NOT(OR(has(ROLE_A), has(ROLE_B)))),
            OR(NOT(OR(has(ROLE_A), has(ROLE_B))), has(ROLE_C)),
            NOT(OR(NOT(has(ROLE_A)), has(ROLE_B))),
        ]
        for bad in depth3:
            with self.subTest(bad=bad):
                ok, reason, _ = validate([bad])
                self.assertEqual((ok, reason), (False, "bad_condition"))

    def test_leaf_cap_three_rejected_at_validation(self):
        self.assertEqual(fc.MAX_LEAF_CONDITIONS_PER_RULE, 3)
        over = [
            [OR(has(ROLE_A), has(ROLE_B)), OR(has(ROLE_C), has(ROLE_A))],
            [OR(has(ROLE_A), has(ROLE_B), has(ROLE_C), has(ROLE_A))],
            [has(ROLE_A), has(ROLE_B), has(ROLE_C), has(ROLE_A)],
            [NOT(has(ROLE_A)), OR(has(ROLE_B), has(ROLE_C)), chan()],
        ]
        for conds in over:
            with self.subTest(conds=conds):
                ok, reason, _ = validate(conds)
                self.assertEqual((ok, reason),
                                 (False, "too_many_conditions"))
        # Exactly at the cap, reorganised by groups, is accepted.
        ok, reason, _ = validate(
            [NOT(has(ROLE_B)), OR(has(ROLE_C), chan())])
        self.assertTrue(ok, reason)

    def test_over_cap_and_over_depth_fail_closed_at_fire_time(self):
        # Tampered rows that never saw validate_rule must not match.
        tampered = [
            [OR(has(ROLE_A), has(ROLE_B)), OR(has(ROLE_C), has(ROLE_A))],
            [NOT(NOT(OR(has(ROLE_A), has(ROLE_B))))],
        ]
        for conds in tampered:
            with self.subTest(conds=conds):
                decisions = self._decide(self._rule(conds), make_event())
                self.assertFalse(
                    any(d["outcome"] == "dry_run" for d in decisions),
                    decisions)


class TestGraphMirror(GateDispatchCase):
    """validate_graph -> graph_to_rule must mirror validate_rule caps."""

    def _roundtrip(self, conditions):
        ok, reason, norm = validate(conditions)
        self.assertTrue(ok, reason)
        graph = fc.rule_to_graph({
            "event_type": "voice_join", "conditions": norm["conditions"],
            "actions": [ACTION]})
        ok, reason, chain = fc.validate_graph(graph)
        self.assertTrue(ok, reason)
        ok, reason, back = fc.graph_to_rule(graph)
        self.assertTrue(ok, reason)
        self.assertEqual(back["conditions"], norm["conditions"])

    def test_valid_gate_shapes_round_trip_through_graph(self):
        for conds in (
                [OR(has(ROLE_B), has(ROLE_A))],
                [NOT(has(ROLE_B))],
                [has(ROLE_A), chan(), NOT(has(ROLE_B))],
                [NOT(OR(has(ROLE_A), has(ROLE_B)))],
                [has(ROLE_A), OR(has(ROLE_B), chan())],
                [OR(NOT(has(ROLE_A)), has(ROLE_B))],
        ):
            with self.subTest(conds=conds):
                self._roundtrip(conds)

    def test_depth_over_cap_rejected_through_graph(self):
        graph = fc.rule_to_graph({
            "event_type": "voice_join",
            "conditions": [NOT(NOT(OR(has(ROLE_A), has(ROLE_B))))],
            "actions": [ACTION]})
        ok, reason, _ = fc.graph_to_rule(graph)
        self.assertFalse(ok)
        self.assertIn(reason, ("bad_params", "bad_condition"))

    def test_leaf_over_cap_rejected_through_graph(self):
        graph = fc.rule_to_graph({
            "event_type": "voice_join",
            "conditions": [OR(has(ROLE_A), has(ROLE_B)),
                           OR(has(ROLE_C), has(ROLE_A))],
            "actions": [ACTION]})
        ok, reason, _ = fc.graph_to_rule(graph)
        self.assertEqual((ok, reason), (False, "too_many_conditions"))


class TestFeatureGatedLeafNested(GateDispatchCase):
    """Tree-walk proof: a gated leaf inside OR/NOT fails closed when its
    per-feature gate is off — negation/grouping cannot dodge the scan."""

    def _assert_feature_off(self, rule, event, **flag):
        decisions = self._decide(rule, event, **flag)
        self.assertTrue(
            any(d.get("outcome") == "denied_ceiling"
                and d.get("reason") == "feature_off" for d in decisions),
            decisions)
        self.assertFalse(any(d["outcome"] == "dry_run" for d in decisions),
                         decisions)

    def test_burst_leaf_inside_or_fails_closed_when_gate_off(self):
        burst = {"kind": "msg_burst", "count": 5, "window_seconds": 60}
        conds = [OR(burst, has(ROLE_A))]
        rule = self._rule(conds, event_type="message_created",
                          state="enabled")
        self.assertTrue(fc._rule_has_burst_condition(rule))
        event = make_event(type="message_created", actor_role_ids={ROLE_A},
                           _burst_counts={60: 9}, _burst_prev_counts={60: 9})
        self._assert_feature_off(rule, event, burst_feature_off=True)
        # Gate on: the OR sibling matches and the rule dry-runs.
        decisions = self._decide(rule, event, burst_feature_off=False)
        self.assertTrue(any(d["outcome"] == "dry_run" for d in decisions),
                        decisions)

    def test_burst_leaf_inside_not_fails_closed_when_gate_off(self):
        burst = {"kind": "msg_burst", "count": 5, "window_seconds": 60}
        conds = [NOT(burst)]
        rule = self._rule(conds, event_type="message_created",
                          state="enabled")
        self.assertTrue(fc._rule_has_burst_condition(rule))
        # prev == current == 9: no crossing, so NOT(burst) would match if
        # the gate scan were dodged — it must still deny feature_off.
        event = make_event(type="message_created",
                           _burst_counts={60: 9}, _burst_prev_counts={60: 9})
        self._assert_feature_off(rule, event, burst_feature_off=True)
        decisions = self._decide(rule, event, burst_feature_off=False)
        self.assertTrue(any(d["outcome"] == "dry_run" for d in decisions),
                        decisions)

    def test_voice_leaf_inside_or_fails_closed_when_gate_off(self):
        voice = {"kind": "voice_minutes_at_least", "minutes": 30}
        conds = [OR(voice, has(ROLE_A))]
        rule = self._rule(conds, event_type="voice_leave", state="enabled")
        self.assertTrue(fc._rule_has_voice_time_condition(rule))
        event = make_event(type="voice_leave", actor_role_ids={ROLE_A},
                           voice_minutes=99, stream_minutes=99)
        self._assert_feature_off(rule, event, voice_time_feature_off=True)
        decisions = self._decide(rule, event, voice_time_feature_off=False)
        self.assertTrue(any(d["outcome"] == "dry_run" for d in decisions),
                        decisions)

    def test_content_leaf_inside_not_fails_closed_when_gate_off(self):
        content = {"kind": "content_word", "literal": "hello"}
        conds = [NOT(content)]
        rule = self._rule(conds, event_type="message_created",
                          state="enabled")
        self.assertTrue(fc._rule_has_content_condition(rule))
        event = make_event(type="message_created",
                           **{"_content_match_view": "hello there"})
        self._assert_feature_off(rule, event, content_feature_off=True)
        # Gate on: the word matches, NOT inverts, no dry-run.
        decisions = self._decide(rule, event, content_feature_off=False)
        self.assertFalse(any(d["outcome"] == "dry_run" for d in decisions),
                         decisions)


if __name__ == "__main__":
    unittest.main()
