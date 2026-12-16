"""AutoMod settings API tests (flow12-automod).

GET+PUT /api/settings/automod/{guild}. Storage is the existing
Data/automod.json the Discord cog (Commands/automod.py) and the
f.setup AutoMod panel (Commands/administration/setup.py) read/write;
validation/clamping comes from core.automod_rules, the same helpers
the Discord setters use. No new schema, no live DB/Discord: a temp
automod.json + fake auth connection, PUT -> GET truly round-trips.
Pattern: tests/test_settings_auto_role_api.py.
"""

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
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


class _FakeAuthConn:
    def __init__(self, *, user_permission=None, user_roles=(), role_permissions=()):
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.conn = object()

    def cursor(self):
        return _FakeAuthCursor(self)

    async def close(self):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        await self.close()
        return False


class TestSettingsAutoModAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")
        self._tmp = tempfile.TemporaryDirectory()
        self.db_file = Path(self._tmp.name) / "automod.json"

    async def asyncTearDown(self):
        await self.client.aclose()
        self._tmp.cleanup()

    def _patch_all(self, auth_db=None, seed=None):
        if seed is not None:
            self.db_file.write_text(json.dumps(seed), encoding="utf-8")

        async def _get_db_connection(*a, **kw):
            return auth_db if auth_db is not None else _FakeAuthConn()

        return (
            patch.object(api_main, "get_db_connection", _get_db_connection),
            patch.object(api_main, "AUTOMOD_DB_FILE", self.db_file),
        )

    def _stored(self):
        return json.loads(self.db_file.read_text(encoding="utf-8"))

    async def _get(self, headers, guild_id=GUILD_ID):
        return await self.client.get(
            f"/api/settings/automod/{guild_id}", headers=headers)

    async def _put(self, headers, body, guild_id=GUILD_ID):
        return await self.client.put(
            f"/api/settings/automod/{guild_id}", json=body, headers=headers)

    # ------------------------------------------------------------------ 401

    async def test_missing_token_401_on_both(self):
        p1, p2 = self._patch_all()
        with p1, p2:
            get_res = await self._get({})
            put_res = await self._put({}, {"rules": {"antilink": {"enabled": True}}})
        self.assertEqual(get_res.status_code, 401)
        self.assertEqual(put_res.status_code, 401)
        self.assertFalse(self.db_file.exists())

    # ------------------------------------------------------------- defaults

    async def test_get_unset_defaults(self):
        p1, p2 = self._patch_all()
        with p1, p2:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["guild_id"], GUILD_ID)
        self.assertEqual(body["rules"]["antilink"], {"enabled": False})
        self.assertEqual(body["rules"]["anticaps"], {
            "enabled": False, "threshold": 70, "window": 10, "timeout_minutes": 0})
        self.assertEqual(body["rules"]["antimention"]["threshold"], 5)
        self.assertEqual(body["rules"]["antiduplicate"]["window"], 30)
        for key in ("antispam", "antimention", "anticaps", "antiduplicate",
                    "antilink", "antiprofanity", "antizalgo"):
            self.assertEqual(body["ladders"][key], [])
        # Effective punishments: antispam's legacy timeout (10 min) is
        # reported as timeout/10, every other unset filter is delete/0,
        # and nothing is stored yet.
        self.assertEqual(body["punishments"]["antispam"], {
            "action": "timeout", "timeout_minutes": 10,
            "exempt_channels": [], "exempt_roles": []})
        for key in ("antimention", "anticaps", "antiduplicate",
                    "antilink", "antiprofanity", "antizalgo"):
            self.assertEqual(body["punishments"][key], {
                "action": "delete", "timeout_minutes": 0,
                "exempt_channels": [], "exempt_roles": []})
        self.assertEqual(body["punishment_stored"],
                         {key: False for key in body["punishments"]})
        self.assertEqual(body["whitelist"], [])
        self.assertIsNone(body["log_channel_id"])
        self.assertIsNone(body["ignored_role_id"])

    async def test_get_reads_stored_sections(self):
        seed = {
            "antilink": {GUILD_ID: True},
            "anticaps": {GUILD_ID: {"enabled": True, "threshold": 80,
                                     "timeout_minutes": 5}},
            "whitelist": {GUILD_ID: ["google.com"]},
            "log_channels": {GUILD_ID: "4242"},
            "ignored_roles": {GUILD_ID: "555"},
            "punishments": {GUILD_ID: {"anticaps": {
                "action": "timeout", "timeout_minutes": 15,
                "exempt_channels": ["9001"], "exempt_roles": ["55"]}}},
            "ladders": {GUILD_ID: {"antispam": [
                {"count": 3, "action": "warn", "timeout_minutes": 0}]}},
        }
        p1, p2 = self._patch_all(seed=seed)
        with p1, p2:
            res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["rules"]["antilink"], {"enabled": True})
        self.assertEqual(body["rules"]["anticaps"]["threshold"], 80)
        self.assertEqual(body["rules"]["anticaps"]["timeout_minutes"], 5)
        self.assertEqual(body["whitelist"], ["google.com"])
        self.assertEqual(body["log_channel_id"], "4242")
        self.assertEqual(body["ignored_role_id"], "555")
        self.assertEqual(body["punishments"]["anticaps"]["exempt_channels"], ["9001"])
        self.assertEqual(body["ladders"]["antispam"], [
            {"count": 3, "action": "warn", "timeout_minutes": 0}])

    # ------------------------------------------------------------ round-trip

    async def test_put_toggles_and_limits_roundtrip(self):
        p1, p2 = self._patch_all()
        with p1, p2:
            put_res = await self._put(_owner_headers(), {"rules": {
                "antilink": {"enabled": True},
                "anticaps": {"enabled": True, "threshold": 80, "timeout_minutes": 10},
                "antimention": {"enabled": True, "threshold": 3, "window": 60},
                "antiduplicate": {"enabled": True, "threshold": 4},
            }})
            get_res = await self._get(_owner_headers())
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(get_res.json(), put_res.json())
        body = put_res.json()
        self.assertEqual(body["rules"]["antilink"], {"enabled": True})
        self.assertEqual(body["rules"]["anticaps"]["threshold"], 80)
        self.assertEqual(body["rules"]["anticaps"]["timeout_minutes"], 10)
        self.assertEqual(body["rules"]["antimention"]["window"], 60)
        stored = self._stored()
        self.assertIs(stored["antilink"][GUILD_ID], True)
        self.assertEqual(stored["anticaps"][GUILD_ID]["threshold"], 80)

    async def test_put_clamps_limits_like_discord_setter(self):
        p1, p2 = self._patch_all()
        with p1, p2:
            res = await self._put(_owner_headers(), {"rules": {
                "anticaps": {"enabled": True, "threshold": 999,
                             "timeout_minutes": 99999},
                "antimention": {"enabled": True, "threshold": 0},
            }})
        self.assertEqual(res.status_code, 200)
        caps = res.json()["rules"]["anticaps"]
        # Anticaps window is not a setting (engine never reads it); the
        # stored default survives untouched. Changing it 400s — see
        # test_put_anticaps_window_change_rejected below.
        self.assertEqual((caps["threshold"], caps["window"], caps["timeout_minutes"]),
                         (100, 10, 1440))
        self.assertEqual(res.json()["rules"]["antimention"]["threshold"], 1)

    async def test_put_anticaps_window_change_rejected_echo_accepted(self):
        p1, p2 = self._patch_all()
        with p1, p2:
            bad = await self._put(_owner_headers(), {"rules": {
                "anticaps": {"enabled": True, "threshold": 80, "window": 60}}})
            self.assertEqual(bad.status_code, 400)
            self.assertIn("no window", bad.json()["detail"])
            # Nothing was written for the rejected request.
            self.assertFalse(self.db_file.exists())
            # Echoing the current value (dashboard saves always do)
            # is accepted and round-trips.
            ok = await self._put(_owner_headers(), {"rules": {
                "anticaps": {"enabled": True, "threshold": 80, "window": 10}}})
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["rules"]["anticaps"]["threshold"], 80)
        self.assertEqual(ok.json()["rules"]["anticaps"]["window"], 10)

    async def test_put_punishment_ladder_whitelist_log_and_role(self):
        p1, p2 = self._patch_all()
        with p1, p2:
            res = await self._put(_owner_headers(), {
                "punishments": {"anticaps": {
                    "action": "uyari", "timeout_minutes": 15,
                    "exempt_channels": ["<#9001>"], "exempt_roles": ["55"]}},
                "ladders": {"antispam": [
                    {"count": 5, "action": "timeout", "timeout_minutes": 30},
                    {"count": 3, "action": "warn"},
                ]},
                "whitelist": ["HTTPS://www.Google.com/page", "google.com"],
                "log_channel_id": "<#4242>",
                "ignored_role_id": "555",
            })
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["punishments"]["anticaps"], {
            "action": "warn", "timeout_minutes": 15,
            "exempt_channels": ["9001"], "exempt_roles": ["55"]})
        self.assertEqual([s["count"] for s in body["ladders"]["antispam"]], [3, 5])
        self.assertEqual(body["whitelist"], ["www.google.com", "google.com"])
        self.assertEqual(body["log_channel_id"], "4242")
        self.assertEqual(body["ignored_role_id"], "555")
        stored = self._stored()
        self.assertEqual(stored["log_channels"][GUILD_ID], "4242")
        self.assertEqual(stored["ignored_roles"][GUILD_ID], "555")

    async def test_put_partial_preserves_untouched_sections_and_counts(self):
        seed = {
            "antilink": {GUILD_ID: True},
            "whitelist": {GUILD_ID: ["google.com"]},
            "ladder_counts": {GUILD_ID: {"anticaps": {"777": 4}}},
            "punishments": {GUILD_ID: {"anticaps": {
                "action": "kick", "timeout_minutes": 0,
                "exempt_channels": [], "exempt_roles": []}}},
        }
        p1, p2 = self._patch_all(seed=seed)
        with p1, p2:
            res = await self._put(_owner_headers(), {
                "rules": {"antispam": {"enabled": True}},
                "log_channel_id": "",
                "ignored_role_id": "",
            })
        self.assertEqual(res.status_code, 200)
        stored = self._stored()
        self.assertIs(stored["antilink"][GUILD_ID], True)
        self.assertEqual(stored["whitelist"][GUILD_ID], ["google.com"])
        self.assertEqual(stored["ladder_counts"][GUILD_ID]["anticaps"]["777"], 4)
        self.assertEqual(stored["punishments"][GUILD_ID]["anticaps"]["action"], "kick")
        # absent log/ignored sections stay absent (cleared values are pops)
        self.assertNotIn(GUILD_ID, stored.get("log_channels", {}))
        self.assertNotIn(GUILD_ID, stored.get("ignored_roles", {}))

    async def test_put_other_guild_rows_untouched(self):
        seed = {"antilink": {OTHER_GUILD_ID: True},
                "whitelist": {OTHER_GUILD_ID: ["example.org"]}}
        p1, p2 = self._patch_all(seed=seed)
        with p1, p2:
            res = await self._put(_owner_headers(), {
                "rules": {"antilink": {"enabled": True}}})
            get_other = await self._get(_owner_headers(), OTHER_GUILD_ID)
        self.assertEqual(res.status_code, 200)
        stored = self._stored()
        self.assertIs(stored["antilink"][OTHER_GUILD_ID], True)
        self.assertEqual(stored["whitelist"][OTHER_GUILD_ID], ["example.org"])
        self.assertEqual(get_other.status_code, 403)

    # ------------------------------------------- punishment dirty-detection
    # (flow13 P23: an untouched web save must not materialize delete/0
    # punishments, which would shadow antispam's legacy 10-min timeout
    # and the depth rules' legacy rule-level timeouts forever.)

    def _legacy_seed(self):
        return {
            "antispam": {GUILD_ID: True},
            "anticaps": {GUILD_ID: {"enabled": True, "threshold": 80,
                                     "timeout_minutes": 5}},
        }

    def _effective_echo(self):
        # What the dashboard submits for an untouched filter after
        # loading the (effective) GET payload.
        return {
            "antispam": {"action": "timeout", "timeout_minutes": 10},
            "antimention": {"action": "delete", "timeout_minutes": 0},
            "anticaps": {"action": "timeout", "timeout_minutes": 5},
            "antiduplicate": {"action": "delete", "timeout_minutes": 0},
            "antilink": {"action": "delete", "timeout_minutes": 0},
            "antiprofanity": {"action": "delete", "timeout_minutes": 0},
            "antizalgo": {"action": "delete", "timeout_minutes": 0},
        }

    async def test_put_whitelist_only_leaves_punishments_unmaterialized(self):
        p1, p2 = self._patch_all(seed=self._legacy_seed())
        with p1, p2:
            res = await self._put(_owner_headers(), {"whitelist": ["google.com"]})
            get_res = await self._get(_owner_headers())
        self.assertEqual(res.status_code, 200)
        stored = self._stored()
        self.assertEqual(stored["whitelist"][GUILD_ID], ["google.com"])
        # No punishment entry materialized anywhere.
        self.assertFalse(stored.get("punishments", {}).get(GUILD_ID))
        body = get_res.json()
        # Legacy behaviour survives: antispam timeout/10, anticaps
        # timeout/5 (its rule-level timeout), the rest plain delete.
        self.assertEqual(body["punishments"]["antispam"]["action"], "timeout")
        self.assertEqual(body["punishments"]["antispam"]["timeout_minutes"], 10)
        self.assertEqual(body["punishments"]["anticaps"], {
            "action": "timeout", "timeout_minutes": 5,
            "exempt_channels": [], "exempt_roles": []})
        self.assertEqual(body["punishments"]["antilink"]["action"], "delete")
        self.assertFalse(any(body["punishment_stored"].values()))

    async def test_put_echoed_effective_punishments_not_materialized(self):
        p1, p2 = self._patch_all(seed=self._legacy_seed())
        with p1, p2:
            res = await self._put(_owner_headers(), {
                "rules": {"antilink": {"enabled": True}},
                "punishments": self._effective_echo(),
            })
        self.assertEqual(res.status_code, 200)
        stored = self._stored()
        self.assertIs(stored["antilink"][GUILD_ID], True)
        self.assertFalse(stored.get("punishments", {}).get(GUILD_ID))

    async def test_put_explicit_punishment_change_persists_only_that_filter(self):
        echo = self._effective_echo()
        echo["antispam"] = {"action": "timeout", "timeout_minutes": 20}
        echo["antilink"] = {"action": "uyari", "timeout_minutes": 0}
        p1, p2 = self._patch_all(seed=self._legacy_seed())
        with p1, p2:
            res = await self._put(_owner_headers(), {"punishments": echo})
        self.assertEqual(res.status_code, 200)
        stored_pun = self._stored()["punishments"][GUILD_ID]
        self.assertEqual(set(stored_pun), {"antispam", "antilink"})
        self.assertEqual(stored_pun["antispam"]["timeout_minutes"], 20)
        self.assertEqual(stored_pun["antilink"]["action"], "warn")
        body = res.json()
        self.assertTrue(body["punishment_stored"]["antispam"])
        self.assertTrue(body["punishment_stored"]["antilink"])
        self.assertFalse(body["punishment_stored"]["anticaps"])
        # Untouched anticaps still derives from its rule-level timeout.
        self.assertEqual(body["punishments"]["anticaps"]["timeout_minutes"], 5)

    async def test_put_timeout_zero_is_an_explicit_delete_only_punishment(self):
        p1, p2 = self._patch_all(seed=self._legacy_seed())
        with p1, p2:
            res = await self._put(_owner_headers(), {"punishments": {
                "antispam": {"action": "timeout", "timeout_minutes": 0}}})
        self.assertEqual(res.status_code, 200)
        # timeout/0 differs from the effective timeout/10, so it is an
        # explicit edit and persists (delete-only, no timeout applied).
        stored_pun = self._stored()["punishments"][GUILD_ID]
        self.assertEqual(stored_pun["antispam"], {
            "action": "timeout", "timeout_minutes": 0,
            "exempt_channels": [], "exempt_roles": []})
        self.assertEqual(res.json()["punishments"]["antispam"]["timeout_minutes"], 0)
        self.assertTrue(res.json()["punishment_stored"]["antispam"])

    async def test_put_explicit_delete_and_exempt_only_preserve_legacy_base(self):
        p1, p2 = self._patch_all(seed=self._legacy_seed())
        with p1, p2:
            # Explicit delete for antispam: differs from timeout/10, persists.
            res = await self._put(_owner_headers(), {"punishments": {
                "antispam": {"action": "delete", "timeout_minutes": 0}}})
            self.assertEqual(res.status_code, 200)
            self.assertEqual(
                self._stored()["punishments"][GUILD_ID]["antispam"]["action"],
                "delete")
        # Exempt-only edit on a fresh guild copy: the candidate is built
        # on the effective base, so antispam keeps its legacy timeout/10.
        p1, p2 = self._patch_all(seed=self._legacy_seed())
        with p1, p2:
            res = await self._put(_owner_headers(), {"punishments": {
                "antispam": {"exempt_channels": ["9001"]}}})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self._stored()["punishments"][GUILD_ID]["antispam"], {
            "action": "timeout", "timeout_minutes": 10,
            "exempt_channels": ["9001"], "exempt_roles": []})

    async def test_put_rule_timeout_change_with_echoed_punishment_not_materialized(self):
        # Snapshot is taken before rules are applied: echoing the old
        # effective timeout/5 while raising the rule-level timeout to
        # 10 must leave the legacy source (now 10) in charge.
        p1, p2 = self._patch_all(seed=self._legacy_seed())
        with p1, p2:
            res = await self._put(_owner_headers(), {
                "rules": {"anticaps": {"timeout_minutes": 10}},
                "punishments": {"anticaps": {"action": "timeout",
                                             "timeout_minutes": 5}},
            })
        self.assertEqual(res.status_code, 200)
        self.assertFalse(self._stored().get("punishments", {}).get(GUILD_ID))
        body = res.json()
        self.assertEqual(body["rules"]["anticaps"]["timeout_minutes"], 10)
        self.assertEqual(body["punishments"]["anticaps"]["timeout_minutes"], 10)
        self.assertFalse(body["punishment_stored"]["anticaps"])

    # --------------------------------------------------------------- 403s

    async def test_read_member_can_get_but_put_forbidden(self):
        seed = {"antilink": {GUILD_ID: True}}
        auth = _FakeAuthConn(user_permission="read")
        p1, p2 = self._patch_all(auth, seed=seed)
        with p1, p2:
            get_res = await self._get(_member_headers())
            put_res = await self._put(_member_headers(), {
                "rules": {"antilink": {"enabled": False}}})
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(put_res.status_code, 403)
        self.assertEqual(put_res.json().get("detail"), WRITE_REQUIRED_DETAIL)
        self.assertIs(self._stored()["antilink"][GUILD_ID], True)

    async def test_other_guild_token_forbidden(self):
        p1, p2 = self._patch_all()
        with p1, p2:
            get_res = await self._get(
                _member_headers(allowed_guilds=[OTHER_GUILD_ID]))
            put_res = await self._put(
                _member_headers(allowed_guilds=[OTHER_GUILD_ID]),
                {"rules": {"antilink": {"enabled": True}}})
        self.assertEqual(get_res.status_code, 403)
        self.assertEqual(put_res.status_code, 403)
        self.assertFalse(self.db_file.exists())

    # ----------------------------------------------------------- validation

    async def test_unknown_filter_400_and_writes_nothing(self):
        p1, p2 = self._patch_all()
        with p1, p2:
            res = await self._put(_owner_headers(), {
                "rules": {"bogus": {"enabled": True}}})
            res2 = await self._put(_owner_headers(), {
                "punishments": {"bogus": {"action": "warn"}}})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res2.status_code, 400)
        self.assertFalse(self.db_file.exists())

    async def test_threshold_on_bool_rule_400(self):
        p1, p2 = self._patch_all()
        with p1, p2:
            res = await self._put(_owner_headers(), {
                "rules": {"antilink": {"enabled": True, "threshold": 3}}})
        self.assertEqual(res.status_code, 400)
        self.assertFalse(self.db_file.exists())

    async def test_invalid_action_ladder_and_domain_400(self):
        p1, p2 = self._patch_all()
        with p1, p2:
            bad_action = await self._put(_owner_headers(), {
                "punishments": {"anticaps": {"action": "banish"}}})
            bad_ladder = await self._put(_owner_headers(), {
                "ladders": {"anticaps": [{"count": 2, "action": "bogus"}]}})
            bad_domain = await self._put(_owner_headers(), {
                "whitelist": ["not a domain"]})
            bad_exempt = await self._put(_owner_headers(), {
                "punishments": {"anticaps": {"exempt_roles": ["rol-degil"]}}})
        for res in (bad_action, bad_ladder, bad_domain, bad_exempt):
            self.assertEqual(res.status_code, 400)
        self.assertFalse(self.db_file.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
