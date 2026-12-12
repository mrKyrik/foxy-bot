"""Guild stats API testleri: GET /api/stats/{guild_id} (web/api/main.py:938-1043).

Kapsam — ``get_guild_stats`` dallari pinlenir:
- tokensiz istek -> 401; yetkili olmadigi guild -> 403 (DB'ye hic gidilmez,
  ``verify_guild_access`` main.py:301-304).
- Baglanti yok (``conn`` None ya da ``conn.conn`` falsy, main.py:947-955)
  -> tum sayaclar 0, ``recent_logs=[]``, cursor hic olusturulmadan erken donus.
- Dolu veri: 3 count sorgusu sirasi db_event_logs -> admin_events -> warns;
  ``total_logs = event + admin`` (main.py:961-973), union sorgusu
  ``(guild_id, guild_id)`` parametreli.
- Bos veri: count fetchone ``{"c": 0}`` / ``None`` -> 0; union bos.
- ``recent_logs`` isleme (main.py:1012-1027): ``raw_ts`` silinir; JSON
  ``details`` dict ise username/avatar_url yalnizca bos/falsy ise details'tan
  doldurulur; ``details_text`` (details["text"]) her zaman yazilir; gecersiz
  JSON / dict-olmayan JSON / details yok -> satir aynen kalir.
- Hata dallari (main.py:1029-1035): herhangi bir execute/fetch hatasi HTTP'ye
  yansimaz (200), exception metni govdeye sizmaz, ``close()`` finally'de
  cagrilir; hata hangi sorguda ise oncesinde hesaplanmis alanlar o degeri
  korur (ozellikle 2. sorgu hatasinda ``total_logs`` hala 0'dir, 3. sorgu
  hatasinda korunur).
- ``close()`` hatasi populated yaniti etkilemez (main.py:1032-1035).

Desen: tests/test_panel_auth_api.py + tests/test_global_stats_failures.py
(``patch.object(api_main, "get_db_connection", ...)`` + ASGI client + gercek
JWT). Fark: bu handler ``await get_db_connection()`` sonucunu dogrudan conn
olarak kullanir (``async with`` YOK, main.py:946); gercek
``AsyncOracleConnection`` hem kendisini doner hem async context manager
oldugu icin fake ``_FakeDb`` de iki girisi birden destekler. Canli DB'ye
dokunulmaz.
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

import dbtools  # noqa: E402,F401  (test JWT_SECRET varsayilanini web.api.main import'undan once kurar)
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
    """Owner: verify_guild_access DB'ye hic gitmez, guild_permission='owner'."""
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[GUILD_ID])
    return {"Authorization": f"Bearer {token}"}


def _member_headers() -> dict:
    """Uye: verify_guild_access izni fake DB'den cozer (user_permission)."""
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[])
    return {"Authorization": f"Bearer {token}"}


def _kind_of(sql) -> str:
    lowered = " ".join(str(sql).lower().split())
    if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
        return "user_perm"  # verify_guild_access'in 1. sorgusu
    if "from user_current_roles" in lowered:
        return "roles"  # verify_guild_access'in 2. sorgusu
    if "union all" in lowered:  # union, tek tek tablo adlarindan ONCE kontrol edilir
        return "union"
    if "from db_event_logs" in lowered:
        return "event_count"  # 1. count (main.py:961)
    if "from admin_events" in lowered:
        return "admin_count"  # 2. count (main.py:965)
    if "from warns" in lowered:
        return "warn_count"  # 3. count (main.py:971)
    return "unknown"


class _FakeCursor:
    """stats handler + verify_guild_access sorgularini SQL'e gore yanitlar."""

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
    """Gercek AsyncOracleConnection taklidi: ``await get_db_connection()``
    dogrudan bunu doner; ``async with await ...`` da kendini __aenter__ ile verir.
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
    """``await get_db_connection()`` -> db'nin kendisini donen fabrika."""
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
}


class TestGuildStatsAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Rate-limit sayaci testler arasi tasinirsa 429 surprizi cikar.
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
        self.assertEqual(calls, [])  # verify_token, DB'den once reddeder

    async def test_forbidden_guild_returns_403_without_db(self):
        token = _make_token(allowed_guilds=[OTHER_GUILD_ID], owned_guilds=[])
        db = _FakeDb()
        res, calls = await self._get(
            db, headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(res.status_code, 403)
        # allowed_guilds kontrolu (main.py:302) DB sorgusundan once gelir.
        self.assertEqual(calls, [])

    # ------------------------------------------------------------- no-conn

    async def test_no_conn_wrapper_returns_zeros_without_cursor(self):
        """conn.conn falsy (main.py:947) -> sifirlar; cursor acilmaz, close cagrilmaz."""
        db = _FakeDb(conn=False)
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "owner"})
        self.assertEqual(db.cursor_calls, 0)
        # Erken donus try/finally oncesidir: close() henuz cagrilmadi.
        self.assertEqual(db.close_calls, 0)

    async def test_none_connection_returns_zeros(self):
        """get_db_connection'in dogrudan None donmesi de ayni erken donus."""
        res, _ = await self._get(None, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "owner"})

    async def test_member_no_conn_dependency_fallback_read(self):
        """Uye + baglantisiz DB: verify_guild_access 'read'e duser (main.py:348-349),
        handler da sifirlari doner ve guild_permission='read' echo edilir."""
        db = _FakeDb(conn=False)
        res, _ = await self._get(db, headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "read"})
        self.assertEqual(db.cursor_calls, 0)

    # ---------------------------------------------------------- dolu / bos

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
        # Sorgu sirasi ve parametreler pinlenir (owner: dependency DB'siz).
        self.assertEqual(self._kinds(db),
                         ["event_count", "admin_count", "warn_count", "union"])
        for _, params in db.executed[:3]:
            self.assertEqual(params, (GUILD_ID,))
        union_sql, union_params = db.executed[3]
        self.assertEqual(union_params, (GUILD_ID, GUILD_ID))
        self.assertIn("FETCH FIRST 6 ROWS ONLY", union_sql)
        self.assertEqual(db.close_calls, 1)  # finally (main.py:1032-1033)

    async def test_empty_db_all_zero(self):
        db = _FakeDb(event_count=0, admin_count=0, warn_count=0)
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {**ZERO_BODY, "guild_permission": "owner"})

    async def test_fetchone_none_counts_as_zero_per_query(self):
        """fetchone None olan count 0 sayilir; digerleri etkilenmez (main.py:963,967,973)."""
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
        """GET stats read seviyesinde; write'li uye de gecip 'write' echo alir
        (verify_write_access bu endpoint'e bagli degil)."""
        db = _FakeDb(user_permission="write")
        res, _ = await self._get(db, headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["guild_permission"], "write")

    # --------------------------------------------------------- recent_logs

    async def test_recent_log_details_fill_missing_username_avatar_and_text(self):
        """raw_ts silinir; details'taki username/avatar bos alanlari doldurur,
        text -> details_text yazilir (main.py:1014,1019-1024)."""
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
        self.assertEqual(entry["details"], details)  # ham details korunur
        self.assertEqual(entry["event_type"], "message_delete")

    async def test_recent_log_existing_username_avatar_preserved(self):
        """Cache'teki username/avatar falsy degilse details'a bakilmaz;
        details_text yine de text'ten yazilir (main.py:1019-1024)."""
        details = json.dumps({
            "username": "detail_user",
            "avatar_url": "https://cdn.example/detail.png",
            "text": "uyari verildi",
        })
        row = _union_row(details=details)  # username/avatar dolu geliyor
        db = _FakeDb(union_rows=[row])
        res, _ = await self._get(db, headers=_owner_headers())
        [entry] = res.json()["recent_logs"]
        self.assertEqual(entry["username"], "cached_user")
        self.assertEqual(entry["avatar_url"], "https://cdn.example/avatar.png")
        self.assertEqual(entry["details_text"], "uyari verildi")

    async def test_recent_log_unparseable_or_non_dict_details_left_unchanged(self):
        """Gecersiz JSON, dict-olmayan JSON, details None ve text'siz dict:
        hicbir alan eklenmez; raw_ts yine de silinir (main.py:1016-1026)."""
        rows = [
            _union_row(id=1, details="{bozuk json"),
            _union_row(id=2, details=json.dumps(["liste", 1])),
            _union_row(id=3, details=None),
            _union_row(id=4, details=json.dumps({"username": "sadece_user"})),
            _union_row(id=5, details=""),  # falsy: json.loads hic cagrilmaz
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
        # text'siz dict yine de bos username'i doldurur (main.py:1019).
        self.assertEqual(entries[3]["username"], "cached_user")

    async def test_recent_log_text_only_details_adds_details_text(self):
        """details'in yalnizca text alani varsa details_text eklenir,
        username/avatar'a dokunulmaz."""
        row = _union_row(details=json.dumps({"text": "rol verildi"}),
                         username="", avatar_url="")
        db = _FakeDb(union_rows=[row])
        res, _ = await self._get(db, headers=_owner_headers())
        [entry] = res.json()["recent_logs"]
        self.assertEqual(entry["details_text"], "rol verildi")
        self.assertEqual(entry["username"], "")
        self.assertEqual(entry["avatar_url"], "")

    # ------------------------------------------------------------ hata dallari

    async def _assert_error_case(self, db, expected):
        res, _ = await self._get(db, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)  # hata HTTP'ye yayilmaz
        self.assertNotIn(SECRET, res.text)  # exception metni govdeye sizmaz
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
        self.assertEqual(self._kinds(db), ["event_count"])  # devam sorgusu yok
        self.assertEqual(db.close_calls, 1)  # finally (main.py:1031-1033)

    async def test_second_count_error_total_logs_stays_zero(self):
        """2. sorgu hatasi: total_logs henuz hesaplanmadigi icin 0 kalir
        (main.py:969 atamasi 2. sorgudan sonra); warns sorgusu calismaz."""
        db = _FakeDb(error_kinds={"admin_count"})
        await self._assert_error_case(
            db, {"total_logs": 0, "total_admin_actions": 0,
                 "total_warns": 0, "recent_logs": []})
        self.assertEqual(self._kinds(db), ["event_count", "admin_count"])

    async def test_third_count_error_keeps_total_logs(self):
        """3. sorgu (warns) hatasi: onceden hesaplanmis total_logs korunur,
        union sorgusu calismaz."""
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
        """finally'deki close() hatasi yutulur (main.py:1032-1035); yanit tam doner."""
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
