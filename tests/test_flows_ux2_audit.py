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


class TestFakeDBRewardLedger(unittest.TestCase):
    def test_claim_sum_exists_and_created_at_stamp(self):
        module = load_emu_fixtures()
        db = module.FakeDB()

        async def _go():
            row = {
                "ledger_id": "l1", "rule_id": "r1", "trace_id": "t1",
                "reward_kind": "grant_xp", "target_member_id": "1002",
                "amount_value": 25,
            }
            self.assertTrue(await db.claim_flow_reward("3001", dict(row)))
            # Same trace claim is refused (idempotent single payment).
            self.assertFalse(await db.claim_flow_reward("3001", dict(row)))
            self.assertTrue(await db.flow_reward_exists(
                "3001", "r1", "t1", "grant_xp", "1002"))
            self.assertFalse(await db.flow_reward_exists(
                "3001", "r1", "", "grant_xp", "1002"))
            self.assertEqual(
                await db.sum_flow_rewards("3001", "grant_xp", "1002", 1), 25)
            self.assertEqual(
                await db.sum_flow_rewards("3001", "grant_xp", None, 1), 25)
            self.assertEqual(
                await db.sum_flow_rewards("3001", "grant_xp", "9999", 1), 0)
            self.assertEqual(
                await db.sum_flow_rewards("9999", "grant_xp", None, 1), 0)

            await db.record_flow_execution("3001", {
                "rule_id": "r1", "outcome": "executed",
                "reason_code": "", "action_kind": "grant_xp"})
            recent = await db.get_recent_flow_executions("3001", 1)
            # Audit rows carry a created_at stamp like the real table,
            # so istatistik last-fire renders a time, not "never".
            self.assertTrue(recent[0].get("created_at"))

        run(_go())
        db.reset()
        self.assertEqual(db.flow_reward_ledger, [])


class TestTimeoutEnableShapeCeiling(unittest.TestCase):
    """The cog's enable-time context (member=None) must not deny a
    timeout rule forever: no concrete target exists yet, so the
    hierarchy layer is skipped (re-checked at every live fire)."""

    def _ctx(self, **overrides):
        from core.flows import ceiling_denial  # noqa: F401  (shape ref)
        ctx = {
            "owner_is_member": True,
            "owner_is_guild_owner": True,
            "panic_locked": False,
            "snapshot_owner_role_ids": set(),
            "owner_role_ids": set(),
            "bot_permissions": {"moderate_members"},
            "owner_permissions": set(),
            "owner_top_position": 50,
            "bot_top_position": 0,
            "target_is_bot_owner": False,
            "target_member_present": False,
            "target_member_top_position": None,
        }
        ctx.update(overrides)
        return ctx

    def test_enable_shape_timeout_passes(self):
        from core.flows import ceiling_denial
        rule = {"created_by": "1001"}
        action = {"kind": "timeout_member", "minutes": 5}
        self.assertIsNone(ceiling_denial(rule, action, self._ctx()))

    def test_live_shape_timeout_still_fails_closed(self):
        from core.flows import ceiling_denial
        rule = {"created_by": "1001"}
        action = {"kind": "timeout_member", "minutes": 5}
        # Concrete target present but its position is unknown: still
        # ceiling_bot_lost (the enable-shape skip must not leak live).
        ctx = self._ctx(target_member_present=True,
                        target_top_position=1, bot_top_position=10)
        self.assertEqual(
            ceiling_denial(rule, action, ctx), "ceiling_bot_lost")


if __name__ == "__main__":
    unittest.main()
