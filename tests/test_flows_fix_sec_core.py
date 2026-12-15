"""FIX-SEC-CORE regression pins (FLOW-SECURITY-REVIEW M-1/M-3/M-4/M-5/
M-6/M-8, L-1/L-2/L-3) against core.flows only — sandbox fakes, no
Discord contact. Each test name carries its finding ID."""
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from core import flows as fc  # noqa: E402

GUILD_ID = "910000000000000001"
OWNER_ID = "910000000000000002"
ACTOR_ID = "910000000000000003"
ROLE_ID = "910000000000000010"
CHANNEL_ID = "910000000000000020"
NOW = 1000.0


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
                            "send_messages", "view_channel",
                            "manage_nicknames", "add_reactions"},
        "target_role_position": 5,
        "target_role_permissions": set(),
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
        "guild_id": GUILD_ID,
        "owner_role_ids_snapshot": [ROLE_ID], "cooldown_seconds": 0,
    }
    rule.update(overrides)
    return rule


def decide(event, rules, limiter, ctx=None, **kwargs):
    kwargs.setdefault(
        "ctx_for", lambda r, a, e: ceiling_ctx(**(ctx or {})))
    decisions, _ = fc.dispatch_decisions(
        event, rules, limiter=limiter, **kwargs)
    return decisions


class TestM1CycleMap(unittest.TestCase):
    def test_M1_grant_xp_self_loop_caught_by_prod_map(self):
        self.assertEqual(fc.ACTION_EMITTED_EVENTS["grant_xp"], ("level_up",))
        rule = {"id": "a", "event_type": "level_up",
                "actions": [{"kind": "grant_xp", "amount": 10}]}
        self.assertEqual(fc.find_cycle([rule]), ["a", "a"])  # no injection

    def test_M1_remaining_kinds_explicitly_emit_nothing(self):
        for kind in ("grant_coins", "add_reaction", "set_nickname",
                     "timeout_member", "untimeout_member",
                     "grant_role", "revoke_role"):
            self.assertEqual(fc.ACTION_EMITTED_EVENTS[kind], (), kind)
        # FLOW-P3 §5.2: send_message declares its internal hop.
        self.assertEqual(fc.ACTION_EMITTED_EVENTS["send_message"],
                         ("message_created",))
        # Every allowlisted kind has an explicit entry.
        self.assertEqual(set(fc.ACTION_EMITTED_EVENTS), set(fc.ACTIONS))
        # A non-level_up grant_xp rule is not a cycle by itself... it
        # points at level_up rules only.
        rules = [{"id": "v", "event_type": "voice_join",
                  "actions": [{"kind": "grant_xp", "amount": 10}]},
                 {"id": "s", "event_type": "level_up",
                  "actions": [{"kind": "send_message", "template": "hi"}]}]
        self.assertIsNone(fc.find_cycle(rules))


class TestM3LimiterOrder(unittest.TestCase):
    def test_M3_ceiling_denied_fire_spends_nothing(self):
        limiter = fc.FlowLimiter(clock=lambda: NOW)
        denied = decide(make_event(), [make_rule()], limiter,
                        ctx={"owner_permissions": set()})
        self.assertEqual((denied[0]["outcome"], denied[0]["reason"]),
                         ("denied_ceiling", "ceiling_owner_perm_lost"))
        self.assertIsNone(limiter.actor_stamp(GUILD_ID, "rule-1", ACTOR_ID))
        # A valid fire at the same clock is not rate-blocked by the
        # denied one (no stamp, no token burn), but does spend.
        ok = decide(make_event(), [make_rule()], limiter)
        self.assertEqual(ok[0]["outcome"], "executed")
        self.assertEqual(limiter.actor_stamp(GUILD_ID, "rule-1", ACTOR_ID),
                         NOW)
        again = decide(make_event(), [make_rule()], limiter)
        self.assertEqual((again[0]["outcome"], again[0]["reason"]),
                         ("denied_rate", "rate_rule_actor"))

    def test_M3_render_denied_fire_spends_nothing(self):
        limiter = fc.FlowLimiter(clock=lambda: NOW)
        rule = make_rule(actions=[{"kind": "send_message",
                                   "template": "x" * 2001}])
        denied = decide(make_event(), [rule], limiter)
        self.assertEqual((denied[0]["outcome"], denied[0]["reason"]),
                         ("denied_target", "rendered_too_long"))
        self.assertIsNone(limiter.actor_stamp(GUILD_ID, "rule-1", ACTOR_ID))

    def test_M3_guild_denial_does_not_strand_rule_token(self):
        limiter = fc.FlowLimiter(clock=lambda: NOW)
        guild_key = str(GUILD_ID)
        for index in range(fc.GUILD_BURST):
            allowed, _ = limiter.check(
                guild_id=GUILD_ID, rule_id=f"drain-{index}",
                actor_id=f"actor-{index}", consume=True)
            self.assertTrue(allowed, index)
        allowed, reason = limiter.check(
            guild_id=GUILD_ID, rule_id="victim", actor_id=ACTOR_ID,
            consume=True)
        self.assertEqual((allowed, reason), (False, "rate_guild"))
        rule_bucket = limiter._rule_buckets[(guild_key, "victim")]
        self.assertAlmostEqual(rule_bucket._tokens, float(fc.RULE_BURST))
        self.assertIsNone(limiter.actor_stamp(GUILD_ID, "victim", ACTOR_ID))


class TestM4NoneActor(unittest.TestCase):
    def test_M4_limiter_none_actor_floor_and_stamp(self):
        limiter = fc.FlowLimiter(clock=lambda: NOW)
        first, _ = limiter.check(guild_id=GUILD_ID, rule_id="r",
                                 actor_id=None, extra_actor_cooldown=3600)
        second, reason = limiter.check(
            guild_id=GUILD_ID, rule_id="r", actor_id=None,
            extra_actor_cooldown=3600)
        self.assertTrue(first)
        self.assertEqual((second, reason), (False, "rate_rule_actor"))
        self.assertEqual(limiter.actor_stamp(GUILD_ID, "r", None), NOW)
        # Seeding under the synthetic key works (restart path).
        fresh = fc.FlowLimiter(clock=lambda: NOW)
        self.assertTrue(fresh.seed_actor_stamp(GUILD_ID, "r", None, NOW))
        blocked, _ = fresh.check(guild_id=GUILD_ID, rule_id="r",
                                 actor_id=None, extra_actor_cooldown=3600)
        self.assertFalse(blocked)

    def test_M4_none_actor_timeout_refire_denied_in_dispatcher(self):
        limiter = fc.FlowLimiter(clock=lambda: NOW)
        rule = make_rule(actions=[{"kind": "timeout_member", "minutes": 5}])
        event = make_event(actor_id=None)
        first = decide(event, [rule], limiter, panic_locked=False)
        self.assertEqual(first[0]["outcome"], "executed")
        second = decide(event, [rule], limiter, panic_locked=False)
        self.assertEqual((second[0]["outcome"], second[0]["reason"]),
                         ("denied_rate", "rate_rule_actor"))


class TestM5SendCap(unittest.TestCase):
    def test_M5_validate_rejects_two_send_actions(self):
        ok, reason, _ = fc.validate_rule({
            "event_type": "voice_join",
            "actions": [{"kind": "send_message", "template": "one"},
                        {"kind": "send_message", "template": "two"}]})
        self.assertFalse(ok)
        self.assertEqual(reason, "too_many_send_actions")
        ok, reason, _ = fc.validate_rule({
            "event_type": "voice_join",
            "actions": [{"kind": "send_message", "template": "one"},
                        {"kind": "grant_role", "role_id": ROLE_ID}]})
        self.assertTrue(ok, reason)

    def test_M5_tampered_row_executes_at_most_one_send(self):
        rule = make_rule(actions=[
            {"kind": "send_message", "template": "one"},
            {"kind": "send_message", "template": "two"},
            {"kind": "send_message", "template": "three"}])
        decisions = decide(make_event(), [rule],
                           fc.FlowLimiter(clock=lambda: NOW))
        self.assertEqual([d["outcome"] for d in decisions],
                         ["executed", "denied_target", "denied_target"])
        self.assertEqual(decisions[1]["reason"], "send_cap_exceeded")
        self.assertEqual(decisions[2]["reason"], "send_cap_exceeded")

    def test_M5_send_cap_shares_one_budget_constant(self):
        self.assertEqual(fc.MAX_SENDS_PER_FIRE, 1)
        self.assertIn("send_message", fc.SEND_MESSAGE_ACTIONS)


class TestM6TemplateEscapes(unittest.TestCase):
    def test_M6_link_injection_name_renders_inert(self):
        rendered = fc.render_template(
            "{user.name}",
            {"user_name": "[phish](https://evil.example) # head"})
        self.assertNotIn("[phish](", rendered)
        self.assertIn("\\[phish\\]", rendered)
        self.assertIn("\\(https://evil.example\\)", rendered)
        self.assertIn("\\# head", rendered)

    def test_M6_heading_and_brackets_in_server_name_inert(self):
        rendered = fc.render_template(
            "{server.name}", {"server_name": "# [x](y)"})
        self.assertEqual(rendered, "\\# \\[x\\]\\(y\\)")


class TestM8RuleVersion(unittest.TestCase):
    def test_M8_mutation_of_each_auth_field_changes_version(self):
        base = fc.rule_version(make_rule())
        mutations = [
            {"cooldown_seconds": 5},
            {"created_by": "910000000000000099"},
            {"guild_id": "910000000000000098"},
            {"name": "Renamed"},
            {"owner_role_ids_snapshot": [ROLE_ID, "910000000000000010"]},
        ]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                self.assertNotEqual(
                    fc.rule_version(make_rule(**mutation)), base)

    def test_M8_equivalent_types_hash_identically(self):
        self.assertEqual(
            fc.rule_version(make_rule(cooldown_seconds=30)),
            fc.rule_version(make_rule(cooldown_seconds="30")))

    def test_M8_cooldown_edit_returns_enabled_rule_to_testing(self):
        old = make_rule()
        old["state"] = "enabled"
        old["version"] = fc.rule_version(old)
        new_version = fc.rule_version(make_rule(cooldown_seconds=1))
        self.assertEqual(fc.edited_rule_state(old, new_version), "testing")

    def test_M8_negative_cooldown_cannot_zero_dispatcher_interval(self):
        limiter = fc.FlowLimiter(clock=lambda: NOW)
        rule = make_rule(cooldown_seconds=-100)
        first = decide(make_event(), [rule], limiter)
        self.assertEqual(first[0]["outcome"], "executed")
        second = decide(make_event(), [rule], limiter)
        self.assertEqual((second[0]["outcome"], second[0]["reason"]),
                         ("denied_rate", "rate_rule_actor"))


class TestL1PanicAssignment(unittest.TestCase):
    def test_L1_preset_panic_false_does_not_beat_dispatcher_lock(self):
        rule = make_rule(actions=[{"kind": "timeout_member", "minutes": 5}])
        # ceiling_ctx() presets panic_locked=False in the ctx; the
        # dispatcher's authoritative True must still deny.
        decisions = decide(make_event(), [rule],
                           fc.FlowLimiter(clock=lambda: NOW),
                           panic_locked=True)
        self.assertEqual((decisions[0]["outcome"], decisions[0]["reason"]),
                         ("denied_ceiling", "panic_locked"))


class TestL2TargetDenialSet(unittest.TestCase):
    def test_L2_departed_member_denies_every_member_target_kind(self):
        for kind in sorted(fc.MEMBER_TARGET_ACTIONS):
            with self.subTest(kind=kind):
                self.assertEqual(
                    fc.target_denial({"kind": kind},
                                     {"member_not_in_guild": True}),
                    "member_not_in_guild")
        self.assertIsNone(fc.target_denial(
            {"kind": "send_message"}, {"member_not_in_guild": True}))


class TestL3ElevatedFailClosed(unittest.TestCase):
    def test_L3_missing_none_or_unknown_flags_deny_grant(self):
        action = {"kind": "grant_role", "role_id": ROLE_ID}
        for ctx in (ceiling_ctx(),):
            missing = dict(ctx)
            missing.pop("target_role_permissions", None)
            cases = [missing,
                     ceiling_ctx(target_role_permissions=None),
                     ceiling_ctx(target_role_permissions={"fly_to_moon"}),
                     ceiling_ctx(target_role_permissions="administrator"),
                     ceiling_ctx(target_role_permissions={"administrator"})]
            for case in cases:
                with self.subTest(flags=case.get("target_role_permissions",
                                                 "<missing>")):
                    self.assertEqual(
                        fc.ceiling_denial(make_rule(), action, case),
                        "ceiling_role_elevated")

    def test_L3_explicit_empty_and_known_flags_pass(self):
        action = {"kind": "grant_role", "role_id": ROLE_ID}
        self.assertIsNone(fc.ceiling_denial(
            make_rule(), action, ceiling_ctx(target_role_permissions=set())))
        self.assertIsNone(fc.ceiling_denial(
            make_rule(), action,
            ceiling_ctx(target_role_permissions={"send_messages"})))
        self.assertFalse(fc.has_elevated_flag(set()))
        self.assertTrue(fc.has_elevated_flag(None))
        self.assertTrue(fc.has_elevated_flag({"not_a_flag"}))


if __name__ == "__main__":
    unittest.main()
