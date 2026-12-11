"""GET /api/users/{guild_id}/{user_id}/roles testleri (web/api/main.py:1050-1061).

Pinlenen davranışlar (``get_user_current_roles``):
- (1) ``conn`` yoksa (``not conn``) **veya** ``conn.conn`` yoksa -> 200
  ``{"roles": []}`` (main.py:1053-1054); cursor hiç oluşturulmaz.
- (2) Satırlar varsa -> 200 ``{"roles": [...]}`` (main.py:1055-1061);
  sorgu ``SELECT role_id, role_name FROM user_current_roles
  WHERE guild_id=? AND user_id=?`` ve parametreler sırasıyla
  ``(guild_id, user_id)``'dir; her satır ``dict(row)`` ile döner.
- (2b) Bağlantı var ama satır yoksa fetchall boş listesi -> ``{"roles": []}``
  (aynı 200 gövdesi, ama bu kez sorgu çalışır).

Dashboard consumer'ı: ``web/dashboard/src/components/UserLookPanel.jsx:52``
``res.data.roles || []`` okur ve her rol için ``role_id``/``role_name``
kullanır (:206-218) — bu yüzden dönüş şekli birebir pinlenir.

Desen: tests/test_panel_auth_api.py ``_FakeDbCtx``
(``async with await get_db_connection()``). Owner token kullanılır:
``verify_guild_access`` owner için DB'ye hiç dokunmadan geçer
(main.py:309-310), böylece handler'ın ``get_db_connection`` çağrısı ve
``user_current_roles`` sorgusu izole ölçülür. Canlı DB'ye dokunulmaz.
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

import dbtools  # noqa: E402  (test JWT_SECRET varsayılanını web.api.main import'undan önce kurar)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
# Token sahibi (auth) kullanıcı ile sorgulanan kullanıcı bilerek farklı:
# parametre sırası (guild_id, user_id) ancak böyle kanıtlanabilir.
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
    """Handler sorgusunu (``role_name`` içeren) kaydeder, satırları döner."""

    def __init__(self, db):
        self._db = db

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))

    async def fetchall(self):
        return [dict(row) for row in self._db.roles_rows]


class _FakeDb:
    """Bağlantılı DB taklidi; ``conn=False`` bağlantısız durumu taklit eder
    (get_db_connection'ın hata yolundaki ``AsyncOracleConnection(None, None)``
    karşılığı, tests/test_panel_auth_api.py deseni)."""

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
    """``await get_db_connection()`` -> async context manager dönen fabrika."""

    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return _FakeDbCtx(db)

    return _get_db_connection


class TestUserRolesAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Rate-limit sayacı testler arası taşınırsa 429 sürprizi çıkar.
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

    # ---------------------------------------------------------- (1) conn yok

    async def test_no_connection_returns_empty_roles(self):
        """``conn.conn`` None ise 200 ``{"roles": []}``; sorgu çalışmaz
        (main.py:1053-1054)."""
        db = _FakeDb(conn=False, roles_rows=ROLE_ROWS)
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._get_roles()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"roles": []})
        # Handler DB'ye gitti ama bağlantısız dalda cursor/sorgu yok.
        self.assertEqual(len(calls), 1)
        self.assertEqual(db.executed, [])
        self.assertFalse(db.cursor_created)

    async def test_none_connection_returns_empty_roles(self):
        """``conn`` bizzat None ise de aynı boş dönüş (``not conn`` dalı)."""
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(None, calls)):
            res = await self._get_roles()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"roles": []})
        self.assertEqual(len(calls), 1)

    # ----------------------------------------------------- (2) satırlar var

    async def test_role_rows_returned_with_guild_and_user_params(self):
        """Satırlar ``{"roles": [...]}`` döner; sorgu ve parametre sırası
        (guild_id, user_id) pinlenir (main.py:1055-1061)."""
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
        """Bağlantı var, satır yok: sorgu çalışır, gövde yine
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
