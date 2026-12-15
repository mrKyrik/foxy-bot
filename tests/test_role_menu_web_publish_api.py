"""Bot-mediated web role-menu publish API tests (flow12-rolemenuweb2).

POST /api/settings/role-menus/{guild_id}/publish behind
verify_write_access. Gate FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED default
OFF -> 503 feature_disabled and nothing queued. Gate on -> writes
{guild_id, channel_id, role_ids, mode, action:"publish",
requested_by, requested_at} as one file under
Data/role_menu_requests/ (patched to a temp dir here); the bot's
RoleMenus cog drains it through publish_role_menu. Pattern:
tests/test_giveaway_web_cancel_api.py (real JWT + fake auth
connection).
"""

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import httpx
import jwt

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402,F401  (sets up the test JWT_SECRET default)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
CHANNEL_ID = "777666555444333222"
ROLE_ID_1 = "111222333444555666"
ROLE_ID_2 = "222333444555666777"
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

    async def close(self):
        pass


class _FakeAuthConn:
    def __init__(self, *, user_permission=None, user_roles=(), role_permissions=()):
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.conn = object()

    def cursor(self):
        return _FakeAuthCursor(self)

    async def close(self):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        await self.close()
        return False


class TestRoleMenuWebPublishAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.requests_dir = Path(self._tmpdir.name) / "role_menu_requests"
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()
        self._tmpdir.cleanup()

    def _patches(self, auth_db=None, *, enabled):
        async def _get_db_connection(*a, **kw):
            return auth_db if auth_db is not None else _FakeAuthConn()

        return (
            patch.object(api_main, "get_db_connection", _get_db_connection),
            patch.object(api_main, "_role_menu_requests_dir",
                         lambda: self.requests_dir),
            patch.dict(os.environ, {"FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED": "1"})
            if enabled else patch.dict(os.environ, {}, clear=True),
        )

    def _valid_body(self, **over):
        body = {"channel_id": CHANNEL_ID, "role_ids": [ROLE_ID_1], "mode": "select"}
        body.update(over)
        return body

    async def _post(self, headers, body, guild_id=GUILD_ID):
        return await self.client.post(
            f"/api/settings/role-menus/{guild_id}/publish",
            headers=headers, json=body)

    def _read_requests(self):
        if not self.requests_dir.is_dir():
            return []
        return [
            json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(self.requests_dir.glob("req-*.json"))
        ]

    def _assert_nothing_queued(self):
        self.assertEqual(self._read_requests(), [])

    async def test_gate_off_default_503_feature_disabled_and_no_queue(self):
        p1, p2, p3 = self._patches(enabled=False)
        with p1, p2, p3:
            os.environ.pop("FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED", None)
            res = await self._post(_owner_headers(), self._valid_body())
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["detail"], "feature_disabled")
        self._assert_nothing_queued()

    async def test_gate_on_owner_queues_request_record(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            res = await self._post(
                _owner_headers(),
                self._valid_body(role_ids=[ROLE_ID_1, 222333444555666777]))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {
            "guild_id": GUILD_ID, "channel_id": CHANNEL_ID,
            "role_ids": [ROLE_ID_1, ROLE_ID_2], "mode": "select",
            "action": "publish", "status": "publish_requested",
        })
        requests = self._read_requests()
        self.assertEqual(len(requests), 1)
        rec = requests[0]
        self.assertEqual(rec["guild_id"], GUILD_ID)
        self.assertEqual(rec["channel_id"], CHANNEL_ID)
        self.assertEqual(rec["role_ids"], [ROLE_ID_1, ROLE_ID_2])
        self.assertEqual(rec["mode"], "select")
        self.assertEqual(rec["action"], "publish")
        self.assertEqual(rec["requested_by"], USER_ID)
        self.assertIsInstance(rec["requested_at"], float)

    async def test_gate_on_buttons_mode_queues(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            res = await self._post(_owner_headers(),
                                   self._valid_body(mode="buttons"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self._read_requests()[0]["mode"], "buttons")

    async def test_gate_on_read_only_member_forbidden_no_queue(self):
        auth = _FakeAuthConn(user_permission="read")
        p1, p2, p3 = self._patches(auth, enabled=True)
        with p1, p2, p3:
            res = await self._post(_member_headers(), self._valid_body())
        self.assertEqual(res.status_code, 403)
        self._assert_nothing_queued()

    async def test_gate_on_missing_token_401_no_queue(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            res = await self._post({}, self._valid_body())
        self.assertEqual(res.status_code, 401)
        self._assert_nothing_queued()

    async def test_gate_on_writer_member_can_queue(self):
        auth = _FakeAuthConn(user_permission="write")
        p1, p2, p3 = self._patches(auth, enabled=True)
        with p1, p2, p3:
            res = await self._post(_member_headers(), self._valid_body())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(self._read_requests()), 1)

    async def test_invalid_channel_id_400_no_queue(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            for bad in ("abc", "0", "-5", "", "1" * 21):
                res = await self._post(_owner_headers(),
                                       self._valid_body(channel_id=bad))
                self.assertEqual(res.status_code, 400, bad)
                self.assertEqual(res.json()["detail"], "invalid_channel_id", bad)
        self._assert_nothing_queued()

    async def test_invalid_role_ids_400_no_queue(self):
        p1, p2, p3 = self._patches(enabled=True)
        many = [str(100000000000000000 + i) for i in range(26)]
        bad_bodies = [
            self._valid_body(role_ids=[]),
            self._valid_body(role_ids=many),
            self._valid_body(role_ids=["abc"]),
            self._valid_body(role_ids=["0"]),
            self._valid_body(role_ids=[GUILD_ID]),  # @everyone default role
            self._valid_body(role_ids=[ROLE_ID_1, ROLE_ID_1]),  # duplicate
            self._valid_body(role_ids=[ROLE_ID_1], mode="buttons",
                             channel_id=CHANNEL_ID),  # valid baseline guard below
        ]
        with p1, p2, p3:
            for body in bad_bodies[:-1]:
                res = await self._post(_owner_headers(), body)
                self.assertEqual(res.status_code, 400, body)
                self.assertEqual(res.json()["detail"], "invalid_role_ids", body)
            # Buttons with >5 roles is also invalid_role_ids.
            six = [str(100000000000000000 + i) for i in range(6)]
            res = await self._post(_owner_headers(),
                                   self._valid_body(role_ids=six, mode="buttons"))
            self.assertEqual(res.status_code, 400)
            self.assertEqual(res.json()["detail"], "invalid_role_ids")
        self._assert_nothing_queued()

    async def test_invalid_mode_400_no_queue(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            for bad in ("dropdown", "radio", ""):
                res = await self._post(_owner_headers(),
                                       self._valid_body(mode=bad))
                self.assertEqual(res.status_code, 400, bad)
                self.assertEqual(res.json()["detail"], "invalid_mode", bad)
        self._assert_nothing_queued()


if __name__ == "__main__":
    unittest.main(verbosity=2)
