"""Join auto-role settings API tests (flow12-autorole).

GET+PUT /api/settings/auto-role/{guild}. Storage is the existing
guild_auto_role row via Database.get/set_guild_auto_role (the same
helpers the Discord f.setup -> Role Menu panel saves with and the
on_member_join listener reads; no new schema). PUT is a full replace:
empty/null role_id clears (NULL = off). Pattern:
tests/test_settings_join_verification_api.py -- real JWT + fake auth
connection + stateful fake shared_db, so PUT -> GET truly round-trips.
No live DB is touched.
"""

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import httpx
import jwt

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (sets up the test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
OTHER_GUILD_ID = "111000111000111000"
USER_ID = "111222333444555666"

WRITE_REQUIRED_DETAIL = "You do not have write permission to perform this action."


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


def _member_headers(*, allowed_guilds=(GUILD_ID,)) -> dict:
    token = _make_token(allowed_guilds=list(allowed_guilds))
    return {"Authorization": f"Bearer {token}"}


def _norm(sql) -> str:
    return " ".join(str(sql).lower().split())


class _FakeAuthCursor:
    """panel_access lookups for verify_guild_access (welcome-test pattern)."""

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        lowered = _norm(sql)
        if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
            self._kind = "user_perm"
        elif "from user_current_roles" in lowered:
            self._kind = "roles"
        elif "from panel_access_controls" in lowered and "target_type = 'role'" in lowered:
            self._kind = "role_perms"
        else:
            self._kind = "other"

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        return None

    async def fetchall(self):
        if self._kind == "roles":
            return [{"role_id": r} for r in self._db.user_roles]
        if self._kind == "role_perms":
            return [{"permission_level": p} for p in self._db.role_permissions]
        return []


class _FakeAuthConn:
    """Connection object + async context manager (verify_guild_access)."""

    def __init__(self, *, user_permission=None, user_roles=(), role_permissions=()):
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.conn = object()  # verify_guild_access checks for `conn.conn` existence

    def cursor(self):
        return _FakeAuthCursor(self)

    async def close(self):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        await self.close()
        return False


class _FakeSharedDb:
    """Stateful stand-in for Database's guild auto-role accessors."""

    def __init__(self, rows=None):
        self.rows: dict[str, str | None] = {
            str(g): (str(r) if r is not None else None) for g, r in (rows or {}).items()
        }

    async def get_guild_auto_role(self, guild_id):
        return self.rows.get(str(guild_id))

    async def set_guild_auto_role(self, guild_id, role_id) -> None:
        self.rows[str(guild_id)] = str(role_id) if role_id is not None else None


class TestSettingsAutoRoleAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    def _patch_all(self, shared_db, auth_db=None):
        async def _get_db_connection(*a, **kw):
            return auth_db if auth_db is not None else _FakeAuthConn()

        return (
            patch.object(api_main, "get_db_connection", _get_db_connection),
            patch.object(api_main, "shared_db", shared_db),
            patch.object(api_main, "_ensure_shared_db_pool", AsyncMock(return_value=None)),
        )

    async def _get(self, headers, guild_id=GUILD_ID):
        return await self.client.get(
            f"/api/settings/auto-role/{guild_id}", headers=headers)

    async def _put(self, headers, body, guild_id=GUILD_ID):
        return await self.client.put(
            f"/api/settings/auto-role/{guild_id}", json=body, headers=headers)

    # ------------------------------------------------------------------ 401

    async def test_missing_token_401_on_both(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            get_res = await self._get({})
            put_res = await self._put({}, {"role_id": "123"})
        self.assertEqual(get_res.status_code, 401)
        self.assertEqual(put_res.status_code, 401)
        self.assertEqual(shared.rows, {})

    # ------------------------------------------------------------- defaults

    async def test_get_unset_defaults(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {
            "guild_id": GUILD_ID, "enabled": False, "role_id": None,
        })

    async def test_get_stored_role(self):
        shared = _FakeSharedDb(rows={GUILD_ID: "987654321"})
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {
            "guild_id": GUILD_ID, "enabled": True, "role_id": "987654321",
        })

    # ------------------------------------------------------------ round-trip

    async def test_put_get_roundtrip(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            put_res = await self._put(_owner_headers(), {"role_id": "987654321"})
            get_res = await self._get(_owner_headers())
        expected = {"guild_id": GUILD_ID, "enabled": True, "role_id": "987654321"}
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.json(), expected)
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.json(), expected)
        self.assertEqual(shared.rows[GUILD_ID], "987654321")

    async def test_put_replaces_stored_role(self):
        shared = _FakeSharedDb(rows={GUILD_ID: "111"})
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            put_res = await self._put(_owner_headers(), {"role_id": "222"})
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.json()["role_id"], "222")
        self.assertEqual(shared.rows[GUILD_ID], "222")

    async def test_clear_with_empty_string(self):
        shared = _FakeSharedDb(rows={GUILD_ID: "987654321"})
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            put_res = await self._put(_owner_headers(), {"role_id": ""})
            get_res = await self._get(_owner_headers())
        expected = {"guild_id": GUILD_ID, "enabled": False, "role_id": None}
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.json(), expected)
        self.assertEqual(get_res.json(), expected)
        self.assertIsNone(shared.rows[GUILD_ID])

    async def test_clear_with_null_and_missing_field(self):
        shared = _FakeSharedDb(rows={GUILD_ID: "987654321"})
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            null_res = await self._put(_owner_headers(), {"role_id": None})
            self.assertEqual(null_res.json()["role_id"], None)
            shared.rows[GUILD_ID] = "987654321"
            empty_res = await self._put(_owner_headers(), {})
        self.assertEqual(empty_res.status_code, 200)
        self.assertEqual(empty_res.json(), {
            "guild_id": GUILD_ID, "enabled": False, "role_id": None,
        })
        self.assertIsNone(shared.rows[GUILD_ID])

    async def test_mention_form_accepted(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            put_res = await self._put(_owner_headers(), {"role_id": "<@&987654321>"})
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.json()["role_id"], "987654321")
        self.assertEqual(shared.rows[GUILD_ID], "987654321")

    # --------------------------------------------------------------- 403s

    async def test_read_member_can_get_but_put_forbidden(self):
        shared = _FakeSharedDb(rows={GUILD_ID: "123"})
        auth = _FakeAuthConn(user_permission="read")
        p1, p2, p3 = self._patch_all(shared, auth)
        with p1, p2, p3:
            get_res = await self._get(_member_headers())
            put_res = await self._put(_member_headers(), {"role_id": "999"})
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(put_res.status_code, 403)
        self.assertEqual(put_res.json().get("detail"), WRITE_REQUIRED_DETAIL)
        self.assertEqual(shared.rows[GUILD_ID], "123")

    async def test_other_guild_token_forbidden(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            get_res = await self._get(_member_headers(allowed_guilds=[OTHER_GUILD_ID]))
            put_res = await self._put(
                _member_headers(allowed_guilds=[OTHER_GUILD_ID]), {"role_id": "1"})
        self.assertEqual(get_res.status_code, 403)
        self.assertEqual(put_res.status_code, 403)
        self.assertEqual(shared.rows, {})

    # ----------------------------------------------------------- validation

    async def test_invalid_role_id_400(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._put(_owner_headers(), {"role_id": "rol-degil"})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(shared.rows, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
