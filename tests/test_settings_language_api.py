"""Guild language API tests (DASH-IMPL-1): GET additive + GET/POST /api/settings/language/{guild}.

Scope (web/api/main.py):
- GET  /api/settings/{guild}            -> additive "language" (guild_preferences; null if no row)
- GET  /api/settings/language/{guild}   -> verify_guild_access, {guild_id, language, supported}
- POST /api/settings/language/{guild}   -> verify_write_access; normalize + whitelist
                                           (tr|en|de|fr) outside gives 400 detail="invalid_language";
                                           column name is NEVER taken from the body (fixed SQL).

Pattern: tests/test_settings_write_api.py (real JWT + fake DB). The fake DB
keeps guild_preferences stateful: the POST -> GET roundtrip is truly
exercised. No live DB is touched. Expected Turkish detail literals below
are kept unchanged.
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
from web.api.main import JWT_SECRET, SUPPORTED_GUILD_LANGUAGES, app  # noqa: E402

GUILD_ID = "999888777666555444"
USER_ID = "111222333444555666"

WRITE_REQUIRED_DETAIL = "You do not have write permission to perform this action."
NO_DB_DETAIL = "Could not connect to the database."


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
    token = _make_token(allowed_guilds=list(allowed_guilds), owned_guilds=[])
    return {"Authorization": f"Bearer {token}"}


def _norm(sql) -> str:
    return " ".join(str(sql).lower().split())


class _FakeCursor:
    """panel_access + settings queries + stateful guild_preferences."""

    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        lowered = _norm(sql)
        if "from guild_preferences" in lowered:
            if self._db.language_error:
                raise RuntimeError("SECRET_NO_TABLE")
            self._kind = "guild_language"
        elif lowered.startswith("insert or replace into guild_preferences"):
            if self._db.language_error:
                raise RuntimeError("SECRET_NO_TABLE")
            self._kind = "language_write"
            guild_id, code = params
            self._db.guild_languages[guild_id] = code
        elif "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
            self._kind = "user_perm"
        elif "from user_current_roles" in lowered:
            self._kind = "roles"
        elif "from panel_access_controls" in lowered and "target_type = 'role'" in lowered:
            self._kind = "role_perms"
        else:
            self._kind = "write"  # db_log_settings/log_settings/ticket/private_voice

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        if self._kind == "guild_language":
            code = self._db.guild_languages.get(GUILD_ID)
            return {"default_locale": code} if code is not None else None
        return None

    async def fetchall(self):
        if self._kind == "roles":
            return [{"role_id": r} for r in self._db.user_roles]
        if self._kind == "role_perms":
            return [{"permission_level": p} for p in self._db.role_permissions]
        return []


class _FakeDb:
    """Connection object + async context manager (test_settings_write pattern)."""

    def __init__(self, *, user_permission=None, user_roles=(), role_permissions=(),
                 guild_languages=None, language_error=False):
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.guild_languages = dict(guild_languages or {})
        self.language_error = language_error
        self.conn = object()  # verify_guild_access checks for `conn.conn` existence
        self.executed = []
        self.committed = False
        self.closed = False

    def cursor(self):
        return _FakeCursor(self)

    async def commit(self):
        self.committed = True

    async def close(self):
        self.closed = True

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        await self.close()
        return False


def _fake_connection_factory(db, calls):
    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return db
    return _get_db_connection


async def _none_connection_factory(*a, **kw):
    return None


class TestSettingsLanguageAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    def _patch_db(self, db):
        calls = []
        return patch.object(api_main, "get_db_connection",
                            _fake_connection_factory(db, calls)), calls

    async def _call_all(self, headers):
        return {
            "GET settings": await self.client.get(f"/api/settings/{GUILD_ID}", headers=headers),
            "GET language": await self.client.get(f"/api/settings/language/{GUILD_ID}", headers=headers),
            "POST language": await self.client.post(
                f"/api/settings/language/{GUILD_ID}", json={"language": "de"}, headers=headers),
        }

    # ------------------------------------------------------------------ 401

    async def test_missing_token_401_on_all_language_endpoints(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            responses = await self._call_all(headers={})
        for name, res in responses.items():
            with self.subTest(endpoint=name):
                self.assertEqual(res.status_code, 401)
        self.assertEqual(calls, [])

    # ------------------------------------------------------------------ 403

    async def test_read_member_can_get_but_post_forbidden(self):
        """verify_write_access: read -> 403, INSERT does not run; GETs are 200."""
        db = _FakeDb(user_permission="read", guild_languages={GUILD_ID: "tr"})
        ctx, _ = self._patch_db(db)
        with ctx:
            responses = await self._call_all(headers=_member_headers())
        self.assertEqual(responses["GET settings"].status_code, 200)
        self.assertEqual(responses["GET language"].status_code, 200)
        self.assertEqual(responses["POST language"].status_code, 403)
        self.assertEqual(responses["POST language"].json().get("detail"),
                         WRITE_REQUIRED_DETAIL)
        self.assertFalse(any("guild_preferences" in _norm(sql) and "insert" in _norm(sql)
                             for sql, _ in db.executed))
        self.assertEqual(db.guild_languages[GUILD_ID], "tr")  # unchanged

    async def test_other_guild_token_403_on_language_endpoints(self):
        db = _FakeDb()
        ctx, _ = self._patch_db(db)
        with ctx:
            responses = await self._call_all(
                headers=_member_headers(allowed_guilds=["000111222333444555"]))
        for name, res in responses.items():
            with self.subTest(endpoint=name):
                self.assertEqual(res.status_code, 403)

    async def test_write_member_can_post(self):
        db = _FakeDb(user_permission="write")
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/language/{GUILD_ID}", json={"language": "en"},
                headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(db.guild_languages[GUILD_ID], "en")

    # ------------------------------------------------------------- GET additive

    async def test_get_settings_additive_language_present(self):
        db = _FakeDb(guild_languages={GUILD_ID: "de"})
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.get(f"/api/settings/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["language"], "de")
        # existing fields unbroken (additive contract).
        self.assertEqual(body["guild_id"], GUILD_ID)
        self.assertIn("settings", body)
        self.assertIn("channels", body)
        self.assertIn("private_voice", body)
        self.assertIn("ticket_settings", body)

    async def test_get_settings_language_null_when_no_row(self):
        db = _FakeDb()
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.get(f"/api/settings/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(res.json()["language"])

    async def test_get_settings_language_normalizes_stored_code_without_whitelist(self):
        """GET normalization does not pull to the whitelist: 'ES-es' -> 'es' returned as-is (plan 5.1)."""
        db = _FakeDb(guild_languages={GUILD_ID: "ES-es"})
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.get(f"/api/settings/language/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["language"], "es")
        self.assertEqual(res.json()["supported"], list(SUPPORTED_GUILD_LANGUAGES))

    async def test_get_settings_language_table_missing_keeps_rest(self):
        """a guild_preferences error does not kill the rest of settings: language null."""
        db = _FakeDb(language_error=True)
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.get(f"/api/settings/{GUILD_ID}", headers=_owner_headers())
            res2 = await self.client.get(f"/api/settings/language/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(res.json()["language"])
        self.assertIn("settings", res.json())
        self.assertEqual(res2.status_code, 200)
        self.assertIsNone(res2.json()["language"])

    async def test_get_settings_without_db_500_pin_preserved(self):
        """With no DB the existing NameError->500 behavior is preserved (test_settings_write pin);
        the new language field does not change this state."""
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        client = httpx.AsyncClient(transport=transport, base_url="http://test")
        try:
            with patch.object(api_main, "get_db_connection", _none_connection_factory):
                res = await client.get(f"/api/settings/{GUILD_ID}", headers=_owner_headers())
                res_lang = await client.get(f"/api/settings/language/{GUILD_ID}", headers=_owner_headers())
        finally:
            await client.aclose()
        self.assertEqual(res.status_code, 500)
        # the dedicated GET returns a graceful null with no DB.
        self.assertEqual(res_lang.status_code, 200)
        self.assertIsNone(res_lang.json()["language"])

    # ------------------------------------------------------------------- POST

    async def test_post_roundtrip_through_get_endpoints(self):
        db = _FakeDb()
        ctx, _ = self._patch_db(db)
        with ctx:
            post = await self.client.post(
                f"/api/settings/language/{GUILD_ID}", json={"language": "fr"},
                headers=_owner_headers())
            get = await self.client.get(f"/api/settings/language/{GUILD_ID}", headers=_owner_headers())
            get_settings = await self.client.get(f"/api/settings/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(post.status_code, 200)
        self.assertEqual(post.json(), {"status": "ok", "guild_id": GUILD_ID, "language": "fr"})
        self.assertEqual(get.json()["language"], "fr")
        self.assertEqual(get_settings.json()["language"], "fr")
        self.assertTrue(db.committed)
        self.assertTrue(db.closed)
        writes = [(_norm(sql), params) for sql, params in db.executed
                  if "insert or replace into guild_preferences" in _norm(sql)]
        # bot SQL verbatim (core/database.py set_guild_locale) + fixed column.
        self.assertEqual(writes, [(
            "insert or replace into guild_preferences "
            "(guild_id, default_locale, updated_at) values (?, ?, systimestamp)",
            (GUILD_ID, "fr"))])

    async def test_post_normalizes_case_region_whitespace(self):
        for raw, expected in (("tr-TR", "tr"), ("EN", "en"), (" de ", "de"),
                              ("fr_FR", "fr"), ("Tr", "tr")):
            db = _FakeDb()
            ctx, _ = self._patch_db(db)
            with ctx:
                res = await self.client.post(
                    f"/api/settings/language/{GUILD_ID}", json={"language": raw},
                    headers=_owner_headers())
            with self.subTest(raw=raw):
                self.assertEqual(res.status_code, 200)
                self.assertEqual(res.json()["language"], expected)
                self.assertEqual(db.guild_languages[GUILD_ID], expected)

    async def test_post_whitelist_outside_returns_400_invalid_language_before_db(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        for bad in ("es", "xx", "", "  ", "tr; DROP TABLE guild_preferences",
                    "default_locale", "../en"):
            with self.subTest(language=bad), ctx:
                res = await self.client.post(
                    f"/api/settings/language/{GUILD_ID}", json={"language": bad},
                    headers=_owner_headers())
                self.assertEqual(res.status_code, 400)
                self.assertEqual(res.json().get("detail"), "invalid_language")
        # whitelist rejection for owners happens without ever hitting the DB (verify_write owner path has no DB).
        self.assertFalse(db.guild_languages)
        self.assertFalse(any("insert or replace into guild_preferences" in _norm(sql)
                             for sql, _ in db.executed))

    async def test_post_all_supported_languages_accepted(self):
        self.assertEqual(SUPPORTED_GUILD_LANGUAGES, ("tr", "en", "de", "fr"))
        for code in SUPPORTED_GUILD_LANGUAGES:
            db = _FakeDb()
            ctx, _ = self._patch_db(db)
            with ctx:
                res = await self.client.post(
                    f"/api/settings/language/{GUILD_ID}", json={"language": code},
                    headers=_owner_headers())
            with self.subTest(code=code):
                self.assertEqual(res.status_code, 200)
                self.assertEqual(db.guild_languages[GUILD_ID], code)

    async def test_post_idempotent_same_value(self):
        db = _FakeDb(guild_languages={GUILD_ID: "tr"})
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/language/{GUILD_ID}", json={"language": "tr"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["language"], "tr")

    async def test_post_column_from_client_never_taken(self):
        """Column/default_locale injection via the body: SQL stays fixed, only language is written."""
        db = _FakeDb()
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/language/{GUILD_ID}",
                json={"language": "tr",
                      "column": "default_locale = 'en' --",
                      "default_locale": "en"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(db.guild_languages[GUILD_ID], "tr")
        for sql, params in db.executed:
            if "insert or replace" in _norm(sql):
                self.assertNotIn("'", _norm(sql).replace("systimestamp", ""))
                self.assertEqual(params, (GUILD_ID, "tr"))

    async def test_post_missing_language_field_422(self):
        db = _FakeDb()
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/language/{GUILD_ID}", json={},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 422)

    async def test_post_without_db_returns_500(self):
        with patch.object(api_main, "get_db_connection", _none_connection_factory):
            res = await self.client.post(
                f"/api/settings/language/{GUILD_ID}", json={"language": "tr"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json().get("detail"), NO_DB_DETAIL)

    async def test_post_db_error_returns_500(self):
        """INSERT error when the table is missing -> 500 (old-value read error is swallowed, the write kills)."""
        db = _FakeDb(language_error=True)
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/settings/language/{GUILD_ID}", json={"language": "tr"},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json().get("detail"), "Server language could not be saved.")
        self.assertFalse(db.committed)
        self.assertTrue(db.closed)


if __name__ == "__main__":
    unittest.main()
