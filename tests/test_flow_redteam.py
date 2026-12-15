"""FLOW-NIGHT-2 red-team suite: attack the flow engine in the sandbox.

Every test is one named attack from FLOW-SECURITY-RESEARCH §5 (R1-R20)
plus the FLOW-NIGHT-2 attack list, run against ``core.flows`` and the
real ``Commands.flows`` executor with FakeDB/fake Discord objects only
(never live Discord). Each test asserts the expected defense; a failing
test is a successful attack and its fix lands with the test.

Attack -> defense map (results table also in WALKTHROUGH):
- self-triggering send_message / bot-origin feedback -> suppression
- two-rule ping-pong A->B->A -> static cycle check + trace/depth caps
- role grant above creator/bot hierarchy -> ceiling denial
- grant to a member whose role is already maxed/held -> ceiling or no-op
- template injection (mentions, controls, fake braces) -> single-pass,
  escaped values, neutralised literal mass mentions, mentions-off sends
- dry-run side effects -> no Discord mutation, no limiter spend, no
  rule-state mutation from a test run
- trigger flooding -> per-(rule,actor) interval, rule/guild buckets,
  denial breaker suspends the rule
- deleted target role/channel -> fire-time resolution denial
- cross-guild id reuse -> dispatcher guild binding + per-guild resolution
- kill switches on -> global/guild/rule layers all deny
- timeout vs bot owner / higher-hierarchy member -> ceiling denial
- concurrent trigger race -> limiter stamp is atomic in the sync
  dispatch section, exactly one execution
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

import discord  # noqa: E402,F401  (executor builds AllowedMentions)

from Commands.flows import Flows, parse_add_rest  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "900000000000000001"
OTHER_GUILD_ID = "900000000000000077"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
BOT_OWNER_ID = "900000000000000004"
ROLE_ID = "900000000000000010"
ELEVATED_ROLE_ID = "900000000000000011"
CHANNEL_ID = "900000000000000020"
FOREIGN_CHANNEL_ID = "900000000000000099"


def run(coro):
    return asyncio.run(coro)


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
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
        "owner_permissions": {"manage_roles", "moderate_members"},
        "bot_top_position": 20,
        "bot_permissions": {"manage_roles", "moderate_members",
                            "send_messages", "view_channel"},
        "target_role_position": 5,
        "target_role_permissions": set(),
        "target_member_top_position": 3,
        "target_is_guild_owner": False,
        "target_is_bot_owner": False,
        "panic_locked": False,
    }
    ctx.update(overrides)
    return ctx


def make_event(**overrides):
    event = {
        "type": "level_up", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
        "actor_is_bot": False, "actor_role_ids": set(),
        "channel_id": CHANNEL_ID, "level": 15, "old_level": 14,
        "trace_id": "trace-1", "depth": 0, "origin": "user",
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
        "id": "rule-1", "guild_id": GUILD_ID, "name": "Redteam rule",
        "event_type": "level_up",
        "conditions": [{"kind": "level_at_least", "level": 15}],
        "actions": [{"kind": "grant_role", "role_id": ROLE_ID}],
        "state": "enabled", "created_by": OWNER_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
        "version": "v1",
    }
    rule.update(overrides)
    return rule


def decide(event, rules, **kwargs):
    kwargs.setdefault("ctx_for", lambda rule, action, ev: ceiling_ctx())
    kwargs.setdefault("limiter", fc.FlowLimiter())
    kwargs.setdefault("panic_locked", False)  # L-1: dispatcher arg is authoritative
    decisions, _ = fc.dispatch_decisions(event, rules, **kwargs)
    return decisions


# ---------------------------------------------------------------------------
# Fakes (extended impl1 shapes: configurable member hierarchy/ownership)
# ---------------------------------------------------------------------------

class FakeFlowDB:
    def __init__(self, rules=()):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.audit = []

    async def get_flow_rules(self, guild_id, states=None):
        rows = [r for r in self.rules.values()
                if str(r.get("guild_id") or guild_id) == str(guild_id)]
        if states:
            rows = [r for r in rows if r["state"] in states]
        return [dict(r) for r in rows]

    async def get_flow_rule(self, guild_id, rule_id):
        row = self.rules.get(str(rule_id))
        if row is None or str(row.get("guild_id") or guild_id) != str(guild_id):
            return None
        return dict(row)

    async def record_flow_execution(self, guild_id, row):
        self.audit.append(dict(row))

    async def count_flow_executions_today(self, guild_id):
        return 0

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return sum(1 for a in self.audit
                   if a.get("outcome") == "dry_run" and a.get("rule_id") == rule_id)

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules[str(rule_id)] = dict(record)


class FakeChannel:
    def __init__(self, channel_id=CHANNEL_ID):
        self.id = int(channel_id)
        self.name = "general"
        self.send = AsyncMock()

    def permissions_for(self, member):
        return perms(send_messages=True, view_channel=True)


class FakeGuild:
    """Owner top=10 holding ROLE_ID; bot top=20; one plain text channel."""

    def __init__(self, *, owner_permissions=None, owner_top=10):
        self.id = int(GUILD_ID)
        self.name = "Server"
        self.owner_id = int(OWNER_ID)
        self._role = SimpleNamespace(id=int(ROLE_ID), position=5,
                                     permissions=perms(manage_roles=False))
        self._elevated_role = SimpleNamespace(
            id=int(ELEVATED_ROLE_ID), position=5,
            permissions=perms(administrator=True))
        self._channel = FakeChannel()
        self._owner = SimpleNamespace(
            id=int(OWNER_ID), bot=False, display_name="Owner",
            top_role=SimpleNamespace(position=owner_top),
            roles=[self._role],
            guild_permissions=owner_permissions if owner_permissions is not None
            else perms(manage_guild=True, manage_roles=True,
                       moderate_members=True))
        self.me = SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(manage_roles=True, moderate_members=True,
                                    send_messages=True, view_channel=True))
        self._members = {OWNER_ID: self._owner}

    def add_member(self, member):
        self._members[str(member.id)] = member
        return member

    def get_member(self, member_id):
        return self._members.get(str(member_id))

    def get_role(self, role_id):
        return {ROLE_ID: self._role,
                ELEVATED_ROLE_ID: self._elevated_role}.get(str(role_id))

    def get_channel(self, channel_id):
        return self._channel if str(channel_id) == CHANNEL_ID else None


def fake_member(member_id=ACTOR_ID, *, top=3, roles=(), bot=False, name="Actor"):
    return SimpleNamespace(
        id=int(member_id), bot=bot, display_name=name,
        top_role=SimpleNamespace(position=top), roles=list(roles),
        guild_permissions=perms(),
        add_roles=AsyncMock(), remove_roles=AsyncMock(), timeout=AsyncMock())


class CogCase(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        env.start()
        self.addCleanup(env.stop)

    def _handle(self, cog, event, guild, member, channel=None, *,
                dry_run=False, rules=None, locked=False, lock_raises=False):
        async def _run():
            if lock_raises:
                lock = AsyncMock(side_effect=RuntimeError("lock read failed"))
            else:
                lock = AsyncMock(return_value=locked)
            with patch("core.anti_nuke.is_guild_locked", new=lock):
                return await cog.handle_event(
                    event, guild, member, channel, dry_run=dry_run, rules=rules)
        return run(_run())

    def _cog(self, db):
        return Flows(SimpleNamespace(db=db))


# ---------------------------------------------------------------------------
# Loop attacks: self-trigger, ping-pong (R1, R2, R13)
# ---------------------------------------------------------------------------

class TestLoopAttacks(unittest.TestCase):
    def test_self_triggering_send_message_cannot_refire(self):
        # FLOW-P3A: message_created is now a real event, but the bot's
        # own output arriving bot/flow-originated is suppressed at the
        # dispatcher (R13/R27) — a send_message can never refire itself
        # through a content rule.
        ok, reason, _ = fc.validate_rule({
            "event_type": "message_created",
            "conditions": [{"kind": "content_contains", "literal": "meow"}],
            "actions": [{"kind": "send_message", "template": "meow {user}"}],
        })
        self.assertEqual((ok, reason), (True, "ok"))
        content_rule = make_rule(
            event_type="message_created",
            conditions=[{"kind": "content_contains", "literal": "meow"}],
            actions=[{"kind": "send_message", "template": "meow {user}"}])
        for spoof in ({"actor_is_bot": True},
                      {"origin": "bot"},
                      {"origin": "flow"}):
            decisions = decide(make_event(type="message_created", **spoof),
                               [content_rule])
            self.assertEqual(decisions[0]["outcome"], "suppressed_bot_origin")
        rule = make_rule(event_type="voice_join", conditions=[],
                         actions=[{"kind": "send_message",
                                   "template": "meow {user}"}])
        for spoof in ({"actor_is_bot": True},
                      {"origin": "bot"},
                      {"origin": "flow"}):
            decisions = decide(make_event(type="voice_join", **spoof), [rule])
            self.assertEqual(decisions[0]["outcome"], "suppressed_bot_origin")

    def test_ping_pong_cycle_static_and_runtime_backstops(self):
        # Static: with a hypothetical emitted-events map (future event
        # kinds), A -> B -> A and self-loops are detected at save time.
        emitted = {"grant_role": ("member_join",),
                   "revoke_role": ("level_up",)}
        rules = [
            {"id": "A", "event_type": "level_up",
             "actions": [{"kind": "grant_role"}]},
            {"id": "B", "event_type": "member_join",
             "actions": [{"kind": "revoke_role"}]},
            {"id": "S", "event_type": "level_up",
             "actions": [{"kind": "grant_role"}]},
        ]
        cycle = fc.find_cycle(rules, emitted_map=emitted)
        self.assertIsNotNone(cycle)
        self.assertIn("A", cycle)
        self.assertIn("B", cycle)
        self.assertEqual(fc.find_cycle([rules[2]],
                                       emitted_map={"grant_role": ("level_up",)}),
                         ["S", "S"])
        # Phase-1 map: no action emits a Phase-1 trigger (structural).
        self.assertIsNone(fc.find_cycle(rules))
        # Runtime backstops if a cycle is ever forced through: the second
        # hop of rule A in the same trace is a hard loop denial, and
        # depth beyond the cap denies regardless of the trace.
        first, visited = fc.dispatch_decisions(
            make_event(trace_id="pp"), [make_rule()],
            ctx_for=lambda r, a, e: ceiling_ctx(), limiter=fc.FlowLimiter())
        self.assertEqual(first[0]["outcome"], "executed")
        second, _ = fc.dispatch_decisions(
            make_event(trace_id="pp"), [make_rule()],
            ctx_for=lambda r, a, e: ceiling_ctx(), limiter=fc.FlowLimiter(),
            visited=visited)
        self.assertEqual((second[0]["outcome"], second[0]["reason"]),
                         ("denied_loop", "trace_reentry"))
        deep = decide(make_event(depth=fc.DEPTH_CAP + 1), [make_rule()])
        self.assertEqual(deep[0]["outcome"], "denied_depth")


# ---------------------------------------------------------------------------
# Privilege attacks: hierarchy trick, demoted author, maxed roles (R4-R6)
# ---------------------------------------------------------------------------

class TestPrivilegeAttacks(unittest.TestCase):
    def test_role_above_creator_or_bot_hierarchy_denied(self):
        action = {"kind": "grant_role", "role_id": ROLE_ID}
        # Role exactly at the creator's top: equal is not below -> denied.
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action,
                              ceiling_ctx(target_role_position=10)),
            "ceiling_owner_lost")
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action,
                              ceiling_ctx(target_role_position=25)),
            "ceiling_bot_lost")

    def test_demoted_author_without_manage_roles_denied(self):
        # R5 stale authority: author keeps the snapshotted roles (snapshot
        # subset passes) but lost ManageRoles/Administrator/gild-owner.
        # The grant/revoke ceiling must re-check the live permission.
        # FLOW7-CEILREASON: snapshot present + perm loss is the distinct
        # ceiling_owner_perm_lost (not the empty-snapshot owner_lost).
        for kind in ("grant_role", "revoke_role"):
            action = {"kind": kind, "role_id": ROLE_ID}
            self.assertEqual(
                fc.ceiling_denial(make_rule(), action,
                                  ceiling_ctx(owner_permissions=set())),
                "ceiling_owner_perm_lost", kind)
            self.assertEqual(
                fc.ceiling_denial(make_rule(), action,
                                  ceiling_ctx(owner_permissions={"moderate_members"})),
                "ceiling_owner_perm_lost", kind)

    def test_promotion_does_not_widen_to_elevated_role(self):
        # R6: even a guild-owner-promoted author can never grant an
        # elevated-permission role through a flow (forbidden tier).
        action = {"kind": "grant_role", "role_id": ELEVATED_ROLE_ID}
        ctx = ceiling_ctx(owner_is_guild_owner=True, owner_top_position=99,
                          target_role_permissions={"administrator"})
        self.assertEqual(fc.ceiling_denial(make_rule(), action, ctx),
                         "ceiling_role_elevated")

    def test_grant_to_member_who_already_holds_role_is_noop(self, ):
        guild = FakeGuild()
        actor = fake_member(roles=[guild._role])
        rule = make_rule()
        cog = Flows(SimpleNamespace(db=FakeFlowDB([rule])))

        async def _run():
            with patch.dict(os.environ, {"FLOW_ENABLED": "1"}), \
                    patch("core.anti_nuke.is_guild_locked",
                          new=AsyncMock(return_value=False)):
                return await cog.handle_event(make_event(), guild, actor,
                                              rules=[rule])
        decisions = run(_run())
        self.assertEqual(decisions[0]["outcome"], "executed")
        actor.add_roles.assert_not_awaited()  # no redundant Discord call


# ---------------------------------------------------------------------------
# Template injection (R7, R8, R17)
# ---------------------------------------------------------------------------

class TestTemplateAttacks(unittest.TestCase):
    def test_value_injection_mentions_newlines_controls_markdown(self):
        payload = ("@everyone @HERE <@&900000000000000010> <@900000000000000003>\n"
                   "line2\x00\x07\x1f\x7f *md* `code`")
        rendered = fc.render_template("welcome {user.name}!", {"user_name": payload})
        self.assertNotIn("@everyone", rendered)
        self.assertNotIn("@HERE", rendered)
        self.assertNotIn("\n", rendered)
        for control in ("\x00", "\x07", "\x1f", "\x7f"):
            self.assertNotIn(control, rendered)
        self.assertNotIn("<@&", rendered.replace("\\<", ""))  # markup escaped
        self.assertNotIn("<@", rendered.replace("\\<", ""))
        self.assertIn("\\*", rendered)      # markdown escaped

    def test_literal_template_mass_mention_neutralised(self):
        # Author-side literal text must not smuggle a mass ping either;
        # the executor's AllowedMentions is the backstop, not the design.
        rendered = fc.render_template("ping @everyone and @here now", {})
        self.assertNotIn("@everyone", rendered)
        self.assertNotIn("@here", rendered)
        self.assertIn("@\u200beveryone", rendered)

    def test_fake_variable_braces_in_values_stay_inert(self):
        rendered = fc.render_template("{user.name} reached {level}", {
            "user_name": "{{user.id}} {level} {cmdAdmin:ban x}", "level": 15,
        })
        self.assertEqual(rendered.count("{level}"), 1)  # only the name's literal
        self.assertIn("{cmdAdmin:ban x}", rendered)     # inert text, never parsed
        self.assertTrue(rendered.endswith("reached 15"))
        # Save-time layer still rejects unknown vars / stray braces in the
        # template itself.
        self.assertEqual(fc.validate_template("hi {cmdAdmin:ban x}")[1],
                         "unknown_template_var")
        self.assertEqual(fc.validate_template("hi {user")[1], "bad_template")

    def test_rendered_length_overflow_denied_at_fire(self):
        rule = make_rule(event_type="voice_join", conditions=[],
                         actions=[{"kind": "send_message",
                                   "template": "{user.name} {server.name} "
                                               + "x" * 1990}])
        event = make_event(type="voice_join", values={
            "user_name": "n" * 100, "server_name": "s" * 100,
            "user_id": ACTOR_ID, "channel_id": CHANNEL_ID, "level": 0})
        decisions = decide(event, [rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "rendered_too_long"))


# ---------------------------------------------------------------------------
# Dry-run side effects (R10-adjacent, §4.5)
# ---------------------------------------------------------------------------

class TestDryRunAttacks(CogCase):
    def test_dry_run_produces_no_discord_or_state_side_effect(self):
        guild = FakeGuild()
        actor = fake_member()
        rule = make_rule(actions=[{"kind": "grant_role",
                                   "role_id": ELEVATED_ROLE_ID}])
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        decisions = self._handle(cog, make_event(trace_id="dry"), guild, actor,
                                 dry_run=True, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "denied_ceiling")
        # RT3-13: a dry-run decision never requests suspension (live
        # ceiling loss still would; pinned in test_flows_redteam3).
        self.assertFalse(decisions[0]["suspend_rule"])
        actor.add_roles.assert_not_awaited()           # ...and dry-run must not act
        self.assertEqual(db.rules["rule-1"]["state"], "enabled")
        self.assertEqual(db.audit[-1]["outcome"], "denied_ceiling")

    def test_dry_run_then_live_fires_once(self):
        guild = FakeGuild()
        actor = fake_member()
        rule = make_rule()
        cog = self._cog(FakeFlowDB([rule]))
        dry = self._handle(cog, make_event(trace_id="d"), guild, actor,
                           dry_run=True, rules=[rule])
        self.assertEqual(dry[0]["outcome"], "dry_run")
        actor.add_roles.assert_not_awaited()
        live = self._handle(cog, make_event(trace_id="l"), guild, actor,
                            rules=[rule])
        self.assertEqual(live[0]["outcome"], "executed")
        actor.add_roles.assert_awaited_once()


# ---------------------------------------------------------------------------
# Flooding: buckets + breaker (R3, R9, R16)
# ---------------------------------------------------------------------------

class TestFloodAttacks(CogCase):
    def test_distinct_actor_flood_capped_by_rule_burst(self):
        limiter = fc.FlowLimiter(clock=lambda: 5000.0)
        rule = make_rule(event_type="voice_join", conditions=[],
                         actions=[{"kind": "send_message", "template": "x"}])
        executed = 0
        for i in range(fc.RULE_BURST + 15):
            event = make_event(type="voice_join", trace_id=f"f{i}",
                               actor_id=str(1000 + i))
            decisions, _ = fc.dispatch_decisions(
                event, [rule],
                ctx_for=lambda r, a, e: ceiling_ctx(), limiter=limiter)
            executed += decisions[0]["outcome"] == "executed"
        self.assertEqual(executed, fc.RULE_BURST)

    def test_same_actor_flap_single_send_then_breaker_suspends(self):
        guild = FakeGuild()
        actor = fake_member()
        channel = guild._channel
        rule = make_rule(event_type="voice_join", conditions=[],
                         actions=[{"kind": "send_message", "template": "meow"}])
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        outcomes = []
        for i in range(55):
            decisions = self._handle(
                cog, make_event(type="voice_join", trace_id=f"flap{i}"),
                guild, actor, channel, rules=[rule])
            outcomes.append(decisions[0]["outcome"])
        self.assertEqual(outcomes.count("executed"), 1)
        self.assertEqual(channel.send.await_count, 1)
        self.assertEqual(db.rules["rule-1"]["state"], "suspended")
        # Live loads now exclude the suspended rule entirely.
        after = self._handle(cog, make_event(type="voice_join", trace_id="x"),
                             guild, actor, channel)
        self.assertEqual(after, [])


# ---------------------------------------------------------------------------
# Deleted targets, cross-guild, kill switches, DM (R11, R12, R14)
# ---------------------------------------------------------------------------

class TestTargetAttacks(CogCase):
    def test_deleted_role_denied_no_call(self):
        guild = FakeGuild()
        actor = fake_member()
        rule = make_rule(actions=[{"kind": "grant_role",
                                   "role_id": "900000000000000099"}])
        cog = self._cog(FakeFlowDB([rule]))
        decisions = self._handle(cog, make_event(), guild, actor, rules=[rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "target_role_missing"))
        actor.add_roles.assert_not_awaited()

    def test_deleted_channel_denied_no_fallback_send(self):
        guild = FakeGuild()
        actor = fake_member()
        channel = guild._channel
        rule = make_rule(event_type="voice_join", conditions=[],
                         actions=[{"kind": "send_message", "template": "hi",
                                   "channel_id": FOREIGN_CHANNEL_ID}])
        cog = self._cog(FakeFlowDB([rule]))
        decisions = self._handle(cog, make_event(type="voice_join"), guild,
                                 actor, channel, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "denied_target")
        channel.send.assert_not_awaited()  # no silent fallback to event channel

    def test_cross_guild_rule_denied_in_dispatcher(self):
        rule = make_rule(guild_id=OTHER_GUILD_ID)
        decisions = decide(make_event(), [rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "cross_guild"))

    def test_kill_switches_block_execution(self):
        for kwargs, reason in (({"global_off": True}, "kill_switch_global"),
                               ({"guild_suspended": True}, "kill_switch_guild")):
            decisions = decide(make_event(), [make_rule()], **kwargs)
            self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                             ("denied_ceiling", reason))
        # Cog layer: per-guild env suspension.
        guild = FakeGuild()
        actor = fake_member()
        rule = make_rule()
        cog = self._cog(FakeFlowDB([rule]))
        with patch.dict(os.environ, {"FLOW_SUSPENDED_GUILDS": GUILD_ID}):
            decisions = self._handle(cog, make_event(), guild, actor,
                                     rules=[rule])
        self.assertEqual(decisions[0]["reason"], "kill_switch_guild")
        actor.add_roles.assert_not_awaited()
        # Suspended/disabled rule states never fire live.
        for state in ("suspended", "disabled", "draft"):
            self.assertEqual(
                decide(make_event(), [make_rule(state=state)]), [])

    def test_dm_event_never_fires(self):
        guild = FakeGuild()
        actor = fake_member()
        cog = self._cog(FakeFlowDB([make_rule()]))
        decisions = run(cog.handle_event(make_event(guild_id=None), None, actor))
        self.assertEqual(decisions, [])
        # Dispatcher backstop: a guild-bound rule cannot fire guild-less.
        decisions = decide(make_event(guild_id=None), [make_rule()])
        self.assertEqual(decisions[0]["reason"], "cross_guild")


# ---------------------------------------------------------------------------
# Timeout attacks: bot owner, higher hierarchy, guild owner, panic (R19)
# ---------------------------------------------------------------------------

class TestTimeoutAttacks(CogCase):
    def _timeout_rule(self):
        return make_rule(event_type="voice_leave", conditions=[],
                         actions=[{"kind": "timeout_member", "minutes": 30}])

    def test_timeout_higher_hierarchy_member_denied(self):
        action = {"kind": "timeout_member", "minutes": 30}
        # Target at the owner's own top (15 is above owner top 10; equal
        # also denies: only strictly-below is actionable by the owner).
        for top in (10, 15):
            self.assertEqual(
                fc.ceiling_denial(make_rule(), action,
                                  ceiling_ctx(target_member_top_position=top)),
                "ceiling_owner_lost", top)
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action,
                              ceiling_ctx(target_member_top_position=20)),
            "ceiling_bot_lost")
        # End to end: high-hierarchy actor leaving voice is not timed out
        # by a non-owner moderator's rule (creator top=10 < actor top=15).
        # (A guild-owner creator legitimately bypasses the owner check,
        # exactly like normal commands.)
        guild = FakeGuild()
        moderator = guild.add_member(SimpleNamespace(
            id=900000000000000050, bot=False, display_name="Mod",
            top_role=SimpleNamespace(position=10), roles=[guild._role],
            guild_permissions=perms(manage_roles=True, moderate_members=True)))
        actor = fake_member(top=15)
        rule = self._timeout_rule()
        rule["created_by"] = str(moderator.id)
        rule["owner_role_ids_snapshot"] = [ROLE_ID]
        cog = self._cog(FakeFlowDB([rule]))
        decisions = self._handle(cog, make_event(type="voice_leave"), guild,
                                 actor, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "denied_ceiling")
        actor.timeout.assert_not_awaited()

    def test_timeout_bot_owner_denied(self):
        action = {"kind": "timeout_member", "minutes": 30}
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action,
                              ceiling_ctx(target_is_bot_owner=True)),
            "target_bot_owner")
        guild = FakeGuild()
        actor = fake_member(member_id=BOT_OWNER_ID)
        rule = self._timeout_rule()
        cog = self._cog(FakeFlowDB([rule]))
        with patch.dict(os.environ, {"OWNER_ID": BOT_OWNER_ID}):
            decisions = self._handle(cog, make_event(type="voice_leave"),
                                     guild, actor, rules=[rule])
        self.assertEqual(decisions[0]["reason"], "target_bot_owner")
        actor.timeout.assert_not_awaited()

    def test_timeout_guild_owner_denied(self):
        guild = FakeGuild()
        guild._owner.timeout = AsyncMock()
        rule = self._timeout_rule()
        cog = self._cog(FakeFlowDB([rule]))
        decisions = self._handle(cog, make_event(type="voice_leave"), guild,
                                 guild._owner, rules=[rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "target_guild_owner"))
        guild._owner.timeout.assert_not_awaited()

    def test_timeout_panic_unknown_fails_closed_in_cog(self):
        guild = FakeGuild()
        actor = fake_member()
        rule = self._timeout_rule()
        cog = self._cog(FakeFlowDB([rule]))
        decisions = self._handle(cog, make_event(type="voice_leave"), guild,
                                 actor, rules=[rule], lock_raises=True)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "panic_locked"))
        actor.timeout.assert_not_awaited()


# ---------------------------------------------------------------------------
# Concurrency race + send-mention discipline under injection (R16, R7)
# ---------------------------------------------------------------------------

class TestRaceAttacks(CogCase):
    def test_concurrent_triggers_fire_exactly_once(self):
        guild = FakeGuild()
        actor = fake_member()
        rule = make_rule()
        cog = self._cog(FakeFlowDB([rule]))

        async def _race():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                return await asyncio.gather(
                    cog.handle_event(make_event(trace_id="c1"), guild, actor,
                                     rules=[rule]),
                    cog.handle_event(make_event(trace_id="c2"), guild, actor,
                                     rules=[rule]),
                )

        results = run(_race())
        outcomes = sorted(r[0]["outcome"] for r in results)
        self.assertEqual(outcomes, ["denied_rate", "executed"])
        actor.add_roles.assert_awaited_once()

    def test_send_under_injection_carries_mentions_off(self):
        guild = FakeGuild()
        actor = fake_member(name="@everyone <@&900000000000000010>")
        channel = guild._channel
        rule = make_rule(event_type="voice_join", conditions=[],
                         actions=[{"kind": "send_message",
                                   "template": "welcome {user.name}"}])
        cog = self._cog(FakeFlowDB([rule]))
        event = make_event(type="voice_join", values={
            "user_id": ACTOR_ID, "user_name": actor.display_name,
            "server_name": "Server", "channel_id": CHANNEL_ID, "level": 0})
        decisions = self._handle(cog, event, guild, actor, channel,
                                 rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        kwargs = channel.send.await_args.kwargs
        self.assertFalse(kwargs["allowed_mentions"].everyone)
        self.assertFalse(kwargs["allowed_mentions"].users)
        self.assertFalse(kwargs["allowed_mentions"].roles)
        self.assertNotIn("@everyone", kwargs["content"])
        # Mention markup survives only in backslash-escaped (inert) form.
        self.assertNotIn("<@", kwargs["content"].replace("\\<", ""))


# ---------------------------------------------------------------------------
# Management-surface injection probes (parser layer)
# ---------------------------------------------------------------------------

class TestParserAttacks(unittest.TestCase):
    def test_parser_rejects_invoke_and_spoofed_targets(self):
        # FLOW-P3 3C: the invoke grammar needs a registry key=; a bare
        # say= segment is free text, never argv, and still rejects.
        data, err = parse_add_rest(
            "X | on=voice_join | action=invoke_command say=meow",
            guild_id=GUILD_ID)
        self.assertIsNone(data)
        self.assertEqual(err, "bad_invoke")
        for bad in ("@everyone", "<@everyone>", "here"):
            data, err = parse_add_rest(
                f"X | on=level_up | action=grant_role role={bad}",
                guild_id=GUILD_ID)
            self.assertIsNone(data, bad)
        # Timeout minutes beyond the cap are rejected: at parse time
        # with the arg-specific bad_minutes (persona2), and by core
        # validation (bad_action_params) for programmatic rules.
        data, err = parse_add_rest(
            "X | on=voice_leave | action=timeout minutes=9999",
            guild_id=GUILD_ID)
        self.assertIsNone(data)
        self.assertEqual(err, "bad_minutes")
        ok, reason, _ = fc.validate_rule({
            "name": "X", "event_type": "voice_leave", "conditions": [],
            "actions": [{"kind": "timeout_member", "minutes": 9999}],
        })
        self.assertEqual((ok, reason), (False, "bad_action_params"))


if __name__ == "__main__":
    unittest.main()
