"""FLOW-P2 pin tests: timeout hardening + Phase-2 actions.

Scope: timeout hierarchy/self-target/duration-cap gates and the
untimeout undo path (RES-1 §6.2, R19); validation, ceiling, caps,
audit, and dry-run behaviour for add_reaction, set_nickname,
grant_xp, and grant_coins; cog end-to-end execution through the
existing leveling/economy write paths; idempotent single payment
via the reward ledger; in-flight re-entry suppression.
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
from core import flows as fc  # noqa: E402


def run(coro):
    return asyncio.run(coro)


GUILD_ID = "900000000000000001"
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
        "owner_permissions": {"manage_roles", "moderate_members", "manage_nicknames", "add_reactions"},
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
        "trace_id": "trace-p2", "depth": 0, "origin": "user",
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
        "id": "rule-p2", "name": "P2 rule", "event_type": "level_up",
        "conditions": [],
        "actions": [{"kind": "timeout_member", "minutes": 30}],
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
# Validation of the new kinds (deny by absence / bounds)
# ---------------------------------------------------------------------------

class TestP2Validation(unittest.TestCase):
    def _validate(self, action):
        return fc.validate_rule({"event_type": "level_up", "actions": [action]})

    def test_reaction_emoji_bounds(self):
        for emoji, expected in (
            ("👍", True),
            ("<:party:123456789012345678>", True),
            ("<a:wave:123456789012345678>", True),
            ("abc", False),
            ("@everyone", False),
            ("👍 two", False),
            ("", False),
            ("x" * 33, False),
        ):
            ok, reason, norm = self._validate({"kind": "add_reaction", "emoji": emoji})
            self.assertEqual(ok, expected, (emoji, reason))
            if expected:
                self.assertEqual(norm["actions"][0]["emoji"], emoji)

    def test_nickname_template_bounds(self):
        ok, _, _ = self._validate({"kind": "set_nickname", "template": "⭐ {user.name}"})
        self.assertTrue(ok)
        ok, reason, _ = self._validate({"kind": "set_nickname", "template": "{cmdAdmin:ban}"})
        self.assertEqual((ok, reason), (False, "unknown_template_var"))
        ok, reason, _ = self._validate(
            {"kind": "set_nickname", "template": "x" * (fc.NICKNAME_MAX_TEMPLATE_CHARS + 1)})
        self.assertEqual((ok, reason), (False, "template_too_long"))
        ok, reason, _ = self._validate({"kind": "set_nickname", "template": "  "})
        self.assertEqual((ok, reason), (False, "bad_action_params"))

    def test_reward_amount_bounds(self):
        for kind, amount, expected in (
            ("grant_xp", 0, False), ("grant_xp", 1, True),
            ("grant_xp", fc.XP_MAX_PER_FIRE, True),
            ("grant_xp", fc.XP_MAX_PER_FIRE + 1, False),
            ("grant_coins", 0, False), ("grant_coins", fc.COINS_MAX_PER_FIRE, True),
            ("grant_coins", fc.COINS_MAX_PER_FIRE + 1, False),
        ):
            ok, reason, _ = self._validate({"kind": kind, "amount": amount})
            self.assertEqual(ok, expected, (kind, amount, reason))

    def test_untimeout_tier_and_enable_gate(self):
        ok, _, norm = self._validate({"kind": "untimeout_member"})
        self.assertTrue(ok)
        self.assertEqual(norm["actions"][0], {"kind": "untimeout_member"})
        rule = make_rule(state="testing", actions=[{"kind": "untimeout_member"}])
        self.assertEqual(fc.rule_tier(rule), "L2")
        self.assertEqual(fc.can_enable(rule, dry_runs_for_version=0)[1], "dry_run_required")
        # M-12: dry-run alone no longer enables L2 — a hash-bound
        # second-admin approval (enabler != author) is also required.
        self.assertEqual(fc.can_enable(rule, dry_runs_for_version=1)[1],
                         "l2_approval_required")
        approval = fc.make_l2_approval(rule, "2002")
        self.assertTrue(fc.can_enable(
            rule, dry_runs_for_version=1, enabler_id="2002",
            approval=approval)[0])
        xp_rule = make_rule(state="testing", actions=[{"kind": "grant_xp", "amount": 5}])
        self.assertEqual(fc.rule_tier(xp_rule), "L1")


# ---------------------------------------------------------------------------
# Timeout hardening gates
# ---------------------------------------------------------------------------

class TestTimeoutHardening(unittest.TestCase):
    ACTION = {"kind": "timeout_member", "minutes": 30}

    def test_target_above_bot_denied(self):
        ctx = ceiling_ctx(target_top_position=20)
        self.assertEqual(fc.ceiling_denial(make_rule(), self.ACTION, ctx),
                         "target_above_bot")

    def test_target_above_owner_denied(self):
        ctx = ceiling_ctx(target_top_position=15)
        self.assertEqual(fc.ceiling_denial(make_rule(), self.ACTION, ctx),
                         "target_above_owner")

    def test_bot_target_denied(self):
        ctx = ceiling_ctx(target_is_bot=True)
        self.assertEqual(fc.ceiling_denial(make_rule(), self.ACTION, ctx), "target_bot")

    def test_guild_owner_author_exempt_from_owner_side_only(self):
        ctx = ceiling_ctx(owner_is_guild_owner=True, target_top_position=15)
        self.assertIsNone(fc.ceiling_denial(make_rule(), self.ACTION, ctx))
        ctx = ceiling_ctx(owner_is_guild_owner=True, target_top_position=20)
        self.assertEqual(fc.ceiling_denial(make_rule(), self.ACTION, ctx),
                         "target_above_bot")

    def test_no_target_skips_hierarchy_at_enable_shape(self):
        ctx = ceiling_ctx(target_member_present=False, target_top_position=None)
        self.assertIsNone(fc.ceiling_denial(make_rule(), self.ACTION, ctx))

    def test_unknown_positions_fail_closed_with_target(self):
        ctx = ceiling_ctx(target_top_position=None)
        self.assertEqual(fc.ceiling_denial(make_rule(), self.ACTION, ctx),
                         "target_above_bot")

    def test_rule_owner_self_target_denied_in_dispatcher(self):
        rule = make_rule(event_type="voice_leave")
        ev = make_event(type="voice_leave")
        ctx = ceiling_ctx(target_member_id=OWNER_ID)
        decisions = decide(ev, [rule], ctx_for=lambda r, a, e: ctx)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "target_rule_owner"))

    def test_tampered_minutes_denied_at_fire(self):
        rule = make_rule(event_type="voice_leave",
                         actions=[{"kind": "timeout_member", "minutes": 600}])
        decisions = decide(make_event(type="voice_leave"), [rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "bad_action_params"))

    def test_untimeout_panic_locked_denied(self):
        rule = make_rule(actions=[{"kind": "untimeout_member"}])
        decisions = decide(make_event(), [rule], panic_locked=True,
                           ctx_for=lambda r, a, e: ceiling_ctx(panic_locked=True))
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "panic_locked"))

    def test_untimeout_ceiling_ok(self):
        rule = make_rule(actions=[{"kind": "untimeout_member"}])
        decisions = decide(make_event(), [rule])
        self.assertEqual(decisions[0]["outcome"], "executed")

    def test_nickname_and_reaction_ceilings(self):
        nick = {"kind": "set_nickname", "template": "⭐ {user.name}"}
        self.assertIsNone(fc.ceiling_denial(make_rule(), nick, ceiling_ctx()))
        ctx = ceiling_ctx(bot_permissions={"moderate_members"})
        self.assertEqual(fc.ceiling_denial(make_rule(), nick, ctx), "ceiling_bot_lost")
        ctx = ceiling_ctx(owner_permissions={"moderate_members"})
        self.assertEqual(fc.ceiling_denial(make_rule(), nick, ctx), "ceiling_owner_lost")
        react = {"kind": "add_reaction", "emoji": "👍"}
        ctx = ceiling_ctx(bot_permissions={"send_messages", "view_channel"})
        self.assertEqual(fc.ceiling_denial(make_rule(), react, ctx), "ceiling_bot_lost")


# ---------------------------------------------------------------------------
# Dispatcher behaviour for the new actions
# ---------------------------------------------------------------------------

class TestP2Dispatcher(unittest.TestCase):
    def test_nickname_render_and_length_cap(self):
        rule = make_rule(actions=[{"kind": "set_nickname", "template": "⭐ {user.name}"}])
        decisions = decide(make_event(), [rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        self.assertEqual(decisions[0]["rendered"], "⭐ Actor")
        long_ev = make_event(values={
            "user_id": ACTOR_ID, "user_name": "n" * 40, "server_name": "S",
            "channel_id": CHANNEL_ID, "channel_name": "g", "level": 15})
        decisions = decide(long_ev, [make_rule(
            actions=[{"kind": "set_nickname", "template": "⭐ {user.name}"}])])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "rendered_too_long"))

    def test_nickname_mass_mention_sanitised(self):
        rule = make_rule(actions=[{"kind": "set_nickname", "template": "{user.name}"}])
        ev = make_event(values={
            "user_id": ACTOR_ID, "user_name": "@everyone", "server_name": "S",
            "channel_id": CHANNEL_ID, "channel_name": "g", "level": 15})
        decisions = decide(ev, [rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        self.assertNotIn("@everyone", decisions[0]["rendered"])
        self.assertIn("@\u200beveryone", decisions[0]["rendered"])

    def test_reaction_requires_message_ref(self):
        rule = make_rule(actions=[{"kind": "add_reaction", "emoji": "👍"}])
        decisions = decide(make_event(message_id=None), [rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "missing_message_ref"))
        decisions = decide(make_event(), [make_rule(
            actions=[{"kind": "add_reaction", "emoji": "👍"}])])
        self.assertEqual(decisions[0]["outcome"], "executed")

    def test_reward_caps(self):
        rule = make_rule(actions=[{"kind": "grant_xp", "amount": 100}])
        ctx = ceiling_ctx(reward_daily_total=fc.XP_DAILY_CAP_PER_USER)
        decisions = decide(make_event(), [rule], ctx_for=lambda r, a, e: ctx)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_rate", "reward_cap_daily"))
        ctx = ceiling_ctx(reward_weekly_total=fc.XP_WEEKLY_CAP_PER_USER)
        decisions = decide(make_event(), [make_rule(
            actions=[{"kind": "grant_xp", "amount": 100}])],
            ctx_for=lambda r, a, e: ctx)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_rate", "reward_cap_weekly"))
        coins = make_rule(actions=[{"kind": "grant_coins", "amount": 100}])
        ctx = ceiling_ctx(reward_guild_daily_total=fc.COINS_DAILY_CAP_GUILD)
        decisions = decide(make_event(), [coins], ctx_for=lambda r, a, e: ctx)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_rate", "reward_cap_guild_daily"))
        decisions = decide(make_event(), [make_rule(
            actions=[{"kind": "grant_coins", "amount": 100}])],
            ctx_for=lambda r, a, e: ceiling_ctx(reward_daily_total=0))
        self.assertEqual(decisions[0]["outcome"], "executed")

    def test_reward_unknown_totals_fail_closed(self):
        ctx = ceiling_ctx()
        for key in ("reward_daily_total", "reward_weekly_total"):
            ctx.pop(key)
        rule = make_rule(actions=[{"kind": "grant_xp", "amount": 100}])
        decisions = decide(make_event(), [rule], ctx_for=lambda r, a, e: ctx)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "reward_cap_unknown"))

    def test_reward_already_paid_denied(self):
        ctx = ceiling_ctx(reward_already_paid=True)
        rule = make_rule(actions=[{"kind": "grant_xp", "amount": 100}])
        decisions = decide(make_event(), [rule], ctx_for=lambda r, a, e: ctx)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "already_paid"))

    def test_reward_tampered_amount_denied(self):
        rule = make_rule(actions=[{"kind": "grant_xp", "amount": 99999}])
        decisions = decide(make_event(), [rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "bad_action_params"))

    def test_dry_run_new_actions_no_execution_outcome(self):
        for action in (
            {"kind": "add_reaction", "emoji": "👍"},
            {"kind": "set_nickname", "template": "⭐ {user.name}"},
            {"kind": "grant_xp", "amount": 10},
            {"kind": "grant_coins", "amount": 10},
            {"kind": "untimeout_member"},
        ):
            decisions = decide(make_event(), [make_rule(actions=[action])],
                               dry_run=True)
            self.assertEqual(decisions[0]["outcome"], "dry_run", action)


# ---------------------------------------------------------------------------
# Parser grammar
# ---------------------------------------------------------------------------

class TestP2Parser(unittest.TestCase):
    def test_parse_new_actions(self):
        cases = (
            ("R | on=level_up | action=reaction emoji=👍", "add_reaction"),
            ("N | on=level_up | action=nickname text=⭐ {user.name}", "set_nickname"),
            ("X | on=level_up | action=grant_xp amount=250", "grant_xp"),
            ("C | on=member_join | action=coins amount=500", "grant_coins"),
            ("U | on=voice_leave | action=untimeout", "untimeout_member"),
        )
        for text, kind in cases:
            data, err = parse_add_rest(text, guild_id=GUILD_ID)
            self.assertEqual(err, "", text)
            self.assertEqual(data["actions"][0]["kind"], kind, text)

    def test_parse_rejects_missing_params(self):
        data, err = parse_add_rest("R | on=level_up | action=reaction", guild_id=GUILD_ID)
        self.assertIsNone(data)
        self.assertEqual(err, "bad_emoji")
        data, err = parse_add_rest("X | on=level_up | action=grant_xp amount=abc",
                                   guild_id=GUILD_ID)
        self.assertIsNone(data)
        self.assertEqual(err, "bad_amount")


# ---------------------------------------------------------------------------
# Cog end-to-end
# ---------------------------------------------------------------------------

class FakeRewardDB:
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

    async def sum_flow_rewards(self, guild_id, reward_kind, target_member_id=None, days=1):
        return sum(r["amount_value"] for r in self.rewards
                   if r["reward_kind"] == reward_kind
                   and (target_member_id is None
                        or r["target_member_id"] == str(target_member_id)))

    async def flow_reward_exists(self, guild_id, rule_id, trace_id, reward_kind, target_member_id):
        return any(r["rule_id"] == str(rule_id) and r["trace_id"] == str(trace_id)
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


class FakeMessage:
    def __init__(self):
        self.id = int(MESSAGE_ID)
        self.add_reaction = AsyncMock()


class FakeChannel:
    def __init__(self):
        self.id = int(CHANNEL_ID)
        self.name = "general"
        self.send = AsyncMock()
        self.message = FakeMessage()
        self.fetch_message = AsyncMock(return_value=self.message)

    def permissions_for(self, member):
        return perms(send_messages=True, view_channel=True, add_reactions=True)


class FakeGuild:
    def __init__(self, *, bot_add_reactions=True):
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
                add_reactions=bot_add_reactions, send_messages=True, view_channel=True))

    def get_member(self, member_id):
        return self._owner if str(member_id) == OWNER_ID else None

    def get_role(self, role_id):
        return self._role if str(role_id) == ROLE_ID else None

    def get_channel(self, channel_id):
        return self._channel if str(channel_id) == CHANNEL_ID else None


def fake_actor(top_position=3):
    return SimpleNamespace(
        id=int(ACTOR_ID), bot=False, display_name="Actor", roles=[],
        top_role=SimpleNamespace(position=top_position),
        add_roles=AsyncMock(), remove_roles=AsyncMock(),
        timeout=AsyncMock(), edit=AsyncMock())


class TestP2Cog(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(os.environ, {"FLOW_ENABLED": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def _cog(self, db, leveling=None, economy=None):
        cogs = {}
        if leveling is not None:
            cogs["Leveling"] = leveling
        if economy is not None:
            cogs["Economy"] = economy
        bot = SimpleNamespace(db=db, get_cog=lambda name: cogs.get(name))
        return Flows(bot)

    def _handle(self, cog, event, guild, actor, channel=None, *, dry_run=False,
                rules=None, message=None):
        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                return await cog.handle_event(
                    event, guild, actor, channel, dry_run=dry_run,
                    rules=rules, message=message)
        return run(_run())

    def test_reaction_fetches_message_and_audits(self):
        guild = FakeGuild()
        actor = fake_actor()
        channel = guild._channel
        rule = make_rule(actions=[{"kind": "add_reaction", "emoji": "👍"}])
        db = FakeRewardDB([rule])
        cog = self._cog(db)
        decisions = self._handle(cog, make_event(), guild, actor, channel, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        channel.fetch_message.assert_awaited_once_with(int(MESSAGE_ID))
        channel.message.add_reaction.assert_awaited_once_with("👍")
        self.assertEqual(db.audit[0]["action_kind"], "add_reaction")
        self.assertEqual(db.audit[0]["outcome"], "executed")

    def test_reaction_denied_without_bot_add_reactions(self):
        guild = FakeGuild(bot_add_reactions=False)
        guild._channel.permissions_for = lambda m: perms(
            send_messages=True, view_channel=True)
        actor = fake_actor()
        rule = make_rule(actions=[{"kind": "add_reaction", "emoji": "👍"}])
        cog = self._cog(FakeRewardDB([rule]))
        decisions = self._handle(cog, make_event(), guild, actor,
                                 guild._channel, rules=[rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "ceiling_bot_lost"))
        guild._channel.message.add_reaction.assert_not_awaited()

    def test_nickname_executes_and_overlong_denied(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule(actions=[{"kind": "set_nickname", "template": "⭐ {user.name}"}])
        db = FakeRewardDB([rule])
        cog = self._cog(db)
        decisions = self._handle(cog, make_event(), guild, actor, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        actor.edit.assert_awaited_once()
        self.assertEqual(actor.edit.await_args.kwargs["nick"], "⭐ Actor")
        self.assertEqual(db.audit[0]["action_kind"], "set_nickname")

        actor2 = fake_actor()
        ev = make_event(trace_id="trace-long", values={
            "user_id": ACTOR_ID, "user_name": "n" * 40, "server_name": "S",
            "channel_id": CHANNEL_ID, "channel_name": "g", "level": 15})
        # Fresh cog so the per-(rule,actor) limiter stamp from the
        # first fire does not mask the render-length denial.
        decisions = self._handle(self._cog(db), ev, guild, actor2, rules=[rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "rendered_too_long"))
        actor2.edit.assert_not_awaited()

    def test_timeout_above_bot_denied_at_cog(self):
        guild = FakeGuild()
        actor = fake_actor(top_position=25)
        rule = make_rule(event_type="voice_leave",
                         actions=[{"kind": "timeout_member", "minutes": 30}])
        cog = self._cog(FakeRewardDB([rule]))
        decisions = self._handle(
            cog, make_event(type="voice_leave"), guild, actor, rules=[rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "target_above_bot"))
        actor.timeout.assert_not_awaited()

    def test_untimeout_executes_timeout_none(self):
        guild = FakeGuild()
        actor = fake_actor()
        rule = make_rule(actions=[{"kind": "untimeout_member"}])
        cog = self._cog(FakeRewardDB([rule]))
        decisions = self._handle(cog, make_event(), guild, actor, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        actor.timeout.assert_awaited_once()
        self.assertIsNone(actor.timeout.await_args.args[0])

    def test_grant_xp_pays_once_per_trace(self):
        guild = FakeGuild()
        actor = fake_actor()
        leveling = SimpleNamespace(add_xp=AsyncMock())
        rule = make_rule(actions=[{"kind": "grant_xp", "amount": 100}])
        db = FakeRewardDB([rule])
        cog = self._cog(db, leveling=leveling)
        decisions = self._handle(cog, make_event(), guild, actor, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        leveling.add_xp.assert_awaited_once()
        self.assertEqual(db.audit[0]["action_kind"], "grant_xp")
        self.assertEqual(len(db.rewards), 1)

        # Fresh cog (fresh limiter) + same trace: ledger denies re-pay.
        cog2 = self._cog(db, leveling=leveling)
        decisions = self._handle(cog2, make_event(), guild, actor, rules=[rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_target", "already_paid"))
        leveling.add_xp.assert_awaited_once()
        self.assertEqual(len(db.rewards), 1)

    def test_grant_coins_daily_cap_denied(self):
        guild = FakeGuild()
        actor = fake_actor()
        economy = SimpleNamespace(add_wallet=AsyncMock())
        rule = make_rule(actions=[{"kind": "grant_coins", "amount": 100}])
        db = FakeRewardDB([rule])
        db.rewards.append({
            "ledger_id": "seed", "rule_id": "seed-rule", "trace_id": "seed-trace",
            "reward_kind": "grant_coins", "target_member_id": ACTOR_ID,
            "amount_value": fc.COINS_DAILY_CAP_PER_USER,
        })
        cog = self._cog(db, economy=economy)
        decisions = self._handle(cog, make_event(), guild, actor, rules=[rule])
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_rate", "reward_cap_daily"))
        economy.add_wallet.assert_not_awaited()
        self.assertEqual(db.audit[0]["outcome"], "denied_rate")

    def test_grant_coins_executes_via_economy(self):
        guild = FakeGuild()
        actor = fake_actor()
        economy = SimpleNamespace(add_wallet=AsyncMock())
        rule = make_rule(actions=[{"kind": "grant_coins", "amount": 250}])
        db = FakeRewardDB([rule])
        cog = self._cog(db, economy=economy)
        decisions = self._handle(cog, make_event(), guild, actor, rules=[rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        economy.add_wallet.assert_awaited_once_with(guild.id, actor.id, 250)
        self.assertEqual(len(db.rewards), 1)

    def test_dry_run_rewards_and_reaction_have_no_effect(self):
        guild = FakeGuild()
        actor = fake_actor()
        leveling = SimpleNamespace(add_xp=AsyncMock())
        economy = SimpleNamespace(add_wallet=AsyncMock())
        rule = make_rule(actions=[
            {"kind": "grant_xp", "amount": 100},
            {"kind": "grant_coins", "amount": 100},
        ])
        db = FakeRewardDB([rule])
        cog = self._cog(db, leveling=leveling, economy=economy)
        decisions = self._handle(cog, make_event(), guild, actor,
                                 guild._channel, dry_run=True, rules=[rule])
        self.assertEqual([d["outcome"] for d in decisions], ["dry_run", "dry_run"])
        leveling.add_xp.assert_not_awaited()
        economy.add_wallet.assert_not_awaited()
        self.assertEqual(db.rewards, [])

    def test_flow_caused_nested_emission_suppressed(self):
        # grant_xp levelling the target emits level_up inside
        # leveling.add_xp; the nested dispatch must not fire the
        # chained send rule (in-flight guard, catalog §6.1c).
        guild = FakeGuild()
        actor = fake_actor()
        channel = guild._channel
        xp_rule = make_rule(id="xp-rule",
                            actions=[{"kind": "grant_xp", "amount": 100}])
        send_rule = make_rule(
            id="send-rule", event_type="level_up",
            actions=[{"kind": "send_message", "template": "chained {user}"}])
        db = FakeRewardDB([xp_rule, send_rule])
        cog_ref = {}

        async def _add_xp(member, amount):
            cog_ref["nested"] = await cog_ref["cog"].handle_event(
                make_event(trace_id="nested-trace"), guild, member, channel,
                dry_run=False, rules=[send_rule])

        leveling = SimpleNamespace(add_xp=_add_xp)
        bot = SimpleNamespace(
            db=db, get_cog=lambda name: leveling if name == "Leveling" else None)
        cog = Flows(bot)
        cog_ref["cog"] = cog
        decisions = self._handle(cog, make_event(), guild, actor, channel,
                                 rules=[xp_rule])
        self.assertEqual(decisions[0]["outcome"], "executed")
        self.assertEqual(cog_ref["nested"], [])
        channel.send.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
