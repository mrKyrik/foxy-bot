"""Bot-mediated web poll-end API tests (flow12-pollend).

POST /api/settings/polls/{guild_id}/end behind verify_write_access.
Gate FLOW_POLL_WEB_END_ENABLED default OFF -> 503 feature_disabled
and nothing queued. Gate on -> writes one req-*.json per request
into Data/poll_requests/ (patched to a temp dir here) via atomic
temp+replace; the bot cog drains it. Pattern:
tests/test_giveaway_web_cancel_api.py (real JWT + fake auth conn).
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
            return [row for row in self._db.role_permissions]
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


class TestPollWebEndAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.requests_dir = Path(self._tmpdir.name) / "poll_requests"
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
            patch.object(api_main, "_poll_requests_dir", lambda: self.requests_dir),
            patch.dict(os.environ, {"FLOW_POLL_WEB_END_ENABLED": "1"}, clear=False)
            if enabled else patch.dict(os.environ, {}, clear=True),
        )

    def _ctx(self, auth_db=None, *, enabled):
        return self._patches(auth_db, enabled=enabled)

    async def _post(self, headers, body, guild_id=GUILD_ID):
        return await self.client.post(
            f"/api/settings/polls/{guild_id}/end",
            headers=headers, json=body)

    def _queued(self):
        if not self.requests_dir.exists():
            return []
        return sorted(self.requests_dir.glob("req-*.json"))

    def _read_queued(self):
        return [json.loads(p.read_text(encoding="utf-8")) for p in self._queued()]

    async def test_gate_off_default_503_feature_disabled_and_no_queue(self):
        p1, p2, p3 = self._ctx(enabled=False)
        with p1, p2, p3:
            os.environ.pop("FLOW_POLL_WEB_END_ENABLED", None)
            res = await self._post(_owner_headers(), {"message_id": "222"})
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["detail"], "feature_disabled")
        self.assertEqual(self._queued(), [])

    async def test_gate_on_owner_queues_one_request_file(self):
        p1, p2, p3 = self._ctx(enabled=True)
        with p1, p2, p3:
            res = await self._post(_owner_headers(), {"message_id": 222})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {
            "guild_id": GUILD_ID, "message_id": "222",
            "action": "end", "status": "end_requested",
        })
        queued = self._queued()
        self.assertEqual(len(queued), 1)
        self.assertTrue(queued[0].name.startswith("req-"))
        self.assertTrue(queued[0].name.endswith(".json"))
        # No temp files left behind by the atomic replace.
        leftovers = [p for p in self.requests_dir.iterdir()
                     if not p.name.startswith("req-")]
        self.assertEqual(leftovers, [])
        rec = self._read_queued()[0]
        self.assertEqual(rec["guild_id"], GUILD_ID)
        self.assertEqual(rec["message_id"], "222")
        self.assertEqual(rec["action"], "end")
        self.assertEqual(rec["requested_by"], USER_ID)
        self.assertIsInstance(rec["requested_at"], float)

    async def test_gate_on_second_request_gets_own_file(self):
        p1, p2, p3 = self._ctx(enabled=True)
        with p1, p2, p3:
            res1 = await self._post(_owner_headers(), {"message_id": "111"})
            res2 = await self._post(_owner_headers(), {"message_id": "222"})
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res2.status_code, 200)
        queued = self._read_queued()
        self.assertEqual(len(queued), 2)
        self.assertEqual({r["message_id"] for r in queued}, {"111", "222"})

    async def test_gate_on_read_only_member_forbidden_no_queue(self):
        auth = _FakeAuthConn(user_permission="read")
        p1, p2, p3 = self._ctx(auth, enabled=True)
        with p1, p2, p3:
            res = await self._post(_member_headers(), {"message_id": "222"})
        self.assertEqual(res.status_code, 403)
        self.assertEqual(self._queued(), [])

    async def test_gate_on_missing_token_401_no_queue(self):
        p1, p2, p3 = self._ctx(enabled=True)
        with p1, p2, p3:
            res = await self._post({}, {"message_id": "222"})
        self.assertEqual(res.status_code, 401)
        self.assertEqual(self._queued(), [])

    async def test_gate_on_writer_member_can_queue(self):
        auth = _FakeAuthConn(user_permission="write")
        p1, p2, p3 = self._ctx(auth, enabled=True)
        with p1, p2, p3:
            res = await self._post(_member_headers(), {"message_id": "333"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(self._read_queued()), 1)

    async def test_invalid_message_id_400_no_queue(self):
        p1, p2, p3 = self._ctx(enabled=True)
        with p1, p2, p3:
            for bad in ("abc", "0", "-5", ""):
                res = await self._post(_owner_headers(), {"message_id": bad})
                self.assertEqual(res.status_code, 400, bad)
                self.assertEqual(res.json()["detail"], "invalid_message_id", bad)
        self.assertEqual(self._queued(), [])


class TestPollsReadPayload(unittest.TestCase):
    def test_payload_guild_filtered_and_live_flag(self):
        import time as _time

        now = _time.time()
        data = {"active": [
            {"guild_id": "g1", "channel_id": 9, "message_id": 555,
             "author_id": 7, "question": "Q?", "options": ["a", "b"],
             "votes": {"u1": 0, "u2": 1, "u3": 9},
             "end_time": now + 60, "created_at": now - 60},
            {"guild_id": "g2", "channel_id": 9, "message_id": 556,
             "question": "Other", "options": ["a", "b"], "votes": {},
             "end_time": now + 60},
            {"guild_id": "g1", "channel_id": 9, "message_id": 557,
             "question": "Expired", "options": ["a", "b"], "votes": {},
             "end_time": now - 60},
        ]}
        payload = api_main._polls_payload("g1", data)
        self.assertEqual(payload["guild_id"], "g1")
        self.assertEqual([p["message_id"] for p in payload["active"]],
                         ["557", "555"])
        expired, live = payload["active"]
        self.assertFalse(expired["live"])
        self.assertTrue(live["live"])
        self.assertEqual(live["total_votes"], 2)
        self.assertEqual(live["question"], "Q?")


if __name__ == "__main__":
    unittest.main(verbosity=2)
