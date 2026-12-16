"""Stats/permission hang tests: GET /api/stats/{guild_id} must always settle.

Regression for the live "Checking your permission..." hang on the Settings
page: the stats/permission chain (verify_guild_access + get_guild_stats) had
no timeout on its DB awaits (pool acquire, cursor executes), so a hung
Oracle connection pinned the request — and the dashboard's permission
loading state — forever.

Pins:
- hanging-DB (fake cursor execute sleeps) + member token -> 200 degraded
  zeroed stats with fail-safe guild_permission='read', within the bound;
- hanging-DB + owner token (verify skips the DB) -> 200 zeroed stats with
  guild_permission='owner', within the bound;
- hanging pool acquire (factory sleeps) -> 200 zeroed stats, within bound;
- auth semantics unchanged under the hang: no token -> 401, outsider guild
  -> 403, and the DB factory is never called in either case;
- non-hanging fake still resolves a member 'write' permission and counts
  (success path unchanged).

Pattern follows tests/test_guild_stats_api.py (patch.object on
get_db_connection + ASGI client + real JWT). The bound is shrunk via
patch.object on STATS_PERMISSION_DB_TIMEOUT_SECONDS so the test does not
wait the production 4s. No live DB is touched.
"""

import asyncio
import os
import sys
import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx
import jwt

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402,F401  (sets the test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
OTHER_GUILD_ID = "111111111111111111"
USER_ID = "111222333444555666"

HANG_SECONDS = 60  # cancelled by the bound; never actually waited out
TEST_TIMEOUT = 0.1
ELAPSED_LIMIT = 5.0  # generous ceiling proving "settles within the bound"

ZERO_BODY = {
    "total_logs": 0,
    "total_warns": 0,
    "total_admin_actions": 0,
    "recent_logs": [],
    "top_channels": [],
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
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[])
    return {"Authorization": f"Bearer {token}"}


def _kind_of(sql) -> str:
    lowered = " ".join(str(sql).lower().split())
    if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
        return "user_perm"
    if "from user_current_roles" in lowered:
        return "roles"
    if "union all" in lowered:
        return "union"
    if "from db_event_logs" in lowered:
        return "event_count"
    if "from admin_events" in lowered:
        return "admin_count"
    if "from warns" in lowered:
        return "warn_count"
    return "unknown"


class _FakeCursor:
    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        if self._db.hang:
            await asyncio.sleep(HANG_SECONDS)
        self._db.executed.append(sql)
        self._kind = _kind_of(sql)

    async def fetchone(self):
        db = self._db
        if self._kind == "user_perm":
            return {"permission_level": db.user_permission} if db.user_permission else None
        return {
            "event_count": {"c": db.event_count},
            "admin_count": {"c": db.admin_count},
            "warn_count": {"c": db.warn_count},
        }.get(self._kind)

    async def fetchall(self):
        return []


class _FakeDb:
    """Supports both await-returned use (stats handler) and async-with
    (verify_guild_access) by returning itself from __aenter__."""

    def __init__(self, *, hang=False, user_permission=None):
        self.conn = object()
        self.hang = hang
        self.user_permission = user_permission
        self.event_count = 10
        self.admin_count = 3
        self.warn_count = 5
        self.executed = []
        self.close_calls = 0

    def cursor(self):
        return _FakeCursor(self)

    async def close(self):
        self.close_calls += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class TestStatsPermissionHang(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _get_timed(self, headers, factory):
        started = time.monotonic()
        with patch.object(api_main, "STATS_PERMISSION_DB_TIMEOUT_SECONDS", TEST_TIMEOUT), \
                patch.object(api_main, "get_db_connection", factory):
            res = await self.client.get(f"/api/stats/{GUILD_ID}", headers=headers)
        return res, time.monotonic() - started

    def _factory(self, db, calls):
        async def _get_db_connection(*a, **kw):
            calls.append(1)
            return db
        return _get_db_connection

    async def test_hanging_db_member_degrades_to_read_within_bound(self):
        """Member path: verify_guild_access hangs first (fail-safe 'read'),
        then the stats queries hang too (zeroed body) — still settles."""
        db = _FakeDb(hang=True)
        calls = []
        res, elapsed = await self._get_timed(_member_headers(), self._factory(db, calls))
        self.assertLess(elapsed, ELAPSED_LIMIT)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "read"})

    async def test_hanging_db_owner_degrades_within_bound(self):
        """Owner path: verify_guild_access skips the DB; the stats queries
        hang and degrade to zeros with guild_permission='owner'."""
        db = _FakeDb(hang=True)
        calls = []
        res, elapsed = await self._get_timed(_owner_headers(), self._factory(db, calls))
        self.assertLess(elapsed, ELAPSED_LIMIT)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "owner"})

    async def test_hanging_pool_acquire_degrades_within_bound(self):
        """get_db_connection itself hangs -> stats treats it as no
        connection and answers zeros instead of hanging."""
        calls = []

        async def _hanging_factory(*a, **kw):
            calls.append(1)
            await asyncio.sleep(HANG_SECONDS)

        res, elapsed = await self._get_timed(_owner_headers(), _hanging_factory)
        self.assertLess(elapsed, ELAPSED_LIMIT)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "owner"})

    async def test_missing_token_401_unchanged_under_hang(self):
        db = _FakeDb(hang=True)
        calls = []
        res, elapsed = await self._get_timed({}, self._factory(db, calls))
        self.assertLess(elapsed, ELAPSED_LIMIT)
        self.assertEqual(res.status_code, 401)
        self.assertEqual(calls, [])  # rejected before any DB work

    async def test_outsider_guild_403_unchanged_under_hang(self):
        token = _make_token(allowed_guilds=[OTHER_GUILD_ID], owned_guilds=[])
        db = _FakeDb(hang=True)
        calls = []
        res, elapsed = await self._get_timed(
            {"Authorization": f"Bearer {token}"}, self._factory(db, calls))
        self.assertLess(elapsed, ELAPSED_LIMIT)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(calls, [])  # allowed_guilds check precedes the DB

    async def test_healthy_db_success_path_unchanged(self):
        """Non-hanging fake: member write resolves and counts are populated."""
        db = _FakeDb(hang=False, user_permission="write")
        calls = []
        res, _elapsed = await self._get_timed(_member_headers(), self._factory(db, calls))
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["guild_permission"], "write")
        self.assertEqual(body["total_logs"], 13)
        self.assertEqual(body["total_warns"], 5)


if __name__ == "__main__":
    unittest.main()
