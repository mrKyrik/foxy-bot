"""WEB-FLOW-API tests: /api/flows/{guild_id} CRUD + dry-run + enable/disable
+ kill-switch status + executions audit (web/api/main.py flows block).

Pins (acceptance): permission denial (401 no token, 403 foreign guild,
403 read-only member on every mutation), kill-switch refusal on enable
(global FLOW_ENABLED off -> 403, rule untouched), dry-run produces no
real effect (decision outcomes are dry_run/denied only, audit rows say
so, state only promotes draft->testing), audit list newest-first and
bounded, CRUD validation/cap/edit-state rules, and the enable gate
(>=1 dry-run for the current version; L0 audited bypass only).

Harness follows tests/test_notes_api.py: ASGI transport + real JWT,
``shared_db`` replaced with an in-memory fake implementing the
``core.database.Database`` flow accessors, and ``get_db_connection``
patched for the panel-permission / user_current_roles queries. The
live DB is never touched.
"""

import os
import sys
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx
import jwt

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402,F401  (sets the test JWT_SECRET default before importing web.api.main)
from core import flows as flow_core  # noqa: E402
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
OTHER_GUILD_ID = "111000111000111000"
USER_ID = "111222333444555666"
ROLE_ID = "555666777888999000"
CHANNEL_ID = "222333444555666777"

WRITE_REQUIRED_DETAIL = "You do not have write permission to perform this action."
GUILD_FORBIDDEN_DETAIL = "You do not have permission to manage this server."

VALID_L1_BODY = {
    "name": "Level 15 reward",
    "event_type": "level_up",
    "conditions": [{"kind": "level_at_least", "level": 15}],
    "actions": [{"kind": "grant_role", "role_id": ROLE_ID}],
}

VALID_L0_BODY = {
    "name": "Level shout",
    "event_type": "level_up",
    "conditions": [{"kind": "level_at_least", "level": 15}],
    "actions": [{"kind": "send_message", "channel_id": CHANNEL_ID,
                 "template": "GG {user.name} reached {level} in {server.name}"}],
}


def _make_token(*, allowed_guilds=(), owned_guilds=()) -> str:
    payload = {
        "type": "access",
        "user_id": USER_ID,
        "allowed_guilds": list(allowed_guilds),
        "owned_guilds": list(owned_guilds),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _owner_headers() -> dict:
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[GUILD_ID])
    return {"Authorization": f"Bearer {token}"}


def _member_headers() -> dict:
    """Non-owner member; read/write level comes from the fake panel DB."""
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[])
    return {"Authorization": f"Bearer {token}"}


def _seeded_rule(*, state="draft", body=None, created_by=USER_ID,
                 snapshot=(), rule_id=None) -> dict:
    """A stored-rule dict in the exact shape ``_flow_rule_record`` returns."""
    ok, reason, normalised = flow_core.validate_rule(body or VALID_L1_BODY)
    assert ok, reason
    record = {
        "id": rule_id or uuid.uuid4().hex[:32],
        "guild_id": GUILD_ID,
        "name": normalised["name"],
        "event_type": normalised["event_type"],
        "conditions": normalised["conditions"],
        "actions": normalised["actions"],
        "state": state,
        "created_by": created_by,
        "owner_role_ids_snapshot": list(snapshot),
        "tier": "",
        "version": "",
        "cooldown_seconds": 0,
    }
    record["tier"] = flow_core.rule_tier(record)
    record["version"] = flow_core.rule_version(record)
    return record


class _FakeSharedDb:
    """In-memory stand-in for the Database flow accessors used by the API."""

    def __init__(self):
        self.rules = {}       # guild_id -> {rule_id: record}
        self.executions = []  # appended audit rows (insertion order)
        self._seq = 0

    # pool plumbing (_ensure_shared_db_pool compatibility)
    def is_pool_open(self):
        return True

    async def init(self, **kw):
        pass

    async def get_flow_rules(self, guild_id, states=None):
        rows = list(self.rules.get(str(guild_id), {}).values())
        if states:
            rows = [r for r in rows if r.get("state") in states]
        return [dict(r) for r in rows]

    async def get_flow_rule(self, guild_id, rule_id):
        record = self.rules.get(str(guild_id), {}).get(str(rule_id))
        return dict(record) if record else None

    async def create_flow_rule(self, guild_id, record):
        self.rules.setdefault(str(guild_id), {})[str(record["id"])] = dict(record)

    async def update_flow_rule(self, guild_id, rule_id, record):
        self.rules.setdefault(str(guild_id), {})[str(rule_id)] = dict(record)

    async def delete_flow_rule(self, guild_id, rule_id):
        bucket = self.rules.get(str(guild_id), {})
        if str(rule_id) in bucket:
            del bucket[str(rule_id)]
            return True
        return False

    async def count_flow_rules(self, guild_id, states=None):
        return len(await self.get_flow_rules(guild_id, states=states))

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return sum(
            1 for row in self.executions
            if row.get("guild_id") == str(guild_id)
            and row.get("rule_id") == str(rule_id)
            and row.get("rule_version") == str(version)
            and row.get("outcome") == "dry_run"
        )

    async def record_flow_execution(self, guild_id, row):
        self._seq += 1
        stored = dict(row)
        stored.setdefault("guild_id", str(guild_id))
        stored["created_at"] = f"2026-01-01T00:00:{self._seq:02d}"
        self.executions.append(stored)

    async def get_flow_executions(self, guild_id, limit=50, rule_id=None):
        try:
            limit = max(1, min(200, int(limit or 50)))
        except (TypeError, ValueError):
            limit = 50
        rows = [r for r in self.executions if r.get("guild_id") == str(guild_id)]
        if rule_id:
            rows = [r for r in rows if r.get("rule_id") == str(rule_id)]
        rows.reverse()  # newest first
        return rows[:limit]


class _FakeCursor:
    """Answers verify_guild_access + _flow_owner_snapshot queries."""

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        lowered = " ".join(str(sql).lower().split())
        if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
            self._kind = "user_perm"
        elif "from user_current_roles" in lowered:
            self._kind = "roles"
        elif "from panel_access_controls" in lowered and "target_type = 'role'" in lowered:
            self._kind = "role_perms"
        else:
            self._kind = "other"

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        return None

    async def fetchall(self):
        if self._kind == "roles":
            return [{"role_id": r} for r in self._db.user_roles]
        if self._kind == "role_perms":
            return [{"permission_level": p} for p in self._db.role_permissions]
        return []


class _FakeConn:
    def __init__(self, db):
        self._db = db
        self.conn = object()

    def cursor(self):
        return _FakeCursor(self._db)

    async def close(self):
        pass


class _FakeDbCtx:
    def __init__(self, db):
        self._db = db

    async def __aenter__(self):
        return _FakeConn(self._db)

    async def __aexit__(self, *a):
        return False


class _PanelFake:
    def __init__(self, *, user_permission=None, user_roles=(), role_permissions=()):
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)


class TestFlowsAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport,
                                        base_url="http://test")
        self.shared = _FakeSharedDb()
        self.panel = _PanelFake(user_roles=["555000111222333444"])

        async def _fake_conn(*a, **kw):
            return _FakeDbCtx(self.panel)

        async def _noop_pool():
            return None

        self._patchers = [
            patch.object(api_main, "shared_db", self.shared),
            patch.object(api_main, "get_db_connection", _fake_conn),
            patch.object(api_main, "_ensure_shared_db_pool", _noop_pool),
        ]
        for patcher in self._patchers:
            patcher.start()

    async def asyncTearDown(self):
        for patcher in reversed(self._patchers):
            patcher.stop()
        await self.client.aclose()

    # -- helpers ----------------------------------------------------------

    def _env(self, **overrides):
        """patch.dict context: FLOW_ENABLED off unless overridden to '1'."""
        env = {"FLOW_ENABLED": "", "FLOW_SUSPENDED_GUILDS": ""}
        env.update(overrides)
        return patch.dict(os.environ, env, clear=False)

    async def _create(self, body=VALID_L1_BODY, headers=None):
        return await self.client.post(
            f"/api/flows/{GUILD_ID}", json=body,
            headers=headers or _owner_headers())

    async def _seed(self, record):
        await self.shared.create_flow_rule(GUILD_ID, record)
        return record

    # -- 401 / 403 gates ----------------------------------------------------

    async def test_missing_token_401_on_all_endpoints(self):
        api_main.ip_request_counts.clear()  # stay clear of the 429 limiter
        rid = "abc123"
        calls = [
            ("GET", f"/api/flows/{GUILD_ID}", None),
            ("GET", f"/api/flows/{GUILD_ID}/catalog", None),
            ("GET", f"/api/flows/{GUILD_ID}/status", None),
            ("GET", f"/api/flows/{GUILD_ID}/executions", None),
            ("GET", f"/api/flows/{GUILD_ID}/{rid}", None),
            ("POST", f"/api/flows/{GUILD_ID}", VALID_L1_BODY),
            ("PUT", f"/api/flows/{GUILD_ID}/{rid}", VALID_L1_BODY),
            ("DELETE", f"/api/flows/{GUILD_ID}/{rid}", None),
            ("POST", f"/api/flows/{GUILD_ID}/{rid}/dry-run", {}),
            ("POST", f"/api/flows/{GUILD_ID}/{rid}/enable", {}),
            ("POST", f"/api/flows/{GUILD_ID}/{rid}/disable", None),
        ]
        for method, url, body in calls:
            with self.subTest(method=method, url=url):
                api_main.ip_request_counts.clear()  # limiter is 10/min/IP
                res = await self.client.request(method, url, json=body)
                self.assertEqual(res.status_code, 401)
        self.assertEqual(self.shared.rules, {})

    async def test_foreign_guild_403(self):
        token = _make_token(allowed_guilds=[OTHER_GUILD_ID],
                            owned_guilds=[OTHER_GUILD_ID])
        headers = {"Authorization": f"Bearer {token}"}
        res = await self.client.get(f"/api/flows/{GUILD_ID}", headers=headers)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get("detail"), GUILD_FORBIDDEN_DETAIL)
        res = await self._create(headers=headers)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(await self.shared.count_flow_rules(GUILD_ID), 0)

    async def test_read_member_reads_but_every_mutation_403(self):
        self.panel.user_permission = "read"
        record = await self._seed(_seeded_rule(state="testing"))
        rid = record["id"]
        headers = _member_headers()
        res = await self.client.get(f"/api/flows/{GUILD_ID}", headers=headers)
        self.assertEqual(res.status_code, 200)
        res = await self.client.get(f"/api/flows/{GUILD_ID}/executions",
                                    headers=headers)
        self.assertEqual(res.status_code, 200)
        mutations = [
            ("POST", f"/api/flows/{GUILD_ID}", VALID_L1_BODY),
            ("PUT", f"/api/flows/{GUILD_ID}/{rid}", VALID_L1_BODY),
            ("DELETE", f"/api/flows/{GUILD_ID}/{rid}", None),
            ("POST", f"/api/flows/{GUILD_ID}/{rid}/dry-run", {}),
            ("POST", f"/api/flows/{GUILD_ID}/{rid}/enable", {}),
            ("POST", f"/api/flows/{GUILD_ID}/{rid}/disable", None),
        ]
        with self._env(FLOW_ENABLED="1"):
            for method, url, body in mutations:
                with self.subTest(method=method, url=url):
                    res = await self.client.request(method, url, json=body,
                                                    headers=headers)
                    self.assertEqual(res.status_code, 403)
                    self.assertEqual(res.json().get("detail"),
                                     WRITE_REQUIRED_DETAIL)
        # No mutation slipped through anywhere.
        self.assertEqual(await self.shared.count_flow_rules(GUILD_ID), 1)
        self.assertEqual(self.shared.executions, [])
        stored = await self.shared.get_flow_rule(GUILD_ID, rid)
        self.assertEqual(stored["state"], "testing")

    # -- create / validation ------------------------------------------------

    async def test_create_l1_rule_draft_with_jwt_author(self):
        res = await self._create()
        self.assertEqual(res.status_code, 200, res.text)
        rule = res.json()["rule"]
        self.assertEqual(rule["state"], "draft")
        self.assertEqual(rule["tier"], "L1")
        self.assertEqual(rule["created_by"], USER_ID)
        self.assertEqual(rule["owner_role_ids_snapshot"], [])
        self.assertEqual(rule["dry_run_count"], 0)
        self.assertTrue(rule["id"])
        self.assertTrue(rule["version"])
        stored = await self.shared.get_flow_rule(GUILD_ID, rule["id"])
        self.assertEqual(stored["name"], "Level 15 reward")

    async def test_create_invalid_bodies_400_with_reason(self):
        cases = [
            ({**VALID_L1_BODY, "event_type": "message_create"}, "bad_event"),
            ({**VALID_L1_BODY,
              "actions": [{"kind": "invoke_command", "command": "ban x"}]},
             "action_not_allowlisted"),
            ({**VALID_L0_BODY,
              "actions": [{"kind": "send_message", "channel_id": CHANNEL_ID,
                           "template": "hi {user.password}"}]},
             "unknown_template_var"),
            ({**VALID_L1_BODY,
              "actions": [{"kind": "grant_role", "role_id": ROLE_ID}] * 4},
             "too_many_actions"),
            ({**VALID_L1_BODY,
              "conditions": [{"kind": "regex_match", "pattern": ".*"}]},
             "bad_condition"),
        ]
        for body, reason in cases:
            with self.subTest(reason=reason):
                res = await self._create(body=body)
                self.assertEqual(res.status_code, 400)
                self.assertIn(reason, res.json().get("detail", ""))
        self.assertEqual(await self.shared.count_flow_rules(GUILD_ID), 0)

    async def test_create_at_guild_cap_400(self):
        for i in range(flow_core.MAX_RULES_PER_GUILD):
            await self._seed(_seeded_rule(rule_id=f"seed{i:03d}"))
        res = await self._create()
        self.assertEqual(res.status_code, 400)
        self.assertIn("cap", res.json().get("detail", "").lower())

    # -- read surfaces ---------------------------------------------------------

    async def test_list_status_catalog_and_switch_flags(self):
        await self._seed(_seeded_rule(state="draft"))
        await self._seed(_seeded_rule(state="enabled", rule_id="on1"))
        with self._env():  # kill switch off by default
            res = await self.client.get(f"/api/flows/{GUILD_ID}",
                                        headers=_owner_headers())
            self.assertEqual(res.status_code, 200)
            body = res.json()
            self.assertEqual(len(body["rules"]), 2)
            self.assertTrue(body["kill_switch_global"])
            self.assertFalse(body["flow_enabled"])
            self.assertFalse(body["guild_suspended"])
            self.assertEqual(body["rules"][0]["dry_run_count"], 0)

            res = await self.client.get(f"/api/flows/{GUILD_ID}/status",
                                        headers=_owner_headers())
            body = res.json()
            self.assertEqual(body["total"], 2)
            self.assertEqual(body["counts_by_state"],
                             {"draft": 1, "enabled": 1})
            self.assertTrue(body["kill_switch_global"])

            res = await self.client.get(f"/api/flows/{GUILD_ID}/catalog",
                                        headers=_owner_headers())
            body = res.json()
            self.assertIn("level_up", body["events"])
            tiers = {a["kind"]: a["tier"] for a in body["actions"]}
            self.assertEqual(tiers["grant_role"], "L1")
            self.assertEqual(tiers["timeout_member"], "L2")
            self.assertEqual(body["limits"]["max_rules_per_guild"], 50)

    async def test_guild_suspended_env_flag(self):
        with self._env(FLOW_SUSPENDED_GUILDS=f"other,{GUILD_ID}"):
            res = await self.client.get(f"/api/flows/{GUILD_ID}/status",
                                        headers=_owner_headers())
            self.assertTrue(res.json()["guild_suspended"])
        with self._env(FLOW_SUSPENDED_GUILDS="someone-else"):
            res = await self.client.get(f"/api/flows/{GUILD_ID}/status",
                                        headers=_owner_headers())
            self.assertFalse(res.json()["guild_suspended"])

    async def test_get_one_and_404(self):
        record = await self._seed(_seeded_rule())
        res = await self.client.get(f"/api/flows/{GUILD_ID}/{record['id']}",
                                    headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["rule"]["id"], record["id"])
        res = await self.client.get(f"/api/flows/{GUILD_ID}/nope",
                                    headers=_owner_headers())
        self.assertEqual(res.status_code, 404)

    # -- update / delete -------------------------------------------------------

    async def test_update_enabled_rule_returns_to_testing(self):
        record = await self._seed(_seeded_rule(state="enabled",
                                               snapshot=[ROLE_ID]))
        new_body = {**VALID_L1_BODY, "name": "Renamed",
                    "actions": [{"kind": "revoke_role", "role_id": ROLE_ID}]}
        res = await self.client.put(f"/api/flows/{GUILD_ID}/{record['id']}",
                                    json=new_body, headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        rule = res.json()["rule"]
        self.assertEqual(rule["state"], "testing")
        self.assertEqual(rule["name"], "Renamed")
        self.assertNotEqual(rule["version"], record["version"])
        # Author + snapshot survive the edit (binding is by author).
        self.assertEqual(rule["created_by"], USER_ID)
        self.assertEqual(rule["owner_role_ids_snapshot"], [ROLE_ID])

    async def test_update_and_delete_missing_rule_404(self):
        res = await self.client.put(f"/api/flows/{GUILD_ID}/ghost",
                                    json=VALID_L1_BODY,
                                    headers=_owner_headers())
        self.assertEqual(res.status_code, 404)
        res = await self.client.delete(f"/api/flows/{GUILD_ID}/ghost",
                                       headers=_owner_headers())
        self.assertEqual(res.status_code, 404)

    async def test_delete_existing_rule(self):
        record = await self._seed(_seeded_rule())
        res = await self.client.delete(f"/api/flows/{GUILD_ID}/{record['id']}",
                                       headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        res = await self.client.get(f"/api/flows/{GUILD_ID}/{record['id']}",
                                    headers=_owner_headers())
        self.assertEqual(res.status_code, 404)

    # -- dry-run ---------------------------------------------------------------

    async def test_dry_run_previews_without_real_effect(self):
        record = await self._seed(_seeded_rule(body=VALID_L0_BODY))
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run",
                json={"values": {"user_name": "@everyone",
                                 "server_name": "Test Srv"}},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertTrue(body["dry_run"])
        self.assertFalse(body["ceiling_verified"])
        self.assertEqual(len(body["decisions"]), 1)
        decision = body["decisions"][0]
        self.assertEqual(decision["outcome"], "dry_run")
        self.assertEqual(decision["action_kind"], "send_message")
        # Template rendered with the same sanitiser as live sends.
        self.assertIn("@\u200beveryone", decision["rendered"])
        self.assertIn("15", decision["rendered"])
        # No real effect: no executed outcome anywhere, audit says dry_run,
        # and the only state change is the documented draft->testing.
        self.assertTrue(all(r.get("outcome") == "dry_run"
                            for r in self.shared.executions))
        self.assertEqual(len(self.shared.executions), 1)
        self.assertEqual(self.shared.executions[0].get("action_kind"),
                         "send_message")
        self.assertEqual(self.shared.executions[0].get("rule_owner_id"),
                         USER_ID)
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")
        self.assertEqual(body["rule"]["dry_run_count"], 1)

    async def test_dry_run_grant_role_preview_no_execution(self):
        record = await self._seed(_seeded_rule())  # L1 grant_role, draft
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        decision = res.json()["decisions"][0]
        self.assertEqual(decision["outcome"], "dry_run")
        self.assertEqual(decision["action_kind"], "grant_role")
        self.assertEqual(decision["action_tier"], "L1")
        self.assertTrue(all(r.get("outcome") != "executed"
                            for r in self.shared.executions))

    async def test_dry_run_kill_switch_off_denies_and_keeps_draft(self):
        record = await self._seed(_seeded_rule(body=VALID_L0_BODY))
        with self._env():  # FLOW_ENABLED off
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertTrue(body["kill_switch_global"])
        self.assertEqual(body["decisions"][0]["outcome"], "denied_ceiling")
        self.assertEqual(body["decisions"][0]["reason"], "kill_switch_global")
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "draft")  # no promotion
        self.assertEqual(body["rule"]["dry_run_count"], 0)

    async def test_dry_run_conditions_not_met_no_match_no_audit(self):
        record = await self._seed(_seeded_rule(body=VALID_L0_BODY))
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run",
                json={"level": 3, "old_level": 2},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["decisions"], [])
        self.assertEqual(self.shared.executions, [])
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "draft")

    async def test_dry_run_missing_rule_404(self):
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/ghost/dry-run", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 404)

    # -- enable / disable -------------------------------------------------------

    async def test_enable_refused_when_kill_switch_off(self):
        record = await self._seed(_seeded_rule(state="testing"))
        # Even a recorded dry-run cannot bypass the global kill switch.
        await self.shared.record_flow_execution(GUILD_ID, {
            "execution_id": "x1", "rule_id": record["id"],
            "rule_version": record["version"], "outcome": "dry_run",
            "reason_code": "ok"})
        with self._env():  # FLOW_ENABLED off
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 403)
        self.assertIn("kill_switch_global", res.json().get("detail", ""))
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")  # untouched

    async def test_enable_denied_without_dry_run_for_version(self):
        record = await self._seed(_seeded_rule(state="testing"))  # L1
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 400)
        self.assertIn("dry_run_required", res.json().get("detail", ""))
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    async def test_enable_after_dry_run_snapshots_owner_roles(self):
        record = await self._seed(_seeded_rule())  # L1 draft
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
            self.assertEqual(res.status_code, 200, res.text)
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        rule = res.json()["rule"]
        self.assertEqual(rule["state"], "enabled")
        self.assertEqual(rule["owner_role_ids_snapshot"],
                         ["555000111222333444"])

    async def test_enable_l0_bypass_audited_and_l1_bypass_denied(self):
        l0 = await self._seed(_seeded_rule(state="testing",
                                           body=VALID_L0_BODY,
                                           rule_id="l0rule"))
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{l0['id']}/enable",
                json={"l0_bypass": True}, headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["rule"]["state"], "enabled")
        bypass_rows = [r for r in self.shared.executions
                       if r.get("reason_code") == "enabled_l0_bypass"]
        self.assertEqual(len(bypass_rows), 1)

        l1 = await self._seed(_seeded_rule(state="testing", rule_id="l1rule"))
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{l1['id']}/enable",
                json={"l0_bypass": True}, headers=_owner_headers())
        self.assertEqual(res.status_code, 400)
        self.assertIn("dry_run_required", res.json().get("detail", ""))

    async def test_enable_missing_rule_404_when_switch_on(self):
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/ghost/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 404)

    async def test_disable_rule(self):
        record = await self._seed(_seeded_rule(state="enabled"))
        res = await self.client.post(
            f"/api/flows/{GUILD_ID}/{record['id']}/disable",
            headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["rule"]["state"], "disabled")
        res = await self.client.post(
            f"/api/flows/{GUILD_ID}/ghost/disable",
            headers=_owner_headers())
        self.assertEqual(res.status_code, 404)

    # -- audit list ---------------------------------------------------------------

    async def test_executions_list_newest_first_bounded_and_filtered(self):
        r1 = await self._seed(_seeded_rule(rule_id="r1"))
        r2 = await self._seed(_seeded_rule(rule_id="r2"))
        for i in range(5):
            await self.shared.record_flow_execution(GUILD_ID, {
                "execution_id": f"e{i}",
                "rule_id": r1["id"] if i % 2 == 0 else r2["id"],
                "rule_version": "v", "outcome": "dry_run",
                "reason_code": "ok"})
        res = await self.client.get(f"/api/flows/{GUILD_ID}/executions",
                                    headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        rows = res.json()["executions"]
        self.assertEqual([r["execution_id"] for r in rows],
                         ["e4", "e3", "e2", "e1", "e0"])  # newest first

        res = await self.client.get(
            f"/api/flows/{GUILD_ID}/executions?limit=2",
            headers=_owner_headers())
        self.assertEqual(len(res.json()["executions"]), 2)

        res = await self.client.get(
            f"/api/flows/{GUILD_ID}/executions?rule_id={r1['id']}",
            headers=_owner_headers())
        rows = res.json()["executions"]
        self.assertEqual([r["execution_id"] for r in rows], ["e4", "e2", "e0"])
        self.assertTrue(all(r["outcome"] == "dry_run" for r in rows))

    async def test_executions_route_not_captured_as_rule_id(self):
        # Registered before /{rule_id}: "executions" must hit the audit list,
        # not the single-rule handler (which would 404 on a missing rule).
        res = await self.client.get(f"/api/flows/{GUILD_ID}/executions",
                                    headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertIn("executions", res.json())


if __name__ == "__main__":
    unittest.main()
