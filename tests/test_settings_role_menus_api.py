"""Role-menus settings API tests (flow12-rolemenuweb).

GET /api/settings/role-menus/{guild}. Read-only mirror of the role
menus the bot posts in Discord (f.setup -> Role Menu): storage is
the existing role_menus + role_menu_roles rows via
Database.list_role_menus (which delegates to the canonical
get_role_menu, menu_mode column). No name column exists, so the
payload surfaces name=None. Publishing from the web is covered
separately (bot-mediated queue, tests/test_role_menu_web_publish_api.py).
Pattern:
tests/test_settings_giveaways_api.py (real JWT + fake auth
connection + fake shared_db); no live DB is touched.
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
    """panel_access lookups for verify_guild_access (giveaways-test pattern)."""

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


# Fixture in the get_role_menu dict shape, deliberately including
# another guild's menu (the fake filters by guild exactly like the
# real list_role_menus accessor does) and both mode values.
FIXTURE = [
    {
        "menu_id": "m-buttons", "guild_id": GUILD_ID, "channel_id": "555",
        "message_id": "777", "mode": "buttons", "menu_mode": "buttons",
        "role_ids": ["41"],
    },
    {
        "menu_id": "m-other", "guild_id": OTHER_GUILD_ID, "channel_id": "666",
        "message_id": "888", "mode": "select", "menu_mode": "select",
        "role_ids": ["99"],
    },
    {
        "menu_id": "m-select", "guild_id": GUILD_ID, "channel_id": None,
        "message_id": None, "mode": "select", "menu_mode": "select",
        "role_ids": ["41", "42"],
    },
]

EXPECTED_MENUS = [
    {
        "menu_id": "m-buttons", "name": None, "mode": "buttons",
        "menu_mode": "buttons", "role_ids": ["41"], "message_id": "777",
        "channel_id": "555", "guild_id": GUILD_ID,
    },
    {
        "menu_id": "m-select", "name": None, "mode": "select",
        "menu_mode": "select", "role_ids": ["41", "42"], "message_id": None,
        "channel_id": None, "guild_id": GUILD_ID,
    },
]


class _FakeSharedDb:
    """Stand-in for Database.list_role_menus (guild-filtered, by menu_id)."""

    def __init__(self, rows=None):
        self.rows = list(rows or [])
        self.list_guild_ids = []

    async def list_role_menus(self, guild_id):
        self.list_guild_ids.append(str(guild_id))
        return sorted(
            (dict(r) for r in self.rows if str(r["guild_id"]) == str(guild_id)),
            key=lambda r: r["menu_id"],
        )


class TestSettingsRoleMenusAPI(unittest.IsolatedAsyncioTestCase):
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
            f"/api/settings/role-menus/{guild_id}", headers=headers)

    # ------------------------------------------------------------------ 401

    async def test_missing_token_401(self):
        shared = _FakeSharedDb(FIXTURE)
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._get({})
        self.assertEqual(res.status_code, 401)
        self.assertEqual(shared.list_guild_ids, [])

    # --------------------------------------------------------------- happy

    async def test_lists_only_this_guilds_menus_as_stored(self):
        shared = _FakeSharedDb(FIXTURE)
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "menus": EXPECTED_MENUS,
                                      "web_publish_enabled": api_main._role_menu_web_publish_enabled()})
        self.assertEqual(shared.list_guild_ids, [GUILD_ID])

    async def test_empty_when_no_menus(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "menus": [],
                                      "web_publish_enabled": api_main._role_menu_web_publish_enabled()})

    async def test_web_publish_gate_flag_reflects_env(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3, patch.dict(os.environ, {"FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED": ""}):
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertIs(res.json()["web_publish_enabled"], False)
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3, patch.dict(os.environ, {"FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED": "1"}):
            res = await self._get(_owner_headers())
        self.assertIs(res.json()["web_publish_enabled"], True)

    async def test_read_member_can_get(self):
        # Read-gating: verify_guild_access only (no write required),
        # so an explicit "read" panel grant may list the menus.
        shared = _FakeSharedDb(FIXTURE)
        auth = _FakeAuthConn(user_permission="read")
        p1, p2, p3 = self._patch_all(shared, auth)
        with p1, p2, p3:
            res = await self._get(_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["menus"], EXPECTED_MENUS)

    # ------------------------------------------------------------------ 403

    async def test_other_guild_token_forbidden(self):
        shared = _FakeSharedDb(FIXTURE)
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._get(_member_headers(allowed_guilds=[OTHER_GUILD_ID]))
        self.assertEqual(res.status_code, 403)
        self.assertEqual(shared.list_guild_ids, [])

    async def test_isolation_other_guild_menu_never_leaks(self):
        shared = _FakeSharedDb(FIXTURE)
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        ids = [m["menu_id"] for m in res.json()["menus"]]
        self.assertNotIn("m-other", ids)
        self.assertEqual(
            [m["guild_id"] for m in res.json()["menus"]], [GUILD_ID, GUILD_ID])

    # ------------------------------------------------------------ no writes

    async def test_no_write_route_exists(self):
        # The bare collection URL stays GET-only; the bot-mediated
        # publish lives at .../publish (see the publish API tests).
        shared = _FakeSharedDb(FIXTURE)
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            for method in ("post", "put", "delete", "patch"):
                kwargs = {} if method == "delete" else {"json": {}}
                res = await getattr(self.client, method)(
                    f"/api/settings/role-menus/{GUILD_ID}",
                    headers=_owner_headers(), **kwargs)
                self.assertIn(res.status_code, (403, 404, 405), method)
        self.assertEqual(shared.list_guild_ids, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
