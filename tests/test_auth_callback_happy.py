"""POST /api/auth/discord/callback happy-path tests (t_d46492d3).

Pins web/api/main.py:766-848, especially :806-848 (the user/guilds
calls after the token exchange, resolve_allowed_guilds, the access
JWT, _issue_refresh_token). Existing coverage includes only the error
branches (tests/test_webapi_error_leak.py:80-104).

Fake aiohttp.ClientSession: token POST 200+access_token ->
/users/@me 200 -> /users/@me/guilds 200. resolve_allowed_guilds and
_issue_refresh_token are pinned with a mock/sentinel.

Note: _issue_refresh_token is pinned with a mock sentinel; however,
no strict dependency is placed on refresh_token being present in the
response body (the t_3a3f2d07 schema design may move the refresh token
to a cookie). What is pinned is the call itself (arguments + order),
not a body field.
"""
import os
import sys
import time
import unittest
from unittest.mock import AsyncMock, Mock, patch

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import jwt as pyjwt

from web.api import main as api_main

CODE = "fake-oauth-code"
CODE_VERIFIER = "fake-pkce-verifier"
REDIRECT_URI = "http://localhost/cb"
DISCORD_ACCESS_TOKEN = "fake-discord-access-token"

USER_INFO = {"id": "user-42", "username": "emir", "avatar": None}
GUILDS_DATA = [
    {"id": "guild-1", "name": "Guild One", "icon": None, "owner": True},
    {"id": "guild-2", "name": "Guild Two", "icon": None, "permissions": "32"},
]
ALLOWED_GUILDS = ["guild-1", "guild-2"]
OWNED_GUILDS = ["guild-1"]
FORMATTED_GUILDS = [
    {"id": "guild-1", "name": "Guild One", "icon": None},
    {"id": "guild-2", "name": "Guild Two", "icon": None},
]
REFRESH_SENTINEL = "refresh-sentinel-not-a-real-token"


class _FakeResp:
    def __init__(self, status=200, payload=None):
        self.status = status
        self._payload = payload if payload is not None else {}

    async def text(self):
        return ""

    async def json(self):
        return self._payload


class _FakeRespCtx:
    def __init__(self, resp):
        self._resp = resp

    async def __aenter__(self):
        return self._resp

    async def __aexit__(self, *a):
        return False


class _FakeSession:
    """Recording fake aiohttp.ClientSession.

    post/get must be plain methods returning _FakeRespCtx, not async
    functions: the handler uses `async with session.post(...)`.
    """

    calls = []
    instances = []

    def __init__(self, *a, **kw):
        type(self).instances.append(self)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    def post(self, url, **kw):
        type(self).calls.append(("POST", url, kw))
        return _FakeRespCtx(_FakeResp(200, {"access_token": DISCORD_ACCESS_TOKEN}))

    def get(self, url, **kw):
        type(self).calls.append(("GET", url, kw))
        if url.endswith("/users/@me/guilds"):
            return _FakeRespCtx(_FakeResp(200, GUILDS_DATA))
        if url.endswith("/users/@me"):
            return _FakeRespCtx(_FakeResp(200, USER_INFO))
        raise AssertionError(f"unexpected GET url: {url}")


class _FakeRequest:
    def __init__(self, payload):
        self._payload = payload

    async def json(self):
        return self._payload


class TestAuthCallbackHappyPath(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        _FakeSession.calls = []
        _FakeSession.instances = []

    async def _run_callback(self, request_payload):
        resolve_mock = AsyncMock(
            return_value=(ALLOWED_GUILDS, OWNED_GUILDS, FORMATTED_GUILDS))
        refresh_mock = Mock(return_value=REFRESH_SENTINEL)
        manager = Mock()
        manager.attach_mock(resolve_mock, "resolve_allowed_guilds")
        manager.attach_mock(refresh_mock, "_issue_refresh_token")
        before = int(time.time())
        with patch.object(api_main.aiohttp, "ClientSession", _FakeSession), \
                patch.object(api_main, "resolve_allowed_guilds", resolve_mock), \
                patch.object(api_main, "_issue_refresh_token", refresh_mock):
            result = await api_main.discord_callback(_FakeRequest(request_payload))
        # FINAL-4: the callback returns a JSONResponse (refresh only in an HttpOnly cookie).
        self._last_response = result
        if hasattr(result, "body"):
            import json as _json
            result = _json.loads(result.body)
        return result, resolve_mock, refresh_mock, manager, before

    async def test_happy_path_call_order_bearer_and_code_verifier(self):
        result, resolve_mock, refresh_mock, manager, _ = await self._run_callback({
            "code": CODE,
            "redirect_uri": REDIRECT_URI,
            "code_verifier": CODE_VERIFIER,
        })

        # --- call order: token POST -> @me -> @me/guilds -----------------
        self.assertEqual(
            [(method, url) for method, url, _kw in _FakeSession.calls],
            [
                ("POST", "https://discord.com/api/oauth2/token"),
                ("GET", "https://discord.com/api/v10/users/@me"),
                ("GET", "https://discord.com/api/v10/users/@me/guilds"),
            ],
        )

        # --- token POST data/headers: code_verifier forwarding (:784-785) -----
        post_kw = _FakeSession.calls[0][2]
        self.assertEqual(post_kw["data"]["code"], CODE)
        self.assertEqual(post_kw["data"]["redirect_uri"], REDIRECT_URI)
        self.assertEqual(post_kw["data"]["code_verifier"], CODE_VERIFIER)
        self.assertEqual(post_kw["data"]["grant_type"], "authorization_code")
        self.assertEqual(post_kw["data"]["client_id"], api_main.DISCORD_CLIENT_ID)
        self.assertEqual(post_kw["data"]["client_secret"], api_main.DISCORD_CLIENT_SECRET)
        self.assertEqual(post_kw["headers"]["Content-Type"],
                         "application/x-www-form-urlencoded")

        # --- Bearer header on both GETs ------------------------------
        for _method, _url, kw in _FakeSession.calls[1:]:
            self.assertEqual(kw["headers"]["Authorization"],
                             f"Bearer {DISCORD_ACCESS_TOKEN}")

        # --- resolve_allowed_guilds arguments (:833) ----------------------
        resolve_mock.assert_awaited_once()
        args = resolve_mock.await_args.args
        self.assertEqual(len(args), 3)
        self.assertIs(args[0], _FakeSession.instances[0])
        self.assertEqual(args[1], USER_INFO)
        self.assertIs(args[1], USER_INFO)
        self.assertEqual(args[2], GUILDS_DATA)
        self.assertIs(args[2], GUILDS_DATA)

        # --- _issue_refresh_token sentinel pin (:846) + order ---------------
        # resolve is called before _issue.
        self.assertEqual(
            [c[0] for c in manager.mock_calls],
            ["resolve_allowed_guilds", "_issue_refresh_token"],
        )
        # FINAL-4: _issue_refresh_token(user_id, sid=..., exp=...) — the Discord
        # access token is no longer passed as an argument (stored in web_sessions).
        refresh_mock.assert_called_once()
        self.assertEqual(refresh_mock.call_args.args[0], USER_INFO["id"])
        self.assertIn("sid", refresh_mock.call_args.kwargs)
        self.assertIn("exp", refresh_mock.call_args.kwargs)
        # The refresh token is not in the body; the sentinel is in the HttpOnly Set-Cookie.
        self.assertNotIn("refresh_token", result)
        self.assertIn(REFRESH_SENTINEL,
                      self._last_response.headers.get("set-cookie", ""))

        # --- response contract ----------------------------------------------
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["user"], USER_INFO)
        self.assertIn("token", result)

    async def test_happy_path_access_jwt_claims(self):
        result, _resolve, _refresh, _manager, before = await self._run_callback({
            "code": CODE,
            "redirect_uri": REDIRECT_URI,
            "code_verifier": CODE_VERIFIER,
        })
        after = int(time.time())

        payload = pyjwt.decode(result["token"], api_main.JWT_SECRET,
                               algorithms=["HS256"])
        self.assertEqual(payload["type"], "access")
        self.assertEqual(payload["user_id"], USER_INFO["id"])
        self.assertEqual(payload["username"], USER_INFO["username"])
        self.assertEqual(payload["allowed_guilds"], ALLOWED_GUILDS)
        self.assertEqual(payload["owned_guilds"], OWNED_GUILDS)
        self.assertEqual(payload["guilds_data"], FORMATTED_GUILDS)
        # ~15 min exp (:843): no overflow beyond the window.
        self.assertGreaterEqual(payload["exp"] - before, 14 * 60)
        self.assertLessEqual(payload["exp"] - after, 15 * 60 + 5)
        # The Discord access token must not be embedded in the local JWT.
        self.assertNotIn(DISCORD_ACCESS_TOKEN, result["token"])
        self.assertNotIn("discord_access_token", payload)

    async def test_no_code_verifier_omitted_and_redirect_uri_fallback(self):
        await self._run_callback({"code": CODE})

        post_kw = _FakeSession.calls[0][2]
        # If code_verifier is absent, no key is added to token_data (:784).
        self.assertNotIn("code_verifier", post_kw["data"])
        # If redirect_uri is not given, fall back to the module constant (:770).
        self.assertEqual(post_kw["data"]["redirect_uri"],
                         api_main.DISCORD_REDIRECT_URI)


if __name__ == "__main__":
    unittest.main()
