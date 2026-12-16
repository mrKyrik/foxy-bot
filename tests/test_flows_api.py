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

# P20 F1: selam-reaction shape (message_created + content_contains ->
# add_reaction). A web dry-run must earn credit with the content gate
# on (bot synthetic-event parity) and stay feature_off with it off.
VALID_SELAM_BODY = {
    "name": "Selam reaction",
    "event_type": "message_created",
    "conditions": [{"kind": "channel_is", "channel_id": CHANNEL_ID},
                   {"kind": "content_contains", "literal": "selam"}],
    "actions": [{"kind": "add_reaction", "emoji": "👋"}],
}

# FLOW-P3 3C: the one registered read-only invoke adapter (L2 tier).
VALID_INVOKE_BODY = {
    "name": "Rep count on level",
    "event_type": "level_up",
    "conditions": [{"kind": "level_at_least", "level": 15}],
    "actions": [{"kind": "invoke_command", "flow_command_key": "rep_count",
                 "flow_args": {"target_member_ref": "actor",
                               "target_channel_ref": "event"}}],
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


_FULL_PERMS = {
    "administrator", "manage_guild", "manage_roles", "moderate_members",
    "manage_nicknames", "add_reactions", "send_messages", "view_channel",
    "kick_members", "ban_members", "mention_everyone", "manage_channels",
    "manage_messages", "manage_webhooks",
}
SNAPSHOT_ROLE_ID = "555000111222333444"


def _make_ceiling_facts(member_id, override=None, actor_id=None) -> dict:
    """Fake ``_flow_ceiling_facts`` payload (FIX-SEC-WEB harness).

    Defaults model USER_ID as guild owner + manager and any other
    member as a full-permission manager below the bot; per-member
    overrides (keyed by the member the loader was asked about) flip
    individual facts for the red-team cases.
    """
    override = dict(override or {})
    guild_owner_id = str(override.pop("guild_owner_id", USER_ID))
    actor = None
    if actor_id:
        actor = {
            "is_member": True,
            "role_ids": {SNAPSHOT_ROLE_ID},
            "top_position": 1,
            "permissions": set(),
            "is_guild_owner": str(actor_id) == guild_owner_id,
        }
    facts = {
        "guild_owner_id": guild_owner_id,
        "roles_by_id": {
            ROLE_ID: {"position": 1, "permissions": 0},
            GUILD_ID: {"position": 0, "permissions": 0x400 | 0x800},
            SNAPSHOT_ROLE_ID: {"position": 5, "permissions": 0},
        },
        "channel_ids": {CHANNEL_ID},
        "bot_owner_ids": set(),
        "owner_is_member": True,
        "owner_is_guild_owner": str(member_id) == guild_owner_id,
        "owner_top_position": 10,
        "owner_role_ids": {SNAPSHOT_ROLE_ID, GUILD_ID},
        "owner_permissions": set(_FULL_PERMS),
        "bot_top_position": 20,
        "bot_permissions": set(_FULL_PERMS),
        "actor": actor,
        "actor_id": str(actor_id) if actor_id else None,
        "owner_id": str(member_id) if member_id else None,
    }
    facts.update(override)
    return facts


class _FakeSharedDb:
    """In-memory stand-in for the Database flow accessors used by the API."""

    def __init__(self):
        self.rules = {}       # guild_id -> {rule_id: record}
        self.executions = []  # appended audit rows (insertion order)
        self._seq = 0
        # FLOW-P3 3C invoke gate doubles: flow_command_allowlist grants
        # and the command_permissions row the owner-as-invoker gate
        # reads through fetchone (None = no row -> default access).
        self.flow_command_grants = set()
        self.command_permission_row = None

    async def flow_command_granted(self, guild_id, flow_command_key):
        return (str(guild_id), str(flow_command_key)) in self.flow_command_grants

    async def fetchone(self, sql, *params):
        return self.command_permission_row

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
        self.panel = _PanelFake(user_roles=[SNAPSHOT_ROLE_ID])
        self.ceiling_overrides = {}
        self.ceiling_facts_error = False

        async def _fake_conn(*a, **kw):
            return _FakeDbCtx(self.panel)

        async def _noop_pool():
            return None

        def _fake_ceiling_facts(guild_id, owner_id, actor_id=None):
            if self.ceiling_facts_error:
                raise api_main._FlowCeilingUnavailable("test ceiling outage")
            return _make_ceiling_facts(
                owner_id, self.ceiling_overrides.get(str(owner_id)),
                actor_id=actor_id)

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

    # -- helpers ----------------------------------------------------------

    def _env(self, **overrides):
        """patch.dict context: FLOW_ENABLED off unless overridden to '1'."""
        env = {"FLOW_ENABLED": "", "FLOW_SUSPENDED_GUILDS": "",
               "FLOW_INVOKE_ENABLED": ""}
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
        # MOD-DEADLOCK: creator's synced roles are stamped at create
        # (same _flow_owner_snapshot the enable path restamps from).
        self.assertEqual(rule["owner_role_ids_snapshot"], [SNAPSHOT_ROLE_ID])
        self.assertEqual(rule["dry_run_count"], 0)
        self.assertTrue(rule["id"])
        self.assertTrue(rule["version"])
        stored = await self.shared.get_flow_rule(GUILD_ID, rule["id"])
        self.assertEqual(stored["name"], "Level 15 reward")

    async def _moderator_setup(self):
        """Panel-write user who is a guild manager but NOT the guild
        owner on live ceiling facts (persona-p4 moderator)."""
        other_owner = "999000888777666555"
        self.panel.user_permission = "write"
        self.ceiling_overrides[USER_ID] = {
            "guild_owner_id": other_owner,
            "owner_is_guild_owner": False,
        }
        return _member_headers()

    async def test_moderator_l0_create_stamps_dry_run_enable(self):
        # persona-p4 deadlock regression (web): non-owner manager
        # creates an L0 send rule; the create-time snapshot lets the
        # RT3-01 dry-run ceiling pass, then enable succeeds.
        headers = await self._moderator_setup()
        api_main.ip_request_counts.clear()
        with self._env(FLOW_ENABLED="1"):
            res = await self._create(body=VALID_L0_BODY, headers=headers)
            self.assertEqual(res.status_code, 200, res.text)
            rule = res.json()["rule"]
            self.assertEqual(rule["tier"], "L0")
            self.assertEqual(rule["created_by"], USER_ID)
            self.assertEqual(rule["owner_role_ids_snapshot"],
                             [SNAPSHOT_ROLE_ID])
            rid = rule["id"]
            stored = await self.shared.get_flow_rule(GUILD_ID, rid)
            self.assertEqual(stored["version"],
                             flow_core.rule_version(stored))
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{rid}/dry-run", json={},
                headers=headers)
            self.assertEqual(res.status_code, 200, res.text)
            decision = res.json()["decisions"][0]
            self.assertEqual(decision["outcome"], "dry_run")
            self.assertNotEqual(decision["reason"], "ceiling_owner_lost")
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{rid}/enable", json={},
                headers=headers)
            self.assertEqual(res.status_code, 200, res.text)
            enabled = res.json()["rule"]
            self.assertEqual(enabled["state"], "enabled")
            self.assertEqual(enabled["owner_role_ids_snapshot"],
                             [SNAPSHOT_ROLE_ID])

    async def test_moderator_l1_create_stamps_dry_run_enable(self):
        # L1 moderator path (web): grant_role create stamps the
        # snapshot, dry-run passes the role ceiling, enable goes live.
        headers = await self._moderator_setup()
        api_main.ip_request_counts.clear()
        with self._env(FLOW_ENABLED="1"):
            res = await self._create(body=VALID_L1_BODY, headers=headers)
            self.assertEqual(res.status_code, 200, res.text)
            rule = res.json()["rule"]
            self.assertEqual(rule["tier"], "L1")
            self.assertEqual(rule["owner_role_ids_snapshot"],
                             [SNAPSHOT_ROLE_ID])
            rid = rule["id"]
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{rid}/dry-run", json={},
                headers=headers)
            self.assertEqual(res.status_code, 200, res.text)
            decision = res.json()["decisions"][0]
            self.assertEqual(decision["outcome"], "dry_run")
            self.assertEqual(decision["action_kind"], "grant_role")
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{rid}/enable", json={},
                headers=headers)
            self.assertEqual(res.status_code, 200, res.text)
            enabled = res.json()["rule"]
            self.assertEqual(enabled["state"], "enabled")
            self.assertEqual(enabled["owner_role_ids_snapshot"],
                             [SNAPSHOT_ROLE_ID])

    async def test_tampered_empty_snapshot_dry_run_denied_ceiling(self):
        # RT3-01 (web live ceiling): a tampered stored empty snapshot
        # for a non-owner creator still fails closed at dry-run —
        # no dry-run credit, no draft->testing promotion. (Enable
        # with an empty synced snapshot 503s; see
        # test_enable_empty_snapshot_503.)
        record = await self._seed(_seeded_rule(
            body=VALID_L0_BODY, created_by=USER_ID, snapshot=()))
        self.ceiling_overrides[USER_ID] = {
            "guild_owner_id": "999000888777666555",
            "owner_is_guild_owner": False,
        }
        api_main.ip_request_counts.clear()
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        decision = res.json()["decisions"][0]
        self.assertEqual(decision["outcome"], "denied_ceiling")
        self.assertEqual(decision["reason"], "ceiling_owner_lost")
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "draft")

    async def test_create_invalid_bodies_400_with_reason(self):
        cases = [
            ({**VALID_L1_BODY, "event_type": "message_create"}, "bad_event"),
            ({**VALID_L1_BODY,
              "actions": [{"kind": "invoke_command", "command": "ban x"}]},
             # FLOW-P3 3C: a command string is never argv; the closed
             # registry key (flow_command_key) is required instead.
             "invoke_not_allowlisted"),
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

    # -- FLOW-PHASE4 boolean groups + new leaf kinds (web model) -------
    # INTEGRATION DEPENDENCY: core.flows on night/flow5-integration4 has
    # no boolean groups and none of msg_burst / voice+stream minutes /
    # actor_is (sibling branches night/flow6-burst, night/flow6-voicetime,
    # night/flow6-actoris; design b89407c9 §2.1/§4.2/§6.2). The web
    # model accepts the shapes and _flow_rule_payload passes them to
    # the same core validate_rule the create endpoint uses; the API
    # tests below assert a clean round-trip when core accepts and the
    # stable core rejection (nothing stored) while it does not.

    def test_flow_condition_payload_nested_and_phase4_leaves(self):
        from pydantic import ValidationError

        body = {
            "name": "phase4",
            "event_type": "message_created",
            "conditions": [
                {"op": "OR", "children": [
                    {"kind": "content_contains", "literal": "selam"},
                    {"kind": "msg_burst", "count": 20, "window_seconds": 180},
                ]},
                {"op": "not", "children": [
                    {"kind": "actor_lacks_role", "role_id": ROLE_ID}]},
                {"kind": "voice_minutes_at_least", "voice_minutes": 60},
                {"kind": "stream_minutes_at_least", "minutes": 120},
                {"kind": "actor_is", "actor_id": USER_ID},
            ],
            "actions": [{"kind": "send_message", "template": "hi"}],
        }
        payload = api_main._flow_rule_payload(
            api_main.FlowRuleCreate(**body))
        self.assertEqual(payload["conditions"], [
            {"op": "or", "children": [
                {"kind": "content_contains", "literal": "selam"},
                {"kind": "msg_burst", "count": 20, "window_seconds": 180},
            ]},
            {"op": "not", "children": [
                {"kind": "actor_lacks_role", "role_id": ROLE_ID}]},
            # voice_minutes alias normalises onto core's minutes param.
            {"kind": "voice_minutes_at_least", "minutes": 60},
            {"kind": "stream_minutes_at_least", "minutes": 120},
            {"kind": "actor_is", "actor_id": USER_ID},
        ])

        def _bad(conditions):
            return api_main.FlowRuleCreate(
                event_type="level_up", conditions=conditions,
                actions=[{"kind": "send_message", "template": "hi"}])

        level_leaf = {"kind": "level_at_least", "level": 1}
        for bad in (
            [{"op": "not", "children": [level_leaf, level_leaf]}],
            [{"op": "xor", "children": [level_leaf]}],
            [{"op": "or", "children": []}],
            [{"op": "or", "children": [{"op": "or", "children": [
                {"op": "or", "children": [level_leaf]}]}]}],
            [{"level": 3}],
            [{"kind": "level_at_least", "level": 1,
              "children": [level_leaf]}],
            [{"op": "or", "kind": "level_at_least",
              "children": [level_leaf]}],
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValidationError):
                    _bad(bad)

    async def test_create_boolean_and_phase4_leaves_roundtrip_or_deferred(self):
        send = [{"kind": "send_message", "template": "hi {user}"}]
        bodies = [
            # Nested boolean over shipped leaves (design §2.1 example).
            {"name": "bool-or", "event_type": "message_created",
             "conditions": [{"op": "or", "children": [
                 {"kind": "content_contains", "literal": "selam"},
                 {"kind": "channel_is", "channel_id": CHANNEL_ID}]}],
             "actions": send},
            {"name": "burst", "event_type": "message_created",
             "conditions": [{"kind": "msg_burst", "count": 20,
                             "window_seconds": 180}],
             "actions": send},
            {"name": "voice", "event_type": "voice_leave",
             "conditions": [{"kind": "voice_minutes_at_least",
                             "voice_minutes": 60}],
             "actions": send},
            {"name": "stream", "event_type": "voice_leave",
             "conditions": [{"kind": "stream_minutes_at_least",
                             "stream_minutes": 30}],
             "actions": send},
            {"name": "actor", "event_type": "member_join",
             "conditions": [{"kind": "actor_is", "actor_id": USER_ID}],
             "actions": send},
        ]
        for body in bodies:
            with self.subTest(name=body["name"]):
                req = api_main.FlowRuleCreate(**body)
                ok, reason, normalised = flow_core.validate_rule(
                    api_main._flow_rule_payload(req))
                res = await self._create(body=body)
                if ok:
                    self.assertEqual(res.status_code, 200, res.text)
                    stored = await self.shared.get_flow_rule(
                        GUILD_ID, res.json()["rule"]["id"])
                    self.assertEqual(stored["conditions"],
                                     normalised["conditions"])
                else:
                    # Deferred on this base: core has no such kind/group
                    # yet, so the endpoint surfaces its stable reason
                    # and stores nothing (never a web-invented shape).
                    self.assertEqual(res.status_code, 400, res.text)
                    self.assertIn(reason, res.json().get("detail", ""))
                    self.assertEqual(
                        await self.shared.count_flow_rules(GUILD_ID), 0)

    # -- FLOW6 send_embed action fields (web model) -----------------------
    # INTEGRATION DEPENDENCY: core.flows on this base has no send_embed
    # kind (sibling night/flow6-embed @5c797700: params {title,
    # template, color, footer, channel_id}, caps title 256 /
    # description-template 4096 / footer 2048, color palette/#hex via
    # parse_embed_color). The web model accepts the fields and
    # _flow_action_payload passes them unchanged to the same core
    # validate_rule the create/update endpoints use; tests below
    # assert a clean round-trip when core accepts and the stable core
    # rejection (nothing stored/changed) while it does not.

    def test_flow_action_payload_send_embed_fields(self):
        body = {
            "name": "embed",
            "event_type": "voice_join",
            "conditions": [],
            "actions": [{"kind": "send_embed", "title": "Hi {user}",
                         "template": "Welcome {user.name}", "color": 0,
                         "footer": "flow", "channel_id": CHANNEL_ID}],
        }
        payload = api_main._flow_rule_payload(
            api_main.FlowRuleCreate(**body))
        # color=0 (black) is a real core colour and must survive the
        # non-None filter; absent fields stay absent.
        self.assertEqual(payload["actions"], [
            {"kind": "send_embed", "title": "Hi {user}",
             "template": "Welcome {user.name}", "color": 0,
             "footer": "flow", "channel_id": CHANNEL_ID}])
        self.assertEqual(
            api_main._flow_action_payload(api_main.FlowActionIn(
                kind="send_embed", template="body only")),
            {"kind": "send_embed", "template": "body only"})
        # Palette/hex strings pass through for core to normalise.
        self.assertEqual(
            api_main._flow_action_payload(api_main.FlowActionIn(
                kind="send_embed", title="t", color="#00ff00"))["color"],
            "#00ff00")
        # Core parse_embed_color rejects bools; the web model must not
        # lax-coerce True -> 1 either.
        from pydantic import ValidationError
        with self.assertRaises(ValidationError):
            api_main.FlowActionIn(
                kind="send_embed", template="x", color=True)

    async def test_create_and_update_send_embed_roundtrip_or_deferred(self):
        body = {
            "name": "embed",
            "event_type": "voice_join",
            "conditions": [],
            "actions": [{"kind": "send_embed", "title": "Hi {user}",
                         "template": "Welcome {user.name}",
                         "color": "red", "footer": "flow",
                         "channel_id": CHANNEL_ID}],
        }
        ok, reason, normalised = flow_core.validate_rule(
            api_main._flow_rule_payload(api_main.FlowRuleCreate(**body)))
        res = await self._create(body=body)
        if ok:
            self.assertEqual(res.status_code, 200, res.text)
            rule_id = res.json()["rule"]["id"]
            stored = await self.shared.get_flow_rule(GUILD_ID, rule_id)
            self.assertEqual(stored["actions"], normalised["actions"])
            self.assertEqual(stored["actions"][0]["title"], "Hi {user}")
            self.assertEqual(
                stored["actions"][0]["template"], "Welcome {user.name}")
            self.assertEqual(stored["actions"][0]["footer"], "flow")
            # Update takes the same validate_rule path: fields survive.
            res = await self.client.put(
                f"/api/flows/{GUILD_ID}/{rule_id}", json=body,
                headers=_owner_headers())
            self.assertEqual(res.status_code, 200, res.text)
            stored = await self.shared.get_flow_rule(GUILD_ID, rule_id)
            self.assertEqual(stored["actions"], normalised["actions"])
        else:
            # Deferred on this base: core has no send_embed kind yet,
            # so both endpoints surface its stable reason (400) and
            # store/change nothing (never a web-invented shape).
            self.assertEqual(res.status_code, 400, res.text)
            self.assertIn(reason, res.json().get("detail", ""))
            self.assertEqual(
                await self.shared.count_flow_rules(GUILD_ID), 0)
            record = await self._seed(_seeded_rule())
            res = await self.client.put(
                f"/api/flows/{GUILD_ID}/{record['id']}", json=body,
                headers=_owner_headers())
            self.assertEqual(res.status_code, 400, res.text)
            self.assertIn(reason, res.json().get("detail", ""))
            stored = await self.shared.get_flow_rule(
                GUILD_ID, record["id"])
            self.assertEqual(stored["actions"], record["actions"])

    async def test_create_over_deep_boolean_group_422(self):
        leaf = {"kind": "level_at_least", "level": 1}
        deep = {"op": "or", "children": [{"op": "or", "children": [
            {"op": "or", "children": [leaf]}]}]}
        res = await self._create(body={
            "name": "deep", "event_type": "level_up",
            "conditions": [deep],
            "actions": [{"kind": "send_message", "template": "hi"}]})
        self.assertEqual(res.status_code, 422, res.text)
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

    async def test_presets_listing_query_guild_and_alias(self):
        # GET /api/flows/presets?guild_id=... mirrors the registry;
        # the /{guild_id}/presets alias agrees, and the plain list
        # route is not shadowed by the literal "presets" segment.
        with self._env():
            res = await self.client.get(
                f"/api/flows/presets?guild_id={GUILD_ID}",
                headers=_owner_headers())
            self.assertEqual(res.status_code, 200)
            body = res.json()
            self.assertEqual(body["count"], 9)
            self.assertEqual(len(body["presets"]), 9)
            self.assertEqual(
                [p["name"] for p in body["presets"]],
                list(flow_core.PRESET_REGISTRY))
            for preset in body["presets"]:
                entry = flow_core.PRESET_REGISTRY[preset["name"]]
                self.assertTrue(preset["description"])
                self.assertEqual(
                    preset["description_key"],
                    f"flows.preset_{preset['name'].replace('-', '_')}")
                self.assertEqual(preset["event_type"],
                                 entry["event_type"])
                self.assertEqual(preset["params"], list(entry["params"]))
                self.assertEqual(preset["required_params"],
                                 list(entry["required_params"]))
                self.assertLessEqual(set(preset["required_params"]),
                                     set(preset["params"]))
                for param in preset["params"]:
                    self.assertEqual(
                        preset["params_schema"][param]["required"],
                        param in preset["required_params"])
                self.assertEqual(preset["aliases"], entry["aliases"])
            self.assertIn("flow_enabled", body)
            self.assertIn("kill_switch_global", body)
            self.assertIn("guild_suspended", body)

            res = await self.client.get(f"/api/flows/{GUILD_ID}/presets",
                                        headers=_owner_headers())
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["count"], 9)

            res = await self.client.get(f"/api/flows/{GUILD_ID}",
                                        headers=_owner_headers())
            self.assertEqual(res.status_code, 200)
            self.assertIn("rules", res.json())

    async def test_presets_auth_gates(self):
        api_main.ip_request_counts.clear()
        res = await self.client.get(
            f"/api/flows/presets?guild_id={GUILD_ID}")
        self.assertEqual(res.status_code, 401)
        res = await self.client.get(f"/api/flows/{GUILD_ID}/presets")
        self.assertEqual(res.status_code, 401)

        token = _make_token(allowed_guilds=[OTHER_GUILD_ID],
                            owned_guilds=[OTHER_GUILD_ID])
        headers = {"Authorization": f"Bearer {token}"}
        res = await self.client.get(
            f"/api/flows/presets?guild_id={GUILD_ID}", headers=headers)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get("detail"), GUILD_FORBIDDEN_DETAIL)

        # Read-only members may list presets (static metadata), like
        # catalog/status; no write permission is required.
        self.panel.user_permission = "read"
        res = await self.client.get(
            f"/api/flows/presets?guild_id={GUILD_ID}",
            headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["count"], 9)

    async def test_presets_defaults_and_env_gate_fields(self):
        # Additive fields: params_schema[param].default mirrors the
        # expansion defaults (localized text stays a per-locale dict),
        # and env_gate names the default-off bot-owner switch for the
        # burst/voice-time presets (None for the rest).
        with self._env(FLOW_BURST_CONDITIONS_ENABLED="",
                       FLOW_VOICE_TIME_CONDITIONS_ENABLED=""):
            res = await self.client.get(
                f"/api/flows/presets?guild_id={GUILD_ID}",
                headers=_owner_headers())
            self.assertEqual(res.status_code, 200)
            by_name = {p["name"]: p for p in res.json()["presets"]}
        burst = by_name["burst-alert"]
        self.assertEqual(burst["env_gate"], {
            "switch": "FLOW_BURST_CONDITIONS_ENABLED", "enabled": False})
        schema = burst["params_schema"]
        self.assertEqual(schema["count"]["default"], 20)
        self.assertEqual(schema["window"]["default"], 180)
        self.assertEqual(schema["title"]["default"],
                         "Message burst alert")
        self.assertEqual(schema["color"]["default"], "red")
        self.assertIsInstance(schema["text"]["default"], dict)
        self.assertIn("en", schema["text"]["default"])
        self.assertIsNone(schema["channel"]["default"])
        self.assertIsNone(schema["cooldown"]["default"])
        voice = by_name["voice-vip"]
        self.assertEqual(voice["env_gate"], {
            "switch": "FLOW_VOICE_TIME_CONDITIONS_ENABLED",
            "enabled": False})
        self.assertEqual(voice["params_schema"]["minutes"]["default"], 300)
        watch = by_name["person-watch"]
        self.assertIsNone(watch["env_gate"])
        self.assertIsInstance(watch["params_schema"]["text"]["default"], dict)

        with self._env(FLOW_BURST_CONDITIONS_ENABLED="1",
                       FLOW_VOICE_TIME_CONDITIONS_ENABLED="1"):
            res = await self.client.get(
                f"/api/flows/presets?guild_id={GUILD_ID}",
                headers=_owner_headers())
            by_name = {p["name"]: p for p in res.json()["presets"]}
        self.assertTrue(by_name["burst-alert"]["env_gate"]["enabled"])
        self.assertTrue(by_name["voice-vip"]["env_gate"]["enabled"])

    async def test_preset_create_valid_lands_draft_with_computed_tier(self):
        # Preset quick-create through the EXISTING create endpoint:
        # no event_type/actions in the body — the server expands
        # level-swap, computes tier L1, and lands a DRAFT (never
        # auto-enabled; no executions, dry_run_count 0).
        res = await self._create({
            "preset": "level-swap",
            "preset_params": {"revoke_role": ROLE_ID,
                              "grant_role": "555666777888999001"},
        })
        self.assertEqual(res.status_code, 200, res.text)
        rule = res.json()["rule"]
        self.assertEqual(rule["state"], "draft")
        self.assertEqual(rule["tier"], "L1")
        self.assertEqual(rule["event_type"], "level_up")
        self.assertEqual(rule["name"], "level-swap")
        self.assertEqual(rule["conditions"],
                         [{"kind": "level_at_least", "level": 10}])
        self.assertEqual([a["kind"] for a in rule["actions"]],
                         ["revoke_role", "grant_role"])
        self.assertEqual(rule["dry_run_count"], 0)
        # Stored record agrees (plain rule shape, no preset residue).
        stored = await self.shared.get_flow_rule(GUILD_ID, rule["id"])
        self.assertEqual(stored["state"], "draft")
        self.assertEqual(stored["tier"], "L1")
        self.assertNotIn("preset", stored)
        self.assertNotIn("preset_params", stored)
        self.assertEqual(self.shared.executions, [])

    async def test_preset_create_person_watch_name_and_cooldown(self):
        res = await self._create({
            "name": "Watch Alice",
            "preset": "person-watch",
            "preset_params": {"user": USER_ID, "channel": CHANNEL_ID,
                              "cooldown": 60, "locale": "en"},
        })
        self.assertEqual(res.status_code, 200, res.text)
        rule = res.json()["rule"]
        self.assertEqual(rule["name"], "Watch Alice")
        self.assertEqual(rule["state"], "draft")
        self.assertEqual(rule["tier"], "L0")
        self.assertEqual(rule["event_type"], "voice_join")
        self.assertEqual(rule["cooldown_seconds"], 60)
        self.assertEqual(rule["conditions"],
                         [{"kind": "actor_is", "actor_id": USER_ID}])
        self.assertEqual(rule["actions"][0]["kind"], "send_message")
        self.assertEqual(rule["actions"][0]["channel_id"], CHANNEL_ID)

    async def test_preset_create_bad_params_rejected(self):
        cases = [
            ({"preset": "no-such-preset", "preset_params": {}},
             "unknown_option"),
            ({"preset": "person-watch", "preset_params": {}},
             "bad_actor"),
            ({"preset": "person-watch",
              "preset_params": {"user": "not-a-snowflake"}},
             "bad_actor"),
            ({"preset": "selam-reaction",
              "preset_params": {"channel": "abc"}},
             "bad_channel"),
            ({"preset": "level-swap",
              "preset_params": {"revoke_role": ROLE_ID}},
             "bad_role"),
            ({"preset": "welcome-voice",
              "preset_params": {"bogus_param": "x"}},
             "unknown_option"),
        ]
        for body, reason in cases:
            with self.subTest(body=body):
                res = await self._create(body)
                self.assertEqual(res.status_code, 400, res.text)
                self.assertIn(reason, res.json().get("detail", ""))
        # Nothing was stored for any rejected body.
        self.assertEqual(await self.shared.count_flow_rules(GUILD_ID), 0)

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
        self.assertTrue(body["ceiling_verified"])  # real REST facts ran (W-3)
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

    async def test_dry_run_content_rule_earns_credit_gate_on(self):
        # P20 F1: with FLOW_CONTENT_TRIGGERS_ENABLED=1 the web synthetic
        # event mirrors the bot's (_content_match_view + message_id),
        # so a selam-shaped rule previews to dry_run and promotes.
        record = await self._seed(_seeded_rule(body=VALID_SELAM_BODY))
        with self._env(FLOW_ENABLED="1", FLOW_CONTENT_TRIGGERS_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(len(body["decisions"]), 1)
        decision = body["decisions"][0]
        self.assertEqual(decision["outcome"], "dry_run")
        self.assertEqual(decision["action_kind"], "add_reaction")
        self.assertTrue(all(r.get("outcome") != "executed"
                            for r in self.shared.executions))
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")
        self.assertEqual(body["rule"]["dry_run_count"], 1)

    async def test_dry_run_content_rule_feature_off_gate_off(self):
        # Gate off (default): still denied_ceiling/feature_off naming
        # the switch, no credit, no promotion.
        record = await self._seed(_seeded_rule(body=VALID_SELAM_BODY))
        with self._env(FLOW_ENABLED="1", FLOW_CONTENT_TRIGGERS_ENABLED=""):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(len(body["decisions"]), 1)
        decision = body["decisions"][0]
        self.assertEqual(decision["outcome"], "denied_ceiling")
        self.assertEqual(decision["reason"], "feature_off")
        self.assertEqual(decision.get("feature_off_switch"),
                         "FLOW_CONTENT_TRIGGERS_ENABLED")
        self.assertIn("FLOW_CONTENT_TRIGGERS_ENABLED",
                      decision.get("message") or "")
        self.assertIn("FLOW_CONTENT_TRIGGERS_ENABLED",
                      body.get("message") or "")
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "draft")
        self.assertEqual(body["rule"]["dry_run_count"], 0)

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

    async def _credited_dry_run(self, record):
        await self.shared.record_flow_execution(GUILD_ID, {
            "execution_id": "credit", "rule_id": record["id"],
            "rule_version": record["version"], "outcome": "dry_run",
            "reason_code": "ok"})

    async def test_enable_panel_write_non_manager_403(self):
        # H-2 attack: panel-write user who is not a guild manager on
        # live Discord facts must not enable an L1 grant_role rule,
        # even when a real dry-run credit exists and the rule owner
        # is a manager.
        other = "999000888777666555"
        record = await self._seed(_seeded_rule(
            state="testing", created_by=other))
        await self._credited_dry_run(record)
        self.panel.user_permission = "write"
        self.ceiling_overrides[USER_ID] = {
            "guild_owner_id": other,
            "owner_is_guild_owner": False,
            "owner_permissions": set(),
        }
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_member_headers())
        self.assertEqual(res.status_code, 403, res.text)
        self.assertIn("flow_enable_manager_required",
                      res.json().get("detail", ""))
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    async def test_enable_empty_snapshot_503(self):
        # Empty synced owner snapshot must fail closed, never enable
        # on a vacuous ceiling pass.
        record = await self._seed(_seeded_rule(state="testing"))
        await self._credited_dry_run(record)
        self.panel.user_roles = ()
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 503, res.text)
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    async def test_enable_ceiling_facts_failure_503(self):
        record = await self._seed(_seeded_rule(state="testing"))
        await self._credited_dry_run(record)
        self.ceiling_facts_error = True
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 503, res.text)
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    async def test_preview_dry_run_without_ceiling_does_not_satisfy_gate(self):
        # W-3 attack: a dry-run whose real ceiling evaluation fails
        # (owner lost manage_roles) must not mint a dry_run credit,
        # must not promote draft->testing, and enable stays denied.
        other = "999000888777666555"
        record = await self._seed(_seeded_rule())  # L1 grant_role draft
        self.ceiling_overrides[USER_ID] = {
            "guild_owner_id": other,
            "owner_is_guild_owner": False,
            "owner_permissions": {"manage_guild"},
        }
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
            self.assertEqual(res.status_code, 200, res.text)
            body = res.json()
            self.assertTrue(body["ceiling_verified"])  # real facts ran
            self.assertEqual(body["decisions"][0]["outcome"], "denied_ceiling")
            self.assertEqual(body["decisions"][0]["reason"],
                             "ceiling_owner_lost")
            self.assertEqual(body["rule"]["dry_run_count"], 0)
            stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
            self.assertEqual(stored["state"], "draft")  # no promotion
            # Even a forced enable attempt hits the dry-run gate.
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 400, res.text)
        self.assertIn("not_tested", res.json().get("detail", ""))

    async def test_preview_snapshot_present_no_perm_new_reason(self):
        # FLOW7-CEILREASON: snapshot on file + owner lost manage_roles
        # -> ceiling_owner_perm_lost in the web preview (contrast the
        # empty-snapshot case above, which stays ceiling_owner_lost).
        other = "999000888777666555"
        record = await self._seed(_seeded_rule(snapshot=(SNAPSHOT_ROLE_ID,)))
        self.ceiling_overrides[USER_ID] = {
            "guild_owner_id": other,
            "owner_is_guild_owner": False,
            "owner_permissions": {"manage_guild"},
        }
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
            self.assertEqual(res.status_code, 200, res.text)
            body = res.json()
            self.assertEqual(body["decisions"][0]["outcome"], "denied_ceiling")
            self.assertEqual(body["decisions"][0]["reason"],
                             "ceiling_owner_perm_lost")
            self.assertEqual(body["rule"]["dry_run_count"], 0)

    async def test_enable_owner_ceiling_denied_403(self):
        # Dry-run credit exists (e.g. from the bot) but the rule owner
        # no longer passes the live ceiling: enable must refuse.
        other = "999000888777666555"
        record = await self._seed(_seeded_rule(state="testing"))
        await self._credited_dry_run(record)
        self.ceiling_overrides[USER_ID] = {
            "guild_owner_id": other,
            "owner_is_guild_owner": False,
            "owner_permissions": {"manage_guild"},  # manager, not role-admin
        }
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 403, res.text)
        # FLOW7-CEILREASON: web enable stamps the fresh (non-empty)
        # snapshot before the ceiling loop, so a live perm loss reads
        # ceiling_owner_perm_lost, not the empty-snapshot owner_lost.
        self.assertIn("ceiling_owner_perm_lost", res.json().get("detail", ""))
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    # -- FLOW-P3 3C invoke_command ceiling (web) --------------------------------

    def _grant_invoke(self):
        self.shared.flow_command_grants.add((GUILD_ID, "rep_count"))

    async def test_invoke_granted_dry_run_and_enable_pass(self):
        # Granted + owner-as-invoker gate proven: preview mints the
        # credit (with flow_command_key audited) and enable succeeds
        # with the fresh snapshot stored.
        # M-12 (base): L2 enable needs approver != author; the token
        # user (guild owner) enables a rule authored by another admin.
        record = await self._seed(_seeded_rule(
            body=VALID_INVOKE_BODY, created_by="999000888777666555"))
        self.assertEqual(record["tier"], "L2")
        self._grant_invoke()
        with self._env(FLOW_ENABLED="1", FLOW_INVOKE_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
            self.assertEqual(res.status_code, 200, res.text)
            body = res.json()
            self.assertTrue(body["ceiling_verified"])
            decision = body["decisions"][0]
            self.assertEqual(decision["outcome"], "dry_run")
            self.assertEqual(decision["action_kind"], "invoke_command")
            self.assertEqual(decision["action_tier"], "L2")
            self.assertEqual(
                self.shared.executions[0].get("flow_command_key"), "rep_count")
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["rule"]["state"], "enabled")
        self.assertEqual(res.json()["rule"]["owner_role_ids_snapshot"],
                         [SNAPSHOT_ROLE_ID])

    async def test_invoke_without_guild_grant_preview_denied_no_credit(self):
        # No flow_command_allowlist grant: four-gate ceiling denies
        # invoke_guild_denied, no dry-run credit, no promotion.
        record = await self._seed(_seeded_rule(body=VALID_INVOKE_BODY))
        with self._env(FLOW_ENABLED="1", FLOW_INVOKE_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertTrue(body["ceiling_verified"])  # real facts ran
        self.assertEqual(body["decisions"][0]["outcome"], "denied_ceiling")
        self.assertEqual(body["decisions"][0]["reason"], "invoke_guild_denied")
        self.assertEqual(body["rule"]["dry_run_count"], 0)
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "draft")

    async def test_invoke_enable_without_grant_403(self):
        # A bot-minted credit cannot enable past a missing grant.
        # (Author != enabler for M-12 L2 approval, as above.)
        record = await self._seed(_seeded_rule(
            state="testing", body=VALID_INVOKE_BODY,
            created_by="999000888777666555"))
        await self._credited_dry_run(record)
        with self._env(FLOW_ENABLED="1", FLOW_INVOKE_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 403, res.text)
        self.assertIn("invoke_guild_denied", res.json().get("detail", ""))
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    async def test_invoke_owner_gate_denied_preview_and_enable(self):
        # Owner-as-invoker gate fails (command disabled for the guild
        # in command_permissions): preview denies invoke_owner_lost
        # and enable refuses even with a credit and a grant. The rule
        # owner is a non-guild-owner member; the enabler (token user)
        # is the guild owner, so the L2 enabler gate passes and the
        # denial is the owner gate itself.
        other = "999000888777666555"
        record = await self._seed(_seeded_rule(
            state="testing", body=VALID_INVOKE_BODY, created_by=other))
        self._grant_invoke()
        self.shared.command_permission_row = (0, "[]")  # disabled
        self.ceiling_overrides[other] = {
            "owner_permissions": {"manage_guild"},  # manager, not admin
        }
        with self._env(FLOW_ENABLED="1", FLOW_INVOKE_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
            self.assertEqual(res.status_code, 200, res.text)
            decision = res.json()["decisions"][0]
            self.assertEqual(decision["outcome"], "denied_ceiling")
            self.assertEqual(decision["reason"], "invoke_owner_lost")
            await self._credited_dry_run(record)
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 403, res.text)
        self.assertIn("invoke_owner_lost", res.json().get("detail", ""))
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    async def test_invoke_feature_off_preview_denied_no_credit(self):
        # FLOW_INVOKE_ENABLED off: preview denies invoke_feature_off
        # (cog dispatcher parity) even granted, and mints no credit.
        record = await self._seed(_seeded_rule(body=VALID_INVOKE_BODY))
        self._grant_invoke()
        with self._env(FLOW_ENABLED="1"):  # FLOW_INVOKE_ENABLED off
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["decisions"][0]["outcome"], "denied_ceiling")
        self.assertEqual(body["decisions"][0]["reason"], "invoke_feature_off")
        self.assertEqual(body["rule"]["dry_run_count"], 0)
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "draft")

    async def test_invoke_enable_snapshot_lost_403(self):
        # Fresh enable snapshot holds a role the owner no longer
        # holds live: snapshot ceiling denies invoke_owner_lost.
        # (Author != enabler for M-12 L2 approval, as above.)
        record = await self._seed(_seeded_rule(
            state="testing", body=VALID_INVOKE_BODY,
            created_by="999000888777666555"))
        await self._credited_dry_run(record)
        self._grant_invoke()
        self.ceiling_overrides["999000888777666555"] = {"owner_role_ids": set()}
        with self._env(FLOW_ENABLED="1", FLOW_INVOKE_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 403, res.text)
        self.assertIn("invoke_owner_lost", res.json().get("detail", ""))
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "testing")

    async def test_enable_l2_manager_not_guild_owner_403_then_owner_ok(self):
        other = "999000888777666555"
        body = {"name": "Leave timeout", "event_type": "voice_leave",
                "conditions": [],
                "actions": [{"kind": "timeout_member", "minutes": 10}]}
        record = await self._seed(_seeded_rule(
            state="testing", body=body, created_by=other))
        self.assertEqual(record["tier"], "L2")
        await self._credited_dry_run(record)
        # Enabler (USER_ID) is a manager but not the guild owner.
        self.ceiling_overrides[USER_ID] = {
            "guild_owner_id": other,
            "owner_is_guild_owner": False,
            "owner_permissions": {"manage_guild", "moderate_members"},
        }
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
            self.assertEqual(res.status_code, 403, res.text)
            self.assertIn("flow_enable_owner_only",
                          res.json().get("detail", ""))
            # The guild owner enabling the same rule works.
            self.ceiling_overrides[USER_ID] = {"guild_owner_id": USER_ID}
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/enable", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["rule"]["state"], "enabled")

    async def test_dry_run_ceiling_facts_failure_503_no_audit(self):
        record = await self._seed(_seeded_rule())
        self.ceiling_facts_error = True
        with self._env(FLOW_ENABLED="1"):
            res = await self.client.post(
                f"/api/flows/{GUILD_ID}/{record['id']}/dry-run", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 503, res.text)
        self.assertEqual(self.shared.executions, [])
        stored = await self.shared.get_flow_rule(GUILD_ID, record["id"])
        self.assertEqual(stored["state"], "draft")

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
