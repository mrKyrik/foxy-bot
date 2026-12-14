"""FLOW-NIGHT-3 randomized soak/fuzz pins for the flow dispatcher.

The harness itself lives in ``tests/flow_fuzz.py`` (seeded generators +
invariant checks, levels A/B/V and scripted scenarios C/D/F). This file
is its fast in-suite run; the long soak (60k Level-A events + 2.4k
Level-B events) is opt-in via ``FLOW_FUZZ_LONG=1``:

    FLOW_FUZZ_LONG=1 python -m pytest tests/test_flows_fuzz.py -q
    python tests/flow_fuzz.py --seed 42 --events 60000   # same, as a CLI

Regression pins: scenario C (per-event cap must not produce decisions
for disabled/condition-failing rules — fix in ``core/flows.py`` moved
the cap check after state/conditions/trace), scenario D (dry-run
preview agrees with the live peek), scenario F (denial breaker trips
under an actor-interval flood and the rule stays silent afterwards).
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


class TestLevelA:
    @pytest.mark.parametrize("seed", [42, 1, 7])
    def test_soak_2000_events(self, seed):
        stats = fz.run_level_a(seed, 2000, 12)
        assert stats["events"] == 2000
        assert stats["executed"] > 0
        assert stats["decisions"] > stats["executed"]

    def test_deterministic_digest(self):
        first = fz.run_level_a(42, 1500, 12)
        second = fz.run_level_a(42, 1500, 12)
        assert first["digest"] == second["digest"]
        assert first["outcomes"] == second["outcomes"]


class TestLevelB:
    def test_cog_soak_300_events(self):
        stats = asyncio.run(fz.run_level_b(42, 300, 12))
        assert stats["events"] == 300
        assert stats["executed_audit"] > 0
        # Audit-row accounting: outcomes sum to the decision total.
        assert sum(stats["outcomes"].values()) == stats["decisions"]


class TestValidationFuzz:
    def test_garbage_never_raises(self):
        stats = fz.run_validation_fuzz(42, rounds=2000)
        assert stats["rounds"] == 2000


class TestScenarios:
    def test_flood_breaker_trips_and_stays_silent(self):
        result = fz.run_flood_scenario()
        assert result["tripped_at"] is not None
        assert result["executions_before_trip"] >= 1

    def test_cap_only_decides_matching_rules(self):
        # Regression pin (FLOW-NIGHT-3 scenario C): before the fix, a
        # disabled rule and a condition-failing rule positioned after
        # the 5 fired rules both received queue_full decisions (audit
        # rows in the cog); a matching overflow rule still must.
        result = fz.run_cap_scenario()
        assert result["executed"] == 5

    def test_dryrun_preview_matches_live_peek(self):
        result = fz.run_dryrun_consistency()
        assert result["preview_reason"] == "rate_rule_actor"


@pytest.mark.skipif(os.environ.get("FLOW_FUZZ_LONG") != "1",
                    reason="long soak is opt-in (FLOW_FUZZ_LONG=1)")
class TestLongSoak:
    def test_long_soak(self):
        stats_a = fz.run_level_a(42, 60000, 12)
        assert stats_a["events"] == 60000
        assert stats_a["executed"] > 0
        stats_b = asyncio.run(fz.run_level_b(42, 2400, 12))
        assert stats_b["events"] == 2400
        assert sum(stats_b["outcomes"].values()) == stats_b["decisions"]
