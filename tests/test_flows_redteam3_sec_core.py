"""FLOW3-REDTEAM round 3 pins RT3-01 + RT3-04 (copied relevant classes).

Source: night/flow3-redteam tests/test_flows_redteam3.py at ab87ac8
(report flow3-redteam-report.md, scratch). Only the ceiling
owner-perm/snapshot tests (RT3-01) and approval-forgery tests
(RT3-04) are copied here; all four were red at ab87ac8 and are the
acceptance pins for the flow4-sec-core fix.
"""
import inspect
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
    ACTOR_ID, CHANNEL_ID, GUILD_ID, OWNER_ID, ROLE_ID,
    FakeFlowDB, ceiling_ctx, decide, make_event, make_rule, run,
)
from Commands.flows import Flows  # noqa: E402


def _bot_perms(*extra):
    return {"manage_roles", "moderate_members", "send_messages",
            "view_channel", "add_reactions", "manage_nicknames", *extra}



class TestCeilingOwnerPermSnapshotRT301(unittest.TestCase):
    def test_add_reaction_requires_live_owner_add_reactions(self):
        # Header contract (core/flows.py ACTION_TIERS comment): the
        # owner must hold add_reactions. Today only the bot is checked.
        denial = fc.ceiling_denial(
            {}, {"kind": "add_reaction", "emoji": "x"},
            ceiling_ctx(owner_permissions=set(), bot_permissions=_bot_perms()))
        self.assertIsNotNone(denial)

    def test_empty_snapshot_fails_closed_for_rewards_and_sends(self):
        # Empty/missing snapshot makes the subset check vacuous
        # (core/flows.py snapshot bound): an author who lost every
        # snapshotted role keeps minting XP/coins and sending.
        for action in ({"kind": "grant_xp", "amount": 10},
                       {"kind": "grant_coins", "amount": 10},
                       {"kind": "send_message", "channel_id": CHANNEL_ID,
                        "template": "hi"}):
            ctx = ceiling_ctx(owner_permissions=set(),
                              bot_permissions=_bot_perms(),
                              snapshot_owner_role_ids=set(),
                              owner_role_ids=set())
            self.assertIsNotNone(
                fc.ceiling_denial({}, action, ctx), action["kind"])

class TestApprovalHashForgery(unittest.TestCase):
    def test_can_enable_ignores_rule_dict_l0_bypass_flag(self):
        # The bypass must be an explicit, audited caller argument —
        # a flag inside the (tamperable) rule dict must not self-grant.
        rule = make_rule(
            state="testing", _l0_bypass=True,
            actions=[{"kind": "send_message", "channel_id": CHANNEL_ID,
                      "template": "hi"}])
        allowed, _reason = fc.can_enable(rule, dry_runs_for_version=0)
        self.assertFalse(allowed)

    def test_unknown_action_kind_never_tiers_as_l0(self):
        self.assertEqual(fc.rule_tier({"actions": [{"kind": "invoke_command_x"}]}),
                         "L3")
        allowed, _ = fc.can_enable(
            {"state": "testing", "actions": [{"kind": "invoke_command_x"}],
             "_l0_bypass": True},
            dry_runs_for_version=0)
        self.assertFalse(allowed)

