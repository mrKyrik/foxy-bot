"""Commands write API tests: four POST endpoints (web/api/main.py).

Scope:
- POST /api/commands/{guild_id}          (1824, ``update_command``)
- POST /api/commands/category/{guild_id} (2015, ``update_category_commands``)
- POST /api/commands/category/{guild_id}/roles        (2034, add role)
- POST /api/commands/category/{guild_id}/roles/remove (2064, remove role)

Behaviors (the current contract in main.py is pinned; production code does not change):
- request without a token -> 401, read-authorized member -> 403 (``verify_write_access``,
  main.py:353-356); the owner and write-authorized members can write.
- Single POST: if ``allowed_roles`` is a list it is written to the DB with ``json.dumps``;
  if it is a string, it is written as-is (the dashboard sends a JSON.stringify-ed string,
  CommandManagementPage.jsx:218-221).
- Category POST: a separate INSERT ... ON CONFLICT upsert for each command,
  with the fixed '[]' literal for ``allowed_roles`` in the SQL.
- Roles POST: the existing row is read; if the role is already present it is deduped (not added a second time),
  broken JSON -> [] fallback, and if there is no row a new INSERT with is_enabled=1.
- Roles/remove POST: if there is no row the command is skipped, broken JSON -> []
  fallback (no UPDATE runs because the role is not in the list), and if the role is present
  it is removed with an UPDATE.
- If there is no DB connection (``conn.conn`` is None), all four endpoints return 500
  ``Database connection failed``.

Pattern: tests/test_panel_auth_api.py (real JWT + fake DB patch).
The live DB is not touched; ``get_db_connection`` is patched with a fake factory.
"""

import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx
import jwt

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (sets the test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
USER_ID = "111222333444555666"
ROLE_A = "333444555666777888"
ROLE_B = "444555666777888999"

WRITE_REQUIRED_DETAIL = "You do not have write permission to perform this action."


def _make_token(*, owned=False) -> str:
    payload = {
        "type": "access",
        "user_id": USER_ID,
        "allowed_guilds": [GUILD_ID],
        "owned_guilds": [GUILD_ID] if owned else [],
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _owner_headers() -> dict:
    return {"Authorization": f"Bearer {_make_token(owned=True)}"}


def _member_headers() -> dict:
    """Non-owner member; the fake DB's user_permission determines the level."""
    return {"Authorization": f"Bearer {_make_token()}"}


class _FakeCursor:
    """Answers verify_guild_access + the four handler queries based on the SQL."""

    def __init__(self, db):
        self._db = db
        self._kind = None
        self._cmd = None
        self.rowcount = 1

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = " ".join(str(sql).lower().split())
        if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
            self._kind = "user_perm"  # verify_guild_access's 1st query
        elif "from user_current_roles" in lowered:
            self._kind = "roles"  # verify_guild_access's 2nd query
        elif lowered.startswith("select") and "from command_permissions" in lowered:
            self._kind = "cmd_row"  # roles/roles-remove handler SELECT
            self._cmd = params[1] if params and len(params) > 1 else None
        else:
            self._kind = "write"

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        if self._kind == "cmd_row":
            row = self._db.command_rows.get(self._cmd)
            return dict(row) if row is not None else None
        return None

    async def fetchall(self):
        if self._kind == "roles":
            return [{"role_id": r} for r in self._db.user_roles]
        return []


class _FakeDb:
    """test_panel_auth_api._FakeDb pattern + command_permissions rows.

    If ``conn`` is False, a connection-less fake DB is made (``conn.conn`` is None);
    handlers raise 500 in this case (main.py:1828-1829 etc.).
    ``command_rows``: command name -> {"is_enabled": int, "allowed_roles": str}.
    """

    def __init__(self, *, conn=True, user_permission=None, user_roles=(),
                 command_rows=None):
        self.conn = object() if conn else None
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.command_rows = dict(command_rows or {})
        self.executed = []
        self.committed = False

    def cursor(self):
        return _FakeCursor(self)

    async def commit(self):
        self.committed = True

    async def close(self):
        pass


class _FakeDbCtx:
    def __init__(self, db):
        self._db = db

    async def __aenter__(self):
        return self._db

    async def __aexit__(self, *a):
        return False


def _fake_connection_factory(db, calls):
    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return _FakeDbCtx(db)

    return _get_db_connection


def _writes(db, *keywords):
    """(sql, params) whose query text contains one of the given keywords."""
    return [(sql, params) for sql, params in db.executed
            if any(k in str(sql).lower() for k in keywords)]


VALID_SINGLE_BODY = {
    "command_name": "ping",
    "is_enabled": 1,
    "allowed_roles": [ROLE_A],
}

VALID_CATEGORY_BODY = {"commands": ["ping", "rank"], "is_enabled": 0}
VALID_ROLE_BODY = {"commands": ["ping"], "role_id": ROLE_B}


class TestCommandsWriteAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _call_all_endpoints(self, headers):
        """Calls all four write endpoints with valid bodies."""
        return {
            "single": await self.client.post(
                f"/api/commands/{GUILD_ID}", json=VALID_SINGLE_BODY,
                headers=headers),
            "category": await self.client.post(
                f"/api/commands/category/{GUILD_ID}",
                json=VALID_CATEGORY_BODY, headers=headers),
            "roles_add": await self.client.post(
                f"/api/commands/category/{GUILD_ID}/roles",
                json=VALID_ROLE_BODY, headers=headers),
            "roles_remove": await self.client.post(
                f"/api/commands/category/{GUILD_ID}/roles/remove",
                json=VALID_ROLE_BODY, headers=headers),
        }

    # ------------------------------------------------------------------ 401

    async def test_missing_token_returns_401_on_all_endpoints(self):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            responses = await self._call_all_endpoints(headers={})
        for name, res in responses.items():
            with self.subTest(endpoint=name):
                self.assertEqual(res.status_code, 401)
        self.assertEqual(calls, [])

    # ------------------------------------------------------------------ 403

    async def test_read_member_forbidden_on_all_endpoints(self):
        db = _FakeDb(user_permission="read")
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            responses = await self._call_all_endpoints(
                headers=_member_headers())
        for name, res in responses.items():
            with self.subTest(endpoint=name):
                self.assertEqual(res.status_code, 403)
                self.assertEqual(res.json().get("detail"),
                                 WRITE_REQUIRED_DETAIL)
        # Authorization denial happens before the handler body: there are no write queries.
        self.assertFalse(_writes(db, "insert", "update"))
        self.assertFalse(db.committed)

    async def test_write_member_can_post_single_command(self):
        """A write-authorized (non-owner) member succeeds on the single POST."""
        db = _FakeDb(user_permission="write")
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.post(
                f"/api/commands/{GUILD_ID}", json=VALID_SINGLE_BODY,
                headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertTrue(db.committed)

    # --------------------------------------------------------------- no-DB 500

    async def test_no_db_connection_returns_500_on_all_endpoints(self):
        db = _FakeDb(conn=False)
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            responses = await self._call_all_endpoints(
                headers=_owner_headers())
        for name, res in responses.items():
            with self.subTest(endpoint=name):
                self.assertEqual(res.status_code, 500)
                self.assertEqual(res.json().get("detail"),
                                 "Database connection failed")
        self.assertEqual(db.executed, [])
        self.assertFalse(db.committed)

    # ------------------------------------------- POST /api/commands/{guild}

    async def _post_single(self, body, db=None):
        db = db or _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.post(
                f"/api/commands/{GUILD_ID}", json=body,
                headers=_owner_headers())
        return res, db

    async def test_single_roles_list_is_json_dumped(self):
        body = {**VALID_SINGLE_BODY, "allowed_roles": [ROLE_A, ROLE_B]}
        res, db = await self._post_single(body)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertTrue(db.committed)
        inserts = _writes(db, "insert into command_permissions")
        self.assertEqual(len(inserts), 1)
        sql, params = inserts[0]
        self.assertIn("ON CONFLICT(guild_id, command_name)", sql)
        self.assertIn("DO UPDATE SET is_enabled=excluded.is_enabled", sql)
        self.assertEqual(
            params,
            (GUILD_ID, "ping", 1, json.dumps([ROLE_A, ROLE_B])))

    async def test_single_roles_string_passed_through_verbatim(self):
        """The dashboard sends a string (JSON.stringify); the handler writes it untouched."""
        raw = json.dumps([ROLE_A])
        body = {**VALID_SINGLE_BODY, "is_enabled": 0, "allowed_roles": raw}
        res, db = await self._post_single(body)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        inserts = _writes(db, "insert into command_permissions")
        self.assertEqual(len(inserts), 1)
        self.assertEqual(inserts[0][1], (GUILD_ID, "ping", 0, raw))

    async def test_single_roles_empty_list_writes_empty_json(self):
        body = {**VALID_SINGLE_BODY, "allowed_roles": []}
        res, db = await self._post_single(body)
        self.assertEqual(res.status_code, 200)
        inserts = _writes(db, "insert into command_permissions")
        self.assertEqual(len(inserts), 1)
        self.assertEqual(inserts[0][1][3], "[]")

    # ------------------------------------ POST /api/commands/category/{guild}

    async def test_category_bulk_upserts_each_command_with_empty_roles(self):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.post(
                f"/api/commands/category/{GUILD_ID}",
                json=VALID_CATEGORY_BODY, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertTrue(db.committed)
        inserts = _writes(db, "insert into command_permissions")
        self.assertEqual(len(inserts), 2)
        for sql, params in inserts:
            # allowed_roles is not a parameter, it is the fixed '[]' literal in the SQL.
            self.assertIn("'[]'", sql)
            self.assertIn("DO UPDATE SET is_enabled=excluded.is_enabled", sql)
        self.assertEqual(
            [p for _, p in inserts],
            [(GUILD_ID, "ping", 0), (GUILD_ID, "rank", 0)])

    async def test_category_empty_commands_list_commits_without_writes(self):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.post(
                f"/api/commands/category/{GUILD_ID}",
                json={"commands": [], "is_enabled": 1},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertEqual(db.executed, [])
        self.assertTrue(db.committed)

    # ------------------------------- POST .../category/{guild}/roles (add)

    async def _post_roles_add(self, body, db):
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            return await self.client.post(
                f"/api/commands/category/{GUILD_ID}/roles", json=body,
                headers=_owner_headers())

    async def test_roles_add_appends_new_role_to_existing(self):
        db = _FakeDb(command_rows={
            "ping": {"is_enabled": 0, "allowed_roles": json.dumps([ROLE_A])}})
        res = await self._post_roles_add(VALID_ROLE_BODY, db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertTrue(db.committed)
        inserts = _writes(db, "insert into command_permissions")
        self.assertEqual(len(inserts), 1)
        sql, params = inserts[0]
        self.assertIn("DO UPDATE SET allowed_roles=excluded.allowed_roles", sql)
        # The existing is_enabled is preserved (0), the role is added to the list.
        self.assertEqual(
            params,
            (GUILD_ID, "ping", 0, json.dumps([ROLE_A, ROLE_B])))

    async def test_roles_add_dedupes_existing_role(self):
        db = _FakeDb(command_rows={
            "ping": {"is_enabled": 1,
                     "allowed_roles": json.dumps([ROLE_A, ROLE_B])}})
        res = await self._post_roles_add(VALID_ROLE_BODY, db)
        self.assertEqual(res.status_code, 200)
        inserts = _writes(db, "insert into command_permissions")
        self.assertEqual(len(inserts), 1)
        # The role is already present: it is not added a second time, the list is written unchanged.
        self.assertEqual(json.loads(inserts[0][1][3]), [ROLE_A, ROLE_B])

    async def test_roles_add_broken_json_falls_back_to_empty_list(self):
        db = _FakeDb(command_rows={
            "ping": {"is_enabled": 1, "allowed_roles": "{bozuk-json"}})
        res = await self._post_roles_add(VALID_ROLE_BODY, db)
        self.assertEqual(res.status_code, 200)
        inserts = _writes(db, "insert into command_permissions")
        self.assertEqual(len(inserts), 1)
        # Broken JSON -> [] fallback, only the new role is written.
        self.assertEqual(inserts[0][1][3], json.dumps([ROLE_B]))

    async def test_roles_add_missing_row_defaults_enabled_and_inserts(self):
        db = _FakeDb(command_rows={})  # no row
        res = await self._post_roles_add(VALID_ROLE_BODY, db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        inserts = _writes(db, "insert into command_permissions")
        self.assertEqual(len(inserts), 1)
        self.assertEqual(
            inserts[0][1], (GUILD_ID, "ping", 1, json.dumps([ROLE_B])))

    async def test_roles_add_empty_stored_roles_treated_as_empty(self):
        db = _FakeDb(command_rows={
            "ping": {"is_enabled": 1, "allowed_roles": "[]"}})
        res = await self._post_roles_add(VALID_ROLE_BODY, db)
        self.assertEqual(res.status_code, 200)
        inserts = _writes(db, "insert into command_permissions")
        self.assertEqual(len(inserts), 1)
        self.assertEqual(inserts[0][1][3], json.dumps([ROLE_B]))

    # --------------------------- POST .../category/{guild}/roles/remove

    async def _post_roles_remove(self, body, db):
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            return await self.client.post(
                f"/api/commands/category/{GUILD_ID}/roles/remove",
                json=body, headers=_owner_headers())

    async def test_roles_remove_removes_role_and_updates(self):
        db = _FakeDb(command_rows={
            "ping": {"is_enabled": 1,
                     "allowed_roles": json.dumps([ROLE_A, ROLE_B])}})
        res = await self._post_roles_remove(
            {"commands": ["ping"], "role_id": ROLE_A}, db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertTrue(db.committed)
        updates = _writes(db, "update command_permissions")
        self.assertEqual(len(updates), 1)
        self.assertEqual(
            updates[0][1], (json.dumps([ROLE_B]), GUILD_ID, "ping"))
        self.assertEqual(_writes(db, "insert into command_permissions"), [])

    async def test_roles_remove_missing_row_is_skipped(self):
        """A command with no row is skipped; the other command is processed normally."""
        db = _FakeDb(command_rows={
            "rank": {"is_enabled": 1,
                     "allowed_roles": json.dumps([ROLE_B])}})
        res = await self._post_roles_remove(
            {"commands": ["ping", "rank"], "role_id": ROLE_B}, db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertTrue(db.committed)
        updates = _writes(db, "update command_permissions")
        # No UPDATE for 'ping' (missing row); only 'rank' is updated.
        self.assertEqual(
            [p for _, p in updates], [(json.dumps([]), GUILD_ID, "rank")])
        selects = _writes(db, "select is_enabled, allowed_roles")
        self.assertEqual(len(selects), 2)

    async def test_roles_remove_broken_json_falls_back_and_skips_update(self):
        db = _FakeDb(command_rows={
            "ping": {"is_enabled": 1, "allowed_roles": "bozuk{{"}})
        res = await self._post_roles_remove(
            {"commands": ["ping"], "role_id": ROLE_B}, db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        # Broken JSON -> [] fallback; the role is not in the list -> no UPDATE runs,
        # but the handler still commits and returns success.
        self.assertEqual(_writes(db, "update command_permissions"), [])
        self.assertTrue(db.committed)

    async def test_roles_remove_absent_role_skips_update(self):
        db = _FakeDb(command_rows={
            "ping": {"is_enabled": 1,
                     "allowed_roles": json.dumps([ROLE_A])}})
        res = await self._post_roles_remove(
            {"commands": ["ping"], "role_id": ROLE_B}, db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(_writes(db, "update command_permissions"), [])
        self.assertTrue(db.committed)


if __name__ == "__main__":
    unittest.main()
