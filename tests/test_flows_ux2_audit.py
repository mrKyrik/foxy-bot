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
import json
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


class TestParserSpecificReasons(unittest.TestCase):
    """Out-of-range Phase-2 params must name the failing argument
    (bad_minutes/bad_amount/bad_emoji), not the generic
    bad_action_params code (persona2 friction F3/F4)."""

    def _err(self, text):
        from Commands.flows import parse_add_rest
        data, err = parse_add_rest(text, guild_id="3001")
        self.assertIsNone(data, text)
        return err

    def test_timeout_range_names_minutes(self):
        self.assertEqual(
            self._err("T | on=voice_join | action=timeout minutes=90"),
            "bad_minutes")
        self.assertEqual(
            self._err("T | on=voice_join | action=timeout minutes=0"),
            "bad_minutes")
        self.assertEqual(
            self._err("T | on=voice_join | action=timeout minutes=-5"),
            "bad_minutes")

    def test_reward_amount_range_names_amount(self):
        self.assertEqual(
            self._err("X | on=voice_join | action=grant_xp amount=1001"),
            "bad_amount")
        self.assertEqual(
            self._err("X | on=voice_join | action=grant_xp amount=-5"),
            "bad_amount")
        self.assertEqual(
            self._err("P | on=voice_join | action=grant_coins amount=10001"),
            "bad_amount")
        self.assertEqual(
            self._err("P | on=voice_join | action=grant_coins coins=5"),
            "bad_amount")

    def test_bad_emoji_names_emoji(self):
        self.assertEqual(
            self._err("R | on=voice_join | action=add_reaction emoji=abc"),
            "bad_emoji")

    def test_in_range_params_still_parse(self):
        from Commands.flows import parse_add_rest
        for text in (
            "T | on=voice_join | action=timeout minutes=60",
            "X | on=voice_join | action=grant_xp amount=1000",
            "P | on=voice_join | action=grant_coins amount=10000",
            "R | on=voice_join | action=add_reaction emoji=👍",
        ):
            data, err = parse_add_rest(text, guild_id="3001")
            self.assertEqual(err, "", text)
            self.assertIsNotNone(data, text)


class TestLocaleTruthRound2(unittest.TestCase):
    """Help/allowlist/subcommand lists must tell the Phase-2 truth in
    every shipped locale; new reason keys must ship (never raw)."""

    def _flows(self, lang):
        with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
                  encoding="utf-8") as fh:
            return json.load(fh)["flows"]

    def test_keys_ship_in_all_locales(self):
        for lang in ("tr", "en", "de", "fr", "es"):
            flows = self._flows(lang)
            for key in ("bad_amount", "bad_emoji", "kill_switch_hint",
                        "reaction_hint"):
                self.assertIn(key, flows, f"{lang}:{key}")
                self.assertTrue(flows[key].strip(), f"{lang}:{key}")
                self.assertFalse(flows[key].startswith("flows."),
                                 f"{lang}:{key}")

    def test_allowlist_help_and_subcommands_tell_truth(self):
        for lang in ("tr", "en", "de", "fr", "es"):
            flows = self._flows(lang)
            allow = flows["action_not_allowlisted"]
            self.assertNotIn("Phase-1", allow, lang)
            self.assertNotIn("Faz-1", allow, lang)
            for token in ("add_reaction", "set_nickname", "grant_xp",
                          "grant_coins"):
                self.assertIn(token, allow, f"{lang}:{token}")
                self.assertIn(token, flows["help"], f"{lang}:{token}")
            self.assertIn("f.akıs son", flows["help"], lang)
            self.assertIn("f.akıs istatistik", flows["help"], lang)
            self.assertIn("son", flows["unknown_subcommand"], lang)
            self.assertIn("istatistik", flows["unknown_subcommand"], lang)
            self.assertIn("set_nickname", flows["bad_template"], lang)


class TestSyntheticRuleOwnerSubstitute(unittest.TestCase):
    """A non-owner manager's own set_nickname/timeout rule must be
    able to dry-run (preview actor is another member); other rules
    keep previewing as the author."""

    def _ctx_guild(self):
        from types import SimpleNamespace as NS
        author = NS(id=1002, bot=False, display_name="Admin", roles=[])
        other = NS(id=1003, bot=False, display_name="Uye", roles=[])
        botm = NS(id=1009, bot=True, display_name="Bot", roles=[])
        channel = NS(id=2001, name="genel")
        guild = NS(id=3001, name="Srv", owner_id=9999,
                   members=[author, other, botm], channels=[channel])
        guild.get_channel = lambda cid: channel if str(cid) == "2001" else None
        guild.get_member = lambda mid: next(
            (m for m in guild.members if str(m.id) == str(mid)), None)
        ctx = NS(guild=guild, author=author, channel=channel)
        ctx.message = NS(id=555000111222333444)
        return ctx

    def test_timeout_rule_owner_gets_substitute_actor(self):
        from Commands.flows import _synthetic_event
        ctx = self._ctx_guild()
        record = {
            "id": "r1", "created_by": "1002", "event_type": "voice_leave",
            "conditions": [],
            "actions": [{"kind": "timeout_member", "minutes": 5}],
        }
        event = _synthetic_event(record, ctx)
        self.assertEqual(event["actor_id"], "1003")

    def test_send_rule_still_previews_as_author(self):
        from Commands.flows import _synthetic_event
        ctx = self._ctx_guild()
        record = {
            "id": "r2", "created_by": "1002", "event_type": "voice_join",
            "conditions": [],
            "actions": [{"kind": "send_message", "template": "hi"}],
        }
        event = _synthetic_event(record, ctx)
        self.assertEqual(event["actor_id"], "1002")


class TestDryRunHints(unittest.TestCase):
    """akis_test appends guidance for kill-switch denials and for
    add_reaction previews (persona2 friction F1/F5)."""

    def _run_test(self, actions, env):
        from types import SimpleNamespace as NS
        from unittest.mock import patch
        from Commands.flows import Flows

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
            "actions": actions, "created_by": "1002", "tier": "L1",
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
        sent = []
        ctx = NS(guild=guild, author=author, bot=NS(db=db), channel=channel)

        async def _send(content=None, **kwargs):
            sent.append(content)

        ctx.send = _send
        cog = Flows(NS(db=db))

        async def _go():
            await cog.akis_test.callback(cog, ctx, name="T1")

        with patch.dict(os.environ, env):
            run(_go())
        return sent

    def test_kill_switch_hint_appended(self):
        sent = self._run_test(
            [{"kind": "send_message", "template": "hi {user}"}],
            {"FLOW_ENABLED": ""})
        joined = "\n".join(s for s in sent if s)
        with open(os.path.join(PROJECT_ROOT, "locales", "tr.json"),
                  encoding="utf-8") as fh:
            hint = json.load(fh)["flows"]["kill_switch_hint"]
        self.assertIn(hint, joined)

    def test_timeout_dryrun_for_rule_owner_manager(self):
        # A non-owner manager dry-running their own timeout rule
        # previews against a substitute member (not denied against
        # themselves as target_rule_owner).
        sent = self._run_test(
            [{"kind": "timeout_member", "minutes": 5}],
            {"FLOW_ENABLED": "1"})
        joined = "\n".join(s for s in sent if s)
        self.assertIn("dry_run (ok)", joined)
        self.assertNotIn("target_rule_owner", joined)

    def test_reaction_hint_appended(self):
        sent = self._run_test(
            [{"kind": "add_reaction", "emoji": "👍"}],
            {"FLOW_ENABLED": "1"})
        joined = "\n".join(s for s in sent if s)
        with open(os.path.join(PROJECT_ROOT, "locales", "tr.json"),
                  encoding="utf-8") as fh:
            hint = json.load(fh)["flows"]["reaction_hint"]
        self.assertIn(hint, joined)


if __name__ == "__main__":
    unittest.main()
