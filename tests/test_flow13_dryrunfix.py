"""flow13 dry-run parity + giveaway-start dedupe pins.

- web/api/main.py must register the giveaway START route exactly once
  (a merge compose duplicated the endpoint byte-identically); cancel
  and reroll stay registered once each.
- ``_flow_synthetic_event`` mirrors the bot's ``_synthetic_event``
  content synthesis: ``_content_match_view`` from the rule's own
  positive literals + a placeholder snowflake ``message_id`` for
  message_created previews, so a content rule can match in dry-run.
- ``_flow_preset_env_gate`` covers selam-reaction / person-speak with
  FLOW_CONTENT_TRIGGERS_ENABLED (the preset badge/modal warning).
"""
import ast
import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")
os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef")

import dbtools  # noqa: E402,F401
from core import flows as flow_core  # noqa: E402
from web.api import main as api_main  # noqa: E402
from web.api.main import FlowDryRunReq, app  # noqa: E402

GUILD_ID = "999888777666555444"
ACTOR_ID = "111222333444555666"
CHANNEL_ID = "222333444555666777"


def _routes(path):
    return [r for r in app.routes if getattr(r, "path", None) == path]


class TestGiveawayStartSingleRegistration(unittest.TestCase):
    def test_start_route_registered_exactly_once(self):
        routes = _routes("/api/settings/giveaways/{guild_id}/start")
        self.assertEqual(len(routes), 1)
        self.assertIn("POST", routes[0].methods)

    def test_cancel_and_reroll_routes_untouched(self):
        for suffix in ("cancel", "reroll"):
            routes = _routes(f"/api/settings/giveaways/{{guild_id}}/{suffix}")
            self.assertEqual(len(routes), 1, suffix)
            self.assertIn("POST", routes[0].methods)

    def test_single_start_giveaway_definition_in_source(self):
        src_path = os.path.join(PROJECT_ROOT, "web", "api", "main.py")
        with open(src_path, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        starts = [
            n for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            and n.name == "start_giveaway"
        ]
        self.assertEqual(len(starts), 1)
        for sibling in ("cancel_giveaway", "reroll_giveaway"):
            names = [
                n.name for n in tree.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            self.assertEqual(names.count(sibling), 1, sibling)


class TestSyntheticContentParity(unittest.TestCase):
    def _record(self, conditions, event_type="message_created"):
        return {"id": "r1", "event_type": event_type,
                "conditions": conditions,
                "actions": [{"kind": "add_reaction", "emoji": "👋"}]}

    def test_content_view_and_message_id_synthesized(self):
        conditions = [
            {"kind": "channel_is", "channel_id": CHANNEL_ID},
            {"kind": "content_contains", "literal": "selam"},
        ]
        event = api_main._flow_synthetic_event(
            self._record(conditions), GUILD_ID, ACTOR_ID, FlowDryRunReq())
        self.assertEqual(event["_content_match_view"], "selam")
        self.assertTrue(str(event["message_id"]).isdigit())
        self.assertTrue(flow_core.conditions_match(conditions, event))

    def test_multiple_literals_joined_like_bot(self):
        conditions = [
            {"kind": "content_contains", "literal": "selam"},
            {"kind": "content_word", "literal": "hello"},
        ]
        event = api_main._flow_synthetic_event(
            self._record(conditions), GUILD_ID, ACTOR_ID, FlowDryRunReq())
        self.assertEqual(event["_content_match_view"], "selam hello")

    def test_negated_literal_not_targeted(self):
        conditions = [
            {"op": "not", "children": [
                {"kind": "content_contains", "literal": "spam"}]},
            {"kind": "content_contains", "literal": "selam"},
        ]
        event = api_main._flow_synthetic_event(
            self._record(conditions), GUILD_ID, ACTOR_ID, FlowDryRunReq())
        self.assertEqual(event["_content_match_view"], "selam")

    def test_explicit_fixture_overrides_win(self):
        conditions = [{"kind": "content_contains", "literal": "selam"}]
        req = FlowDryRunReq(values={"_content_match_view": "other",
                                    "message_id": "424242"})
        event = api_main._flow_synthetic_event(
            self._record(conditions), GUILD_ID, ACTOR_ID, req)
        self.assertEqual(event["_content_match_view"], "other")
        self.assertEqual(event["message_id"], "424242")

    def test_non_message_event_has_no_synthetic_message(self):
        record = self._record(
            [{"kind": "level_at_least", "level": 15}],
            event_type="level_up")
        event = api_main._flow_synthetic_event(
            record, GUILD_ID, ACTOR_ID, FlowDryRunReq())
        self.assertIsNone(event["message_id"])
        self.assertIsNone(event["_content_match_view"])


class TestPresetEnvGateContent(unittest.TestCase):
    def test_selam_and_person_speak_gate_off_by_default(self):
        with patch.dict(os.environ, {"FLOW_CONTENT_TRIGGERS_ENABLED": ""}):
            for name in ("selam-reaction", "person-speak"):
                gate = api_main._flow_preset_env_gate(name)
                self.assertEqual(
                    gate, {"switch": "FLOW_CONTENT_TRIGGERS_ENABLED",
                           "enabled": False}, name)

    def test_selam_gate_on(self):
        with patch.dict(os.environ, {"FLOW_CONTENT_TRIGGERS_ENABLED": "1"}):
            gate = api_main._flow_preset_env_gate("selam-reaction")
            self.assertEqual(gate["switch"], "FLOW_CONTENT_TRIGGERS_ENABLED")
            self.assertTrue(gate["enabled"])

    def test_existing_gates_unchanged(self):
        with patch.dict(os.environ, {"FLOW_CONTENT_TRIGGERS_ENABLED": ""}):
            burst = api_main._flow_preset_env_gate("burst-alert")
            voice = api_main._flow_preset_env_gate("voice-vip")
            other = api_main._flow_preset_env_gate("level-swap")
        self.assertEqual(burst["switch"], "FLOW_BURST_CONDITIONS_ENABLED")
        self.assertEqual(voice["switch"],
                         "FLOW_VOICE_TIME_CONDITIONS_ENABLED")
        self.assertIsNone(other)


if __name__ == "__main__":
    unittest.main()
