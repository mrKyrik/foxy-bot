"""FLOW-LOAD multi-guild load soak pins (Level M of tests/flow_fuzz.py).

Fast in-suite run uses a small N; the long soak (25 guilds) is opt-in:

    FLOW_LOAD_LONG=1 python -m pytest tests/test_flows_load.py -q
    python tests/flow_fuzz.py --level M --seed 42 --guilds 25 --m-events 400

Pins: cross-guild isolation under concurrent load (F4 audit rows, per-guild
caps), breaker isolation even for a duplicated rule id, kill-switch scoping
(guild vs global), hot-guild fairness vs a quiet guild + same-guild lock
queueing, and bounded DB write amplification per event (breaker upserts
and per-decision rule re-loads).
"""
import asyncio
import logging
import os
import sys

import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if os.path.dirname(__file__) not in sys.path:
    sys.path.insert(0, os.path.dirname(__file__))

import flow_fuzz as fz  # noqa: E402


@pytest.fixture(autouse=True)
def _quiet_injected_failures():
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


class TestLevelM:
    def test_multi_guild_soak_small(self):
        stats = asyncio.run(fz.run_level_m(42, guild_count=6,
                                           events_per_guild=40,
                                           rules_per_guild=2))
        assert stats["events"] == 240
        assert stats["executed_total"] > 0
        # Every decision is audited exactly once (rows == decisions is
        # asserted inside the harness per guild).
        assert stats["audit_rows"] > stats["executed_total"]
        # Parallel buckets: more executions than one guild's burst alone
        # would allow in the same wall window.
        assert stats["executed_total"] > fz.fc.GUILD_BURST // 4

    def test_breaker_isolation_duplicate_rule_id(self):
        result = asyncio.run(fz.run_m_breaker_isolation())
        assert result["state_a"] == "suspended"
        assert result["state_b"] == "suspended"

    def test_kill_switch_scoping(self):
        result = asyncio.run(fz.run_m_kill_switch())
        assert result["guild_scoped"] is True
        assert result["global_stops_all"] is True

    def test_fairness_hot_vs_quiet_guild(self):
        result = asyncio.run(fz.run_m_fairness())
        assert result["quiet_s"] < result["hot_total_s"] * 0.5
        assert result["same_guild_gap_s"] > 0


class TestWriteAmplification:
    def test_breaker_persist_bounded(self):
        stats = asyncio.run(fz.run_m_write_amp())
        healthy = stats["healthy_10_events"]
        # Healthy executions with zeroed streaks must not upsert breaker
        # state per fire.
        assert healthy.get("upsert_flow_breaker_state", 0) == 0, healthy
        # One audit row per executed decision (10 events, 1 action each).
        assert healthy.get("record_flow_execution", 0) == 10, healthy
        triple_exec = stats["triple_execute_1_event"]
        # RT3 §19: the executed-rule binding re-reads the rule before
        # EVERY action (a mid-fire web disable must refuse action 2),
        # so the bound is at most one rule re-load per executed
        # decision — not one per event. Triple fire = 3 decisions.
        assert triple_exec.get("get_flow_rule", 0) <= 3, triple_exec
        triple_denial = stats["triple_denial_1_event"]
        assert stats["triple_denial_decisions"] == 3
        # Three denied decisions for one rule in one event coalesce to a
        # single breaker upsert.
        assert triple_denial.get("upsert_flow_breaker_state", 0) <= 1, \
            triple_denial


@pytest.mark.skipif(os.environ.get("FLOW_LOAD_LONG") != "1",
                    reason="long multi-guild soak is opt-in (FLOW_LOAD_LONG=1)")
class TestLongSoakM:
    def test_long_soak_25_guilds(self):
        stats = asyncio.run(fz.run_level_m(42, guild_count=25,
                                           events_per_guild=300,
                                           rules_per_guild=4))
        assert stats["events"] == 7500
        assert stats["executed_total"] > 0
        assert stats["audit_rows"] > 0
        assert stats["ops"]["record_flow_execution"] == stats["audit_rows"]
