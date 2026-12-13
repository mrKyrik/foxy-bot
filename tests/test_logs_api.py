"""Behavioral tests for GET /api/logs/{guild_id} (web/api/main.py:1064).

Pinned behaviors:
- no connection -> empty list (main.py:1096-1097)
- date filter only when start_time and end_time are both given (main.py:1077-1089)
- limit clamp: dated max 10000 / undated max 5000, <=0 fallback (main.py:1091-1093)
- details JSON -> text / role_id / role_name expansion (main.py:1139-1146)
- channel snapshot: channel_name from details, channel_cache_missing -> channel_deleted=1,
  per record channel_cache_missing popped + channel_deleted as int (main.py:1149-1158)
- legacy query fallback when the deleted_at column is missing (main.py:1127-1133, 1191-1197)
- admin merge: "Target: {target} | Reason: {reason}" + target_name popped (main.py:1201-1205)
- timestamp DESC sort + logs[:limit] truncation (main.py:1210-1211)

Pattern: tests/test_panel_auth_api.py (_FakeDbCtx + patch.object get_db_connection)
and ASGI + real JWT (the owner token does not touch the DB in verify_guild_access, main.py:309-310).
The live DB is never touched.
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

import dbtools  # noqa: E402  (sets up the test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
USER_ID = "111222333444555666"

START_MS = 1704067200000  # 2024-01-01 00:00:00 UTC
END_MS = 1704153600000    # 2024-01-02 00:00:00 UTC
START_STR = "2024-01-01 00:00:00"
END_STR = "2024-01-02 00:00:00"


def _owner_headers() -> dict:
    payload = {
        "type": "access",
        "user_id": USER_ID,
        "allowed_guilds": [GUILD_ID],
        "owned_guilds": [GUILD_ID],
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return {"Authorization": f"Bearer {token}"}


def _general_row(**over):
    row = {
        "id": "log-1",
        "source": "general",
        "event_type": "message_delete",
        "user_id": USER_ID,
        "details": json.dumps({"text": "mesaj silindi"}),
        "timestamp": "2024-01-01T10:00:00Z",
        "channel_id": "chan-1",
        "username": "ali",
        "avatar_url": None,
        "channel_name": "genel",
        "channel_cache_missing": 0,
        "channel_deleted": 0,
        "role_name": None,
    }
    row.update(over)
    return row


def _admin_row(**over):
    row = {
        "id": "adm-1",
        "source": "admin",
        "event_type": "ban",
        "user_id": "admin-1",
        "admin_id": "admin-1",
        "details": "spam sebebiyle",
        "timestamp": "2024-01-01T11:00:00Z",
        "channel_id": "target-1",
        "username": "mod",
        "avatar_url": None,
        "target_name": "Ahmet",
        "channel_name": None,
        "channel_deleted": 0,
        "role_name": None,
    }
    row.update(over)
    return row


class _FakeCursor:
    """Answers db_event_logs / admin_events queries based on the SQL."""

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = " ".join(str(sql).lower().split())
        if "from db_event_logs" in lowered:
            self._kind = "general"
            # Legacy fallback: the first query with deleted_at raises an error,
            # the second query containing "0 as channel_deleted" succeeds.
            if self._db.fail_general_deleted_at and "deleted_at" in lowered:
                raise RuntimeError("ORA-00904: C.DELETED_AT gecersiz")
        elif "from admin_events" in lowered:
            self._kind = "admin"
            if self._db.fail_admin_deleted_at and "deleted_at" in lowered:
                raise RuntimeError("ORA-00904: T_C.DELETED_AT gecersiz")
        else:
            self._kind = "other"

    async def fetchall(self):
        if self._kind == "general":
            return list(self._db.general_rows)
        if self._kind == "admin":
            return list(self._db.admin_rows)
        return []


class _FakeDb:
    def __init__(self, *, conn=True, general_rows=(), admin_rows=(),
                 fail_general_deleted_at=False, fail_admin_deleted_at=False):
        self.conn = object() if conn else None
        self.general_rows = tuple(general_rows)
        self.admin_rows = tuple(admin_rows)
        self.fail_general_deleted_at = fail_general_deleted_at
        self.fail_admin_deleted_at = fail_admin_deleted_at
        self.executed = []

    def cursor(self):
        return _FakeCursor(self)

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


class TestLogsAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _get(self, db, params=None):
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get(
                f"/api/logs/{GUILD_ID}", headers=_owner_headers(),
                params=params or {})
        return res, calls

    def _handler_queries(self, db, marker):
        return [(sql, params) for sql, params in db.executed
                if marker in " ".join(str(sql).lower().split())]

    # ---------------------------------------------------------- conn-none

    async def test_no_connection_returns_empty_logs(self):
        db = _FakeDb(conn=False)
        res, calls = await self._get(db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "logs": []})
        # The owner token does not touch the DB; the handler makes one connection call and runs no query.
        self.assertEqual(len(calls), 1)
        self.assertEqual(db.executed, [])

    # ---------------------------------------------------------- date filter

    async def test_both_times_add_date_filter_and_params(self):
        db = _FakeDb()
        res, _ = await self._get(
            db, {"start_time": START_MS, "end_time": END_MS})
        self.assertEqual(res.status_code, 200)
        for marker in ("from db_event_logs", "from admin_events"):
            queries = self._handler_queries(db, marker)
            self.assertEqual(len(queries), 1, marker)
            sql, params = queries[0]
            self.assertIn("TO_TIMESTAMP(:2", sql)
            self.assertIn("TO_TIMESTAMP(:3", sql)
            self.assertEqual(params, (GUILD_ID, START_STR, END_STR))

    async def test_only_start_time_applies_no_date_filter(self):
        db = _FakeDb()
        res, _ = await self._get(db, {"start_time": START_MS})
        self.assertEqual(res.status_code, 200)
        for marker in ("from db_event_logs", "from admin_events"):
            sql, params = self._handler_queries(db, marker)[0]
            self.assertNotIn("TO_TIMESTAMP", sql)
            self.assertEqual(params, (GUILD_ID,))

    # ---------------------------------------------------------- limit clamp

    async def _assert_fetch_limit(self, params, expected):
        db = _FakeDb()
        res, _ = await self._get(db, params)
        self.assertEqual(res.status_code, 200)
        for marker in ("from db_event_logs", "from admin_events"):
            sql, _params = self._handler_queries(db, marker)[0]
            self.assertIn(f"FETCH FIRST {expected} ROWS ONLY", sql,
                          f"{marker}: {params}")

    async def test_limit_clamp_no_dates(self):
        dated = {"start_time": START_MS, "end_time": END_MS}
        cases = [
            ({}, 2000),
            ({"limit": 99999}, 5000),
            ({"limit": 0}, 2000),
            ({"limit": -5}, 2000),
            ({"limit": 7}, 7),
            ({**dated, "limit": 99999}, 10000),
            ({**dated, "limit": 0}, 5000),
            ({**dated, "limit": -5}, 5000),
            ({**dated}, 2000),
        ]
        for params, expected in cases:
            with self.subTest(params=params):
                await self._assert_fetch_limit(params, expected)

    # ---------------------------------------------------------- details JSON

    async def test_details_json_expands_text_role_id_role_name(self):
        details = {"text": "rol verildi", "role_id": "role-9",
                   "role_name": "Mod", "ekstra": 1}
        row = _general_row(details=json.dumps(details), role_name="SQL-ROLE")
        db = _FakeDb(general_rows=(row,))
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        (log,) = res.json()["logs"]
        self.assertEqual(log["details"], "rol verildi")
        self.assertEqual(log["details_obj"], details)
        self.assertEqual(log["role_id"], "role-9")
        # role_name in details_obj overrides the one coming from the SQL JOIN.
        self.assertEqual(log["role_name"], "Mod")
        self.assertEqual(log["source"], "general")

    async def test_invalid_json_details_kept_with_none_obj(self):
        row = _general_row(details="duz-metin-json-degil")
        db = _FakeDb(general_rows=(row,))
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        (log,) = res.json()["logs"]
        self.assertEqual(log["details"], "duz-metin-json-degil")
        self.assertIsNone(log["details_obj"])

    async def test_non_dict_json_details_obj_none(self):
        row = _general_row(details=json.dumps("selam"), channel_name=None)
        db = _FakeDb(general_rows=(row,))
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        (log,) = res.json()["logs"]
        # Non-dict JSON: the "text" substring check fails, .get raises AttributeError
        # and falls into except: details stays the raw JSON string, obj becomes None.
        self.assertEqual(log["details"], json.dumps("selam"))
        self.assertIsNone(log["details_obj"])

    # ---------------------------------------------------------- channel snapshot

    async def test_snapshot_channel_name_marks_deleted_when_cache_missing(self):
        details = {"text": "x", "channel_name": "eski-kanal"}
        row = _general_row(details=json.dumps(details), channel_name=None,
                           channel_id="chan-9", channel_cache_missing=1,
                           channel_deleted=0)
        db = _FakeDb(general_rows=(row,))
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        (log,) = res.json()["logs"]
        self.assertEqual(log["channel_name"], "eski-kanal")
        self.assertEqual(log["channel_deleted"], 1)
        self.assertNotIn("channel_cache_missing", log)

    async def test_cached_channel_name_wins_over_snapshot(self):
        details = {"text": "x", "channel_name": "eski-kanal"}
        row = _general_row(details=json.dumps(details), channel_name="genel",
                           channel_cache_missing=0, channel_deleted=0)
        db = _FakeDb(general_rows=(row,))
        res, _ = await self._get(db)
        (log,) = res.json()["logs"]
        self.assertEqual(log["channel_name"], "genel")
        self.assertEqual(log["channel_deleted"], 0)

    async def test_snapshot_without_cache_missing_not_marked_deleted(self):
        """Cache row exists but its name is empty: the name is filled from the snapshot, deleted is not forced."""
        details = {"text": "x", "channel_name": "eski-kanal"}
        row = _general_row(details=json.dumps(details), channel_name=None,
                           channel_cache_missing=0, channel_deleted=0)
        db = _FakeDb(general_rows=(row,))
        res, _ = await self._get(db)
        (log,) = res.json()["logs"]
        self.assertEqual(log["channel_name"], "eski-kanal")
        self.assertEqual(log["channel_deleted"], 0)

    async def test_channel_deleted_coerced_to_int(self):
        rows = (
            _general_row(id="g1", channel_deleted=None),
            _general_row(id="g2", channel_deleted="1",
                         timestamp="2024-01-01T09:00:00Z"),
        )
        db = _FakeDb(general_rows=rows)
        res, _ = await self._get(db)
        logs = res.json()["logs"]
        by_id = {log["id"]: log for log in logs}
        self.assertEqual(by_id["g1"]["channel_deleted"], 0)
        self.assertIsInstance(by_id["g1"]["channel_deleted"], int)
        self.assertEqual(by_id["g2"]["channel_deleted"], 1)

    # ---------------------------------------------------------- legacy fallback

    async def test_general_deleted_at_legacy_fallback(self):
        db = _FakeDb(general_rows=(_general_row(),),
                     fail_general_deleted_at=True)
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        queries = self._handler_queries(db, "from db_event_logs")
        self.assertEqual(len(queries), 2)
        self.assertIn("deleted_at", queries[0][0])
        self.assertIn("0 as channel_deleted", queries[1][0])
        self.assertNotIn("deleted_at", queries[1][0])
        self.assertEqual(queries[0][1], queries[1][1])
        (log,) = res.json()["logs"]
        self.assertEqual(log["channel_deleted"], 0)

    async def test_admin_deleted_at_legacy_fallback(self):
        db = _FakeDb(admin_rows=(_admin_row(),),
                     fail_admin_deleted_at=True)
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        queries = self._handler_queries(db, "from admin_events")
        self.assertEqual(len(queries), 2)
        self.assertIn("deleted_at", queries[0][0])
        self.assertIn("0 as channel_deleted", queries[1][0])
        self.assertNotIn("deleted_at", queries[1][0])
        (log,) = res.json()["logs"]
        self.assertEqual(log["source"], "admin")
        self.assertEqual(log["channel_deleted"], 0)

    # ---------------------------------------------------------- admin merge

    async def test_admin_merge_format_and_target_name_popped(self):
        db = _FakeDb(admin_rows=(_admin_row(),))
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        (log,) = res.json()["logs"]
        self.assertEqual(log["details"],
                         "Target: Ahmet | Reason: spam sebebiyle")
        self.assertNotIn("target_name", log)
        self.assertIsNone(log["details_obj"])
        self.assertEqual(log["source"], "admin")
        self.assertEqual(log["event_type"], "ban")
        self.assertEqual(log["admin_id"], "admin-1")
        self.assertIsInstance(log["channel_deleted"], int)

    # ---------------------------------------------------------- sort + truncate

    async def test_merged_logs_sorted_desc_and_truncated_to_limit(self):
        general = (
            _general_row(id="g-old", timestamp="2024-01-01T10:00:00Z"),
            _general_row(id="g-new", timestamp="2024-01-03T10:00:00Z"),
        )
        admin = (
            _admin_row(id="a-mid", timestamp="2024-01-02T10:00:00Z"),
            _admin_row(id="a-newest", timestamp="2024-01-04T10:00:00Z"),
        )
        db = _FakeDb(general_rows=general, admin_rows=admin)
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        ids = [log["id"] for log in res.json()["logs"]]
        self.assertEqual(ids, ["a-newest", "g-new", "a-mid", "g-old"])

        # Truncation happens in Python: even if the fake does not apply FETCH FIRST, limit=2 yields the two newest.
        db2 = _FakeDb(general_rows=general, admin_rows=admin)
        res2, _ = await self._get(db2, {"limit": 2})
        self.assertEqual(res2.status_code, 200)
        self.assertEqual([log["id"] for log in res2.json()["logs"]],
                         ["a-newest", "g-new"])


if __name__ == "__main__":
    unittest.main()
