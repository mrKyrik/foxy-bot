"""FLOW7-CEILREASON: distinct ceiling denial reasons.

Persona-mod L1 grant_role was denied ``ceiling_owner_lost`` (opaque,
same code as the empty-snapshot deadlock) when the snapshot was
stamped fine but the creator no longer held manage_roles/admin.

Pins:
- snapshot present + owner lacks the required Discord permission
  (grant/revoke: manage_roles; timeout/untimeout: moderate_members)
  -> ``ceiling_owner_perm_lost`` (core, bot dry-run, web preview in
  test_flows_api.py);
- empty/missing snapshot + same perm loss -> ``ceiling_owner_lost``;
- owner-admin / guild-owner paths still pass (``None``);
- hierarchy denials keep ``ceiling_owner_lost``;
- dispatch denial/suspend semantics unchanged for the new reason
  (live fire: denied_ceiling + suspend_rule, action_tier untouched).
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
from test_flow_redteam import (  # noqa: E402
    ROLE_ID, ceiling_ctx, decide, make_event, make_rule, run,
)
from Commands.flows import Flows  # noqa: E402

NEW = "ceiling_owner_perm_lost"
OLD = "ceiling_owner_lost"


class TestCoreReasonTable(unittest.TestCase):
    def test_grant_revoke_snapshot_present_no_perm(self):
        for kind in ("grant_role", "revoke_role"):
            action = {"kind": kind, "role_id": ROLE_ID}
            for perms in (set(), {"moderate_members"}, {"manage_guild"}):
                self.assertEqual(
                    fc.ceiling_denial(make_rule(), action,
                                      ceiling_ctx(owner_permissions=perms)),
                    NEW, (kind, perms))

    def test_timeout_snapshot_present_no_perm(self):
        for kind in ("timeout_member", "untimeout_member"):
            action = {"kind": kind, "minutes": 30}
            self.assertEqual(
                fc.ceiling_denial(make_rule(), action,
                                  ceiling_ctx(owner_permissions={"manage_roles"})),
                NEW, kind)

    def test_empty_snapshot_keeps_old_reason(self):
        empty = {"snapshot_owner_role_ids": set()}
        grant = {"kind": "grant_role", "role_id": ROLE_ID}
        self.assertEqual(
            fc.ceiling_denial(make_rule(), grant,
                              ceiling_ctx(owner_permissions=set(), **empty)),
            OLD)
        timeout = {"kind": "timeout_member", "minutes": 30}
        self.assertEqual(
            fc.ceiling_denial(make_rule(), timeout,
                              ceiling_ctx(owner_permissions=set(), **empty)),
            OLD)

    def test_owner_admin_and_guild_owner_pass(self):
        grant = {"kind": "grant_role", "role_id": ROLE_ID}
        self.assertIsNone(fc.ceiling_denial(
            make_rule(), grant,
            ceiling_ctx(owner_permissions={"administrator"})))
        timeout = {"kind": "timeout_member", "minutes": 30}
        self.assertIsNone(fc.ceiling_denial(
            make_rule(), timeout,
            ceiling_ctx(owner_permissions={"administrator"})))
        # Guild owner needs no live perm flag either.
        self.assertIsNone(fc.ceiling_denial(
            make_rule(), grant,
            ceiling_ctx(owner_permissions=set(), owner_is_guild_owner=True)))

    def test_hierarchy_denial_keeps_old_reason(self):
        # Role exactly at the owner's top: hierarchy loss, not perm loss.
        grant = {"kind": "grant_role", "role_id": ROLE_ID}
        self.assertEqual(
            fc.ceiling_denial(make_rule(), grant,
                              ceiling_ctx(target_role_position=10)),
            OLD)

    def test_live_dispatch_denied_and_suspends_like_old_reason(self):
        rule = make_rule(actions=[{"kind": "grant_role", "role_id": ROLE_ID}])
        decisions = decide(
            make_event(), [rule],
            ctx_for=lambda r, a, e: ceiling_ctx(owner_permissions=set()))
        self.assertEqual(decisions[0]["outcome"], "denied_ceiling")
        self.assertEqual(decisions[0]["reason"], NEW)
        self.assertTrue(decisions[0]["suspend_rule"])
        # Tier mapping untouched by the reason rename.
        self.assertEqual(fc.ACTION_TIERS["grant_role"], "L1")
        self.assertEqual(fc.rule_tier(rule), "L1")


def _perms(**kw):
    flags = {k: False for k in (
        "administrator", "manage_guild", "manage_roles", "kick_members",
        "ban_members", "mention_everyone", "moderate_members",
        "send_messages", "view_channel", "manage_nicknames",
        "add_reactions")}
    flags.update(kw)
    return NS(**flags)


def _bot_dry_run(*, owner_perms, snapshot):
    """Run ``f.akıs test`` against a grant_role rule; return sent text."""
    sent = []
    snap_role = NS(id=4004, name="Snap", position=10, permissions=_perms())
    target_role = NS(id=4003, name="Hedef", position=1, permissions=_perms())
    channel = NS(id=2002, name="duyurular")
    owner = NS(id=1002, bot=False, display_name="Mod", roles=[snap_role],
               top_role=NS(position=10), guild_permissions=owner_perms)
    guild = NS(id=3001, name="Srv", owner_id=9999,
               roles=[snap_role, target_role], channels=[channel],
               members=[owner],
               me=NS(id=9001, top_role=NS(position=20),
                     guild_permissions=_perms(
                         manage_roles=True, moderate_members=True,
                         send_messages=True, view_channel=True)))
    guild.get_role = lambda rid: target_role if str(rid) == "4003" else None
    guild.get_channel = lambda cid: channel if str(cid) == "2002" else None
    guild.get_member = lambda mid: owner if str(mid) == "1002" else None
    record = {
        "id": "r1", "name": "CEIL7", "state": "draft", "version": "v1",
        "event_type": "voice_join", "conditions": [],
        "actions": [{"kind": "grant_role", "role_id": "4003"}],
        "created_by": "1002", "owner_role_ids_snapshot": list(snapshot),
    }

    class DB:
        async def get_flow_rule_by_name(self, guild_id, name):
            return dict(record) if name == "CEIL7" else None

        async def get_flow_rules(self, guild_id, states=None):
            return [dict(record)]

        async def record_flow_execution(self, guild_id, row):
            return None

        async def count_flow_dry_runs(self, guild_id, rule_id, version):
            return 0

        async def update_flow_rule(self, guild_id, rule_id, rec):
            return True

    db = DB()
    ctx = NS(guild=guild, author=owner, bot=NS(db=db), channel=channel)

    async def _send(content=None, **kwargs):
        sent.append(content or "")

    ctx.send = _send
    cog = Flows(NS(db=db))

    async def _go():
        await cog.akis_test.callback(cog, ctx, name="CEIL7")

    with patch.dict(os.environ, {"FLOW_ENABLED": "1"}):
        run(_go())
    return "\n".join(sent)


class TestBotDryRunReason(unittest.TestCase):
    def test_snapshot_present_no_perm_new_reason(self):
        text = _bot_dry_run(
            owner_perms=_perms(manage_guild=True), snapshot=["4004"])
        self.assertIn("denied_ceiling", text)
        self.assertIn(NEW, text)
        self.assertNotIn(f"({OLD})", text)

    def test_empty_snapshot_old_reason(self):
        text = _bot_dry_run(
            owner_perms=_perms(manage_guild=True), snapshot=[])
        self.assertIn("denied_ceiling", text)
        self.assertIn(f"({OLD})", text)
        self.assertNotIn(NEW, text)

    def test_owner_admin_passes_dry_run(self):
        text = _bot_dry_run(
            owner_perms=_perms(manage_guild=True, administrator=True),
            snapshot=["4004"])
        self.assertNotIn("denied_ceiling", text)
        self.assertNotIn(NEW, text)


if __name__ == "__main__":
    unittest.main()
