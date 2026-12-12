"""GET /api/global_stats hata dallari testleri (web/api/main.py:908-931).

Kapsam — ``get_global_stats`` dallari pinlenir:
1. Iki sorgu da basarili: ayirt edici degerler guilds=7 / users=42 ve SQL
   sirasi channel_cache -> user_cache (yer degistirme yok).
2. Baglanti yok (conn None ve conn.conn None) -> ``{0, 0}``; cursor
   hic olusturulmadan erken donus.
3. 1. sorgu hata (main.py:919-921) -> ``{0, 42}`` ve 2. sorgu yine calisir
   (izolasyon); tersi -> ``{7, 0}``.
4. Iki sorgu da hata -> ``{0, 0}``; exception HTTP katmanina yayilmaz (200).
5. fetchone None -> ``{0, 0}`` (her dal icin ayrica pinlenmis kismi durumlar).

Desen: tests/test_panel_auth_api.py fake-DB (``patch.object(api_main,
"get_db_connection", ...)`` + ASGI client). Canli DB'ye dokunulmaz.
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

import dbtools  # noqa: E402,F401  (test JWT_SECRET varsayilanini web.api.main import'undan once kurar; panel_auth ile ayni desen)
from web.api import main as api_main  # noqa: E402
from web.api.main import app  # noqa: E402

GUILDS_SQL = "SELECT COUNT(DISTINCT guild_id) as c FROM channel_cache"
USERS_SQL = "SELECT COUNT(*) as c FROM user_cache"


class _FakeCursor:
    """global_stats'in iki sorgusunu SQL'e gore yanitlar; hata firlatabilir."""

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = " ".join(str(sql).lower().split())
        if "from channel_cache" in lowered:
            self._kind = "guilds"  # 1. sorgu (main.py:916)
            if self._db.guilds_error:
                raise RuntimeError("SECRET_DB_DOWN_GUILDS")
        elif "from user_cache" in lowered:
            self._kind = "users"  # 2. sorgu (main.py:924)
            if self._db.users_error:
                raise RuntimeError("SECRET_DB_DOWN_USERS")
        else:  # pragma: no cover - handler yalnizca bu iki sorguyu calistirir
            self._kind = "unknown"

    async def fetchone(self):
        if self._kind == "guilds":
            return None if self._db.guilds_row_none else {"c": self._db.guilds_value}
        if self._kind == "users":
            return None if self._db.users_row_none else {"c": self._db.users_value}
        return None


class _FakeDb:
    """test_panel_auth_api._FakeDb deseni + global_stats senaryo alanlari."""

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
    """``await get_db_connection()`` -> async context manager donen fabrika."""

    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return _FakeDbCtx(db)

    return _get_db_connection


class TestGlobalStatsFailures(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Rate-limit sayaci testler arasi tasinirsa 429 surprizi cikar.
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _get_stats(self, db):
        """Patch'li GET /api/global_stats; (status, body) doner."""
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get("/api/global_stats")
        return res.status_code, res.json()

    # ------------------------------------------------------------- (1) basari

    async def test_both_queries_succeed_distinct_values_and_sql_order(self):
        """7/42 ayirt edici degerleri: SQL sirasi/yer degistirme pinlenir."""
        db = _FakeDb(guilds_value=7, users_value=42)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 7, "total_users": 42})
        self.assertEqual([sql for sql, _ in db.executed],
                         [GUILDS_SQL, USERS_SQL])
        self.assertEqual(db.cursor_calls, 1)

    # ------------------------------------------------------- (2) baglanti yok

    async def test_conn_is_none_returns_zeros(self):
        """get_db_connection None donerse (conn None dali, main.py:911): {0,0}."""
        status, body = await self._get_stats(None)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 0, "total_users": 0})

    async def test_conn_conn_is_none_returns_zeros_without_cursor(self):
        """conn.conn None ise cursor hic olusturulmaz (main.py:911-914)."""
        db = _FakeDb(conn=False)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 0, "total_users": 0})
        self.assertEqual(db.cursor_calls, 0)
        self.assertEqual(db.executed, [])

    # ------------------------------------------------------ (3) tek sorgu hata

    async def test_first_query_error_isolated_second_still_runs(self):
        """1. sorgu hata -> {0,42}; 2. sorgu yine calisir (main.py:919-921)."""
        db = _FakeDb(guilds_error=True)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 0, "total_users": 42})
        self.assertEqual([sql for sql, _ in db.executed],
                         [GUILDS_SQL, USERS_SQL])

    async def test_second_query_error_isolated_first_value_kept(self):
        """2. sorgu hata -> {7,0}; 1. sorgunun degeri korunur (main.py:927-929)."""
        db = _FakeDb(users_error=True)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 7, "total_users": 0})
        self.assertEqual([sql for sql, _ in db.executed],
                         [GUILDS_SQL, USERS_SQL])

    # ------------------------------------------------------ (4) iki sorgu hata

    async def test_both_queries_error_returns_zeros_without_raising(self):
        """Ikisi hata -> {0,0}, exception yayilmaz (200 pinlenir)."""
        db = _FakeDb(guilds_error=True, users_error=True)
        status, body = await self._get_stats(db)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"total_guilds": 0, "total_users": 0})
        self.assertEqual(len(db.executed), 2)

    # ---------------------------------------------------------- (5) fetchone None

    async def test_both_fetchone_none_returns_zeros(self):
        """Iki fetchone da None -> {0,0} (main.py:918/926 ``if row else 0``)."""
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
