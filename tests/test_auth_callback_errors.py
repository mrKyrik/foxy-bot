"""POST /api/auth/discord/callback hata dalı testleri (t_1113b716).

Kapsam: ``web/api/main.py:766-848`` ``discord_callback`` hata dalları:
- code yok -> 400 "Code is missing." (:773-774)
- token endpoint non-200 -> 400 jenerik mesaj; Discord gövdesi yanıt
  detail'ine sızmaz (:795-798, gövde yalnızca loglanır)
- token bağlantı hatası (exception) -> 400 jenerik mesaj (:802-804)
- token 200 ama ``access_token`` yok -> 400 (:806-808)
- ``/users/@me`` non-200 -> 400 (:818-819); NOT: ``except Exception``
  (:821) HTTPException'ı da yakaladığı için asıl detail
  "User information could not be obtained (connection error)." olur — test gerçek davranışı
  pinler.
- ``/users/@me`` exception -> 400 "... (Bağlantı)" (:821-822)
- ``/users/@me/guilds`` non-200 -> 400 "Server information could not be obtained."
  (:827-828; exception dalında :830-831 aynı detail)

Happy path kapsam dışı: tüm dallar ``_issue_refresh_token`` (:846/:266)
çağrılmadan önce kesilir; mock'lanıp çağrılmadığı assert edilir (sid
kasası / şema kararı t_3a3f2d07 ile kesişim yok).

Desen: tests/test_auth_refresh_happy.py (sahte aiohttp.ClientSession;
night/auth-refresh-happy-tests dalı) + tests/test_panel_auth_api.py
(ASGI httpx istemcisi, gerçek route + JSON detail sözleşmesi).
Canlı ağ/DB/.env yok; ClientSession ve `_issue_refresh_token` patch'li.
"""
import os
import sys
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402,F401  (test JWT_SECRET varsayılanı import'tan önce)
from web.api import main as api_main  # noqa: E402
from web.api.main import app  # noqa: E402

TOKEN_URL = "https://discord.com/api/oauth2/token"
ME_URL = "https://discord.com/api/v10/users/@me"
GUILDS_URL = "https://discord.com/api/v10/users/@me/guilds"

GENERIC_TOKEN_DETAIL = "Discord authorization error. Please try again."
SECRET_MARKER = "DISCORD_SECRET_BODY_xyzzy"
SECRET_CONN_MARKER = "SECRET_CONN_xyzzy"
FAKE_ACCESS_TOKEN = "fake-discord-access-token-for-test"
CODE = "test-auth-code-123"
REDIRECT_URI = "http://test/redirect"

USER_INFO = {"id": "user-1", "username": "emir", "avatar": "abc123"}


class _FakeResp:
    def __init__(self, status, payload=None, text=""):
        self.status = status
        self._payload = payload if payload is not None else {}
        self._text = text

    async def json(self):
        return self._payload

    async def text(self):
        return self._text


class _FakeRespCtx:
    def __init__(self, resp):
        self._resp = resp

    async def __aenter__(self):
        return self._resp

    async def __aexit__(self, *a):
        return False


def _make_fake_session_class(cfg, calls):
    """ClientSession factory (refresh-happy deseni).

    cfg anahtarları: token_status/token_payload/token_text/token_exc,
    me_status/me_payload/me_exc, guilds_status/guilds_payload/guilds_exc.
    post/get, aiohttp gibi sync metot olup async-context döner; exception
    senaryolarında çağrı anında raise eder (kod try içinde yakalar).
    Çağrılar `calls`'a {"method", "url", "data"/"headers", "timeout"}
    olarak yazılır.
    """

    class _FakeSession:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        def post(self, url, data=None, headers=None, timeout=None, **kw):
            calls.append({"method": "post", "url": url, "data": data,
                          "headers": headers, "timeout": timeout})
            if cfg.get("token_exc") is not None:
                raise cfg["token_exc"]
            return _FakeRespCtx(_FakeResp(
                cfg.get("token_status", 200),
                cfg.get("token_payload", {"access_token": FAKE_ACCESS_TOKEN}),
                cfg.get("token_text", "")))

        def get(self, url, headers=None, timeout=None, **kw):
            calls.append({"method": "get", "url": url,
                          "headers": headers, "timeout": timeout})
            if url == GUILDS_URL:
                if cfg.get("guilds_exc") is not None:
                    raise cfg["guilds_exc"]
                return _FakeRespCtx(_FakeResp(
                    cfg.get("guilds_status", 200),
                    cfg.get("guilds_payload", [])))
            if url == ME_URL:
                if cfg.get("me_exc") is not None:
                    raise cfg["me_exc"]
                return _FakeRespCtx(_FakeResp(
                    cfg.get("me_status", 200),
                    cfg.get("me_payload", USER_INFO)))
            raise AssertionError(f"beklenmeyen URL: {url}")

    return _FakeSession


class TestDiscordCallbackErrors(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Rate-limit sayacı testler arası taşınırsa 429 sürprizi çıkar.
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _post_callback(self, cfg, body=None):
        """POST callback; (response, calls, issue_mock, resolve_mock) döner."""
        calls = []
        fake_session_cls = _make_fake_session_class(cfg, calls)
        issue_mock = MagicMock(
            side_effect=AssertionError("_issue_refresh_token çağrılmamalı"))
        resolve_mock = AsyncMock(
            return_value=([], [], []))
        if body is None:
            body = {"code": CODE, "redirect_uri": REDIRECT_URI}
        with patch.object(api_main.aiohttp, "ClientSession", fake_session_cls), \
             patch.object(api_main, "_issue_refresh_token", issue_mock), \
             patch.object(api_main, "resolve_allowed_guilds", resolve_mock):
            res = await self.client.post(
                "/api/auth/discord/callback", json=body)
        # Happy path kapsam dışı: hiçbir hata dalı refresh token üretmez.
        issue_mock.assert_not_called()
        return res, calls, issue_mock, resolve_mock

    def _assert_400(self, res, expected_detail):
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json().get("detail"), expected_detail)

    def _assert_no_leak(self, res, marker):
        self.assertNotIn(marker, res.text)
        self.assertNotIn(marker, str(res.json().get("detail")))

    def _assert_token_call(self, calls):
        posts = [c for c in calls if c["method"] == "post"]
        self.assertEqual(len(posts), 1)
        post = posts[0]
        self.assertEqual(post["url"], TOKEN_URL)
        self.assertEqual(post["data"]["code"], CODE)
        self.assertEqual(post["data"]["grant_type"], "authorization_code")
        self.assertEqual(post["data"]["redirect_uri"], REDIRECT_URI)
        self.assertEqual(post["timeout"], 10)

    def _get_urls(self, calls):
        return [c["url"] for c in calls if c["method"] == "get"]

    # ------------------------------------------------------------ code yok

    async def test_missing_code_returns_400_code_eksik(self):
        for body in ({}, {"code": ""}, {"redirect_uri": REDIRECT_URI}):
            with self.subTest(body=body):
                res, calls, _issue, resolve_mock = await self._post_callback(
                    {}, body=body)
                self._assert_400(res, "Code is missing.")
                # Code kontrolü ClientSession'dan önce keser (:773 < :792).
                self.assertEqual(calls, [])
                resolve_mock.assert_not_awaited()

    # ------------------------------------------------------- token endpoint

    async def test_token_non_200_returns_generic_400_without_leak(self):
        cfg = {"token_status": 400,
               "token_text": f'{{"error": "{SECRET_MARKER}"}}'}
        res, calls, _issue, resolve_mock = await self._post_callback(cfg)
        self._assert_400(res, GENERIC_TOKEN_DETAIL)
        # Discord gövdesi yalnızca loglanır, yanıt detail'ine sızmaz (:796-798).
        self._assert_no_leak(res, SECRET_MARKER)
        self._assert_token_call(calls)
        self.assertEqual(self._get_urls(calls), [])
        resolve_mock.assert_not_awaited()

    async def test_token_connection_error_returns_generic_400(self):
        cfg = {"token_exc": api_main.aiohttp.ClientConnectionError(
            SECRET_CONN_MARKER)}
        res, calls, _issue, resolve_mock = await self._post_callback(cfg)
        self._assert_400(res, GENERIC_TOKEN_DETAIL)
        self._assert_no_leak(res, SECRET_CONN_MARKER)
        self._assert_token_call(calls)
        self.assertEqual(self._get_urls(calls), [])
        resolve_mock.assert_not_awaited()

    async def test_missing_access_token_returns_400(self):
        cfg = {"token_status": 200,
               "token_payload": {"token_type": "Bearer", "expires_in": 604800}}
        res, calls, _issue, resolve_mock = await self._post_callback(cfg)
        self._assert_400(res, "Access token could not be obtained.")
        self._assert_token_call(calls)
        # access_token yoksa @me'ye hiç gidilmez (:806-808).
        self.assertEqual(self._get_urls(calls), [])
        resolve_mock.assert_not_awaited()

    # ------------------------------------------------------------ /users/@me

    async def test_me_non_200_returns_400_baglanti_detail(self):
        cfg = {"me_status": 401, "me_payload": {"message": SECRET_MARKER}}
        res, calls, _issue, resolve_mock = await self._post_callback(cfg)
        # :819'un HTTPException'ı :821'deki except Exception'a yakalanır;
        # asıl detail "(Bağlantı)" varyantıdır (pinlenen gerçek davranış).
        self._assert_400(res, "User information could not be obtained (connection error).")
        self._assert_no_leak(res, SECRET_MARKER)
        self._assert_token_call(calls)
        self.assertEqual(self._get_urls(calls), [ME_URL])
        me_call = [c for c in calls if c["url"] == ME_URL][0]
        self.assertEqual(me_call["headers"]["Authorization"],
                         f"Bearer {FAKE_ACCESS_TOKEN}")
        self.assertEqual(me_call["timeout"], 10)
        resolve_mock.assert_not_awaited()

    async def test_me_connection_error_returns_400_baglanti_detail(self):
        cfg = {"me_exc": api_main.aiohttp.ClientConnectionError(
            SECRET_CONN_MARKER)}
        res, calls, _issue, resolve_mock = await self._post_callback(cfg)
        self._assert_400(res, "User information could not be obtained (connection error).")
        self._assert_no_leak(res, SECRET_CONN_MARKER)
        self.assertEqual(self._get_urls(calls), [ME_URL])
        resolve_mock.assert_not_awaited()

    # ------------------------------------------------------------- /guilds

    async def test_guilds_non_200_returns_400(self):
        cfg = {"guilds_status": 500,
               "guilds_payload": {"message": SECRET_MARKER}}
        res, calls, _issue, resolve_mock = await self._post_callback(cfg)
        self._assert_400(res, "Server information could not be obtained.")
        self._assert_no_leak(res, SECRET_MARKER)
        self.assertEqual(self._get_urls(calls), [ME_URL, GUILDS_URL])
        # guilds düşerse resolve/JWT aşamasına geçilmez (:828 < :833).
        resolve_mock.assert_not_awaited()

    async def test_guilds_connection_error_returns_400(self):
        cfg = {"guilds_exc": api_main.aiohttp.ClientConnectionError(
            SECRET_CONN_MARKER)}
        res, calls, _issue, resolve_mock = await self._post_callback(cfg)
        self._assert_400(res, "Server information could not be obtained.")
        self._assert_no_leak(res, SECRET_CONN_MARKER)
        self.assertEqual(self._get_urls(calls), [ME_URL, GUILDS_URL])
        resolve_mock.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
