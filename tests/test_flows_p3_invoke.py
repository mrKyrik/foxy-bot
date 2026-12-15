"""FLOW-P3 slice 3C pin tests: bounded invoke_command (leaf adapters).

Scope (design FLOW-PHASE3-DESIGN §3, minimal v1): structured argv
validation (injection / string interpolation rejected), a registry
with one read-only adapter (``rep_count``; the mutating slowmode
leaf joined in FLOW11 — see test_flows_p3_slowmode_invoke.py),
four-gate fire-time evaluation (code+guild allowlist, owner-as-invoker
fail-closed, snapshot ceiling, bot permission, panic flag), owner-
scoped per-(guild, owner) cooldown, depth accounting, invoke audit
reasons, L2 tier, and the per-feature kill-switch defaulting OFF.

Sandbox rule: pure unit tests with fakes only.
"""
import asyncio
import importlib.util
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import Flows, parse_add_rest  # noqa: E402
import core.checks as checks  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
OTHER_OWNER_ID = "900000000000000004"
TARGET_ID = "900000000000000005"
ROLE_ID = "900000000000000010"
CHANNEL_ID = "900000000000000020"


def run(coro):
    return asyncio.run(coro)


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
        "manage_channels": False, "manage_nicknames": False, "add_reactions": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def invoke_action(**overrides):
    action = {
        "kind": "invoke_command", "flow_command_key": "rep_count",
        "flow_args": {"target_member_ref": "actor", "target_channel_ref": "event"},
    }
    action.update(overrides)
    return action


def ceiling_ctx(**overrides):
    ctx = {
        "owner_is_member": True,
        "owner_is_guild_owner": False,
        "owner_top_position": 10,
        "owner_role_ids": {ROLE_ID},
        "snapshot_owner_role_ids": {ROLE_ID},
        "owner_permissions": {"manage_roles"},
        "bot_top_position": 20,
        "bot_permissions": {"send_messages", "view_channel"},
        "target_is_guild_owner": False,
        "panic_locked": False,
        # 3C prefetched gate facts.
        "invoke_guild_granted": True,
        "invoke_owner_gate": True,
        "invoke_target_missing": False,
        "invoke_channel_missing": False,
    }
    ctx.update(overrides)
    return ctx


def make_event(**overrides):
    event = {
        "type": "level_up", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(),
        "channel_id": CHANNEL_ID, "level": 15, "old_level": 14,
        "trace_id": "trace-1", "depth": 0, "origin": "user",
        "values": {"user_id": ACTOR_ID, "level": 15},
    }
    event.update(overrides)
    return event


def make_rule(**overrides):
    rule = {
        "id": "rule-1", "name": "Rep count on level", "event_type": "level_up",
        "conditions": [], "actions": [invoke_action()],
        "state": "enabled", "created_by": OWNER_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
        "guild_id": GUILD_ID,
    }
    rule.update(overrides)
    return rule


def decide(event, rules, ctx=None, **kwargs):
    kwargs.setdefault("ctx_for", lambda rule, action, ev: dict(ctx or ceiling_ctx()))
    kwargs.setdefault("limiter", fc.FlowLimiter())
    kwargs.setdefault("panic_locked", False)
    kwargs.setdefault("invoke_feature_off", False)
    decisions, _ = fc.dispatch_decisions(event, rules, **kwargs)
    return decisions


# ---------------------------------------------------------------------------
# Registry shape + tier
# ---------------------------------------------------------------------------

class TestRegistryShape(unittest.TestCase):
    def test_read_only_adapter_plus_slowmode_leaf(self):
        # FLOW11: the second leaf (slowmode, the only mutating
        # adapter) joined rep_count; see
        # tests/test_flows_p3_slowmode_invoke.py for its pins.
        self.assertEqual(set(fc.INVOKE_REGISTRY), {"rep_count", "slowmode"})
        entry = fc.INVOKE_REGISTRY["rep_count"]
        self.assertFalse(entry["mutating"])
        self.assertEqual(entry["actor_binding"], "subject_read_only")
        self.assertEqual(entry["emitted_events"], ())
        self.assertEqual(entry["cooldown_seconds"], 5)

    def test_slowmode_is_registered_with_bounded_seconds(self):
        self.assertIn("slowmode", fc.INVOKE_REGISTRY)
        ok, reason, norm = fc.validate_rule({
            "event_type": "member_join",
            "actions": [{"kind": "invoke_command", "flow_command_key": "slowmode",
                         "flow_args": {"seconds": 30}}],
        })
        self.assertTrue(ok, reason)
        self.assertEqual(norm["actions"][0]["flow_args"]["seconds"], 30)

    def test_invoke_is_l2_and_dry_run_required(self):
        self.assertEqual(fc.ACTION_TIERS["invoke_command"], "L2")
        self.assertEqual(fc.rule_tier(make_rule()), "L2")
        self.assertEqual(
            fc.can_enable(make_rule(state="testing"), dry_runs_for_version=0),
            (False, "dry_run_required"))
        # M-12 (in base 4855a30): L2 invoke also needs a second-admin
        # approval bound to the rule hash; dry-run alone no longer opens it.
        self.assertEqual(
            fc.can_enable(make_rule(state="testing"), dry_runs_for_version=1),
            (False, "l2_approval_required"))
        rule = make_rule(state="testing")
        approval = {"approver_id": "900000000000000099",
                    "author_id": str(rule.get("created_by")),
                    "rule_version": fc.rule_version(rule),
                    "rule_id": str(rule.get("id"))}
        self.assertTrue(fc.can_enable(
            rule, dry_runs_for_version=1,
            enabler_id="900000000000000099", approval=approval)[0])

    def test_invoke_declares_no_emitted_events(self):
        self.assertEqual(fc.ACTION_EMITTED_EVENTS["invoke_command"], ())
        self.assertIsNone(fc.find_cycle([make_rule()]))


# ---------------------------------------------------------------------------
# Structured argv validation (injection surface)
# ---------------------------------------------------------------------------

class TestArgvValidation(unittest.TestCase):
    def test_valid_defaults_and_snowflakes(self):
        args, reason = fc.validate_invoke_args("rep_count", {})
        self.assertEqual((args, reason), (
            {"target_member_ref": "actor", "target_channel_ref": "event"}, "ok"))
        args, reason = fc.validate_invoke_args("rep_count", {
            "target_member_ref": TARGET_ID, "target_channel_ref": CHANNEL_ID})
        self.assertEqual(reason, "ok")
        self.assertEqual(args["target_member_ref"], TARGET_ID)

    def test_unregistered_key(self):
        for key in ("say", "timeout_member", "rep count", "", None, 42, ["rep_count"]):
            args, reason = fc.validate_invoke_args(key, {})
            self.assertIsNone(args, key)
            self.assertEqual(reason, "invoke_not_allowlisted", key)

    def test_injection_and_interpolation_rejected(self):
        hostile = [
            "{user}", "{user.id}", "actor {user}", "<@900000000000000003>",
            "<#900000000000000020>", "@everyone", "actor;rm", "a|b", "a b",
            "900000000000000003\n", " 900000000000000003", "90000 0003",
            "`rep count`", "'actor'", '"actor"', "$(reboot)", "actor&x=1",
            "..%2fetc", "１２３４５６７８",  # non-ASCII digits
            "1234",  # too short for a snowflake, not the enum
            "actorx", "event",  # wrong enum for member ref
            "", " ", True, 900000000000000003, None, ["actor"], {"$ref": "actor"},
        ]
        for value in hostile:
            args, reason = fc.validate_invoke_args(
                "rep_count", {"target_member_ref": value})
            self.assertIsNone(args, repr(value))
            self.assertEqual(reason, "invoke_bad_args", repr(value))
        for value in ("actor", "{channel}", "<#1>", "900000000000000020;x"):
            args, reason = fc.validate_invoke_args(
                "rep_count", {"target_channel_ref": value})
            self.assertIsNone(args, repr(value))
            self.assertEqual(reason, "invoke_bad_args", repr(value))

    def test_unknown_arg_keys_rejected(self):
        for flow_args in ({"seconds": 30}, {"target_member_ref": "actor", "text": "hi"},
                          {"command": "rep count"}, "rep_count actor"):
            args, reason = fc.validate_invoke_args("rep_count", flow_args)
            self.assertIsNone(args, repr(flow_args))
            self.assertEqual(reason, "invoke_bad_args", repr(flow_args))

    def test_save_time_validation(self):
        ok, reason, norm = fc.validate_rule({
            "event_type": "level_up", "actions": [invoke_action()]})
        self.assertTrue(ok, reason)
        self.assertEqual(norm["actions"][0]["flow_args"]["target_member_ref"], "actor")
        ok, reason, _ = fc.validate_rule({
            "event_type": "level_up",
            "actions": [invoke_action(flow_args={"target_member_ref": "{user}"})]})
        self.assertFalse(ok)
        self.assertEqual(reason, "invoke_bad_args")

    def test_fire_time_revalidation_of_tampered_row(self):
        rule = make_rule(actions=[invoke_action(
            flow_args={"target_member_ref": "<@900000000000000003>",
                       "target_channel_ref": "event"})])
        decisions = decide(make_event(), [rule])
        self.assertEqual(decisions[0]["outcome"], "denied_target")
        self.assertEqual(decisions[0]["reason"], "invoke_bad_args")


# ---------------------------------------------------------------------------
# Four-gate fire-time evaluation (core)
# ---------------------------------------------------------------------------

class TestFourGates(unittest.TestCase):
    def _ceiling(self, action=None, **ctx_over):
        return fc.ceiling_denial(
            make_rule(), action or invoke_action(), ceiling_ctx(**ctx_over))

    def test_all_gates_pass(self):
        self.assertIsNone(self._ceiling())

    def test_unregistered_denied(self):
        denial = self._ceiling(invoke_action(flow_command_key="userinfo"))
        self.assertEqual(denial, "invoke_not_allowlisted")
        decisions = decide(make_event(), [make_rule(
            actions=[invoke_action(flow_command_key="userinfo")])])
        self.assertEqual(decisions[0]["outcome"], "denied_target")

    def test_guild_grant_missing_denies(self):
        self.assertEqual(
            self._ceiling(invoke_guild_granted=False), "invoke_guild_denied")
        self.assertEqual(
            self._ceiling(invoke_guild_granted=None), "invoke_guild_denied")

    def test_owner_gate_fail_closed(self):
        for gate in (False, None):
            self.assertEqual(
                self._ceiling(invoke_owner_gate=gate), "invoke_owner_lost", gate)
        ctx = ceiling_ctx()
        del ctx["invoke_owner_gate"]
        self.assertEqual(
            fc.ceiling_denial(make_rule(), invoke_action(), ctx), "invoke_owner_lost")

    def test_owner_demotion_snapshot_lost_suspends(self):
        self.assertEqual(
            self._ceiling(owner_role_ids=set()), "invoke_owner_lost")
        self.assertEqual(
            self._ceiling(owner_is_member=False), "invoke_owner_lost")
        decisions = decide(make_event(), [make_rule()],
                           ctx=ceiling_ctx(owner_role_ids=set()))
        self.assertEqual(decisions[0]["outcome"], "denied_ceiling")
        self.assertEqual(decisions[0]["reason"], "invoke_owner_lost")
        self.assertTrue(decisions[0]["suspend_rule"])

    def test_bot_permission_lost(self):
        self.assertEqual(
            self._ceiling(bot_permissions={"send_messages"}), "invoke_bot_lost")
        self.assertEqual(self._ceiling(bot_permissions=set()), "invoke_bot_lost")

    def test_panic_gate_per_entry_flag(self):
        # Read-only v1 entry: panic does not block (design §3.4.3).
        self.assertIsNone(self._ceiling(panic_locked=True))
        self.assertIsNone(self._ceiling(panic_locked=None))
        # A panic_blocked (future mutating) entry fails closed.
        entry = dict(fc.INVOKE_REGISTRY["rep_count"], panic_blocked=True)
        with patch.dict(fc.INVOKE_REGISTRY, {"rep_count": entry}):
            self.assertEqual(
                self._ceiling(panic_locked=True), "invoke_panic_locked")
            self.assertEqual(
                self._ceiling(panic_locked=None), "invoke_panic_locked")
            self.assertIsNone(self._ceiling(panic_locked=False))

    def test_dangling_invoke_targets(self):
        self.assertEqual(
            fc.target_denial(invoke_action(), ceiling_ctx(invoke_target_missing=True)),
            "member_not_in_guild")
        self.assertEqual(
            fc.target_denial(invoke_action(), ceiling_ctx(invoke_channel_missing=True)),
            "target_channel_missing")


# ---------------------------------------------------------------------------
# Cooldown (owner-scoped) + depth + kill-switch (core dispatcher)
# ---------------------------------------------------------------------------

class TestCooldownDepthKillSwitch(unittest.TestCase):
    def test_cooldown_enforced_same_owner(self):
        now = [1000.0]
        limiter = fc.FlowLimiter(clock=lambda: now[0])
        first = decide(make_event(trace_id="t1"), [make_rule()], limiter=limiter)
        self.assertEqual(first[0]["outcome"], "executed")
        second = decide(make_event(trace_id="t2"), [make_rule()], limiter=limiter)
        self.assertEqual(second[0]["outcome"], "denied_rate")
        self.assertEqual(second[0]["reason"], "invoke_cooldown")
        now[0] += fc.INVOKE_REGISTRY["rep_count"]["cooldown_seconds"]
        third = decide(make_event(trace_id="t3"), [make_rule()], limiter=limiter)
        self.assertEqual(third[0]["outcome"], "executed")

    def test_cooldown_is_owner_scoped_not_actor_or_rule(self):
        limiter = fc.FlowLimiter(clock=lambda: 1000.0)
        first = decide(make_event(trace_id="t1"), [make_rule()], limiter=limiter)
        self.assertEqual(first[0]["outcome"], "executed")
        # Different rule, same owner: still bound (churn cannot refund).
        churned = make_rule(id="rule-2")
        denied = decide(make_event(trace_id="t2"), [churned], limiter=limiter)
        self.assertEqual(denied[0]["reason"], "invoke_cooldown")
        # Different owner, same actor/guild: independent bucket.
        other = make_rule(id="rule-3", created_by=OTHER_OWNER_ID,
                          owner_role_ids_snapshot=[])
        ctx = ceiling_ctx(owner_role_ids=set(), snapshot_owner_role_ids=set())
        allowed = decide(make_event(trace_id="t3"), [other], ctx=ctx, limiter=limiter)
        self.assertEqual(allowed[0]["outcome"], "executed")

    def test_dry_run_peeks_without_spending(self):
        limiter = fc.FlowLimiter(clock=lambda: 1000.0)
        dry = decide(make_event(trace_id="t1"), [make_rule()],
                     limiter=limiter, dry_run=True)
        self.assertEqual(dry[0]["outcome"], "dry_run")
        live = decide(make_event(trace_id="t2"), [make_rule()], limiter=limiter)
        self.assertEqual(live[0]["outcome"], "executed")

    def test_depth_accounting(self):
        at_cap = decide(make_event(depth=fc.DEPTH_CAP), [make_rule()])
        self.assertEqual(at_cap[0]["outcome"], "executed")
        over = decide(make_event(depth=fc.DEPTH_CAP + 1), [make_rule()])
        self.assertEqual(over[0]["outcome"], "denied_depth")
        self.assertEqual(over[0]["reason"], "depth_exceeded")

    def test_kill_switch_default_off(self):
        self.assertTrue(fc.invoke_kill_switch_active({}))
        self.assertTrue(fc.invoke_kill_switch_active({"FLOW_INVOKE_ENABLED": "0"}))
        self.assertFalse(fc.invoke_kill_switch_active({"FLOW_INVOKE_ENABLED": "1"}))
        self.assertFalse(fc.invoke_kill_switch_active({"FLOW_INVOKE_ENABLED": "true"}))

    def test_kill_switch_off_denies_fire(self):
        decisions = decide(make_event(), [make_rule()], invoke_feature_off=True)
        self.assertEqual(decisions[0]["outcome"], "denied_ceiling")
        self.assertEqual(decisions[0]["reason"], "invoke_feature_off")
        # Other kinds are unaffected by the invoke switch.
        other = make_rule(actions=[{"kind": "send_message", "template": "hi"}])
        sent = decide(make_event(), [other], invoke_feature_off=True,
                      ctx=ceiling_ctx(bot_permissions={"send_messages", "view_channel"}))
        self.assertEqual(sent[0]["outcome"], "executed")


# ---------------------------------------------------------------------------
# Principal-facts entry point (core.checks)
# ---------------------------------------------------------------------------

class FakePermDB:
    def __init__(self, row=None, error=False):
        self.row = row
        self.error = error
        self.calls = []

    async def fetchone(self, sql, *params):
        self.calls.append((sql, params))
        if self.error:
            raise RuntimeError("db down")
        return self.row


class TestPrincipalGate(unittest.TestCase):
    def _eval(self, db, **over):
        kwargs = {
            "user_id": int(OWNER_ID), "guild_id": int(GUILD_ID),
            "guild_owner_id": int(ACTOR_ID), "is_administrator": False,
            "user_role_ids": [ROLE_ID], "cmd_name": "rep",
            "default_access": "public",
        }
        kwargs.update(over)
        return run(checks.evaluate_kumiho_permissions_for_principal(db, **kwargs))

    def test_public_no_row_passes(self):
        self.assertTrue(self._eval(FakePermDB(None)))

    def test_disabled_row_denies(self):
        with self.assertRaises(checks.CommandDisabled):
            self._eval(FakePermDB((0, None)))

    def test_role_list_must_be_held(self):
        with self.assertRaises(checks.CommandNotAllowed):
            self._eval(FakePermDB((1, '["900000000000000099"]')))
        self.assertTrue(self._eval(FakePermDB((1, f'["{ROLE_ID}"]'))))

    def test_db_error_fails_closed(self):
        with self.assertRaises(checks.CommandNotAllowed):
            self._eval(FakePermDB(error=True))

    def test_owner_default_and_admin(self):
        with self.assertRaises(checks.CommandNotAllowed):
            self._eval(FakePermDB(None), default_access="owner")
        self.assertTrue(self._eval(FakePermDB(None), default_access="owner",
                                   is_administrator=True))

    def test_guild_owner_bypass_even_when_disabled(self):
        self.assertTrue(self._eval(
            FakePermDB((0, None)), guild_owner_id=int(OWNER_ID)))

    def test_wrapper_equivalence_disabled(self):
        db = FakePermDB((0, None))
        author = SimpleNamespace(
            id=int(OWNER_ID), roles=[SimpleNamespace(id=int(ROLE_ID))],
            guild_permissions=perms())
        guild = SimpleNamespace(id=int(GUILD_ID), owner_id=int(ACTOR_ID))
        ctx = SimpleNamespace(author=author, guild=guild, bot=SimpleNamespace(db=db))
        with self.assertRaises(checks.CommandDisabled):
            run(checks.evaluate_kumiho_permissions(ctx, "rep", "public"))
        db.row = None
        self.assertTrue(run(checks.evaluate_kumiho_permissions(ctx, "rep", "public")))


# ---------------------------------------------------------------------------
# Cog end-to-end: execution, audit row, owner demotion, kill-switch
# ---------------------------------------------------------------------------

class FakeFlowDB:
    def __init__(self, rules=(), *, granted=(), perm_row=None):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.audit = []
        self.granted = set(granted)
        self.perm_row = perm_row
        self.rep_totals = {}

    async def get_flow_rules(self, guild_id, states=None):
        rows = list(self.rules.values())
        if states:
            rows = [r for r in rows if r["state"] in states]
        return [dict(r) for r in rows]

    async def get_flow_rule(self, guild_id, rule_id):
        row = self.rules.get(str(rule_id))
        return dict(row) if row else None

    async def record_flow_execution(self, guild_id, row):
        self.audit.append(dict(row))

    async def count_flow_executions_today(self, guild_id):
        return 0

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return sum(1 for a in self.audit
                   if a.get("outcome") == "dry_run" and a.get("rule_id") == rule_id)

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules[str(rule_id)] = dict(record)

    async def flow_command_granted(self, guild_id, flow_command_key):
        return (str(guild_id), str(flow_command_key)) in self.granted

    async def fetchone(self, sql, *params):
        return self.perm_row

    async def get_rep_total(self, guild_id, user_id):
        return self.rep_totals.get(str(user_id), 7)

    async def get_rep_rewards(self, guild_id):
        return []


class FakeChannel:
    def __init__(self, channel_id=CHANNEL_ID, *, can_send=True):
        self.id = int(channel_id)
        self.name = "general"
        self.send = AsyncMock()
        self._can_send = can_send

    def permissions_for(self, member):
        if self._can_send:
            return perms(send_messages=True, view_channel=True)
        return perms(send_messages=False, view_channel=True)


class FakeGuild:
    def __init__(self, *, owner_roles=None, bot_can_send=True):
        self.id = int(GUILD_ID)
        self.name = "Server"
        self.owner_id = int(ACTOR_ID)  # rule owner is NOT the guild owner
        self._role = SimpleNamespace(id=int(ROLE_ID), position=5, permissions=perms())
        self._channel = FakeChannel(can_send=bot_can_send)
        self._owner = SimpleNamespace(
            id=int(OWNER_ID), display_name="Owner", bot=False,
            top_role=SimpleNamespace(position=10),
            roles=[self._role] if owner_roles is None else owner_roles,
            guild_permissions=perms(manage_guild=True),
        )
        self.me = SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(send_messages=True, view_channel=True))
        self._actor = SimpleNamespace(
            id=int(ACTOR_ID), bot=False, display_name="Actor", roles=[],
            top_role=SimpleNamespace(position=1))

    def get_member(self, member_id):
        return {OWNER_ID: self._owner, ACTOR_ID: self._actor}.get(str(member_id))

    def get_role(self, role_id):
        return self._role if str(role_id) == ROLE_ID else None

    def get_channel(self, channel_id):
        return self._channel if str(channel_id) == CHANNEL_ID else None


def fake_actor():
    return SimpleNamespace(
        id=int(ACTOR_ID), bot=False, display_name="Actor", roles=[],
        top_role=SimpleNamespace(position=3))


class TestCogInvoke(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {
            "FLOW_ENABLED": "1", "FLOW_INVOKE_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def _handle(self, cog, event, guild, actor, channel=None, *, dry_run=False, rules=None):
        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                return await cog.handle_event(
                    event, guild, actor, channel, dry_run=dry_run, rules=rules)
        return run(_run())

    def _cog(self, db):
        return Flows(SimpleNamespace(db=db))

    def _granted_db(self, rule, **kw):
        kw.setdefault("granted", [(GUILD_ID, "rep_count")])
        return FakeFlowDB([rule], **kw)

    def test_executed_sends_and_audits(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule()
        db = self._granted_db(rule)
        cog = self._cog(db)
        decisions = self._handle(cog, make_event(), guild, actor, guild._channel,
                                 rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        guild._channel.send.assert_awaited_once()
        kwargs = guild._channel.send.await_args.kwargs
        self.assertFalse(kwargs["allowed_mentions"].everyone)
        self.assertIsNotNone(kwargs.get("embed"))
        self.assertEqual(len(db.audit), 1)
        row = db.audit[0]
        self.assertEqual(row["outcome"], "executed")
        self.assertEqual(row["action_kind"], "invoke_command")
        self.assertEqual(row["action_tier"], "L2")
        self.assertEqual(row["flow_command_key"], "rep_count")
        self.assertEqual(row["target_member_id"], ACTOR_ID)

    def test_kill_switch_off_audits_denial_and_sends_nothing(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule()
        db = self._granted_db(rule)
        cog = self._cog(db)
        with patch.dict(os.environ, {"FLOW_INVOKE_ENABLED": ""}):
            decisions = self._handle(cog, make_event(), guild, actor,
                                     guild._channel, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "denied_ceiling")
        self.assertEqual(decisions[0]["reason"], "invoke_feature_off")
        guild._channel.send.assert_not_awaited()
        self.assertEqual(db.audit[0]["reason_code"], "invoke_feature_off")
        self.assertEqual(db.audit[0]["flow_command_key"], "rep_count")

    def test_owner_demotion_suspends(self):
        # Owner lost the snapshotted role after enable.
        guild = FakeGuild(owner_roles=[])
        actor = fake_actor()
        rule = make_rule()
        db = self._granted_db(rule)
        cog = self._cog(db)
        decisions = self._handle(cog, make_event(), guild, actor,
                                 guild._channel, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "denied_ceiling")
        self.assertEqual(decisions[0]["reason"], "invoke_owner_lost")
        guild._channel.send.assert_not_awaited()
        self.assertEqual(db.rules["rule-1"]["state"], "suspended")
        self.assertEqual(db.audit[0]["reason_code"], "invoke_owner_lost")

    def test_owner_gate_disabled_row_denies(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule()
        db = self._granted_db(rule, perm_row=(0, None))  # panel disabled `rep`
        cog = self._cog(db)
        decisions = self._handle(cog, make_event(), guild, actor,
                                 guild._channel, rules=[rule])
        self.assertEqual(decisions[0]["reason"], "invoke_owner_lost")
        guild._channel.send.assert_not_awaited()

    def test_guild_without_grant_denied(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule()
        db = FakeFlowDB([rule])  # no grants
        cog = self._cog(db)
        decisions = self._handle(cog, make_event(), guild, actor,
                                 guild._channel, rules=[rule])
        self.assertEqual(decisions[0]["reason"], "invoke_guild_denied")
        guild._channel.send.assert_not_awaited()
        self.assertEqual(db.audit[0]["flow_command_key"], "rep_count")

    def test_bot_permission_lost_denies(self):
        guild = FakeGuild(bot_can_send=False)
        actor = fake_actor()
        rule = make_rule()
        db = self._granted_db(rule)
        cog = self._cog(db)
        decisions = self._handle(cog, make_event(), guild, actor,
                                 guild._channel, rules=[rule])
        self.assertEqual(decisions[0]["reason"], "invoke_bot_lost")
        guild._channel.send.assert_not_awaited()

    def test_cooldown_enforced_through_cog(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule()
        db = self._granted_db(rule)
        cog = self._cog(db)
        first = self._handle(cog, make_event(trace_id="a"), guild, actor,
                             guild._channel, rules=[rule])
        self.assertEqual(first[0]["outcome"], "executed")
        second = self._handle(cog, make_event(trace_id="b"), guild, actor,
                              guild._channel, rules=[rule])
        self.assertEqual(second[0]["outcome"], "denied_rate")
        self.assertEqual(second[0]["reason"], "invoke_cooldown")
        self.assertEqual(guild._channel.send.await_count, 1)
        self.assertEqual(db.audit[-1]["reason_code"], "invoke_cooldown")

    def test_dry_run_sends_nothing_and_audits(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule(state="testing")
        db = self._granted_db(rule)
        cog = self._cog(db)
        decisions = self._handle(cog, make_event(), guild, actor,
                                 guild._channel, dry_run=True, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "dry_run")
        guild._channel.send.assert_not_awaited()
        self.assertEqual(db.audit[0]["outcome"], "dry_run")
        self.assertEqual(db.audit[0]["flow_command_key"], "rep_count")


# ---------------------------------------------------------------------------
# Management grammar + source pins + DB mapper
# ---------------------------------------------------------------------------

class TestManagementAndPins(unittest.TestCase):
    def test_parse_add_rest_invoke(self):
        data, reason = parse_add_rest(
            "RepRule | on=level_up | action=invoke_command key=rep_count target=actor",
            guild_id=int(GUILD_ID), guild=FakeGuild())
        self.assertEqual(reason, "")
        self.assertEqual(data["actions"][0]["kind"], "invoke_command")
        self.assertEqual(data["actions"][0]["flow_command_key"], "rep_count")
        ok, vreason, _ = fc.validate_rule(data)
        self.assertTrue(ok, vreason)

    def test_parse_rejects_missing_key(self):
        _data, reason = parse_add_rest(
            "X | on=level_up | action=invoke_command target=actor",
            guild_id=int(GUILD_ID), guild=FakeGuild())
        self.assertEqual(reason, "bad_invoke")

    def test_no_generic_dispatch_in_flow_modules(self):
        for rel in ("Commands/flows.py", "core/flows.py", "core/checks.py"):
            with open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8") as fh:
                source = fh.read()
            self.assertNotIn("process_commands", source, rel)
            self.assertNotIn("get_context(", source, rel)
            self.assertNotIn("bot.get_command", source, rel)

    def test_leaf_registry_mirrors_core_registry(self):
        from Commands.flows import INVOKE_LEAF_ADAPTERS

        self.assertEqual(set(INVOKE_LEAF_ADAPTERS), set(fc.INVOKE_REGISTRY))

    @unittest.skipUnless(
        importlib.util.find_spec("oracledb"),
        "oracledb not installed in this environment")
    def test_db_execution_record_maps_flow_command_key(self):
        from core.database import Database

        row = {
            "execution_id": "e1", "guild_id": GUILD_ID, "rule_id": "rule-1",
            "rule_version": "v", "trace_id": "t", "depth": 0,
            "trigger_type": "level_up", "trigger_actor_id": ACTOR_ID,
            "rule_owner_id": OWNER_ID, "action_kind": "invoke_command",
            "action_tier": "L2", "target_member_id": ACTOR_ID,
            "target_channel_id": CHANNEL_ID, "target_role_id": None,
            "outcome": "executed", "reason_code": "ok",
            "rendered_preview_hash": None, "rendered_preview_len": None,
            "target_name": "Actor", "created_at": "2026-01-01",
            "flow_command_key": "rep_count",
        }
        record = Database._flow_execution_record(row)
        self.assertEqual(record["flow_command_key"], "rep_count")
        # Pre-3C projections without the column still map (NULL = not invoke).
        legacy = dict(row)
        del legacy["flow_command_key"]
        record = Database._flow_execution_record(legacy)
        self.assertIsNone(record["flow_command_key"])


if __name__ == "__main__":
    unittest.main()
