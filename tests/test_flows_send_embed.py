"""FLOW6 send_embed action pins (FLOW-PHASE4-DESIGN section 6).

Caps (save-time literal reject + render clip), closed colour palette /
hex validation, sec-render sanitisation (literal mentions/bidi
neutralised, intended {user} mention preserved), shared send cap,
L1 tier, graph params, bot parser, and cog execution against a
FakeDB (live fire sends a real discord.Embed to the channel;
dry-run sends nothing and never pings), plus audit action_kind.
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
os.environ.setdefault("FLOW_ENABLED", "1")

from Commands.flows import Flows, _parse_action_segment  # noqa: E402
from core import flows as fc  # noqa: E402

GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"
ACTOR_ID = "900000000000000003"
ROLE_ID = "900000000000000010"
CHANNEL_ID = "900000000000000020"


def rule_with(actions, **over):
    body = {"event_type": "voice_join", "conditions": [], "actions": actions}
    body.update(over)
    return body


def embed_action(**over):
    action = {"kind": "send_embed", "title": "Hi {user}",
              "template": "Welcome {user.name}", "color": "red",
              "footer": "flow"}
    action.update(over)
    return action


class TestCapsAndColor(unittest.TestCase):
    def test_exact_caps_ok_over_reject(self):
        ok, reason, norm = fc.validate_rule(rule_with([embed_action(
            title="t" * 256, template="d" * 4096, footer="f" * 2048)]))
        self.assertTrue(ok, reason)
        self.assertEqual(norm["actions"][0]["color"], 0xED4245)
        for field, over in (("title", "t" * 257), ("template", "d" * 4097),
                            ("footer", "f" * 2049)):
            ok, reason, _ = fc.validate_rule(rule_with([embed_action(**{field: over})]))
            self.assertEqual((ok, reason), (False, "template_too_long"), field)

    def test_title_only_and_text_alias_ok_empty_reject(self):
        ok, reason, _ = fc.validate_rule(rule_with(
            [{"kind": "send_embed", "text": "body only"}]))
        self.assertTrue(ok, reason)
        ok, reason, _ = fc.validate_rule(rule_with(
            [{"kind": "send_embed", "color": "red"}]))
        self.assertEqual((ok, reason), (False, "bad_action_params"))

    def test_bad_color_rejected_good_forms_normalised(self):
        for bad in ("notacolor", "#xyz", "#1234567", "", 0x1000000, -1,
                    True, 1.5, ["red"]):
            ok, reason, _ = fc.validate_rule(rule_with([embed_action(color=bad)]))
            self.assertEqual((ok, reason), (False, "bad_color"), repr(bad))
        for good, expect in (("RED", 0xED4245), ("blurple", 0x5865F2),
                             ("#00ff00", 0x00FF00), ("0xABC", 0xABC),
                             ("255", 255), (42, 42)):
            ok, reason, norm = fc.validate_rule(rule_with([embed_action(color=good)]))
            self.assertTrue(ok, (good, reason))
            self.assertEqual(norm["actions"][0]["color"], expect, repr(good))
        self.assertIsNone(fc.parse_embed_color("grey-ish"))
        self.assertIsNone(fc.parse_embed_color(None))

    def test_shared_send_cap_and_tier(self):
        ok, reason, _ = fc.validate_rule(rule_with([
            {"kind": "send_message", "template": "hi"}, embed_action()]))
        self.assertEqual((ok, reason), (False, "too_many_send_actions"))
        ok, reason, norm = fc.validate_rule(rule_with([embed_action()]))
        self.assertTrue(ok, reason)
        self.assertEqual(fc.ACTION_TIERS["send_embed"], "L1")
        record = {"actions": norm["actions"]}
        self.assertEqual(fc.rule_tier(record), "L1")
        allowed, reason = fc.can_enable(
            record, dry_runs_for_version=0, allow_l0_bypass=True)
        self.assertFalse(allowed)
        self.assertEqual(reason, "not_tested")


class TestRenderSanitisation(unittest.TestCase):
    def test_injection_neutralised_intended_mention_preserved(self):
        action = embed_action(
            title="hi <@999999999999999999> @everyone \u202e {user}",
            template="literal <@&123> and <#" + CHANNEL_ID + "> {user}",
            footer="bye @here \u2066")
        out = fc.render_embed(action, {"user_id": ACTOR_ID})
        self.assertIn("<@" + ACTOR_ID + ">", out["title"])  # intended {user}
        self.assertNotIn("\u202e", out["title"])
        self.assertNotIn("@everyone", out["title"].replace("@\u200beveryone", ""))
        self.assertIn("@\u200beveryone", out["title"])
        self.assertIn("<\u200b@&123>", out["description"])
        self.assertIn("<\u200b#" + CHANNEL_ID + ">", out["description"])
        self.assertNotIn("\u2066", out["footer"] or "")
        self.assertIn("@\u200bhere", out["footer"])
        self.assertEqual(out["color"], 0xED4245)

    def test_render_clips_tampered_overlong_fields(self):
        out = fc.render_embed(
            {"kind": "send_embed", "title": "t" * 300,
             "template": "d" * 5000, "footer": "f" * 3000}, {})
        self.assertEqual(len(out["title"]), 256)
        self.assertEqual(len(out["description"]), 4096)
        self.assertEqual(len(out["footer"]), 2048)


class TestGraphAndParser(unittest.TestCase):
    def _graph(self, params):
        return {"nodes": [
            {"id": "t", "type": "trigger", "kind": "voice_join", "params": {}},
            {"id": "a", "type": "action", "kind": "send_embed", "params": params},
        ], "edges": [{"from": "t", "to": "a"}]}

    def test_graph_round_trip_and_unknown_param_reject(self):
        params = {"title": "Hi", "template": "Body {user}",
                  "color": "#112233", "footer": "f", "channel_id": CHANNEL_ID}
        ok, reason, norm = fc.graph_to_rule(self._graph(params), name="Embed rule")
        self.assertTrue(ok, reason)
        self.assertEqual(norm["actions"][0]["color"], 0x112233)
        ok, reason, _ = fc.graph_to_rule(
            self._graph({**params, "everyone": True}), name="x")
        self.assertFalse(ok)
        self.assertEqual(reason, "bad_params")

    def test_parser_multiline_fields_any_order_and_bad_color(self):
        action, err = _parse_action_segment(
            "action=send_embed title=Hello {user} color=teal channel="
            + CHANNEL_ID + " footer=see you text=Welcome {user.name} now")
        self.assertEqual(err, "")
        self.assertEqual(action["title"], "Hello {user}")
        self.assertEqual(action["template"], "Welcome {user.name} now")
        self.assertEqual(action["footer"], "see you")
        self.assertEqual(action["color"], 0x1ABC9C)
        self.assertEqual(action["channel_id"], CHANNEL_ID)
        ok, reason, _ = fc.validate_rule(rule_with([action]))
        self.assertTrue(ok, reason)
        action, err = _parse_action_segment(
            "action=send_embed text=hi color=notacolor")
        self.assertEqual((action, err), (None, "bad_color"))
        action, err = _parse_action_segment("action=send_embed color=red")
        self.assertEqual((action, err), (None, "bad_template"))


def perms(**over):
    flags = {"administrator": False, "manage_guild": True,
             "manage_roles": True, "moderate_members": True,
             "send_messages": True, "view_channel": True,
             "embed_links": True, "kick_members": False,
             "ban_members": False, "mention_everyone": False,
             "add_reactions": False, "manage_nicknames": False}
    flags.update(over)
    return SimpleNamespace(**flags)


class FakeChannel:
    def __init__(self):
        self.id = int(CHANNEL_ID)
        self.name = "general"
        self.send = AsyncMock()
        self.permissions_for = lambda member: perms()


class FakeGuild:
    def __init__(self):
        self.id = int(GUILD_ID)
        self.name = "Server"
        self.owner_id = int(OWNER_ID)
        self._channel = FakeChannel()
        self._role = SimpleNamespace(id=int(ROLE_ID), position=5,
                                     permissions=perms())
        self._owner = SimpleNamespace(
            id=int(OWNER_ID), top_role=SimpleNamespace(position=10),
            roles=[self._role], guild_permissions=perms())
        self.me = SimpleNamespace(top_role=SimpleNamespace(position=20),
                                  guild_permissions=perms())
        self.members = [self._owner]

    def get_member(self, member_id):
        return self._owner if str(member_id) == OWNER_ID else None

    def get_role(self, role_id):
        return self._role if str(role_id) == ROLE_ID else None

    def get_channel(self, channel_id):
        return self._channel if str(channel_id) == CHANNEL_ID else None


class FakeDB:
    def __init__(self, rules):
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

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules[str(rule_id)] = dict(record)


def make_event():
    return {"type": "voice_join", "guild_id": GUILD_ID, "actor_id": ACTOR_ID,
            "actor_is_bot": False, "actor_role_ids": set(),
            "channel_id": CHANNEL_ID, "trace_id": "trace-embed",
            "depth": 0, "origin": "user",
            "values": {"user_id": ACTOR_ID, "user_name": "Actor",
                       "server_name": "Server", "channel_id": CHANNEL_ID,
                       "channel_name": "general"}}


def make_rule():
    ok, reason, norm = fc.validate_rule(rule_with([embed_action()]))
    assert ok, reason
    return {"id": "rule-embed", "name": "Embed rule",
            "event_type": norm["event_type"], "conditions": [],
            "actions": norm["actions"], "state": "enabled",
            "created_by": OWNER_ID, "owner_role_ids_snapshot": [ROLE_ID],
            "cooldown_seconds": 0, "version": "v1"}


class TestCogExecution(unittest.TestCase):
    def _handle(self, cog, guild, actor, rule, dry_run=False):
        async def _run():
            with patch("core.anti_nuke.is_guild_locked",
                       new=AsyncMock(return_value=False)):
                return await cog.handle_event(
                    make_event(), guild, actor, guild._channel,
                    dry_run=dry_run, rules=[rule])
        return asyncio.run(_run())

    def _actor(self):
        return SimpleNamespace(id=int(ACTOR_ID), bot=False,
                               display_name="Actor", roles=[],
                               top_role=SimpleNamespace(position=1))

    def test_live_fire_sends_embed_and_audits_kind(self):
        guild, rule = FakeGuild(), make_rule()
        db = FakeDB([rule])
        cog = Flows(SimpleNamespace(db=db))
        decisions = self._handle(cog, guild, self._actor(), rule)
        self.assertEqual(decisions[0]["outcome"], "executed", decisions)
        guild._channel.send.assert_awaited_once()
        kwargs = guild._channel.send.await_args.kwargs
        embed = kwargs["embed"]
        self.assertEqual(embed.title, "Hi <@" + ACTOR_ID + ">")
        self.assertEqual(embed.description, "Welcome Actor")
        self.assertEqual(embed.color.value, 0xED4245)
        self.assertEqual(embed.footer.text, "flow")
        self.assertFalse(kwargs["allowed_mentions"].everyone)
        self.assertFalse(kwargs["allowed_mentions"].users)
        self.assertFalse(kwargs["allowed_mentions"].roles)
        self.assertEqual(len(db.audit), 1)
        self.assertEqual(db.audit[0]["action_kind"], "send_embed")
        self.assertEqual(db.audit[0]["action_tier"], "L1")
        self.assertEqual(db.audit[0]["outcome"], "executed")

    def test_dry_run_sends_nothing(self):
        guild, rule = FakeGuild(), make_rule()
        db = FakeDB([rule])
        cog = Flows(SimpleNamespace(db=db))
        decisions = self._handle(cog, guild, self._actor(), rule, dry_run=True)
        self.assertEqual(decisions[0]["outcome"], "dry_run", decisions)
        self.assertIsNotNone(decisions[0].get("embed"))
        guild._channel.send.assert_not_awaited()
        self.assertEqual(db.audit[0]["action_kind"], "send_embed")
        self.assertEqual(db.audit[0]["outcome"], "dry_run")

    def test_missing_embed_links_denies_live(self):
        guild, rule = FakeGuild(), make_rule()
        guild._channel.permissions_for = lambda m: perms(embed_links=False)
        db = FakeDB([rule])
        cog = Flows(SimpleNamespace(db=db))
        decisions = self._handle(cog, guild, self._actor(), rule)
        self.assertEqual(decisions[0]["outcome"], "denied_ceiling", decisions)
        guild._channel.send.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
