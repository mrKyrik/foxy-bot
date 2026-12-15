"""FLOW-UX-PERSONA2 blind-UX round-2 pin tests.

Pins measured frictions from
``docs/night-shift/ux-sim/emu-runs/persona-flow-ux2-report.md``:

- F1 (emu dead end): the sandbox engine must simulate an enabled
  deployment (``FLOW_ENABLED=1`` default), or every flow dry-run is
  ``denied_ceiling (kill_switch_global)`` and enable loops on
  ``not_tested`` with no admin-visible exit.
- F2 (observability silent zero in emu): the emulator FakeDB must
  implement ``get_recent_flow_executions`` / ``get_flow_rule_counters``
  like the real Database; the ``__getattr__`` noop made ``f.akıs son``
  and ``f.akıs istatistik`` report empty/zero over a non-empty audit
  log.
"""
import asyncio
import importlib.util
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")


def run(coro):
    return asyncio.run(coro)


def load_emu_fixtures():
    path = os.path.join(
        PROJECT_ROOT, "docs", "night-shift", "ux-sim", "fixtures.py")
    spec = importlib.util.spec_from_file_location("emu_fixtures_ux2", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestEmuEngineFlowEnabled(unittest.TestCase):
    def test_engine_defaults_flow_enabled_on(self):
        # Loading the engine module must leave FLOW_ENABLED enabled
        # unless the operator overrode it (setdefault semantics).
        path = os.path.join(
            PROJECT_ROOT, "docs", "night-shift", "ux-sim", "emu", "engine.py")
        with open(path, encoding="utf-8") as fh:
            source = fh.read()
        self.assertIn('os.environ.setdefault("FLOW_ENABLED", "1")', source)


class TestFakeDBObservabilityReads(unittest.TestCase):
    def test_recent_and_counters_mirror_database(self):
        module = load_emu_fixtures()
        db = module.FakeDB()

        async def _go():
            for outcome, reason in (
                ("dry_run", ""),
                ("executed", ""),
                ("denied_ceiling", "kill_switch_global"),
                ("executed", ""),
            ):
                await db.record_flow_execution("3001", {
                    "rule_id": "r1", "outcome": outcome,
                    "reason_code": reason, "action_kind": "grant_xp",
                    "trigger_type": "voice_join",
                })
            await db.record_flow_execution("3001", {
                "rule_id": "r2", "outcome": "executed",
                "reason_code": "", "action_kind": "send_message",
                "trigger_type": "voice_join",
            })
            await db.record_flow_execution("9999", {
                "rule_id": "r9", "outcome": "executed",
                "reason_code": "", "action_kind": "send_message",
            })

            recent = await db.get_recent_flow_executions("3001", 10)
            # Newest first, guild-scoped: r2 row leads, other guild out.
            self.assertEqual(len(recent), 5)
            self.assertEqual(recent[0]["rule_id"], "r2")
            self.assertEqual(recent[1]["outcome"], "executed")

            limited = await db.get_recent_flow_executions("3001", 2)
            self.assertEqual(len(limited), 2)
            clamped = await db.get_recent_flow_executions("3001", 999)
            self.assertEqual(len(clamped), 5)
            zero = await db.get_recent_flow_executions("3001", 0)
            self.assertEqual(len(zero), 5)

            filtered = await db.get_recent_flow_executions(
                "3001", 10, rule_id="r1")
            self.assertEqual(len(filtered), 4)
            self.assertTrue(all(r["rule_id"] == "r1" for r in filtered))

            grouped = await db.get_flow_rule_counters("3001")
            by_key = {
                (g["rule_id"], g["outcome"], g["reason_code"]): g["n"]
                for g in grouped
            }
            self.assertEqual(by_key[("r1", "executed", "")], 2)
            self.assertEqual(by_key[("r1", "dry_run", "")], 1)
            self.assertEqual(
                by_key[("r1", "denied_ceiling", "kill_switch_global")], 1)
            self.assertEqual(by_key[("r2", "executed", "")], 1)

            grouped_r1 = await db.get_flow_rule_counters(
                "3001", rule_id="r1")
            self.assertTrue(
                all(g["rule_id"] == "r1" for g in grouped_r1))

            # The grouped rows must derive the same counters the
            # production summarize step derives from SQL rows.
            from core.flows import summarize_execution_rows
            counters = summarize_execution_rows(grouped)
            self.assertEqual(counters["r1"]["fires"], 2)
            self.assertEqual(counters["r1"]["dry_runs"], 1)
            self.assertEqual(counters["r1"]["denials"], 1)
            self.assertEqual(
                counters["r1"]["denials_by_reason"],
                {"kill_switch_global": 1})

        run(_go())


if __name__ == "__main__":
    unittest.main()
