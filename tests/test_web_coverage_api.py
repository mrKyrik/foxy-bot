"""WEB-COVERAGE: mega-wave dashboard API tests (string overrides G16,
anti-nuke G7R, analytics G17, rep rewards G20, ticket depth G9R,
suggestion settings GAP-B1). Fake shared_db + dependency overrides;
no live Oracle/Discord.
"""
import base64
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("JWT_SECRET", "web-coverage-unit-test-secret")
os.environ.setdefault("TOKEN_ENCRYPTION_KEY", base64.b64encode(b"\x01" * 32).decode())

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from fastapi.testclient import TestClient

from core.anti_nuke import AntiNukeSettings
from web.api import main

GUILD = "999888777"


class FakeSharedDB:
    def __init__(self):
        self.overrides = {}
        self.anti_nuke = None
        self.rep_rewards = {}
        self.ticket_depth = {
            "rating_enabled": True, "reminder_hours": 0,
            "autoclose_hours": 0, "autoclose_grace_hours": 24,
        }
        self.suggestion_row = None
        self.executed = []

    async def get_guild_string_overrides(self, guild_id):
        return dict(self.overrides)

    async def set_guild_string_override(self, guild_id, key, text):
        self.overrides[key] = text

    async def delete_guild_string_override(self, guild_id, key):
        self.overrides.pop(key, None)

    async def get_anti_nuke_settings(self, guild_id):
        return self.anti_nuke

    async def set_anti_nuke_settings(self, guild_id, settings):
        self.anti_nuke = settings

    async def get_top_channel_stats(self, guild_id):
        return [
            {"channel_id": "222", "total": 30},
            {"channel_id": "111", "total": 50},
            {"channel_id": "333", "total": 50},
        ]

    async def get_guild_activity_summaries(self, guild_id):
        return [
            {"user_id": "42", "total": 7, "last_active": "2026-12-14 10:00:00"},
            {"user_id": "43", "total": 99, "last_active": None},
        ]

    async def get_rep_rewards(self, guild_id):
        return sorted(self.rep_rewards.items())

    async def set_rep_reward(self, guild_id, min_rep, role_id):
        self.rep_rewards[int(min_rep)] = str(role_id)

    async def remove_rep_reward(self, guild_id, min_rep):
        return self.rep_rewards.pop(int(min_rep), None) is not None

    async def get_ticket_depth_settings(self, guild_id):
        return dict(self.ticket_depth)

    async def set_ticket_depth_settings(self, guild_id, rating_enabled=main.__dict__.get("_UNSET", None),
                                        reminder_hours=None, autoclose_hours=None,
                                        autoclose_grace_hours=None):
        # Sentinel semantics handled by the real DB; here None = keep.
        if rating_enabled is not None:
            self.ticket_depth["rating_enabled"] = bool(rating_enabled)
        if reminder_hours is not None:
            self.ticket_depth["reminder_hours"] = int(reminder_hours)
        if autoclose_hours is not None:
            self.ticket_depth["autoclose_hours"] = int(autoclose_hours)
        if autoclose_grace_hours is not None:
            self.ticket_depth["autoclose_grace_hours"] = int(autoclose_grace_hours)

    async def fetchone(self, query, *args):
        return self.suggestion_row

    async def execute(self, query, *args):
        self.executed.append((query, args))
        if self.suggestion_row is None:
            self.suggestion_row = {"channel_id": None, "log_channel_id": None}
        if "channel_id" in query and "log_channel_id" not in query.split("VALUES")[0]:
            self.suggestion_row["channel_id"] = args[1]
        elif "log_channel_id" in query:
            self.suggestion_row["log_channel_id"] = args[1]


class WebCoverageBase(unittest.TestCase):
    permission = "write"

    def setUp(self):
        self.db = FakeSharedDB()
        self._state = {"permission": self.permission}

        async def fake_ensure():
            return None

        def guild_access():
            return {"user_id": "1", "guild_permission": self._state["permission"]}

        def write_access():
            if self._state["permission"] not in ("write", "owner"):
                from fastapi import HTTPException
                raise HTTPException(status_code=403, detail="write required")
            return {"user_id": "1", "guild_permission": self._state["permission"]}

        def owner_access():
            if self._state["permission"] != "owner":
                from fastapi import HTTPException
                raise HTTPException(status_code=403, detail="owner required")
            return {"user_id": "1", "guild_permission": "owner"}

        self._patches = [
            mock.patch.object(main, "shared_db", self.db),
            mock.patch.object(main, "_ensure_shared_db_pool", fake_ensure),
            mock.patch.object(main, "RATE_LIMIT", 100000),
        ]
        for p in self._patches:
            p.start()
        # The rate limiter keeps per-IP counters in a module-global dict;
        # our requests would otherwise starve later test files (429s).
        # Snapshot and clear it, restore on cleanup.
        saved_counts = dict(main.ip_request_counts)
        main.ip_request_counts.clear()

        def _restore():
            for p in reversed(self._patches):
                p.stop()
            main.ip_request_counts.clear()
            main.ip_request_counts.update(saved_counts)

        self.addCleanup(_restore)
        main.app.dependency_overrides[main.verify_guild_access] = guild_access
        main.app.dependency_overrides[main.verify_write_access] = write_access
        main.app.dependency_overrides[main.verify_owner_access] = owner_access
        self.addCleanup(main.app.dependency_overrides.clear)
        self.client = TestClient(main.app, raise_server_exceptions=False)


class TestStringOverrides(WebCoverageBase):
    def test_get_lists_curated_keys_with_current_text(self):
        self.db.overrides = {"tour.welcome_title": "Selam"}
        r = self.client.get(f"/api/string-overrides/{GUILD}")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        keys = {k["key"]: k["text"] for k in body["keys"]}
        self.assertEqual(keys["tour.welcome_title"], "Selam")
        self.assertEqual(keys["tour.welcome_body"], "")

    def test_get_includes_current_default_text_from_bot_locale(self):
        # The panel previews what blank text falls back to: every key
        # carries default_text resolved from the bot locale catalog
        # (guild language, else the bot default locale) plus its
        # setup-panel label_key, never the raw key itself.
        from core.i18n import t as bot_t

        r = self.client.get(f"/api/string-overrides/{GUILD}")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertIn(body["default_locale"], ("en", "tr", "de", "fr", "es"))
        by_key = {k["key"]: k for k in body["keys"]}
        for key, entry in by_key.items():
            self.assertEqual(entry["default_text"], bot_t(key, body["default_locale"]), key)
            self.assertNotEqual(entry["default_text"], key, key)
            self.assertTrue(entry["label_key"].startswith("setup.welcome_override.label_"), key)
        self.assertIn("{guild}", by_key["tour.welcome_title"]["default_text"])
        self.assertIn("{mention}", by_key["events.welcome_ping"]["default_text"])

    def test_post_set_and_blank_deletes(self):
        r = self.client.post(f"/api/string-overrides/{GUILD}",
                             json={"key": "tour.welcome_body", "text": "Hoş geldin"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.db.overrides["tour.welcome_body"], "Hoş geldin")
        r = self.client.post(f"/api/string-overrides/{GUILD}",
                             json={"key": "tour.welcome_body", "text": ""})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("tour.welcome_body", self.db.overrides)

    def test_post_rejects_non_curated_key(self):
        r = self.client.post(f"/api/string-overrides/{GUILD}",
                             json={"key": "evil.key", "text": "x"})
        self.assertEqual(r.status_code, 400)

    def test_delete_endpoint(self):
        self.db.overrides = {"events.welcome_ping": "<@1>"}
        r = self.client.delete(f"/api/string-overrides/{GUILD}/events.welcome_ping")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.db.overrides, {})

    def test_read_user_cannot_write(self):
        self._state["permission"] = "read"
        r = self.client.post(f"/api/string-overrides/{GUILD}",
                             json={"key": "tour.welcome_title", "text": "x"})
        self.assertEqual(r.status_code, 403)


class TestAntiNuke(WebCoverageBase):
    def test_get_defaults_when_no_row(self):
        r = self.client.get(f"/api/settings/anti-nuke/{GUILD}")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["enabled"])
        self.assertEqual(body["mode"], "stop_actions")
        self.assertFalse(body["locked"])

    def test_write_user_cannot_save_owner_can(self):
        payload = {"enabled": True, "mode": "strip_admin", "window_seconds": 30,
                   "ban_threshold": 3, "kick_threshold": 4, "role_threshold": 9,
                   "channel_delete_threshold": 2}
        r = self.client.post(f"/api/settings/anti-nuke/{GUILD}", json=payload)
        self.assertEqual(r.status_code, 403)  # permission=write, bot gate is owner
        self._state["permission"] = "owner"
        r = self.client.post(f"/api/settings/anti-nuke/{GUILD}", json=payload)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["mode"], "strip_admin")
        self.assertEqual(self.db.anti_nuke.window_seconds, 30)

    def test_save_preserves_lock_state(self):
        self.db.anti_nuke = AntiNukeSettings(guild_id=GUILD, locked=True, locked_by="7")
        self._state["permission"] = "owner"
        r = self.client.post(f"/api/settings/anti-nuke/{GUILD}", json={
            "enabled": True, "mode": "stop_actions", "window_seconds": 60,
            "ban_threshold": 5, "kick_threshold": 5, "role_threshold": 10,
            "channel_delete_threshold": 3})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["locked"])
        self.assertTrue(self.db.anti_nuke.locked)

    def test_validation_rejects_bad_mode_and_thresholds(self):
        self._state["permission"] = "owner"
        base = {"enabled": True, "mode": "stop_actions", "window_seconds": 60,
                "ban_threshold": 5, "kick_threshold": 5, "role_threshold": 10,
                "channel_delete_threshold": 3}
        r = self.client.post(f"/api/settings/anti-nuke/{GUILD}", json={**base, "mode": "bogus"})
        self.assertEqual(r.status_code, 400)
        r = self.client.post(f"/api/settings/anti-nuke/{GUILD}", json={**base, "window_seconds": 5})
        self.assertEqual(r.status_code, 400)
        r = self.client.post(f"/api/settings/anti-nuke/{GUILD}", json={**base, "ban_threshold": 101})
        self.assertEqual(r.status_code, 400)


class TestAnalytics(WebCoverageBase):
    def test_top_channels_ranked_and_capped(self):
        r = self.client.get(f"/api/analytics/{GUILD}?limit=2")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual([c["channel_id"] for c in body["top_channels"]], ["111", "333"])
        self.assertEqual(body["top_members"][0]["user_id"], "43")
        self.assertEqual(body["limit"], 2)

    def test_limit_clamped_to_bot_max(self):
        r = self.client.get(f"/api/analytics/{GUILD}?limit=999")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["limit"], 25)


class TestRepRewards(WebCoverageBase):
    def test_crud_and_validation(self):
        r = self.client.post(f"/api/rep-rewards/{GUILD}", json={"min_rep": 5, "role_id": "555"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["rewards"], [{"min_rep": 5, "role_id": "555"}])
        r = self.client.post(f"/api/rep-rewards/{GUILD}", json={"min_rep": 0, "role_id": "555"})
        self.assertEqual(r.status_code, 400)
        r = self.client.post(f"/api/rep-rewards/{GUILD}", json={"min_rep": 5, "role_id": GUILD})
        self.assertEqual(r.status_code, 400)  # @everyone rejected like the cog
        self.assertEqual(r.status_code, 400)
        r = self.client.delete(f"/api/rep-rewards/{GUILD}/5")
        self.assertEqual(r.status_code, 200)
        r = self.client.delete(f"/api/rep-rewards/{GUILD}/5")
        self.assertEqual(r.status_code, 404)


class TestTicketDepth(WebCoverageBase):
    def test_update_and_bounds(self):
        r = self.client.post(f"/api/settings/ticket-depth/{GUILD}",
                             json={"reminder_hours": 72, "rating_enabled": False})
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["reminder_hours"], 72)
        self.assertFalse(body["rating_enabled"])
        self.assertEqual(body["autoclose_grace_hours"], 24)  # untouched kept
        r = self.client.post(f"/api/settings/ticket-depth/{GUILD}",
                             json={"autoclose_hours": 8761})
        self.assertEqual(r.status_code, 400)


class TestSuggestionSettings(WebCoverageBase):
    TEXT_ID = "123456789012345678"   # type 0 in _known below / snowflake-shaped
    LOG_ID = "123456789012345679"

    def _known(self, mapping):
        async def fake_known(guild_id):
            return mapping
        return mock.patch.object(main, "_known_suggestion_channels", fake_known)

    def test_owner_only_and_channel_writes(self):
        payload = {"channel_id": self.TEXT_ID, "log_channel_id": self.LOG_ID}
        r = self.client.post(f"/api/settings/suggestions/{GUILD}", json=payload)
        self.assertEqual(r.status_code, 403)  # write != owner (bot: kumiho_check owner)
        self._state["permission"] = "owner"
        with self._known(None):
            r = self.client.post(f"/api/settings/suggestions/{GUILD}", json=payload)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["channel_id"], self.TEXT_ID)
            self.assertEqual(r.json()["log_channel_id"], self.LOG_ID)
            r = self.client.post(f"/api/settings/suggestions/{GUILD}", json={"channel_id": "abc"})
            self.assertEqual(r.status_code, 400)
            # Bogus short digit strings no longer save green.
            r = self.client.post(f"/api/settings/suggestions/{GUILD}", json={"channel_id": "777"})
            self.assertEqual(r.status_code, 400)
            self.assertIn("channel_id", r.json()["detail"])

    def test_known_guild_rejects_unknown_and_non_text_channels(self):
        self._state["permission"] = "owner"
        voice_id = "123456789012345680"
        category_id = "123456789012345681"
        known = {self.TEXT_ID: 0, self.LOG_ID: 5, voice_id: 2, category_id: 4}
        with self._known(known):
            r = self.client.post(f"/api/settings/suggestions/{GUILD}", json={"channel_id": self.TEXT_ID})
            self.assertEqual(r.status_code, 200)
            r = self.client.post(f"/api/settings/suggestions/{GUILD}", json={"log_channel_id": self.LOG_ID})
            self.assertEqual(r.status_code, 200)  # announcement (5) is text-capable
            # Snowflake-shaped but not in this guild.
            r = self.client.post(f"/api/settings/suggestions/{GUILD}", json={"channel_id": "999999999999999999"})
            self.assertEqual(r.status_code, 400)
            self.assertIn("does not exist in this guild", r.json()["detail"])
            # Voice / category channels cannot receive suggestion posts.
            for bad in (voice_id, category_id):
                r = self.client.post(f"/api/settings/suggestions/{GUILD}", json={"channel_id": bad})
                self.assertEqual(r.status_code, 400, bad)
                self.assertIn("must be a text channel", r.json()["detail"])
            # A bad log id must not apply the (valid) board change first.
            before = dict(self.db.suggestion_row)
            r = self.client.post(f"/api/settings/suggestions/{GUILD}",
                                 json={"channel_id": self.LOG_ID, "log_channel_id": voice_id})
            self.assertEqual(r.status_code, 400)
            self.assertEqual(self.db.suggestion_row, before)

    def test_dual_write_preservation_fake_db(self):
        # Set A then B (separate requests, one field each): both survive.
        self._state["permission"] = "owner"
        with self._known(None):
            r = self.client.post(f"/api/settings/suggestions/{GUILD}", json={"channel_id": self.TEXT_ID})
            self.assertEqual(r.status_code, 200)
            r = self.client.post(f"/api/settings/suggestions/{GUILD}", json={"log_channel_id": self.LOG_ID})
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["channel_id"], self.TEXT_ID)
            self.assertEqual(r.json()["log_channel_id"], self.LOG_ID)
            upserts = [q for q, _ in self.db.executed if "suggestion_config" in q]
            self.assertTrue(upserts)
            self.assertTrue(all("ON CONFLICT(guild_id) DO UPDATE" in q for q in upserts), upserts)


if __name__ == "__main__":
    unittest.main()
