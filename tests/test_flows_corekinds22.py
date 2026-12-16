"""FLOW22 core-kind pins: five new flow condition kinds.

Covers content_has_attachment, content_length_at_least,
hour_in_window, member_count_at_least and
account_age_days_at_least through the real dispatch path
(``dispatch_decisions``), plus validation bounds, bool-group leaf
caps, preset expansion, build_event/synthetic context enrichment
(bot + web preview parity), graph round-trip, parser tokens and
hop closure.  ``content_contains`` pre-exists on this base
(core/flows.py CONDITION_KINDS) — the FLOW22 slot is therefore
content_length_at_least, never a duplicate contains kind.
"""
import json
import os
import sys
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
if TESTS_DIR not in sys.path:
    sys.path.insert(0, TESTS_DIR)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

import dbtools  # noqa: E402,F401
from Commands.flows import _parse_condition_token, _synthetic_event, build_event  # noqa: E402
from core import flows as fc  # noqa: E402
from web.api.main import FlowDryRunReq, _flow_synthetic_event  # noqa: E402

GUILD_ID = "930000000000000001"
OWNER_ID = "930000000000000002"
ACTOR_ID = "930000000000000003"
ROLE_ID = "930000000000000010"
CHANNEL_ID = "930000000000000020"
NEW_KINDS = ("content_has_attachment", "content_length_at_least",
             "hour_in_window", "member_count_at_least",
             "account_age_days_at_least")


def ceiling_ctx(**overrides):
    ctx = {
        "owner_is_member": True,
        "owner_is_guild_owner": False,
        "owner_top_position": 10,
        "owner_role_ids": {ROLE_ID},
        "snapshot_owner_role_ids": {ROLE_ID},
        "owner_permissions": {"manage_roles", "moderate_members",
                              "manage_nicknames"},
        "bot_top_position": 20,
        "bot_permissions": {"manage_roles", "moderate_members",
                            "manage_nicknames", "add_reactions",
                            "send_messages", "view_channel"},
        "target_role_position": 5,
        "target_role_permissions": set(),
        "target_is_guild_owner": False,
        "target_member_present": True,
        "target_member_id": ACTOR_ID,
        "target_is_bot": False,
        "target_top_position": 3,
        "panic_locked": False,
        "reward_daily_total": 0,
        "reward_weekly_total": 0,
        "reward_guild_daily_total": 0,
        "reward_already_paid": False,
    }
    ctx.update(overrides)
    return ctx


def make_event(event_type="message_created", **overrides):
    event = {
        "type": event_type, "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(),
        "channel_id": CHANNEL_ID, "message_id": "930000000000000030",
        "level": 0, "old_level": 0, "trace_id": "trace-f22",
        "depth": 0, "origin": "user", "is_command_invocation": False,
        "values": {"user_id": ACTOR_ID, "user_name": "Actor",
                   "server_name": "Server", "channel_id": CHANNEL_ID,
                   "channel_name": "general"},
    }
    event.update(overrides)
    return event


def make_rule(conditions, event_type="message_created"):
    return {
        "id": "rule-f22", "name": "F22 rule", "event_type": event_type,
        "guild_id": GUILD_ID, "conditions": conditions,
        "actions": [{"kind": "send_message", "template": "hi",
                     "channel_id": None}],
        "state": "enabled", "created_by": OWNER_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
    }


def decide(event, rule):
    decisions, _ = fc.dispatch_decisions(
        event, [rule], ctx_for=lambda r, a, ev: ceiling_ctx(),
        limiter=fc.FlowLimiter(), panic_locked=False,
        content_feature_off=False, burst_feature_off=False,
        voice_time_feature_off=False)
    return decisions


def fired(event, rule):
    return any(d.get("outcome") == "executed" for d in decide(event, rule))


def validate(conditions, event_type="message_created"):
    return fc.validate_rule({
        "name": "r", "event_type": event_type, "conditions": conditions,
        "actions": [{"kind": "send_message", "template": "hi"}]})


class TestCatalogue(unittest.TestCase):
    def test_five_new_kinds_registered_and_contains_preexisting(self):
        for kind in NEW_KINDS:
            self.assertIn(kind, fc.CONDITION_KINDS)
        # Spirit-of-the-request "message contains" already exists as a
        # literal matcher on this base; no duplicate kind is added.
        self.assertIn("content_contains", fc.CONDITION_KINDS)
        self.assertIn("content_contains", fc.CONTENT_CONDITION_KINDS)
        self.assertNotIn("content_contains_any", fc.CONDITION_KINDS)
        for kind in NEW_KINDS:
            self.assertIn(kind, fc.COREKIND_CONDITION_KINDS)
        self.assertEqual(fc.CONDITION_PARAM_KEYS["content_length_at_least"],
                         "min_chars")
        self.assertEqual(fc.CONDITION_PARAM_KEYS["hour_in_window"],
                         "start_hour")
        self.assertIsNone(fc.CONDITION_PARAM_KEYS["content_has_attachment"])


class TestValidation(unittest.TestCase):
    def test_valid_shapes_normalise(self):
        cases = [
            ([{"kind": "content_has_attachment"}], "message_created"),
            ([{"kind": "content_length_at_least", "min_chars": 1}],
             "message_created"),
            ([{"kind": "content_length_at_least", "min_chars": 2000}],
             "message_created"),
            ([{"kind": "hour_in_window", "start_hour": 22, "end_hour": 6}],
             "voice_join"),
            ([{"kind": "hour_in_window", "start_hour": 9, "end_hour": 17}],
             "member_join"),
            ([{"kind": "member_count_at_least", "min_count": 1}],
             "member_join"),
            ([{"kind": "account_age_days_at_least", "min_days": 0}],
             "level_up"),
        ]
        for conditions, event_type in cases:
            ok, reason, normalised = validate(conditions, event_type)
            self.assertTrue(ok, (conditions, reason))
            self.assertEqual(normalised["conditions"], conditions)

    def test_rejects_out_of_bounds_and_tamper(self):
        bad = [
            {"kind": "content_has_attachment", "literal": "x"},
            {"kind": "content_length_at_least", "min_chars": 0},
            {"kind": "content_length_at_least", "min_chars": 2001},
            {"kind": "content_length_at_least", "min_chars": True},
            {"kind": "content_length_at_least", "min_chars": 1.5},
            {"kind": "content_length_at_least", "min_chars": "x"},
            {"kind": "content_length_at_least"},
            {"kind": "hour_in_window", "start_hour": 6, "end_hour": 6},
            {"kind": "hour_in_window", "start_hour": 24, "end_hour": 6},
            {"kind": "hour_in_window", "start_hour": -1, "end_hour": 6},
            {"kind": "hour_in_window", "start_hour": 6, "end_hour": 24},
            {"kind": "hour_in_window", "start_hour": 6},
            {"kind": "hour_in_window", "start_hour": True, "end_hour": 6},
            {"kind": "member_count_at_least", "min_count": 0},
            {"kind": "member_count_at_least", "min_count": -3},
            {"kind": "member_count_at_least", "min_count": False},
            {"kind": "account_age_days_at_least", "min_days": -1},
            {"kind": "account_age_days_at_least", "min_days": True},
            {"kind": "account_age_days_at_least", "min_days": 2.5},
        ]
        for condition in bad:
            ok, reason, _ = validate([condition])
            self.assertFalse(ok, condition)
            self.assertEqual(reason, "bad_condition", condition)

    def test_message_context_kinds_require_message_created(self):
        for condition in ({"kind": "content_has_attachment"},
                          {"kind": "content_length_at_least",
                           "min_chars": 5}):
            ok, reason, _ = validate([condition], "level_up")
            self.assertFalse(ok, condition)
            self.assertEqual(reason, "bad_condition", condition)
        # Snapshot kinds ride any trigger (context fails closed).
        for condition in (
                {"kind": "hour_in_window", "start_hour": 1, "end_hour": 2},
                {"kind": "member_count_at_least", "min_count": 3},
                {"kind": "account_age_days_at_least", "min_days": 3}):
            ok, reason, _ = validate([condition], "level_up")
            self.assertTrue(ok, (condition, reason))


class TestDispatchTruthTables(unittest.TestCase):
    def test_attachment(self):
        rule = make_rule([{"kind": "content_has_attachment"}])
        self.assertTrue(fired(make_event(attachment_count=1), rule))
        self.assertTrue(fired(make_event(attachment_count=3), rule))
        self.assertFalse(fired(make_event(attachment_count=0), rule))
        self.assertFalse(fired(make_event(), rule))  # missing: fail closed
        self.assertFalse(fired(
            make_event(attachment_count=True), rule))  # bool never coerces
        # Non-message context never matches, even with a count present.
        self.assertFalse(fc.condition_matches(
            {"kind": "content_has_attachment"},
            make_event("voice_join", attachment_count=2)))

    def test_content_length(self):
        rule = make_rule([{"kind": "content_length_at_least",
                           "min_chars": 5}])
        self.assertTrue(fired(make_event(content_length=5), rule))
        self.assertTrue(fired(make_event(content_length=2000), rule))
        self.assertFalse(fired(make_event(content_length=4), rule))
        self.assertFalse(fired(make_event(), rule))  # missing: fail closed
        # Fallback: length derives from the ephemeral content view.
        self.assertTrue(fired(
            make_event(_content_match_view="hello world"), rule))
        self.assertFalse(fired(
            make_event(_content_match_view="hi"), rule))
        # Command invocations skip message-context matching.
        self.assertFalse(fired(make_event(
            content_length=99, is_command_invocation=True), rule))

    def test_hour_window_wrap_and_plain(self):
        rule = make_rule([{"kind": "hour_in_window", "start_hour": 22,
                           "end_hour": 6}], event_type="voice_join")
        for hour in (22, 23, 0, 5):
            self.assertTrue(fired(
                make_event("voice_join", event_hour_utc=hour), rule), hour)
        for hour in (6, 12, 21):
            self.assertFalse(fired(
                make_event("voice_join", event_hour_utc=hour), rule), hour)
        self.assertFalse(fired(make_event("voice_join"), rule))
        plain = make_rule([{"kind": "hour_in_window", "start_hour": 9,
                            "end_hour": 17}], event_type="voice_join")
        self.assertTrue(fired(make_event("voice_join", event_hour_utc=9),
                                plain))
        self.assertFalse(fired(make_event("voice_join", event_hour_utc=17),
                                 plain))
        # Timestamp derivation: 01:00 at +03:00 is 22:00 UTC (inside).
        self.assertTrue(fired(make_event(
            "voice_join",
            event_timestamp="2024-01-02T01:00:00+03:00"), rule))
        self.assertFalse(fired(make_event(
            "voice_join", event_timestamp="not-a-time"), rule))

    def test_member_count(self):
        rule = make_rule([{"kind": "member_count_at_least",
                           "min_count": 100}], event_type="member_join")
        self.assertTrue(fired(
            make_event("member_join", guild_member_count=100), rule))
        self.assertTrue(fired(
            make_event("member_join", guild_member_count=101), rule))
        self.assertFalse(fired(
            make_event("member_join", guild_member_count=99), rule))
        self.assertFalse(fired(make_event("member_join"), rule))
        self.assertFalse(fired(make_event(
            "member_join", guild_member_count=True), rule))
        # Alias field name also reads.
        self.assertTrue(fired(
            make_event("member_join", member_count=500), rule))

    def test_account_age(self):
        rule = make_rule([{"kind": "account_age_days_at_least",
                           "min_days": 30}], event_type="member_join")
        self.assertTrue(fired(make_event(
            "member_join", actor_account_age_days=30), rule))
        self.assertFalse(fired(make_event(
            "member_join", actor_account_age_days=29), rule))
        self.assertFalse(fired(make_event("member_join"), rule))
        # Derivation: created 2024-01-01, event 2024-01-31 -> 30 days.
        self.assertTrue(fired(make_event(
            "member_join",
            actor_created_at="2024-01-01T00:00:00+00:00",
            event_timestamp="2024-01-31T00:00:00+00:00"), rule))
        self.assertFalse(fired(make_event(
            "member_join",
            actor_created_at="2024-01-02T00:00:00+00:00",
            event_timestamp="2024-01-31T00:00:00+00:00"), rule))
        zero = make_rule([{"kind": "account_age_days_at_least",
                           "min_days": 0}], event_type="member_join")
        self.assertTrue(fired(make_event(
            "member_join", actor_account_age_days=0), zero))
        self.assertFalse(fired(make_event("member_join"), zero))


class TestBoolGroupsAndCaps(unittest.TestCase):
    def test_or_and_not_with_new_kinds(self):
        event = make_event(attachment_count=1, content_length=2,
                           guild_member_count=5)
        or_rule = make_rule([
            {"op": "or", "children": [
                {"kind": "content_has_attachment"},
                {"kind": "content_length_at_least", "min_chars": 10}]}])
        self.assertTrue(fired(event, or_rule))
        not_rule = make_rule([
            {"op": "not", "children": [
                {"kind": "content_length_at_least", "min_chars": 10}]}])
        self.assertTrue(fired(event, not_rule))
        # Missing context leaf is False (direct), NOT flips group-side;
        # a malformed leaf inside a group fails the whole entry.
        tampered = make_rule([
            {"op": "or", "children": [
                {"kind": "content_has_attachment"},
                {"kind": "member_count_at_least", "min_count": 0}]}])
        self.assertFalse(fired(event, tampered))

    def test_leaf_cap_counts_new_kinds(self):
        ok, reason, _ = validate([
            {"op": "or", "children": [
                {"kind": "content_has_attachment"},
                {"kind": "content_length_at_least", "min_chars": 5}]},
            {"kind": "member_count_at_least", "min_count": 1}])
        self.assertTrue(ok, reason)
        ok, reason, _ = validate([
            {"op": "or", "children": [
                {"kind": "content_has_attachment"},
                {"kind": "content_length_at_least", "min_chars": 5}]},
            {"op": "or", "children": [
                {"kind": "member_count_at_least", "min_count": 1},
                {"kind": "account_age_days_at_least", "min_days": 1}]}])
        self.assertFalse(ok)
        self.assertEqual(reason, "too_many_conditions")
        # Fire-time budget: 4 leaves in conditions_match fail closed.
        event = make_event(attachment_count=1, content_length=9,
                           guild_member_count=9, actor_account_age_days=9)
        conds = [{"kind": "content_has_attachment"},
                 {"kind": "content_length_at_least", "min_chars": 1},
                 {"kind": "member_count_at_least", "min_count": 1},
                 {"kind": "account_age_days_at_least", "min_days": 1}]
        self.assertFalse(fc.conditions_match(conds, event))

    def test_hop_closed_and_stripped(self):
        event = make_event(attachment_count=1, guild_member_count=500,
                           event_hour_utc=3, actor_account_age_days=99)
        hop = fc.build_hop_event(event, "message_created")
        for key in ("attachment_count", "content_length",
                    "event_hour_utc", "event_timestamp",
                    "guild_member_count", "actor_account_age_days",
                    "actor_created_at"):
            self.assertNotIn(key, hop)
        self.assertFalse(fc.condition_matches(
            {"kind": "member_count_at_least", "min_count": 1}, event | {
                "internal_hop": True, "origin": "flow"}))
        self.assertEqual(decide(hop, make_rule(
            [{"kind": "content_has_attachment"}])), [])


class TestPresets(unittest.TestCase):
    def test_member_count_milestone(self):
        rule, reason = fc.expand_preset(
            "member-count-milestone", {"channel": "2002"})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["event_type"], "member_join")
        self.assertEqual(rule["conditions"], [
            {"kind": "member_count_at_least", "min_count": 100}])
        self.assertEqual(rule["actions"][0]["channel_id"], "2002")
        ok, vreason, _ = fc.validate_rule(rule)
        self.assertTrue(ok, vreason)
        rule2, reason2 = fc.expand_preset(
            "member-count-milestone",
            {"channel": "<#2002>", "min_count": "250"})
        self.assertEqual(reason2, "ok")
        self.assertEqual(rule2["conditions"][0]["min_count"], 250)
        bad, _ = fc.expand_preset(
            "member-count-milestone",
            {"channel": "2002", "min_count": 0})
        self.assertIsNone(bad)

    def test_quiet_hours(self):
        rule, reason = fc.expand_preset("quiet-hours", {})
        self.assertEqual(reason, "ok")
        self.assertEqual(rule["event_type"], "message_created")
        self.assertEqual(rule["conditions"], [
            {"kind": "hour_in_window", "start_hour": 22, "end_hour": 6}])
        ok, vreason, _ = fc.validate_rule(rule)
        self.assertTrue(ok, vreason)
        custom, reason2 = fc.expand_preset(
            "quiet-hours", {"channel": "2002", "start_hour": 9,
                            "end_hour": "17"})
        self.assertEqual(reason2, "ok")
        self.assertEqual(custom["conditions"][0]["end_hour"], 17)
        self.assertEqual(custom["actions"][0]["channel_id"], "2002")
        for params in ({"start_hour": 6, "end_hour": 6},
                       {"start_hour": 24}, {"end_hour": -1}):
            bad, _ = fc.expand_preset("quiet-hours", params)
            self.assertIsNone(bad, params)

    def test_preset_locale_keys_all_locales(self):
        for lang in ("en", "tr", "de", "es", "fr"):
            with open(os.path.join(PROJECT_ROOT, "locales",
                                   f"{lang}.json"), encoding="utf-8") as fh:
                flows = json.load(fh)["flows"]
            self.assertIn("preset_member_count_milestone", flows, lang)
            self.assertIn("preset_quiet_hours", flows, lang)
            for key in ("help", "bad_condition", "unknown_option"):
                self.assertIn("hour_in_window=", flows[key], (lang, key))


def make_live():
    created = datetime(2024, 1, 1, tzinfo=timezone.utc)
    moment = datetime(2024, 1, 31, 5, 30, tzinfo=timezone.utc)
    member = SimpleNamespace(id=int(ACTOR_ID), display_name="Actor",
                             bot=False, roles=[], created_at=created)
    guild = SimpleNamespace(id=int(GUILD_ID), name="Server", roles=[],
                            member_count=42, channels=[])
    guild.get_channel = lambda cid: None
    channel = SimpleNamespace(id=int(CHANNEL_ID), name="general")
    message = SimpleNamespace(
        id=930000000000000099, content="hello", channel=channel,
        created_at=moment, attachments=[object()], author=member)
    return guild, member, channel, message


class TestBuildEventEnrichment(unittest.TestCase):
    def test_build_event_carries_snapshot_fields(self):
        guild, member, channel, message = make_live()
        event = build_event("message_created", guild, member, channel,
                            message=message)
        self.assertEqual(event["attachment_count"], 1)
        self.assertEqual(event["content_length"], 5)
        self.assertEqual(event["event_hour_utc"], 5)
        self.assertEqual(event["guild_member_count"], 42)
        self.assertEqual(event["actor_account_age_days"], 30)
        rule = make_rule([
            {"kind": "content_has_attachment"},
            {"kind": "content_length_at_least", "min_chars": 5},
            {"kind": "hour_in_window", "start_hour": 22, "end_hour": 6}])
        self.assertTrue(fired(event, rule))

    def test_synthetic_bot_and_web_satisfy_new_kinds(self):
        guild, member, channel, message = make_live()
        ctx = SimpleNamespace(guild=guild, author=member, channel=channel,
                              message=message)
        record = make_rule(
            [{"kind": "content_has_attachment"},
             {"kind": "content_length_at_least", "min_chars": 10},
             {"kind": "hour_in_window", "start_hour": 22, "end_hour": 6}],
            event_type="message_created")
        bot_event = _synthetic_event(record, ctx)
        self.assertEqual(bot_event["attachment_count"], 1)
        self.assertEqual(bot_event["content_length"], 10)
        self.assertEqual(bot_event["event_hour_utc"], 22)
        self.assertTrue(fc.conditions_match(record["conditions"],
                                            bot_event))
        join_record = make_rule(
            [{"kind": "member_count_at_least", "min_count": 100},
             {"kind": "account_age_days_at_least", "min_days": 30}],
            event_type="member_join")
        join_event = _synthetic_event(join_record, ctx)
        self.assertEqual(join_event["guild_member_count"], 100)
        self.assertGreaterEqual(join_event["actor_account_age_days"], 30)
        self.assertTrue(fc.conditions_match(join_record["conditions"],
                                            join_event))
        web_event = _flow_synthetic_event(record, GUILD_ID, ACTOR_ID,
                                          FlowDryRunReq())
        self.assertEqual(web_event["attachment_count"], 1)
        self.assertEqual(web_event["content_length"], 10)
        self.assertEqual(web_event["event_hour_utc"], 22)
        self.assertTrue(fc.conditions_match(record["conditions"],
                                            web_event))
        web_join = _flow_synthetic_event(join_record, GUILD_ID, ACTOR_ID,
                                         FlowDryRunReq())
        self.assertEqual(web_join["guild_member_count"], 100)
        self.assertEqual(web_join["actor_account_age_days"], 30)
        # Fixture override previews the non-matching branch.
        overridden = _flow_synthetic_event(
            record, GUILD_ID, ACTOR_ID,
            FlowDryRunReq(values={"event_hour_utc": 12}))
        self.assertFalse(fc.condition_matches(
            {"kind": "hour_in_window", "start_hour": 22, "end_hour": 6},
            overridden))


class TestParserAndGraph(unittest.TestCase):
    def test_parser_tokens(self):
        cond, reason, matched = _parse_condition_token(
            "content_has_attachment")
        self.assertTrue(matched)
        self.assertEqual(cond, {"kind": "content_has_attachment"})
        cond, _, _ = _parse_condition_token("content_length_at_least=25")
        self.assertEqual(cond["min_chars"], 25)
        cond, _, _ = _parse_condition_token("hour_in_window=22-6")
        self.assertEqual((cond["start_hour"], cond["end_hour"]), (22, 6))
        cond, _, _ = _parse_condition_token("member_count_at_least=100")
        self.assertEqual(cond["min_count"], 100)
        cond, _, _ = _parse_condition_token("account_age_days_at_least=0")
        self.assertEqual(cond["min_days"], 0)
        for token in ("content_length_at_least=0", "hour_in_window=6-6",
                      "hour_in_window=24-6", "member_count_at_least=0",
                      "account_age_days_at_least=-1"):
            cond, reason, matched = _parse_condition_token(token)
            self.assertTrue(matched, token)
            self.assertIsNone(cond, token)
            self.assertEqual(reason, "bad_condition", token)

    def test_graph_round_trip(self):
        ok, reason, normalised = validate(
            [{"kind": "hour_in_window", "start_hour": 22, "end_hour": 6}],
            event_type="message_created")
        self.assertTrue(ok, reason)
        graph = fc.rule_to_graph(normalised)
        ok2, reason2, back = fc.graph_to_rule(graph, name="r")
        self.assertTrue(ok2, reason2)
        self.assertEqual(back["conditions"], normalised["conditions"])


if __name__ == "__main__":
    unittest.main()
