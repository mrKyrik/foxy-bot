"""FLOW3-REDTEAM round 3: failing pins for CONFIRMED residuals at ab87ac8.

Method: sandbox-only probes against core.flows / Commands.flows /
web.api with the existing FakeDB/fake-Discord harnesses (imports from
test_flow_redteam + test_flows_api). LOW subset (RT3-09..RT3-16) copied for the flow4-sec-low fix branch;
MED pins from the original file are owned by other agents and omitted.
Report: flow3-redteam-report.md (scratch).

Probed-and-clean (NOT pinned, pinned by existing suites): template
value escaping ([ ]( ) # in user names), mass-mention breaking of
values, double-render, per-effect send cap, actor_id=None interval,
limiter spend-before-denial, _seed_guard_state ordering, static
grant_xp->level_up cycle (prod map), graph dup/dangling/self-loop/
caps/cross-guild, Phase-3 invoke_command/content_*/message_created
are rejected fail-closed (validate_rule bad_*), H-1 guard persistence
helpers exist, H-2 web enable ceiling/manager/snapshot gates exist.
"""
import inspect
import os
import sys
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from core import flows as fc  # noqa: E402
from test_flow_redteam import (  # noqa: E402
    ACTOR_ID, CHANNEL_ID, GUILD_ID, OWNER_ID, ROLE_ID,
    FakeFlowDB, ceiling_ctx, decide, make_event, make_rule, run,
)
from Commands.flows import Flows  # noqa: E402


def _bot_perms(*extra):
    return {"manage_roles", "moderate_members", "send_messages",
        "view_channel", "add_reactions", "manage_nicknames", *extra}


class TestCeilingBypassVariants(unittest.TestCase):
    def test_ceiling_denies_send_to_missing_channel(self):
        # The web/bot enable loops call ONLY ceiling_denial; it must
        # refuse a dangling send target or enable stores a dead rule
        # whose dry-run already said denied_target.
        denial = fc.ceiling_denial(
            {}, {"kind": "send_message", "channel_id": CHANNEL_ID,
                 "template": "hi"},
            ceiling_ctx(bot_permissions=_bot_perms(),
                        target_channel_missing=True))
        self.assertIsNotNone(denial)

    def test_add_reaction_target_denial_covers_missing_channel(self):
        self.assertEqual(
            fc.target_denial({"kind": "add_reaction"},
                             {"target_channel_missing": True}),
            "target_channel_missing")
        rule = make_rule(actions=[{"kind": "add_reaction", "emoji": "🔥"}],
                         conditions=[])
        decisions = decide(
            make_event(message_id="123456789"), [rule],
            ctx_for=lambda r, a, e: ceiling_ctx(
                target_channel_missing=True, bot_permissions=_bot_perms()))
        self.assertEqual(decisions[0]["outcome"], "denied_target")


class TestTemplateAndContentInjection(unittest.TestCase):
    def test_literal_bidi_survives_neither_render_nor_nickname(self):
        self.assertNotIn("‪", fc.render_template("x‪y", {}))
        self.assertNotIn("‪",
                         fc.sanitise_nickname("bad‪ <@123>"))


class TestLoopBombsViaChainingHops(unittest.TestCase):
    def test_negative_depth_is_denied_not_executed(self):
        decisions = decide(make_event(depth=-5), [make_rule()])
        self.assertEqual(decisions[0]["outcome"], "denied_depth")


class TestCooldownBreakerEvasion(unittest.TestCase):
    def test_breaker_restore_drops_future_stamps(self):
        # A restored snapshot with stamps in the future (clock skew /
        # tampered row) currently trips the breaker on the next single
        # denial and persists forever — restore must clamp to now.
        tracker = fc.BreakerTracker(clock=lambda: 1000.0)
        tracker.restore(
            "r1", {"denial_stamps": [1000.0 + 10**6] * 49,
                   "error_streak": 0, "target_streak": 0}, now=1000.0)
        snap = tracker.snapshot("r1", now=1000.0)
        self.assertEqual(snap["denial_stamps"], [])
        self.assertFalse(tracker.record_denial("r1", now=1000.0))

    def test_seed_actor_stamp_rejects_future_stamp(self):
        limiter = fc.FlowLimiter(clock=lambda: 1000.0)
        limiter.seed_actor_stamp("g", "r", "a", 1000.0 + 10**6)
        stamp = limiter.actor_stamp("g", "r", "a")
        self.assertIsNotNone(stamp)
        self.assertLessEqual(stamp, 1000.0)


class TestDryRunAndValidationSeams(unittest.TestCase):
    def test_dry_run_decision_never_requests_suspension(self):
        decisions = decide(
            make_event(), [make_rule()], dry_run=True,
            ctx_for=lambda r, a, e: ceiling_ctx(owner_permissions=set()))
        for d in decisions:
            self.assertFalse(d["suspend_rule"], d)

    def test_validate_rule_rejects_non_ascii_snowflake(self):
        # str.isdigit() accepts Arabic-Indic digits; stored verbatim
        # they become dead/tamper rules (render path rejects them).
        ok, reason, _ = fc.validate_rule({
            "event_type": "level_up",
            "conditions": [{"kind": "actor_has_role",
                            "role_id": "٥٥٥٥٥٥٥٥٥٥٥٥٥٥٥٥٥"}],
            "actions": [{"kind": "send_message", "channel_id": CHANNEL_ID,
                         "template": "hi"}]})
        self.assertFalse(ok, reason)

    def test_tampered_empty_condition_ids_never_match(self):
        self.assertFalse(fc.condition_matches(
            {"kind": "channel_is", "channel_id": ""}, {}))
        self.assertFalse(fc.condition_matches(
            {"kind": "actor_lacks_role"}, {"actor_role_ids": set()}))


class TestGraphApiValidationBypass(unittest.TestCase):
    def _harness(self):
        import httpx
        from unittest.mock import patch as mpatch
        import test_flows_api as api_suite
        from web.api import main as api_main

        api_main.ip_request_counts.clear()
        shared = api_suite._FakeSharedDb()
        panel = api_suite._PanelFake(user_roles=[api_suite.SNAPSHOT_ROLE_ID])

        async def _fake_conn(*a, **kw):
            return api_suite._FakeDbCtx(panel)

        async def _noop_pool():
            return None

        def _facts(guild_id, owner_id, actor_id=None):
            return api_suite._make_ceiling_facts(owner_id, actor_id=actor_id)

        patchers = [
            mpatch.object(api_main, "shared_db", shared),
            mpatch.object(api_main, "get_db_connection", _fake_conn),
            mpatch.object(api_main, "_ensure_shared_db_pool", _noop_pool),
            mpatch.object(api_main, "_flow_ceiling_facts", _facts),
        ]
        for p in patchers:
            p.start()
        env_patcher = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        env_patcher.start()
        self.addCleanup(env_patcher.stop)
        self.addCleanup(lambda: [p.stop() for p in reversed(patchers)])
        client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api_main.app),
            base_url="http://test")
        self.addCleanup(lambda: run(client.aclose()))
        return api_suite, api_main, shared, client

    def test_api_rejects_non_ascii_snowflake(self):
        import asyncio
        api_suite, _api_main, _shared, client = self._harness()

        async def _go():
            body = dict(api_suite.VALID_L1_BODY)
            body["conditions"] = [{"kind": "actor_has_role",
                                   "role_id": "٥٥٥٥٥٥٥٥٥٥٥٥٥٥٥٥٥"}]
            return await client.post(
                f"/api/flows/{api_suite.GUILD_ID}", json=body,
                headers=api_suite._owner_headers())

        resp = run(_go())
        self.assertEqual(resp.status_code, 400, resp.text)

    def test_api_enable_refuses_send_to_missing_channel(self):
        api_suite, _api_main, shared, client = self._harness()
        record = api_suite._seeded_rule(
            state="testing",
            body={"name": "Dead send", "event_type": "level_up",
                  "conditions": [{"kind": "level_at_least", "level": 15}],
                  "actions": [{"kind": "send_message",
                               "channel_id": "999999999999999999",
                               "template": "hi"}]})
        shared.rules.setdefault(api_suite.GUILD_ID, {})[record["id"]] = record

        async def _go():
            return await client.post(
                f"/api/flows/{api_suite.GUILD_ID}/{record['id']}/enable",
                json={"l0_bypass": True}, headers=api_suite._owner_headers())

        resp = run(_go())
        stored = shared.rules[api_suite.GUILD_ID][record["id"]]
        self.assertNotEqual(resp.status_code, 200, resp.text)
        self.assertNotEqual(stored.get("state"), "enabled")

    def test_api_l0_bypass_audit_failure_does_not_leave_rule_enabled(self):
        api_suite, _api_main, shared, client = self._harness()
        record = api_suite._seeded_rule(
            state="testing", body=api_suite.VALID_L0_BODY)
        shared.rules.setdefault(api_suite.GUILD_ID, {})[record["id"]] = record
        original = shared.record_flow_execution

        async def _failing(guild_id, row):
            if row.get("reason_code") == "enabled_l0_bypass":
                raise RuntimeError("audit write failed")
            return await original(guild_id, row)

        shared.record_flow_execution = _failing

        async def _go():
            return await client.post(
                f"/api/flows/{api_suite.GUILD_ID}/{record['id']}/enable",
                json={"l0_bypass": True}, headers=api_suite._owner_headers())

        resp = run(_go())
        stored = shared.rules[api_suite.GUILD_ID][record["id"]]
        self.assertNotEqual(
            stored.get("state"), "enabled",
            f"L0 bypass enabled unaudited (resp={resp.status_code})")


if __name__ == "__main__":
    unittest.main()
