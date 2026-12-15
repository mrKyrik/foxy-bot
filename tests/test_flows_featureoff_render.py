"""flows.feature_off rendering pin tests (flow7-featureoff).

The locale string ``flows.feature_off {switch}`` shipped with the
kill-switch branch but no Python rendered it: a burst rule dry-run
showed raw ``denied_ceiling (feature_off)`` and enable dead-looped
on ``not_tested`` with no exit. These tests pin:

- core helper maps denial context -> switch name (burst / voice /
  content / invoke / chaining / global fallback);
- bot ``akis test`` reply appends the localized sentence naming the
  switch (burst in en+tr, voice, content);
- bot ``akis enable`` denial reply names the switch instead of a
  bare ``not_tested`` dead end;
- web preview views / enable detail message name the switch;
- non-feature denials (kill_switch_global, dry_run ok) are unchanged
  re feature_off, and audit reason codes stay put.
"""
import asyncio
import json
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
os.environ.setdefault("JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef")

import dbtools  # noqa: E402,F401  (test JWT_SECRET before web.api.main)
from core import flows as fc  # noqa: E402
from Commands.flows import Flows  # noqa: E402

SWITCH_KEYS = (
    "FLOW_ENABLED", "FLOW_CONTENT_TRIGGERS_ENABLED",
    "FLOW_BURST_CONDITIONS_ENABLED", "FLOW_VOICE_TIME_CONDITIONS_ENABLED",
    "FLOW_INVOKE_ENABLED", "FLOW_CHAINING_ENABLED",
)


def run(coro):
    return asyncio.run(coro)


def load_locale(lang):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
              encoding="utf-8") as fh:
        return json.load(fh)["flows"]


def bot_env(**overrides):
    """Env dict with every flow switch cleared, then overrides applied."""
    env = {key: "" for key in SWITCH_KEYS}
    env.update(overrides)
    return env


def _perms(**kw):
    flags = {k: False for k in (
        "administrator", "manage_guild", "manage_roles", "kick_members",
        "ban_members", "mention_everyone", "moderate_members",
        "send_messages", "view_channel", "manage_nicknames",
        "add_reactions")}
    flags.update(kw)
    return NS(**flags)


def make_harness(record):
    role = NS(id=4003, name="Uye", position=1, permissions=_perms())
    channel = NS(id=2002, name="duyurular")
    author = NS(id=1002, bot=False, display_name="Admin", roles=[],
                top_role=NS(position=10),
                guild_permissions=_perms(manage_guild=True,
                                         moderate_members=True))
    guild = NS(
        id=3001, name="Srv", owner_id=9999, roles=[role],
        channels=[channel],
        members=[author, NS(id=1003, bot=False, display_name="Uye",
                            roles=[], top_role=NS(position=1))],
        me=NS(top_role=NS(position=20),
              guild_permissions=_perms(
                  manage_roles=True, send_messages=True,
                  view_channel=True, moderate_members=True,
                  manage_nicknames=True, add_reactions=True)))
    guild.get_role = lambda rid: role if str(rid) == "4003" else None
    guild.get_channel = lambda cid: channel if str(cid) == "2002" else None
    guild.get_member = lambda mid: next(
        (m for m in guild.members if str(m.id) == str(mid)), None)

    class DB:
        async def get_flow_rule_by_name(self, guild_id, name):
            return dict(record) if name == record["name"] else None

        async def get_flow_rules(self, guild_id, states=None):
            return [dict(record)]

        async def record_flow_execution(self, guild_id, row):
            return None

        async def count_flow_dry_runs(self, guild_id, rule_id, version):
            return 0

        async def update_flow_rule(self, guild_id, rule_id, rec):
            return True

        async def create_flow_rule(self, guild_id, rec):
            return True

        async def count_flow_rules(self, guild_id):
            return 0

        async def get_flow_rule(self, guild_id, rule_id):
            return dict(record)

    db = DB()
    sent = []
    ctx = NS(guild=guild, author=author, bot=NS(db=db), channel=channel)

    async def _send(content=None, **kwargs):
        sent.append(content)

    ctx.send = _send
    cog = Flows(NS(db=db))
    return cog, ctx, sent


def run_command(record, command, lang, env, **kwargs):
    cog, ctx, sent = make_harness(record)

    async def fake_loc(self, _ctx=None):
        return lang

    async def _go():
        with patch.object(Flows, "_loc", fake_loc):
            await command(cog, ctx, **kwargs)

    with patch.dict(os.environ, bot_env(**env)):
        run(_go())
    return "\n".join(s for s in sent if s)


def burst_record():
    return {
        "id": "r-burst", "name": "Burst1", "state": "draft",
        "version": "v1", "event_type": "message_created",
        "conditions": [{"kind": "msg_burst", "count": 3,
                        "window_seconds": 60}],
        "actions": [{"kind": "send_message", "template": "slow down"}],
        "created_by": "1002", "tier": "L1",
        "owner_role_ids_snapshot": [],
    }


class TestFeatureOffHelperMapping(unittest.TestCase):
    def test_context_to_switch(self):
        burst = {"conditions": [{"kind": "msg_burst", "count": 3,
                                 "window_seconds": 60}], "actions": []}
        voice = {"conditions": [{"kind": "voice_minutes_at_least",
                                 "minutes": 60}], "actions": []}
        stream = {"conditions": [{"kind": "stream_minutes_at_least",
                                  "minutes": 60}], "actions": []}
        content = {"conditions": [{"kind": "content_contains",
                                   "text": "hi"}], "actions": []}
        decision = {"outcome": "denied_ceiling", "reason": "feature_off",
                    "action": {"kind": "send_message"}}
        self.assertEqual(
            fc.feature_off_switch_name(rule=burst, decision=decision),
            "FLOW_BURST_CONDITIONS_ENABLED")
        self.assertEqual(
            fc.feature_off_switch_name(rule=voice, decision=decision),
            "FLOW_VOICE_TIME_CONDITIONS_ENABLED")
        self.assertEqual(
            fc.feature_off_switch_name(rule=stream, decision=decision),
            "FLOW_VOICE_TIME_CONDITIONS_ENABLED")
        self.assertEqual(
            fc.feature_off_switch_name(rule=content, decision=decision),
            "FLOW_CONTENT_TRIGGERS_ENABLED")
        self.assertEqual(
            fc.feature_off_switch_name(
                decision={"reason": "feature_off",
                          "action": {"kind": "invoke_command"}}),
            "FLOW_INVOKE_ENABLED")
        self.assertEqual(
            fc.feature_off_switch_name(reason="invoke_feature_off"),
            "FLOW_INVOKE_ENABLED")
        self.assertEqual(
            fc.feature_off_switch_name(context="chaining"),
            "FLOW_CHAINING_ENABLED")
        self.assertEqual(
            fc.feature_off_switch_name(decision=decision),
            "FLOW_ENABLED")

    def test_non_feature_denials_map_to_none(self):
        for reason in ("kill_switch_guild", "ceiling_owner_lost",
                       "daily_guild_cap", "trace_reentry", "ok", ""):
            self.assertIsNone(
                fc.feature_off_switch_for_decision(
                    {"reason": reason, "action": {"kind": "send_message"}},
                    rule=burst_record()),
                reason)
        self.assertEqual(
            fc.feature_off_switches_for_decisions(
                [{"reason": "kill_switch_global",
                  "action": {"kind": "send_message"}}],
                rule=burst_record()),
            [])

    def test_disabled_gate_reads_env(self):
        self.assertEqual(
            fc.disabled_feature_switch_for_rule(
                burst_record(), env={}),
            "FLOW_BURST_CONDITIONS_ENABLED")
        self.assertIsNone(
            fc.disabled_feature_switch_for_rule(
                burst_record(),
                env={"FLOW_BURST_CONDITIONS_ENABLED": "1"}))


class TestBotTestReplyFeatureOff(unittest.TestCase):
    def _test_reply(self, record, lang):
        return run_command(
            record, Flows.akis_test.callback, lang,
            {"FLOW_ENABLED": "1"}, name=record["name"])

    def test_burst_reply_names_switch_en_and_tr(self):
        for lang in ("en", "tr"):
            joined = self._test_reply(burst_record(), lang)
            sentence = load_locale(lang)["feature_off"].format(
                switch="FLOW_BURST_CONDITIONS_ENABLED")
            self.assertIn(sentence, joined, lang)
            self.assertIn("FLOW_BURST_CONDITIONS_ENABLED", joined, lang)
            # Raw audit reason line stays as dispatched.
            self.assertIn("feature_off", joined, lang)

    def test_voice_reply_names_its_switch(self):
        record = {
            "id": "r-voice", "name": "Voice1", "state": "draft",
            "version": "v1", "event_type": "voice_leave",
            "conditions": [{"kind": "voice_minutes_at_least",
                            "minutes": 60}],
            "actions": [{"kind": "send_message", "template": "long"}],
            "created_by": "1002", "tier": "L1",
            "owner_role_ids_snapshot": [],
        }
        joined = self._test_reply(record, "en")
        self.assertIn("FLOW_VOICE_TIME_CONDITIONS_ENABLED", joined)
        self.assertNotIn("FLOW_BURST_CONDITIONS_ENABLED", joined)

    def test_content_reply_names_its_switch(self):
        record = {
            "id": "r-content", "name": "Content1", "state": "draft",
            "version": "v1", "event_type": "message_created",
            "conditions": [{"kind": "content_contains", "text": "hi"}],
            "actions": [{"kind": "send_message", "template": "noted"}],
            "created_by": "1002", "tier": "L1",
            "owner_role_ids_snapshot": [],
        }
        joined = self._test_reply(record, "tr")
        self.assertIn("FLOW_CONTENT_TRIGGERS_ENABLED", joined)
        self.assertNotIn("FLOW_BURST_CONDITIONS_ENABLED", joined)

    def test_non_feature_denial_unchanged(self):
        # Global kill switch: existing hint, no feature_off sentence.
        record = {
            "id": "r-plain", "name": "Plain1", "state": "draft",
            "version": "v1", "event_type": "voice_join",
            "conditions": [],
            "actions": [{"kind": "send_message", "template": "hi"}],
            "created_by": "1002", "tier": "L1",
            "owner_role_ids_snapshot": [],
        }
        joined = run_command(
            record, Flows.akis_test.callback, "en",
            {"FLOW_ENABLED": ""}, name="Plain1")
        self.assertIn(load_locale("en")["kill_switch_hint"], joined)
        self.assertNotIn("FLOW_BURST_CONDITIONS_ENABLED", joined)
        self.assertNotIn(
            load_locale("en")["feature_off"].format(switch="FLOW_ENABLED"),
            joined)

    def test_enable_reply_names_switch_not_bare_not_tested(self):
        joined = run_command(
            burst_record(), Flows.akis_enable.callback, "en",
            {"FLOW_ENABLED": "1"}, rest="Burst1")
        self.assertIn("not_tested", joined)
        self.assertIn("FLOW_BURST_CONDITIONS_ENABLED", joined)

    def test_ekle_reply_warns_switch_at_save_time(self):
        record = burst_record()
        record["name"] = "Other"
        joined = run_command(
            record, Flows.akis_ekle.callback, "en",
            {"FLOW_ENABLED": "1"},
            rest="Burst1 | on=message_created | msg_burst=3/60s | "
                 "action=send_message text=hi")
        self.assertIn("FLOW_BURST_CONDITIONS_ENABLED", joined)


class TestWebPreviewFeatureOff(unittest.TestCase):
    def test_preview_views_name_switch_reason_unchanged(self):
        from web.api import main as api_main

        record = burst_record()
        decisions = [{
            "rule_id": "r-burst", "outcome": "denied_ceiling",
            "reason": "feature_off", "dry_run": True, "rendered": None,
            "action": {"kind": "send_message"},
        }]
        views = api_main._flow_decision_views(fc, record, decisions)
        self.assertEqual(views[0]["reason"], "feature_off")
        self.assertEqual(views[0]["feature_off_switch"],
                         "FLOW_BURST_CONDITIONS_ENABLED")
        self.assertIn("FLOW_BURST_CONDITIONS_ENABLED", views[0]["message"])
        self.assertIn(
            "FLOW_BURST_CONDITIONS_ENABLED",
            api_main._flow_preview_message(fc, record, decisions))

    def test_preview_views_non_feature_unchanged(self):
        from web.api import main as api_main

        record = burst_record()
        decisions = [{
            "rule_id": "r-burst", "outcome": "denied_rate",
            "reason": "actor_cooldown", "dry_run": True, "rendered": None,
            "action": {"kind": "send_message"},
        }]
        views = api_main._flow_decision_views(fc, record, decisions)
        self.assertNotIn("feature_off_switch", views[0])
        self.assertNotIn("message", views[0])
        self.assertIsNone(
            api_main._flow_preview_message(fc, record, decisions))


if __name__ == "__main__":
    unittest.main()
