"""verify_guild_access yetki çözümleme matrisi testleri (web/api/main.py:300-351).

Kapsam: owner kısa devresi ile ``panel_access_controls`` user->role çözümlemesinin
rol yolu. ``tests/test_panel_auth_api.py`` rol yolunu hiç çalıştırmaz
(``user_roles``/``role_permissions`` orada hiç set edilmez); bu dosya o boşluğu
doldurur ve MEVCUT davranışı pinler — üretim davranışı değiştirilmez:

- owner (``owned_guilds``) -> ``"owner"``, DB factory hiç çağrılmaz.
- user perm ``write`` + rol perm ``read`` -> ``"write"``.
- user perm ``read`` + rol perm ``write`` -> ``"read"`` (main.py:339-342 ``elif``
  precedence'i: user satırı varsa rol hiç dikkate alınmaz; bu kasıtlı olarak
  pinlenir, "en yüksek yetki" iyileştirmesi ayrı bir iştir).
- roller {read, write} (user perm yok) -> ``"write"``.
- rol perm ``read`` (user perm yok) -> ``"read"``.
- hiç perm/rol yok -> ``"read"`` (varsayılan).
- bağlantısız DB -> ``"read"``.
- 2. sorguda (``user_current_roles``) DB hatası -> ``"read"``
  (1. sorguda bulunmuş ``write`` bile fallback'te düşer).

Desen: ``tests/test_panel_auth_api.py`` (_FakeDb/_FakeCursor + patch.object ile
``get_db_connection``). Canlı DB'ye dokunulmaz; fonksiyon doğrudan çağrılır.
"""

import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (test JWT_SECRET varsayılanını web.api.main import'undan önce kurar)
from web.api import main as api_main  # noqa: E402

GUILD_ID = "999888777666555444"
USER_ID = "111222333444555666"
ROLE_READ = "222333444555666777"
ROLE_WRITE = "333444555666777888"


def _payload(*, owned=False) -> dict:
    return {
        "user_id": USER_ID,
        "allowed_guilds": [GUILD_ID],
        "owned_guilds": [GUILD_ID] if owned else [],
    }


class _FakeCursor:
    """verify_guild_access'in üç sorgusunu SQL'e göre yanıtlar."""

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = " ".join(str(sql).lower().split())
        if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
            self._kind = "user_perm"  # 1. sorgu (main.py:319)
        elif "from user_current_roles" in lowered:
            self._kind = "roles"  # 2. sorgu (main.py:323)
        elif "from panel_access_controls" in lowered and "target_type = 'role'" in lowered:
            self._kind = "role_perms"  # 3. sorgu (main.py:329)
        else:
            self._kind = "other"
        if self._kind == self._db.fail_on:
            raise RuntimeError("SECRET_DB_DOWN")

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
    """conn=None ise bağlantısız DB taklidi (main.py:314 ``conn.conn`` kontrolü).

    ``fail_on``: hangi sorgu türünde execute hata fırlatır ("user_perm" /
    "roles" / "role_perms").
    """

    def __init__(self, *, conn=True, user_permission=None, user_roles=(),
                 role_permissions=(), fail_on=None):
        self.conn = object() if conn else None
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.fail_on = fail_on
        self.executed = []

    def cursor(self):
        return _FakeCursor(self)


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


def _norm(sql) -> str:
    return " ".join(str(sql).lower().split())


class TestVerifyGuildAccessMatrix(unittest.IsolatedAsyncioTestCase):
    async def _resolve(self, db, payload):
        calls = []
        with patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(db, calls)):
            result = await api_main.verify_guild_access(GUILD_ID, payload=payload)
        return result, calls

    async def test_owner_short_circuits_without_db_factory_call(self):
        db = _FakeDb(user_permission="read", user_roles=(ROLE_READ,),
                     role_permissions=("read",))
        factory = AsyncMock(return_value=_FakeDbCtx(db))
        payload = _payload(owned=True)
        with patch.object(api_main, "get_db_connection", factory):
            result = await api_main.verify_guild_access(GUILD_ID, payload=payload)
        self.assertEqual(result["guild_permission"], "owner")
        factory.assert_not_called()
        self.assertEqual(db.executed, [])

    async def test_user_write_beats_role_read(self):
        db = _FakeDb(user_permission="write", user_roles=(ROLE_READ,),
                     role_permissions=("read",))
        result, calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "write")
        self.assertEqual(len(calls), 1)
        # Rol sorgusu da çalışır (çözümleme sırası main.py:319-335); ancak
        # sonuç için user perm kazanır (main.py:339-342).
        self.assertEqual(len(db.executed), 3)
        role_sql, role_params = db.executed[2]
        self.assertIn("target_type = 'role'", _norm(role_sql))
        self.assertEqual(list(role_params), [GUILD_ID, ROLE_READ])

    async def test_user_read_pins_elif_precedence_over_role_write(self):
        """PIN: user satırı 'read' ise roldeki 'write' dikkate alınmaz (elif, main.py:341).

        Bu, "en yüksek yetki kazanır" beklentisinin aksine mevcut davranıştır;
        davranış değişikliği ayrı bir iş olarak ele alınmalıdır.
        """
        db = _FakeDb(user_permission="read", user_roles=(ROLE_WRITE,),
                     role_permissions=("write",))
        result, _calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "read")

    async def test_roles_read_and_write_resolve_to_write(self):
        db = _FakeDb(user_roles=(ROLE_READ, ROLE_WRITE),
                     role_permissions=("read", "write"))
        result, _calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "write")  # main.py:332-333
        role_sql, role_params = db.executed[2]
        self.assertIn("target_id in (?,?)", _norm(role_sql))
        self.assertEqual(list(role_params), [GUILD_ID, ROLE_READ, ROLE_WRITE])

    async def test_role_read_resolves_to_read_via_role_query(self):
        db = _FakeDb(user_roles=(ROLE_READ,), role_permissions=("read",))
        result, _calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "read")
        # 'read' varsayılanla da aynı değer; rol sorgusunun gerçekten
        # çalıştığını ayrıca pinle (yoksa test yanlışlıkla da geçerdi).
        self.assertEqual(len(db.executed), 3)
        self.assertIn("target_type = 'role'", _norm(db.executed[2][0]))

    async def test_no_permission_and_no_roles_defaults_to_read(self):
        db = _FakeDb()
        result, _calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "read")  # main.py:338
        # Rol yoksa 3. sorgu atlanır (main.py:327 `if user_roles:`).
        self.assertEqual(len(db.executed), 2)
        self.assertIn("from user_current_roles", _norm(db.executed[1][0]))

    async def test_no_db_connection_defaults_to_read(self):
        db = _FakeDb(conn=False, user_permission="write",
                     user_roles=(ROLE_WRITE,), role_permissions=("write",))
        result, calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "read")  # main.py:348-349
        self.assertEqual(len(calls), 1)
        self.assertEqual(db.executed, [])

    async def test_second_query_db_error_falls_back_to_read(self):
        """2. sorgu (user_current_roles) patlarsa 1. sorgudaki 'write' bile düşer."""
        db = _FakeDb(user_permission="write", user_roles=(ROLE_WRITE,),
                     role_permissions=("write",), fail_on="roles")
        result, _calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "read")  # main.py:345-347
        # 1. sorgu başarılı, 2. sorguda hata; rol-perm sorgusuna ulaşılmaz.
        self.assertEqual(len(db.executed), 2)
        self.assertIn("from user_current_roles", _norm(db.executed[1][0]))


if __name__ == "__main__":
    unittest.main()
