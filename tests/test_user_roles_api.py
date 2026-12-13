"""Tests for GET /api/users/{guild_id}/{user_id}/roles (web/api/main.py:1050-1061).

Pinned behaviors (``get_user_current_roles``):
- (1) If there is no ``conn`` (``not conn``) **or** no ``conn.conn`` -> 200
  ``{"roles": []}`` (main.py:1053-1054); no cursor is ever created.
- (2) If there are rows -> 200 ``{"roles": [...]}`` (main.py:1055-1061);
  the query is ``SELECT role_id, role_name FROM user_current_roles
  WHERE guild_id=? AND user_id=?`` and the parameters are, in order,
  ``(guild_id, user_id)``; each row is returned via ``dict(row)``.
- (2b) If there is a connection but no rows, fetchall's empty list ->
  ``{"roles": []}`` (the same 200 body, but this time the query runs).

Dashboard consumer: ``web/dashboard/src/components/UserLookPanel.jsx:52``
reads ``res.data.roles || []`` and uses ``role_id``/``role_name`` for each
role (:206-218) — which is why the return shape is pinned exactly.

Pattern: ``_FakeDbCtx`` from tests/test_panel_auth_api.py
(``async with await get_db_connection()``). An owner token is used:
``verify_guild_access`` passes for an owner without touching the DB at all
(main.py:309-310), so the handler's ``get_db_connection`` call and the
``user_current_roles`` query are measured in isolation. No live DB is touched.
"""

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
# The token-owner (auth) user and the queried user are deliberately different:
# the parameter order (guild_id, user_id) can only be proven this way.
AUTH_USER_ID = "111222333444555666"
TARGET_USER_ID = "222333444555666777"

ROLE_ROWS = (
    {"role_id": "444555666777888999", "role_name": "Moderatör"},
    {"role_id": "555666777888999000", "role_name": "Etkinlik Ekibi"},
)


def _owner_headers() -> dict:
    payload = {
        "type": "access",
        "user_id": AUTH_USER_ID,
        "allowed_guilds": [GUILD_ID],
        "owned_guilds": [GUILD_ID],
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return {"Authorization": f"Bearer {token}"}


class _FakeCursor:
    """Records the handler query (containing ``role_name``) and returns the rows."""

    def __init__(self, db):
        self._db = db

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))

    async def fetchall(self):
        return [dict(row) for row in self._db.roles_rows]


class _FakeDb:
    """Fake of a connected DB; ``conn=False`` fakes the disconnected state
    (the counterpart of ``AsyncOracleConnection(None, None)`` on
    get_db_connection's error path, pattern from tests/test_panel_auth_api.py)."""

    def __init__(self, *, conn=True, roles_rows=()):
        self.conn = object() if conn else None
        self.roles_rows = tuple(roles_rows)
        self.executed = []
        self.cursor_created = False

    def cursor(self):
        self.cursor_created = True
        return _FakeCursor(self)

    async def commit(self):
        pass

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
    """Factory returning an async context manager from ``await get_db_connection()``."""

    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return _FakeDbCtx(db)

    return _get_db_connection


class TestUserRolesAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # If the rate-limit counter carries over between tests, a surprise 429 appears.
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _get_roles(self):
        return await self.client.get(
            f"/api/users/{GUILD_ID}/{TARGET_USER_ID}/roles",
            headers=_owner_headers())

    # ---------------------------------------------------------- (1) no conn

    async def test_no_connection_returns_empty_roles(self):
        """If ``conn.conn`` is None, 200 ``{"roles": []}``; the query does not run
        (main.py:1053-1054)."""
        db = _FakeDb(conn=False, roles_rows=ROLE_ROWS)
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._get_roles()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"roles": []})
        # The handler went to the DB, but in the disconnected branch there is no cursor/query.
        self.assertEqual(len(calls), 1)
        self.assertEqual(db.executed, [])
        self.assertFalse(db.cursor_created)

    async def test_none_connection_returns_empty_roles(self):
        """If ``conn`` itself is None, the same empty return (``not conn`` branch)."""
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(None, calls)):
            res = await self._get_roles()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"roles": []})
        self.assertEqual(len(calls), 1)

    # ----------------------------------------------------- (2) rows exist

    async def test_role_rows_returned_with_guild_and_user_params(self):
        """Rows return ``{"roles": [...]}``; the query and the parameter order
        (guild_id, user_id) are pinned (main.py:1055-1061)."""
        db = _FakeDb(roles_rows=ROLE_ROWS)
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._get_roles()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"roles": list(ROLE_ROWS)})
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(db.executed), 1)
        sql, params = db.executed[0]
        normalized = " ".join(str(sql).lower().split())
        self.assertIn(
            "select role_id, role_name from user_current_roles "
            "where guild_id=? and user_id=?", normalized)
        self.assertEqual(params, (GUILD_ID, TARGET_USER_ID))

    async def test_connected_but_no_rows_returns_empty_roles(self):
        """Connection present, no rows: the query runs, the body is again
        ``{"roles": []}``."""
        db = _FakeDb(roles_rows=())
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._get_roles()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"roles": []})
        self.assertEqual(len(db.executed), 1)
        self.assertEqual(db.executed[0][1], (GUILD_ID, TARGET_USER_ID))


if __name__ == "__main__":
    unittest.main()
