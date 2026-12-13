"""Tests for the error branches of GET /api/global_stats (web/api/main.py:908-931).

Scope - the ``get_global_stats`` branches are pinned:
1. Both queries succeed: distinct values guilds=7 / users=42 and SQL
   order channel_cache -> user_cache (no swapping).
2. No connection (conn None and conn.conn None) -> ``{0, 0}``; early
   return without ever creating a cursor.
3. 1st query error (main.py:919-921) -> ``{0, 42}`` and the 2nd query still runs
   (isolation); the reverse -> ``{7, 0}``.
4. Both queries error -> ``{0, 0}``; the exception does not propagate to the HTTP layer (200).
5. fetchone None -> ``{0, 0}`` (partial states pinned separately for each branch).

Pattern: tests/test_panel_auth_api.py fake-DB (``patch.object(api_main,
"get_db_connection", ...)`` + ASGI client). The live DB is never touched.
"""

import os
import sys
import unittest
from unittest.mock import patch

import httpx

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402,F401  (sets the test JWT_SECRET default before importing web.api.main; same pattern as panel_auth)
from web.api import main as api_main  # noqa: E402
from web.api.main import app  # noqa: E402

GUILDS_SQL = "SELECT COUNT(DISTINCT guild_id) as c FROM channel_cache"
USERS_SQL = "SELECT COUNT(*) as c FROM user_cache"


class _FakeCursor:
    """Answers global_stats's two queries based on the SQL; can raise an error."""

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = " ".join(str(sql).lower().split())
        if "from channel_cache" in lowered:
            self._kind = "guilds"  # 1st query (main.py:916)
            if self._db.guilds_error:
                raise RuntimeError("SECRET_DB_DOWN_GUILDS")
        elif "from user_cache" in lowered:
            self._kind = "users"  # 2nd query (main.py:924)
            if self._db.users_error:
                raise RuntimeError("SECRET_DB_DOWN_USERS")
        else:  # pragma: no cover - the handler runs only these two queries
            self._kind = "unknown"

    async def fetchone(self):
        if self._kind == "guilds":
            return None if self._db.guilds_row_none else {"c": self._db.guilds_value}
        if self._kind == "users":
            return None if self._db.users_row_none else {"c": self._db.users_value}
        return None


class _FakeDb:
    """test_panel_auth_api._FakeDb pattern + global_stats scenario fields."""

    def __init__(self, *, conn=True, guilds_value=7, users_value=42,
                 guilds_error=False, users_error=False,
                 guilds_row_none=False, users_row_none=False):
        self.conn = object() if conn else None
        self.guilds_value = guilds_value
        self.users_value = users_value
        self.guilds_error = guilds_error
        self.users_error = users_error
        self.guilds_row_none = guilds_row_none
        self.users_row_none = users_row_none
        self.executed = []
        self.cursor_calls = 0

    def cursor(self):
        self.cursor_calls += 1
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
    """Factory returning an async context manager for ``await get_db_connection()``."""

    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return _FakeDbCtx(db)

    return _get_db_connection


class TestGlobalStatsFailures(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # If the rate-limit counter carries across tests, a surprise 429 appears.
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _get_stats(self, db):
        """Patched GET /api/global_stats; returns (status, body)."""
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get("/api/global_stats")
        return res.status_code, res.json()

    # ------------------------------------------------------------- (1) success

    async def test_both_queries_succeed_distinct_values_and_sql_order(self):
        """Distinct 7/42 values: SQL order / no swapping is pinned."""
        db = _FakeDb(guilds_value=7, users_value=42)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 7, "total_users": 42})
        self.assertEqual([sql for sql, _ in db.executed],
                         [GUILDS_SQL, USERS_SQL])
        self.assertEqual(db.cursor_calls, 1)

    # ------------------------------------------------------- (2) no connection

    async def test_conn_is_none_returns_zeros(self):
        """If get_db_connection returns None (conn None branch, main.py:911): {0,0}."""
        status, body = await self._get_stats(None)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 0, "total_users": 0})

    async def test_conn_conn_is_none_returns_zeros_without_cursor(self):
        """If conn.conn is None, no cursor is ever created (main.py:911-914)."""
        db = _FakeDb(conn=False)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 0, "total_users": 0})
        self.assertEqual(db.cursor_calls, 0)
        self.assertEqual(db.executed, [])

    # ------------------------------------------------------ (3) single query error

    async def test_first_query_error_isolated_second_still_runs(self):
        """1st query error -> {0,42}; 2nd query still runs (main.py:919-921)."""
        db = _FakeDb(guilds_error=True)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 0, "total_users": 42})
        self.assertEqual([sql for sql, _ in db.executed],
                         [GUILDS_SQL, USERS_SQL])

    async def test_second_query_error_isolated_first_value_kept(self):
        """2nd query error -> {7,0}; the 1st query value is kept (main.py:927-929)."""
        db = _FakeDb(users_error=True)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 7, "total_users": 0})
        self.assertEqual([sql for sql, _ in db.executed],
                         [GUILDS_SQL, USERS_SQL])

    # ------------------------------------------------------ (4) both queries error

    async def test_both_queries_error_returns_zeros_without_raising(self):
        """Both error -> {0,0}, the exception does not propagate (200 is pinned)."""
        db = _FakeDb(guilds_error=True, users_error=True)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 0, "total_users": 0})
        self.assertEqual(len(db.executed), 2)

    # ---------------------------------------------------------- (5) fetchone None

    async def test_both_fetchone_none_returns_zeros(self):
        """Both fetchone None -> {0,0} (main.py:918/926 ``if row else 0``)."""
        db = _FakeDb(guilds_row_none=True, users_row_none=True)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 0, "total_users": 0})
        self.assertEqual(len(db.executed), 2)

    async def test_guilds_fetchone_none_users_value_kept(self):
        db = _FakeDb(guilds_row_none=True)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 0, "total_users": 42})

    async def test_users_fetchone_none_guilds_value_kept(self):
        db = _FakeDb(users_row_none=True)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 7, "total_users": 0})


if __name__ == "__main__":
    unittest.main()
