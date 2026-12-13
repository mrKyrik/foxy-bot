"""P1-6 follow-up: web_sessions store + HttpOnly refresh cookie endpoint tests.

The DB layer is replaced with a fake (in-memory) connection; Discord HTTP is faked
with a fake aiohttp session. No live Oracle/Discord is contacted.
"""
import asyncio
import base64
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

os.environ.setdefault("JWT_SECRET", "web-sessions-unit-test-secret")
os.environ.setdefault("TOKEN_ENCRYPTION_KEY", base64.b64encode(b"\x01" * 32).decode())

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import jwt as pyjwt
from fastapi.testclient import TestClient

from web.api import main
from web.api.main import JWT_SECRET, _discord_token_store, _memory_sessions

USER_ID = "123456789012345678"
ACCESS = "fake-discord-access-token"
DISCORD_REFRESH = "fake-discord-refresh-token"
CSRF = {"X-Kumiho-Refresh": "1"}


class FakeCursor:
    def __init__(self, db):
        self.db = db
        self.rowcount = 0

    async def execute(self, query, params=()):
        self.db.queries.append((query, params))
        q = " ".join(query.split()).upper()
        if q.startswith("INSERT INTO WEB_SESSIONS"):
            sid, user_id, acc_enc, ref_enc, acc_exp, exp, _lr = params
            self.db.rows[sid] = {
                "sid": sid, "user_id": user_id,
                "access_token_enc": acc_enc, "refresh_token_enc": ref_enc,
                "access_expires_at": acc_exp, "expires_at": exp,
            }
            self.rowcount = 1
        elif q.startswith("UPDATE WEB_SESSIONS"):
            if "REFRESH_TOKEN_ENC = ?" in q and "WHERE" in q:
                acc_enc, ref_enc, acc_exp, exp, _lr, sid, old_enc = params
                row = self.db.rows.get(sid)
                if row and row["refresh_token_enc"] == old_enc:
                    row.update({"access_token_enc": acc_enc, "refresh_token_enc": ref_enc,
                                "access_expires_at": acc_exp, "expires_at": exp})
                    self.rowcount = 1
                else:
                    self.rowcount = 0
            else:
                exp, _lr, sid = params
                if sid in self.db.rows:
                    self.db.rows[sid]["expires_at"] = exp
                    self.rowcount = 1
        elif q.startswith("DELETE FROM WEB_SESSIONS"):
            self.rowcount = 1 if self.db.rows.pop(params[0], None) else 0
        else:
            raise AssertionError(f"unexpected SQL: {query}")

    async def close(self):
        pass


class FakeConn:
    def __init__(self, db):
        self.db = db
        self.conn = object()  # truthy: as if a connection exists

    def cursor(self):
        return FakeCursor(self.db)

    async def commit(self):
        pass

    async def fetchone(self, query, params=()):
        self.db.queries.append((query, params))
        row = self.db.rows.get(params[0])
        return dict(row) if row else None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class FakeDB:
    def __init__(self):
        self.rows = {}
        self.queries = []

    async def get_connection(self):
        return FakeConn(self)


class FakeResp:
    def __init__(self, status, payload):
        self.status = status
        self._payload = payload

    async def json(self):
        return self._payload

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class FakeDiscordSession:
    grant_payload = {"access_token": "grant-access-token",
                     "refresh_token": "grant-refresh-token", "expires_in": 604800}
    grant_calls = []

    def __init__(self, *a, **kw):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def get(self, url, **kw):
        if url.endswith("/users/@me/guilds"):
            return FakeResp(200, [])
        return FakeResp(200, {"id": USER_ID, "username": "tester"})

    def post(self, url, data=None, **kw):
        FakeDiscordSession.grant_calls.append(data)
        return FakeResp(200, dict(FakeDiscordSession.grant_payload))


async def fake_resolve_allowed_guilds(session, user_info, guilds_data):
    return [ ], [], []


class WebSessionsBase(unittest.TestCase):
    def setUp(self):
        _discord_token_store.clear()
        _memory_sessions.clear()
        self.db = FakeDB()
        FakeDiscordSession.grant_calls = []
        self._patches = [
            mock.patch.object(main, "get_db_connection", self.db.get_connection),
            mock.patch.object(main, "resolve_allowed_guilds", fake_resolve_allowed_guilds),
            mock.patch.object(main.aiohttp, "ClientSession", FakeDiscordSession),
        ]
        for p in self._patches:
            p.start()
        self.addCleanup(lambda: [p.stop() for p in reversed(self._patches)])
        self.client = TestClient(main.app, raise_server_exceptions=False)

    def seed(self, access_expires_delta=timedelta(hours=1), discord_refresh=DISCORD_REFRESH):
        now = datetime.now(timezone.utc)
        sid = "sid-test-1"
        asyncio.run(main._persist_web_session(
            sid, USER_ID, ACCESS, discord_refresh,
            now + access_expires_delta, now + timedelta(days=7)))
        jwt_token = main._issue_refresh_token(USER_ID, sid=sid, exp=now + timedelta(days=7))
        return sid, jwt_token

    def refresh(self, jwt_token, headers=CSRF):
        return self.client.post("/api/auth/refresh", headers=headers,
                                cookies={"kumiho_refresh": jwt_token})


class TestPersistLoad(WebSessionsBase):
    def test_persist_uses_on_conflict_upsert_and_stores_encrypted(self):
        sid, _ = self.seed()
        inserts = [q for q in self.db.queries if q[0].startswith("INSERT INTO web_sessions")]
        self.assertEqual(len(inserts), 1)
        self.assertIn("ON CONFLICT (sid) DO UPDATE", inserts[0][0])
        flat_params = str(inserts[0][1])
        self.assertNotIn(ACCESS, flat_params)
        self.assertNotIn(DISCORD_REFRESH, flat_params)
        self.assertTrue(inserts[0][1][2].startswith("v1:"))
        self.assertIn(sid, self.db.rows)

    def test_load_roundtrip(self):
        sid, _ = self.seed()
        sess = asyncio.run(main._load_web_session(sid))
        self.assertEqual(sess["source"], "db")
        self.assertEqual(sess["access_token"], ACCESS)
        self.assertEqual(sess["discord_refresh_token"], DISCORD_REFRESH)
        self.assertEqual(sess["user_id"], USER_ID)

    def test_unknown_sid_none(self):
        self.assertIsNone(asyncio.run(main._load_web_session("yok")))


class TestMemoryFallback(unittest.TestCase):
    def setUp(self):
        _discord_token_store.clear()
        _memory_sessions.clear()

    def test_no_db_connection_falls_back_to_memory(self):
        async def no_conn():
            return main.AsyncOracleConnection(None, None)

        now = datetime.now(timezone.utc)
        with mock.patch.object(main, "get_db_connection", no_conn):
            persisted = asyncio.run(main._persist_web_session(
                "sid-mem", USER_ID, ACCESS, DISCORD_REFRESH,
                now + timedelta(hours=1), now + timedelta(days=7)))
            self.assertFalse(persisted)
            sess = asyncio.run(main._load_web_session("sid-mem"))
        self.assertEqual(sess["source"], "memory")
        self.assertEqual(sess["access_token"], ACCESS)
        self.assertEqual(sess["discord_refresh_token"], DISCORD_REFRESH)

    def test_missing_table_falls_back_to_memory(self):
        db = FakeDB()

        class ExplodingCursor(FakeCursor):
            async def execute(self, query, params=()):
                raise Exception("ORA-00942: table or view does not exist")

        class ExplodingConn(FakeConn):
            def cursor(self):
                return ExplodingCursor(self.db)

        async def exploding_conn():
            return ExplodingConn(db)

        now = datetime.now(timezone.utc)
        with mock.patch.object(main, "get_db_connection", exploding_conn):
            persisted = asyncio.run(main._persist_web_session(
                "sid-mem2", USER_ID, ACCESS, DISCORD_REFRESH,
                now + timedelta(hours=1), now + timedelta(days=7)))
            self.assertFalse(persisted)
            sess = asyncio.run(main._load_web_session("sid-mem2"))
        self.assertEqual(sess["access_token"], ACCESS)


class TestRefreshEndpoint(WebSessionsBase):
    def test_refresh_cookie_only_success_no_body_token(self):
        _, jwt_token = self.seed()
        res = self.refresh(jwt_token)
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertIn("token", body)
        self.assertNotIn("refresh_token", body)
        set_cookie = res.headers.get("set-cookie", "").lower()
        self.assertIn("kumiho_refresh=", set_cookie)
        self.assertIn("httponly", set_cookie)
        self.assertIn("secure", set_cookie)
        self.assertIn("samesite=lax", set_cookie)
        self.assertIn("path=/api/auth", set_cookie)

    def test_refresh_without_csrf_header_403(self):
        _, jwt_token = self.seed()
        self.assertEqual(self.refresh(jwt_token, headers={}).status_code, 403)

    def test_refresh_without_cookie_401(self):
        res = self.client.post("/api/auth/refresh", headers=CSRF)
        self.assertEqual(res.status_code, 401)

    def test_refresh_body_token_not_accepted(self):
        # Sharp cookie-only switch: a refresh_token in the body no longer works.
        _, jwt_token = self.seed()
        res = self.client.post("/api/auth/refresh", headers=CSRF,
                               json={"refresh_token": jwt_token})
        self.assertEqual(res.status_code, 401)

    def test_legacy_claim_token_rejected(self):
        legacy = pyjwt.encode(
            {"type": "refresh", "user_id": USER_ID, "discord_access_token": ACCESS,
             "exp": datetime.now(timezone.utc) + timedelta(days=7)},
            JWT_SECRET, algorithm="HS256")
        self.assertEqual(self.refresh(legacy).status_code, 401)

    def test_expired_access_uses_discord_refresh_grant(self):
        sid, jwt_token = self.seed(access_expires_delta=timedelta(minutes=-1))
        res = self.refresh(jwt_token)
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(len(FakeDiscordSession.grant_calls), 1)
        self.assertEqual(FakeDiscordSession.grant_calls[0]["grant_type"], "refresh_token")
        self.assertEqual(FakeDiscordSession.grant_calls[0]["refresh_token"], DISCORD_REFRESH)
        sess = asyncio.run(main._load_web_session(sid))
        self.assertEqual(sess["access_token"], "grant-access-token")
        self.assertEqual(sess["discord_refresh_token"], "grant-refresh-token")

    def test_expired_session_401(self):
        now = datetime.now(timezone.utc)
        sid = "sid-expired"
        asyncio.run(main._persist_web_session(
            sid, USER_ID, ACCESS, DISCORD_REFRESH,
            now + timedelta(hours=1), now - timedelta(days=1)))
        jwt_token = main._issue_refresh_token(USER_ID, sid=sid, exp=now + timedelta(days=7))
        self.assertEqual(self.refresh(jwt_token).status_code, 401)


class TestLogoutEndpoint(WebSessionsBase):
    def test_logout_revokes_session_and_clears_cookie(self):
        sid, jwt_token = self.seed()
        res = self.client.post("/api/auth/logout", headers=CSRF,
                               cookies={"kumiho_refresh": jwt_token})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertNotIn(sid, self.db.rows)
        self.assertIsNone(asyncio.run(main._load_web_session(sid)))
        self.assertIn("max-age=0", res.headers.get("set-cookie", "").lower())
        # After revocation, refreshing with the same cookie gives 401.
        self.assertEqual(self.refresh(jwt_token).status_code, 401)

    def test_logout_without_cookie_idempotent_200(self):
        res = self.client.post("/api/auth/logout", headers=CSRF)
        self.assertEqual(res.status_code, 200)


if __name__ == "__main__":
    unittest.main()
