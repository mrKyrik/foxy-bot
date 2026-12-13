"""GET /api/commands/{guild_id} davranis testleri (web/api/main.py:1796-1822).

Kapsam (urun kodu degismez, mevcut sozlesme pinlenir):
- DB baglantisi yoksa (``conn`` None veya ``conn.conn`` None) -> 200 ile
  bos sema ``{"permissions": [], "categories": {}}`` (:1799-1800);
  POST kardeslerinden farkli olarak 500 firlatmaz.
- Normal yol: ``command_permissions`` satirlari oldugu gibi doner
  (:1802-1803); ``bot_commands_registry`` satirlari kategoriye gore
  gruplanir, her oge ``{name, desc, default_access}`` seklindedir
  (:1808-1818). ``default_access`` anahtari yoksa ``'public'`` fallback'i
  (:1817) vardir; acikca yazilan deger (orn. ``'owner'``, ``None``) korunur.
- Registry sorgusu/cevrim hatasi -> ``categories = {}`` ama permissions
  yine doner (:1819-1820); yarim islenmis kategoriler de dusurulur.
- Yetki: tokensiz -> 401, ``allowed_guilds`` disi guild -> 403
  (``verify_guild_access`` :300-304). GET, ``verify_write_access``
  gerektirmez; read yetkili uye de 200 alir (yazma kapisindan farki).

Not: Bot tarafindaki ``bot.tree.get_commands()`` (discord.py komut agaci)
bu HTTP endpointi degildir; bu dosya yalniz web GET yolunu kapsar.

Desen: tests/test_commands_write_api.py / tests/test_panel_auth_api.py
(gercek JWT + fake DB patch). Canli DB'ye dokunulmaz;
``get_db_connection`` fake fabrika ile patch'lenir.
Dashboard tuketicisi: web/dashboard/src/pages/CommandManagementPage.jsx:143
(``data.permissions``, ``data.categories`` ve ogelerdeki
``name/desc/default_access`` alanlarini bekler).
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

import dbtools  # noqa: E402  (test JWT_SECRET varsayilanini web.api.main import'undan once kurar)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
OTHER_GUILD_ID = "111111111111111111"
USER_ID = "111222333444555666"
ROLE_A = "333444555666777888"

PERM_ROW = {
    "id": 7,
    "guild_id": GUILD_ID,
    "command_name": "ping",
    "is_enabled": 1,
    "allowed_roles": '["333444555666777888"]',
}


def _make_token(*, owned=False, allowed_guilds=(GUILD_ID,)) -> str:
    payload = {
        "type": "access",
        "user_id": USER_ID,
        "allowed_guilds": list(allowed_guilds),
        "owned_guilds": [GUILD_ID] if owned else [],
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _owner_headers() -> dict:
    return {"Authorization": f"Bearer {_make_token(owned=True)}"}


def _member_headers() -> dict:
    """Owner olmayan uye; seviyeyi fake DB'deki user_permission belirler."""
    return {"Authorization": f"Bearer {_make_token()}"}


class _FakeCursor:
    """verify_guild_access + get_commands sorgularini SQL'e gore yanitlar."""

    def __init__(self, db):
        self._db = db
        self._kind = None
        self.rowcount = 1

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = " ".join(str(sql).lower().split())
        if self._db.registry_error and "from bot_commands_registry" in lowered:
            raise RuntimeError("registry patladi (fake)")
        if "from bot_commands_registry" in lowered:
            self._kind = "registry"
        elif ("from panel_access_controls" in lowered
              and "target_type = 'user'" in lowered):
            self._kind = "user_perm"  # verify_guild_access'in 1. sorgusu
        elif "from user_current_roles" in lowered:
            self._kind = "roles"  # verify_guild_access'in 2. sorgusu
        elif "from panel_access_controls" in lowered:
            self._kind = "role_perms"
        elif "from command_permissions" in lowered:
            self._kind = "perms"
        else:
            self._kind = "other"

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        return None

    async def fetchall(self):
        if self._kind == "perms":
            return list(self._db.perms)
        if self._kind == "registry":
            return list(self._db.registry_rows)
        if self._kind == "roles":
            return [{"role_id": r} for r in self._db.user_roles]
        return []


class _FakeDb:
    """``conn`` False ise baglantisiz DB taklidi (``conn.conn`` None).

    ``yield_none`` True ise baglam ``None`` verir (handler'daki
    ``not conn`` operandini pinlemek icin).
    """

    def __init__(self, *, conn=True, yield_none=False, perms=(),
                 registry_rows=(), registry_error=False,
                 user_permission=None, user_roles=()):
        self.conn = object() if conn else None
        self.yield_none = yield_none
        self.perms = list(perms)
        self.registry_rows = list(registry_rows)
        self.registry_error = registry_error
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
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
        return None if self._db.yield_none else self._db

    async def __aexit__(self, *a):
        return False


def _fake_connection_factory(db, calls):
    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return _FakeDbCtx(db)

    return _get_db_connection


def _executed(db, *keywords):
    return [(sql, params) for sql, params in db.executed
            if any(k in str(sql).lower() for k in keywords)]


class TestCommandsGetAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _get(self, db, headers=None, guild_id=GUILD_ID):
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            res = await self.client.get(
                f"/api/commands/{guild_id}",
                headers=headers if headers is not None else _owner_headers())
        return res, calls

    # ------------------------------------------------------------- yetki

    async def test_missing_token_returns_401(self):
        res, calls = await self._get(_FakeDb(), headers={})
        self.assertEqual(res.status_code, 401)
        self.assertEqual(calls, [])  # handler govdesine hic inilmedi

    async def test_wrong_guild_returns_403(self):
        db = _FakeDb()
        headers = {"Authorization": f"Bearer {_make_token(allowed_guilds=(OTHER_GUILD_ID,))}"}
        res, calls = await self._get(db, headers=headers)
        self.assertEqual(res.status_code, 403)
        # Red, DB sorgusundan once (verify_guild_access allowed_guilds kontrolu).
        self.assertEqual(calls, [])

    async def test_read_member_can_get(self):
        """GET yalniz verify_guild_access ister; write kapisi yoktur.

        POST kardesleri read uyeye 403 verirken (verify_write_access)
        GET read uye icin 200 donmelidir.
        """
        db = _FakeDb(user_permission="read", perms=[PERM_ROW])
        res, _ = await self._get(db, headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["permissions"], [PERM_ROW])

    # ------------------------------------------------------- baglanti yok

    async def test_no_connection_returns_empty_schema(self):
        """conn.conn None -> 200 + bos sema (POST'lardaki 500'un aksine)."""
        db = _FakeDb(conn=False, perms=[PERM_ROW], registry_rows=[
            {"command_name": "ping", "category": "Genel",
             "description": "", "default_access": "public"},
        ])
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"permissions": [], "categories": {}})
        self.assertEqual(db.executed, [])  # erken donus, hic sorgu yok

    async def test_none_connection_object_returns_empty_schema(self):
        """Baglamin kendisi None ise de ayni bos sema doner (``not conn``)."""
        db = _FakeDb(yield_none=True, perms=[PERM_ROW])
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"permissions": [], "categories": {}})

    # --------------------------------------------------------- normal yol

    async def test_category_grouping_and_fields(self):
        registry_rows = [
            {"command_name": "ping", "category": "Genel",
             "description": "Pong yaniti", "default_access": "public"},
            {"command_name": "kick", "category": "Moderasyon",
             "description": "Uyeyi at", "default_access": "owner"},
            {"command_name": "rank", "category": "Genel",
             "description": "Seviye karti", "default_access": "public"},
        ]
        db = _FakeDb(perms=[PERM_ROW], registry_rows=registry_rows)
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        data = res.json()

        # permissions oldugu gibi gecer (dashboard :174/:188 eslestirmesi).
        self.assertEqual(data["permissions"], [PERM_ROW])

        # Kategori gruplama: ilk gorulen kategori sirasi korunur.
        self.assertEqual(list(data["categories"].keys()),
                         ["Genel", "Moderasyon"])
        self.assertEqual(data["categories"]["Genel"], [
            {"name": "ping", "desc": "Pong yaniti",
             "default_access": "public"},
            {"name": "rank", "desc": "Seviye karti",
             "default_access": "public"},
        ])
        self.assertEqual(data["categories"]["Moderasyon"], [
            {"name": "kick", "desc": "Uyeyi at", "default_access": "owner"},
        ])

        # Sorgular dogru parametrelerle: perms guild'e filtreli, registry tumu.
        perm_queries = _executed(db, "from command_permissions")
        self.assertEqual(len(perm_queries), 1)
        self.assertEqual(perm_queries[0][1], (GUILD_ID,))
        self.assertEqual(len(_executed(db, "from bot_commands_registry")), 1)

    async def test_empty_registry_keeps_permissions(self):
        db = _FakeDb(perms=[PERM_ROW], registry_rows=[])
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(),
                         {"permissions": [PERM_ROW], "categories": {}})

    async def test_empty_permissions_and_registry(self):
        res, _ = await self._get(_FakeDb())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"permissions": [], "categories": {}})

    # -------------------------------------------------- default_access

    async def test_default_access_fallback_public_when_key_missing(self):
        """Satirda default_access anahtari yoksa 'public' (:1817)."""
        db = _FakeDb(registry_rows=[
            {"command_name": "ping", "category": "Genel",
             "description": "Pong yaniti"},  # default_access yok
        ])
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["categories"], {
            "Genel": [{"name": "ping", "desc": "Pong yaniti",
                       "default_access": "public"}],
        })

    async def test_default_access_explicit_values_preserved(self):
        """Anahtar varsa .get fallback'i calismaz: owner ve None korunur.

        None durumu ayrica pinlenir: DB'de NULL ise 'public'e cevrilmez
        (sadece eksik anahtar fallback alir).
        """
        db = _FakeDb(registry_rows=[
            {"command_name": "kick", "category": "Moderasyon",
             "description": "Uyeyi at", "default_access": "owner"},
            {"command_name": "ban", "category": "Moderasyon",
             "description": "Uyeyi yasakla", "default_access": None},
        ])
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        cats = res.json()["categories"]["Moderasyon"]
        self.assertEqual(cats[0]["default_access"], "owner")
        self.assertIsNone(cats[1]["default_access"])

    # ---------------------------------------------------- registry hatasi

    async def test_registry_error_returns_only_permissions(self):
        """Registry sorgusu patlarsa 500 yok: yalniz permissions (:1819-1820)."""
        db = _FakeDb(perms=[PERM_ROW], registry_error=True, registry_rows=[
            {"command_name": "ping", "category": "Genel",
             "description": "Pong yaniti", "default_access": "public"},
        ])
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(),
                         {"permissions": [PERM_ROW], "categories": {}})
        # Iki sorgu da denenmis: once permissions, sonra registry.
        self.assertEqual(len(_executed(db, "from command_permissions")), 1)
        self.assertEqual(len(_executed(db, "from bot_commands_registry")), 1)

    async def test_malformed_registry_row_discards_all_categories(self):
        """Cevrim ortasinda hata olursa yarim kategoriler de atilir.

        Ikinci satirda 'category' eksik -> KeyError try bloguna duser ve
        o noktaya kadar islenen ilk kategori de dahil {} doner.
        """
        db = _FakeDb(perms=[PERM_ROW], registry_rows=[
            {"command_name": "ping", "category": "Genel",
             "description": "Pong yaniti", "default_access": "public"},
            {"command_name": "bozuk", "description": "Kategorisiz"},
        ])
        res, _ = await self._get(db)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(),
                         {"permissions": [PERM_ROW], "categories": {}})


if __name__ == "__main__":
    unittest.main()
