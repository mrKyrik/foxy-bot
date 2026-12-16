"""Welcome settings API tests (flow8-welcome): GET+PUT /api/settings/welcome/{guild}.

Storage is the existing welcome_settings table via
Database.get/set_welcome_settings (no new schema, no `enabled` column:
enabled mirrors row existence, enabled=False PUT is the setup reset
DELETE). Pattern: tests/test_settings_language_api.py -- real JWT +
fake auth connection + stateful fake shared_db, so PUT -> GET truly
round-trips. No live DB is touched.
"""

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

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

WRITE_REQUIRED_DETAIL = "You do not have write permission to perform this action."

# Additive card block on the welcome payload (flow16-welcomecard-web):
# no Data/welcome_cards store for this guild in tests -> defaults.
DEFAULT_CARD = {
    "welcome_enabled": False, "goodbye_enabled": False,
    "welcome_phrase": "", "goodbye_phrase": "",
    "has_background": False, "background_media_type": None,
}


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


class _FakeAuthCursor:
    """panel_access lookups for verify_guild_access (language-test pattern)."""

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


class _FakeAuthConn:
    """Connection object + async context manager (verify_guild_access)."""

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


class _FakeSharedDb:
    """Stateful stand-in for Database's welcome accessors + reset DELETE."""

    def __init__(self, rows=None):
        self.rows = dict(rows or {})  # guild_id -> (channel_id|None, message|None)
        self.executed = []

    async def get_welcome_settings(self, guild_id):
        return self.rows.get(str(guild_id))

    async def set_welcome_settings(self, guild_id, channel_id=None, message=None):
        # Mirrors Database.set_welcome_settings normalization.
        channel_value = str(channel_id) if channel_id not in (None, "") else None
        text = str(message).strip() if message is not None else ""
        self.rows[str(guild_id)] = (channel_value, text if text else None)

    async def execute(self, sql, *params):
        self.executed.append((sql, params))
        if _norm(sql).startswith("delete from welcome_settings"):
            self.rows.pop(str(params[0]), None)


class TestSettingsWelcomeAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    def _patch_all(self, shared_db, auth_db=None):
        async def _get_db_connection(*a, **kw):
            return auth_db if auth_db is not None else _FakeAuthConn()

        return (
            patch.object(api_main, "get_db_connection", _get_db_connection),
            patch.object(api_main, "shared_db", shared_db),
            patch.object(api_main, "_ensure_shared_db_pool", AsyncMock(return_value=None)),
        )

    async def _get(self, headers, guild_id=GUILD_ID):
        return await self.client.get(
            f"/api/settings/welcome/{guild_id}", headers=headers)

    async def _put(self, headers, body, guild_id=GUILD_ID):
        return await self.client.put(
            f"/api/settings/welcome/{guild_id}", json=body, headers=headers)

    # ------------------------------------------------------------------ 401

    async def test_missing_token_401_on_both(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            get_res = await self._get({})
            put_res = await self._put({}, {"enabled": True})
        self.assertEqual(get_res.status_code, 401)
        self.assertEqual(put_res.status_code, 401)
        self.assertEqual(shared.rows, {})

    # ------------------------------------------------------------- defaults

    async def test_get_unset_defaults(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {
            "guild_id": GUILD_ID, "enabled": False,
            "channel_id": None, "message": "", "card": DEFAULT_CARD,
        })

    # ------------------------------------------------------------ round-trip

    async def test_put_get_roundtrip(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            put_res = await self._put(_owner_headers(), {
                "enabled": True, "channel_id": "123456789",
                "message": "  Hos geldin {member} -> {guild} ({mention})!  ",
            })
            get_res = await self._get(_owner_headers())
        expected = {
            "guild_id": GUILD_ID, "enabled": True,
            "channel_id": "123456789",
            "message": "Hos geldin {member} -> {guild} ({mention})!",
            "card": DEFAULT_CARD,
        }
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.json(), expected)
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.json(), expected)
        self.assertEqual(shared.rows[GUILD_ID],
                         ("123456789", "Hos geldin {member} -> {guild} ({mention})!"))

    async def test_put_enabled_with_empty_fields_saves_null_row(self):
        # "Automatic channel + default text" choice: bot reads NULLs as
        # defaults, and the saved row is the installed signal (enabled).
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            put_res = await self._put(_owner_headers(), {
                "enabled": True, "channel_id": None, "message": ""})
            get_res = await self._get(_owner_headers())
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.json(), {
            "guild_id": GUILD_ID, "enabled": True,
            "channel_id": None, "message": "", "card": DEFAULT_CARD,
        })
        self.assertEqual(get_res.json(), put_res.json())
        self.assertEqual(shared.rows[GUILD_ID], (None, None))

    async def test_put_disabled_deletes_row(self):
        shared = _FakeSharedDb(rows={GUILD_ID: ("123", "metin")})
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            put_res = await self._put(_owner_headers(), {
                "enabled": False, "channel_id": "123", "message": "metin"})
            get_res = await self._get(_owner_headers())
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.json(), {
            "guild_id": GUILD_ID, "enabled": False,
            "channel_id": None, "message": "", "card": DEFAULT_CARD,
        })
        self.assertEqual(get_res.json(), put_res.json())
        self.assertNotIn(GUILD_ID, shared.rows)
        self.assertTrue(any(
            _norm(sql).startswith("delete from welcome_settings")
            for sql, _ in shared.executed))

    # --------------------------------------------------------------- 403s

    async def test_read_member_can_get_but_put_forbidden(self):
        shared = _FakeSharedDb(rows={GUILD_ID: ("123", "metin")})
        auth = _FakeAuthConn(user_permission="read")
        p1, p2, p3 = self._patch_all(shared, auth)
        with p1, p2, p3:
            get_res = await self._get(_member_headers())
            put_res = await self._put(_member_headers(), {
                "enabled": True, "channel_id": "999", "message": "yeni"})
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(put_res.status_code, 403)
        self.assertEqual(put_res.json().get("detail"), WRITE_REQUIRED_DETAIL)
        self.assertEqual(shared.rows[GUILD_ID], ("123", "metin"))  # write did not run

    async def test_other_guild_token_forbidden(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._get(_member_headers(allowed_guilds=[OTHER_GUILD_ID]))
        self.assertEqual(res.status_code, 403)
        self.assertEqual(shared.rows, {})

    # ----------------------------------------------------------- validation

    async def test_invalid_channel_id_400(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._put(_owner_headers(), {
                "enabled": True, "channel_id": "kanal-degil", "message": "x"})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(shared.rows, {})

    async def test_put_channel_mention_accepted(self):
        # <#id> mention form resolves to the bare digit id (the panel
        # also resolves typed names client-side against its picker).
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._put(_owner_headers(), {
                "enabled": True, "channel_id": "<#123456789>",
                "message": "x"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["channel_id"], "123456789")
        self.assertEqual(shared.rows[GUILD_ID], ("123456789", "x"))

    async def test_overlong_message_400(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._put(_owner_headers(), {
                "enabled": True, "channel_id": "123",
                "message": "a" * 1001})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(shared.rows, {})

    # ---------------------------------------------- known-channel validation

    TEXT_ID = "123456789012345678"
    ANNOUNCE_ID = "123456789012345679"
    VOICE_ID = "123456789012345680"
    CATEGORY_ID = "123456789012345681"
    UNKNOWN_ID = "999999999999999999"

    def _patch_known(self, mapping):
        async def fake_known(guild_id):
            return mapping
        return patch.object(api_main, "_known_welcome_channels", fake_known)

    async def test_known_guild_rejects_unknown_channel_400_no_write(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3, self._patch_known({self.TEXT_ID: 0}):
            res = await self._put(_owner_headers(), {
                "enabled": True, "channel_id": self.UNKNOWN_ID, "message": "x"})
        self.assertEqual(res.status_code, 400)
        self.assertIn("does not exist in this guild", res.json()["detail"])
        self.assertEqual(shared.rows, {})

    async def test_known_guild_rejects_non_text_channels_400_no_write(self):
        shared = _FakeSharedDb()
        known = {self.TEXT_ID: 0, self.VOICE_ID: 2, self.CATEGORY_ID: 4}
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3, self._patch_known(known):
            for bad in (self.VOICE_ID, self.CATEGORY_ID):
                res = await self._put(_owner_headers(), {
                    "enabled": True, "channel_id": bad, "message": "x"})
                self.assertEqual(res.status_code, 400, bad)
                self.assertIn("must be a text channel", res.json()["detail"])
        self.assertEqual(shared.rows, {})

    async def test_known_guild_accepts_text_and_announcement_channels(self):
        shared = _FakeSharedDb()
        known = {self.TEXT_ID: 0, self.ANNOUNCE_ID: 5}
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3, self._patch_known(known):
            for good in (self.TEXT_ID, self.ANNOUNCE_ID, f"<#{self.TEXT_ID}>"):
                res = await self._put(_owner_headers(), {
                    "enabled": True, "channel_id": good, "message": "x"})
                self.assertEqual(res.status_code, 200, good)
        self.assertEqual(shared.rows[GUILD_ID][0], self.TEXT_ID)

    async def test_unknown_guild_channels_fall_back_to_shape_only(self):
        # known=None (no live answer, empty cache): digit shape still
        # saves -- a real channel must not be rejected pre-sync.
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3, self._patch_known(None):
            res = await self._put(_owner_headers(), {
                "enabled": True, "channel_id": self.UNKNOWN_ID, "message": "x"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(shared.rows[GUILD_ID], (self.UNKNOWN_ID, "x"))

    async def test_disabled_put_skips_channel_validation_and_deletes(self):
        shared = _FakeSharedDb(rows={GUILD_ID: (self.TEXT_ID, "metin")})
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3, self._patch_known({self.TEXT_ID: 0}):
            res = await self._put(_owner_headers(), {
                "enabled": False, "channel_id": self.UNKNOWN_ID, "message": "metin"})
        self.assertEqual(res.status_code, 200)
        self.assertNotIn(GUILD_ID, shared.rows)


if __name__ == "__main__":
    unittest.main()
