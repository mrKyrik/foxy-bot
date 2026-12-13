"""Notes CRUD API testleri: GET/POST/DELETE /api/notes (web/api/main.py:1742-1786).

Kapsam (davranış main.py'den okunarak pinlenir, varsayım yok):
- GET ``/api/notes/{guild_id}/{user_id}`` (main.py:1744): ``verify_guild_access``
  yeterlidir (write gerekmez); başarılı dönüş
  ``{"notes", "current_admin_id", "is_owner"}``; DB bağlantısı yoksa
  (``conn`` falsy) HTTP 200 ``{"error": "DB_CONNECTION_FAILED"}``.
- POST ``/api/notes/{guild_id}`` (main.py:1754): ``verify_write_access``
  gerekir; gövde düz ``dict``tir (NoteCreate modeli main.py:1737 kullanılmaz),
  ``user_id``/``note`` anahtarları handler içinde ``note_data[...]`` ile
  okunur (main.py:1762) — eksik alanda KeyError yakalanmaz, ASGI
  transport'ta çağrı tarafına fırlatılır. ``added_by`` gövdeden değil JWT
  ``username`` claim'inden (yoksa ``"Admin"``) gelir.
- DELETE ``/api/notes/{guild_id}/{note_id}`` (main.py:1768):
  ``verify_write_access`` gerekir; not yoksa 200
  ``{"error": "Note not found."}`` (main.py:1777), sahip/yazar değilse 200
  ``{"error": "Only the author of this note or the server owner can delete it."}``
  (main.py:1781), aksi halde DELETE + commit + ``{"success": true}``.

Desen: tests/test_panel_auth_api.py (ASGI + gerçek JWT +
``patch.object(api_main, "get_db_connection", ...)`` ile fake DB).
Canlı DB'ye dokunulmaz.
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
USER_ID = "111222333444555666"        # çağıran admin (JWT user_id)
TARGET_USER_ID = "222333444555666777"  # notu yazılan kullanıcı
OTHER_ADMIN_ID = "333444555666777888"
NOTE_ID = 42

WRITE_REQUIRED_DETAIL = "You do not have write permission to perform this action."
NOT_FOUND_ERROR = "Note not found."
FORBIDDEN_ERROR = "Only the author of this note or the server owner can delete it."
DB_ERROR = "DB_CONNECTION_FAILED"

NOTES_ROWS = (
    {"id": 7, "guild_id": GUILD_ID, "user_id": TARGET_USER_ID,
     "note": "ikinci not", "added_by": "Admin", "admin_id": USER_ID},
    {"id": 3, "guild_id": "GLOBAL", "user_id": TARGET_USER_ID,
     "note": "global not", "added_by": "Admin", "admin_id": OTHER_ADMIN_ID},
)


def _make_token(*, allowed_guilds=(), owned_guilds=(), username=None) -> str:
    payload = {
        "type": "access",
        "user_id": USER_ID,
        "allowed_guilds": list(allowed_guilds),
        "owned_guilds": list(owned_guilds),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    if username is not None:
        payload["username"] = username
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _owner_headers(**kw) -> dict:
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[GUILD_ID], **kw)
    return {"Authorization": f"Bearer {token}"}


def _member_headers(**kw) -> dict:
    """Owner olmayan ama guild'e erişimi olan üye token'ı.

    read/write seviyesi token claim'i değildir; verify_guild_access bunu
    panel_access_controls'tan (target_type='user', target_id=user_id) çözer
    (main.py:319). Seviyeyi fake DB belirler.
    """
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[], **kw)
    return {"Authorization": f"Bearer {token}"}


class _FakeCursor:
    """verify_guild_access + notes handler sorgularını SQL'e göre yanıtlar."""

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
        elif lowered.startswith("select * from admin_notes"):
            self._kind = "notes_list"  # GET handler sorgusu
        elif lowered.startswith("select admin_id from admin_notes"):
            self._kind = "note_owner"  # DELETE handler sorgusu
        else:
            self._kind = "write"  # INSERT (POST) / DELETE

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        if self._kind == "note_owner":
            return self._db.note_row
        return None

    async def fetchall(self):
        if self._kind == "roles":
            return [{"role_id": role_id} for role_id in self._db.user_roles]
        if self._kind == "role_perms":
            return [{"permission_level": p} for p in self._db.role_permissions]
        if self._kind == "notes_list":
            return list(self._db.notes_rows)
        return []


class _FakeDb:
    """test_panel_auth_api._FakeDb deseni + notes satırları.

    ``conn`` None ise bağlantısız DB taklidi yapılır (handler'lardaki
    ``if user_conn and user_conn.conn`` kontrolünün falsy dalı).
    """

    def __init__(self, *, conn=True, user_permission=None, user_roles=(),
                 role_permissions=(), notes_rows=(), note_row=None):
        self.conn = object() if conn else None
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.notes_rows = tuple(notes_rows)
        self.note_row = note_row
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


def _run_with_db(db):
    """patch.object context manager'ı (db, calls) ile kurar."""
    calls = []
    return patch.object(api_main, "get_db_connection",
                        _fake_connection_factory(db, calls)), calls


VALID_POST_BODY = {"user_id": TARGET_USER_ID, "note": "denetim notu"}


class TestNotesAPI(unittest.IsolatedAsyncioTestCase):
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
                f"/api/notes/{GUILD_ID}/{TARGET_USER_ID}", headers=headers),
            "POST": await self.client.post(
                f"/api/notes/{GUILD_ID}", json=VALID_POST_BODY,
                headers=headers),
            "DELETE": await self.client.delete(
                f"/api/notes/{GUILD_ID}/{NOTE_ID}", headers=headers),
        }

    @staticmethod
    def _notes_writes(db):
        return [(sql, params) for sql, params in db.executed
                if "into admin_notes" in str(sql).lower()
                or "delete from admin_notes" in str(sql).lower()]

    # ------------------------------------------------------------------ 401

    async def test_missing_token_returns_401_on_all_endpoints(self):
        db = _FakeDb()
        ctx, calls = _run_with_db(db)
        with ctx:
            responses = await self._call_all_endpoints(headers={})
        for method, res in responses.items():
            with self.subTest(method=method):
                self.assertEqual(res.status_code, 401)
        # Auth, handler gövdesinden ve DB'den önce reddeder.
        self.assertEqual(calls, [])

    # ------------------------------------------------------------------ GET

    async def test_owner_get_returns_notes_with_admin_and_owner_flags(self):
        db = _FakeDb(notes_rows=NOTES_ROWS)
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.get(
                f"/api/notes/{GUILD_ID}/{TARGET_USER_ID}",
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {
            "notes": list(NOTES_ROWS),
            "current_admin_id": USER_ID,
            "is_owner": True,
        })
        list_queries = [(sql, params) for sql, params in db.executed
                        if "from admin_notes" in " ".join(str(sql).lower().split())]
        self.assertEqual(len(list_queries), 1)
        sql, params = list_queries[0]
        self.assertIn("guild_id IN (?, 'GLOBAL')", sql)
        self.assertEqual(params, (TARGET_USER_ID, GUILD_ID))

    async def test_read_member_get_succeeds_with_is_owner_false(self):
        """GET yalnızca verify_guild_access ister (main.py:1743); read üye okuyabilir."""
        db = _FakeDb(user_permission="read", notes_rows=NOTES_ROWS)
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.get(
                f"/api/notes/{GUILD_ID}/{TARGET_USER_ID}",
                headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {
            "notes": list(NOTES_ROWS),
            "current_admin_id": USER_ID,
            "is_owner": False,
        })

    async def test_get_without_db_connection_returns_200_db_error(self):
        db = _FakeDb(conn=False)
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.get(
                f"/api/notes/{GUILD_ID}/{TARGET_USER_ID}",
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"error": DB_ERROR})
        # Bağlantı yoksa sorgu da çalışmaz.
        self.assertEqual(db.executed, [])

    # ----------------------------------------------------------------- POST

    async def test_owner_post_success_inserts_with_default_added_by_and_commits(self):
        db = _FakeDb()
        ctx, _calls = _run_with_db(db)
        with ctx:
            # Gövdedeki added_by yok sayılır; admin_name JWT username'inden
            # (claim yoksa "Admin", main.py:1759) gelir.
            res = await self.client.post(
                f"/api/notes/{GUILD_ID}",
                json={**VALID_POST_BODY, "added_by": "HACKER"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"success": True})
        self.assertTrue(db.committed)
        writes = self._notes_writes(db)
        self.assertEqual(len(writes), 1)
        sql, params = writes[0]
        self.assertIn("INSERT INTO admin_notes", sql)
        self.assertEqual(params, (GUILD_ID, TARGET_USER_ID, "denetim notu",
                                  "Admin", USER_ID))

    async def test_write_member_post_uses_jwt_username_as_added_by(self):
        db = _FakeDb(user_permission="write")
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/notes/{GUILD_ID}", json=VALID_POST_BODY,
                headers=_member_headers(username="ModKral"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"success": True})
        self.assertTrue(db.committed)
        _sql, params = self._notes_writes(db)[0]
        self.assertEqual(params, (GUILD_ID, TARGET_USER_ID, "denetim notu",
                                  "ModKral", USER_ID))

    async def test_post_without_db_connection_returns_200_db_error(self):
        db = _FakeDb(conn=False)
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/notes/{GUILD_ID}", json=VALID_POST_BODY,
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"error": DB_ERROR})
        self.assertFalse(db.committed)
        self.assertEqual(db.executed, [])

    async def test_post_missing_fields_masked_when_db_down(self):
        """Alan okuması conn kontrolünden sonradır (main.py:1756 -> 1762):
        DB yokken eksik alanlı gövde bile 200 DB hatası döner."""
        db = _FakeDb(conn=False)
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/notes/{GUILD_ID}", json={}, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"error": DB_ERROR})

    async def test_post_missing_fields_raise_keyerror_when_db_up(self):
        """note_data düz dict'tir; eksik anahtar KeyError fırlatır ve handler
        yakalamaz (main.py:1762). ASGI transport hatayı çağrana iletir."""
        for body, missing in (({}, "user_id"),
                              ({"user_id": TARGET_USER_ID}, "note")):
            with self.subTest(body=body):
                db = _FakeDb()
                ctx, _calls = _run_with_db(db)
                with ctx, self.assertRaises(KeyError) as caught:
                    await self.client.post(
                        f"/api/notes/{GUILD_ID}", json=body,
                        headers=_owner_headers())
                self.assertEqual(caught.exception.args[0], missing)
                # INSERT argümanları değerlendirilmeden önce patlar: yazma yok.
                self.assertEqual(self._notes_writes(db), [])
                self.assertFalse(db.committed)

    async def test_post_without_body_or_non_dict_body_returns_422(self):
        db = _FakeDb()
        ctx, calls = _run_with_db(db)
        with ctx:
            no_body = await self.client.post(
                f"/api/notes/{GUILD_ID}", headers=_owner_headers())
            list_body = await self.client.post(
                f"/api/notes/{GUILD_ID}", json=["not", "a", "dict"],
                headers=_owner_headers())
        self.assertEqual(no_body.status_code, 422)
        self.assertEqual(list_body.status_code, 422)
        # Dict doğrulaması handler'dan önce reddeder; DB'ye yazma sorgusu yok.
        self.assertEqual(self._notes_writes(db), [])
        self.assertFalse(db.committed)

    async def test_read_member_post_forbidden_403(self):
        """POST verify_write_access ister (main.py:1754, 353-355)."""
        db = _FakeDb(user_permission="read")
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/notes/{GUILD_ID}", json=VALID_POST_BODY,
                headers=_member_headers())
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get("detail"), WRITE_REQUIRED_DETAIL)
        self.assertEqual(self._notes_writes(db), [])
        self.assertFalse(db.committed)

    # --------------------------------------------------------------- DELETE

    async def test_owner_delete_others_note_succeeds(self):
        """Owner bypass: yazar olmasa da silebilir (main.py:1779-1781)."""
        db = _FakeDb(note_row={"admin_id": OTHER_ADMIN_ID})
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.delete(
                f"/api/notes/{GUILD_ID}/{NOTE_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"success": True})
        self.assertTrue(db.committed)
        writes = self._notes_writes(db)
        self.assertEqual(len(writes), 1)
        sql, params = writes[0]
        self.assertIn("DELETE FROM admin_notes", sql)
        self.assertEqual(params, (NOTE_ID, GUILD_ID))

    async def test_author_delete_own_note_succeeds(self):
        db = _FakeDb(user_permission="write", note_row={"admin_id": USER_ID})
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.delete(
                f"/api/notes/{GUILD_ID}/{NOTE_ID}",
                headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"success": True})
        self.assertTrue(db.committed)
        self.assertEqual(len(self._notes_writes(db)), 1)

    async def test_delete_missing_note_returns_200_not_found_error(self):
        """main.py:1776-1777: satır yoksa 200 {"error": "Note not found."}."""
        db = _FakeDb(note_row=None)
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.delete(
                f"/api/notes/{GUILD_ID}/{NOTE_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"error": NOT_FOUND_ERROR})
        self.assertEqual(self._notes_writes(db), [])
        self.assertFalse(db.committed)

    async def test_delete_others_note_as_non_owner_returns_200_forbidden_error(self):
        """main.py:1780-1781: yazar değil + owner değil -> 200 error, DELETE yok."""
        db = _FakeDb(user_permission="write",
                     note_row={"admin_id": OTHER_ADMIN_ID})
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.delete(
                f"/api/notes/{GUILD_ID}/{NOTE_ID}",
                headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"error": FORBIDDEN_ERROR})
        self.assertEqual(self._notes_writes(db), [])
        self.assertFalse(db.committed)

    async def test_delete_without_db_connection_returns_200_db_error(self):
        db = _FakeDb(conn=False)
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.delete(
                f"/api/notes/{GUILD_ID}/{NOTE_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"error": DB_ERROR})
        self.assertFalse(db.committed)
        self.assertEqual(db.executed, [])

    async def test_read_member_delete_forbidden_403(self):
        """DELETE verify_write_access ister (main.py:1768)."""
        db = _FakeDb(user_permission="read", note_row={"admin_id": USER_ID})
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.delete(
                f"/api/notes/{GUILD_ID}/{NOTE_ID}",
                headers=_member_headers())
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get("detail"), WRITE_REQUIRED_DETAIL)
        self.assertEqual(self._notes_writes(db), [])
        self.assertFalse(db.committed)

    async def test_delete_non_integer_note_id_returns_422(self):
        """note_id int path param'ıdır (main.py:1768)."""
        db = _FakeDb()
        ctx, _calls = _run_with_db(db)
        with ctx:
            res = await self.client.delete(
                f"/api/notes/{GUILD_ID}/not-a-number",
                headers=_owner_headers())
        self.assertEqual(res.status_code, 422)
        self.assertEqual(self._notes_writes(db), [])
        self.assertFalse(db.committed)


if __name__ == "__main__":
    unittest.main()
