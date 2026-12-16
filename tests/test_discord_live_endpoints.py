"""Discord-live GET endpoint tests: discord-channels / discord-roles / discord-members / roles search.

Scope (web/api/main.py):
- GET /api/discord-channels/{guild_id} (:1250-1277): no token -> 200 {"error": ...},
  non-200 -> 200 {"error": "Discord API Error: <code>"}, type 0/5=text, 2=voice,
  4=category separation, other types are dropped. Token source: module global
  DISCORD_TOKEN (:222), ``import requests`` inside the handler.
- GET /api/discord-roles/{guild_id} (:1630-1643): no token/non-200/error -> {"roles": []},
  @everyone is filtered out, id is converted to str. Token source: os.getenv per request.
- GET /api/discord-members/{guild_id} (:1645-1664): no token/non-200/error -> [],
  id/username/avatar mapping from under ``user``, ?limit=1000 in the URL.
- GET /api/roles/{guild_id} (:1957-2009): Discord first (q case-insensitive substring,
  excluding @everyone, filtered[:50]), error/non-200/no-token -> DB fallback
  (LIMIT 50, LOWER(...) LIKE ? if q present), no DB/error -> {"roles": []}.

Pattern: tests/test_panel_auth_api.py (ASGITransport + real JWT + owner token passes
verify_guild_access without going to the DB) + tests/test_webapi_error_leak.py
(``patch.object(api_main, "requests.get", ...)`` / fake DB / ctx-manager factory).
``requests.get`` is mock-only; no live Discord call is made.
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

import dbtools  # noqa: E402  (sets the test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
OTHER_GUILD_ID = "111000999888777666"
USER_ID = "111222333444555666"
BOT_TOKEN = "test-bot-token"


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
    """Owner token: verify_guild_access returns guild_permission=owner without going to the DB."""
    token = _make_token(allowed_guilds=[GUILD_ID], owned_guilds=[GUILD_ID])
    return {"Authorization": f"Bearer {token}"}


def _outsider_headers() -> dict:
    """Token with empty allowed_guilds: verify_guild_access returns 403, the handler does not run."""
    token = _make_token(allowed_guilds=[], owned_guilds=[])
    return {"Authorization": f"Bearer {token}"}


class _FakeResp:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class _FakeCursor:
    """Answers the search_roles DB fallback query (FROM roles) and records queries."""

    def __init__(self, db):
        self._db = db

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        if self._db.raise_on_execute:
            raise RuntimeError("SECRET_DB_DOWN")

    async def fetchall(self):
        return list(self._db.rows)


class _FakeDb:
    def __init__(self, *, conn=True, rows=(), raise_on_execute=False):
        self.conn = object() if conn else None
        self.rows = tuple(rows)
        self.raise_on_execute = raise_on_execute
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


def _fake_connection_factory(db, calls=None):
    """Factory returning an async context manager for ``await get_db_connection()`` (panel_auth pattern)."""

    async def _get_db_connection(*a, **kw):
        if calls is not None:
            calls.append(1)
        return _FakeDbCtx(db)

    return _get_db_connection


def _env_without_token():
    """patch.dict that temporarily removes the DISCORD_TOKEN env var (roles/members read os.getenv)."""
    env = {k: v for k, v in os.environ.items() if k != "DISCORD_TOKEN"}
    return patch.dict(os.environ, env, clear=True)


class _DiscordLiveBase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()


class TestDiscordChannelsLive(_DiscordLiveBase):
    URL = f"/api/discord-channels/{GUILD_ID}"

    async def test_no_token_returns_error_without_calling_discord(self):
        with patch.object(api_main, "DISCORD_TOKEN", None), \
                patch.object(api_main.requests, "get") as mock_get:
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"error": "DISCORD_TOKEN not found."})
        mock_get.assert_not_called()

    async def test_empty_token_treated_as_missing(self):
        with patch.object(api_main, "DISCORD_TOKEN", ""), \
                patch.object(api_main.requests, "get") as mock_get:
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json(), {"error": "DISCORD_TOKEN not found."})
        mock_get.assert_not_called()

    async def test_non_200_returns_error_dict(self):
        mock_resp = _FakeResp(403, {"message": "upstream body okunmaz"})
        with patch.object(api_main, "DISCORD_TOKEN", BOT_TOKEN), \
                patch.object(api_main.requests, "get", return_value=mock_resp) as mock_get:
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"error": "Discord API Error: 403"})
        mock_get.assert_called_once_with(
            f"https://discord.com/api/v10/guilds/{GUILD_ID}/channels",
            headers={"Authorization": f"Bot {BOT_TOKEN}"}, timeout=5)

    async def test_channel_types_split_and_alias(self):
        payload = [
            {"id": "cat1", "name": "Kategori", "type": 4},
            {"id": "voice1", "name": "Ses", "type": 2, "parent_id": "cat1"},
            {"id": "voice2", "name": "Ses2", "type": 2},  # no parent_id -> None
            {"id": "text1", "name": "genel", "type": 0, "parent_id": "cat1"},
            {"id": "ann1", "name": "duyuru", "type": 5},  # type 5 joins the text channels
            {"id": "dm1", "name": "DM", "type": 1},       # other types are dropped
            {"id": "stage1", "name": "Sahne", "type": 13},
        ]
        with patch.object(api_main, "DISCORD_TOKEN", BOT_TOKEN), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(200, payload)):
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["guild_id"], GUILD_ID)
        self.assertEqual(body["categories"], [{"id": "cat1", "name": "Kategori"}])
        self.assertEqual(body["voice_channels"], [
            {"id": "voice1", "name": "Ses", "parent_id": "cat1"},
            {"id": "voice2", "name": "Ses2", "parent_id": None},
        ])
        expected_text = [
            {"channel_id": "text1", "channel_name": "genel", "parent_id": "cat1"},
            {"channel_id": "ann1", "channel_name": "duyuru", "parent_id": None},
        ]
        self.assertEqual(body["text_channels"], expected_text)
        self.assertEqual(body["channels"], expected_text)  # compatibility alias

    async def test_missing_token_401_and_outsider_guild_403(self):
        with patch.object(api_main, "DISCORD_TOKEN", BOT_TOKEN), \
                patch.object(api_main.requests, "get") as mock_get:
            resp401 = await self.client.get(self.URL)
            resp403 = await self.client.get(self.URL, headers=_outsider_headers())
        self.assertEqual(resp401.status_code, 401)
        self.assertEqual(resp403.status_code, 403)
        mock_get.assert_not_called()


class TestDiscordRolesLive(_DiscordLiveBase):
    URL = f"/api/discord-roles/{GUILD_ID}"

    async def test_no_env_token_returns_empty_roles_without_call(self):
        with _env_without_token(), \
                patch.object(api_main.requests, "get") as mock_get:
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"roles": []})
        mock_get.assert_not_called()

    async def test_everyone_filtered_and_id_stringified(self):
        payload = [
            {"id": "42", "name": "@everyone", "color": 0},
            {"id": 123, "name": "Mod", "color": 16711680},
            {"id": "124", "name": "Üye"},  # no color -> 0
        ]
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(200, payload)) as mock_get:
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json(), {"roles": [
            {"id": "123", "name": "Mod", "color": 16711680, "managed": False, "permissions": "0", "position": 0},
            {"id": "124", "name": "Üye", "color": 0, "managed": False, "permissions": "0", "position": 0},
        ]})
        mock_get.assert_called_once_with(
            f"https://discord.com/api/v10/guilds/{GUILD_ID}/roles",
            headers={"Authorization": f"Bot {BOT_TOKEN}"}, timeout=5)

    async def test_eligibility_flags_surfaced(self):
        # managed/permissions/position let the role-menu picker mirror
        # the bot's partition_menu_roles instead of offering roles the
        # drain would silently strip.
        payload = [
            {"id": "42", "name": "@everyone", "color": 0},
            {"id": "7", "name": "BotRolü", "color": 1, "managed": True, "permissions": "0", "position": 5},
            {"id": "8", "name": "Admin", "color": 2, "managed": False, "permissions": "8", "position": 9},
        ]
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(200, payload)):
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json(), {"roles": [
            {"id": "7", "name": "BotRolü", "color": 1, "managed": True, "permissions": "0", "position": 5},
            {"id": "8", "name": "Admin", "color": 2, "managed": False, "permissions": "8", "position": 9},
        ]})

    async def test_non_200_returns_empty_roles(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(500, [])):
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"roles": []})

    async def test_request_exception_returns_empty_roles_without_leak(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get",
                             side_effect=ConnectionError("SECRET_CONN down")):
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json(), {"roles": []})
        self.assertNotIn("SECRET_CONN", resp.text)

    async def test_missing_token_401_and_outsider_guild_403(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get") as mock_get:
            resp401 = await self.client.get(self.URL)
            resp403 = await self.client.get(self.URL, headers=_outsider_headers())
        self.assertEqual(resp401.status_code, 401)
        self.assertEqual(resp403.status_code, 403)
        mock_get.assert_not_called()


class TestDiscordMembersLive(_DiscordLiveBase):
    URL = f"/api/discord-members/{GUILD_ID}"

    async def test_no_env_token_returns_empty_list_without_call(self):
        with _env_without_token(), \
                patch.object(api_main.requests, "get") as mock_get:
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), [])  # bare list, not {"members": ...}
        mock_get.assert_not_called()

    async def test_member_mapping_and_limit_1000_url(self):
        payload = [
            {"user": {"id": 111, "username": "ali", "avatar": "abc"}},
            {"user": {"id": "222", "username": "veli"}},  # no avatar -> None
        ]
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(200, payload)) as mock_get:
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json(), [
            {"id": "111", "username": "ali", "avatar": "abc"},
            {"id": "222", "username": "veli", "avatar": None},
        ])
        mock_get.assert_called_once_with(
            f"https://discord.com/api/v10/guilds/{GUILD_ID}/members?limit=1000",
            headers={"Authorization": f"Bot {BOT_TOKEN}"}, timeout=5)

    async def test_non_200_returns_empty_list(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(403, [])):
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json(), [])

    async def test_request_exception_returns_empty_list(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get",
                             side_effect=TimeoutError("SECRET_TIMEOUT")):
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json(), [])
        self.assertNotIn("SECRET_TIMEOUT", resp.text)

    async def test_missing_token_401_and_outsider_guild_403(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get") as mock_get:
            resp401 = await self.client.get(self.URL)
            resp403 = await self.client.get(self.URL, headers=_outsider_headers())
        self.assertEqual(resp401.status_code, 401)
        self.assertEqual(resp403.status_code, 403)
        mock_get.assert_not_called()


class TestDiscordMembersPagination(_DiscordLiveBase):
    """Additive q/limit/offset contract (flow15).

    No new params -> legacy bare list, upstream order, single fetch.
    Any new param -> envelope {members, total, matched, limit, offset, q}
    with deterministic (username casefold, numeric id) ordering; members
    past the first upstream 1000 are reached via the `after` cursor.
    """
    URL = f"/api/discord-members/{GUILD_ID}"

    # Deliberately unsorted upstream order to prove default parity vs
    # paged-mode deterministic ordering.
    PAYLOAD = [
        {"user": {"id": "30", "username": "zeynep", "avatar": None,
                  "global_name": "Zeynep Yılmaz"}},
        {"user": {"id": "10", "username": "Ali", "avatar": "a1"},
         "nick": "Ali Veli"},
        {"user": {"id": "20", "username": "veli", "avatar": None,
                  "global_name": "Veli Demir"}},
        {"user": {"id": "40", "username": "ayşe", "avatar": None}},
    ]

    async def _get(self, params=None):
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(200, list(self.PAYLOAD))) as mock_get:
            resp = await self.client.get(
                self.URL, params=params or {}, headers=_owner_headers())
        return resp, mock_get

    async def test_default_no_params_exact_legacy_parity(self):
        resp, mock_get = await self._get()
        self.assertEqual(resp.status_code, 200)
        # Bare list (not envelope), upstream order/content unchanged.
        self.assertEqual(resp.json(), [
            {"id": "30", "username": "zeynep", "avatar": None},
            {"id": "10", "username": "Ali", "avatar": "a1"},
            {"id": "20", "username": "veli", "avatar": None},
            {"id": "40", "username": "ayşe", "avatar": None},
        ])
        mock_get.assert_called_once_with(
            f"https://discord.com/api/v10/guilds/{GUILD_ID}/members?limit=1000",
            headers={"Authorization": f"Bot {BOT_TOKEN}"}, timeout=5)

    async def test_q_case_insensitive_over_username_and_display_name(self):
        resp, _ = await self._get({"q": "ALI"})
        body = resp.json()
        self.assertEqual(body["total"], 4)
        self.assertEqual(body["matched"], 1)
        self.assertEqual(body["limit"], 1000)  # default preserves today
        self.assertEqual(body["offset"], 0)
        self.assertEqual([m["username"] for m in body["members"]], ["Ali"])
        # global_name (display name) hit, not username
        resp, _ = await self._get({"q": "demir"})
        self.assertEqual([m["username"] for m in resp.json()["members"]], ["veli"])
        # nick (server display name) hit
        resp, _ = await self._get({"q": "VELI"})
        names = [m["username"] for m in resp.json()["members"]]
        self.assertIn("veli", names)
        self.assertIn("Ali", names)  # nick "Ali Veli" also matches
        # no match -> matched 0, total still reports fetched count
        resp, _ = await self._get({"q": "yokboyle"})
        self.assertEqual(resp.json()["matched"], 0)
        self.assertEqual(resp.json()["total"], 4)
        self.assertEqual(resp.json()["members"], [])

    async def test_limit_offset_paging_stable_no_dup_no_gap(self):
        resp_all, _ = await self._get({"limit": 1000})
        all_members = resp_all.json()["members"]
        self.assertEqual(resp_all.json()["total"], 4)
        self.assertEqual(resp_all.json()["matched"], 4)
        # Deterministic order regardless of upstream order.
        self.assertEqual([m["username"] for m in all_members],
                         ["Ali", "ayşe", "veli", "zeynep"])
        pages = []
        for off in (0, 2, 4):
            resp, _ = await self._get({"limit": 2, "offset": off})
            body = resp.json()
            self.assertEqual(body["limit"], 2)
            self.assertEqual(body["offset"], off)
            self.assertEqual(body["matched"], 4)
            pages.extend(body["members"])
        self.assertEqual(pages, all_members)  # no dup, no gap
        ids = [m["id"] for m in pages]
        self.assertEqual(len(ids), len(set(ids)))

    async def test_invalid_limit_and_offset_are_400_without_upstream_call(self):
        for params in ({"limit": 0}, {"limit": 1001}, {"offset": -1}):
            with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                    patch.object(api_main.requests, "get") as mock_get:
                resp = await self.client.get(
                    self.URL, params=params, headers=_owner_headers())
            self.assertEqual(resp.status_code, 400, params)
            self.assertIn("detail", resp.json())
            mock_get.assert_not_called()

    async def test_paged_permission_denial_unchanged(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get") as mock_get:
            resp401 = await self.client.get(self.URL, params={"q": "a", "limit": 5})
            resp403 = await self.client.get(
                self.URL, params={"q": "a", "limit": 5},
                headers=_outsider_headers())
        self.assertEqual(resp401.status_code, 401)
        self.assertEqual(resp403.status_code, 403)
        mock_get.assert_not_called()

    async def test_paged_no_token_and_non200_empty_envelope(self):
        with _env_without_token(), \
                patch.object(api_main.requests, "get") as mock_get:
            resp = await self.client.get(self.URL, params={"q": "a"},
                                         headers=_owner_headers())
        self.assertEqual(resp.json(), {"members": [], "total": 0, "matched": 0,
                                       "limit": 1000, "offset": 0, "q": "a"})
        mock_get.assert_not_called()
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(500, [])):
            resp = await self.client.get(self.URL, params={"limit": 10},
                                         headers=_owner_headers())
        self.assertEqual(resp.json()["members"], [])
        self.assertEqual(resp.json()["total"], 0)

    async def test_paged_mode_walks_after_cursor_beyond_first_1000(self):
        first = [{"user": {"id": str(1000 + i), "username": f"user{i:04d}"}}
                 for i in range(1000)]
        second = [{"user": {"id": "9999", "username": "zzlast"}}]
        with patch.dict(os.environ, {"DISCORD_TOKEN": BOT_TOKEN}), \
                patch.object(api_main.requests, "get",
                             side_effect=[_FakeResp(200, first),
                                          _FakeResp(200, second)]) as mock_get:
            resp = await self.client.get(self.URL, params={"q": "zzlast"},
                                         headers=_owner_headers())
        body = resp.json()
        self.assertEqual(body["total"], 1001)
        self.assertEqual(body["matched"], 1)
        self.assertEqual(body["members"][0]["username"], "zzlast")
        urls = [c.args[0] for c in mock_get.call_args_list]
        self.assertEqual(urls[0],
                         f"https://discord.com/api/v10/guilds/{GUILD_ID}/members?limit=1000")
        self.assertIn("&after=1999", urls[1])  # last id of first page


class TestRolesSearch(_DiscordLiveBase):
    URL = f"/api/roles/{GUILD_ID}"

    async def test_discord_path_filters_everyone_and_q_case_insensitive(self):
        payload = [
            {"id": "1", "name": "@everyone", "color": 0},
            {"id": 2, "name": "Admin Ekibi", "color": 255},
            {"id": "3", "name": "admin-yardımcı"},  # no color -> 0
            {"id": "4", "name": "Üye", "color": 7},
        ]
        db_calls = []
        with patch.object(api_main, "DISCORD_TOKEN", BOT_TOKEN), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(200, payload)) as mock_get, \
                patch.object(api_main, "get_db_connection",
                             _fake_connection_factory(_FakeDb(), db_calls)):
            resp = await self.client.get(
                self.URL, params={"q": "ADMIN"}, headers=_owner_headers())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"roles": [
            {"role_id": "2", "role_name": "Admin Ekibi", "role_color": 255,
             "id": "2", "name": "Admin Ekibi", "color": 255},
            {"role_id": "3", "role_name": "admin-yardımcı", "role_color": 0,
             "id": "3", "name": "admin-yardımcı", "color": 0},
        ]})
        mock_get.assert_called_once_with(
            f"https://discord.com/api/v10/guilds/{GUILD_ID}/roles",
            headers={"Authorization": f"Bot {BOT_TOKEN}"}, timeout=5)
        self.assertEqual(db_calls, [])  # if Discord succeeded, there is no DB fallback

    async def test_discord_path_limited_to_50(self):
        payload = [{"id": str(i), "name": f"Rol-{i:02d}", "color": i}
                   for i in range(60)]
        payload.insert(0, {"id": "0", "name": "@everyone", "color": 0})
        with patch.object(api_main, "DISCORD_TOKEN", BOT_TOKEN), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(200, payload)):
            resp = await self.client.get(self.URL, headers=_owner_headers())
        roles = resp.json()["roles"]
        self.assertEqual(len(roles), 50)
        self.assertEqual(roles[0]["name"], "Rol-00")
        self.assertEqual(roles[-1]["name"], "Rol-49")

    async def test_no_token_falls_back_to_db_with_q(self):
        db = _FakeDb(rows=[{"role_id": 900, "role_name": "Yedek Rol"}])
        with patch.object(api_main, "DISCORD_TOKEN", None), \
                patch.object(api_main.requests, "get") as mock_get, \
                patch.object(api_main, "get_db_connection",
                             _fake_connection_factory(db)):
            resp = await self.client.get(
                self.URL, params={"q": "Yedek"}, headers=_owner_headers())
        mock_get.assert_not_called()
        self.assertEqual(resp.json(), {"roles": [
            {"role_id": "900", "role_name": "Yedek Rol", "role_color": 0,
             "id": "900", "name": "Yedek Rol", "color": 0},
        ]})
        self.assertEqual(len(db.executed), 1)
        sql, params = db.executed[0]
        self.assertIn("FROM roles", sql)
        self.assertIn("LOWER(role_name) LIKE ?", sql)
        self.assertTrue(sql.rstrip().endswith("LIMIT 50"))
        self.assertEqual(list(params), [GUILD_ID, "%yedek%"])

    async def test_db_fallback_without_q_has_no_like(self):
        db = _FakeDb(rows=[{"role_id": "r1", "role_name": "Genel"}])
        with patch.object(api_main, "DISCORD_TOKEN", None), \
                patch.object(api_main, "get_db_connection",
                             _fake_connection_factory(db)):
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json()["roles"][0]["name"], "Genel")
        sql, params = db.executed[0]
        self.assertNotIn("LIKE", sql)
        self.assertEqual(list(params), [GUILD_ID])

    async def test_discord_non_200_falls_back_to_db(self):
        db = _FakeDb(rows=[{"role_id": "r2", "role_name": "DB Rolü"}])
        with patch.object(api_main, "DISCORD_TOKEN", BOT_TOKEN), \
                patch.object(api_main.requests, "get",
                             return_value=_FakeResp(503, [])):
            with patch.object(api_main, "get_db_connection",
                              _fake_connection_factory(db)):
                resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json()["roles"][0]["role_name"], "DB Rolü")
        self.assertEqual(len(db.executed), 1)

    async def test_discord_exception_falls_back_to_db(self):
        db = _FakeDb(rows=[{"role_id": "r3", "role_name": "Kurtarma"}])
        with patch.object(api_main, "DISCORD_TOKEN", BOT_TOKEN), \
                patch.object(api_main.requests, "get",
                             side_effect=ConnectionError("SECRET_CONN")):
            with patch.object(api_main, "get_db_connection",
                              _fake_connection_factory(db)):
                resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json()["roles"][0]["name"], "Kurtarma")
        self.assertNotIn("SECRET_CONN", resp.text)

    async def test_db_without_connection_returns_empty_roles(self):
        db = _FakeDb(conn=False, rows=[{"role_id": "r4", "role_name": "Görünmez"}])
        with patch.object(api_main, "DISCORD_TOKEN", None), \
                patch.object(api_main, "get_db_connection",
                             _fake_connection_factory(db)):
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json(), {"roles": []})
        self.assertEqual(db.executed, [])  # if there is no conn, no query is issued at all

    async def test_db_execute_error_returns_empty_roles_without_leak(self):
        db = _FakeDb(raise_on_execute=True)
        with patch.object(api_main, "DISCORD_TOKEN", None), \
                patch.object(api_main, "get_db_connection",
                             _fake_connection_factory(db)):
            resp = await self.client.get(self.URL, headers=_owner_headers())
        self.assertEqual(resp.json(), {"roles": []})
        self.assertNotIn("SECRET_DB_DOWN", resp.text)

    async def test_missing_token_401_and_outsider_guild_403(self):
        with patch.object(api_main, "DISCORD_TOKEN", BOT_TOKEN), \
                patch.object(api_main.requests, "get") as mock_get:
            resp401 = await self.client.get(self.URL)
            resp403 = await self.client.get(self.URL, headers=_outsider_headers())
        self.assertEqual(resp401.status_code, 401)
        self.assertEqual(resp403.status_code, 403)
        mock_get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
