"""Panel-auth API testleri: GET/POST/DELETE /api/panel_auth/{guild_id}.

Kapsam (web/api/main.py:2079-2116, ``verify_owner_access``):
- tokensiz istek -> 401 (üç endpoint)
- panel_access_controls'ta read/write izni olan (owner olmayan) kullanıcı -> 403 (üç endpoint)
- owner + boş DB (bağlantı yok) -> GET 200 ``{"permissions": []}`` (main.py:2082-2083 davranışı pinlenir)
- owner ile POST/DELETE başarı + ``{"status": "success"}``
- geçersiz ``permission_level`` / ``target_type`` -> 400 (main.py:2091-2094; permission önce kontrol edilir)

Desen: tests/test_api_endpoints.py (ASGI + gerçek JWT) + tests/test_webapi_error_leak.py
(``patch.object(api_main, "get_db_connection", ...)`` ile fake DB). Canlı DB'ye dokunulmaz.
DELETE rotası iki path param'lıdır: ``/api/panel_auth/{guild_id}/{target_id}`` (main.py:2108).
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

os.environ.setdefault("JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef")  # noqa: E402 (eski dbtools yan etkisi: web.api.main import'undan önce test varsayılanı)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
USER_ID = "111222333444555666"
TARGET_ID = "222333444555666777"

OWNER_REQUIRED_DETAIL = "Bu işlem için Sunucu Sahibi (Owner) yetkisi gereklidir."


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
    """Owner olmayan ama guild'e erişimi olan üye token'ı.

    read/write seviyesi token claim'i değildir; verify_guild_access bunu
    panel_access_controls'tan (target_type='user', target_id=user_id) çözer
    (main.py:319). Seviyeyi fake DB belirler.
    """
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[])
    return {"Authorization": f"Bearer {token}"}


class _FakeCursor:
    """verify_guild_access + panel_auth handler sorgularını SQL'e göre yanıtlar."""

    def __init__(self, db):
        self._db = db
        self._kind = None
        self.rowcount = 1

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = " ".join(str(sql).lower().split())
        if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
            self._kind = "user_perm"  # verify_guild_access'in 1. sorgusu
        elif "from user_current_roles" in lowered:
            self._kind = "roles"  # verify_guild_access'in 2. sorgusu
        elif "from panel_access_controls" in lowered and "target_type = 'role'" in lowered:
            self._kind = "role_perms"
        elif lowered.startswith("select") and "from panel_access_controls" in lowered:
            self._kind = "list"  # GET handler sorgusu
        else:
            self._kind = "write"  # INSERT ... ON CONFLICT (POST) / DELETE

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        return None

    async def fetchall(self):
        if self._kind == "roles":
            return [{"role_id": role_id} for role_id in self._db.user_roles]
        if self._kind == "role_perms":
            return [{"permission_level": p} for p in self._db.role_permissions]
        if self._kind == "list":
            return list(self._db.permissions_rows)
        return []


class _FakeDb:
    """test_webapi_error_leak._FakeDb deseni + sorgu kaydı.

    ``conn`` None ise bağlantısız DB taklidi yapılır (get_db_connection'ın
    hata yolundaki ``AsyncOracleConnection(None, None)`` karşılığı).
    """

    def __init__(self, *, conn=True, user_permission=None, user_roles=(),
                 role_permissions=(), permissions_rows=()):
        self.conn = object() if conn else None
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.permissions_rows = tuple(permissions_rows)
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


class _FakeRaiseDb(_FakeDb):
    """Hata fırlatan cursor varyantı.

    test_webapi_error_leak'teki _FakeSessionRaise deseninin DB karşılığı:
    execute hata fırlatır. verify_guild_access bu hatayı yutup 'read'
    fallback'ine düşer (main.py:345-347); panel_auth GET handler'ında ise
    try/except yoktur, hata yüzeye çıkar — bu dosyada yalnızca üye
    fallback senaryosunda kullanılır.
    """

    def cursor(self):
        db = self

        class _RaisingCursor(_FakeCursor):
            async def execute(self, sql, params=None):
                db.executed.append((sql, params))
                raise RuntimeError("SECRET_DB_DOWN")

        return _RaisingCursor(db)


def _fake_connection_factory(db, calls):
    """``await get_db_connection()`` -> async context manager dönen fabrika."""

    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return _FakeDbCtx(db)

    return _get_db_connection


VALID_POST_BODY = {
    "target_id": TARGET_ID,
    "target_type": "user",
    "permission_level": "write",
}


class TestPanelAuthAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Rate-limit sayacı testler arası taşınırsa 429 sürprizi çıkar.
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _call_all_endpoints(self, headers):
        """Üç endpoint'i de geçerli gövde/parametrelerle çağırır."""
        return {
            "GET": await self.client.get(
                f"/api/panel_auth/{GUILD_ID}", headers=headers),
            "POST": await self.client.post(
                f"/api/panel_auth/{GUILD_ID}", json=VALID_POST_BODY,
                headers=headers),
            "DELETE": await self.client.delete(
                f"/api/panel_auth/{GUILD_ID}/{TARGET_ID}", headers=headers),
        }

    # ------------------------------------------------------------------ 401

    async def test_missing_token_returns_401_on_all_endpoints(self):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            responses = await self._call_all_endpoints(headers={})
        for method, res in responses.items():
            with self.subTest(method=method):
                self.assertEqual(res.status_code, 401)
        # Auth, handler gövdesinden ve DB'den önce reddeder.
        self.assertEqual(calls, [])

    # ------------------------------------------------------------------ 403

    async def _assert_member_forbidden(self, permission_level):
        db = _FakeDb(user_permission=permission_level)
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            responses = await self._call_all_endpoints(headers=_member_headers())
        for method, res in responses.items():
            with self.subTest(permission=permission_level, method=method):
                self.assertEqual(res.status_code, 403)
                self.assertEqual(res.json().get("detail"), OWNER_REQUIRED_DETAIL)
        # Yetki çözümü, üyenin (guild, user) satırını panel_access_controls'ta sorar.
        user_perm_queries = [
            params for sql, params in db.executed
            if "target_type = 'user'" in " ".join(str(sql).lower().split())
        ]
        self.assertTrue(user_perm_queries)
        self.assertEqual(user_perm_queries[0], (GUILD_ID, USER_ID))
        # Hiçbir yazma sorgusu çalışmadı, commit atılmadı.
        self.assertFalse(any(
            "insert" in str(sql).lower() or "delete" in str(sql).lower()
            for sql, _ in db.executed))
        self.assertFalse(db.committed)

    async def test_read_permission_forbidden_on_all_endpoints(self):
        await self._assert_member_forbidden("read")

    async def test_write_permission_forbidden_on_all_endpoints(self):
        await self._assert_member_forbidden("write")

    async def test_member_with_db_error_falls_back_and_is_forbidden(self):
        """verify_guild_access DB hatasında 'read' fallback'ine düşer (main.py:345-347);
        owner olmayan üye yine 403 alır."""
        db = _FakeRaiseDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get(
                f"/api/panel_auth/{GUILD_ID}", headers=_member_headers())
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get("detail"), OWNER_REQUIRED_DETAIL)

    # ------------------------------------------------------- owner: GET/boş DB

    async def test_owner_get_without_db_connection_returns_empty_permissions(self):
        """Bağlantısız DB'de GET 500 fırlatmaz, 200 {"permissions": []} döner (main.py:2082-2083)."""
        db = _FakeDb(conn=False)
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get(
                f"/api/panel_auth/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"permissions": []})
        # Bağlantı yoksa sorgu da çalışmaz.
        self.assertEqual(db.executed, [])

    async def test_owner_get_empty_db_with_connection_returns_empty_permissions(self):
        db = _FakeDb(permissions_rows=())
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get(
                f"/api/panel_auth/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"permissions": []})

    async def test_owner_get_returns_permission_rows(self):
        rows = (
            {"target_id": TARGET_ID, "target_type": "user",
             "permission_level": "write"},
            {"target_id": "333444555666777888", "target_type": "role",
             "permission_level": "read"},
        )
        db = _FakeDb(permissions_rows=rows)
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get(
                f"/api/panel_auth/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"permissions": list(rows)})

    # ------------------------------------------------------ owner: POST/DELETE

    async def test_owner_post_success_upserts_and_commits(self):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.post(
                f"/api/panel_auth/{GUILD_ID}", json=VALID_POST_BODY,
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertTrue(db.committed)
        self.assertEqual(len(db.executed), 1)
        sql, params = db.executed[0]
        self.assertIn("INSERT INTO panel_access_controls", sql)
        self.assertIn("ON CONFLICT(guild_id, target_id)", sql)
        self.assertEqual(params, (GUILD_ID, TARGET_ID, "user", "write"))

    async def test_owner_delete_success_deletes_and_commits(self):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.delete(
                f"/api/panel_auth/{GUILD_ID}/{TARGET_ID}",
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertTrue(db.committed)
        self.assertEqual(len(db.executed), 1)
        sql, params = db.executed[0]
        self.assertIn("DELETE FROM panel_access_controls", sql)
        self.assertEqual(params, (GUILD_ID, TARGET_ID))

    # ------------------------------------------------------------------ 400

    async def _assert_post_rejected_400(self, body, expected_detail):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.post(
                f"/api/panel_auth/{GUILD_ID}", json=body,
                headers=_owner_headers())
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json().get("detail"), expected_detail)
        # Enum kontrolü DB'ye dokunmadan önce çalışır (main.py:2091-2094).
        self.assertEqual(calls, [])

    async def test_owner_post_invalid_permission_level_returns_400(self):
        # 'owner' bir permission_level değildir; POST ile atanamaz.
        await self._assert_post_rejected_400(
            {**VALID_POST_BODY, "permission_level": "owner"},
            "Invalid permission level")

    async def test_owner_post_invalid_target_type_returns_400(self):
        await self._assert_post_rejected_400(
            {**VALID_POST_BODY, "target_type": "channel"},
            "Invalid target type")

    async def test_owner_post_both_invalid_permission_level_wins(self):
        """İki alan da geçersizse permission_level kontrolü önce gelir (main.py:2091-2092)."""
        await self._assert_post_rejected_400(
            {**VALID_POST_BODY, "permission_level": "admin",
             "target_type": "channel"},
            "Invalid permission level")


if __name__ == "__main__":
    unittest.main()
