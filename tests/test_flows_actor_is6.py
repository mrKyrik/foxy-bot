"""FLOW-NIGHT-6 actor_is condition pins.

Scope: the person-specific ``actor_is`` condition end to end —
save-time ASCII-snowflake validation (max 3 per rule), fail-closed
matching (match / mismatch / DM-no-actor / tampered rows), the
``actor_is=`` add-parser (user mentions, bare ids, member names;
role/channel names and role mentions must NOT resolve as a user),
node-graph passthrough, bot + web dry-run previews, and the
5-locale surgical strings.

Boolean combinators (night/flow6-bool) are NOT on this base: matching
stays the simple AND in ``conditions_match``. When the bool branch
lands it must wrap this leaf unchanged (see TestAndCombination).
"""
import json
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
if TESTS_DIR not in sys.path:
    sys.path.insert(0, TESTS_DIR)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

import dbtools  # noqa: E402,F401  (sets the test JWT_SECRET default)
from Commands.flows import _synthetic_event, parse_add_rest  # noqa: E402
from core import flows as fc  # noqa: E402
from web.api.main import FlowDryRunReq, _flow_synthetic_event  # noqa: E402

GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"
ACTOR_ID = "123456789012345678"
OTHER_ID = "223456789012345678"
ROLE_ID = "4003"
CHANNEL_ID = "2002"
NONASCII_ID = "١٢٣٤٥٦٧٨٩٠١٢٣٤٥٦٧٨"  # Arabic-Indic digits: isdigit() but not ASCII


def make_rule(conditions):
    return {
        "name": "person-watch", "event_type": "voice_join",
        "conditions": conditions,
        "actions": [{"kind": "send_message", "template": "hi {user}"}],
    }


def actor_cond(actor_id=ACTOR_ID):
    return {"kind": "actor_is", "actor_id": actor_id}


def make_member(member_id, name="Alice", *, bot=False):
    return SimpleNamespace(
        id=int(member_id), name=name, display_name=name, bot=bot, roles=[])


def make_guild():
    role = SimpleNamespace(id=int(ROLE_ID), name="Member")
    channel = SimpleNamespace(id=int(CHANNEL_ID), name="general")
    alice = make_member(ACTOR_ID, "Alice")
    author = make_member(OWNER_ID, "GuildOwner")
    guild = SimpleNamespace(
        id=int(GUILD_ID), name="Server", owner_id=int(OWNER_ID),
        roles=[role], channels=[channel], members=[alice, author])
    guild.get_channel = lambda cid: {CHANNEL_ID: channel}.get(str(cid))
    guild.get_member = lambda mid: {ACTOR_ID: alice}.get(str(mid))
    return guild, alice, author


def make_ctx(guild, author):
    return SimpleNamespace(
        guild=guild, author=author, channel=None,
        message=SimpleNamespace(id=424242))


class TestValidateActorIs(unittest.TestCase):
    def test_valid_ascii_snowflake(self):
        ok, reason, normalised = fc.validate_rule(make_rule([actor_cond()]))
        self.assertTrue(ok, reason)
        self.assertEqual(normalised["conditions"], [actor_cond()])

    def test_max_three_per_rule(self):
        ok, _, _ = fc.validate_rule(make_rule([actor_cond()] * 3))
        self.assertTrue(ok)
        ok, reason, normalised = fc.validate_rule(make_rule([actor_cond()] * 4))
        self.assertFalse(ok)
        self.assertIsNone(normalised)
        self.assertIn(reason, ("too_many_conditions", "bad_condition"))
        self.assertLessEqual(fc.MAX_ACTOR_IS_PER_RULE, 3)

    def test_rejects_non_ascii_and_garbage(self):
        for bad in (NONASCII_ID, "", None, "not-an-id", ACTOR_ID + "x",
                    "9" * 33, "<@" + ACTOR_ID + ">", True):
            ok, reason, normalised = fc.validate_rule(make_rule([actor_cond(bad)]))
            self.assertFalse(ok, repr(bad))
            self.assertEqual(reason, "bad_condition", repr(bad))
            self.assertIsNone(normalised, repr(bad))


class TestConditionMatching(unittest.TestCase):
    def test_match_and_mismatch(self):
        self.assertTrue(fc.condition_matches(actor_cond(), {"actor_id": ACTOR_ID}))
        self.assertTrue(fc.condition_matches(actor_cond(), {"actor_id": int(ACTOR_ID)}))
        self.assertFalse(fc.condition_matches(actor_cond(), {"actor_id": OTHER_ID}))

    def test_dm_no_actor_fails_closed(self):
        for event in ({}, {"actor_id": None}, {"actor_id": ""},
                      {"guild_id": None, "actor_id": None}):
            self.assertFalse(fc.condition_matches(actor_cond(), event), event)

    def test_tampered_rows_fail_closed(self):
        # Non-ASCII configured id never matches, even against itself.
        self.assertFalse(fc.condition_matches(
            actor_cond(NONASCII_ID), {"actor_id": NONASCII_ID}))
        # Empty == empty must not admit (plain equality would).
        self.assertFalse(fc.condition_matches(actor_cond(""), {"actor_id": None}))
        self.assertFalse(fc.condition_matches(actor_cond(None), {"actor_id": ""}))
        # Oversized / decorated configured ids never match.
        self.assertFalse(fc.condition_matches(
            actor_cond("9" * 33), {"actor_id": "9" * 33}))
        self.assertFalse(fc.condition_matches(
            actor_cond("<@" + ACTOR_ID + ">"), {"actor_id": ACTOR_ID}))
        # Non-ASCII event actor never matches an ASCII configured id.
        self.assertFalse(fc.condition_matches(actor_cond(), {"actor_id": NONASCII_ID}))


class TestAndCombination(unittest.TestCase):
    def test_simple_and_with_other_kinds(self):
        conds = [actor_cond(), {"kind": "channel_is", "channel_id": CHANNEL_ID}]
        self.assertTrue(fc.conditions_match(
            conds, {"actor_id": ACTOR_ID, "channel_id": CHANNEL_ID}))
        self.assertFalse(fc.conditions_match(
            conds, {"actor_id": OTHER_ID, "channel_id": CHANNEL_ID}))
        self.assertFalse(fc.conditions_match(
            conds, {"actor_id": ACTOR_ID, "channel_id": "9999"}))
        # Two different actor_is entries AND to unsatisfiable (by design).
        both = [actor_cond(), actor_cond(OTHER_ID)]
        self.assertFalse(fc.conditions_match(both, {"actor_id": ACTOR_ID}))
        self.assertTrue(fc.conditions_match(
            [actor_cond(), actor_cond()], {"actor_id": ACTOR_ID}))


class TestParser(unittest.TestCase):
    def setUp(self):
        self.guild, self.alice, self.author = make_guild()

    def parse(self, value):
        return parse_add_rest(
            f"R | on=voice_join | actor_is={value} | action=send_message text=hi",
            guild_id=GUILD_ID, guild=self.guild)

    def test_mention_and_bare_id(self):
        for value in (f"<@{ACTOR_ID}>", f"<@!{ACTOR_ID}>", ACTOR_ID):
            data, err = self.parse(value)
            self.assertEqual(err, "", value)
            self.assertEqual(data["conditions"], [actor_cond()], value)

    def test_member_name_resolves(self):
        for value in ("@Alice", "Alice", "@alice"):
            data, err = self.parse(value)
            self.assertEqual(err, "", value)
            self.assertEqual(data["conditions"], [actor_cond()], value)

    def test_role_and_channel_never_resolve_as_actor(self):
        for value in ("@Member", "@general", f"<@&{ROLE_ID}>", f"<#{CHANNEL_ID}>"):
            data, err = self.parse(value)
            self.assertIsNone(data, value)
            self.assertEqual(err, "bad_actor", value)

    def test_bad_values(self):
        for value in ("yokboyle", NONASCII_ID, GUILD_ID, ""):
            data, err = self.parse(value)
            self.assertIsNone(data, value)
            self.assertEqual(err, "bad_actor", value)

    def test_parsed_rule_validates(self):
        data, err = self.parse(f"<@{ACTOR_ID}>")
        self.assertEqual(err, "")
        ok, reason, _ = fc.validate_rule(data)
        self.assertTrue(ok, reason)


class TestGraphPassthrough(unittest.TestCase):
    def test_round_trip(self):
        conds = [actor_cond(), {"kind": "channel_is", "channel_id": CHANNEL_ID}]
        ok, reason, normalised = fc.validate_rule(make_rule(conds))
        self.assertTrue(ok, reason)
        graph = fc.rule_to_graph(normalised)
        kinds = [n["kind"] for n in graph["nodes"] if n["type"] == "condition"]
        self.assertEqual(kinds, ["actor_is", "channel_is"])
        node = next(n for n in graph["nodes"] if n["kind"] == "actor_is")
        self.assertEqual(node["params"], {"actor_id": ACTOR_ID})
        ok, reason, back = fc.graph_to_rule(graph, name="person-watch")
        self.assertTrue(ok, reason)
        self.assertEqual(back["conditions"], normalised["conditions"])

    def test_graph_rejects_extra_params_and_bad_values(self):
        ok, reason, normalised = fc.validate_rule(make_rule([actor_cond()]))
        self.assertTrue(ok, reason)
        graph = fc.rule_to_graph(normalised)
        for node in graph["nodes"]:
            if node["kind"] == "actor_is":
                node["params"]["channel_id"] = CHANNEL_ID
        ok, reason, _ = fc.graph_to_rule(graph)
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_params")

        graph = fc.rule_to_graph(normalised)
        for node in graph["nodes"]:
            if node["kind"] == "actor_is":
                node["params"]["actor_id"] = NONASCII_ID
        ok, reason, _ = fc.graph_to_rule(graph)
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_condition")


class TestDryRun(unittest.TestCase):
    def setUp(self):
        self.guild, self.alice, self.author = make_guild()

    def test_bot_preview_actor_is_configured_user(self):
        record = {"id": 7, "event_type": "voice_join",
                  "conditions": [actor_cond()],
                  "actions": [{"kind": "send_message", "template": "hi {user}"}]}
        event = _synthetic_event(record, make_ctx(self.guild, self.author))
        self.assertEqual(event["actor_id"], ACTOR_ID)
        self.assertTrue(fc.conditions_match(record["conditions"], event))

    def test_bot_preview_unresolvable_actor_no_matches(self):
        record = {"id": 7, "event_type": "voice_join",
                  "conditions": [actor_cond(OTHER_ID)],
                  "actions": [{"kind": "send_message", "template": "hi {user}"}]}
        event = _synthetic_event(record, make_ctx(self.guild, self.author))
        self.assertNotEqual(event["actor_id"], OTHER_ID)
        self.assertFalse(fc.conditions_match(record["conditions"], event))

    def test_web_preview_defaults_to_configured_actor(self):
        record = {"id": 7, "event_type": "voice_join",
                  "conditions": [actor_cond()],
                  "actions": [{"kind": "send_message", "template": "hi {user}"}]}
        event = _flow_synthetic_event(record, GUILD_ID, OWNER_ID, FlowDryRunReq())
        self.assertEqual(event["actor_id"], ACTOR_ID)
        self.assertTrue(fc.conditions_match(record["conditions"], event))

    def test_web_preview_explicit_fixture_wins(self):
        record = {"id": 7, "event_type": "voice_join",
                  "conditions": [actor_cond()],
                  "actions": [{"kind": "send_message", "template": "hi {user}"}]}
        event = _flow_synthetic_event(
            record, GUILD_ID, OWNER_ID, FlowDryRunReq(actor_id=OTHER_ID))
        self.assertEqual(event["actor_id"], OTHER_ID)
        self.assertFalse(fc.conditions_match(record["conditions"], event))


class TestLocales(unittest.TestCase):
    def test_actor_strings_in_all_five_locales(self):
        for lang in ("tr", "en", "de", "es", "fr"):
            path = os.path.join(PROJECT_ROOT, "locales", f"{lang}.json")
            with open(path, encoding="utf-8") as fh:
                flows = json.load(fh)["flows"]
            self.assertIn("bad_actor", flows, lang)
            self.assertIn("actor_is=", flows["bad_condition"], lang)
            self.assertIn("actor_is=", flows["help"], lang)
            self.assertIn("actor_is=", flows["unknown_option"], lang)
            self.assertIn("actor_is=", flows["missing_name"], lang)


if __name__ == "__main__":
    unittest.main()
