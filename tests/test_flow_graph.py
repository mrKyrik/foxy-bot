"""FLOW-WEB-N8N-API core graph tests: rule<->graph round-trips and
validation rejections (core/flows.py graph section).

Pins: representative rules (level->role, voice->message, leave->
timeout, plus Phase-2 reaction/reward params) round-trip through
validate_rule unchanged in BOTH directions; every graph shape a rule
cannot express (branching, cycles, disconnected, second trigger,
unknown kinds/params, cap breaches, bad positions/edges) is rejected
with a stable reason instead of converting lossily; generated layouts
fill missing positions deterministically.
"""

import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core import flows as fc  # noqa: E402

ROLE_ID = "555666777888999000"
CHANNEL_ID = "222333444555666777"


def _rule(body):
    ok, reason, normalised = fc.validate_rule(body)
    assert ok, reason
    return normalised


def _graph(nodes, edges):
    return {"nodes": nodes, "edges": edges}


def _trigger(kind="level_up", node_id="trigger", **extra):
    node = {"id": node_id, "type": "trigger", "kind": kind, "params": {}}
    node.update(extra)
    return node


def _condition(kind, params, node_id="c1"):
    return {"id": node_id, "type": "condition", "kind": kind,
            "params": params}


def _action(kind, params, node_id="a1"):
    return {"id": node_id, "type": "action", "kind": kind,
            "params": params}


ROUND_TRIP_BODIES = [
    {  # level -> role (owner example 1)
        "name": "Level 15 reward", "event_type": "level_up",
        "conditions": [{"kind": "level_at_least", "level": 15}],
        "actions": [{"kind": "grant_role", "role_id": ROLE_ID}],
    },
    {  # voice join -> message (owner example 2, safe form)
        "name": "Voice hello", "event_type": "voice_join",
        "conditions": [],
        "actions": [{"kind": "send_message", "channel_id": CHANNEL_ID,
                     "template": "hi {user} joined {channel}"}],
    },
    {  # voice leave -> timeout (owner example 3, capped form)
        "name": "Leave timeout", "event_type": "voice_leave",
        "conditions": [{"kind": "actor_has_role", "role_id": ROLE_ID}],
        "actions": [{"kind": "timeout_member", "minutes": 30}],
    },
    {  # two conditions + two actions, order preserved
        "name": "Combo", "event_type": "member_join",
        "conditions": [{"kind": "actor_lacks_role", "role_id": ROLE_ID},
                       {"kind": "channel_is", "channel_id": CHANNEL_ID}],
        "actions": [{"kind": "send_message", "channel_id": None,
                     "template": "welcome {user.name}"},
                    {"kind": "grant_role", "role_id": ROLE_ID}],
    },
    {  # Phase-2 params the plain dashboard form cannot carry
        "name": "Rewards", "event_type": "level_up",
        "conditions": [{"kind": "level_at_least", "level": 5}],
        "actions": [{"kind": "add_reaction", "emoji": "\U0001F389",
                     "channel_id": CHANNEL_ID},
                    {"kind": "grant_xp", "amount": 250},
                    {"kind": "untimeout_member"}],
    },
]


class TestGraphRoundTrips(unittest.TestCase):

    def test_rule_graph_rule_equivalence(self):
        for body in ROUND_TRIP_BODIES:
            with self.subTest(rule=body["name"]):
                normalised = _rule(body)
                graph = fc.rule_to_graph(normalised)
                ok, reason, chain = fc.validate_graph(graph)
                self.assertTrue(ok, reason)
                ok, reason, back = fc.graph_to_rule(graph, name=body["name"])
                self.assertTrue(ok, reason)
                self.assertEqual(back, normalised)
                self.assertEqual(fc.rule_version(back),
                                 fc.rule_version(normalised))

    def test_generated_graph_is_a_linear_chain(self):
        graph = fc.rule_to_graph(_rule(ROUND_TRIP_BODIES[0]))
        kinds = [n["type"] for n in graph["nodes"]]
        self.assertEqual(kinds, ["trigger", "condition", "action"])
        self.assertEqual(
            [(e["from"], e["to"]) for e in graph["edges"]],
            [("trigger", "condition1"), ("condition1", "action1")])
        positions = [n["position"] for n in graph["nodes"]]
        self.assertEqual(positions[0], {"x": 0, "y": 0})
        self.assertTrue(all(p["y"] == 0 for p in positions))
        self.assertLess(positions[0]["x"], positions[1]["x"])

    def test_graph_rule_graph_is_stable(self):
        normalised = _rule(ROUND_TRIP_BODIES[3])
        first = fc.rule_to_graph(normalised)
        ok, _r, back = fc.graph_to_rule(first, name="Combo")
        self.assertTrue(ok)
        second = fc.rule_to_graph(back)
        ok, _r, chain = fc.validate_graph(second)
        self.assertTrue(ok)
        self.assertEqual([n["kind"] for n in chain],
                         ["member_join", "actor_lacks_role", "channel_is",
                          "send_message", "grant_role"])

    def test_missing_positions_get_generated_layout(self):
        graph = _graph(
            [_trigger(), _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "a1"}])
        ok, reason, chain = fc.validate_graph(graph)
        self.assertTrue(ok, reason)
        self.assertEqual(chain[1]["position"],
                         {"x": fc.GRAPH_GENERATED_STEP_X, "y": 0})

    def test_custom_positions_preserved(self):
        graph = _graph(
            [_trigger(position={"x": 10, "y": 20}),
             _action("grant_role", {"role_id": ROLE_ID},
                     node_id="act9")],
            [{"from": "trigger", "to": "act9"}])
        ok, reason, chain = fc.validate_graph(graph)
        self.assertTrue(ok, reason)
        self.assertEqual(chain[0]["position"], {"x": 10, "y": 20})
        self.assertEqual(chain[1]["id"], "act9")

    def test_channel_id_none_param_is_absent(self):
        graph = _graph(
            [_trigger("voice_join"),
             _action("send_message",
                     {"template": "hi", "channel_id": None})],
            [{"from": "trigger", "to": "a1"}])
        ok, reason, normalised = fc.graph_to_rule(graph, name="x")
        self.assertTrue(ok, reason)
        self.assertEqual(normalised["actions"][0]["channel_id"], None)


class TestGraphRejections(unittest.TestCase):

    def assert_rejected(self, graph, reason):
        ok, actual, _chain = fc.validate_graph(graph)
        self.assertFalse(ok)
        self.assertEqual(actual, reason)
        ok2, actual2, _n = fc.graph_to_rule(graph)
        self.assertFalse(ok2)
        self.assertEqual(actual2, reason)

    def test_cycle_rejected(self):
        graph = _graph(
            [_trigger(), _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "a1"}, {"from": "a1", "to": "trigger"}])
        # indegree of trigger via the walk: a1->trigger forms a loop.
        ok, reason, _c = fc.validate_graph(graph)
        self.assertFalse(ok)
        self.assertIn(reason, ("cycle", "branching"))

    def test_self_loop_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(), _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "a1"}, {"from": "a1", "to": "a1"}]),
            "self_loop")

    def test_two_triggers_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(), _trigger(node_id="t2"),
             _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "a1"}, {"from": "t2", "to": "a1"}]),
            "trigger_count")

    def test_no_trigger_rejected(self):
        self.assert_rejected(_graph(
            [_action("grant_role", {"role_id": ROLE_ID})], []),
            "trigger_count")

    def test_branching_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(),
             _condition("level_at_least", {"level": 5}, node_id="c1"),
             _condition("level_at_least", {"level": 9}, node_id="c2"),
             _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "c1"},
             {"from": "trigger", "to": "c2"},
             {"from": "c1", "to": "a1"}, {"from": "c2", "to": "a1"}]),
            "branching")

    def test_disconnected_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(),
             _action("grant_role", {"role_id": ROLE_ID}),
             _action("revoke_role", {"role_id": ROLE_ID}, node_id="a2")],
            [{"from": "trigger", "to": "a1"}]),
            "disconnected")

    def test_dangling_edge_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(), _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "ghost"}]),
            "dangling_edge")

    def test_duplicate_edge_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(), _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "a1"},
             {"from": "trigger", "to": "a1"}]),
            "duplicate_edge")

    def test_action_before_condition_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(),
             _action("grant_role", {"role_id": ROLE_ID}),
             _condition("level_at_least", {"level": 5})],
            [{"from": "trigger", "to": "a1"}, {"from": "a1", "to": "c1"}]),
            "bad_edge_order")

    def test_unknown_action_kind_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(), _action("ban_member", {})],
            [{"from": "trigger", "to": "a1"}]),
            "bad_action_kind")

    def test_unknown_condition_kind_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(), _condition("message_contains", {"x": 1}),
             _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "c1"}, {"from": "c1", "to": "a1"}]),
            "bad_condition_kind")

    def test_unknown_event_kind_rejected(self):
        self.assert_rejected(_graph(
            [_trigger("message_create"),
             _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "a1"}]),
            "bad_trigger_kind")

    def test_unknown_param_key_rejected_not_dropped(self):
        # role_id IS a grant param, but "everyone" has no rule form:
        # it must reject, never silently convert to mentioning all.
        self.assert_rejected(_graph(
            [_trigger(),
             _action("send_message", {"template": "hi", "everyone": True})],
            [{"from": "trigger", "to": "a1"}]),
            "bad_params")

    def test_trigger_params_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(params={"level": 15}),
             _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "a1"}]),
            "bad_params")

    def test_nested_param_value_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(),
             _action("grant_role", {"role_id": {"id": ROLE_ID}})],
            [{"from": "trigger", "to": "a1"}]),
            "bad_params")

    def test_too_many_actions_rejected(self):
        nodes = [_trigger()] + [
            _action("grant_role", {"role_id": ROLE_ID}, node_id=f"a{i}")
            for i in range(1, 5)]
        edges = [{"from": "trigger", "to": "a1"}] + [
            {"from": f"a{i}", "to": f"a{i+1}"} for i in range(1, 4)]
        self.assert_rejected(_graph(nodes, edges), "too_many_actions")

    def test_no_actions_rejected(self):
        self.assert_rejected(_graph([_trigger()], []), "no_actions")

    def test_graph_condition_cap_rejected(self):
        nodes = [_trigger()] + [
            _condition("level_at_least", {"level": i}, node_id=f"c{i}")
            for i in range(1, fc.GRAPH_MAX_CONDITIONS + 2)]
        nodes.append(_action("grant_role", {"role_id": ROLE_ID},
                             node_id="a9"))
        ids = ["trigger"] + [f"c{i}" for i in range(1, fc.GRAPH_MAX_CONDITIONS + 2)] + ["a9"]
        edges = [{"from": a, "to": b} for a, b in zip(ids, ids[1:])]
        ok, reason, _c = fc.validate_graph(_graph(nodes, edges))
        self.assertFalse(ok)
        self.assertIn(reason, ("too_many_nodes", "too_many_conditions"))

    def test_rule_condition_cap_still_binds_conversion(self):
        # 4 conditions pass the graph cap (5) but validate_rule caps
        # at MAX_CONDITIONS_PER_RULE: the graph path must not widen it.
        nodes = [_trigger()] + [
            _condition("level_at_least", {"level": i}, node_id=f"c{i}")
            for i in range(1, 5)]
        nodes.append(_action("grant_role", {"role_id": ROLE_ID},
                             node_id="a9"))
        ids = ["trigger", "c1", "c2", "c3", "c4", "a9"]
        edges = [{"from": a, "to": b} for a, b in zip(ids, ids[1:])]
        ok, reason, _n = fc.graph_to_rule(_graph(nodes, edges))
        self.assertFalse(ok)
        self.assertEqual(reason, "too_many_conditions")

    def test_bad_position_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(position={"x": "left", "y": 0}),
             _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "trigger", "to": "a1"}]),
            "bad_position")

    def test_duplicate_node_id_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(),
             _action("grant_role", {"role_id": ROLE_ID}, node_id="trigger")],
            [{"from": "trigger", "to": "trigger"}]),
            "duplicate_node_id")

    def test_bad_node_id_rejected(self):
        self.assert_rejected(_graph(
            [_trigger(node_id="bad id!"),
             _action("grant_role", {"role_id": ROLE_ID})],
            [{"from": "bad id!", "to": "a1"}]),
            "bad_node_id")

    def test_unknown_top_level_key_rejected(self):
        graph = _graph([_trigger()], [])
        graph["workflow"] = {}
        ok, reason, _c = fc.validate_graph(graph)
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_shape")

    def test_bad_param_values_rejected_by_validate_rule(self):
        # Graph shape is fine, values are not: conversion must fail
        # through the validate_rule path with its stable reasons.
        cases = [
            (_action("grant_role", {"role_id": "not-a-snowflake"}),
             "bad_action_params"),
            (_action("timeout_member", {"minutes": 999}),
             "bad_action_params"),
            (_action("send_message", {"template": "{evil.var}"}),
             "unknown_template_var"),
        ]
        for action, reason in cases:
            with self.subTest(action=action["kind"]):
                graph = _graph([_trigger(), action],
                               [{"from": "trigger", "to": "a1"}])
                ok, actual, _n = fc.graph_to_rule(graph)
                self.assertFalse(ok)
                self.assertEqual(actual, reason)


if __name__ == "__main__":
    unittest.main()
