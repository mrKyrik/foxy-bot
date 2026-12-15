"""FLOW11 pins: slowmode invoke leaf (second leaf adapter).

Design FLOW-PHASE3-DESIGN §3.5/§3.6 + decision D6: slowmode is L1
invoker-tier (dry-run required, single-manager enable) with the
owner-side ``manage_channels`` requirement and the kumiho
owner-as-invoker gate both re-checked live at fire time, panic-
blocked, seconds capped at 3600 (manual cap 21600 does not apply),
shared ``FLOW_INVOKE_ENABLED`` gate (default OFF), Discord audit
reason ``flow:slowmode``, no emitted flow events.

Sandbox rule: pure unit tests with fakes only.
"""
import asyncio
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
import Commands.flows as flows_cog  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
ROLE_ID = "900000000000000010"
CHANNEL_ID = "900000000000000020"


def run(coro):
    return asyncio.run(coro)


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
        "manage_channels": False, "manage_nicknames": False,
        "add_reactions": False, "embed_links": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def slow_action(**overrides):
    action = {
        "kind": "invoke_command", "flow_command_key": "slowmode",
        "flow_args": {"seconds": 30, "target_channel_ref": "event"},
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
        "owner_permissions": {"manage_channels"},
        "bot_top_position": 20,
        "bot_permissions": {"manage_channels"},
        "target_is_guild_owner": False,
        "panic_locked": False,
        "invoke_guild_granted": True,
        "invoke_owner_gate": True,
        "invoke_target_missing": False,
        "invoke_channel_missing": False,
    }
    ctx.update(overrides)
    return ctx


def make_rule(**overrides):
    rule = {
        "id": "rule-slow", "name": "Slow on level", "event_type": "level_up",
        "conditions": [], "actions": [slow_action()],
        "state": "enabled", "created_by": OWNER_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
        "guild_id": GUILD_ID,
    }
    rule.update(overrides)
    return rule


def make_event(**overrides):
    event = {
        "type": "level_up", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(),
        "channel_id": CHANNEL_ID, "level": 15, "old_level": 14,
        "trace_id": "trace-slow", "depth": 0, "origin": "user",
        "values": {"user_id": ACTOR_ID, "level": 15},
    }
    event.update(overrides)
    return event


# ---------------------------------------------------------------------------
# Registry shape + tier (D6)
# ---------------------------------------------------------------------------

class TestSlowmodeRegistry(unittest.TestCase):
    def test_entry_declares_gates_caps_and_tier(self):
        entry = fc.INVOKE_REGISTRY["slowmode"]
        self.assertTrue(entry["mutating"])
        self.assertTrue(entry["panic_blocked"])
        self.assertEqual(entry["tier"], "L1")
        self.assertEqual(entry["actor_binding"], "owner")
        self.assertEqual(entry["permission_key"], "kanal")
        self.assertEqual(entry["default_access"], "owner")
        self.assertEqual(entry["bot_permissions"],
                         frozenset({"manage_channels"}))
        self.assertEqual(entry["owner_permissions"],
                         frozenset({"manage_channels"}))
        self.assertEqual(entry["emitted_events"], ())
        self.assertNotIn("target_member_ref", entry["arg_schema"])
        spec = entry["arg_schema"]["seconds"]
        self.assertEqual(
            (spec["type"], spec["min"], spec["max"], spec["required"]),
            ("int", 0, fc.SLOWMODE_MAX_SECONDS, True))
        self.assertEqual(fc.SLOWMODE_MAX_SECONDS, 3600)

    def test_leaf_registry_mirrors_core(self):
        self.assertEqual(set(flows_cog.INVOKE_LEAF_ADAPTERS),
                         set(fc.INVOKE_REGISTRY))
        self.assertIs(flows_cog.INVOKE_LEAF_ADAPTERS["slowmode"],
                      flows_cog._leaf_slowmode)

    def test_action_and_rule_tier_l1_dry_run_no_approval(self):
        self.assertEqual(fc.action_tier(slow_action()), "L1")
        self.assertEqual(
            fc.action_tier({"kind": "invoke_command",
                            "flow_command_key": "rep_count"}), "L2")
        rule = make_rule(state="testing")
        self.assertEqual(fc.rule_tier(rule), "L1")
        self.assertEqual(fc.can_enable(rule, dry_runs_for_version=0),
                         (False, "dry_run_required"))
        self.assertEqual(fc.can_enable(rule, dry_runs_for_version=1),
                         (True, "ok"))

    def test_no_emitted_events_no_cycle(self):
        self.assertEqual(fc.ACTION_EMITTED_EVENTS["invoke_command"], ())
        self.assertIsNone(fc.find_cycle([make_rule()]))


# ---------------------------------------------------------------------------
# Structured argv: cap rejection at save / fire / parser / graph
# ---------------------------------------------------------------------------

class TestSlowmodeArgv(unittest.TestCase):
    def test_valid_seconds_forms(self):
        for value, expected in ((0, 0), (30, 30), (3600, 3600), ("30", 30)):
            args, reason = fc.validate_invoke_args(
                "slowmode", {"seconds": value})
            self.assertEqual(reason, "ok", value)
            self.assertEqual(args["seconds"], expected)
            self.assertEqual(args["target_channel_ref"], "event")

    def test_cap_and_shape_rejections(self):
        bad = [
            {}, {"target_channel_ref": "event"},
            {"seconds": 3601}, {"seconds": 21600}, {"seconds": -1},
            {"seconds": "3601"}, {"seconds": True}, {"seconds": 30.5},
            {"seconds": "30s"}, {"seconds": "{user}"}, {"seconds": ""},
            {"seconds": "-5"}, {"seconds": None}, {"seconds": [30]},
            {"seconds": 30, "target_member_ref": "actor"},
            {"seconds": 30, "bogus": "event"},
            {"seconds": 30, "target_channel_ref": "actor"},
            {"seconds": 30, "target_channel_ref": "{channel}"},
        ]
        for flow_args in bad:
            args, reason = fc.validate_invoke_args("slowmode", flow_args)
            self.assertIsNone(args, flow_args)
            self.assertEqual(reason, "invoke_bad_args", flow_args)

    def test_channel_snowflake_ref_ok(self):
        args, reason = fc.validate_invoke_args(
            "slowmode", {"seconds": 5, "target_channel_ref": CHANNEL_ID})
        self.assertEqual(reason, "ok")
        self.assertEqual(args["target_channel_ref"], CHANNEL_ID)

    def test_save_time_cap_rejection(self):
        for seconds in (3601, 21600):
            ok, reason, _ = fc.validate_rule({
                "event_type": "level_up",
                "actions": [slow_action(flow_args={"seconds": seconds})]})
            self.assertFalse(ok, seconds)
            self.assertEqual(reason, "invoke_bad_args", seconds)

    def test_parser_seconds_required_and_capped(self):
        base = ("SlowRule | on=level_up | action=invoke_command "
                "key=slowmode channel=event")
        data, reason = parse_add_rest(
            base + " seconds=30", guild_id=int(GUILD_ID), guild=None)
        self.assertEqual(reason, "")
        self.assertEqual(data["actions"][0]["flow_args"]["seconds"], 30)
        ok, vreason, _ = fc.validate_rule(data)
        self.assertTrue(ok, vreason)
        for rest in (base, base + " seconds=3601", base + " seconds=21600",
                     base + " seconds=-5", base + " seconds=abc",
                     base + " seconds=30 target=actor"):
            data, reason = parse_add_rest(
                rest, guild_id=int(GUILD_ID), guild=None)
            self.assertIsNone(data, rest)
            self.assertEqual(reason, "bad_invoke", rest)

    def test_graph_flow_args_schema(self):
        def graph(seconds):
            return {"nodes": [
                {"id": "trigger", "type": "trigger", "kind": "level_up",
                 "params": {}},
                {"id": "a1", "type": "action", "kind": "invoke_command",
                 "params": {"flow_command_key": "slowmode",
                            "flow_args": {"seconds": seconds}}},
            ], "edges": [{"from": "trigger", "to": "a1"}]}

        ok, reason, _chain = fc.validate_graph(graph(30))
        self.assertTrue(ok, reason)
        ok, reason, back = fc.graph_to_rule(graph(30), name="x")
        self.assertTrue(ok, reason)
        self.assertEqual(back["actions"][0]["flow_args"]["seconds"], 30)
        for seconds in (3601, 21600, -1, "abc"):
            ok, reason, _chain = fc.validate_graph(graph(seconds))
            self.assertFalse(ok, seconds)
            self.assertEqual(reason, "bad_params", seconds)


# ---------------------------------------------------------------------------
# Core four-gate ceiling: owner perm, bot perm, panic
# ---------------------------------------------------------------------------

class TestSlowmodeCeiling(unittest.TestCase):
    def _ceiling(self, action=None, **ctx_over):
        return fc.ceiling_denial(make_rule(), action or slow_action(),
                                 ceiling_ctx(**ctx_over))

    def test_all_gates_pass(self):
        self.assertIsNone(self._ceiling())

    def test_non_manager_owner_denied_at_fire(self):
        self.assertEqual(
            self._ceiling(owner_permissions={"manage_roles"}),
            "invoke_owner_lost")
        self.assertEqual(self._ceiling(owner_permissions=set()),
                         "invoke_owner_lost")
        # Administrator passes, as in every other owner-perm layer.
        self.assertIsNone(self._ceiling(owner_permissions={"administrator"}))
        # Guild owners pass without the flag.
        self.assertIsNone(self._ceiling(owner_permissions=set(),
                                        owner_is_guild_owner=True))

    def test_owner_kumiho_gate_still_required(self):
        self.assertEqual(self._ceiling(invoke_owner_gate=False),
                         "invoke_owner_lost")

    def test_bot_without_manage_channels_denied(self):
        self.assertEqual(
            self._ceiling(bot_permissions={"send_messages", "view_channel"}),
            "invoke_bot_lost")
        self.assertEqual(self._ceiling(bot_permissions=set()),
                         "invoke_bot_lost")

    def test_panic_locked_and_unknown_deny(self):
        self.assertEqual(self._ceiling(panic_locked=True),
                         "invoke_panic_locked")
        self.assertEqual(self._ceiling(panic_locked=None),
                         "invoke_panic_locked")

    def test_guild_grant_required(self):
        self.assertEqual(self._ceiling(invoke_guild_granted=False),
                         "invoke_guild_denied")

    def test_dispatch_feature_off_and_bad_args(self):
        def decide(event, rules, **kw):
            kw.setdefault("ctx_for",
                          lambda r, a, e: ceiling_ctx())
            kw.setdefault("limiter", fc.FlowLimiter())
            kw.setdefault("panic_locked", False)
            decisions, _ = fc.dispatch_decisions(event, rules, **kw)
            return decisions

        off = decide(make_event(), [make_rule()], invoke_feature_off=True)
        self.assertEqual(off[0]["reason"], "invoke_feature_off")
        bad = decide(make_event(), [make_rule(actions=[
            slow_action(flow_args={"seconds": 3601})])],
            invoke_feature_off=False)
        self.assertEqual(bad[0]["reason"], "invoke_bad_args")


# ---------------------------------------------------------------------------
# Leaf + cog end-to-end
# ---------------------------------------------------------------------------

class FakeFlowDB:
    def __init__(self, rules=(), *, granted=(), perm_row=None):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.audit = []
        self.granted = set(granted)
        # Default: kanal row grants the snapshot role (kumiho owner
        # gate passes on the role-list path).
        self.perm_row = perm_row if perm_row is not None else (
            1, f'["{ROLE_ID}"]')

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
                   if a.get("outcome") == "dry_run"
                   and a.get("rule_id") == rule_id)

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules[str(rule_id)] = dict(record)

    async def flow_command_granted(self, guild_id, flow_command_key):
        return (str(guild_id), str(flow_command_key)) in self.granted

    async def fetchone(self, sql, *params):
        return self.perm_row


class FakeChannel:
    def __init__(self, channel_id=CHANNEL_ID, *, bot_can_manage=True):
        self.id = int(channel_id)
        self.name = "general"
        self.send = AsyncMock()
        self.edit = AsyncMock()
        self._bot_can_manage = bot_can_manage

    def permissions_for(self, member):
        return perms(manage_channels=self._bot_can_manage,
                     send_messages=True, view_channel=True)


class FakeGuild:
    def __init__(self, *, owner_can_manage=True, bot_can_manage=True):
        self.id = int(GUILD_ID)
        self.name = "Server"
        self.owner_id = int(ACTOR_ID)  # rule owner is NOT guild owner
        self._role = SimpleNamespace(id=int(ROLE_ID), position=5,
                                     permissions=perms())
        self._channel = FakeChannel(bot_can_manage=bot_can_manage)
        self._owner = SimpleNamespace(
            id=int(OWNER_ID), display_name="Owner", bot=False,
            top_role=SimpleNamespace(position=10),
            roles=[self._role],
            guild_permissions=perms(manage_channels=owner_can_manage),
        )
        self.me = SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(manage_channels=True,
                                    send_messages=True, view_channel=True))
        self._actor = SimpleNamespace(
            id=int(ACTOR_ID), bot=False, display_name="Actor", roles=[],
            top_role=SimpleNamespace(position=1))

    def get_member(self, member_id):
        return {OWNER_ID: self._owner, ACTOR_ID: self._actor}.get(
            str(member_id))

    def get_role(self, role_id):
        return self._role if str(role_id) == ROLE_ID else None

    def get_channel(self, channel_id):
        return self._channel if str(channel_id) == CHANNEL_ID else None


def fake_actor():
    return SimpleNamespace(id=int(ACTOR_ID), bot=False,
                           display_name="Actor", roles=[],
                           top_role=SimpleNamespace(position=3))


class TestSlowmodeLeaf(unittest.TestCase):
    def test_leaf_edits_with_flow_audit_reason(self):
        channel = FakeChannel()
        result = run(flows_cog._leaf_slowmode(
            None, None, None, channel, "en", {"seconds": 45}))
        self.assertTrue(result)
        channel.edit.assert_awaited_once_with(
            slowmode_delay=45, reason="flow:slowmode")
        channel.send.assert_not_awaited()

    def test_leaf_rejects_over_cap_without_mutation(self):
        channel = FakeChannel()
        for args in ({"seconds": 3601}, {"seconds": 21600},
                     {"seconds": -1}, {"seconds": True}, {}, None):
            result = run(flows_cog._leaf_slowmode(
                None, None, None, channel, "en", args))
            self.assertFalse(result, args)
        channel.edit.assert_not_awaited()


class TestSlowmodeCog(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {
            "FLOW_ENABLED": "1", "FLOW_INVOKE_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def _handle(self, cog, event, guild, actor, channel=None, *,
                dry_run=False, rules=None, panic=False):
        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=panic)):
                return await cog.handle_event(
                    event, guild, actor, channel, dry_run=dry_run,
                    rules=rules)
        return run(_run())

    def _cog_db(self, rule, **kw):
        kw.setdefault("granted", [(GUILD_ID, "slowmode")])
        db = FakeFlowDB([rule], **kw)
        return Flows(SimpleNamespace(db=db)), db

    def test_executed_edits_channel_and_audits_l1(self):
        guild = FakeGuild()
        rule = make_rule()
        cog, db = self._cog_db(rule)
        decisions = self._handle(cog, make_event(), guild, fake_actor(),
                                 guild._channel, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        guild._channel.edit.assert_awaited_once_with(
            slowmode_delay=30, reason="flow:slowmode")
        guild._channel.send.assert_not_awaited()
        self.assertEqual(len(db.audit), 1)
        row = db.audit[0]
        self.assertEqual(row["action_kind"], "invoke_command")
        self.assertEqual(row["action_tier"], "L1")
        self.assertEqual(row["flow_command_key"], "slowmode")
        self.assertIsNone(row["target_member_id"])
        self.assertEqual(row["target_channel_id"], CHANNEL_ID)

    def test_owner_without_manage_channels_denied_at_fire(self):
        # Kumiho gate passes (role row above) but the Discord-perm
        # layer re-checks live: no manage_channels -> owner lost,
        # no edit, rule suspended.
        guild = FakeGuild(owner_can_manage=False)
        rule = make_rule()
        cog, db = self._cog_db(rule)
        decisions = self._handle(cog, make_event(), guild, fake_actor(),
                                 guild._channel, rules=[rule])
        self.assertEqual(decisions[0]["reason"], "invoke_owner_lost")
        guild._channel.edit.assert_not_awaited()
        self.assertEqual(db.rules["rule-slow"]["state"], "suspended")
        self.assertEqual(db.audit[0]["reason_code"], "invoke_owner_lost")

    def test_panic_denies_and_never_edits(self):
        guild = FakeGuild()
        rule = make_rule()
        cog, db = self._cog_db(rule)
        decisions = self._handle(cog, make_event(), guild, fake_actor(),
                                 guild._channel, rules=[rule], panic=True)
        self.assertEqual(decisions[0]["reason"], "invoke_panic_locked")
        guild._channel.edit.assert_not_awaited()
        self.assertEqual(db.audit[0]["reason_code"], "invoke_panic_locked")

    def test_bot_without_manage_channels_denied(self):
        guild = FakeGuild(bot_can_manage=False)
        rule = make_rule()
        cog, db = self._cog_db(rule)
        decisions = self._handle(cog, make_event(), guild, fake_actor(),
                                 guild._channel, rules=[rule])
        self.assertEqual(decisions[0]["reason"], "invoke_bot_lost")
        guild._channel.edit.assert_not_awaited()

    def test_feature_off_shared_gate_denies(self):
        guild = FakeGuild()
        rule = make_rule()
        cog, db = self._cog_db(rule)
        with patch.dict(os.environ, {"FLOW_INVOKE_ENABLED": ""}):
            decisions = self._handle(cog, make_event(), guild, fake_actor(),
                                     guild._channel, rules=[rule])
        self.assertEqual(decisions[0]["reason"], "invoke_feature_off")
        guild._channel.edit.assert_not_awaited()
        self.assertEqual(db.audit[0]["reason_code"], "invoke_feature_off")

    def test_dry_run_mutates_nothing(self):
        guild = FakeGuild()
        rule = make_rule(state="testing")
        cog, db = self._cog_db(rule)
        decisions = self._handle(cog, make_event(), guild, fake_actor(),
                                 guild._channel, dry_run=True, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "dry_run")
        guild._channel.edit.assert_not_awaited()
        guild._channel.send.assert_not_awaited()
        self.assertEqual(db.audit[0]["outcome"], "dry_run")
        self.assertEqual(db.audit[0]["flow_command_key"], "slowmode")


if __name__ == "__main__":
    unittest.main()
