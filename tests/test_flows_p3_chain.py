"""FLOW-P3 slice 3B pin tests: flow->flow chaining (internal hops, DAG-only).

Design: docs/night-shift/flows/FLOW-PHASE3-DESIGN.md section 5.

Covers: emitted-events declaration filled for existing actions,
static cycle check at save/enable (find_cycle with the production
map), A->B fires through the worklist, depth>limit denied+audited,
cross-guild hop denied, FLOW_CHAINING_ENABLED kill-switch default
off, trace ids shared across hops, content conditions closed on
hops, and the per-trace firing budget counted in the existing
dispatch cap.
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

from Commands.flows import Flows  # noqa: E402
from core import flows as fc  # noqa: E402


def run(coro):
    return asyncio.run(coro)


GUILD_ID = "900000000000000001"
OTHER_GUILD_ID = "900000000000000099"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
ROLE_ID = "900000000000000010"
CHANNEL_ID = "900000000000000020"
MESSAGE_ID = "900000000000000030"


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
        "manage_nicknames": False, "add_reactions": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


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
        "type": "level_up", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(),
        "channel_id": CHANNEL_ID, "message_id": MESSAGE_ID,
        "level": 15, "old_level": 14,
        "trace_id": "trace-chain", "depth": 0, "origin": "user",
        "values": {
            "user_id": ACTOR_ID, "user_name": "Actor",
            "server_name": "Server", "channel_id": CHANNEL_ID,
            "channel_name": "general", "level": 15,
        },
    }
    event.update(overrides)
    return event


def make_rule(**overrides):
    rule = {
        "id": "rule-chain", "name": "Chain rule", "event_type": "level_up",
        "conditions": [],
        "actions": [{"kind": "send_message", "template": "hi {user}"}],
        "state": "enabled", "created_by": OWNER_ID, "guild_id": GUILD_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
    }
    rule.update(overrides)
    return rule


def decide(event, rules, **kwargs):
    kwargs.setdefault("ctx_for", lambda rule, action, ev: ceiling_ctx())
    kwargs.setdefault("limiter", fc.FlowLimiter())
    kwargs.setdefault("panic_locked", False)
    decisions, _ = fc.dispatch_decisions(event, rules, **kwargs)
    return decisions


# ---------------------------------------------------------------------------
# Core: declaration, static cycle check, kill-switch, hop builder
# ---------------------------------------------------------------------------

class TestChainDeclaration(unittest.TestCase):

    def test_emitted_events_filled_for_existing_actions(self):
        self.assertEqual(fc.ACTION_EMITTED_EVENTS["grant_xp"], ("level_up",))
        self.assertEqual(fc.ACTION_EMITTED_EVENTS["send_message"],
                         ("message_created",))
        for kind in ("grant_role", "revoke_role", "timeout_member",
                     "add_reaction", "set_nickname", "grant_coins",
                     "untimeout_member"):
            self.assertEqual(fc.ACTION_EMITTED_EVENTS[kind], (), kind)
        self.assertEqual(set(fc.ACTION_EMITTED_EVENTS), set(fc.ACTIONS))

    def test_cycle_A_B_A_rejected_statically_with_prod_map(self):
        # A: message_created -> grant_xp emits level_up (-> B);
        # B: level_up -> send_message emits message_created (-> A).
        rules = [
            {"id": "A", "event_type": "message_created",
             "actions": [{"kind": "grant_xp", "amount": 10}]},
            {"id": "B", "event_type": "level_up",
             "actions": [{"kind": "send_message", "template": "hi"}]},
        ]
        cycle = fc.find_cycle(rules)  # production map, no injection
        self.assertIsNotNone(cycle)
        self.assertIn("A", cycle)
        self.assertIn("B", cycle)
        # The acyclic direction alone is not a cycle.
        self.assertIsNone(fc.find_cycle([
            {"id": "v", "event_type": "voice_join",
             "actions": [{"kind": "grant_xp", "amount": 10}]},
            rules[1],
        ]))

    def test_self_loop_still_caught(self):
        rule = {"id": "a", "event_type": "level_up",
                "actions": [{"kind": "grant_xp", "amount": 10}]}
        self.assertEqual(fc.find_cycle([rule]), ["a", "a"])

    def test_canonical_content_send_message_is_not_a_self_loop(self):
        # Persona-p3 D1: message_created + content_* + send_message is
        # the canonical rule the surfaces teach. send_message emits a
        # message_created *hop*, but content conditions are closed on
        # hops, so the rule (gateway-only) can never be hop-reached —
        # statically or at runtime. It must not be rejected at save.
        for kind in ("content_exact", "content_prefix",
                     "content_contains", "content_word"):
            rule = {"id": "sos", "name": "SOS",
                    "event_type": "message_created",
                    "conditions": [{"kind": kind, "literal": "help"}],
                    "actions": [{"kind": "send_message", "template": "hi"}]}
            self.assertIsNone(fc.find_cycle([rule]), kind)

    def test_plain_message_created_send_message_self_loop_still_caught(self):
        # Without a content condition the rule *is* hop-reachable, so
        # send_message -> message_created remains a true self-loop.
        rule = {"id": "a", "event_type": "message_created",
                "conditions": [],
                "actions": [{"kind": "send_message", "template": "hi"}]}
        self.assertEqual(fc.find_cycle([rule]), ["a", "a"])

    def test_content_rule_does_not_close_a_real_cycle_through_others(self):
        # A (content, gateway-only) -> B -> would-be-A is NOT a cycle:
        # the B->A hop edge is undrawable because A cannot fire on a
        # hop. The plain-message_created variant of the same shape
        # (A without content) IS a true A->B->A cycle and is rejected.
        hop_target_b = {"id": "B", "name": "B", "event_type": "level_up",
                        "conditions": [],
                        "actions": [{"kind": "send_message",
                                     "template": "hi"}]}
        content_a = {"id": "A", "name": "A",
                     "event_type": "message_created",
                     "conditions": [{"kind": "content_word",
                                     "literal": "help"}],
                     "actions": [{"kind": "grant_xp", "amount": 10}]}
        self.assertIsNone(fc.find_cycle([content_a, hop_target_b]))
        plain_a = dict(content_a, conditions=[])
        cycle = fc.find_cycle([plain_a, hop_target_b])
        self.assertIsNotNone(cycle)
        self.assertIn("A", cycle)
        self.assertIn("B", cycle)

    def test_runtime_self_trigger_of_canonical_content_rule_suppressed(self):
        # Runtime backstop for the static exemption: the canonical
        # rule fires once on the gateway (real member) message; its
        # own send_message hop (origin="flow", internal_hop, no
        # content view) does not re-fire it, and a bare flow-origin
        # event with no hop flag is suppressed outright.
        condition = {"kind": "content_word", "literal": "help"}
        rule = make_rule(
            id="sos", name="SOS", event_type="message_created",
            conditions=[condition],
            actions=[{"kind": "send_message", "template": "help is coming"}])
        gateway = make_event(
            type="message_created", origin="user",
            _content_match_view="please help me")
        fired = decide(gateway, [rule], content_feature_off=False)
        self.assertEqual([d["outcome"] for d in fired], ["executed"])
        hop = fc.build_hop_event(gateway, "message_created",
                                 channel_id=CHANNEL_ID,
                                 drop_message_ref=True)
        self.assertEqual(hop["origin"], "flow")
        self.assertTrue(hop["internal_hop"])
        self.assertNotIn("_content_match_view", hop)
        self.assertEqual(decide(hop, [rule], content_feature_off=False), [])
        bare_flow = decide(make_event(type="message_created",
                                      origin="flow",
                                      _content_match_view="please help me"),
                           [rule], content_feature_off=False)
        self.assertEqual([d["outcome"] for d in bare_flow],
                         ["suppressed_bot_origin"])

    def test_chaining_kill_switch_default_off(self):
        self.assertFalse(fc.chaining_enabled({}))
        self.assertFalse(fc.chaining_enabled({"FLOW_CHAINING_ENABLED": "0"}))
        self.assertFalse(fc.chaining_enabled({"FLOW_CHAINING_ENABLED": "off"}))
        self.assertTrue(fc.chaining_enabled({"FLOW_CHAINING_ENABLED": "1"}))
        self.assertTrue(fc.chaining_enabled({"FLOW_CHAINING_ENABLED": "true"}))

    def test_build_hop_event_inherits_guild_trace_and_strips_content(self):
        event = make_event(depth=1, _content_match_view="secret text",
                           content="secret text")
        hop = fc.build_hop_event(event, "message_created",
                                 channel_id=CHANNEL_ID, drop_message_ref=True)
        self.assertEqual(hop["guild_id"], GUILD_ID)  # no cross-guild param
        self.assertEqual(hop["trace_id"], "trace-chain")
        self.assertEqual(hop["depth"], 2)
        self.assertEqual(hop["origin"], "flow")
        self.assertTrue(hop["internal_hop"])
        self.assertIsNone(hop["message_id"])
        for key in ("_content_match_view", "content"):
            self.assertNotIn(key, hop)
        self.assertNotIn("_content_match_view", event.get("values") or {})

    def test_content_conditions_closed_on_hops(self):
        hop = fc.build_hop_event(make_event(), "message_created")
        hop["_content_match_view"] = "hello"
        condition = {"kind": "content_contains", "literal": "hello"}
        self.assertFalse(fc.conditions_match([condition], hop))
        rule = make_rule(
            id="content-rule", event_type="message_created",
            conditions=[condition])
        self.assertEqual(decide(hop, [rule]), [])

    def test_flow_origin_needs_internal_hop_flag(self):
        rule = make_rule()
        suppressed = decide(make_event(origin="flow"), [rule])
        self.assertEqual(suppressed[0]["outcome"], "suppressed_bot_origin")
        allowed = decide(
            make_event(origin="flow", internal_hop=True), [rule])
        self.assertEqual(allowed[0]["outcome"], "executed")

    def test_per_trace_budget_counts_hops(self):
        rules = [make_rule(id=f"r{i}") for i in range(2)]
        decisions = decide(make_event(), rules,
                           fired_so_far=fc.MAX_RULES_PER_EVENT)
        self.assertTrue(decisions)
        self.assertTrue(all(d["outcome"] == "queue_full" for d in decisions))
        self.assertTrue(all(d["reason"] == "event_rule_cap" for d in decisions))
        # One slot left in the trace budget: first rule fires, second caps.
        decisions = decide(make_event(), rules,
                           fired_so_far=fc.MAX_RULES_PER_EVENT - 1)
        outcomes = [d["outcome"] for d in decisions]
        self.assertIn("executed", outcomes)
        self.assertIn("queue_full", outcomes)


# ---------------------------------------------------------------------------
# Cog end-to-end (worklist)
# ---------------------------------------------------------------------------

class FakeChainDB:
    def __init__(self, rules=()):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.audit = []
        self.rewards = []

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
        return 0

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules[str(rule_id)] = dict(record)

    async def sum_flow_rewards(self, guild_id, reward_kind,
                               target_member_id=None, days=1):
        return sum(r["amount_value"] for r in self.rewards
                   if r["reward_kind"] == reward_kind
                   and (target_member_id is None
                        or r["target_member_id"] == str(target_member_id)))

    async def flow_reward_exists(self, guild_id, rule_id, trace_id,
                                 reward_kind, target_member_id):
        return any(r["rule_id"] == str(rule_id)
                   and r["trace_id"] == str(trace_id)
                   and r["reward_kind"] == reward_kind
                   and r["target_member_id"] == str(target_member_id)
                   for r in self.rewards)

    async def claim_flow_reward(self, guild_id, row):
        if await self.flow_reward_exists(
                guild_id, row.get("rule_id"), row.get("trace_id"),
                row.get("reward_kind"), row.get("target_member_id")):
            return False
        self.rewards.append(dict(row))
        return True


class FakeChannel:
    def __init__(self):
        self.id = int(CHANNEL_ID)
        self.name = "general"
        self.send = AsyncMock()

    def permissions_for(self, member):
        return perms(send_messages=True, view_channel=True, add_reactions=True)


class FakeGuild:
    def __init__(self):
        self.id = int(GUILD_ID)
        self.name = "Server"
        self.owner_id = int(OWNER_ID)
        self._role = SimpleNamespace(id=int(ROLE_ID), position=5, permissions=perms())
        self._channel = FakeChannel()
        self._owner = SimpleNamespace(
            id=int(OWNER_ID), top_role=SimpleNamespace(position=10),
            roles=[self._role],
            guild_permissions=perms(
                manage_guild=True, manage_roles=True, moderate_members=True,
                manage_nicknames=True))
        self.me = SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(
                manage_roles=True, moderate_members=True, manage_nicknames=True,
                add_reactions=True, send_messages=True, view_channel=True))

    def get_member(self, member_id):
        return self._owner if str(member_id) == OWNER_ID else None

    def get_role(self, role_id):
        return self._role if str(role_id) == ROLE_ID else None

    def get_channel(self, channel_id):
        return self._channel if str(channel_id) == CHANNEL_ID else None


def fake_actor():
    return SimpleNamespace(
        id=int(ACTOR_ID), bot=False, display_name="Actor", roles=[],
        top_role=SimpleNamespace(position=3),
        add_roles=AsyncMock(), remove_roles=AsyncMock(),
        timeout=AsyncMock(), edit=AsyncMock())


class TestChainCog(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def _cog(self, db, leveling=None):
        cogs = {}
        if leveling is not None:
            cogs["Leveling"] = leveling
        bot = SimpleNamespace(db=db, get_cog=lambda name: cogs.get(name))
        return Flows(bot)

    def _handle(self, cog, event, guild, actor, channel=None, *,
                dry_run=False, rules=None):
        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                return await cog.handle_event(
                    event, guild, actor, channel, dry_run=dry_run, rules=rules)
        return run(_run())

    def _xp_chain(self, env):
        """A(voice_join, grant_xp) -> leveling emits level_up -> B(level_up, send)."""
        guild = FakeGuild()
        actor = fake_actor()
        channel = guild._channel
        rule_a = make_rule(
            id="A", event_type="voice_join",
            actions=[{"kind": "grant_xp", "amount": 100}])
        rule_b = make_rule(
            id="B", event_type="level_up",
            actions=[{"kind": "send_message", "template": "leveled {user}"}])
        db = FakeChainDB([rule_a, rule_b])
        cog_ref = {}

        async def _add_xp(member, amount):
            # Production leveling emits level_up beside the level write;
            # that nested emission is what the worklist captures.
            cog_ref["nested"] = await cog_ref["cog"].handle_event(
                make_event(type="level_up", trace_id="nested-trace",
                           level=16, old_level=15),
                guild, member, channel, dry_run=False, rules=[rule_b])

        cog = self._cog(db, leveling=SimpleNamespace(add_xp=_add_xp))
        cog_ref["cog"] = cog
        self._env2 = patch.dict(os.environ, env)
        self._env2.start()
        self.addCleanup(self._env2.stop)
        decisions = self._handle(
            cog, make_event(type="voice_join"), guild, actor, channel,
            rules=[rule_a, rule_b])
        return decisions, db, guild, cog_ref

    def test_A_to_B_fires_with_shared_trace(self):
        decisions, db, guild, cog_ref = self._xp_chain(
            {"FLOW_CHAINING_ENABLED": "1"})
        rule_ids = [d["rule_id"] for d in decisions]
        self.assertEqual(rule_ids, ["A", "B"])
        self.assertTrue(all(d["outcome"] == "executed" for d in decisions))
        guild._channel.send.assert_awaited_once()
        # Trace ids present and shared; hop depth is 1.
        self.assertTrue(db.audit)
        self.assertTrue(all(a["trace_id"] == "trace-chain" for a in db.audit))
        by_rule = {a["rule_id"]: a for a in db.audit}
        self.assertEqual(by_rule["A"]["depth"], 0)
        self.assertEqual(by_rule["B"]["depth"], 1)

    def test_kill_switch_off_blocks_hop_but_not_origin(self):
        decisions, db, guild, _ = self._xp_chain({})
        # Depth-0 firing unaffected; the hop drains as a no-op.
        self.assertEqual([d["rule_id"] for d in decisions], ["A"])
        self.assertEqual(decisions[0]["outcome"], "executed")
        guild._channel.send.assert_not_awaited()
        rule_rows = [a for a in db.audit if a["rule_id"]]
        self.assertEqual([a["rule_id"] for a in rule_rows], ["A"])
        # The nested emission was dropped/counted as before (sampled row).
        self.assertTrue(any(a["outcome"] == "suppressed_bot_origin"
                            for a in db.audit))

    def test_depth_over_limit_denied_and_audited(self):
        guild = FakeGuild()
        actor = fake_actor()
        channel = guild._channel
        rule_a = make_rule(
            id="A", event_type="voice_join",
            actions=[{"kind": "send_message", "template": "announce"}])
        rule_b = make_rule(
            id="B", event_type="message_created",
            actions=[{"kind": "send_message", "template": "second"}])
        db = FakeChainDB([rule_a, rule_b])
        cog = self._cog(db)
        with patch.dict(os.environ, {"FLOW_CHAINING_ENABLED": "1"}):
            decisions = self._handle(
                cog, make_event(type="voice_join", depth=fc.DEPTH_CAP),
                guild, actor, channel, rules=[rule_a, rule_b])
        # A fired once; the would-be hop (depth cap + 1) was denied.
        self.assertEqual(channel.send.await_count, 1)
        denial = [a for a in db.audit
                  if a["outcome"] == "denied_depth"]
        self.assertEqual(len(denial), 1)
        self.assertEqual(denial[0]["reason_code"], "depth_exceeded")
        self.assertEqual(denial[0]["depth"], fc.DEPTH_CAP + 1)
        self.assertEqual(denial[0]["rule_id"], "A")
        self.assertIn("denied_depth", [d["outcome"] for d in decisions])

    def test_cross_guild_hop_denied_and_audited(self):
        guild = FakeGuild()
        actor = fake_actor()
        channel = guild._channel
        rule_a = make_rule(
            id="A", event_type="voice_join",
            actions=[{"kind": "send_message", "template": "announce"}])
        rule_b = make_rule(
            id="B", event_type="message_created", guild_id=OTHER_GUILD_ID,
            actions=[{"kind": "send_message", "template": "foreign"}])
        db = FakeChainDB([rule_a, rule_b])
        cog = self._cog(db)
        with patch.dict(os.environ, {"FLOW_CHAINING_ENABLED": "1"}):
            self._handle(
                cog, make_event(type="voice_join"), guild, actor, channel,
                rules=[rule_a, rule_b])
        self.assertEqual(channel.send.await_count, 1)  # A only
        denial = [a for a in db.audit if a["rule_id"] == "B"]
        self.assertEqual(len(denial), 1)
        self.assertEqual((denial[0]["outcome"], denial[0]["reason_code"]),
                         ("denied_target", "cross_guild"))

    def test_send_message_hop_fires_B_same_guild(self):
        guild = FakeGuild()
        actor = fake_actor()
        channel = guild._channel
        rule_a = make_rule(
            id="A", event_type="voice_join",
            actions=[{"kind": "send_message", "template": "announce"}])
        rule_b = make_rule(
            id="B", event_type="message_created",
            actions=[{"kind": "send_message", "template": "second"}])
        db = FakeChainDB([rule_a, rule_b])
        cog = self._cog(db)
        with patch.dict(os.environ, {"FLOW_CHAINING_ENABLED": "1"}):
            decisions = self._handle(
                cog, make_event(type="voice_join"), guild, actor, channel,
                rules=[rule_a, rule_b])
        self.assertEqual([d["rule_id"] for d in decisions], ["A", "B", "B"])
        # B's own successful send enqueues a second hop; the visited
        # set denies B's re-entry on it (runtime backstop, §5.4.2).
        self.assertEqual(
            (decisions[-1]["outcome"], decisions[-1]["reason"]),
            ("denied_loop", "trace_reentry"))
        self.assertEqual(channel.send.await_count, 2)
        self.assertTrue(all(a["trace_id"] == "trace-chain" for a in db.audit))


if __name__ == "__main__":
    unittest.main()
