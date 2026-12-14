"""Guild stats API tests: GET /api/stats/{guild_id} (web/api/main.py:938-1043).

Scope - the ``get_guild_stats`` branches are pinned:
- request without a token -> 401; guild without permission -> 403 (the DB is never
  touched, ``verify_guild_access`` main.py:301-304).
- No connection (``conn`` None or ``conn.conn`` falsy, main.py:947-955)
  -> all counters 0, ``recent_logs=[]``, early return without ever creating a cursor.
- Populated data: 3 count queries in order db_event_logs -> admin_events -> warns;
  ``total_logs = event + admin`` (main.py:961-973), the union query
  parameterized with ``(guild_id, guild_id)``.
- Empty data: count fetchone ``{"c": 0}`` / ``None`` -> 0; union empty.
- ``recent_logs`` processing (main.py:1012-1027): ``raw_ts`` is deleted; if JSON
  ``details`` is a dict, username/avatar_url are filled from details only when
  empty/falsy; ``details_text`` (details["text"]) is always written; invalid
  JSON / non-dict JSON / no details -> the row stays as-is.
- Error branches (main.py:1029-1035): any execute/fetch error does not
  propagate to HTTP (200), the exception text does not leak into the body, ``close()`` is called
  in finally; whichever query failed, fields computed before it keep their value
  (especially, on a 2nd-query error ``total_logs`` is still 0, on a 3rd-query
  error it is kept).
- A ``close()`` error does not affect the populated response (main.py:1032-1035).

Pattern: tests/test_panel_auth_api.py + tests/test_global_stats_failures.py
(``patch.object(api_main, "get_db_connection", ...)`` + ASGI client + real
JWT). Difference: this handler uses the result of ``await get_db_connection()`` directly as conn
(there is NO ``async with``, main.py:946); the real
``AsyncOracleConnection`` both returns itself and is an async context manager,
so the fake ``_FakeDb`` also supports both entry points. The live DB is
never touched.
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

import dbtools  # noqa: E402,F401  (sets the test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
OTHER_GUILD_ID = "111111111111111111"
USER_ID = "111222333444555666"

SECRET = "SECRET_DB_DOWN"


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
    """Owner: verify_guild_access never touches the DB, guild_permission='owner'."""
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[GUILD_ID])
    return {"Authorization": f"Bearer {token}"}


def _member_headers() -> dict:
    """Member: verify_guild_access resolves the permission from the fake DB (user_permission)."""
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[])
    return {"Authorization": f"Bearer {token}"}


def _kind_of(sql) -> str:
    lowered = " ".join(str(sql).lower().split())
    if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
        return "user_perm"  # verify_guild_access's 1st query
    if "from user_current_roles" in lowered:
        return "roles"  # verify_guild_access's 2nd query
    if "union all" in lowered:  # union is checked BEFORE individual table names
        return "union"
    if "from db_event_logs" in lowered:
        return "event_count"  # 1st count (main.py:961)
    if "from admin_events" in lowered:
        return "admin_count"  # 2nd count (main.py:965)
    if "from warns" in lowered:
        return "warn_count"  # 3rd count (main.py:971)
    return "unknown"


class _FakeCursor:
    """Answers the stats handler + verify_guild_access queries based on the SQL."""

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        self._kind = _kind_of(sql)
        if self._kind in self._db.error_kinds:
            raise RuntimeError(f"{SECRET}_{self._kind.upper()}")

    async def fetchone(self):
        db = self._db
        if self._kind == "user_perm":
            if db.user_permission is not None:
                return {"permission_level": db.user_permission}
            return None
        if self._kind in db.fetchone_error_kinds:
            raise RuntimeError(f"{SECRET}_FETCHONE_{self._kind.upper()}")
        if self._kind == "event_count":
            return None if "event_count" in db.count_row_none else {"c": db.event_count}
        if self._kind == "admin_count":
            return None if "admin_count" in db.count_row_none else {"c": db.admin_count}
        if self._kind == "warn_count":
            return None if "warn_count" in db.count_row_none else {"c": db.warn_count}
        return None

    async def fetchall(self):
        db = self._db
        if self._kind == "roles":
            return [{"role_id": r} for r in db.user_roles]
        if self._kind == "union":
            if "union" in db.fetchall_error_kinds:
                raise RuntimeError(f"{SECRET}_FETCHALL_UNION")
            return [dict(r) for r in db.union_rows]
        return []


class _FakeDb:
    """Imitation of the real AsyncOracleConnection: ``await get_db_connection()``
    returns it directly; ``async with await ...`` also yields itself via __aenter__.
    """

    def __init__(self, *, conn=True, event_count=10, admin_count=3, warn_count=5,
                 count_row_none=(), error_kinds=(), fetchone_error_kinds=(),
                 fetchall_error_kinds=(), union_rows=(), user_permission=None,
                 user_roles=(), cursor_raises=False, close_raises=False):
        self.conn = object() if conn else None
        self.event_count = event_count
        self.admin_count = admin_count
        self.warn_count = warn_count
        self.count_row_none = frozenset(count_row_none)
        self.error_kinds = frozenset(error_kinds)
        self.fetchone_error_kinds = frozenset(fetchone_error_kinds)
        self.fetchall_error_kinds = frozenset(fetchall_error_kinds)
        self.union_rows = tuple(union_rows)
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.cursor_raises = cursor_raises
        self.close_raises = close_raises
        self.executed = []
        self.cursor_calls = 0
        self.close_calls = 0

    def cursor(self):
        self.cursor_calls += 1
        if self.cursor_raises:
            raise RuntimeError(f"{SECRET}_CURSOR")
        return _FakeCursor(self)

    async def close(self):
        self.close_calls += 1
        if self.close_raises:
            raise RuntimeError(f"{SECRET}_CLOSE")

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


def _fake_connection_factory(db, calls):
    """Factory returning db itself for ``await get_db_connection()``."""
    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return db
    return _get_db_connection


def _union_row(**overrides):
    row = {
        "id": 1,
        "source": "general",
        "event_type": "message_delete",
        "user_id": USER_ID,
        "details": None,
        "timestamp": "2026-12-11 20:00:00Z",
        "raw_ts": "2026-12-11T20:00:00",
        "username": "cached_user",
        "avatar_url": "https://cdn.example/avatar.png",
    }
    row.update(overrides)
    return row


ZERO_BODY = {
    "total_logs": 0,
    "total_warns": 0,
    "total_admin_actions": 0,
    "recent_logs": [],
    "top_channels": [],
}


class TestGuildStatsAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # If the rate-limit counter carries across tests, a surprise 429 appears.
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _get(self, db, headers):
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get(f"/api/stats/{GUILD_ID}", headers=headers)
        return res, calls

    def _kinds(self, db):
        return [_kind_of(sql) for sql, _ in db.executed]

    # ------------------------------------------------------------------ auth

    async def test_missing_token_returns_401_without_db(self):
        db = _FakeDb()
        res, calls = await self._get(db, headers={})
        self.assertEqual(res.status_code, 401)
        self.assertEqual(calls, [])  # verify_token rejects before the DB

    async def test_forbidden_guild_returns_403_without_db(self):
        token = _make_token(allowed_guilds=[OTHER_GUILD_ID], owned_guilds=[])
        db = _FakeDb()
        res, calls = await self._get(
            db, headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(res.status_code, 403)
        # the allowed_guilds check (main.py:302) comes before the DB query.
        self.assertEqual(calls, [])

    # ------------------------------------------------------------- no-conn

    async def test_no_conn_wrapper_returns_zeros_without_cursor(self):
        """conn.conn falsy (main.py:947) -> zeros; no cursor is opened, close is not called."""
        db = _FakeDb(conn=False)
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "owner"})
        self.assertEqual(db.cursor_calls, 0)
        # The early return is before try/finally: close() has not been called yet.
        self.assertEqual(db.close_calls, 0)

    async def test_none_connection_returns_zeros(self):
        """Returning None directly from get_db_connection is the same early return."""
        res, _ = await self._get(None, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "owner"})

    async def test_member_no_conn_dependency_fallback_read(self):
        """Member + connectionless DB: verify_guild_access falls back to 'read' (main.py:348-349),
        and the handler also returns zeros with guild_permission='read' echoed."""
        db = _FakeDb(conn=False)
        res, _ = await self._get(db, headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "read"})
        self.assertEqual(db.cursor_calls, 0)

    # ---------------------------------------------------------- populated / empty

    async def test_populated_counts_and_query_order(self):
        db = _FakeDb(event_count=10, admin_count=3, warn_count=5)
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["total_logs"], 13)  # event + admin (main.py:969)
        self.assertEqual(body["total_admin_actions"], 3)
        self.assertEqual(body["total_warns"], 5)
        self.assertEqual(body["recent_logs"], [])
        self.assertEqual(body["guild_permission"], "owner")
        self.assertEqual(body["top_channels"], [])
        # Query order and parameters are pinned (owner: no dependency DB).
        # The G17 top-channels query is kind "unknown" to the fake between
        # the warns count and the union.
        self.assertEqual(self._kinds(db),
                         ["event_count", "admin_count", "warn_count", "unknown", "union"])
        for _, params in db.executed[:3]:
            self.assertEqual(params, (GUILD_ID,))
        self.assertEqual(db.executed[3][1], (GUILD_ID,))
        self.assertIn("channel_message_stats", db.executed[3][0])
        union_sql, union_params = db.executed[4]
        self.assertEqual(union_params, (GUILD_ID, GUILD_ID))
        self.assertIn("FETCH FIRST 6 ROWS ONLY", union_sql)
        self.assertEqual(db.close_calls, 1)  # finally (main.py:1032-1033)

    async def test_empty_db_all_zero(self):
        db = _FakeDb(event_count=0, admin_count=0, warn_count=0)
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "owner"})

    async def test_fetchone_none_counts_as_zero_per_query(self):
        """A count whose fetchone is None counts as 0; the others are unaffected (main.py:963,967,973)."""
        db = _FakeDb(count_row_none={"event_count", "warn_count"})
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["total_admin_actions"], 3)
        self.assertEqual(body["total_logs"], 3)  # 0 (event None) + 3
        self.assertEqual(body["total_warns"], 0)

    async def test_member_read_permission_echoed(self):
        db = _FakeDb(user_permission="read")
        res, _ = await self._get(db, headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["guild_permission"], "read")
        self.assertEqual(body["total_logs"], 13)

    async def test_member_write_permission_still_allowed_and_echoed(self):
        """GET stats is at read level; a member with write also passes and gets a 'write' echo
        (verify_write_access is not tied to this endpoint)."""
        db = _FakeDb(user_permission="write")
        res, _ = await self._get(db, headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["guild_permission"], "write")

    # --------------------------------------------------------- recent_logs

    async def test_recent_log_details_fill_missing_username_avatar_and_text(self):
        """raw_ts is deleted; username/avatar from details fill the empty fields,
        text -> details_text is written (main.py:1014,1019-1024)."""
        details = json.dumps({
            "username": "detail_user",
            "avatar_url": "https://cdn.example/detail.png",
            "text": "kanal silindi",
        })
        row = _union_row(id=7, details=details, username=None, avatar_url=None)
        db = _FakeDb(union_rows=[row])
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        [entry] = res.json()["recent_logs"]
        self.assertNotIn("raw_ts", entry)
        self.assertEqual(entry["username"], "detail_user")
        self.assertEqual(entry["avatar_url"], "https://cdn.example/detail.png")
        self.assertEqual(entry["details_text"], "kanal silindi")
        self.assertEqual(entry["details"], details)  # raw details preserved
        self.assertEqual(entry["event_type"], "message_delete")

    async def test_recent_log_existing_username_avatar_preserved(self):
        """If the cached username/avatar is not falsy, details is not consulted;
        details_text is still written from text (main.py:1019-1024)."""
        details = json.dumps({
            "username": "detail_user",
            "avatar_url": "https://cdn.example/detail.png",
            "text": "uyari verildi",
        })
        row = _union_row(details=details)  # username/avatar arrive populated
        db = _FakeDb(union_rows=[row])
        res, _ = await self._get(db, headers=_owner_headers())
        [entry] = res.json()["recent_logs"]
        self.assertEqual(entry["username"], "cached_user")
        self.assertEqual(entry["avatar_url"], "https://cdn.example/avatar.png")
        self.assertEqual(entry["details_text"], "uyari verildi")

    async def test_recent_log_unparseable_or_non_dict_details_left_unchanged(self):
        """Invalid JSON, non-dict JSON, details None and a dict without text:
        no field is added; raw_ts is still deleted (main.py:1016-1026)."""
        rows = [
            _union_row(id=1, details="{bozuk json"),
            _union_row(id=2, details=json.dumps(["liste", 1])),
            _union_row(id=3, details=None),
            _union_row(id=4, details=json.dumps({"username": "sadece_user"})),
            _union_row(id=5, details=""),  # falsy: json.loads is never called
        ]
        db = _FakeDb(union_rows=rows)
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        entries = res.json()["recent_logs"]
        self.assertEqual([e["id"] for e in entries], [1, 2, 3, 4, 5])
        for entry in entries:
            with self.subTest(id=entry["id"]):
                self.assertNotIn("raw_ts", entry)
                self.assertEqual(entry["username"], "cached_user")
                self.assertNotIn("details_text", entry)
        # a dict without text still fills an empty username (main.py:1019).
        self.assertEqual(entries[3]["username"], "cached_user")

    async def test_recent_log_text_only_details_adds_details_text(self):
        """If details has only a text field, details_text is added,
        username/avatar are untouched."""
        row = _union_row(details=json.dumps({"text": "rol verildi"}),
                         username="", avatar_url="")
        db = _FakeDb(union_rows=[row])
        res, _ = await self._get(db, headers=_owner_headers())
        [entry] = res.json()["recent_logs"]
        self.assertEqual(entry["details_text"], "rol verildi")
        self.assertEqual(entry["username"], "")
        self.assertEqual(entry["avatar_url"], "")

    # ------------------------------------------------------------ error branches

    async def _assert_error_case(self, db, expected):
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)  # the error does not propagate to HTTP
        self.assertNotIn(SECRET, res.text)  # the exception text does not leak into the body
        body = res.json()
        for key, value in expected.items():
            with self.subTest(field=key):
                self.assertEqual(body[key], value)
        return body

    async def test_first_count_error_returns_all_zero_and_closes(self):
        db = _FakeDb(error_kinds={"event_count"})
        await self._assert_error_case(
            db, {"total_logs": 0, "total_admin_actions": 0,
                 "total_warns": 0, "recent_logs": []})
        self.assertEqual(self._kinds(db), ["event_count"])  # no continuation query
        self.assertEqual(db.close_calls, 1)  # finally (main.py:1031-1033)

    async def test_second_count_error_total_logs_stays_zero(self):
        """2nd query error: total_logs stays 0 because it has not been computed yet
        (the main.py:969 assignment happens after the 2nd query); the warns query does not run."""
        db = _FakeDb(error_kinds={"admin_count"})
        await self._assert_error_case(
            db, {"total_logs": 0, "total_admin_actions": 0,
                 "total_warns": 0, "recent_logs": []})
        self.assertEqual(self._kinds(db), ["event_count", "admin_count"])

    async def test_third_count_error_keeps_total_logs(self):
        """3rd query (warns) error: the previously computed total_logs is kept,
        the union query does not run."""
        db = _FakeDb(error_kinds={"warn_count"})
        await self._assert_error_case(
            db, {"total_logs": 13, "total_admin_actions": 3,
                 "total_warns": 0, "recent_logs": []})
        self.assertEqual(self._kinds(db),
                         ["event_count", "admin_count", "warn_count"])
        self.assertEqual(db.close_calls, 1)

    async def test_union_execute_error_keeps_counts(self):
        db = _FakeDb(error_kinds={"union"})
        await self._assert_error_case(
            db, {"total_logs": 13, "total_admin_actions": 3,
                 "total_warns": 5, "recent_logs": []})

    async def test_union_fetchall_error_keeps_counts(self):
        db = _FakeDb(fetchall_error_kinds={"union"}, union_rows=[_union_row()])
        await self._assert_error_case(
            db, {"total_logs": 13, "total_admin_actions": 3,
                 "total_warns": 5, "recent_logs": []})

    async def test_fetchone_error_returns_zero_counts(self):
        db = _FakeDb(fetchone_error_kinds={"admin_count"})
        await self._assert_error_case(
            db, {"total_logs": 0, "total_admin_actions": 0,
                 "total_warns": 0, "recent_logs": []})

    async def test_cursor_error_returns_zeros_and_closes(self):
        db = _FakeDb(cursor_raises=True)
        await self._assert_error_case(db, ZERO_BODY)
        self.assertEqual(db.close_calls, 1)

    async def test_close_error_does_not_affect_populated_response(self):
        """A close() error in finally is swallowed (main.py:1032-1035); the full response is returned."""
        db = _FakeDb(close_raises=True, union_rows=[_union_row(id=9)])
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertNotIn(SECRET, res.text)
        body = res.json()
        self.assertEqual(body["total_logs"], 13)
        self.assertEqual(body["total_warns"], 5)
        self.assertEqual([e["id"] for e in body["recent_logs"]], [9])
        self.assertEqual(db.close_calls, 1)


if __name__ == "__main__":
    unittest.main()
