"""Active-giveaways settings API tests (flow12-forumgive).

GET /api/settings/giveaways/{guild}. Read-only mirror of Discord's
`/giveaway list`: storage is the bot's existing Data/giveaways.json
"active" entries (Commands/giveaways.py _load/_create_giveaway; the
same file setup._giveaway_status reads), filtered by guild_id. No
new schema and no write path -- ending a giveaway needs the bot
(fetch message, read reactions, draw, pay prizes), so start/end/
reroll stay in Discord. Pattern: tests/test_settings_auto_role_api.py
(real JWT + fake auth connection); _load_giveaways_data is patched
with an in-memory fixture so no live Data file is touched.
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
    """panel_access lookups for verify_guild_access (auto-role-test pattern)."""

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


# Fixture in the exact _create_giveaway record shape, deliberately
# unsorted, with another guild's giveaway and a history entry mixed in.
FIXTURE = {
    "active": [
        {
            "guild_id": int(GUILD_ID), "channel_id": 555, "message_id": 222,
            "end_time": 2000.0, "prize": "Nitro", "prize_type": "coins",
            "prize_amount": 500, "winners_count": 2,
            "created_at": 1000.0, "duration_secs": 1000,
        },
        {
            "guild_id": OTHER_GUILD_ID, "channel_id": 666, "message_id": 333,
            "end_time": 500.0, "prize": "Other server prize",
            "winners_count": 1, "created_at": 100.0, "duration_secs": 400,
        },
        {  # legacy record: no prize_type/prize_amount fields at all
            "guild_id": GUILD_ID, "channel_id": 555, "message_id": 111,
            "end_time": 1500.0, "prize": "Legacy prize",
        },
    ],
    "history": [
        {
            "guild_id": GUILD_ID, "channel_id": 555, "message_id": 999,
            "end_time": 100.0, "prize": "Already ended",
            "prize_type": "coins", "prize_amount": 250, "winners_count": 2,
            "created_at": 50.0,
            "winners": [7001, 7002], "paid_winners": [7002, 7003],
        },
        {
            "guild_id": GUILD_ID, "channel_id": 556, "message_id": 888,
            "end_time": 3000.0, "prize": "Latest prize",
            "winners_count": 3, "created_at": 2500.0,
            "winners": list(range(8000, 8025)),
        },
        {  # legacy history record: no prize fields, no winners recorded
            "guild_id": GUILD_ID, "channel_id": 555, "message_id": 777,
            "end_time": 2000.0, "prize": "Legacy ended",
        },
        {  # other guild, newest of all: must never leak into this guild
            "guild_id": OTHER_GUILD_ID, "channel_id": 666, "message_id": 666,
            "end_time": 9999.0, "prize": "Other guild history",
            "winners": [1],
        },
    ],
}

EXPECTED_ACTIVE = [
    {
        "message_id": "111", "channel_id": "555", "prize": "Legacy prize",
        "prize_type": "text", "prize_amount": 0, "winners_count": 1,
        "end_time": 1500.0, "created_at": None,
    },
    {
        "message_id": "222", "channel_id": "555", "prize": "Nitro",
        "prize_type": "coins", "prize_amount": 500, "winners_count": 2,
        "end_time": 2000.0, "created_at": 1000.0,
    },
]


class TestSettingsGiveawaysAPI(unittest.IsolatedAsyncioTestCase):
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
            patch.object(api_main, "_load_giveaways_data", lambda: data),
        )

    async def _get(self, headers, guild_id=GUILD_ID, params=None):
        return await self.client.get(
            f"/api/settings/giveaways/{guild_id}", headers=headers, params=params)

    # ------------------------------------------------------------------ 401

    async def test_missing_token_401(self):
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            res = await self._get({})
        self.assertEqual(res.status_code, 401)

    # --------------------------------------------------------------- happy

    async def test_lists_only_this_guilds_active_sorted_by_end_time(self):
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "active": EXPECTED_ACTIVE,
                                      "web_start_enabled": api_main._giveaway_web_start_enabled()})

    async def test_empty_when_no_file_data(self):
        p1, p2 = self._patch_all({})
        with p1, p2:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"guild_id": GUILD_ID, "active": [],
                                      "web_start_enabled": api_main._giveaway_web_start_enabled()})

    async def test_web_start_gate_flag_reflects_env(self):
        # Gate-off (the default) must be visible up front so the panel
        # can pre-disable the start form instead of failing on submit.
        p1, p2 = self._patch_all({})
        with p1, p2, patch.dict(os.environ, {"FLOW_GIVEAWAY_WEB_START_ENABLED": ""}):
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertIs(res.json()["web_start_enabled"], False)
        p1, p2 = self._patch_all({})
        with p1, p2, patch.dict(os.environ, {"FLOW_GIVEAWAY_WEB_START_ENABLED": "1"}):
            res = await self._get(_owner_headers())
        self.assertIs(res.json()["web_start_enabled"], True)

    async def test_read_member_can_get(self):
        auth = _FakeAuthConn(user_permission="read")
        p1, p2 = self._patch_all(FIXTURE, auth)
        with p1, p2:
            res = await self._get(_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["active"], EXPECTED_ACTIVE)

    # --------------------------------------------------- include_history

    async def test_default_response_has_no_history_key(self):
        # Backward compatible: no param (and explicit false) omits history.
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            for params in (None, {"include_history": "false"}):
                res = await self._get(_owner_headers(), params=params)
                self.assertEqual(res.status_code, 200)
                self.assertEqual(
                    res.json(), {"guild_id": GUILD_ID, "active": EXPECTED_ACTIVE,
                                   "web_start_enabled": api_main._giveaway_web_start_enabled()})

    async def test_include_history_normalized_sorted_guild_filtered(self):
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            res = await self._get(_owner_headers(),
                                  params={"include_history": "true"})
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["active"], EXPECTED_ACTIVE)
        history = body["history"]
        # Latest-ended first; the other guild's newest entry is excluded.
        self.assertEqual([h["message_id"] for h in history], ["888", "777", "999"])
        latest = history[0]
        self.assertEqual(latest["channel_id"], "556")
        self.assertEqual(latest["prize"], "Latest prize")
        self.assertEqual(latest["ended_at"], 3000.0)
        self.assertEqual(latest["end_time"], 3000.0)
        # 25 stored winners capped at 20 ids, stringified.
        self.assertEqual(latest["winner_ids"], [str(i) for i in range(8000, 8020)])
        self.assertEqual(latest["winners"], latest["winner_ids"])
        legacy = history[1]
        self.assertEqual(legacy["prize_type"], "text")
        self.assertEqual(legacy["prize_amount"], 0)
        self.assertEqual(legacy["winners_count"], 1)
        self.assertEqual(legacy["winner_ids"], [])
        self.assertEqual(legacy["winners"], [])
        oldest = history[2]
        self.assertEqual(oldest["prize_type"], "coins")
        self.assertEqual(oldest["prize_amount"], 250)
        self.assertEqual(oldest["ended_at"], 100.0)
        # winners + paid_winners union, deduped, draw order first.
        self.assertEqual(oldest["winner_ids"], ["7001", "7002", "7003"])

    async def test_include_history_empty_when_no_data(self):
        p1, p2 = self._patch_all({})
        with p1, p2:
            res = await self._get(_owner_headers(),
                                  params={"include_history": "true"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(),
                         {"guild_id": GUILD_ID, "active": [], "history": [],
                          "web_start_enabled": api_main._giveaway_web_start_enabled()})

    async def test_history_capped_at_latest_20(self):
        data = {"active": [], "history": [
            {
                "guild_id": GUILD_ID, "channel_id": 555,
                "message_id": 10000 + i, "end_time": float(i),
                "prize": f"Prize {i}", "winners": [1],
            }
            for i in range(25)
        ]}
        p1, p2 = self._patch_all(data)
        with p1, p2:
            res = await self._get(_owner_headers(),
                                  params={"include_history": "true"})
        self.assertEqual(res.status_code, 200)
        history = res.json()["history"]
        self.assertEqual(len(history), 20)
        self.assertEqual(history[0]["ended_at"], 24.0)
        self.assertEqual(history[-1]["ended_at"], 5.0)

    # ------------------------------------------------------------------ 403

    async def test_other_guild_token_forbidden(self):
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            res = await self._get(_member_headers(allowed_guilds=[OTHER_GUILD_ID]))
        self.assertEqual(res.status_code, 403)

    # ------------------------------------------------------------ no writes

    async def test_no_write_route_exists(self):
        # Ending/cancelling needs the bot; the API surface is GET-only.
        p1, p2 = self._patch_all(FIXTURE)
        with p1, p2:
            for method in ("post", "put", "delete", "patch"):
                kwargs = {} if method == "delete" else {"json": {}}
                res = await getattr(self.client, method)(
                    f"/api/settings/giveaways/{GUILD_ID}",
                    headers=_owner_headers(), **kwargs)
                self.assertIn(res.status_code, (403, 404, 405), method)


if __name__ == "__main__":
    unittest.main(verbosity=2)
