"""FLOW3-REDTEAM round 3: failing pins for CONFIRMED residuals at ab87ac8.

Method: sandbox-only probes against core.flows / Commands.flows /
web.api with the existing FakeDB/fake-Discord harnesses (imports from
test_flow_redteam + test_flows_api). Every test here FAILS today for
the stated reason; each names the fix that should turn it green.
Tests only — no product code in this card. Report:
flow3-redteam-report.md (scratch).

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
    def test_add_reaction_requires_live_owner_add_reactions(self):
        # Header contract (core/flows.py ACTION_TIERS comment): the
        # owner must hold add_reactions. Today only the bot is checked.
        denial = fc.ceiling_denial(
            {}, {"kind": "add_reaction", "emoji": "x"},
            ceiling_ctx(owner_permissions=set(), bot_permissions=_bot_perms()))
        self.assertIsNotNone(denial)

    def test_empty_snapshot_fails_closed_for_rewards_and_sends(self):
        # Empty/missing snapshot makes the subset check vacuous
        # (core/flows.py snapshot bound): an author who lost every
        # snapshotted role keeps minting XP/coins and sending.
        for action in ({"kind": "grant_xp", "amount": 10},
                       {"kind": "grant_coins", "amount": 10},
                       {"kind": "send_message", "channel_id": CHANNEL_ID,
                        "template": "hi"}):
            ctx = ceiling_ctx(owner_permissions=set(),
                              bot_permissions=_bot_perms(),
                              snapshot_owner_role_ids=set(),
                              owner_role_ids=set())
            self.assertIsNotNone(
                fc.ceiling_denial({}, action, ctx), action["kind"])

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
    def test_admin_literal_mention_markup_is_neutralised_on_render(self):
        rendered = fc.render_template("hi <@123> <@&456> <#789>", {})
        self.assertNotIn("<@", rendered)
        self.assertNotIn("<#", rendered)

    def test_literal_bidi_survives_neither_render_nor_nickname(self):
        self.assertNotIn("‪", fc.render_template("x‪y", {}))
        self.assertNotIn("‪",
                         fc.sanitise_nickname("bad‪ <@123>"))

    def test_dry_run_preview_send_is_mention_safe(self):
        # akis_test echoes rendered text (incl. {user} -> <@id> and any
        # surviving literal <@...>) via bare ctx.send: discord.py's
        # default AllowedMentions pings. Preview sends must carry the
        # same all-off mentions policy as live sends.
        sent = []

        def perms(**kw):
            flags = {k: False for k in (
                "administrator", "manage_guild", "manage_roles",
                "kick_members", "ban_members", "mention_everyone",
                "moderate_members", "send_messages", "view_channel",
                "manage_nicknames", "add_reactions")}
            flags.update(kw)
            return NS(**flags)

        role = NS(id=4003, name="Uye", position=1, permissions=perms())
        channel = NS(id=2002, name="duyurular")
        author = NS(id=1002, bot=False, display_name="Admin", roles=[],
                    top_role=NS(position=10),
                    guild_permissions=perms(manage_guild=True,
                                            moderate_members=True))
        guild = NS(
            id=3001, name="Srv", owner_id=9999, roles=[role],
            channels=[channel],
            members=[author, NS(id=1003, bot=False, display_name="Uye",
                                roles=[], top_role=NS(position=1))],
            me=NS(top_role=NS(position=20),
                  guild_permissions=perms(
                      manage_roles=True, send_messages=True,
                      view_channel=True, moderate_members=True,
                      manage_nicknames=True, add_reactions=True)))
        guild.get_role = lambda rid: role if str(rid) == "4003" else None
        guild.get_channel = lambda cid: channel if str(cid) == "2002" else None
        guild.get_member = lambda mid: next(
            (m for m in guild.members if str(m.id) == str(mid)), None)
        record = {
            "id": "r1", "name": "T1", "state": "draft", "version": "v1",
            "event_type": "voice_join", "conditions": [],
            "actions": [{"kind": "send_message",
                         "template": "hi {user} <@999888777666555444>"}],
            "created_by": "1002", "tier": "L0",
            "owner_role_ids_snapshot": [],
        }

        class DB:
            async def get_flow_rule_by_name(self, guild_id, name):
                return dict(record) if name == "T1" else None

            async def get_flow_rules(self, guild_id, states=None):
                return [dict(record)]

            async def record_flow_execution(self, guild_id, row):
                return None

            async def count_flow_dry_runs(self, guild_id, rule_id, version):
                return 0

            async def update_flow_rule(self, guild_id, rule_id, rec):
                return True

        db = DB()
        ctx = NS(guild=guild, author=author, bot=NS(db=db), channel=channel)

        async def _send(content=None, **kwargs):
            sent.append((content, kwargs))

        ctx.send = _send
        cog = Flows(NS(db=db))

        async def _go():
            await cog.akis_test.callback(cog, ctx, name="T1")

        with patch.dict(os.environ, {"FLOW_ENABLED": "1"}):
            run(_go())
        self.assertTrue(sent, "akiş test produced no preview send")
        for _content, kwargs in sent:
            mentions = kwargs.get("allowed_mentions")
            self.assertIsNotNone(
                mentions, "dry-run preview ctx.send lacks allowed_mentions")
            self.assertFalse(mentions.everyone)
            self.assertFalse(mentions.users)
            self.assertFalse(mentions.roles)


class TestApprovalHashForgery(unittest.TestCase):
    def test_can_enable_ignores_rule_dict_l0_bypass_flag(self):
        # The bypass must be an explicit, audited caller argument —
        # a flag inside the (tamperable) rule dict must not self-grant.
        rule = make_rule(
            state="testing", _l0_bypass=True,
            actions=[{"kind": "send_message", "channel_id": CHANNEL_ID,
                      "template": "hi"}])
        allowed, _reason = fc.can_enable(rule, dry_runs_for_version=0)
        self.assertFalse(allowed)

    def test_unknown_action_kind_never_tiers_as_l0(self):
        self.assertEqual(fc.rule_tier({"actions": [{"kind": "invoke_command_x"}]}),
                         "L3")
        allowed, _ = fc.can_enable(
            {"state": "testing", "actions": [{"kind": "invoke_command_x"}],
             "_l0_bypass": True},
            dry_runs_for_version=0)
        self.assertFalse(allowed)

    def test_l2_timeout_requires_second_admin_approver(self):
        # M-12: timeout/untimeout are L2, but can_enable has no
        # approver input at all — the author self-enables with one
        # dry-run. RES-1 §4.8 requires enabler != author, hash-bound.
        # M-12 landed in base 4855a30 as ``approval`` + ``enabler_id``
        # (hash-bound dict, see l2_approval_denial) rather than a bare
        # approver_id kwarg — the pin's intent is unchanged: the
        # author self-approving must still be denied.
        params = inspect.signature(fc.can_enable).parameters
        self.assertTrue(
            {"approval", "approved_by", "approver_id", "second_admin"}
            & set(params),
            "can_enable exposes no second-admin approval input (M-12)")
        rule = make_rule(state="testing",
                         actions=[{"kind": "timeout_member", "minutes": 10}])
        author_id = str(rule.get("created_by"))
        allowed, _ = fc.can_enable(
            rule, dry_runs_for_version=1, enabler_id=author_id,
            approval={"approver_id": author_id,
                      "rule_version": fc.rule_version(rule),
                      "rule_id": str(rule.get("id"))})
        self.assertFalse(allowed, "author may self-approve an L2 timeout rule")


class TestLoopBombsViaChainingHops(unittest.TestCase):
    def test_trace_less_hop_cannot_reenter_same_rule(self):
        # Phase-3 chaining threads visited across hops; a hop minted
        # without trace_id currently resets re-entry protection.
        rule = make_rule()
        hop1, visited = fc.dispatch_decisions(
            make_event(trace_id=""), [rule],
            ctx_for=lambda r, a, e: ceiling_ctx(),
            limiter=fc.FlowLimiter(), panic_locked=False)
        self.assertEqual(hop1[0]["outcome"], "executed")
        hop2, _ = fc.dispatch_decisions(
            make_event(trace_id=""), [rule],
            ctx_for=lambda r, a, e: ceiling_ctx(),
            limiter=fc.FlowLimiter(), panic_locked=False, visited=visited)
        self.assertEqual(hop2[0]["outcome"], "denied_loop")

    def test_negative_depth_is_denied_not_executed(self):
        decisions = decide(make_event(depth=-5), [make_rule()])
        self.assertEqual(decisions[0]["outcome"], "denied_depth")

    def test_per_trace_rule_budget_spans_hops(self):
        # P3 §5.4.3: MAX_RULES_PER_EVENT must cap firings PER TRACE.
        # Today the counter resets every dispatch, so chained hops
        # multiply 5 rules/hop unboundedly (fan-out bomb).
        rules1 = [make_rule(id=f"h1-{i}", name=f"H1 {i}") for i in range(5)]
        hop1, visited = fc.dispatch_decisions(
            make_event(trace_id="bomb"), rules1,
            ctx_for=lambda r, a, e: ceiling_ctx(),
            limiter=fc.FlowLimiter(), panic_locked=False)
        self.assertEqual(
            sum(1 for d in hop1 if d["outcome"] == "executed"), 5)
        rules2 = [make_rule(id=f"h2-{i}", name=f"H2 {i}") for i in range(5)]
        hop2, _ = fc.dispatch_decisions(
            make_event(trace_id="bomb", depth=1), rules2,
            ctx_for=lambda r, a, e: ceiling_ctx(),
            limiter=fc.FlowLimiter(), panic_locked=False, visited=visited)
        self.assertTrue(
            all(d["outcome"] != "executed" for d in hop2),
            f"hop 2 fired past the per-trace budget: {hop2}")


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


class TestExecutionBindingAndOrigin(unittest.TestCase):
    def test_second_action_rechecks_fresh_rule_not_event_cache(self):
        # _bind_executed_rule caches the fresh copy per event: a
        # cross-process (web) disable landing between action 1 and
        # action 2 of the same fire still executes action 2 today.
        rule = make_rule()
        db = FakeFlowDB([rule])
        cog = Flows(NS(db=db))
        guild = NS(id=int(GUILD_ID))
        action = rule["actions"][0]
        cache = {}

        async def _go():
            fresh, denial = await cog._bind_executed_rule(
                guild, rule, action, rule["id"], cache)
            self.assertIsNone(denial)
            db.rules[rule["id"]]["state"] = "disabled"  # web disable mid-fire
            return await cog._bind_executed_rule(
                guild, rule, action, rule["id"], cache)

        fresh, denial = run(_go())
        self.assertIsNone(fresh)
        self.assertEqual(denial[1], "rule_not_enabled")

    def test_voice_leave_emission_passes_bot_initiated(self):
        # Voice sites emit voice_leave with bot_initiated omitted, so
        # a bot-caused disconnect (mod kick from voice) fires
        # timeout-on-leave rules. Emission must resolve/pass it (E6).
        path = os.path.join(PROJECT_ROOT, "Events", "voice.py")
        with open(path, encoding="utf-8") as fh:
            source = fh.read()
        self.assertIn("bot_initiated=", source)


class TestGraphApiValidationBypass(unittest.TestCase):
    """Web-API variants via the test_flows_api ASGI harness."""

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
