"""Auth refresh happy-path tests (t_0fdd9b0d).

FINAL-4 update: the endpoint was adapted to the cookie-only
(web_sessions) contract — the refresh token arrives via an HttpOnly
cookie + X-Kumiho-Refresh: 1 header, and refresh_token is NOT returned
in the body (rotation happens via Set-Cookie).

`web/api/main.py:853-905` `refresh_token_endpoint` was previously only
called on error branches (test_webapi_error_leak.py:107-134); the
successful call was never pinned. Here the endpoint's success contract
and the cheap 401 branches are pinned with the real
`_issue_refresh_token` (sid vault) + a fake aiohttp.ClientSession
(@me/@me/guilds) + a patched `resolve_allowed_guilds`.

The callback happy-path (:766-848) is out of scope here.
"""
import json
import os
import sys
import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

os.environ.setdefault("JWT_SECRET", "p1-6-unit-test-secret")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import jwt as pyjwt
from fastapi import HTTPException
from starlette.requests import Request

from web.api import main as api_main

FAKE_DISCORD_TOKEN = "fake-discord-access-token-for-test"
USER_INFO = {"id": "user-1", "username": "emir", "avatar": "abc123"}
GUILDS_JSON = [{"id": "g1", "name": "Sunucu Bir"}, {"id": "g2", "name": "Sunucu Iki"}]
ALLOWED = ["g1"]
OWNED = ["g1"]
FORMATTED = [{"id": "g1", "name": "Sunucu Bir", "icon": None}]



def _fake_request(token):
    """Cookie-only refresh: a Request with the kumiho_refresh cookie + CSRF header."""
    headers = [
        (b"x-kumiho-refresh", b"1"),
        (b"cookie", ("kumiho_refresh=" + token).encode()),
    ]
    return Request({"type": "http", "headers": headers})


def _seed_memory_session(user_id="user-1"):
    """Opens a session with the real _issue_refresh_token + the memory-fallback vault."""
    incoming = api_main._issue_refresh_token(user_id)
    payload = pyjwt.decode(incoming, api_main.JWT_SECRET, algorithms=["HS256"])
    now = datetime.now(timezone.utc)
    api_main._memory_put(
        payload["sid"], user_id, FAKE_DISCORD_TOKEN, "fake-discord-refresh-token",
        now + timedelta(hours=1), now + timedelta(days=7))
    return incoming, payload


class _FakeResp:
    def __init__(self, status, payload):
        self.status = status
        self._payload = payload

    async def json(self):
        return self._payload

    async def text(self):
        return ""


class _FakeRespCtx:
    def __init__(self, resp):
        self._resp = resp

    async def __aenter__(self):
        return self._resp

    async def __aexit__(self, *a):
        return False


def _make_fake_session(me_status, guilds_status, calls):
    """ClientSession factory: get() is a sync method returning an async context.

    Calls are recorded in the `calls` list as (url, headers, timeout);
    no asserts are made inside get (the error would be buried in a
    generic 401). URL routing uses exact matching: /guilds is checked
    first (`.../@me` alone would also prefix-match `.../@me/guilds`).
    """

    class _FakeSession:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        def get(self, url, headers=None, timeout=None, **kw):
            calls.append({"url": url, "headers": headers, "timeout": timeout})
            if url == "https://discord.com/api/v10/users/@me/guilds":
                return _FakeRespCtx(_FakeResp(guilds_status, GUILDS_JSON))
            if url == "https://discord.com/api/v10/users/@me":
                return _FakeRespCtx(_FakeResp(me_status, USER_INFO))
            raise AssertionError(f"unexpected URL: {url}")

    return _FakeSession


class TestRefreshHappyPath(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        api_main._discord_token_store.clear()
        api_main._memory_sessions.clear()
        self.calls = []

    async def _call(self, me_status=200, guilds_status=200):
        # Real vault: a sid-bearing refresh JWT (cookie) + the Discord token in the memory vault.
        incoming, incoming_payload = _seed_memory_session()
        fake_session_cls = _make_fake_session(me_status, guilds_status, self.calls)
        resolve_mock = AsyncMock(return_value=(ALLOWED, OWNED, FORMATTED))
        before = datetime.now(timezone.utc)
        with patch.object(api_main.aiohttp, "ClientSession", fake_session_cls), \
             patch.object(api_main, "resolve_allowed_guilds", resolve_mock):
            response = await api_main.refresh_token_endpoint(_fake_request(incoming))
        after = datetime.now(timezone.utc)
        self.last_response = response
        result = json.loads(response.body)
        return result, incoming_payload, resolve_mock, before, after

    async def test_success_payload_and_access_jwt(self):
        result, _incoming_payload, resolve_mock, before, after = await self._call()

        # Success contract (:900): status/token/refresh_token/user
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["user"], USER_INFO)
        self.assertTrue(result["token"])
        # Cookie-only transition: the refresh token is NOT returned in the body, it arrives via Set-Cookie.
        self.assertNotIn("refresh_token", result)

        # Access JWT claims (:885-893)
        access = pyjwt.decode(
            result["token"], api_main.JWT_SECRET, algorithms=["HS256"])
        self.assertEqual(access["type"], "access")
        self.assertEqual(access["user_id"], "user-1")
        self.assertEqual(access["username"], "emir")
        self.assertEqual(access["allowed_guilds"], ALLOWED)
        self.assertEqual(access["owned_guilds"], OWNED)
        self.assertEqual(access["guilds_data"], FORMATTED)
        # exp ~15 min: tolerant relative to before/after the call
        self.assertGreaterEqual(
            access["exp"], int((before + timedelta(minutes=14)).timestamp()))
        self.assertLessEqual(
            access["exp"], int((after + timedelta(minutes=15)).timestamp()) + 5)
        self.assertGreater(access["exp"], int(time.time()))

        # Discord calls: in order @me then @me/guilds, with the token from the vault
        self.assertEqual(
            [c["url"] for c in self.calls],
            ["https://discord.com/api/v10/users/@me",
             "https://discord.com/api/v10/users/@me/guilds"])
        for c in self.calls:
            self.assertEqual(c["headers"]["Authorization"],
                             f"Bearer {FAKE_DISCORD_TOKEN}")
            self.assertIn("User-Agent", c["headers"])
            self.assertEqual(c["timeout"], 10)

        # resolve_allowed_guilds was awaited once with the fresh user/guilds data
        resolve_mock.assert_awaited_once()
        _session, user_info_arg, guilds_arg = resolve_mock.await_args.args
        self.assertEqual(user_info_arg, USER_INFO)
        self.assertEqual(guilds_arg, GUILDS_JSON)

    async def test_rotation_preserves_sid(self):
        result, incoming_payload, _mock, _b, _a = await self._call()

        set_cookie = self.last_response.headers.get("set-cookie", "")
        rotated_token = set_cookie.split("kumiho_refresh=")[1].split(";")[0]
        rotated = pyjwt.decode(
            rotated_token, api_main.JWT_SECRET, algorithms=["HS256"])
        # The same sid is preserved on rotation (:898)
        self.assertEqual(rotated["sid"], incoming_payload["sid"])
        self.assertEqual(rotated["type"], "refresh")
        self.assertEqual(rotated["user_id"], "user-1")
        self.assertNotIn("discord_access_token", rotated)
        # The memory vault still holds the same Discord token
        sess = api_main._memory_sessions.get(incoming_payload["sid"])
        self.assertIsNotNone(sess)
        self.assertEqual(sess["access_token"], FAKE_DISCORD_TOKEN)

    async def test_me_non_200_returns_401(self):
        incoming, _payload = _seed_memory_session()
        fake_session_cls = _make_fake_session(401, 200, self.calls)
        resolve_mock = AsyncMock(return_value=(ALLOWED, OWNED, FORMATTED))
        with patch.object(api_main.aiohttp, "ClientSession", fake_session_cls), \
             patch.object(api_main, "resolve_allowed_guilds", resolve_mock):
            with self.assertRaises(HTTPException) as cm:
                await api_main.refresh_token_endpoint(_fake_request(incoming))
        self.assertEqual(cm.exception.status_code, 401)
        self.assertEqual(cm.exception.detail, "Discord session has expired.")
        # When @me fails, guilds is never requested and resolve is not called (:872-73)
        self.assertEqual(len(self.calls), 1)
        resolve_mock.assert_not_awaited()

    async def test_guilds_non_200_returns_401(self):
        incoming, _payload = _seed_memory_session()
        fake_session_cls = _make_fake_session(200, 503, self.calls)
        resolve_mock = AsyncMock(return_value=(ALLOWED, OWNED, FORMATTED))
        with patch.object(api_main.aiohttp, "ClientSession", fake_session_cls), \
             patch.object(api_main, "resolve_allowed_guilds", resolve_mock):
            with self.assertRaises(HTTPException) as cm:
                await api_main.refresh_token_endpoint(_fake_request(incoming))
        self.assertEqual(cm.exception.status_code, 401)
        self.assertEqual(cm.exception.detail, "Discord servers could not be obtained.")
        # @me succeeds, guilds fails -> resolve is not called (:878-79)
        self.assertEqual(len(self.calls), 2)
        resolve_mock.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
