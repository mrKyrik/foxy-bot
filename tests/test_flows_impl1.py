"""FLOW-IMPL-1 logic flows (Phase 1) pin tests.

Scope: closed validation (events/actions/conditions/templates),
single-pass template rendering, permission ceiling (RES-1 §4.1),
loop/depth/trace guards (§4.2), rate limits + breakers (§4.3),
kill switches (§4.8), dry-run lifecycle (§4.5), audit rows (§4.7),
the three owner examples end to end through the cog executor
(level 15 -> role, voice join -> bot message, voice leave ->
capped timeout), the f.akis management surface grammar and gate,
emission hooks in the host listeners, the _ensure store pattern,
and 5-language locale parity for the flows keys.
"""
import asyncio
import json
import logging
import os
import re
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

import discord  # noqa: E402

from Commands.flows import Flows, parse_add_rest  # noqa: E402
from core import flows as fc  # noqa: E402
from core.database import Database  # noqa: E402


def run(coro):
    return asyncio.run(coro)


GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
ROLE_ID = "900000000000000010"
ELEVATED_ROLE_ID = "900000000000000011"
CHANNEL_ID = "900000000000000020"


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
        # FLOW-NIGHT-2 F2: timeout ceiling now requires these fields.
        "target_member_top_position": 3,
        "target_is_bot_owner": False,
        "target_is_guild_owner": False,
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
        "id": "rule-1", "name": "Level 15 reward", "event_type": "level_up",
        "conditions": [{"kind": "level_at_least", "level": 15}],
        "actions": [{"kind": "grant_role", "role_id": ROLE_ID}],
        "state": "enabled", "created_by": OWNER_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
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
# Validation (deny by absence)
# ---------------------------------------------------------------------------

class TestValidation(unittest.TestCase):
    def test_owner_level_rule_validates(self):
        ok, reason, norm = fc.validate_rule({
            "event_type": "level_up",
            "conditions": [{"kind": "level_at_least", "level": 15}],
            "actions": [{"kind": "grant_role", "role_id": ROLE_ID}],
        })
        self.assertTrue(ok, reason)
        self.assertEqual(norm["actions"][0]["kind"], "grant_role")

    def test_unknown_event_and_action_rejected(self):
        ok, reason, _ = fc.validate_rule({
            "event_type": "message_edited",
            "actions": [{"kind": "send_message", "template": "hi"}],
        })
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_event")
        ok, reason, _ = fc.validate_rule({
            "event_type": "voice_join",
            "actions": [{"kind": "invoke_command", "command": "say meow"}],
        })
        # FLOW-P3 3C: invoke_command exists now, but a bare command
        # string is never argv — the closed registry key is required.
        self.assertFalse(ok)
        self.assertEqual(reason, "invoke_not_allowlisted")

    def test_caps_on_actions_and_conditions(self):
        ok, reason, _ = fc.validate_rule({
            "event_type": "voice_join",
            "actions": [{"kind": "grant_role", "role_id": ROLE_ID}] * 4,
        })
        self.assertEqual((ok, reason), (False, "too_many_actions"))
        ok, reason, _ = fc.validate_rule({
            "event_type": "voice_join",
            "conditions": [{"kind": "level_at_least", "level": 1}] * 4,
            "actions": [{"kind": "send_message", "template": "hi"}],
        })
        self.assertEqual((ok, reason), (False, "too_many_conditions"))

    def test_template_validation(self):
        self.assertEqual(fc.validate_template("hi {user} at {server.name}"), (True, "ok"))
        self.assertEqual(fc.validate_template("hi {cmdAdmin:ban x}")[1], "unknown_template_var")
        self.assertEqual(fc.validate_template("hi {user")[1], "bad_template")
        self.assertEqual(fc.validate_template("x" * 2001)[1], "template_too_long")
        self.assertEqual(fc.validate_template("   ")[1], "bad_template")

    def test_timeout_minutes_bounds(self):
        for minutes, expected in ((0, False), (61, False), (60, True), (30, True)):
            ok, reason, _ = fc.validate_rule({
                "event_type": "voice_leave",
                "actions": [{"kind": "timeout_member", "minutes": minutes}],
            })
            self.assertEqual(ok, expected, (minutes, reason))


# ---------------------------------------------------------------------------
# Template rendering (single-pass, escaped, mention-safe)
# ---------------------------------------------------------------------------

class TestRender(unittest.TestCase):
    def test_single_pass_never_reparses_values(self):
        rendered = fc.render_template("{user.name} reached {level}", {
            "user_name": "{level}", "level": 15,
        })
        self.assertEqual(rendered, "{level} reached 15")

    def test_mass_mention_and_markdown_escaped(self):
        rendered = fc.render_template("{user.name}", {
            "user_name": "@everyone *boom*\nsecond line",
        })
        self.assertNotIn("@everyone", rendered)
        self.assertIn("@\u200beveryone", rendered)
        self.assertNotIn("\n", rendered)
        self.assertIn("\\*", rendered)

    def test_mention_variables_and_unknown(self):
        rendered = fc.render_template("{user} {channel} {nope}", {
            "user_id": ACTOR_ID, "channel_id": CHANNEL_ID,
        })
        self.assertEqual(rendered, f"<@{ACTOR_ID}> <#{CHANNEL_ID}> ")

    def test_rendered_length_recheck(self):
        rendered = fc.render_template("{user.name}" + "x" * 1995, {"user_name": "n" * 100})
        self.assertTrue(fc.rendered_too_long(rendered))


# ---------------------------------------------------------------------------
# Conditions
# ---------------------------------------------------------------------------

class TestConditions(unittest.TestCase):
    def test_level_crossing_semantics(self):
        cond = {"kind": "level_at_least", "level": 15}
        self.assertTrue(fc.condition_matches(cond, make_event(level=15, old_level=14)))
        self.assertTrue(fc.condition_matches(cond, make_event(level=16, old_level=14)))
        self.assertFalse(fc.condition_matches(cond, make_event(level=16, old_level=15)))
        self.assertFalse(fc.condition_matches(cond, make_event(level=14, old_level=13)))

    def test_role_and_channel_conditions(self):
        ev = make_event(actor_role_ids={ROLE_ID})
        self.assertTrue(fc.condition_matches(
            {"kind": "actor_has_role", "role_id": ROLE_ID}, ev))
        self.assertFalse(fc.condition_matches(
            {"kind": "actor_lacks_role", "role_id": ROLE_ID}, ev))
        self.assertTrue(fc.condition_matches(
            {"kind": "channel_is", "channel_id": CHANNEL_ID}, ev))
        self.assertFalse(fc.condition_matches(
            {"kind": "channel_is", "channel_id": "123"}, ev))


# ---------------------------------------------------------------------------
# Permission ceiling
# ---------------------------------------------------------------------------

class TestCeiling(unittest.TestCase):
    def test_grant_ok_and_elevated_role_denied(self):
        action = {"kind": "grant_role", "role_id": ROLE_ID}
        self.assertIsNone(fc.ceiling_denial(make_rule(), action, ceiling_ctx()))
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action,
                              ceiling_ctx(target_role_permissions={"administrator"})),
            "ceiling_role_elevated")

    def test_role_above_owner_or_bot_denied(self):
        action = {"kind": "grant_role", "role_id": ROLE_ID}
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action, ceiling_ctx(target_role_position=10)),
            "ceiling_owner_lost")
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action, ceiling_ctx(target_role_position=20)),
            "ceiling_bot_lost")

    def test_owner_lost_and_snapshot_loss_denied(self):
        action = {"kind": "grant_role", "role_id": ROLE_ID}
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action, ceiling_ctx(owner_is_member=False)),
            "ceiling_owner_lost")
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action, ceiling_ctx(owner_role_ids=set())),
            "ceiling_owner_lost")

    def test_timeout_requires_owner_moderate_and_unlocked_panic(self):
        action = {"kind": "timeout_member", "minutes": 30}
        self.assertIsNone(fc.ceiling_denial(make_rule(), action, ceiling_ctx()))
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action,
                              ceiling_ctx(owner_permissions={"manage_roles"})),
            "ceiling_owner_perm_lost")
        # Unknown lock state fails closed for punitive actions.
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action, ceiling_ctx(panic_locked=None)),
            "panic_locked")
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action, ceiling_ctx(panic_locked=True)),
            "panic_locked")

    def test_send_requires_bot_channel_permissions(self):
        action = {"kind": "send_message", "template": "hi"}
        self.assertEqual(
            fc.ceiling_denial(make_rule(), action, ceiling_ctx(bot_permissions=set())),
            "ceiling_bot_lost")


# ---------------------------------------------------------------------------
# Dispatcher guards
# ---------------------------------------------------------------------------

class TestDispatcher(unittest.TestCase):
    def test_bot_origin_suppressed(self):
        decisions = decide(make_event(actor_is_bot=True), [make_rule()])
        self.assertEqual(decisions[0]["outcome"], "suppressed_bot_origin")

    def test_depth_cap_denied(self):
        decisions = decide(make_event(depth=fc.DEPTH_CAP + 1), [make_rule()])
        self.assertEqual(decisions[0]["outcome"], "denied_depth")
        self.assertEqual(decisions[0]["reason"], "depth_exceeded")

    def test_trace_reentry_denied_loop(self):
        first, visited = fc.dispatch_decisions(
            make_event(), [make_rule()],
            ctx_for=lambda r, a, e: ceiling_ctx(), limiter=fc.FlowLimiter())
        self.assertEqual(first[0]["outcome"], "executed")
        second, _ = fc.dispatch_decisions(
            make_event(), [make_rule()],
            ctx_for=lambda r, a, e: ceiling_ctx(), limiter=fc.FlowLimiter(),
            visited=visited)
        self.assertEqual(second[0]["outcome"], "denied_loop")

    def test_kill_switches_deny(self):
        decisions = decide(make_event(), [make_rule()], global_off=True)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "kill_switch_global"))
        decisions = decide(make_event(), [make_rule()], guild_suspended=True)
        self.assertEqual(decisions[0]["reason"], "kill_switch_guild")

    def test_unknown_action_denied_not_allowlisted(self):
        rule = make_rule(actions=[{"kind": "ban_member"}])
        decisions = decide(make_event(), [rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "action_not_allowlisted"))

    def test_guild_owner_target_denied(self):
        decisions = decide(make_event(), [make_rule()],
                           ctx_for=lambda r, a, e: ceiling_ctx(target_is_guild_owner=True))
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "target_guild_owner"))

    # persona-p4 S09: add_reaction reacts to the owner's *message*; it
    # never mutates the owner member, so the guild-owner guard must not
    # deny it (selam-reaction on an owner-authored message). The same
    # logic exempts the channel sends (their target is a channel, not
    # the actor). Member-mutating kinds stay denied — pinned below and
    # by test_guild_owner_target_denied / test_timeout_guild_owner_denied.
    def _owner_ctx(self, **overrides):
        base = {
            "target_is_guild_owner": True,
            "owner_permissions": {"manage_roles", "moderate_members",
                                  "manage_nicknames", "add_reactions"},
            "bot_permissions": {"manage_roles", "moderate_members",
                                "manage_nicknames", "add_reactions",
                                "send_messages", "view_channel",
                                "embed_links"},
        }
        base.update(overrides)
        return ceiling_ctx(**base)

    def test_add_reaction_on_guild_owner_message_passes(self):
        rule = make_rule(
            event_type="message_created", conditions=[],
            actions=[{"kind": "add_reaction", "emoji": "👋"}])
        event = make_event(type="message_created",
                           message_id="900000000000000099")
        for dry_run, expected in ((False, "executed"), (True, "dry_run")):
            # dry-run parity: same verdict live and in dry-run.
            decisions = decide(event, [rule], dry_run=dry_run,
                               ctx_for=lambda r, a, e: self._owner_ctx())
            self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                             (expected, "ok"))

    def test_send_kinds_on_guild_owner_actor_pass(self):
        # send_message/send_embed target a channel, not the actor
        # member: verified exempt alongside add_reaction (web ctx sets
        # target_is_guild_owner from the actor for every kind).
        for action in ({"kind": "send_message", "template": "hi {user}"},
                       {"kind": "send_embed", "title": "hi",
                        "description": "body"}):
            rule = make_rule(event_type="message_created", conditions=[],
                             actions=[action])
            decisions = decide(make_event(type="message_created"), [rule],
                               ctx_for=lambda r, a, e: self._owner_ctx())
            self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                             ("executed", "ok"), action)

    def test_guild_owner_mutating_kinds_still_denied(self):
        mutating = [
            {"kind": "grant_role", "role_id": ROLE_ID},
            {"kind": "revoke_role", "role_id": ROLE_ID},
            {"kind": "timeout_member", "minutes": 30},
            {"kind": "untimeout_member"},
            {"kind": "set_nickname", "template": "Nick {user}"},
            # Ledger-crediting rewards mutate the target's records and
            # were never exempted; pin them with the mutating kinds.
            {"kind": "grant_xp", "amount": 10},
            {"kind": "grant_coins", "amount": 10},
        ]
        for action in mutating:
            with self.subTest(kind=action["kind"]):
                rule = make_rule(actions=[action])
                for dry_run in (False, True):
                    decisions = decide(
                        make_event(), [rule], dry_run=dry_run,
                        ctx_for=lambda r, a, e: self._owner_ctx())
                    self.assertEqual(
                        (decisions[0]["outcome"], decisions[0]["reason"]),
                        ("denied_target", "target_guild_owner"))

    def test_per_event_rule_cap(self):
        rules = [make_rule(id=f"r{i}") for i in range(7)]
        decisions = decide(make_event(), rules)
        outcomes = [d["outcome"] for d in decisions]
        self.assertEqual(outcomes.count("executed"), fc.MAX_RULES_PER_EVENT)
        self.assertIn("queue_full", outcomes)

    def test_multi_action_rule_both_actions_survive_rate_check(self):
        # Regression pin: rate budget is spent once per rule, so the
        # second action is not denied by the first action's stamp.
        rule = make_rule(actions=[
            {"kind": "grant_role", "role_id": ROLE_ID},
            {"kind": "send_message", "template": "hi {user}"},
        ])
        decisions = decide(make_event(), [rule])
        self.assertEqual([d["outcome"] for d in decisions], ["executed", "executed"])

    def test_actor_interval_rate_limit(self):
        limiter = fc.FlowLimiter()
        first = decide(make_event(trace_id="t1"), [make_rule()], limiter=limiter)
        second = decide(make_event(trace_id="t2"), [make_rule()], limiter=limiter)
        self.assertEqual(first[0]["outcome"], "executed")
        self.assertEqual((second[0]["outcome"], second[0]["reason"]),
                         ("denied_rate", "rate_rule_actor"))
        other = decide(make_event(trace_id="t3", actor_id="999"), [make_rule()],
                       limiter=limiter)
        self.assertEqual(other[0]["outcome"], "executed")

    def test_timeout_actor_floor_is_one_hour(self):
        now = [1000.0]
        limiter = fc.FlowLimiter(clock=lambda: now[0])
        rule = make_rule(event_type="voice_leave", conditions=[],
                         actions=[{"kind": "timeout_member", "minutes": 30}])
        ev = make_event(type="voice_leave", trace_id="x1")
        self.assertEqual(decide(ev, [rule], limiter=limiter)[0]["outcome"], "executed")
        now[0] += 1800  # 30 min later: inside the 1h timeout floor
        self.assertEqual(decide(make_event(type="voice_leave", trace_id="x2"),
                                [rule], limiter=limiter)[0]["reason"], "rate_rule_actor")
        now[0] += 1801  # past 1h
        self.assertEqual(decide(make_event(type="voice_leave", trace_id="x3"),
                                [rule], limiter=limiter)[0]["outcome"], "executed")

    def test_bot_initiated_leave_never_times_out(self):
        rule = make_rule(event_type="voice_leave", conditions=[],
                         actions=[{"kind": "timeout_member", "minutes": 30}])
        decisions = decide(make_event(type="voice_leave", bot_initiated=True), [rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "bot_initiated_leave"))

    def test_daily_cap_denied(self):
        decisions = decide(make_event(), [make_rule()],
                           daily_count=fc.DAILY_GUILD_CAP)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_rate", "daily_guild_cap"))


# ---------------------------------------------------------------------------
# Limiter / breakers / lifecycle / cycle check / kill-switch env
# ---------------------------------------------------------------------------

class TestLimiterBreakerLifecycle(unittest.TestCase):
    def test_dry_run_peek_does_not_consume(self):
        limiter = fc.FlowLimiter()
        allowed, _ = limiter.check(guild_id=GUILD_ID, rule_id="r", actor_id=ACTOR_ID,
                                   consume=False)
        self.assertTrue(allowed)
        allowed, reason = limiter.check(guild_id=GUILD_ID, rule_id="r", actor_id=ACTOR_ID)
        self.assertTrue(allowed, reason)

    def test_breakers_trip(self):
        breakers = fc.BreakerTracker(clock=lambda: 1000.0)
        for _ in range(fc.DENIAL_BREAKER_COUNT - 1):
            self.assertFalse(breakers.record_denial("r"))
        self.assertTrue(breakers.record_denial("r"))
        errors = fc.BreakerTracker()
        for _ in range(fc.ERROR_BREAKER_COUNT - 1):
            self.assertFalse(errors.record_error("r"))
        self.assertTrue(errors.record_error("r"))
        self.assertFalse(errors.record_error("r", success=True))

    def test_can_enable_requires_dry_run_for_l1(self):
        rule = make_rule(state="testing")
        self.assertEqual(fc.can_enable(rule, dry_runs_for_version=0)[1], "dry_run_required")
        self.assertTrue(fc.can_enable(rule, dry_runs_for_version=1)[0])
        self.assertEqual(fc.can_enable(make_rule(state="draft"),
                                       dry_runs_for_version=5)[1], "not_tested")
        l0 = make_rule(state="testing", actions=[{"kind": "send_message", "template": "hi"}])
        # RT3-04: a _l0_bypass flag inside the rule dict must not
        # self-grant; only the explicit caller argument bypasses.
        self.assertFalse(fc.can_enable({**l0, "_l0_bypass": True},
                                       dry_runs_for_version=0)[0])
        self.assertTrue(fc.can_enable(l0, dry_runs_for_version=0,
                                      allow_l0_bypass=True)[0])
        self.assertFalse(fc.can_enable(l0, dry_runs_for_version=0)[0])

    def test_edit_returns_enabled_rule_to_testing(self):
        self.assertEqual(fc.edited_rule_state(
            {"state": "enabled", "version": "v1"}, "v2"), "testing")
        self.assertEqual(fc.edited_rule_state(
            {"state": "enabled", "version": "v1"}, "v1"), "enabled")

    def test_cycle_detection_with_emitted_map(self):
        rules = [{"id": "a", "event_type": "level_up",
                  "actions": [{"kind": "grant_role"}]}]
        emitted = {"grant_role": ("level_up",)}
        cycle = fc.find_cycle(rules, emitted_map=emitted)
        self.assertEqual(cycle, ["a", "a"])
        self.assertIsNone(fc.find_cycle(rules))  # Phase-1 map: no emission

    def test_global_kill_switch_default_off(self):
        self.assertTrue(fc.global_kill_switch_active({}))
        self.assertTrue(fc.global_kill_switch_active({"FLOW_ENABLED": "0"}))
        self.assertFalse(fc.global_kill_switch_active({"FLOW_ENABLED": "1"}))
        self.assertFalse(fc.global_kill_switch_active({"FLOW_ENABLED": "true"}))


# ---------------------------------------------------------------------------
# Cog executor end-to-end (owner examples + dry-run + audit)
# ---------------------------------------------------------------------------

class FakeFlowDB:
    def __init__(self, rules=()):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.audit = []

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


class FakeChannel:
    def __init__(self, channel_id=CHANNEL_ID):
        self.id = int(channel_id)
        self.name = "general"
        self.send = AsyncMock()


class FakeGuild:
    def __init__(self, *, elevated=False, owner_moderate=True):
        self.id = int(GUILD_ID)
        self.name = "Server"
        self.owner_id = int(OWNER_ID)
        self._role = SimpleNamespace(
            id=int(ROLE_ID), position=5,
            permissions=perms(administrator=elevated))
        self._elevated_role = SimpleNamespace(
            id=int(ELEVATED_ROLE_ID), position=5,
            permissions=perms(administrator=True))
        self._channel = FakeChannel()
        self._owner = SimpleNamespace(
            id=int(OWNER_ID), top_role=SimpleNamespace(position=10),
            roles=[self._role],
            guild_permissions=perms(
                manage_guild=True, manage_roles=True,
                moderate_members=owner_moderate))
        self.me = SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(manage_roles=True, moderate_members=True,
                                    send_messages=True, view_channel=True))
        self._owner_ref = self._owner
        self._actor = SimpleNamespace(
            id=int(ACTOR_ID), bot=False, display_name="Actor", roles=[],
            top_role=SimpleNamespace(position=1))
        self._channel.permissions_for = lambda member: perms(
            send_messages=True, view_channel=True)

    def get_member(self, member_id):
        if str(member_id) == OWNER_ID:
            return self._owner
        if str(member_id) == ACTOR_ID:
            return self._actor
        return None

    def get_role(self, role_id):
        return {ROLE_ID: self._role, ELEVATED_ROLE_ID: self._elevated_role}.get(str(role_id))

    def get_channel(self, channel_id):
        return self._channel if str(channel_id) == CHANNEL_ID else None


def fake_actor():
    return SimpleNamespace(
        id=int(ACTOR_ID), bot=False, display_name="Actor", roles=[],
        # FLOW-NIGHT-2 F2: cog reads member.top_role for the timeout gate.
        top_role=SimpleNamespace(position=3),
        add_roles=AsyncMock(), remove_roles=AsyncMock(), timeout=AsyncMock())


class TestCogExecutor(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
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

    def test_level15_grants_role_and_audits(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule()
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        decisions = self._handle(cog, make_event(), guild, actor, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        actor.add_roles.assert_awaited_once()
        self.assertEqual(len(db.audit), 1)
        self.assertEqual(db.audit[0]["outcome"], "executed")
        self.assertEqual(db.audit[0]["rule_id"], "rule-1")
        self.assertEqual(db.audit[0]["action_kind"], "grant_role")

    def test_level_past_threshold_does_not_refire(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule()
        cog = self._cog(FakeFlowDB([rule]))
        decisions = self._handle(
            cog, make_event(level=16, old_level=15), guild, actor, rules=[rule])
        self.assertEqual(decisions, [])
        actor.add_roles.assert_not_awaited()

    def test_voice_join_sends_bot_message_without_mentions(self):
        guild = FakeGuild()
        actor = fake_actor()
        channel = guild._channel
        rule = make_rule(
            event_type="voice_join", conditions=[],
            actions=[{"kind": "send_message", "template": "meow {user} in {channel}"}])
        cog = self._cog(FakeFlowDB([rule]))
        event = make_event(type="voice_join", level=0, old_level=0)
        decisions = self._handle(cog, event, guild, actor, channel, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        channel.send.assert_awaited_once()
        kwargs = channel.send.await_args.kwargs
        self.assertFalse(kwargs["allowed_mentions"].everyone)
        self.assertFalse(kwargs["allowed_mentions"].users)
        self.assertFalse(kwargs["allowed_mentions"].roles)
        self.assertIn("meow", kwargs["content"])

    def test_voice_leave_timeout_when_ceiling_allows(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule(event_type="voice_leave", conditions=[],
                         actions=[{"kind": "timeout_member", "minutes": 30}])
        cog = self._cog(FakeFlowDB([rule]))
        event = make_event(type="voice_leave", level=0, old_level=0)
        decisions = self._handle(cog, event, guild, actor, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        actor.timeout.assert_awaited_once()

    def test_voice_leave_timeout_denied_without_owner_moderate(self):
        guild = FakeGuild(owner_moderate=False)
        guild.owner_id = 900000000000000099  # rule owner is not the guild owner here
        actor = fake_actor()
        rule = make_rule(event_type="voice_leave", conditions=[],
                         actions=[{"kind": "timeout_member", "minutes": 30}])
        cog = self._cog(FakeFlowDB([rule]))
        event = make_event(type="voice_leave", level=0, old_level=0)
        decisions = self._handle(cog, event, guild, actor, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "denied_ceiling")
        actor.timeout.assert_not_awaited()

    def test_elevated_role_grant_denied_at_fire(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule(actions=[{"kind": "grant_role", "role_id": ELEVATED_ROLE_ID}])
        cog = self._cog(FakeFlowDB([rule]))
        decisions = self._handle(cog, make_event(), guild, actor, rules=[rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "ceiling_role_elevated"))
        actor.add_roles.assert_not_awaited()

    def test_dry_run_executes_nothing_and_does_not_throttle_live(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule()
        db = FakeFlowDB([rule])
        cog = self._cog(db)
        dry = self._handle(cog, make_event(trace_id="dry"), guild, actor,
                           dry_run=True, rules=[rule])
        self.assertEqual(dry[0]["outcome"], "dry_run")
        actor.add_roles.assert_not_awaited()
        self.assertEqual(db.audit[0]["outcome"], "dry_run")
        live = self._handle(cog, make_event(trace_id="live"), guild, actor,
                            rules=[rule])
        self.assertEqual(live[0]["outcome"], "executed")
        actor.add_roles.assert_awaited_once()

    def test_global_kill_switch_blocks_execution(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule()
        cog = self._cog(FakeFlowDB([rule]))
        with patch.dict(os.environ, {"FLOW_ENABLED": ""}, clear=True):
            decisions = self._handle(cog, make_event(), guild, actor, rules=[rule])
        self.assertEqual(decisions[0]["reason"], "kill_switch_global")
        actor.add_roles.assert_not_awaited()


# ---------------------------------------------------------------------------
# Management surface grammar + gate
# ---------------------------------------------------------------------------

class TestManagementSurface(unittest.TestCase):
    def test_parse_owner_examples(self):
        data, err = parse_add_rest(
            f"L15 | on=level_up | min_level=15 | action=grant_role role=<@&{ROLE_ID}>",
            guild_id=GUILD_ID)
        self.assertEqual(err, "")
        self.assertEqual(data["event_type"], "level_up")
        self.assertEqual(data["conditions"][0]["level"], 15)

        data, err = parse_add_rest(
            f"Meow | on=voice_join | action=send_message channel=<#{CHANNEL_ID}> text=meow {{user}}",
            guild_id=GUILD_ID)
        self.assertEqual(err, "")
        self.assertIn("meow", data["actions"][0]["template"])

        data, err = parse_add_rest(
            "Bye | on=voice_leave | action=timeout minutes=30", guild_id=GUILD_ID)
        self.assertEqual(err, "")
        self.assertEqual(data["actions"][0]["kind"], "timeout_member")

    def test_parse_rejects_unregistered_invoke_and_bad_role(self):
        # FLOW-P3 3C: invoke grammar exists (key=<registry key>), but a
        # free-text `say=` segment is not argv and still rejects.
        data, err = parse_add_rest(
            "X | on=voice_join | action=invoke_command say=meow", guild_id=GUILD_ID)
        self.assertIsNone(data)
        self.assertEqual(err, "bad_invoke")
        data, err = parse_add_rest(
            "X | on=level_up | action=grant_role role=@everyone", guild_id=GUILD_ID)
        self.assertIsNone(data)

    def test_manager_gate(self):
        cog = Flows(SimpleNamespace(db=None))

        async def _check(author_perms, guild_present=True):
            sent = []
            ctx = SimpleNamespace(
                guild=FakeGuild() if guild_present else None,
                author=SimpleNamespace(id=1, guild_permissions=author_perms),
                bot=SimpleNamespace(db=None),
                send=AsyncMock(side_effect=lambda *a, **k: sent.append(a)))
            allowed = await cog._require_manager(ctx)
            return allowed, sent

        allowed, sent = run(_check(perms(manage_guild=True)))
        self.assertTrue(allowed)
        allowed, sent = run(_check(perms(manage_guild=False)))
        self.assertFalse(allowed)
        self.assertTrue(sent)
        allowed, _ = run(_check(perms(manage_guild=True), guild_present=False))
        self.assertFalse(allowed)


# ---------------------------------------------------------------------------
# Store _ensure, emission hooks, locales
# ---------------------------------------------------------------------------

class TestStoreHooksLocales(unittest.TestCase):
    def test_ensure_flow_tables_idempotent_and_never_raises(self):
        db = Database.__new__(Database)
        ddls = []

        async def fake_execute(ddl, *args):
            ddls.append(ddl)
            if "flow_executions" in ddl:
                raise RuntimeError("ORA-00955: name is already used")
            return SimpleNamespace(rowcount=0)

        db.execute = fake_execute
        logging.disable(logging.CRITICAL)
        try:
            run(db._ensure_flow_tables())
        finally:
            logging.disable(logging.NOTSET)
        self.assertEqual(len(ddls), 10)  # 7 tables + 1 ALTER + 2 FLOW-LOAD indexes
        self.assertTrue(any("CREATE TABLE flow_rules" in d for d in ddls))
        self.assertTrue(any("CREATE TABLE flow_executions" in d for d in ddls))
        self.assertTrue(any("CREATE TABLE flow_reward_ledger" in d for d in ddls))
        self.assertTrue(any("CREATE TABLE flow_rule_graphs" in d for d in ddls))
        self.assertTrue(any("CREATE TABLE flow_guard_state" in d for d in ddls))
        # FLOW-P3 3C: per-guild invoke grants table + audit column ALTER.
        self.assertTrue(any("CREATE TABLE flow_command_allowlist" in d for d in ddls))
        # Voice-time persistence table (additive; PK in TABLE_PRIMARY_KEYS).
        self.assertTrue(any("CREATE TABLE flow_voice_day_totals" in d for d in ddls))
        self.assertTrue(any("ALTER TABLE flow_executions ADD (flow_command_key" in d for d in ddls))
        self.assertTrue(any("CREATE INDEX ix_flow_exec_g_c" in d for d in ddls))
        self.assertTrue(any("CREATE INDEX ix_flow_rules_g_s" in d for d in ddls))

    def test_emission_hooks_present_in_hosts(self):
        def read(rel):
            with open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8") as fh:
                return fh.read()

        leveling = read("Commands/leveling.py")
        self.assertIn('emit_flow_event(\n                    self.bot, "level_up"', leveling)
        voice = read("Events/voice.py")
        self.assertIn('"voice_join"', voice)
        self.assertIn('"voice_leave"', voice)
        members = read("Events/members.py")
        self.assertIn('"member_join"', members)

    def test_locales_flows_parity(self):
        loaded = {}
        for lang in ("tr", "en", "de", "es", "fr"):
            with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
                      encoding="utf-8") as fh:
                data = json.load(fh)
            loaded[lang] = set(data.get("flows", {}).keys())
        base = loaded["tr"]
        self.assertGreaterEqual(len(base), 25)
        for lang, keys in loaded.items():
            self.assertEqual(keys, base, lang)

    def test_flows_help_matches_parser_and_guide(self):
        # FLOW-NIGHT-7: the in-bot help, the parser grammar and the
        # docs guide must agree on subcommands, events, conditions,
        # actions, template variables and headline limits.
        with open(os.path.join(PROJECT_ROOT, "locales", "en.json"),
                  encoding="utf-8") as fh:
            help_text = json.load(fh)["flows"]["help"]
        with open(os.path.join(PROJECT_ROOT, "web", "docs", "docs",
                               "2-yonetim", "flows.mdx"),
                  encoding="utf-8") as fh:
            guide = fh.read()
        tokens = [
            "f.akıs ekle", "f.akıs test", "f.akıs enable",
            "f.akıs disable", "f.akıs liste", "f.akıs sil",
            *fc.EVENTS,
            "min_level=", "has_role=", "lacks_role=", "channel_is=",
            # FLOW-P3A: content_* closed literal matchers.
            *(f"{kind}=" for kind in sorted(fc.CONTENT_CONDITION_KINDS)),
            "cooldown=",
            "send_message", "grant_role", "revoke_role", "timeout",
            *fc.TEMPLATE_VARS,
            str(fc.MAX_RULES_PER_GUILD),
            str(fc.MAX_ACTIONS_PER_RULE),
            str(fc.MAX_CONDITIONS_PER_RULE),
        ]
        for token in tokens:
            self.assertIn(token, help_text, token)
        for token in tokens:
            self.assertIn(token, guide, token)
        # Timeout ceiling terms must agree everywhere.
        for text in (help_text, guide):
            self.assertIn("Moderate Members", text)
            self.assertIn("once per hour", text)

    def test_locales_flows_help_phase3a_parity(self):
        # FLOW-P3A localisation: every locale's flows.help must list
        # the full event set (incl. message_created) and the content_*
        # conditions, with placeholder parity against en.
        helps = {}
        for lang in ("en", "tr", "de", "fr", "es"):
            with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
                      encoding="utf-8") as fh:
                helps[lang] = json.load(fh)["flows"]["help"]
        en_placeholders = set(re.findall(r"\{([^{}]+)\}", helps["en"]))
        self.assertEqual(en_placeholders, set(fc.TEMPLATE_VARS))
        content_tokens = [f"{k}=" for k in sorted(fc.CONTENT_CONDITION_KINDS)]
        for lang, help_text in helps.items():
            for token in (*fc.EVENTS, *content_tokens,
                          "min_level=", "has_role=", "lacks_role=",
                          "channel_is=", "cooldown="):
                self.assertIn(token, help_text, f"{lang}:flows.help {token}")
            self.assertEqual(set(re.findall(r"\{([^{}]+)\}", help_text)),
                             en_placeholders, lang)


if __name__ == "__main__":
    unittest.main()
