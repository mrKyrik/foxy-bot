"""Actions API testleri: POST /api/actions/{guild_id} (``create_action``).

Kapsam (web/api/main.py:2096-2111, ``verify_write_access``):
- tokensiz / geçersiz token isteği -> 401 (DB'ye dokunulmadan)
- read-only üyeye -> 403 (panel_access_controls'tan çözülen 'read' seviyesi;
  INSERT/commit çalışmaz)
- guild erişimi olmayan token'a -> 403
- eksik alan (target_user_id / action_type / reason) -> 422
  (FastAPI/Pydantic doğrulaması handler'dan önce çalışır; DB'ye dokunulmaz)
- owner + bağlantısız DB -> 500 "Database connection failed"
  (owner, verify_guild_access'ta DB sorgusunu atladığı için 500'e ulaşılır;
  owner olmayan üye bağlantısız DB'de 'read' fallback'iyle 403 alır)
- write izni olan üye / owner ile başarı: pending_actions'a INSERT + commit,
  200 {"status": "success"}

Desen: tests/test_panel_auth_api.py (ASGI + gerçek JWT + ``patch.object`` ile
fake DB). Canlı DB'ye dokunulmaz.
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
USER_ID = "111222333444555666"
TARGET_USER_ID = "222333444555666777"

WRITE_REQUIRED_DETAIL = "You do not have write permission to perform this action."
GUILD_FORBIDDEN_DETAIL = "You do not have permission to manage this server."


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


def _stranger_headers() -> dict:
    """Guild listesinde bu guild olmayan token (guild erişimi yok)."""
    token = _make_token(allowed_guilds=["000111222333444555"], owned_guilds=[])
    return {"Authorization": f"Bearer {token}"}


class _FakeCursor:
    """verify_guild_access sorgularını + pending_actions INSERT'ini yanıtlar."""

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
        elif "insert into pending_actions" in lowered:
            self._kind = "insert_action"  # create_action handler sorgusu
        else:
            self._kind = "other"

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        return None

    async def fetchall(self):
        if self._kind == "roles":
            return [{"role_id": role_id} for role_id in self._db.user_roles]
        if self._kind == "role_perms":
            return [{"permission_level": p} for p in self._db.role_permissions]
        return []


class _FakeDb:
    """test_panel_auth_api._FakeDb deseninin aynısı.

    ``conn`` None ise bağlantısız DB taklidi yapılır (get_db_connection'ın
    hata yolundaki ``AsyncOracleConnection(None, None)`` karşılığı).
    """

    def __init__(self, *, conn=True, user_permission=None, user_roles=(),
                 role_permissions=()):
        self.conn = object() if conn else None
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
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


def _fake_connection_factory(db, calls):
    """``await get_db_connection()`` -> async context manager dönen fabrika."""

    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return _FakeDbCtx(db)

    return _get_db_connection


VALID_BODY = {
    "target_user_id": TARGET_USER_ID,
    "action_type": "mute",
    "reason": "Spam mesajlar",
}


class TestActionsAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Rate-limit sayacı testler arası taşınırsa 429 sürprizi çıkar.
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _post(self, headers, body=None):
        return await self.client.post(
            f"/api/actions/{GUILD_ID}",
            json=VALID_BODY if body is None else body,
            headers=headers)

    # ------------------------------------------------------------------ 401

    async def test_missing_token_returns_401_and_touches_no_db(self):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._post(headers={})
        self.assertEqual(res.status_code, 401)
        self.assertEqual(calls, [])
        self.assertEqual(db.executed, [])
        self.assertFalse(db.committed)

    async def test_invalid_token_returns_401_and_touches_no_db(self):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._post(headers={"Authorization": "Bearer not-a-jwt"})
        self.assertEqual(res.status_code, 401)
        self.assertEqual(calls, [])

    # ------------------------------------------------------------------ 403

    async def test_read_only_member_returns_403_and_writes_nothing(self):
        db = _FakeDb(user_permission="read")
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._post(headers=_member_headers())
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get("detail"), WRITE_REQUIRED_DETAIL)
        # Yetki çözümü, üyenin (guild, user) satırını panel_access_controls'ta sorar.
        user_perm_queries = [
            params for sql, params in db.executed
            if "target_type = 'user'" in " ".join(str(sql).lower().split())
        ]
        self.assertTrue(user_perm_queries)
        self.assertEqual(user_perm_queries[0], (GUILD_ID, USER_ID))
        # pending_actions'a INSERT çalışmadı, commit atılmadı.
        self.assertFalse(any(
            "insert into pending_actions" in str(sql).lower()
            for sql, _ in db.executed))
        self.assertFalse(db.committed)

    async def test_guild_not_allowed_returns_403(self):
        db = _FakeDb(user_permission="write")
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._post(headers=_stranger_headers())
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get("detail"), GUILD_FORBIDDEN_DETAIL)
        self.assertFalse(any(
            "insert into pending_actions" in str(sql).lower()
            for sql, _ in db.executed))
        self.assertFalse(db.committed)

    async def test_member_without_db_connection_falls_back_to_read_403(self):
        """Bağlantısız DB'de verify_guild_access 'read' fallback'ine düşer
        (main.py:348-349); üye handler'a ulaşamadan 403 alır — owner'ın
        aksine 500 görmez."""
        db = _FakeDb(conn=False)
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._post(headers=_member_headers())
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get("detail"), WRITE_REQUIRED_DETAIL)

    # ------------------------------------------------------------------ 422

    async def test_missing_field_returns_422_and_touches_no_db(self):
        for missing in ("target_user_id", "action_type", "reason"):
            with self.subTest(missing=missing):
                db = _FakeDb(user_permission="write")
                calls = []
                body = {k: v for k, v in VALID_BODY.items() if k != missing}
                with patch.object(api_main, "get_db_connection",
                                  _fake_connection_factory(db, calls)):
                    res = await self._post(headers=_owner_headers(), body=body)
                self.assertEqual(res.status_code, 422)
                # Pydantic doğrulaması handler/auth DB sorgularından önce reddeder.
                self.assertEqual(calls, [])
                self.assertFalse(db.committed)

    async def test_empty_body_returns_422(self):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._post(headers=_owner_headers(), body={})
        self.assertEqual(res.status_code, 422)
        self.assertEqual(calls, [])

    # ------------------------------------------------------------------ 500

    async def test_owner_without_db_connection_returns_500(self):
        """Owner token'ı verify_guild_access'ta DB'yi atlar; handler
        bağlantısız DB'de 500 "Database connection failed" döner
        (main.py:2104-2105)."""
        db = _FakeDb(conn=False)
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._post(headers=_owner_headers())
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json().get("detail"), "Database connection failed")
        # Bağlantı yoksa INSERT de çalışmaz, commit de atılmaz.
        self.assertEqual(db.executed, [])
        self.assertFalse(db.committed)

    # -------------------------------------------------------------- başarı

    def _assert_action_inserted(self, db):
        inserts = [
            (sql, params) for sql, params in db.executed
            if "insert into pending_actions" in " ".join(str(sql).lower().split())
        ]
        self.assertEqual(len(inserts), 1)
        sql, params = inserts[0]
        normalized = " ".join(str(sql).split())
        self.assertIn(
            "INSERT INTO pending_actions "
            "(guild_id, target_user_id, action_type, reason)", normalized)
        self.assertEqual(
            params, (GUILD_ID, TARGET_USER_ID, "mute", "Spam mesajlar"))
        self.assertTrue(db.committed)

    async def test_owner_post_success_inserts_pending_action_and_commits(self):
        db = _FakeDb()
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._post(headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self._assert_action_inserted(db)

    async def test_write_member_post_success_inserts_pending_action_and_commits(self):
        db = _FakeDb(user_permission="write")
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._post(headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self._assert_action_inserted(db)

    async def test_action_type_and_reason_pass_through_verbatim(self):
        """action_type serbest str'dir (enum/whitelist yok, main.py:2096-2099);
        dashboard'un gönderdiği değerler ('ban'/'kick') aynen INSERT'e gider."""
        db = _FakeDb()
        calls = []
        body = {**VALID_BODY, "action_type": "ban", "reason": "Kuralları ihlal"}
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self._post(headers=_owner_headers(), body=body)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        inserts = [
            params for sql, params in db.executed
            if "insert into pending_actions" in " ".join(str(sql).lower().split())
        ]
        self.assertEqual(
            inserts, [(GUILD_ID, TARGET_USER_ID, "ban", "Kuralları ihlal")])
        self.assertTrue(db.committed)


if __name__ == "__main__":
    unittest.main()
