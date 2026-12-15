"""RT3-09 residual: bot enable path must trip the channel ceiling.

The core ceiling (``core.flows.ceiling_denial``) refuses a
``send_message`` action when ``target_channel_missing`` is set, and
the web enable loop builds that flag. The bot enable loop
(``Commands/flows.akis enable``) built only ``_ceiling_ctx``, which
never set the flag -- fire time goes through ``_send_ctx``, which
does. So a send rule pointing at a deleted channel could be enabled
from Discord with a clean ceiling pass and only fail at fire time.

Pins:
- ``_ceiling_ctx`` sets ``target_channel_missing`` for a
  ``send_message`` whose channel does not resolve (and clears it
  when the channel resolves).
- Other action kinds are unaffected, even with a stray bogus
  ``channel_id`` on the action.
- ``akis enable`` denies the dangling send rule (no persist) and
  still enables a non-send rule carrying a bogus ``channel_id``.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import Flows  # noqa: E402

GUILD_ID = "3001"
OWNER_ID = "1001"
CHANNEL_ID = "2002"
MISSING_CHANNEL_ID = "2999"


def run(coro):
    return asyncio.run(coro)


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
        "add_reactions": False, "manage_nicknames": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def make_guild():
    channel = SimpleNamespace(id=int(CHANNEL_ID), name="duyurular")
    owner = SimpleNamespace(
        id=int(OWNER_ID), bot=False, name="Owner",
        # Integration2 RT3-01: enable stamps the owner snapshot and an
        # empty snapshot fail-closes (ceiling_owner_lost) before the
        # RT3-09 channel check, so the owner must hold a role here.
        roles=[SimpleNamespace(id=777001)],
        top_role=SimpleNamespace(position=10),
        guild_permissions=perms(manage_guild=True, manage_roles=True))
    guild = SimpleNamespace(
        id=int(GUILD_ID), name="Server", owner_id=9999,
        roles=[], channels=[channel], members=[owner],
        me=SimpleNamespace(
            id=9001, top_role=SimpleNamespace(position=20),
            guild_permissions=perms(
                manage_roles=True, send_messages=True, view_channel=True,
                add_reactions=True, manage_nicknames=True,
                moderate_members=True)),
    )
    guild.get_role = lambda rid: None
    guild.get_channel = lambda cid: channel if str(cid) == CHANNEL_ID else None
    guild.get_member = lambda mid: owner if str(mid) == OWNER_ID else None
    return guild


def make_rule(actions, **overrides):
    rule = {
        "id": "r1", "name": "BOTCEIL", "event_type": "voice_join",
        "conditions": [], "actions": actions, "state": "testing",
        "version": "v1", "created_by": OWNER_ID,
        "owner_role_ids_snapshot": [],
    }
    rule.update(overrides)
    return rule


class StubDB:
    """Minimal flow DB: one seeded rule, dry-run recorded."""

    def __init__(self, record):
        self.record = record
        self.updated = []

    async def get_flow_rule_by_name(self, guild_id, name):
        return dict(self.record) if self.record.get("name") == name else None

    async def get_flow_rules(self, guild_id, states=None):
        return [dict(self.record)]

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return 1

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.updated.append(dict(record))


def make_ctx(db, guild, sent):
    author = SimpleNamespace(
        id=1002, bot=False, display_name="Admin", roles=[],
        guild_permissions=perms(manage_guild=True))
    ctx = SimpleNamespace(guild=guild, author=author,
                          bot=SimpleNamespace(db=db))

    async def _send(content=None, **kwargs):
        sent.append(content)

    ctx.send = _send
    ctx.channel = guild.channels[0]
    return ctx


def make_cog(db):
    return Flows(SimpleNamespace(db=db))


class TestCeilingCtxChannelMissing(unittest.TestCase):
    def _built(self, action):
        guild = make_guild()
        cog = make_cog(StubDB(make_rule([action])))
        rule = {"created_by": OWNER_ID, "owner_role_ids_snapshot": []}
        return cog._ceiling_ctx(guild, rule, action, None)

    def test_send_to_missing_channel_sets_flag(self):
        built = self._built({"kind": "send_message",
                             "channel_id": MISSING_CHANNEL_ID,
                             "template": "hi"})
        self.assertTrue(built["target_channel_missing"])

    def test_send_to_resolvable_channel_clears_flag(self):
        built = self._built({"kind": "send_message",
                             "channel_id": CHANNEL_ID, "template": "hi"})
        self.assertFalse(built["target_channel_missing"])

    def test_send_without_channel_id_is_not_flagged(self):
        # No explicit target: fire time falls back to the event
        # channel via _send_ctx, mirroring the web ctx builder.
        built = self._built({"kind": "send_message", "template": "hi"})
        self.assertFalse(built["target_channel_missing"])

    def test_send_with_malformed_channel_id_fails_closed(self):
        built = self._built({"kind": "send_message",
                             "channel_id": "not-a-channel",
                             "template": "hi"})
        self.assertTrue(built["target_channel_missing"])

    def test_other_kinds_unaffected_by_bogus_channel_id(self):
        for action in (
                {"kind": "grant_coins", "amount": 5,
                 "channel_id": MISSING_CHANNEL_ID},
                {"kind": "add_reaction", "emoji": "fire",
                 "channel_id": MISSING_CHANNEL_ID},
                {"kind": "grant_xp", "amount": 5}):
            built = self._built(action)
            self.assertFalse(built["target_channel_missing"], action)


class TestBotEnableCeiling(unittest.TestCase):
    def _enable(self, record):
        db = StubDB(record)
        guild = make_guild()
        sent = []
        cog = make_cog(db)
        ctx = make_ctx(db, guild, sent)

        async def _go():
            await cog.akis_enable.callback(cog, ctx, rest=record["name"])

        run(_go())
        return db, sent

    def test_enable_denied_for_send_rule_with_unresolvable_channel(self):
        record = make_rule([{
            "kind": "send_message", "channel_id": MISSING_CHANNEL_ID,
            "template": "hi"}])
        db, sent = self._enable(record)
        self.assertEqual(db.updated, [])
        self.assertTrue(
            any(s and "target_channel_missing" in s for s in sent), sent)

    def test_enable_allowed_for_send_rule_with_resolvable_channel(self):
        record = make_rule([{
            "kind": "send_message", "channel_id": CHANNEL_ID,
            "template": "hi"}])
        db, sent = self._enable(record)
        self.assertEqual(len(db.updated), 1)
        self.assertEqual(db.updated[0]["state"], "enabled")

    def test_enable_unaffected_for_other_kind_with_bogus_channel(self):
        # A non-send rule carrying a stray channel_id must not trip
        # the send-target ceiling.
        record = make_rule([{
            "kind": "grant_coins", "amount": 5,
            "channel_id": MISSING_CHANNEL_ID}])
        db, sent = self._enable(record)
        self.assertEqual(len(db.updated), 1)
        self.assertEqual(db.updated[0]["state"], "enabled")


if __name__ == "__main__":
    unittest.main()
