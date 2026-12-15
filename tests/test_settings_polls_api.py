"""Active-polls settings API tests (flow12-pollsweb).

GET /api/settings/polls/{guild}. Read-only mirror of Discord's
`/poll list`: storage is the bot's existing Data/polls.json "active"
entries (Commands/polls.py _load; the cog's is_poll_live filter),
filtered by guild_id. File-based like giveaways, so no new schema
and no write path -- creating/voting/ending a poll needs the bot.
Pattern: tests/test_settings_giveaways_api.py (real JWT + fake auth
connection); _load_polls_data is patched with an in-memory fixture
so no live Data file is touched.
"""

import os
import sys
import time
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

import dbtools  # noqa: E402  (sets up the test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
OTHER_GUILD_ID = "111000111000111000"
USER_ID = "111222333444555666"
NOW = time.time()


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
    """panel_access lookups for verify_guild_access (giveaway-test pattern)."""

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


# Fixture in the exact Commands/polls.py record shape, deliberately
# unsorted, with another guild's poll, an expired poll, an ended-status
# record, and a history entry mixed in.
FIXTURE = {
    "active": [
        {
            "guild_id": int(GUILD_ID), "channel_id": 555, "message_id": 222,
            "author_id": 1002, "question": "Weekend movie?",
            "options": ["Yes", "No"],
            "votes": {"424242": 0, "434343": 0, "454545": 1, "999999": 99, "888888": "x"},
            "created_at": NOW - 7200.0, "end_time": NOW + 3600.0,
            "duration_secs": 86400, "locale": "en", "status": "active",
        },
        {
            "guild_id": OTHER_GUILD_ID, "channel_id": 666, "message_id": 444,
            "question": "Other server poll?", "options": ["A", "B"], "votes": {},
            "created_at": NOW - 10.0, "end_time": NOW + 500.0, "status": "active",
        },
        {  # legacy record: no votes/created_at/author fields at all
            "guild_id": GUILD_ID, "channel_id": 555, "message_id": 111,
            "question": "Legacy?", "options": ["A", "B"],
            "end_time": NOW + 1800.0,
        },
        {  # legacy record: no question/options/end_time/channel
            "guild_id": GUILD_ID, "message_id": 333,
        },
        {  # expired: still in active until the cog tick finalizes it
            "guild_id": GUILD_ID, "channel_id": 555, "message_id": 555,
            "question": "Expired?", "options": ["Yes", "No"], "votes": {"1": 0},
            "end_time": NOW - 10.0, "status": "active",
        },
        {  # ended status sitting in active: poll list excludes it too
            "guild_id": GUILD_ID, "channel_id": 555, "message_id": 666,
            "question": "Ended?", "options": ["Yes", "No"], "votes": {},
            "end_time": NOW + 3600.0, "status": "ended",
        },
        {"guild_id": GUILD_ID, "channel_id": 555},  # no message_id: skipped
        "not-a-record",
    ],
    "history": [
        {
            "guild_id": GUILD_ID, "channel_id": 555, "message_id": 777,
            "question": "Already ended?", "options": ["Yes", "No"], "votes": {},
            "end_time": NOW - 100.0, "status": "ended",
        },
    ],
}

EXPECTED_ACTIVE = [
    {
        "message_id": "111", "channel_id": "555", "question": "Legacy?",
        "options": ["A", "B"], "vote_counts": [0, 0], "total_votes": 0,
        "end_time": NOW + 1800.0, "created_at": None,
    },
    {
        "message_id": "222", "channel_id": "555", "question": "Weekend movie?",
        "options": ["Yes", "No"], "vote_counts": [2, 1], "total_votes": 3,
        "end_time": NOW + 3600.0, "created_at": NOW - 7200.0,
    },
    {
        "message_id": "333", "channel_id": None, "question": "",
        "options": [], "vote_counts": [], "total_votes": 0,
        "end_time": None, "created_at": None,
    },
]


class TestSettingsPollsAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    def _patch_all(self, data, auth_db=None):
        async def _get_db_connection(*a, **kw):
            return auth_db if auth_db is not None else _FakeAuthConn()

        return (
            patch.object(api_main, "get_db_connection", _get_db_connection),
            patch.object(api_main, "_load_polls_data", lambda: data),
        )

    async def _get(self, headers, guild_id=GUILD_ID, params=None):
        return await self.client.get(
            f"/api/settings/polls/{guild_id}", headers=headers, params=params)

    # ------------------------------------------------------------------ 401

    async def test_missing_token_401(self):
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            res = await self._get({})
        self.assertEqual(res.status_code, 401)

    # --------------------------------------------------------------- happy

    async def test_lists_only_this_guilds_live_sorted_by_end_time(self):
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "active": EXPECTED_ACTIVE})

    async def test_voter_ids_never_exposed(self):
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        for voter_id in ("424242", "434343", "454545"):
            self.assertNotIn(voter_id, res.text)

    async def test_empty_when_no_file_data(self):
        p1, p2 = self._patch_all({})
        with p1, p2:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "active": []})

    async def test_read_member_can_get(self):
        auth = _FakeAuthConn(user_permission="read")
        p1, p2 = self._patch_all(FIXTURE, auth)
        with p1, p2:
            res = await self._get(_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["active"], EXPECTED_ACTIVE)

    def test_anchored_data_file_path(self):
        # Like _giveaways_data_file: anchored to this file, not cwd.
        path = api_main._polls_data_file()
        self.assertEqual(path.name, "polls.json")
        self.assertEqual(path.parent.name, "Data")
        self.assertEqual(
            path.resolve().parent.parent,
            Path(api_main.__file__).resolve().parent.parent.parent)

    # ------------------------------------------------------------------ 403

    async def test_other_guild_token_forbidden(self):
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            res = await self._get(_member_headers(allowed_guilds=[OTHER_GUILD_ID]))
        self.assertEqual(res.status_code, 403)

    # ------------------------------------------------------------ no writes

    async def test_no_write_route_exists(self):
        # Creating/voting/ending needs the bot; the API surface is GET-only.
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            for method in ("post", "put", "delete", "patch"):
                kwargs = {} if method == "delete" else {"json": {}}
                res = await getattr(self.client, method)(
                    f"/api/settings/polls/{GUILD_ID}",
                    headers=_owner_headers(), **kwargs)
                self.assertIn(res.status_code, (403, 404, 405), method)


if __name__ == "__main__":
    unittest.main(verbosity=2)
