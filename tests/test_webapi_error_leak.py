"""web/api raw-error leak tests (t_fc1c882e).

Asserts that the callback/refresh/banner/voice-kick details contain no exception text
and that inner refresh HTTPExceptions are preserved.
DB/Discord network calls are mocked; handlers are called directly.
"""
import os
import sys
import time
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

import jwt
from fastapi import HTTPException

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from web.api import main as api_main


# ---------------------------------------------------------------- callback

class _FakeTokenResponse:
    status = 400

    async def text(self):
        return "SECRET_ERR_TEXT invalid_grant"

    async def json(self):
        return {}


class _FakeRespCtx:
    def __init__(self, resp):
        self._resp = resp

    async def __aenter__(self):
        return self._resp

    async def __aexit__(self, *a):
        return False


class _FakeSessionErr:
    def __init__(self, *a, **kw):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    def post(self, *a, **kw):
        return _FakeRespCtx(_FakeTokenResponse())


class _FakeSessionRaise:
    def __init__(self, *a, **kw):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    def post(self, *a, **kw):
        raise ConnectionError("SECRET_CONN host=db.internal:1521")


class _FakeRequest:
    async def json(self):
        return {"code": "abc", "redirect_uri": "http://localhost/cb"}


class TestCallbackLeak(unittest.IsolatedAsyncioTestCase):
    async def test_token_error_body_not_in_detail(self):
        with patch.object(api_main.aiohttp, "ClientSession", _FakeSessionErr):
            with self.assertRaises(HTTPException) as cm:
                await api_main.discord_callback(_FakeRequest())
        self.assertEqual(cm.exception.status_code, 400)
        self.assertEqual(cm.exception.detail,
                         "Discord authorization error. Please try again.")
        self.assertNotIn("SECRET_ERR_TEXT", cm.exception.detail)
        self.assertNotIn("invalid_grant", cm.exception.detail)

    async def test_connection_error_not_in_detail(self):
        with patch.object(api_main.aiohttp, "ClientSession", _FakeSessionRaise):
            with self.assertRaises(HTTPException) as cm:
                await api_main.discord_callback(_FakeRequest())
        self.assertEqual(cm.exception.status_code, 400)
        self.assertNotIn("SECRET_CONN", cm.exception.detail)
        self.assertNotIn("db.internal", cm.exception.detail)


# ------------------------------------------------------------------ refresh

def _refresh_token(payload):
    payload.setdefault("exp", datetime.utcnow() + timedelta(days=1))
    return jwt.encode(payload, api_main.JWT_SECRET, algorithm="HS256")


def _cookie_request(token):
    """Cookie-only refresh contract: kumiho_refresh cookie + CSRF header (FINAL-4)."""
    from starlette.requests import Request as _Request
    headers = [
        (b"x-kumiho-refresh", b"1"),
        (b"cookie", ("kumiho_refresh=" + token).encode()),
    ]
    return _Request({"type": "http", "headers": headers})


class TestRefreshLeak(unittest.IsolatedAsyncioTestCase):
    async def test_wrong_type_http_exception_preserved(self):
        # The inner HTTPException (401 "Gecersiz token tipi.") must be preserved, with its
        # detail, by the outer except without being swallowed.
        tok = _refresh_token({"type": "access", "user_id": "1"})
        with self.assertRaises(HTTPException) as cm:
            await api_main.refresh_token_endpoint(_cookie_request(tok))
        self.assertEqual(cm.exception.status_code, 401)
        self.assertEqual(cm.exception.detail, "Invalid token type.")

    async def test_missing_discord_token_preserved(self):
        # FINAL-4 cookie-only: a token without sid / with no session yields "Oturum bulunamadı".
        tok = _refresh_token({"type": "refresh", "user_id": "1"})
        with self.assertRaises(HTTPException) as cm:
            await api_main.refresh_token_endpoint(_cookie_request(tok))
        self.assertEqual(cm.exception.status_code, 401)
        self.assertEqual(cm.exception.detail, "Session not found.")

    async def test_invalid_jwt_detail_generic_no_leak(self):
        with self.assertRaises(HTTPException) as cm:
            await api_main.refresh_token_endpoint(_cookie_request("not-a-jwtSECRET"))
        self.assertEqual(cm.exception.status_code, 401)
        self.assertEqual(cm.exception.detail,
                         "Refresh token is invalid or expired.")
        self.assertNotIn("Signature", cm.exception.detail)
        self.assertNotIn("not enough segments", cm.exception.detail)


# --------------------------------------------------------------- voice kick

class _FakeRequestsModule:
    class _Resp:
        def __init__(self, status_code, payload=None, text=""):
            self.status_code = status_code
            self._payload = payload or {}
            self.text = text

        def json(self):
            return self._payload

    @staticmethod
    def get(url, headers=None, **kw):
        return _FakeRequestsModule._Resp(200, {"guild_id": "g123"})

    @staticmethod
    def patch(url, json=None, headers=None, **kw):
        return _FakeRequestsModule._Resp(
            403, text="SECRET_KICK_BODY Missing Permissions")


class TestVoiceKickLeak(unittest.IsolatedAsyncioTestCase):
    async def test_kick_error_generic(self):
        fake_requests = _FakeRequestsModule()
        # the handler does `import requests`; swap sys.modules temporarily
        import types
        mod = types.ModuleType("requests")
        mod.get = fake_requests.get
        mod.patch = fake_requests.patch
        with patch.object(api_main, "DISCORD_TOKEN", "bot-token"), \
             patch.dict(sys.modules, {"requests": mod}), \
             patch.object(api_main, "get_db_connection",
                          lambda *a, **kw: _closed_conn()):
            result = await api_main.kick_voice_room_user(
                "c123", "u456", payload={"user_id": "owner1"})
        self.assertEqual(result,
                         {"error": "The user could not be kicked from the room. Please try again later."})
        self.assertNotIn("SECRET_KICK_BODY", result["error"])
        self.assertNotIn("403", result["error"])


async def _closed_owner_conn():
    # kick handler: the owner-check DB query is inside try/except; the conn-None path
    return _FakeDb({"owner_id": "owner1"})


class _FakeCursor:
    def __init__(self, row):
        self._row = row
        self.rowcount = 1

    async def execute(self, *a, **kw):
        pass

    async def fetchone(self):
        return self._row


class _FakeDb:
    def __init__(self, row):
        self.conn = object()
        self._row = row

    def cursor(self):
        return _FakeCursor(self._row)

    async def commit(self):
        pass

    async def close(self):
        pass


class _FakeDbCtx:
    def __init__(self, db):
        self._db = db

    async def __aenter__(self):
        return self._db

    async def __aexit__(self, *a):
        return False


def _closed_conn():
    return _closed_owner_conn()


# ------------------------------------------------------------------- banner

class _FakeBannerCursor:
    rowcount = 1

    async def execute(self, *a, **kw):
        pass

    async def fetchone(self):
        return {"user_id": "987654321", "expires_at": int(time.time()) + 600}


class _FakeBannerDb:
    conn = object()

    def cursor(self):
        return _FakeBannerCursor()

    async def commit(self):
        pass


class _FakeBannerCtx:
    async def __aenter__(self):
        return _FakeBannerDb()

    async def __aexit__(self, *a):
        return False


class _FakeUpload:
    async def read(self):
        # corrupt content that passes the PNG magic bytes and blows up in PIL
        return b"\x89PNG\r\n\x1a\n" + b"SECRET_PIL_GARBAGE" * 64


async def _fake_get_db_connection(*a, **kw):
    return _FakeBannerCtx()


class TestBannerLeak(unittest.IsolatedAsyncioTestCase):
    async def test_pil_error_not_in_detail(self):
        with patch.object(api_main, "get_db_connection",
                          _fake_get_db_connection):
            with self.assertRaises(HTTPException) as cm:
                await api_main.upload_banner(
                    token="tok", file=_FakeUpload(),
                    bar_color="#10B981", border_color="#00C8FF",
                    border_width=6, overlay_opacity=60,
                    name_color="#FFFFFF", blur_amount=0)
        self.assertEqual(cm.exception.status_code, 400)
        self.assertTrue(cm.exception.detail.startswith("The image could not be processed."))
        self.assertNotIn("SECRET_PIL_GARBAGE", cm.exception.detail)
        self.assertNotIn("cannot identify", cm.exception.detail)
        self.assertNotIn("BytesIO", cm.exception.detail)


# ----------------------------------------------------- remaining 4 handlers (B)

class _FakeRaiseCursor:
    async def execute(self, *a, **kw):
        raise RuntimeError("SECRET_ORACLE ORA-12170 host=db.internal:1521")

    async def fetchone(self):
        return None


class _FakeRaiseDb:
    def cursor(self):
        return _FakeRaiseCursor()

    async def commit(self):
        pass

    async def close(self):
        pass


async def _fake_raise_conn(*a, **kw):
    return _FakeRaiseDb()


class TestRemainingHandlerLeaks(unittest.IsolatedAsyncioTestCase):
    async def test_get_voice_room_generic_no_leak(self):
        with patch.object(api_main, "get_db_connection", _fake_raise_conn):
            with self.assertLogs(api_main.logger, level="ERROR"):
                result = await api_main.get_voice_room_live(
                    "c123", _={"user_id": "u1"})
        self.assertEqual(
            result,
            {"error": "Room information could not be obtained. Please try again later."})
        self.assertNotIn("SECRET_ORACLE", result["error"])
        self.assertNotIn("ORA-12170", result["error"])

    async def test_get_voice_settings_generic_no_leak(self):
        with patch.object(api_main, "get_db_connection", _fake_raise_conn):
            with self.assertLogs(api_main.logger, level="ERROR"):
                result = await api_main.get_user_voice_settings(
                    "u1", payload={"user_id": "u1"})
        self.assertEqual(
            result,
            {"error": "Voice settings could not be obtained. Please try again later."})
        self.assertNotIn("SECRET_ORACLE", result["error"])

    async def test_patch_voice_settings_generic_no_leak(self):
        with patch.object(api_main, "get_db_connection", _fake_raise_conn):
            with self.assertLogs(api_main.logger, level="ERROR"):
                result = await api_main.update_user_voice_settings(
                    "u1", api_main.PrivateVoiceSettingsUpdate(),
                    guild_id="g1", payload={"user_id": "u1"})
        self.assertEqual(
            result,
            {"error": "Voice settings could not be updated. Please try again later."})
        self.assertNotIn("SECRET_ORACLE", result["error"])

    async def test_manual_setup_generic_no_leak(self):
        with patch.object(api_main, "get_db_connection", _fake_raise_conn):
            with self.assertLogs(api_main.logger, level="ERROR"):
                result = await api_main.setup_manual_private_voice(
                    "g1",
                    api_main.ManualVoiceSetup(category_id="cat1", hub_id="hub1"),
                    _={})
        self.assertEqual(
            result,
            {"error": "The room system could not be configured. Please try again later."})
        self.assertNotIn("SECRET_ORACLE", result["error"])


class TestVerifyGuildAccessLog(unittest.IsolatedAsyncioTestCase):
    async def test_forbidden_logs_warning_not_print(self):
        payload = {"allowed_guilds": ["g-allowed"], "user_id": "u1"}
        with self.assertLogs(api_main.logger, level="WARNING") as cm:
            with self.assertRaises(HTTPException) as exc:
                await api_main.verify_guild_access("g-denied", payload=payload)
        self.assertEqual(exc.exception.status_code, 403)
        self.assertEqual(exc.exception.detail, "You do not have permission to manage this server.")
        joined = "\n".join(cm.output)
        self.assertIn("403 ERROR PREVENTED", joined)
        self.assertIn("g-denied", joined)
        self.assertIn("g-allowed", joined)


if __name__ == "__main__":
    unittest.main()
