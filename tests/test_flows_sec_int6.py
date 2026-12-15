"""sec-int6 regressions F-1/F-2/F-3 (flow6-sec-int6.md).

F-1: tampered enabled voice_join+voice_minutes rule must not execute
     on a voice_join event carrying voice_minutes=999 (fire-time
     voice_leave re-check in _leaf_base_matches).
F-2: VoiceTimeTracker retained totals/starts stay bounded under a
     5000-pair probe (LRU cap mirroring BURST_TRACKER_MAX_ACTORS).
F-3: validate_graph rejects an or/any_of group whose children exceed
     MAX_LEAF_CONDITIONS_PER_RULE at the graph layer.
"""
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import VOICE_TRACKER_MAX_PAIRS, VoiceTimeTracker  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "920000000000000001"
ACTOR_ID = "920000000000000003"
ROLE_ID = "920000000000000010"
CHANNEL_ID = "920000000000000020"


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
        "owner_is_member": True, "owner_is_guild_owner": False,
        "owner_top_position": 10, "owner_role_ids": {ROLE_ID},
        "snapshot_owner_role_ids": {ROLE_ID},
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
    ctx.update(overrides)
    return ctx


def make_event(**overrides):
    event = {
        "type": "voice_leave", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(),
        "channel_id": CHANNEL_ID, "message_id": None,
        "level": 0, "old_level": 0, "trace_id": "trace-sec6",
        "depth": 0, "origin": "user",
        "voice_minutes": 0, "stream_minutes": 0,
        "values": {"user_id": ACTOR_ID, "user_name": "Actor",
                   "server_name": "Server", "channel_id": CHANNEL_ID,
                   "channel_name": "general"},
    }
    event.update(overrides)
    return event


# ---------------------------------------------------------------------------
# F-1
# ---------------------------------------------------------------------------

class TestF1VoiceLeaveRecheck(unittest.TestCase):
    def _tampered_rule(self, **overrides):
        rule = {
            "id": "tampered", "name": "tampered", "event_type": "voice_join",
            "guild_id": GUILD_ID,
            "conditions": [{"kind": "voice_minutes_at_least", "minutes": 10}],
            "actions": [{"kind": "send_message", "template": "hi",
                         "channel_id": None}],
            "state": "enabled", "created_by": ACTOR_ID,
            "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
        }
        rule.update(overrides)
        return rule

    def test_tamper_probe_denied_at_dispatch(self):
        event = make_event(type="voice_join", voice_minutes=999,
                           stream_minutes=999)
        decisions, _ = fc.dispatch_decisions(
            event, [self._tampered_rule()],
            ctx_for=lambda r, a, e: ceiling_ctx(),
            limiter=fc.FlowLimiter(), panic_locked=False,
            invoke_feature_off=False, content_feature_off=False,
            burst_feature_off=False, voice_time_feature_off=False)
        self.assertEqual(decisions, [])

    def test_leaf_fails_closed_off_voice_leave(self):
        cond = {"kind": "voice_minutes_at_least", "minutes": 10}
        for etype in ("voice_join", "level_up", "member_join",
                      "message_created"):
            self.assertFalse(
                fc.condition_matches(
                    cond, make_event(type=etype, voice_minutes=999)),
                etype)
        scond = {"kind": "stream_minutes_at_least", "minutes": 10}
        self.assertFalse(fc.condition_matches(
            scond, make_event(type="voice_join", stream_minutes=999)))

    def test_leaf_still_matches_on_voice_leave(self):
        cond = {"kind": "voice_minutes_at_least", "minutes": 10}
        self.assertTrue(fc.condition_matches(
            cond, make_event(type="voice_leave", voice_minutes=999)))


# ---------------------------------------------------------------------------
# F-2
# ---------------------------------------------------------------------------

class TestF2VoiceTrackerBounded(unittest.TestCase):
    def test_5000_pair_probe_retained_bounded(self):
        clock = FakeClock()
        tracker = VoiceTimeTracker(clock=clock)
        for i in range(5000):
            user = f"user{i}"
            tracker.voice_join(GUILD_ID, user)
            tracker.stream_start(GUILD_ID, user)
            clock.advance(120)
            tracker.voice_leave(GUILD_ID, user)
        self.assertLessEqual(len(tracker._voice_seconds),
                             VOICE_TRACKER_MAX_PAIRS)
        self.assertLessEqual(len(tracker._stream_seconds),
                             VOICE_TRACKER_MAX_PAIRS)
        self.assertLess(len(tracker._voice_seconds), 5000)
        self.assertEqual(len(tracker._voice_start), 0)
        self.assertEqual(len(tracker._stream_start), 0)
        # Newest retained, oldest evicted.
        self.assertEqual(
            tracker.snapshot(GUILD_ID, "user4999")["voice_minutes"], 2)
        self.assertEqual(
            tracker.snapshot(GUILD_ID, "user0")["voice_minutes"], 0)

    def test_open_segments_bounded(self):
        tracker = VoiceTimeTracker(clock=FakeClock(), max_pairs=16)
        for i in range(100):
            tracker.voice_join(GUILD_ID, f"u{i}")
            tracker.stream_start(GUILD_ID, f"u{i}")
        self.assertLessEqual(len(tracker._voice_start), 16)
        self.assertLessEqual(len(tracker._stream_start), 16)

    def test_lru_evicts_oldest_not_recently_touched(self):
        clock = FakeClock()
        tracker = VoiceTimeTracker(clock=clock, max_pairs=3)
        for user in ("a", "b", "c"):
            tracker.voice_join(GUILD_ID, user)
            clock.advance(60)
            tracker.voice_leave(GUILD_ID, user)
        tracker.snapshot(GUILD_ID, "a")  # touch oldest -> now recent
        tracker.voice_join(GUILD_ID, "d")
        clock.advance(60)
        tracker.voice_leave(GUILD_ID, "d")  # evicts "b", not "a"
        self.assertEqual(
            tracker.snapshot(GUILD_ID, "a")["voice_minutes"], 1)
        self.assertEqual(
            tracker.snapshot(GUILD_ID, "b")["voice_minutes"], 0)
        self.assertLessEqual(len(tracker._voice_seconds), 3)


# ---------------------------------------------------------------------------
# F-3
# ---------------------------------------------------------------------------

def _graph_with_group(kind, children):
    if kind == "any_of":
        cond = {"id": "c1", "type": "condition", "kind": "any_of",
                "params": {"any_of": children}}
    else:
        cond = {"id": "c1", "type": "condition", "kind": "or",
                "params": {"op": "or", "children": children}}
    return {
        "nodes": [
            {"id": "trigger", "type": "trigger", "kind": "level_up",
             "params": {}},
            cond,
            {"id": "a1", "type": "action", "kind": "send_message",
             "params": {"template": "hi"}},
        ],
        "edges": [{"from": "trigger", "to": "c1"},
                  {"from": "c1", "to": "a1"}],
    }


class TestF3GraphChildrenCap(unittest.TestCase):
    LEAF = {"kind": "level_at_least", "level": 1}

    def test_or_group_5000_children_rejected_at_graph_layer(self):
        graph = _graph_with_group("or", [dict(self.LEAF) for _ in range(5000)])
        ok, reason, _ = fc.validate_graph(graph)
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_params")
        ok, _, _ = fc.graph_to_rule(graph, name="x")
        self.assertFalse(ok)

    def test_any_of_group_5000_children_rejected_at_graph_layer(self):
        graph = _graph_with_group(
            "any_of", [dict(self.LEAF) for _ in range(5000)])
        ok, reason, _ = fc.validate_graph(graph)
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_params")

    def test_children_cap_boundary(self):
        cap = fc.MAX_LEAF_CONDITIONS_PER_RULE
        ok, reason, _ = fc.validate_graph(
            _graph_with_group("or", [dict(self.LEAF) for _ in range(cap)]))
        self.assertTrue(ok, reason)
        ok, _, _ = fc.validate_graph(
            _graph_with_group("or",
                              [dict(self.LEAF) for _ in range(cap + 1)]))
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
