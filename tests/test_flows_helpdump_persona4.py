"""Persona-p4 helpdump pins (night/flow7-helpdump).

1. flows.help + cmd.akıs.help name FLOW_BURST_CONDITIONS_ENABLED /
   FLOW_VOICE_TIME_CONDITIONS_ENABLED next to msg_burst= /
   voice_minutes_at_least= listings, in all 5 locales.
2. Burst format is shown with example msg_burst=20/3m and defaults
   count=20 window=180s (core BURST_DEFAULT_*), not left silent.
3. unknown_option / bad_condition strings include
   voice_minutes_at_least= and state voice_leave-only.
4. Dry-run synthetic events (bot + web mirror) carry the rule's own
   voice threshold so create -> test -> enable can pass dry-run;
   the cog's dry-run tracker snapshot must not overwrite it, while
   live events stay fail-closed on tracker totals.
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

import dbtools  # noqa: E402,F401
from Commands.flows import Flows, VoiceTimeTracker, _synthetic_event  # noqa: E402
from core import flows as fc  # noqa: E402
from web.api.main import FlowDryRunReq, _flow_synthetic_event  # noqa: E402

GUILD_ID = "920000000000000001"
ACTOR_ID = "920000000000000003"
CHANNEL_ID = "920000000000000020"
LANGS = ("en", "tr", "de", "es", "fr")
TOKENS = ("FLOW_BURST_CONDITIONS_ENABLED", "FLOW_VOICE_TIME_CONDITIONS_ENABLED",
          "msg_burst=", "voice_minutes_at_least=", "msg_burst=20/3m",
          "count=20", "window=180s")


def load(lang):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


class TestHelpTokensAllLocales(unittest.TestCase):
    def test_flows_help_and_cmd_help_tokens(self):
        for lang in LANGS:
            data = load(lang)
            for label, text in (("flows.help", data["flows"]["help"]),
                                ("cmd.akıs.help", data["cmd"]["akıs"]["help"])):
                for token in TOKENS:
                    self.assertIn(token, text, f"{lang}:{label} {token}")

    def test_burst_defaults_match_core(self):
        self.assertEqual(fc.BURST_DEFAULT_COUNT, 20)
        self.assertEqual(fc.BURST_DEFAULT_WINDOW_SECONDS, 180)

    def test_error_strings_name_voice_leave_only(self):
        for lang in LANGS:
            flows = load(lang)["flows"]
            for key in ("unknown_option", "bad_condition"):
                text = flows[key]
                self.assertIn("voice_minutes_at_least=", text, f"{lang}:{key}")
                self.assertIn("voice_leave", text, f"{lang}:{key}")


def make_record():
    return {
        "id": "rule-p4", "name": "long-voice", "event_type": "voice_leave",
        "conditions": [{"kind": "voice_minutes_at_least", "minutes": 60}],
        "actions": [{"kind": "send_message", "template": "long session"}],
    }


def make_ctx():
    member = SimpleNamespace(id=int(ACTOR_ID), name="Actor",
                             display_name="Actor", bot=False, roles=[])
    guild = SimpleNamespace(id=int(GUILD_ID), name="Server", owner_id=int(ACTOR_ID),
                            roles=[], channels=[], members=[member])
    guild.get_channel = lambda cid: None
    guild.get_member = lambda mid: member if str(mid) == ACTOR_ID else None
    ctx = SimpleNamespace(guild=guild, author=member, channel=None,
                          message=SimpleNamespace(id=424242))
    return ctx, guild, member


class TestDryRunVoiceSynthetic(unittest.TestCase):
    def test_bot_synthetic_event_carries_threshold(self):
        ctx, _, _ = make_ctx()
        event = _synthetic_event(make_record(), ctx)
        self.assertEqual(event["voice_minutes"], 60)
        self.assertTrue(fc.condition_matches(
            {"kind": "voice_minutes_at_least", "minutes": 60}, event))

    def test_web_synthetic_event_mirrors_threshold(self):
        event = _flow_synthetic_event(make_record(), GUILD_ID, ACTOR_ID,
                                      FlowDryRunReq())
        self.assertEqual(event["voice_minutes"], 60)
        self.assertTrue(fc.condition_matches(
            {"kind": "voice_minutes_at_least", "minutes": 60}, event))
        # Explicit fixture still wins (preview other branches).
        event2 = _flow_synthetic_event(
            make_record(), GUILD_ID, ACTOR_ID,
            FlowDryRunReq(values={"voice_minutes": 5}))
        self.assertEqual(event2["voice_minutes"], 5)
        self.assertFalse(fc.condition_matches(
            {"kind": "voice_minutes_at_least", "minutes": 60}, event2))

    def test_cog_dry_run_preserves_synthetic_live_fails_closed(self):
        ctx, guild, member = make_ctx()
        cog = Flows.__new__(Flows)
        cog._voice_tracker = VoiceTimeTracker()
        event = _synthetic_event(make_record(), ctx)
        cog._track_voice_time(event, guild, member, dry_run=True)
        self.assertEqual(event["voice_minutes"], 60)
        # Live path: a tampered/pre-seeded value is overwritten by the
        # tracker totals (0 here) — fail-closed, never trusted.
        live = _synthetic_event(make_record(), ctx)
        cog._track_voice_time(live, guild, member, dry_run=False)
        self.assertEqual(live["voice_minutes"], 0)

    def test_dry_run_dispatch_previews_ok(self):
        ctx, _, _ = make_ctx()
        record = make_record()
        record.update({"state": "testing", "guild_id": GUILD_ID,
                       "created_by": ACTOR_ID, "cooldown_seconds": 0,
                       "owner_role_ids_snapshot": []})
        event = _synthetic_event(record, ctx)
        cog = Flows.__new__(Flows)
        cog._voice_tracker = VoiceTimeTracker()
        cog._track_voice_time(event, ctx.guild, ctx.author, dry_run=True)
        ctx_for = lambda rule, action, ev: {  # noqa: E731
            "owner_is_member": True, "owner_is_guild_owner": False,
            "owner_top_position": 10, "owner_role_ids": {"920000000000000010"},
            "snapshot_owner_role_ids": {"920000000000000010"},
            "owner_permissions": {"manage_roles"},
            "bot_top_position": 20,
            "bot_permissions": {"manage_roles", "send_messages", "view_channel"},
            "target_role_position": 5, "target_role_permissions": set(),
            "target_is_guild_owner": False, "target_member_present": True,
            "target_member_id": ACTOR_ID, "target_is_bot": False,
            "target_top_position": 3, "panic_locked": False,
            "reward_daily_total": 0, "reward_weekly_total": 0,
            "reward_already_paid": False,
        }
        decisions, _ = fc.dispatch_decisions(
            event, [record], ctx_for=ctx_for, limiter=fc.FlowLimiter(),
            dry_run=True, panic_locked=False, voice_time_feature_off=False)
        self.assertTrue(any(d.get("outcome") == "dry_run" for d in decisions),
                        decisions)


if __name__ == "__main__":
    unittest.main()
