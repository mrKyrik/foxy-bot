"""FLOW6 v1 pin tests: voice/stream duration leave-thresholds.

Spec (FLOW-PHASE4-DESIGN section 4): ``voice_minutes_at_least`` /
``stream_minutes_at_least`` conditions on ``voice_leave`` rules only,
cumulative minutes from the Flows cog's in-memory session tracker
(no DB schema; restart resets totals — documented v1 limit), gated by
``FLOW_VOICE_TIME_CONDITIONS_ENABLED`` (default OFF), capped at 10080
minutes. Data-map verdict: the durable ``levels.voice_time`` counter
is eligibility-filtered (AFK/deaf exclusions), truncated per segment,
flushed on session end / hourly sync, and has no stream counterpart,
so it is deliberately not reused here.

All timing is driven by a fake clock — no sleeps, no wall clock.
"""
import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import (  # noqa: E402
    Flows,
    VoiceTimeTracker,
    note_voice_stream_transition,
    parse_add_rest,
)
from core import flows as fc  # noqa: E402

GUILD_ID = "910000000000000001"
GUILD2_ID = "910000000000000002"
ACTOR_ID = "910000000000000003"
OTHER_ID = "910000000000000004"
ROLE_ID = "910000000000000010"
CHANNEL_ID = "910000000000000020"


class FakeClock:
    def __init__(self, start=1000.0):
        self.now = float(start)

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += float(seconds)
        return self.now


def ceiling_ctx(**overrides):
    ctx = {
        "owner_is_member": True,
        "owner_is_guild_owner": False,
        "owner_top_position": 10,
        "owner_role_ids": {ROLE_ID},
        "snapshot_owner_role_ids": {ROLE_ID},
        "owner_permissions": {"manage_roles", "moderate_members", "manage_nicknames"},
        "bot_top_position": 20,
        "bot_permissions": {"manage_roles", "moderate_members", "manage_nicknames",
                            "add_reactions", "send_messages", "view_channel"},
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


def make_event(**overrides):
    event = {
        "type": "voice_leave", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(),
        "channel_id": CHANNEL_ID, "message_id": None,
        "level": 0, "old_level": 0,
        "trace_id": "trace-f6", "depth": 0, "origin": "user",
        "voice_minutes": 0, "stream_minutes": 0,
        "values": {
            "user_id": ACTOR_ID, "user_name": "Actor",
            "server_name": "Server", "channel_id": CHANNEL_ID,
            "channel_name": "general",
        },
    }
    event.update(overrides)
    return event


def make_rule(**overrides):
    rule = {
        "id": "rule-f6", "name": "F6 rule", "event_type": "voice_leave",
        "guild_id": GUILD_ID,
        "conditions": [{"kind": "voice_minutes_at_least", "minutes": 60}],
        "actions": [{"kind": "send_message", "template": "long session",
                     "channel_id": None}],
        "state": "enabled", "created_by": ACTOR_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
    }
    rule.update(overrides)
    return rule


def decide(event, rules, **kwargs):
    kwargs.setdefault("ctx_for", lambda rule, action, ev: ceiling_ctx())
    kwargs.setdefault("limiter", fc.FlowLimiter())
    kwargs.setdefault("panic_locked", False)
    kwargs.setdefault("voice_time_feature_off", False)
    decisions, _ = fc.dispatch_decisions(event, rules, **kwargs)
    return decisions


def make_cog(clock):
    cog = Flows.__new__(Flows)
    cog._voice_tracker = VoiceTimeTracker(clock=clock)
    return cog


# ---------------------------------------------------------------------------
# Tracker accumulation (fake clock)
# ---------------------------------------------------------------------------

class TestTrackerAccumulation(unittest.TestCase):
    def test_two_half_minute_segments_make_one_minute(self):
        clock = FakeClock()
        tracker = VoiceTimeTracker(clock=clock)
        tracker.voice_join(GUILD_ID, ACTOR_ID)
        clock.advance(30)
        tracker.voice_leave(GUILD_ID, ACTOR_ID)
        self.assertEqual(tracker.snapshot(GUILD_ID, ACTOR_ID)["voice_minutes"], 0)
        tracker.voice_join(GUILD_ID, ACTOR_ID)
        clock.advance(30)
        totals = tracker.voice_leave(GUILD_ID, ACTOR_ID)
        self.assertEqual(totals["voice_minutes"], 1)

    def test_sub_minute_remainders_accumulate_across_segments(self):
        clock = FakeClock()
        tracker = VoiceTimeTracker(clock=clock)
        for _ in range(3):
            tracker.voice_join(GUILD_ID, ACTOR_ID)
            clock.advance(59)
            tracker.voice_leave(GUILD_ID, ACTOR_ID)
        # 177s total -> 2 whole minutes (floor of the total).
        self.assertEqual(tracker.snapshot(GUILD_ID, ACTOR_ID)["voice_minutes"], 2)

    def test_duplicate_join_keeps_earliest_start(self):
        clock = FakeClock()
        tracker = VoiceTimeTracker(clock=clock)
        tracker.voice_join(GUILD_ID, ACTOR_ID)
        clock.advance(1800)
        tracker.voice_join(GUILD_ID, ACTOR_ID)  # duplicate open: no-op
        clock.advance(1800)
        self.assertEqual(tracker.voice_leave(GUILD_ID, ACTOR_ID)["voice_minutes"], 60)

    def test_leave_without_join_is_zero_noop(self):
        tracker = VoiceTimeTracker(clock=FakeClock())
        self.assertEqual(tracker.voice_leave(GUILD_ID, ACTOR_ID),
                         {"voice_minutes": 0, "stream_minutes": 0})

    def test_backwards_clock_never_negative(self):
        clock = FakeClock(start=5000.0)
        tracker = VoiceTimeTracker(clock=clock)
        tracker.voice_join(GUILD_ID, ACTOR_ID)
        clock.now = 1000.0  # clock jumps backwards
        self.assertEqual(tracker.voice_leave(GUILD_ID, ACTOR_ID)["voice_minutes"], 0)
        self.assertEqual(tracker.snapshot(GUILD_ID, ACTOR_ID)["voice_minutes"], 0)

    def test_live_snapshot_includes_open_segment(self):
        clock = FakeClock()
        tracker = VoiceTimeTracker(clock=clock)
        tracker.voice_join(GUILD_ID, ACTOR_ID)
        clock.advance(600)
        self.assertEqual(tracker.snapshot(GUILD_ID, ACTOR_ID)["voice_minutes"], 10)
        self.assertEqual(
            tracker.snapshot(GUILD_ID, ACTOR_ID, include_live=False)["voice_minutes"], 0)


class TestTrackerStream(unittest.TestCase):
    def test_stream_segments_accumulate(self):
        clock = FakeClock()
        tracker = VoiceTimeTracker(clock=clock)
        tracker.stream_start(GUILD_ID, ACTOR_ID)
        clock.advance(1200)
        totals = tracker.stream_stop(GUILD_ID, ACTOR_ID)
        self.assertEqual(totals["stream_minutes"], 20)
        tracker.stream_start(GUILD_ID, ACTOR_ID)
        clock.advance(1200)
        tracker.stream_stop(GUILD_ID, ACTOR_ID)
        self.assertEqual(tracker.snapshot(GUILD_ID, ACTOR_ID)["stream_minutes"], 40)

    def test_voice_leave_closes_stream_segment(self):
        clock = FakeClock()
        tracker = VoiceTimeTracker(clock=clock)
        tracker.voice_join(GUILD_ID, ACTOR_ID)
        tracker.stream_start(GUILD_ID, ACTOR_ID)
        clock.advance(1800)
        totals = tracker.voice_leave(GUILD_ID, ACTOR_ID)
        self.assertEqual(totals, {"voice_minutes": 30, "stream_minutes": 30})

    def test_stream_stop_without_start_is_noop(self):
        tracker = VoiceTimeTracker(clock=FakeClock())
        self.assertEqual(tracker.stream_stop(GUILD_ID, ACTOR_ID)["stream_minutes"], 0)


class TestTrackerIsolation(unittest.TestCase):
    def test_guild_and_user_isolation(self):
        clock = FakeClock()
        tracker = VoiceTimeTracker(clock=clock)
        tracker.voice_join(GUILD_ID, ACTOR_ID)
        tracker.voice_join(GUILD2_ID, ACTOR_ID)
        tracker.voice_join(GUILD_ID, OTHER_ID)
        clock.advance(3600)
        tracker.voice_leave(GUILD_ID, ACTOR_ID)
        self.assertEqual(tracker.snapshot(GUILD_ID, ACTOR_ID)["voice_minutes"], 60)
        # Other guild / other user still have their live segments open.
        self.assertEqual(tracker.snapshot(GUILD2_ID, ACTOR_ID)["voice_minutes"], 60)
        self.assertEqual(tracker.snapshot(GUILD_ID, OTHER_ID)["voice_minutes"], 60)
        tracker.voice_leave(GUILD2_ID, ACTOR_ID)
        self.assertEqual(tracker.snapshot(GUILD_ID, OTHER_ID)["voice_minutes"], 60)
        # Unknown pair reads as zeros.
        self.assertEqual(tracker.snapshot(GUILD2_ID, OTHER_ID),
                         {"voice_minutes": 0, "stream_minutes": 0})


# ---------------------------------------------------------------------------
# Cog integration: enrichment + threshold on leave
# ---------------------------------------------------------------------------

class TestCogTracking(unittest.TestCase):
    def _guild_member(self):
        return (SimpleNamespace(id=GUILD_ID),
                SimpleNamespace(id=ACTOR_ID, bot=False))

    def test_threshold_met_on_leave_after_accumulation(self):
        clock = FakeClock()
        cog = make_cog(clock)
        guild, member = self._guild_member()
        join = {"type": "voice_join", "actor_id": ACTOR_ID, "values": {}}
        cog._track_voice_time(join, guild, member)
        self.assertEqual(join["voice_minutes"], 0)
        clock.advance(3600)
        leave = {"type": "voice_leave", "actor_id": ACTOR_ID, "values": {}}
        cog._track_voice_time(leave, guild, member)
        self.assertEqual(leave["voice_minutes"], 60)
        self.assertEqual(leave["values"]["voice_minutes"], 60)
        # The enriched event drives the core condition at the threshold.
        event = make_event(voice_minutes=leave["voice_minutes"],
                           stream_minutes=leave["stream_minutes"])
        decisions = decide(event, [make_rule()])
        self.assertEqual(decisions[0]["outcome"], "executed")

    def test_threshold_not_met_below_minutes(self):
        event = make_event(voice_minutes=59)
        self.assertEqual(decide(event, [make_rule()]), [])

    def test_dry_run_snapshot_does_not_close_segment(self):
        clock = FakeClock()
        cog = make_cog(clock)
        guild, member = self._guild_member()
        cog._track_voice_time(
            {"type": "voice_join", "actor_id": ACTOR_ID, "values": {}},
            guild, member)
        clock.advance(600)
        preview = {"type": "voice_leave", "actor_id": ACTOR_ID, "values": {}}
        cog._track_voice_time(preview, guild, member, dry_run=True)
        self.assertEqual(preview["voice_minutes"], 10)  # live-inclusive preview
        clock.advance(600)
        real_leave = {"type": "voice_leave", "actor_id": ACTOR_ID, "values": {}}
        cog._track_voice_time(real_leave, guild, member)
        self.assertEqual(real_leave["voice_minutes"], 20)

    def test_stream_transition_via_cog_and_module_hook(self):
        clock = FakeClock()
        cog = make_cog(clock)
        guild, member = self._guild_member()
        fake_bot = SimpleNamespace(get_cog=lambda name: cog if name == "Flows" else None)
        note_voice_stream_transition(fake_bot, guild, member, True)
        clock.advance(900)
        note_voice_stream_transition(fake_bot, guild, member, False)
        leave = {"type": "voice_leave", "actor_id": ACTOR_ID, "values": {}}
        cog._track_voice_time(leave, guild, member)
        self.assertEqual(leave["stream_minutes"], 15)
        rule = make_rule(conditions=[
            {"kind": "stream_minutes_at_least", "minutes": 15}])
        event = make_event(stream_minutes=leave["stream_minutes"])
        self.assertEqual(decide(event, [rule])[0]["outcome"], "executed")

    def test_stream_threshold_on_leave_via_tracker_close(self):
        clock = FakeClock()
        cog = make_cog(clock)
        guild, member = self._guild_member()
        cog._track_voice_time(
            {"type": "voice_join", "actor_id": ACTOR_ID, "values": {}},
            guild, member)
        cog.note_voice_stream_transition(GUILD_ID, ACTOR_ID, True)
        clock.advance(1800)
        leave = {"type": "voice_leave", "actor_id": ACTOR_ID, "values": {}}
        cog._track_voice_time(leave, guild, member)
        self.assertEqual((leave["voice_minutes"], leave["stream_minutes"]), (30, 30))


# ---------------------------------------------------------------------------
# Feature gate (default OFF)
# ---------------------------------------------------------------------------

class TestFeatureOff(unittest.TestCase):
    def test_env_gate_defaults_off(self):
        self.assertFalse(fc.voice_time_conditions_enabled({}))
        self.assertFalse(fc.voice_time_conditions_enabled(
            {"FLOW_VOICE_TIME_CONDITIONS_ENABLED": "0"}))
        self.assertFalse(fc.voice_time_conditions_enabled(
            {"FLOW_VOICE_TIME_CONDITIONS_ENABLED": "off"}))
        self.assertTrue(fc.voice_time_conditions_enabled(
            {"FLOW_VOICE_TIME_CONDITIONS_ENABLED": "1"}))
        self.assertTrue(fc.voice_time_conditions_enabled(
            {"FLOW_VOICE_TIME_CONDITIONS_ENABLED": "true"}))

    def test_dispatch_denies_feature_off_by_default(self):
        event = make_event(voice_minutes=600)
        with patch.dict(os.environ, {}, clear=True):
            decisions, _ = fc.dispatch_decisions(
                event, [make_rule()],
                ctx_for=lambda r, a, e: ceiling_ctx(),
                limiter=fc.FlowLimiter(), panic_locked=False)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "feature_off"))

    def test_dispatch_executes_when_env_on(self):
        event = make_event(voice_minutes=600)
        with patch.dict(os.environ,
                        {"FLOW_VOICE_TIME_CONDITIONS_ENABLED": "1"}, clear=True):
            decisions, _ = fc.dispatch_decisions(
                event, [make_rule()],
                ctx_for=lambda r, a, e: ceiling_ctx(),
                limiter=fc.FlowLimiter(), panic_locked=False)
        self.assertEqual(decisions[0]["outcome"], "executed")

    def test_explicit_feature_off_denies_even_when_threshold_met(self):
        event = make_event(voice_minutes=600)
        decisions = decide(event, [make_rule()], voice_time_feature_off=True)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "feature_off"))

    def test_non_voice_time_rules_unaffected_by_gate(self):
        rule = make_rule(conditions=[])
        decisions = decide(make_event(), [rule], voice_time_feature_off=True)
        self.assertEqual(decisions[0]["outcome"], "executed")


# ---------------------------------------------------------------------------
# Caps, validation, trigger restriction
# ---------------------------------------------------------------------------

class TestCapsAndValidation(unittest.TestCase):
    def _payload(self, condition, event_type="voice_leave"):
        return {
            "name": "caps", "event_type": event_type,
            "conditions": [condition],
            "actions": [{"kind": "send_message", "template": "hi",
                         "channel_id": None}],
        }

    def test_parser_accepts_cap_and_rejects_above(self):
        data, reason = parse_add_rest(
            "r | on=voice_leave | voice_minutes_at_least=10080 "
            "| action=send_message text=hi")
        self.assertEqual(reason, "")
        self.assertEqual(data["conditions"],
                         [{"kind": "voice_minutes_at_least", "minutes": 10080}])
        for bad in ("10081", "0", "-5", "abc", "1.5"):
            data, reason = parse_add_rest(
                f"r | on=voice_leave | voice_minutes_at_least={bad} "
                "| action=send_message text=hi")
            self.assertIsNone(data, bad)
            self.assertEqual(reason, "bad_voice_minutes", bad)
        data, reason = parse_add_rest(
            "r | on=voice_leave | stream_minutes_at_least=10081 "
            "| action=send_message text=hi")
        self.assertIsNone(data)
        self.assertEqual(reason, "bad_stream_minutes")

    def test_validate_rule_caps(self):
        for kind in ("voice_minutes_at_least", "stream_minutes_at_least"):
            ok, reason, _ = fc.validate_rule(
                self._payload({"kind": kind, "minutes": fc.VOICE_MINUTES_MAX}))
            self.assertTrue(ok, (kind, reason))
            for bad in (10081, 0, -1, True, "abc", None):
                ok, reason, _ = fc.validate_rule(
                    self._payload({"kind": kind, "minutes": bad}))
                self.assertFalse(ok, (kind, bad))
                self.assertEqual(reason, "bad_condition", (kind, bad))

    def test_leave_trigger_only(self):
        cond = {"kind": "voice_minutes_at_least", "minutes": 60}
        ok, _, _ = fc.validate_rule(self._payload(cond, "voice_leave"))
        self.assertTrue(ok)
        for trigger in ("voice_join", "level_up", "member_join", "message_created"):
            ok, reason, _ = fc.validate_rule(self._payload(cond, trigger))
            self.assertFalse(ok, trigger)
            self.assertEqual(reason, "bad_condition", trigger)

    def test_condition_matches_fail_closed(self):
        cond = {"kind": "voice_minutes_at_least", "minutes": 60}
        self.assertTrue(fc.condition_matches(cond, make_event(voice_minutes=60)))
        self.assertFalse(fc.condition_matches(cond, make_event(voice_minutes=59)))
        self.assertFalse(fc.condition_matches(cond, make_event(voice_minutes=None)))
        self.assertFalse(fc.condition_matches(cond, make_event(voice_minutes=True)))
        bare = make_event()
        del bare["voice_minutes"]
        self.assertFalse(fc.condition_matches(cond, bare))
        # Over-cap threshold never matches, however large the total.
        over = {"kind": "voice_minutes_at_least", "minutes": 10081}
        self.assertFalse(fc.condition_matches(
            over, make_event(voice_minutes=10 ** 9)))

    def test_hops_never_carry_totals(self):
        event = make_event(voice_minutes=600, stream_minutes=600)
        hop = fc.build_hop_event(event, "level_up")
        self.assertNotIn("voice_minutes", hop)
        self.assertNotIn("stream_minutes", hop)
        cond = {"kind": "voice_minutes_at_least", "minutes": 60}
        self.assertFalse(fc.condition_matches(
            cond, make_event(voice_minutes=600, internal_hop=True)))


# ---------------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------------

class TestGraph(unittest.TestCase):
    def _record(self, **overrides):
        record = {
            "name": "g", "event_type": "voice_leave",
            "conditions": [{"kind": "voice_minutes_at_least", "minutes": 60}],
            "actions": [{"kind": "send_message", "template": "hi",
                         "channel_id": None}],
        }
        record.update(overrides)
        return record

    def test_graph_roundtrip_on_voice_leave(self):
        ok, reason, normalised = fc.graph_to_rule(
            fc.rule_to_graph(self._record()), name="g")
        self.assertTrue(ok, reason)
        self.assertEqual(normalised["event_type"], "voice_leave")
        self.assertIn({"kind": "voice_minutes_at_least", "minutes": 60},
                      normalised["conditions"])

    def test_graph_rejects_duration_condition_off_voice_leave(self):
        graph = fc.rule_to_graph(self._record())
        for node in graph["nodes"]:
            if node["type"] == "trigger":
                node["kind"] = "voice_join"
        ok, reason, _ = fc.graph_to_rule(graph, name="g")
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_condition")

    def test_graph_rejects_over_cap_minutes(self):
        record = self._record(conditions=[
            {"kind": "stream_minutes_at_least", "minutes": 10081}])
        ok, reason, _ = fc.graph_to_rule(fc.rule_to_graph(record), name="g")
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_condition")


# ---------------------------------------------------------------------------
# Locales x5
# ---------------------------------------------------------------------------

class TestLocales(unittest.TestCase):
    def test_all_five_locales_carry_new_keys_and_help_tokens(self):
        for lang in ("en", "tr", "de", "fr", "es"):
            path = os.path.join(PROJECT_ROOT, "locales", f"{lang}.json")
            with open(path, encoding="utf-8") as fh:
                flows = json.load(fh)["flows"]
            for key in ("bad_voice_minutes", "bad_stream_minutes"):
                self.assertTrue(flows.get(key), f"{lang}:{key}")
            for token in ("voice_minutes_at_least=", "stream_minutes_at_least="):
                self.assertIn(token, flows["help"], f"{lang}:help {token}")


if __name__ == "__main__":
    unittest.main()
