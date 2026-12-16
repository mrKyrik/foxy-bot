"""Tests for the verify_guild_access permission-resolution matrix (web/api/main.py:300-351).

Scope: the owner short-circuit and the role path of the ``panel_access_controls``
user->role resolution. ``tests/test_panel_auth_api.py`` never exercises the role
path (``user_roles``/``role_permissions`` are never set there); this file fills
that gap and pins the CURRENT behavior — production behavior is not changed:

- owner (``owned_guilds``) -> ``"owner"``, the DB factory is never called.
- user perm ``write`` + role perm ``read`` -> ``"write"``.
- user perm ``read`` + role perm ``write`` -> ``"write"`` (flow13-panelperm C4:
  highest-wins across user+role rows, write > read; previously the ``elif``
  made the user row win outright and this case resolved to ``"read"`` —
  behavior change pinned deliberately, see the C4 note in the test below).
- roles {read, write} (no user perm) -> ``"write"``.
- role perm ``read`` (no user perm) -> ``"read"``.
- no perm/role at all -> ``"read"`` (the default).
- disconnected DB -> ``"read"``.
- DB error on the 2nd query (``user_current_roles``) -> ``"read"``
  (even a ``write`` found by the 1st query falls away in the fallback).

Pattern: ``tests/test_panel_auth_api.py`` (_FakeDb/_FakeCursor + patch.object
for ``get_db_connection``). No live DB is touched; the function is called directly.
"""

import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (sets the test JWT_SECRET default before importing web.api.main)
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
    """Answers verify_guild_access's three queries based on the SQL."""

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = " ".join(str(sql).lower().split())
        if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
            self._kind = "user_perm"  # 1st query (main.py:319)
        elif "from user_current_roles" in lowered:
            self._kind = "roles"  # 2nd query (main.py:323)
        elif "from panel_access_controls" in lowered and "target_type = 'role'" in lowered:
            self._kind = "role_perms"  # 3rd query (main.py:329)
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
    """If conn=None, a fake of a disconnected DB (main.py:314 ``conn.conn`` check).

    ``fail_on``: which query kind execute raises an error on ("user_perm" /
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
    """Factory returning an async context manager from ``await get_db_connection()``."""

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
        # The role query also runs (resolution order main.py:319-335); but
        # for the result the user perm wins (main.py:339-342).
        self.assertEqual(len(db.executed), 3)
        role_sql, role_params = db.executed[2]
        self.assertIn("target_type = 'role'", _norm(role_sql))
        self.assertEqual(list(role_params), [GUILD_ID, ROLE_READ])

    async def test_user_read_role_write_highest_wins(self):
        """C4 (flow13-panelperm): highest-wins across user+role rows.

        BEFORE (elif precedence): user 'read' + role 'write' -> 'read'
        (user row won outright, role ignored). AFTER: 'write' — a write
        in either row beats read in the other. Behavior change is
        deliberate; this test pins the new matrix cell.
        """
        db = _FakeDb(user_permission="read", user_roles=(ROLE_WRITE,),
                     role_permissions=("write",))
        result, _calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "write")

    async def test_user_read_no_role_stays_read(self):
        """Highest-wins must not invent write: user 'read' alone -> 'read'."""
        db = _FakeDb(user_permission="read")
        result, _calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "read")

    async def test_user_write_no_role_stays_write(self):
        """User 'write' alone -> 'write' (regression guard for C4 rewrite)."""
        db = _FakeDb(user_permission="write")
        result, _calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "write")

    async def test_user_read_role_read_stays_read(self):
        """User 'read' + role 'read' -> 'read' (no write anywhere)."""
        db = _FakeDb(user_permission="read", user_roles=(ROLE_READ,),
                     role_permissions=("read",))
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
        # 'read' has the same value as the default; also pin that the role
        # query really runs (otherwise the test would pass accidentally too).
        self.assertEqual(len(db.executed), 3)
        self.assertIn("target_type = 'role'", _norm(db.executed[2][0]))

    async def test_no_permission_and_no_roles_defaults_to_read(self):
        db = _FakeDb()
        result, _calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "read")  # main.py:338
        # If there are no roles, the 3rd query is skipped (main.py:327 `if user_roles:`).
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
        """If the 2nd query (user_current_roles) blows up, even the 'write' from the 1st query falls away."""
        db = _FakeDb(user_permission="write", user_roles=(ROLE_WRITE,),
                     role_permissions=("write",), fail_on="roles")
        result, _calls = await self._resolve(db, _payload())
        self.assertEqual(result["guild_permission"], "read")  # main.py:345-347
        # 1st query succeeds, error on the 2nd query; the role-perm query is never reached.
        self.assertEqual(len(db.executed), 2)
        self.assertIn("from user_current_roles", _norm(db.executed[1][0]))


if __name__ == "__main__":
    unittest.main()
