"""FLOW4-SEC-RENDER pins copied from night/flow3-redteam
tests/test_flows_redteam3.py::TestTemplateAndContentInjection (MED:
literal mention/bidi in render + dry-run preview ping leak).
Verbatim class; imports trimmed to what the class needs.
"""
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

from core import flows as fc  # noqa: E402
from test_flow_redteam import run  # noqa: E402
from Commands.flows import Flows  # noqa: E402


class TestTemplateAndContentInjection(unittest.TestCase):
    def test_admin_literal_mention_markup_is_neutralised_on_render(self):
        rendered = fc.render_template("hi <@123> <@&456> <#789>", {})
        self.assertNotIn("<@", rendered)
        self.assertNotIn("<#", rendered)

    def test_literal_bidi_survives_neither_render_nor_nickname(self):
        self.assertNotIn("‪", fc.render_template("x‪y", {}))
        self.assertNotIn("‪",
                         fc.sanitise_nickname("bad‪ <@123>"))

    def test_dry_run_preview_send_is_mention_safe(self):
        # akis_test echoes rendered text (incl. {user} -> <@id> and any
        # surviving literal <@...>) via bare ctx.send: discord.py's
        # default AllowedMentions pings. Preview sends must carry the
        # same all-off mentions policy as live sends.
        sent = []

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
            "actions": [{"kind": "send_message",
                         "template": "hi {user} <@999888777666555444>"}],
            "created_by": "1002", "tier": "L0",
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
        ctx = NS(guild=guild, author=author, bot=NS(db=db), channel=channel)

        async def _send(content=None, **kwargs):
            sent.append((content, kwargs))

        ctx.send = _send
        cog = Flows(NS(db=db))

        async def _go():
            await cog.akis_test.callback(cog, ctx, name="T1")

        with patch.dict(os.environ, {"FLOW_ENABLED": "1"}):
            run(_go())
        self.assertTrue(sent, "akiş test produced no preview send")
        for _content, kwargs in sent:
            mentions = kwargs.get("allowed_mentions")
            self.assertIsNotNone(
                mentions, "dry-run preview ctx.send lacks allowed_mentions")
            self.assertFalse(mentions.everyone)
            self.assertFalse(mentions.users)
            self.assertFalse(mentions.roles)


if __name__ == "__main__":
    unittest.main()
