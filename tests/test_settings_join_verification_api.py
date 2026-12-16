"""Join verification settings API tests (flow12-discordonly).

GET+POST /api/settings/join-verification/{guild}. Storage is the existing
join_gate_settings row via core.join_gate fetch/save helpers (the same
helpers the Discord f.setup -> Join Verification panel uses; no new
schema). ``enabled``/``gate_enabled`` is the MASTER join gate
(join_gate_settings.enabled, required by verification_active());
``verify_enabled`` follows gate-channel presence, exactly like the panel.
Pattern: tests/test_settings_welcome_api.py -- real JWT + fake auth
connection + stateful fake shared_db with the typed join-gate accessors,
so POST -> GET truly round-trips. No live DB is touched.
"""

import dataclasses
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
from core.join_gate import JoinGateSettings  # noqa: E402
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
OTHER_GUILD_ID = "111000111000111000"
USER_ID = "111222333444555666"

WRITE_REQUIRED_DETAIL = "You do not have write permission to perform this action."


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
    """panel_access lookups for verify_guild_access (welcome-test pattern)."""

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
    """Stateful stand-in for Database's typed join-gate accessors.

    Copies on read/write so endpoint-side mutation before save cannot
    leak into the stored row (mirrors the real DB round-trip).
    """

    def __init__(self, rows=None):
        self.rows = {
            str(g): dataclasses.replace(s) for g, s in (rows or {}).items()
        }

    async def get_join_gate_settings(self, guild_id):
        row = self.rows.get(str(guild_id))
        return dataclasses.replace(row) if row is not None else None

    async def set_join_gate_settings(self, guild_id, settings) -> None:
        self.rows[str(guild_id)] = dataclasses.replace(settings)


class TestSettingsJoinVerificationAPI(unittest.IsolatedAsyncioTestCase):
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
            f"/api/settings/join-verification/{guild_id}", headers=headers)

    async def _post(self, headers, body, guild_id=GUILD_ID):
        return await self.client.post(
            f"/api/settings/join-verification/{guild_id}", json=body, headers=headers)

    # ------------------------------------------------------------------ 401

    async def test_missing_token_401_on_both(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            get_res = await self._get({})
            post_res = await self._post({}, {"channel_id": "123"})
        self.assertEqual(get_res.status_code, 401)
        self.assertEqual(post_res.status_code, 401)
        self.assertEqual(shared.rows, {})

    # ------------------------------------------------------------- defaults

    async def test_get_unset_defaults(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {
            "guild_id": GUILD_ID, "enabled": False, "gate_enabled": False,
            "verify_enabled": False, "verification_active": False,
            "channel_id": None, "verified_role_id": None, "hold_seconds": 86400,
        })

    # ------------------------------------------------------------ round-trip

    async def test_post_get_roundtrip_enables_with_channel(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            post_res = await self._post(_owner_headers(), {
                "channel_id": "123456789", "verified_role_id": "987654321",
                "hold_seconds": 259200,
            })
            get_res = await self._get(_owner_headers())
        # No master flag in this payload: the stored master gate stays off,
        # so verification is NOT active even though verify_enabled is on.
        expected = {
            "guild_id": GUILD_ID, "enabled": False, "gate_enabled": False,
            "verify_enabled": True, "verification_active": False,
            "channel_id": "123456789", "verified_role_id": "987654321",
            "hold_seconds": 259200,
        }
        self.assertEqual(post_res.status_code, 200)
        self.assertEqual(post_res.json(), expected)
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.json(), expected)
        stored = shared.rows[GUILD_ID]
        self.assertFalse(stored.enabled)  # master gate untouched by this payload
        self.assertTrue(stored.verify_enabled)
        self.assertEqual(stored.verify_channel_id, "123456789")
        self.assertEqual(stored.verified_role_id, "987654321")
        self.assertEqual(stored.verify_hold_seconds, 259200)

    async def test_clearing_channel_disables_but_keeps_role_and_hold(self):
        # Discord panel semantics: enabled follows the channel only.
        shared = _FakeSharedDb(rows={GUILD_ID: JoinGateSettings(
            guild_id=GUILD_ID, verify_enabled=True, verify_channel_id="123",
            verified_role_id="456", verify_hold_seconds=3600)})
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            post_res = await self._post(_owner_headers(), {"channel_id": ""})
            get_res = await self._get(_owner_headers())
        self.assertEqual(post_res.status_code, 200)
        self.assertEqual(get_res.json(), {
            "guild_id": GUILD_ID, "enabled": False, "gate_enabled": False,
            "verify_enabled": False, "verification_active": False,
            "channel_id": None, "verified_role_id": "456", "hold_seconds": 3600,
        })
        self.assertFalse(shared.rows[GUILD_ID].verify_enabled)

    async def test_partial_post_preserves_other_gate_fields(self):
        # Load-modify-save: unrelated join-gate fields must survive.
        shared = _FakeSharedDb(rows={GUILD_ID: JoinGateSettings(
            guild_id=GUILD_ID, enabled=True, min_account_age_days=7,
            verify_enabled=True, verify_channel_id="123",
            verified_role_id="456", verify_hold_seconds=3600)})
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            post_res = await self._post(_owner_headers(), {"hold_seconds": 0})
        self.assertEqual(post_res.status_code, 200)
        stored = shared.rows[GUILD_ID]
        self.assertEqual(stored.verify_hold_seconds, 0)
        self.assertEqual(stored.verify_channel_id, "123")
        self.assertTrue(stored.enabled)
        self.assertEqual(stored.min_account_age_days, 7)

    async def test_enabled_roundtrip_sets_master_gate_and_activates(self):
        # P24 F1: POST enabled=<master> must persist to
        # join_gate_settings.enabled and make verification_active() true.
        from core.join_gate import verification_active

        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            post_res = await self._post(_owner_headers(), {
                "enabled": True, "channel_id": "123456789",
                "verified_role_id": "987654321", "hold_seconds": 21600,
            })
            get_res = await self._get(_owner_headers())
        self.assertEqual(post_res.status_code, 200)
        payload = get_res.json()
        self.assertTrue(payload["enabled"])
        self.assertTrue(payload["gate_enabled"])
        self.assertTrue(payload["verify_enabled"])
        self.assertTrue(payload["verification_active"])
        self.assertEqual(post_res.json(), payload)
        stored = shared.rows[GUILD_ID]
        self.assertTrue(stored.enabled)          # master column
        self.assertTrue(stored.verify_enabled)   # derived from channel
        self.assertTrue(verification_active(stored))

    async def test_master_off_keeps_verification_inactive_despite_channel(self):
        from core.join_gate import verification_active

        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            post_res = await self._post(_owner_headers(), {
                "gate_enabled": False, "channel_id": "123456789",
            })
        self.assertEqual(post_res.status_code, 200)
        self.assertFalse(post_res.json()["verification_active"])
        stored = shared.rows[GUILD_ID]
        self.assertFalse(stored.enabled)
        self.assertTrue(stored.verify_enabled)
        self.assertFalse(verification_active(stored))

    async def test_absent_enabled_preserves_stored_master_gate(self):
        shared = _FakeSharedDb(rows={GUILD_ID: JoinGateSettings(
            guild_id=GUILD_ID, enabled=True, verify_enabled=True,
            verify_channel_id="123", verify_hold_seconds=3600)})
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            post_res = await self._post(_owner_headers(), {"hold_seconds": 0})
        self.assertEqual(post_res.status_code, 200)
        self.assertTrue(post_res.json()["gate_enabled"])
        self.assertTrue(post_res.json()["verification_active"])
        self.assertTrue(shared.rows[GUILD_ID].enabled)

    async def test_mention_forms_accepted(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            post_res = await self._post(_owner_headers(), {
                "channel_id": "<#123456789>", "verified_role_id": "<@&987654321>",
            })
        self.assertEqual(post_res.status_code, 200)
        self.assertEqual(post_res.json()["channel_id"], "123456789")
        self.assertEqual(post_res.json()["verified_role_id"], "987654321")

    # --------------------------------------------------------------- 403s

    async def test_read_member_can_get_but_post_forbidden(self):
        shared = _FakeSharedDb(rows={GUILD_ID: JoinGateSettings(
            guild_id=GUILD_ID, verify_enabled=True, verify_channel_id="123")})
        auth = _FakeAuthConn(user_permission="read")
        p1, p2, p3 = self._patch_all(shared, auth)
        with p1, p2, p3:
            get_res = await self._get(_member_headers())
            post_res = await self._post(_member_headers(), {"channel_id": "999"})
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(post_res.status_code, 403)
        self.assertEqual(post_res.json().get("detail"), WRITE_REQUIRED_DETAIL)
        self.assertEqual(shared.rows[GUILD_ID].verify_channel_id, "123")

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
            res = await self._post(_owner_headers(), {"channel_id": "kanal-degil"})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(shared.rows, {})

    async def test_invalid_role_id_400(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._post(_owner_headers(), {"verified_role_id": "rol-degil"})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(shared.rows, {})

    async def test_invalid_hold_seconds_400(self):
        shared = _FakeSharedDb()
        p1, p2, p3 = self._patch_all(shared)
        with p1, p2, p3:
            res = await self._post(_owner_headers(), {"hold_seconds": 12345})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json().get("detail"), "invalid_hold_seconds")
        self.assertEqual(shared.rows, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
