"""GET /api/logs/{guild_id} hata-dali loglama testleri (web/api/main.py:1063-1211).

Pinlenenler (davranis degismedi, sadece print -> logger.error exc_info):
- db_event_logs okuma hatasi: ERROR kaydi (exc_info'lu) + admin satirlari yine doner
- admin_events okuma hatasi: ERROR kaydi (exc_info'lu) + general satirlari yine doner
- iki blok da cokerse: iki ERROR kaydi + bos logs donusu, HTTP 200
- hata dallarinda stdout'a print cikmaz; happy path'te ERROR kaydi yok

Desen: tests/test_logs_api.py (night/logs-api-tests) ile ayni _FakeDbCtx + owner JWT,
api_main.get_db_connection patch'lenir; canli DB'ye dokunulmaz.
"""

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx
import jwt

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (test JWT_SECRET varsayilanini web.api.main import'undan once kurar)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
USER_ID = "111222333444555666"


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
    """db_event_logs / admin_events sorgularini SQL'e gore yanitlar.

    fail_general/fail_admin True ise o blogun tum execute'leri (legacy
    fallback dahil) hata firlatir -> dis except dalina dusulur.
    """

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        lowered = " ".join(str(sql).lower().split())
        if "from db_event_logs" in lowered:
            self._kind = "general"
            if self._db.fail_general:
                raise RuntimeError("general boom")
        elif "from admin_events" in lowered:
            self._kind = "admin"
            if self._db.fail_admin:
                raise RuntimeError("admin boom")
        else:
            self._kind = "other"

    async def fetchall(self):
        if self._kind == "general":
            return [dict(r) for r in self._db.general_rows]
        if self._kind == "admin":
            return [dict(r) for r in self._db.admin_rows]
        return []


class _FakeDb:
    def __init__(self, *, general_rows=(), admin_rows=(),
                 fail_general=False, fail_admin=False):
        self.conn = object()
        self.general_rows = tuple(general_rows)
        self.admin_rows = tuple(admin_rows)
        self.fail_general = fail_general
        self.fail_admin = fail_admin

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


def _fake_connection_factory(db):
    async def _get_db_connection(*a, **kw):
        return _FakeDbCtx(db)
    return _get_db_connection


class TestLogsErrorLogging(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _get(self, db):
        """Istegi + yakalanan stdout'u doner (print artik cikmamali)."""
        out = io.StringIO()
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db)):
            with redirect_stdout(out):
                res = await self.client.get(
                    f"/api/logs/{GUILD_ID}", headers=_owner_headers())
        return res, out.getvalue()

    def _assert_error_record(self, record, prefix, boom):
        self.assertEqual(record.levelname, "ERROR")
        self.assertEqual(record.name, api_main.logger.name)
        self.assertIn(prefix, record.getMessage())
        self.assertIn(boom, record.getMessage())
        self.assertIsNotNone(record.exc_info)
        self.assertIs(record.exc_info[0], RuntimeError)
        self.assertIn(boom, str(record.exc_info[1]))

    async def test_general_db_error_logs_and_returns_admin_rows(self):
        db = _FakeDb(admin_rows=[_admin_row()], fail_general=True)
        with self.assertLogs(api_main.logger, level="ERROR") as logs:
            res, stdout = await self._get(db)

        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["guild_id"], GUILD_ID)
        self.assertEqual([r["source"] for r in data["logs"]], ["admin"])
        self.assertEqual(
            data["logs"][0]["details"], "Hedef: Ahmet | Sebep: spam sebebiyle")

        self.assertEqual(len(logs.records), 1)
        self._assert_error_record(
            logs.records[0], "db_event_logs okuma hatası", "general boom")
        self.assertNotIn("db_event_logs okuma hatası", stdout)

    async def test_admin_db_error_logs_and_returns_general_rows(self):
        db = _FakeDb(general_rows=[_general_row()], fail_admin=True)
        with self.assertLogs(api_main.logger, level="ERROR") as logs:
            res, stdout = await self._get(db)

        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["guild_id"], GUILD_ID)
        self.assertEqual([r["source"] for r in data["logs"]], ["general"])
        self.assertEqual(data["logs"][0]["details"], "mesaj silindi")

        self.assertEqual(len(logs.records), 1)
        self._assert_error_record(
            logs.records[0], "admin_events okuma hatası", "admin boom")
        self.assertNotIn("admin_events okuma hatası", stdout)

    async def test_both_db_errors_log_twice_and_return_empty(self):
        db = _FakeDb(fail_general=True, fail_admin=True)
        with self.assertLogs(api_main.logger, level="ERROR") as logs:
            res, stdout = await self._get(db)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "logs": []})

        self.assertEqual(len(logs.records), 2)
        self._assert_error_record(
            logs.records[0], "db_event_logs okuma hatası", "general boom")
        self._assert_error_record(
            logs.records[1], "admin_events okuma hatası", "admin boom")
        self.assertNotIn("okuma hatası", stdout)

    async def test_happy_path_has_no_error_logs(self):
        db = _FakeDb(general_rows=[_general_row()],
                     admin_rows=[_admin_row()])
        with self.assertNoLogs(api_main.logger.name, level="ERROR"):
            res, stdout = await self._get(db)

        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()["logs"]), 2)
        self.assertNotIn("okuma hatası", stdout)


if __name__ == "__main__":
    unittest.main()
