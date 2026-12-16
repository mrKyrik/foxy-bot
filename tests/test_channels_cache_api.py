"""GET /api/channels/{guild_id} (get_channels) cache tests.

Scope (web/api/main.py:1219-1247):
- happy path: rows are returned as-is (:1242-1247); the query is the primary
  SQL with deleted_at, a single connection, close in finally.
- if the deleted_at column is missing, fallback retry (:1236-1241): the
  primary execute raises an error, the unfiltered legacy SQL runs and
  returns the rows.
- if there is no connection, an empty list (:1226-1228): if
  get_db_connection returns None (or the real AsyncOracleConnection(None,
  None) driver - the connectionless path in production) there is no
  error/500, {"guild_id": ..., "channels": []}.
- if a DB error is swallowed, an empty list (:1243-1244): if the fallback
  also blows up / fetchall blows up / cursor() blows up, the outer except
  swallows it, close still runs.

Pattern: tests/test_panel_auth_api.py + tests/test_api_endpoints.py
(owner JWT via ASGI) + fake cursor/fetchall. Difference: the handler does
NOT use ``async with`` and does not check .conn; so the factory returns
the connection DIRECTLY (the _FakeDbCtx in panel-auth would break here).
The live DB is not touched.

The owner token short-circuits without the DB in verify_guild_access
(main.py:309-310), so in the verified HTTP test get_db_connection is
consumed only by the handler: calls == [1]. The member-token variant is
pinned separately too (calls == 2).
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

import dbtools  # noqa: E402  (sets the test JWT_SECRET default before the web.api.main import)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
USER_ID = "111222333444555666"

PRIMARY_SQL = (
    "SELECT channel_id, channel_name, channel_type FROM channel_cache "
    "WHERE guild_id = ? AND deleted_at IS NULL ORDER BY channel_name ASC"
)
LEGACY_SQL = (
    "SELECT channel_id, channel_name FROM channel_cache "
    "WHERE guild_id = ? ORDER BY channel_name ASC"
)

ROWS = (
    {"channel_id": "555000111222333444", "channel_name": "duyurular"},
    {"channel_id": "555000111222333555", "channel_name": "genel"},
)

# Handler normalizes rows: channel_type is always present (None for legacy).
ROWS_TYPED = [{**r, "channel_type": None} for r in ROWS]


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


class _FakeCursor:
    """Answers channel_cache queries based on the SQL; error modes live in the DB."""

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = " ".join(str(sql).lower().split())
        if "from channel_cache" not in lowered:
            self._kind = "other"  # verify_guild_access (member token) queries
            return
        self._kind = "channels"
        if "deleted_at is null" in lowered:
            self._db.primary_calls += 1
            if self._db.fail_primary:
                raise RuntimeError("ORA-00904: DELETED_AT invalid identifier")
        else:
            self._db.legacy_calls += 1
            if self._db.fail_legacy:
                raise RuntimeError("SECRET_DB_DOWN")

    async def fetchone(self):
        return None  # used by verify_guild_access for the member token

    async def fetchall(self):
        self._db.fetchall_calls += 1
        if self._db.fail_fetchall:
            raise RuntimeError("SECRET_FETCHALL_DOWN")
        if self._kind == "channels":
            return list(self._db.rows)
        return []


class _FakeDb:
    """The shape the handler asks for: synchronous cursor(), asynchronous close().

    __aenter__/__aexit__ + a populated .conn are only for the member-token
    variant (verify_guild_access uses ``async with await get_db_connection()``
    and checks conn.conn). Neither is consumed on the owner path.
    """

    def __init__(self, *, rows=(), fail_primary=False, fail_legacy=False,
                 fail_fetchall=False, fail_cursor=False):
        self.conn = object()
        self.rows = tuple(rows)
        self.fail_primary = fail_primary
        self.fail_legacy = fail_legacy
        self.fail_fetchall = fail_fetchall
        self.fail_cursor = fail_cursor
        self.executed = []
        self.primary_calls = 0
        self.legacy_calls = 0
        self.fetchall_calls = 0
        self.cursor_calls = 0
        self.close_calls = 0

    def cursor(self):
        self.cursor_calls += 1
        if self.fail_cursor:
            raise RuntimeError("SECRET_CURSOR_DOWN")
        return _FakeCursor(self)

    async def close(self):
        self.close_calls += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False


def _fake_connection_factory(value, calls):
    """``await get_db_connection()`` -> returns value directly (NOT a CM)."""

    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return value

    return _get_db_connection


class TestGetChannelsAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # If the rate-limit counter carries over between tests, a 429 surprise pops up.
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _get(self, value, headers=None):
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(value, calls)):
            res = await self.client.get(
                f"/api/channels/{GUILD_ID}",
                headers=headers if headers is not None else _owner_headers())
        return res, calls

    # --- happy path ---

    async def test_happy_path_returns_rows_with_primary_sql(self):
        db = _FakeDb(rows=ROWS)
        res, calls = await self._get(db)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(),
                         {"guild_id": GUILD_ID, "channels": list(ROWS_TYPED), "text_capable_channels": list(ROWS_TYPED)})
        self.assertEqual(db.executed, [(PRIMARY_SQL, (GUILD_ID,))])
        self.assertEqual(db.primary_calls, 1)
        self.assertEqual(db.legacy_calls, 0)
        self.assertEqual(db.fetchall_calls, 1)
        self.assertEqual(db.close_calls, 1)
        self.assertEqual(calls, [1])  # owner: verify does not go to the DB

    async def test_happy_path_empty_result(self):
        db = _FakeDb(rows=())
        res, calls = await self._get(db)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "channels": [], "text_capable_channels": []})
        self.assertEqual(db.executed, [(PRIMARY_SQL, (GUILD_ID,))])
        self.assertEqual(db.close_calls, 1)
        self.assertEqual(calls, [1])

    async def test_member_token_also_returns_rows(self):
        # Member token: verify_guild_access goes to the DB first (2nd
        # consumption), the handler query comes later in executed.
        db = _FakeDb(rows=ROWS)
        res, calls = await self._get(db, headers=_member_headers())

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(),
                         {"guild_id": GUILD_ID, "channels": list(ROWS_TYPED), "text_capable_channels": list(ROWS_TYPED)})
        self.assertIn((PRIMARY_SQL, (GUILD_ID,)), db.executed)
        self.assertEqual(db.primary_calls, 1)
        self.assertEqual(db.close_calls, 1)
        self.assertEqual(len(calls), 2)

    # --- deleted_at fallback retry ---

    async def test_fallback_when_deleted_at_column_missing(self):
        db = _FakeDb(rows=ROWS, fail_primary=True)
        res, calls = await self._get(db)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(),
                         {"guild_id": GUILD_ID, "channels": list(ROWS_TYPED), "text_capable_channels": list(ROWS_TYPED)})
        self.assertEqual(db.executed,
                         [(PRIMARY_SQL, (GUILD_ID,)),
                          (LEGACY_SQL, (GUILD_ID,))])
        self.assertEqual(db.primary_calls, 1)
        self.assertEqual(db.legacy_calls, 1)
        self.assertEqual(db.fetchall_calls, 1)
        self.assertEqual(db.close_calls, 1)
        self.assertEqual(calls, [1])

    async def test_fallback_failure_returns_empty_list(self):
        # If both primary and legacy blow up: the outer except swallows it, returns [] (no 500).
        db = _FakeDb(rows=ROWS, fail_primary=True, fail_legacy=True)
        res, _calls = await self._get(db)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "channels": [], "text_capable_channels": []})
        self.assertEqual(db.executed,
                         [(PRIMARY_SQL, (GUILD_ID,)),
                          (LEGACY_SQL, (GUILD_ID,))])
        self.assertEqual(db.fetchall_calls, 0)
        self.assertEqual(db.close_calls, 1)

    # --- empty list when there is no connection ---

    async def test_no_connection_returns_empty_list(self):
        res, calls = await self._get(None)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "channels": [], "text_capable_channels": []})
        self.assertEqual(calls, [1])

    async def test_real_dead_wrapper_returns_empty_list(self):
        # Production path: on error get_db_connection does NOT return None,
        # it returns AsyncOracleConnection(None, None) (truthy); cursor()
        # returns None, execute raises AttributeError -> fallback -> outer
        # except -> [].
        dead = api_main.AsyncOracleConnection(None, None)
        res, calls = await self._get(dead)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "channels": [], "text_capable_channels": []})
        self.assertEqual(calls, [1])

    # --- empty list if a DB error is swallowed ---

    async def test_fetchall_failure_returns_empty_list(self):
        db = _FakeDb(rows=ROWS, fail_fetchall=True)
        res, _calls = await self._get(db)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "channels": [], "text_capable_channels": []})
        self.assertEqual(db.executed, [(PRIMARY_SQL, (GUILD_ID,))])
        self.assertEqual(db.fetchall_calls, 1)
        self.assertEqual(db.close_calls, 1)

    async def test_cursor_failure_returns_empty_list(self):
        db = _FakeDb(rows=ROWS, fail_cursor=True)
        res, _calls = await self._get(db)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "channels": [], "text_capable_channels": []})
        self.assertEqual(db.executed, [])
        self.assertEqual(db.cursor_calls, 1)
        self.assertEqual(db.close_calls, 1)

    # --- text-capable picker filter (P24 F4) ---

    async def test_text_capable_channels_exclude_voice_and_category(self):
        rows = (
            {"channel_id": "1", "channel_name": "genel", "channel_type": 0},
            {"channel_id": "2", "channel_name": "ses", "channel_type": 2},
            {"channel_id": "3", "channel_name": "kategori", "channel_type": 4},
            {"channel_id": "4", "channel_name": "duyuru", "channel_type": 5},
            {"channel_id": "5", "channel_name": "forum", "channel_type": 15},
            {"channel_id": "6", "channel_name": "eski", "channel_type": None},
        )
        db = _FakeDb(rows=rows)
        res, _calls = await self._get(db)
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertEqual([c["channel_id"] for c in payload["channels"]],
                         ["1", "2", "3", "4", "5", "6"])  # all pickers keep the full list
        self.assertEqual([c["channel_id"] for c in payload["text_capable_channels"]],
                         ["1", "4", "6"])  # text, announcement, legacy-unknown

    def test_filter_text_capable_channels_helper(self):
        rows = [
            {"channel_id": "1", "channel_name": "t", "channel_type": 0},
            {"channel_id": "2", "channel_name": "v", "channel_type": 2},
            {"channel_id": "3", "channel_name": "c", "channel_type": 4},
            {"channel_id": "4", "channel_name": "u"},
        ]
        out = api_main.filter_text_capable_channels(rows)
        self.assertEqual([r["channel_id"] for r in out], ["1", "4"])
        self.assertTrue(api_main.is_text_capable_channel_type(5))
        self.assertFalse(api_main.is_text_capable_channel_type(2))
        self.assertFalse(api_main.is_text_capable_channel_type(4))
        self.assertTrue(api_main.is_text_capable_channel_type(None))

    # --- auth (before the handler; the DB is not consumed) ---

    async def test_no_token_is_401_and_db_not_used(self):
        db = _FakeDb(rows=ROWS)
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get(f"/api/channels/{GUILD_ID}")

        self.assertEqual(res.status_code, 401)
        self.assertEqual(db.executed, [])
        self.assertEqual(calls, [])

    async def test_other_guild_token_is_403_and_db_not_used(self):
        db = _FakeDb(rows=ROWS)
        calls = []
        headers = {"Authorization": "Bearer " + _make_token(
            allowed_guilds=["000111222333444555"],
            owned_guilds=["000111222333444555"])}
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get(
                f"/api/channels/{GUILD_ID}", headers=headers)

        self.assertEqual(res.status_code, 403)
        self.assertEqual(db.executed, [])
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
