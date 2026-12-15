"""M-12 regression tests: L2 second-admin approval gate (FIX-3).

Pins the enable-time approval layer for L2 timeout rules
(``timeout_member`` / ``untimeout_member``, RES-1 sections 4.4/4.8,
R19): a single admin (the rule author) can no longer enable an L2
rule; a second admin's hash-bound approval (enabler != author,
bound to the current ``rule_version`` content hash, single-use)
enables it; tampered hashes and content edits invalidate approvals;
L0/L1 enablement is unaffected; fire-time gates stay intact
(approval is enable-time only).
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

import test_flows_api as web_base  # noqa: E402
from Commands.flows import Flows  # noqa: E402
from core import flows as fc  # noqa: E402
from web.api import main as api_main  # noqa: E402
from web.api.main import app  # noqa: E402
import httpx  # noqa: E402

GUILD_ID = "900000000000000001"
AUTHOR_ID = "900000000000000002"
SECOND_ID = "900000000000000003"
ACTOR_ID = "900000000000000004"
ROLE_ID = "900000000000000010"
CHANNEL_ID = "900000000000000020"


def run(coro):
    return asyncio.run(coro)


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
        "manage_nicknames": False, "add_reactions": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def make_rule(**overrides):
    rule = {
        "id": "rule-l2",
        "name": "Leave timeout",
        "guild_id": GUILD_ID,
        "event_type": "voice_leave",
        "conditions": [],
        "actions": [{"kind": "timeout_member", "minutes": 30}],
        "state": "testing",
        "created_by": AUTHOR_ID,
        "owner_role_ids_snapshot": [ROLE_ID],
        "cooldown_seconds": 0,
    }
    rule.update(overrides)
    rule["tier"] = fc.rule_tier(rule)
    return rule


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
        "target_member_top_position": 3,
        "target_is_bot_owner": False,
        "target_is_guild_owner": False,
        "panic_locked": False,
    }
    ctx.update(overrides)
    return ctx


# ---------------------------------------------------------------------------
# Core gate: can_enable + hash-bound approval
# ---------------------------------------------------------------------------

class TestL2ApprovalCore(unittest.TestCase):
    def test_single_admin_enable_denied_for_l2_timeout(self):
        rule = make_rule()
        self.assertEqual(fc.rule_tier(rule), "L2")
        allowed, reason = fc.can_enable(rule, dry_runs_for_version=1)
        self.assertFalse(allowed)
        self.assertEqual(reason, "l2_approval_required")

    def test_second_admin_approval_enables(self):
        rule = make_rule()
        approval = fc.make_l2_approval(rule, SECOND_ID)
        allowed, reason = fc.can_enable(
            rule, dry_runs_for_version=1, enabler_id=SECOND_ID,
            approval=approval)
        self.assertTrue(allowed, reason)

    def test_author_self_approval_denied(self):
        rule = make_rule()
        approval = fc.make_l2_approval(rule, AUTHOR_ID)
        allowed, reason = fc.can_enable(
            rule, dry_runs_for_version=1, enabler_id=AUTHOR_ID,
            approval=approval)
        self.assertFalse(allowed)
        self.assertEqual(reason, "l2_self_approval_denied")

    def test_author_as_enabler_with_second_approval_denied(self):
        # The approver must be the enabler (single-use): handing a
        # second admin's approval to the author-enabler is denied.
        rule = make_rule()
        approval = fc.make_l2_approval(rule, SECOND_ID)
        allowed, reason = fc.can_enable(
            rule, dry_runs_for_version=1, enabler_id=AUTHOR_ID,
            approval=approval)
        self.assertFalse(allowed)
        self.assertEqual(reason, "l2_approval_enabler_mismatch")

    def test_hash_mismatch_and_tamper_denied(self):
        rule = make_rule()
        approval = fc.make_l2_approval(rule, SECOND_ID)
        approval["rule_version"] = "0" * 32
        allowed, reason = fc.can_enable(
            rule, dry_runs_for_version=1, enabler_id=SECOND_ID,
            approval=approval)
        self.assertFalse(allowed)
        self.assertEqual(reason, "l2_approval_hash_mismatch")

    def test_wrong_rule_approval_denied(self):
        rule = make_rule()
        approval = fc.make_l2_approval(rule, SECOND_ID)
        approval["rule_id"] = "some-other-rule"
        allowed, reason = fc.can_enable(
            rule, dry_runs_for_version=1, enabler_id=SECOND_ID,
            approval=approval)
        self.assertFalse(allowed)
        self.assertEqual(reason, "l2_approval_hash_mismatch")

    def test_approval_revoked_when_rule_content_changes(self):
        rule = make_rule()
        approval = fc.make_l2_approval(rule, SECOND_ID)
        edited = dict(rule)
        edited["actions"] = [{"kind": "timeout_member", "minutes": 60}]
        allowed, reason = fc.can_enable(
            edited, dry_runs_for_version=1, enabler_id=SECOND_ID,
            approval=approval)
        self.assertFalse(allowed)
        self.assertEqual(reason, "l2_approval_hash_mismatch")
        # A fresh approval bound to the edited content works again.
        fresh = fc.make_l2_approval(edited, SECOND_ID)
        self.assertTrue(fc.can_enable(
            edited, dry_runs_for_version=1, enabler_id=SECOND_ID,
            approval=fresh)[0])

    def test_untimeout_is_also_gated(self):
        rule = make_rule(actions=[{"kind": "untimeout_member"}])
        self.assertEqual(fc.rule_tier(rule), "L2")
        self.assertEqual(
            fc.can_enable(rule, dry_runs_for_version=1)[1],
            "l2_approval_required")
        approval = fc.make_l2_approval(rule, SECOND_ID)
        self.assertTrue(fc.can_enable(
            rule, dry_runs_for_version=1, enabler_id=SECOND_ID,
            approval=approval)[0])

    def test_approval_does_not_bypass_dry_run(self):
        rule = make_rule()
        approval = fc.make_l2_approval(rule, SECOND_ID)
        allowed, reason = fc.can_enable(
            rule, dry_runs_for_version=0, enabler_id=SECOND_ID,
            approval=approval)
        self.assertFalse(allowed)
        self.assertEqual(reason, "dry_run_required")

    def test_l0_and_l1_unaffected(self):
        l1 = make_rule(actions=[{"kind": "grant_role", "role_id": ROLE_ID}])
        self.assertEqual(fc.rule_tier(l1), "L1")
        # Author enabling own L1 rule: no approval needed (unchanged).
        self.assertTrue(fc.can_enable(
            l1, dry_runs_for_version=1, enabler_id=AUTHOR_ID)[0])
        self.assertTrue(fc.can_enable(l1, dry_runs_for_version=1)[0])
        l0 = make_rule(actions=[{"kind": "send_message",
                                  "template": "hi"}])
        self.assertEqual(fc.rule_tier(l0), "L0")
        self.assertTrue(fc.can_enable(l0, dry_runs_for_version=1)[0])
        # RT3-04 supersedes the old dict-flag bypass: a flag inside
        # the tamperable rule dict must not self-grant; only the
        # explicit caller argument opens the L0 bypass.
        self.assertFalse(fc.can_enable(
            {**l0, "_l0_bypass": True}, dry_runs_for_version=0)[0])
        self.assertTrue(fc.can_enable(
            l0, dry_runs_for_version=0, allow_l0_bypass=True)[0])

    def test_missing_author_fails_closed(self):
        rule = make_rule(created_by="")
        approval = fc.make_l2_approval(rule, SECOND_ID)
        allowed, reason = fc.can_enable(
            rule, dry_runs_for_version=1, enabler_id=SECOND_ID,
            approval=approval)
        self.assertFalse(allowed)
        self.assertEqual(reason, "l2_approval_required")

    def test_fire_time_gates_intact_without_approval(self):
        # Approval is enable-time only: an already-enabled L2 rule
        # still fires through the dispatcher, and panic still stops
        # it at fire time.
        rule = make_rule(state="enabled")
        event = {
            "type": "voice_leave", "guild_id": GUILD_ID,
            "actor_id": ACTOR_ID, "actor_is_bot": False,
            "actor_role_ids": set(), "channel_id": CHANNEL_ID,
            "level": 0, "old_level": 0, "trace_id": "m12-fire",
            "depth": 0, "origin": "user",
            "values": {"user_id": ACTOR_ID, "user_name": "Actor",
                       "server_name": "Server",
                       "channel_id": CHANNEL_ID,
                       "channel_name": "general", "level": 0},
        }
        decisions, _ = fc.dispatch_decisions(
            event, [rule],
            ctx_for=lambda r, a, e: ceiling_ctx(),
            limiter=fc.FlowLimiter(), panic_locked=False)
        self.assertEqual(decisions[0]["outcome"], "executed")

        decisions, _ = fc.dispatch_decisions(
            event, [rule],
            ctx_for=lambda r, a, e: ceiling_ctx(panic_locked=True),
            limiter=fc.FlowLimiter(), panic_locked=True)
        self.assertEqual(decisions[0]["outcome"], "denied_ceiling")
        self.assertEqual(decisions[0]["reason"], "panic_locked")


# ---------------------------------------------------------------------------
# Bot surface: akis enable
# ---------------------------------------------------------------------------

class _BotFakeDB:
    def __init__(self, rules=()):
        self.rules = {r["id"]: dict(r) for r in rules}
        self.audit = []

    async def get_flow_rules(self, guild_id, states=None):
        rows = list(self.rules.values())
        if states:
            rows = [r for r in rows if r["state"] in states]
        return [dict(r) for r in rows]

    async def get_flow_rule_by_name(self, guild_id, name):
        for row in self.rules.values():
            if row.get("name") == name:
                return dict(row)
        return None

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules[str(rule_id)] = dict(record)

    async def record_flow_execution(self, guild_id, row):
        self.audit.append(dict(row))

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return sum(1 for a in self.audit
                   if a.get("outcome") == "dry_run"
                   and a.get("rule_id") == rule_id
                   and a.get("rule_version") == version)


def _bot_guild():
    role = SimpleNamespace(id=int(ROLE_ID), position=5, permissions=perms())
    manager_perms = perms(manage_guild=True, manage_roles=True,
                          moderate_members=True)
    author = SimpleNamespace(
        id=int(AUTHOR_ID), bot=False, display_name="Author",
        roles=[role], top_role=SimpleNamespace(position=10),
        guild_permissions=manager_perms)
    second = SimpleNamespace(
        id=int(SECOND_ID), bot=False, display_name="Second",
        roles=[role], top_role=SimpleNamespace(position=10),
        guild_permissions=manager_perms)
    channel = SimpleNamespace(id=int(CHANNEL_ID), name="general")
    guild = SimpleNamespace(
        id=int(GUILD_ID), name="Server", owner_id=int(AUTHOR_ID),
        roles=[role], channels=[channel], members=[author, second],
        me=SimpleNamespace(
            id=9999, top_role=SimpleNamespace(position=20),
            guild_permissions=perms(manage_roles=True,
                                    moderate_members=True,
                                    send_messages=True,
                                    view_channel=True)))
    members = {AUTHOR_ID: author, SECOND_ID: second}
    guild.get_member = lambda mid: members.get(str(mid))
    guild.get_role = lambda rid: role if str(rid) == ROLE_ID else None
    guild.get_channel = lambda cid: channel if str(cid) == CHANNEL_ID else None
    return guild, author, second


def _bot_ctx(db, guild, author):
    sent = []
    ctx = SimpleNamespace(
        guild=guild, author=author,
        bot=SimpleNamespace(db=db), channel=guild.channels[0])

    async def _send(content=None, **kwargs):
        sent.append(content)

    ctx.send = _send
    return ctx, sent


def _seeded_bot_rule(actions=None):
    # Single-token name: akis enable parses the first whitespace token.
    rule = make_rule(name="LeaveTimeout",
                     actions=actions or [{"kind": "timeout_member",
                                           "minutes": 30}])
    rule["version"] = fc.rule_version(rule)
    return rule


class TestL2ApprovalBotSurface(unittest.TestCase):
    def _enable(self, db, enabler_member, name="LeaveTimeout"):
        guild, _author, _second = _bot_guild()
        cog = Flows(SimpleNamespace(db=db))
        ctx, sent = _bot_ctx(db, guild, enabler_member)

        async def _go():
            await cog.akis_enable.callback(cog, ctx, rest=name)

        run(_go())
        return sent

    def _db_with_rule(self, rule):
        db = _BotFakeDB([rule])
        db.audit.append({
            "rule_id": rule["id"], "rule_version": rule["version"],
            "outcome": "dry_run"})
        return db

    def test_author_enable_l2_denied_second_admin_enables(self):
        rule = _seeded_bot_rule()
        db = self._db_with_rule(rule)
        _guild, author, second = _bot_guild()

        sent = self._enable(db, author)
        self.assertTrue(any("l2_self_approval_denied" in str(s)
                            for s in sent), sent)
        self.assertEqual(db.rules[rule["id"]]["state"], "testing")
        self.assertFalse(any(a.get("reason_code") ==
                             "l2_second_admin_approval" for a in db.audit))

        sent = self._enable(db, second)
        stored = db.rules[rule["id"]]
        self.assertEqual(stored["state"], "enabled", sent)
        approvals = [a for a in db.audit
                     if a.get("reason_code") == "l2_second_admin_approval"]
        self.assertEqual(len(approvals), 1)
        self.assertEqual(approvals[0].get("trigger_actor_id"), SECOND_ID)
        self.assertEqual(approvals[0].get("rule_version"), rule["version"])

    def test_l2_audit_failure_refuses_enable(self):
        # Sec-delta F-1: the L2 approval audit is fail-closed (RT3-16
        # pattern). A failed audit write must refuse the enable and
        # leave the stored rule in testing, never enabled-unaudited.
        rule = _seeded_bot_rule()
        db = self._db_with_rule(rule)
        original = db.record_flow_execution

        async def _failing(guild_id, row):
            if row.get("reason_code") == "l2_second_admin_approval":
                raise RuntimeError("audit write failed")
            return await original(guild_id, row)

        db.record_flow_execution = _failing
        _guild, _author, second = _bot_guild()
        sent = self._enable(db, second)
        self.assertEqual(db.rules[rule["id"]]["state"], "testing", sent)
        self.assertTrue(any("unavailable" in str(s)
                            or "kullanılamıyor" in str(s) for s in sent), sent)
        self.assertFalse(any(a.get("reason_code") ==
                             "l2_second_admin_approval" for a in db.audit))

    def test_l1_enable_by_author_unaffected(self):
        rule = _seeded_bot_rule(
            actions=[{"kind": "grant_role", "role_id": ROLE_ID}])
        rule["event_type"] = "level_up"
        rule["version"] = fc.rule_version(rule)
        db = self._db_with_rule(rule)
        _guild, author, _second = _bot_guild()
        sent = self._enable(db, author)
        self.assertEqual(db.rules[rule["id"]]["state"], "enabled", sent)


# ---------------------------------------------------------------------------
# Web surface: POST /api/flows/{guild_id}/{rule_id}/enable
# ---------------------------------------------------------------------------

WEB_GUILD_ID = web_base.GUILD_ID
WEB_USER_ID = web_base.USER_ID
WEB_OTHER_ID = "999000888777666555"
L2_BODY = {
    "name": "Leave timeout", "event_type": "voice_leave",
    "conditions": [], "actions": [{"kind": "timeout_member", "minutes": 10}],
}


class TestL2ApprovalWebSurface(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")
        self.shared = web_base._FakeSharedDb()
        self.panel = web_base._PanelFake(
            user_roles=[web_base.SNAPSHOT_ROLE_ID])

        async def _fake_conn(*a, **kw):
            return web_base._FakeDbCtx(self.panel)

        async def _noop_pool():
            return None

        def _fake_ceiling_facts(guild_id, owner_id, actor_id=None):
            return web_base._make_ceiling_facts(
                owner_id, None, actor_id=actor_id)

        self._patchers = [
            patch.object(api_main, "shared_db", self.shared),
            patch.object(api_main, "get_db_connection", _fake_conn),
            patch.object(api_main, "_ensure_shared_db_pool", _noop_pool),
            patch.object(api_main, "_flow_ceiling_facts", _fake_ceiling_facts),
        ]
        for patcher in self._patchers:
            patcher.start()

    async def asyncTearDown(self):
        for patcher in reversed(self._patchers):
            patcher.stop()
        await self.client.aclose()

    def _env(self, **overrides):
        env = {"FLOW_ENABLED": "", "FLOW_SUSPENDED_GUILDS": ""}
        env.update(overrides)
        return patch.dict(os.environ, env, clear=False)

    async def _seed_l2(self, created_by=WEB_OTHER_ID):
        record = web_base._seeded_rule(
            state="testing", body=dict(L2_BODY), created_by=created_by)
        await self.shared.create_flow_rule(WEB_GUILD_ID, record)
        await self.shared.record_flow_execution(WEB_GUILD_ID, {
            "execution_id": "m12-dry", "rule_id": record["id"],
            "rule_version": record["version"], "outcome": "dry_run",
            "reason_code": "ok"})
        return record

    async def _enable(self, record, payload):
        with self._env(FLOW_ENABLED="1"):
            return await self.client.post(
                f"/api/flows/{WEB_GUILD_ID}/{record['id']}/enable",
                json=payload, headers=web_base._owner_headers())

    async def test_second_admin_enable_succeeds_and_audits(self):
        record = await self._seed_l2()
        res = await self._enable(record, {
            "l2_approver_id": WEB_USER_ID,
            "l2_approved_version": record["version"]})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["rule"]["state"], "enabled")
        approvals = [r for r in self.shared.executions
                     if r.get("reason_code") == "l2_second_admin_approval"]
        self.assertEqual(len(approvals), 1)
        self.assertEqual(approvals[0].get("trigger_actor_id"), WEB_USER_ID)

    async def test_l2_audit_failure_refuses_enable(self):
        # Sec-delta F-1: web L2 audit fail-closed like RT3-16 L0
        # bypass — 503 and the stored rule stays testing.
        record = await self._seed_l2()
        original = self.shared.record_flow_execution

        async def _failing(guild_id, row):
            if row.get("reason_code") == "l2_second_admin_approval":
                raise RuntimeError("audit write failed")
            return await original(guild_id, row)

        self.shared.record_flow_execution = _failing
        res = await self._enable(record, {
            "l2_approver_id": WEB_USER_ID,
            "l2_approved_version": record["version"]})
        self.assertEqual(res.status_code, 503, res.text)
        stored = await self.shared.get_flow_rule(WEB_GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    async def test_author_self_enable_denied(self):
        record = await self._seed_l2(created_by=WEB_USER_ID)
        res = await self._enable(record, {
            "l2_approver_id": WEB_USER_ID,
            "l2_approved_version": record["version"]})
        self.assertEqual(res.status_code, 400, res.text)
        self.assertIn("l2_self_approval_denied", res.json().get("detail", ""))
        stored = await self.shared.get_flow_rule(WEB_GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    async def test_tampered_approved_version_denied(self):
        record = await self._seed_l2()
        res = await self._enable(record, {
            "l2_approver_id": WEB_USER_ID,
            "l2_approved_version": "0" * 32})
        self.assertEqual(res.status_code, 400, res.text)
        self.assertIn("l2_approval_hash_mismatch",
                      res.json().get("detail", ""))
        stored = await self.shared.get_flow_rule(WEB_GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    async def test_stale_approval_after_content_edit_denied(self):
        record = await self._seed_l2()
        approved_version = record["version"]
        edited = dict(record)
        edited["actions"] = [{"kind": "timeout_member", "minutes": 20}]
        edited["version"] = fc.rule_version(edited)
        await self.shared.update_flow_rule(WEB_GUILD_ID, record["id"], edited)
        await self.shared.record_flow_execution(WEB_GUILD_ID, {
            "execution_id": "m12-dry2", "rule_id": record["id"],
            "rule_version": edited["version"], "outcome": "dry_run",
            "reason_code": "ok"})
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{WEB_GUILD_ID}/{record['id']}/enable",
                json={"l2_approver_id": WEB_USER_ID,
                      "l2_approved_version": approved_version},
                headers=web_base._owner_headers())
        self.assertEqual(res.status_code, 400, res.text)
        self.assertIn("l2_approval_hash_mismatch",
                      res.json().get("detail", ""))
        stored = await self.shared.get_flow_rule(WEB_GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")


if __name__ == "__main__":
    unittest.main()
