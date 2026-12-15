"""Bot-mediated web giveaway-start API tests (flow12-givestart).

POST /api/settings/giveaways/{guild_id}/start behind
verify_write_access. Gate FLOW_GIVEAWAY_WEB_START_ENABLED default
OFF -> 503 feature_disabled and nothing queued. Gate on -> appends
{guild_id, channel_id, prize, winners_count, duration_minutes,
action:"start", requested_by, requested_at} to
Data/giveaway_requests.json (patched to a temp file here); the bot
cog drains it through _create_giveaway. Pattern:
tests/test_giveaway_web_cancel_api.py (real JWT + fake auth
connection), extended with channel_cache rows for the best-effort
channel check.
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
        elif "from channel_cache" in lowered:
            self._kind = "channels"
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
        if self._kind == "channels":
            return [{"channel_id": c} for c in self._db.channels]
        return []

    async def close(self):
        pass


class _FakeAuthConn:
    def __init__(self, *, user_permission=None, user_roles=(),
                 role_permissions=(), channels=(CHANNEL_ID,)):
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.channels = tuple(channels)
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


class TestGiveawayWebStartAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.requests_file = Path(self._tmpdir.name) / "giveaway_requests.json"
        self.requests_dir = Path(self._tmpdir.name) / "giveaway_requests"
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()
        self._tmpdir.cleanup()

    def _valid_body(self, **over):
        body = {
            "channel_id": CHANNEL_ID,
            "prize": "Nitro",
            "winners_count": 2,
            "duration_minutes": 60,
        }
        body.update(over)
        return body

    def _patches(self, auth_db=None, *, enabled):
        async def _get_db_connection(*a, **kw):
            return auth_db if auth_db is not None else _FakeAuthConn()

        env = {"FLOW_GIVEAWAY_WEB_START_ENABLED": "1"} if enabled else {}
        return (
            patch.object(api_main, "get_db_connection", _get_db_connection),
            patch.object(api_main, "_giveaway_requests_dir",
                         lambda: self.requests_dir),
            patch.dict(os.environ, env, clear=False) if enabled
            else patch.dict(os.environ, {}, clear=True),
        )

    async def _post(self, headers, body, guild_id=GUILD_ID):
        return await self.client.post(
            f"/api/settings/giveaways/{guild_id}/start",
            headers=headers, json=body)

    def _read_requests(self):
        if not self.requests_dir.is_dir():
            return []
        return [
            json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(self.requests_dir.glob("req-*.json"))
        ]

    async def test_gate_off_default_503_feature_disabled_and_no_queue(self):
        p1, p2, p3 = self._patches(enabled=False)
        with p1, p2, p3:
            os.environ.pop("FLOW_GIVEAWAY_WEB_START_ENABLED", None)
            res = await self._post(_owner_headers(), self._valid_body())
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["detail"], "feature_disabled")
        self.assertFalse(self.requests_file.exists())

    async def test_gate_on_owner_queues_start_record(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            res = await self._post(_owner_headers(),
                                   self._valid_body(prize="  Nitro  "))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {
            "guild_id": GUILD_ID, "channel_id": CHANNEL_ID,
            "prize": "Nitro", "winners_count": 2, "duration_minutes": 60,
            "action": "start", "status": "start_requested",
        })
        requests = self._read_requests()
        self.assertEqual(len(requests), 1)
        rec = requests[0]
        self.assertEqual(rec["guild_id"], GUILD_ID)
        self.assertEqual(rec["channel_id"], CHANNEL_ID)
        self.assertEqual(rec["prize"], "Nitro")
        self.assertEqual(rec["winners_count"], 2)
        self.assertEqual(rec["duration_minutes"], 60)
        self.assertEqual(rec["action"], "start")
        self.assertEqual(rec["requested_by"], USER_ID)
        self.assertIsInstance(rec["requested_at"], float)

    async def test_gate_on_winners_alias_and_default(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            body = self._valid_body()
            del body["winners_count"]
            body["winners"] = 3
            res = await self._post(_owner_headers(), body)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["winners_count"], 3)

            body = self._valid_body()
            del body["winners_count"]
            res = await self._post(_owner_headers(), body)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["winners_count"], 1)
        self.assertEqual(len(self._read_requests()), 2)

    async def test_gate_on_appends_without_clobbering_existing_cancel(self):
        self.requests_dir.mkdir(parents=True, exist_ok=True)
        seed = self.requests_dir / "req-0000000000000-seed0.json"
        seed.write_text(json.dumps({
            "guild_id": GUILD_ID, "message_id": "111", "action": "cancel",
            "requested_by": "seed", "requested_at": 1.0,
        }), encoding="utf-8")
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            res = await self._post(_owner_headers(), self._valid_body())
        self.assertEqual(res.status_code, 200)
        requests = self._read_requests()
        self.assertEqual([r["action"] for r in requests], ["cancel", "start"])

    async def test_gate_on_read_only_member_forbidden_no_queue(self):
        auth = _FakeAuthConn(user_permission="read")
        p1, p2, p3 = self._patches(auth, enabled=True)
        with p1, p2, p3:
            res = await self._post(_member_headers(), self._valid_body())
        self.assertEqual(res.status_code, 403)
        self.assertFalse(self.requests_file.exists())

    async def test_gate_on_missing_token_401_no_queue(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            res = await self._post({}, self._valid_body())
        self.assertEqual(res.status_code, 401)
        self.assertFalse(self.requests_file.exists())

    async def test_gate_on_writer_member_can_queue(self):
        auth = _FakeAuthConn(user_permission="write")
        p1, p2, p3 = self._patches(auth, enabled=True)
        with p1, p2, p3:
            res = await self._post(_member_headers(), self._valid_body())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(self._read_requests()), 1)

    async def test_invalid_channel_id_format_400_no_queue(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            for bad in ("abc", "0", "-5", ""):
                res = await self._post(_owner_headers(),
                                       self._valid_body(channel_id=bad))
                self.assertEqual(res.status_code, 400, bad)
                self.assertEqual(res.json()["detail"], "invalid_channel_id", bad)
        self.assertFalse(self.requests_file.exists())

    async def test_channel_not_in_cache_400_but_empty_cache_allowed(self):
        auth = _FakeAuthConn(channels=("12345",))
        p1, p2, p3 = self._patches(auth, enabled=True)
        with p1, p2, p3:
            res = await self._post(_owner_headers(), self._valid_body())
            self.assertEqual(res.status_code, 400)
            self.assertEqual(res.json()["detail"], "invalid_channel_id")
        self.assertFalse(self.requests_file.exists())

        # Empty cache = unknown, not invalid: the bot is the validator.
        auth = _FakeAuthConn(channels=())
        p1, p2, p3 = self._patches(auth, enabled=True)
        with p1, p2, p3:
            res = await self._post(_owner_headers(), self._valid_body())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(self._read_requests()), 1)

    async def test_invalid_prize_400_no_queue(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            for bad in ("", "   ", "x" * 101):
                res = await self._post(_owner_headers(),
                                       self._valid_body(prize=bad))
                self.assertEqual(res.status_code, 400, repr(bad))
                self.assertEqual(res.json()["detail"], "invalid_prize", repr(bad))
            res = await self._post(_owner_headers(),
                                   self._valid_body(prize="x" * 100))
            self.assertEqual(res.status_code, 200)
        self.assertEqual(len(self._read_requests()), 1)

    async def test_invalid_winners_400_no_queue(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            for bad in (0, 21, -1, "abc"):
                res = await self._post(_owner_headers(),
                                       self._valid_body(winners_count=bad))
                self.assertEqual(res.status_code, 400, bad)
                self.assertEqual(res.json()["detail"], "invalid_winners", bad)
        self.assertFalse(self.requests_file.exists())

    async def test_invalid_duration_400_no_queue(self):
        p1, p2, p3 = self._patches(enabled=True)
        with p1, p2, p3:
            for bad in (0, 10081, -5, "abc"):
                res = await self._post(_owner_headers(),
                                       self._valid_body(duration_minutes=bad))
                self.assertEqual(res.status_code, 400, bad)
                self.assertEqual(res.json()["detail"], "invalid_duration", bad)
            body = self._valid_body()
            del body["duration_minutes"]
            res = await self._post(_owner_headers(), body)
            self.assertEqual(res.status_code, 422)
            res = await self._post(_owner_headers(),
                                   self._valid_body(duration_minutes=10080))
            self.assertEqual(res.status_code, 200)
        self.assertEqual(len(self._read_requests()), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
