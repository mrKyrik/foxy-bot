"""FLOW6 boolean combinators pin tests: per-condition negation and
depth<=2 OR/NOT groups on the flow engine (FLOW-PHASE4-DESIGN §2).

Canonical stored shapes: a plain leaf is byte-identical to legacy;
an OR group is ``{"op": "or", "children": [...]}``; a NOT group is
``{"op": "not", "children": [<one entry>]}``. The leaf cap stays 3
(design D3) counting leaves inside groups, and group nesting depth
stays <=2 (e.g. NOT(OR(...))). Alias shapes from the interrupted
first draft (``{"any_of": [...]}``, a leaf carrying ``"not": True``)
are accepted at validate/fire time and normalised to canonical.
Parser grammar (design §2.2): ``group=any`` ... ``group=end``
segments and ``not_<key>=`` negation; kept aliases ``any_of=<a>;<b>``
(``or=``) and the ``!`` prefix map to the same canonical shapes.
Content leaves inside combinators stay closed on internal hops.
"""
import json
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import parse_add_rest  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "900000000000000001"
ROLE_A = "900000000000000010"
ROLE_B = "900000000000000011"
ROLE_C = "900000000000000012"
CHANNEL_ID = "900000000000000020"
OTHER_CHANNEL = "900000000000000021"
ACTOR_ID = "900000000000000003"

ACTION = {"kind": "send_message", "template": "hi {user}"}


def make_event(**overrides):
    event = {
        "type": "voice_join", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": {ROLE_A},
        "channel_id": CHANNEL_ID, "level": 15, "old_level": 14,
        "trace_id": "trace-bool6", "depth": 0, "origin": "user",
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


def has(role, **extra):
    return {"kind": "actor_has_role", "role_id": role, **extra}


def lvl(n, **extra):
    return {"kind": "level_at_least", "level": n}


def NOT(entry):
    return {"op": "not", "children": [entry]}


def OR(*entries):
    return {"op": "or", "children": list(entries)}


class TestLegacyAnd(unittest.TestCase):
    def test_plain_and_unchanged(self):
        conds = [has(ROLE_A), {"kind": "channel_is", "channel_id": CHANNEL_ID}]
        ok, reason, norm = validate(conds)
        self.assertTrue(ok, reason)
        # Normalised legacy leaves carry no combinator keys.
        self.assertEqual(norm["conditions"], conds)
        self.assertTrue(fc.conditions_match(conds, make_event()))
        self.assertFalse(fc.conditions_match(
            conds, make_event(actor_role_ids=set())))
        self.assertFalse(fc.conditions_match(
            conds, make_event(channel_id=OTHER_CHANNEL)))

    def test_four_plain_leaves_still_capped(self):
        ok, reason, _ = validate([lvl(1)] * 4)
        self.assertEqual((ok, reason), (False, "too_many_conditions"))


class TestNot(unittest.TestCase):
    def test_not_leaf_pass_fail(self):
        conds = [NOT(has(ROLE_B))]
        ok, reason, norm = validate(conds)
        self.assertTrue(ok, reason)
        self.assertEqual(norm["conditions"], conds)
        self.assertTrue(fc.conditions_match(conds, make_event()))
        self.assertFalse(fc.conditions_match(
            conds, make_event(actor_role_ids={ROLE_A, ROLE_B})))

    def test_alias_not_leaf_normalises_to_canonical(self):
        alias = [{"kind": "actor_has_role", "role_id": ROLE_B, "not": True}]
        ok, reason, norm = validate(alias)
        self.assertTrue(ok, reason)
        self.assertEqual(norm["conditions"], [NOT(has(ROLE_B))])
        self.assertTrue(fc.conditions_match(alias, make_event()))

    def test_not_false_and_unknown_keys_rejected(self):
        for bad in (has(ROLE_A, **{"not": False}),
                    has(ROLE_A, **{"not": "yes"}),
                    has(ROLE_A, bogus=1),
                    {"kind": "level_at_least", "level": 1, "role_id": ROLE_A}):
            ok, reason, _ = validate([bad])
            self.assertEqual((ok, reason), (False, "bad_condition"), bad)


class TestOrGroup(unittest.TestCase):
    def test_or_pass_fail(self):
        group = OR(has(ROLE_B), has(ROLE_A))
        ok, reason, norm = validate([group])
        self.assertTrue(ok, reason)
        self.assertEqual(norm["conditions"], [group])
        self.assertTrue(fc.conditions_match([group], make_event()))
        self.assertFalse(fc.conditions_match(
            [group], make_event(actor_role_ids=set())))
        self.assertTrue(fc.conditions_match(
            [group], make_event(actor_role_ids={ROLE_B})))

    def test_not_inside_or(self):
        group = OR(NOT(has(ROLE_A)), has(ROLE_B))
        ok, reason, _ = validate([group])
        self.assertTrue(ok, reason)
        # Actor holds A but not B: NOT A false, B false -> group false.
        self.assertFalse(fc.conditions_match([group], make_event()))
        # Actor holds neither: NOT A true -> group true.
        self.assertTrue(fc.conditions_match(
            [group], make_event(actor_role_ids=set())))
        # Actor holds B: group true regardless.
        self.assertTrue(fc.conditions_match(
            [group], make_event(actor_role_ids={ROLE_A, ROLE_B})))

    def test_not_or_depth2(self):
        conds = [NOT(OR(has(ROLE_A), has(ROLE_B)))]
        ok, reason, norm = validate(conds)
        self.assertTrue(ok, reason)
        self.assertEqual(norm["conditions"], conds)
        self.assertFalse(fc.conditions_match(conds, make_event()))
        self.assertTrue(fc.conditions_match(
            conds, make_event(actor_role_ids=set())))

    def test_not_and_or_combined_top_level(self):
        conds = [NOT(has(ROLE_B)), OR(has(ROLE_C), lvl(10))]
        ok, reason, norm = validate(conds)
        self.assertTrue(ok, reason)
        self.assertEqual(norm["conditions"], conds)
        # lvl(10) is a crossing test: old 9 -> new 15 crosses.
        self.assertTrue(fc.conditions_match(
            conds, make_event(old_level=9, level=15)))
        self.assertFalse(fc.conditions_match(
            conds, make_event(old_level=9, level=15,
                              actor_role_ids={ROLE_B})))
        self.assertFalse(fc.conditions_match(
            conds, make_event(old_level=14, level=15)))


class TestCapsAndDepth(unittest.TestCase):
    def test_leaf_cap_stays_three(self):
        # Design D3: groups reorganise <=3 leaves, they do not multiply.
        conds = [OR(lvl(1), lvl(2)), OR(lvl(1), lvl(2))]  # 4 leaves
        ok, reason, _ = validate(conds)
        self.assertEqual((ok, reason), (False, "too_many_conditions"))

    def test_three_leaves_in_groups_ok(self):
        conds = [NOT(has(ROLE_B)), OR(has(ROLE_C), lvl(10))]
        ok, reason, _ = validate(conds)
        self.assertTrue(ok, reason)

    def test_or_with_four_children_capped(self):
        ok, reason, _ = validate([OR(lvl(1), lvl(2), lvl(3), lvl(4))])
        self.assertEqual((ok, reason), (False, "too_many_conditions"))

    def test_depth_over_two_rejected(self):
        depth3 = NOT(NOT(OR(lvl(1), lvl(2))))
        or_not_or = OR(NOT(OR(lvl(1), lvl(2))), lvl(3))
        for bad in (depth3, or_not_or):
            ok, reason, _ = validate([bad])
            self.assertEqual((ok, reason), (False, "bad_condition"), bad)

    def test_group_shape_rejected(self):
        cases = [
            {"op": "xor", "children": [lvl(1), lvl(2)]},
            {"op": "not", "children": [lvl(1), lvl(2)]},
            {"op": "not", "children": []},
            {"op": "or", "children": [lvl(1)]},
            {"op": "or", "children": []},
            {"op": "or", "children": [lvl(1), lvl(2)], "bogus": 1},
            {"op": "or", "kind": "level_at_least", "children": [lvl(1), lvl(2)]},
            {"any_of": [lvl(1), lvl(2)], "not": True},
            {"children": [lvl(1), lvl(2)]},
        ]
        for bad in cases:
            ok, reason, _ = validate([bad])
            self.assertEqual((ok, reason), (False, "bad_condition"), bad)

    def test_content_in_group_needs_message_event(self):
        group = OR({"kind": "content_word", "literal": "hi"}, has(ROLE_A))
        ok, reason, _ = validate([group], event_type="voice_join")
        self.assertEqual((ok, reason), (False, "bad_condition"))
        ok, reason, _ = validate([group], event_type="message_created")
        self.assertTrue(ok, reason)


class TestTamperedFailClosed(unittest.TestCase):
    def test_malformed_entries_fail_closed(self):
        ev = make_event()
        cases = [
            [{"op": "or", "children": [{"op": "bogus", "children": []}, has(ROLE_A)]}],
            [NOT({"kind": "actor_has_role", "role_id": "not-a-role"})],
            [OR({"kind": "actor_has_role", "role_id": ROLE_A, "bogus": 1}, has(ROLE_A))],
            [OR({"kind": "actor_has_role", "role_id": ROLE_A, "not": False}, has(ROLE_B))],
            [{"op": "or", "children": [has(ROLE_A)]}],
            [{"op": "not", "children": [has(ROLE_A), has(ROLE_B)]}],
            [{"op": "or", "children": "nope"}],
            [{"op": "or", "children": [lvl(1), lvl(2), lvl(3), lvl(4)]}],
            [NOT(NOT(OR(has(ROLE_A), has(ROLE_B))))],
            ["not-a-dict"],
            [{"kind": "actor_has_role", "role_id": ROLE_A, "not": True, "bogus": 1}],
        ]
        for conds in cases:
            self.assertFalse(fc.conditions_match(conds, ev), conds)

    def test_not_of_garbage_stays_false(self):
        ev = make_event()
        garbage_leaf = {"kind": "actor_has_role", "role_id": "not-a-role"}
        self.assertFalse(fc.conditions_match([NOT(garbage_leaf)], ev))
        self.assertFalse(fc.conditions_match(
            [{"kind": "actor_has_role", "role_id": "not-a-role", "not": True}], ev))
        self.assertFalse(fc.conditions_match("nope", ev))
        self.assertFalse(fc.condition_matches(NOT(garbage_leaf), ev))

    def test_alias_shapes_evaluate_but_stay_bounded(self):
        ev = make_event()
        alias_or = [{"any_of": [has(ROLE_B), has(ROLE_A)]}]
        self.assertTrue(fc.conditions_match(alias_or, ev))
        self.assertFalse(fc.conditions_match(
            [{"any_of": [has(ROLE_B)]}], ev))

    def test_content_combinators_closed_on_hops(self):
        hop = make_event(type="message_created", internal_hop=True,
                         origin="flow",
                         **{"_content_match_view": "hello there"})
        negated = [NOT({"kind": "content_word", "literal": "hello"})]
        grouped = [OR({"kind": "content_word", "literal": "hello"}, has(ROLE_B))]
        # Hop gate runs before negation / grouping: never a match,
        # not even via the non-content OR member.
        self.assertFalse(fc.conditions_match(negated, hop))
        self.assertFalse(fc.conditions_match(grouped, hop))
        self.assertFalse(fc.conditions_match(
            grouped, make_event(type="message_created", internal_hop=True,
                                origin="flow", actor_role_ids={ROLE_B},
                                **{"_content_match_view": "hello there"})))
        rule = {"conditions": grouped}
        self.assertTrue(fc._rule_has_content_condition(rule))
        live = make_event(type="message_created",
                          **{"_content_match_view": "hello there"})
        self.assertFalse(fc.conditions_match(negated, live))
        self.assertTrue(fc.conditions_match(grouped, live))


class TestParser(unittest.TestCase):
    def parse(self, rest):
        return parse_add_rest(rest, guild_id=GUILD_ID)

    def test_design_grammar_round_trip(self):
        data, err = self.parse(
            f"R | on=voice_join | not_has_role=<@&{ROLE_B}> | "
            f"group=any | has_role=<@&{ROLE_A}> | not_channel_is=<#{CHANNEL_ID}> | "
            "group=end | action=send_message text=hi")
        self.assertEqual(err, "")
        self.assertEqual(data["conditions"], [
            NOT(has(ROLE_B)),
            OR(has(ROLE_A),
               NOT({"kind": "channel_is", "channel_id": CHANNEL_ID})),
        ])
        ok, reason, norm = fc.validate_rule(data)
        self.assertTrue(ok, reason)
        self.assertEqual(norm["conditions"], data["conditions"])
        self.assertTrue(fc.conditions_match(norm["conditions"], make_event()))

    def test_alias_grammar_maps_to_canonical(self):
        data, err = self.parse(
            f"R | on=voice_join | !has_role=<@&{ROLE_B}> | "
            f"any_of=has_role=<@&{ROLE_A}>;!channel_is=<#{CHANNEL_ID}> | "
            "action=send_message text=hi")
        self.assertEqual(err, "")
        self.assertEqual(data["conditions"], [
            NOT(has(ROLE_B)),
            OR(has(ROLE_A),
               NOT({"kind": "channel_is", "channel_id": CHANNEL_ID})),
        ])
        ok, reason, norm = fc.validate_rule(data)
        self.assertTrue(ok, reason)
        self.assertTrue(fc.conditions_match(norm["conditions"], make_event()))

    def test_or_alias_and_parenthesised_not(self):
        data, err = self.parse(
            f"R | on=voice_join | or=has_role=<@&{ROLE_A}>;min_level=10 | "
            "action=send_message text=hi")
        self.assertEqual(err, "")
        self.assertEqual(data["conditions"][0]["op"], "or")
        data, err = self.parse(
            f"R | on=voice_join | !(has_role=<@&{ROLE_B}>) | "
            "action=send_message text=hi")
        self.assertEqual(err, "")
        self.assertEqual(data["conditions"][0], NOT(has(ROLE_B)))

    def test_group_grammar_errors(self):
        cases = [
            "R | on=voice_join | group=any | has_role=12345 | group=any | "
            "has_role=12346 | group=end | group=end | action=send_message text=hi",
            "R | on=voice_join | group=end | action=send_message text=hi",
            "R | on=voice_join | group=any | has_role=12345 | has_role=12346 | "
            "action=send_message text=hi",
            "R | on=voice_join | group=any | has_role=12345 | group=end | "
            "action=send_message text=hi",
            "R | on=voice_join | group=all | action=send_message text=hi",
            "R | on=voice_join | !group=any | action=send_message text=hi",
        ]
        for rest in cases:
            data, err = self.parse(rest)
            self.assertIsNone(data, rest)
            self.assertEqual(err, "bad_group", rest)

    def test_alias_group_errors(self):
        for rest in (
            "R | on=voice_join | any_of=any_of=has_role=12345;has_role=12346 | action=send_message text=hi",
            "R | on=voice_join | !any_of=has_role=12345;has_role=12346 | action=send_message text=hi",
            "R | on=voice_join | any_of=has_role=12345 | action=send_message text=hi",
            "R | on=voice_join | any_of=has_role=12345;bogus=1 | action=send_message text=hi",
        ):
            data, err = self.parse(rest)
            self.assertIsNone(data, rest)
            self.assertIn(err, ("bad_any_of", "bad_group"), rest)

    def test_parser_legacy_tokens_unchanged(self):
        data, err = self.parse(
            "R | on=level_up | min_level=15 | action=grant_xp amount=5")
        self.assertEqual(err, "")
        self.assertEqual(data["conditions"],
                         [{"kind": "level_at_least", "level": 15}])
        data, err = self.parse("R | on=level_up | !bogus=1 | action=grant_xp amount=5")
        self.assertIsNone(data)
        self.assertEqual(err, "unknown_option")


class TestGraphPassthrough(unittest.TestCase):
    def test_rule_graph_rule_round_trip(self):
        conds = [NOT(has(ROLE_B)), OR(has(ROLE_A), lvl(3))]
        ok, reason, norm = validate(conds)
        self.assertTrue(ok, reason)
        graph = fc.rule_to_graph({
            "event_type": "voice_join", "conditions": norm["conditions"],
            "actions": [ACTION]})
        ok, reason, chain = fc.validate_graph(graph)
        self.assertTrue(ok, reason)
        ok, reason, back = fc.graph_to_rule(graph)
        self.assertTrue(ok, reason)
        self.assertEqual(back["conditions"], conds)

    def test_alias_any_of_record_normalises_through_graph(self):
        record = {"event_type": "voice_join",
                  "conditions": [{"any_of": [has(ROLE_A), has(ROLE_B)]}],
                  "actions": [ACTION]}
        graph = fc.rule_to_graph(record)
        ok, reason, back = fc.graph_to_rule(graph)
        self.assertTrue(ok, reason)
        self.assertEqual(back["conditions"], [OR(has(ROLE_A), has(ROLE_B))])

    def test_graph_depth_over_cap_rejected_on_conversion(self):
        graph = fc.rule_to_graph({
            "event_type": "voice_join",
            "conditions": [NOT(NOT(OR(has(ROLE_A), has(ROLE_B))))],
            "actions": [ACTION]})
        ok, reason, _ = fc.graph_to_rule(graph)
        self.assertFalse(ok)
        self.assertIn(reason, ("bad_params", "bad_condition"))


class TestDryRunTruth(unittest.TestCase):
    def _rule(self, conditions):
        return {"id": "rule-bool6", "name": "Bool6",
                "event_type": "voice_join", "conditions": conditions,
                "actions": [ACTION], "state": "testing",
                "created_by": ACTOR_ID, "guild_id": GUILD_ID,
                "owner_role_ids_snapshot": [ROLE_A], "cooldown_seconds": 0}

    def _decide(self, rule, event):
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
        decisions, _ = fc.dispatch_decisions(
            event, [rule], ctx_for=lambda r, a, e: ctx,
            limiter=fc.FlowLimiter(),
            dry_run=True, panic_locked=False,
            content_feature_off=False)
        return decisions

    def test_dry_run_matches_only_when_conditions_true(self):
        conds = [NOT(has(ROLE_B)), OR(has(ROLE_C), has(ROLE_A))]
        rule = self._rule(conds)
        hit = self._decide(rule, make_event())
        self.assertTrue(any(d["outcome"] == "dry_run" for d in hit), hit)
        miss = self._decide(rule, make_event(actor_role_ids=set()))
        self.assertEqual(miss, [])
        blocked = self._decide(rule, make_event(actor_role_ids={ROLE_B}))
        self.assertEqual(blocked, [])


class TestNestedLeafGates(unittest.TestCase):
    """Param-audit M-B6: burst/voice/actor leaves nested inside bool
    groups must not dodge feature-off, event-type, or cap gates."""

    def test_nested_voice_leaf_rejected_off_voice_leave(self):
        ok, reason, _ = validate(
            [{"op": "not", "children": [
                {"kind": "voice_minutes_at_least", "minutes": 30}]}],
            event_type="level_up")
        self.assertFalse(ok, reason)
        ok, reason, _ = validate(
            [{"op": "or", "children": [
                {"kind": "stream_minutes_at_least", "minutes": 30},
                {"kind": "level_at_least", "level": 5}]}],
            event_type="message_created")
        self.assertFalse(ok, reason)
        ok, reason, _ = validate(
            [{"op": "not", "children": [
                {"kind": "voice_minutes_at_least", "minutes": 30}]}],
            event_type="voice_leave")
        self.assertTrue(ok, reason)

    def test_nested_burst_leaf_rejected_off_message_created(self):
        ok, reason, _ = validate(
            [{"op": "not", "children": [
                {"kind": "msg_burst", "count": 5, "window_seconds": 60}]}],
            event_type="voice_join")
        self.assertFalse(ok, reason)

    def test_nested_burst_and_voice_feature_off_denied(self):
        for kind_cond, event_type, gate in (
                ({"kind": "msg_burst", "count": 5, "window_seconds": 60},
                 "message_created", "burst_feature_off"),
                ({"kind": "voice_minutes_at_least", "minutes": 30},
                 "voice_leave", "voice_time_feature_off")):
            rule = {
                "id": "r-nested", "name": "N", "event_type": event_type,
                "state": "enabled",
                "conditions": [{"op": "not", "children": [kind_cond]}],
                "actions": [dict(ACTION)], "created_by": ACTOR_ID,
                "owner_role_ids_snapshot": [],
            }
            event = make_event(type=event_type, _burst_counts={60: 9},
                               _burst_prev_counts={60: 9},
                               voice_minutes=99, stream_minutes=99)
            ctx = {
                "owner_is_member": True, "owner_is_guild_owner": False,
                "owner_top_position": 10, "owner_role_ids": set(),
                "snapshot_owner_role_ids": set(),
                "owner_permissions": set(), "bot_top_position": 20,
                "bot_permissions": {"send_messages", "view_channel"},
                "target_role_position": 0, "target_role_permissions": set(),
                "target_member_top_position": 1,
                "target_is_bot_owner": False, "target_is_guild_owner": False,
                "panic_locked": False,
            }
            decisions, _ = fc.dispatch_decisions(
                event, [rule], ctx_for=lambda r, a, e: dict(ctx),
                limiter=fc.FlowLimiter(), **{gate: True})
            self.assertTrue(
                any(d.get("reason") == "feature_off" for d in decisions),
                (kind_cond, decisions))

    def test_graph_param_keys_union_all_phase4_kinds(self):
        g = fc.GRAPH_PARAM_KEYS
        self.assertLessEqual({"count", "window_seconds"},
                             set(g["msg_burst"]))
        self.assertLessEqual({"count", "window_seconds"},
                             set(g["message_velocity_at_least"]))
        self.assertLessEqual({"minutes"}, set(g["voice_minutes_at_least"]))
        self.assertLessEqual({"minutes"}, set(g["stream_minutes_at_least"]))
        self.assertLessEqual({"actor_id"}, set(g["actor_is"]))
        self.assertLessEqual({"title", "template", "color", "footer"},
                             set(g["send_embed"]))


class TestLocales(unittest.TestCase):
    def test_bool_keys_and_help_tokens_all_locales(self):
        for lang in ("en", "tr", "de", "es", "fr"):
            with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
                      encoding="utf-8") as fh:
                flows = json.load(fh)["flows"]
            for key in ("bad_group", "bad_any_of", "too_many_conditions"):
                self.assertIn(key, flows, f"{lang}:{key}")
                self.assertTrue(flows[key].strip())
            for token in ("group=any", "group=end", "not_has_role=", "any_of="):
                self.assertIn(token, flows["help"], f"{lang}:help {token}")
            self.assertIn("group=any", flows["unknown_option"], lang)

    # FLOW6-BOOLHELP: persona discoverability fixes. The dedicated
    # help page (cmd.akıs.help, rendered by `f.help flows`) must teach
    # the boolean grammar with worked OR/NOT examples in every locale;
    # bare `f.flow` help (flows.help) must show a worked example early
    # (not buried at the end) and disclose that min_level= /
    # level_at_least is a crossing test, not a state predicate.
    OR_EXAMPLE = "group=any | min_level=10 | has_role=@VIP | group=end"
    NOT_EXAMPLE = "not_has_role=@Muted"

    def test_dedicated_help_page_bool_examples_all_locales(self):
        for lang in ("en", "tr", "de", "es", "fr"):
            with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
                      encoding="utf-8") as fh:
                data = json.load(fh)
            page = data["cmd"]["akıs"]["help"]
            for token in ("group=any", "group=end", self.OR_EXAMPLE,
                          self.NOT_EXAMPLE, "any_of=", "or=",
                          "lacks_role=", "level_at_least"):
                self.assertIn(token, page, f"{lang}:cmd.akıs.help {token}")

    def test_bare_help_bool_example_early_and_crossing_all_locales(self):
        for lang in ("en", "tr", "de", "es", "fr"):
            with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
                      encoding="utf-8") as fh:
                flows = json.load(fh)["flows"]
            help_text = flows["help"]
            for token in (self.OR_EXAMPLE, self.NOT_EXAMPLE,
                          "level_at_least", "any_of=", "or=", "lacks_role="):
                self.assertIn(token, help_text, f"{lang}:flows.help {token}")
            # Worked example sits in the first third, not buried at ~86%.
            self.assertLess(help_text.index(self.OR_EXAMPLE),
                            len(help_text) // 3, lang)
            self.assertLess(help_text.index(self.NOT_EXAMPLE),
                            len(help_text) // 3, lang)

    def test_guide_crossing_and_canonical_spellings(self):
        with open(os.path.join(PROJECT_ROOT, "web", "docs", "docs",
                               "2-yonetim", "flows.mdx"),
                  encoding="utf-8") as fh:
            guide = fh.read()
        for token in ("crossing test", "level_at_least",
                      "not a state predicate", "canonical",
                      "any_of=", "or=", "lacks_role=", "group=any"):
            self.assertIn(token, guide, token)


if __name__ == "__main__":
    unittest.main()
