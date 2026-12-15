"""Leveling settings web API tests (flow12-nextparity).

Scope (web/api/main.py):
- GET /api/level-settings/{guild}  (verify_guild_access — read is enough)
- PUT /api/level-settings/{guild}  (verify_write_access — replace-all over
  level_settings + level_ignores + level_multipliers, the same tables
  the Discord writers maintain; no new schema)
  Validation mirrors Discord: channel id or empty; xp >= 0 with
  max >= min (null = cog defaults 15/25); multiplier roles are
  snowflakes != @everyone, > 0, no duplicates, and must exist in the
  live guild-role payload when it is available. A rejected payload
  never reaches replace_level_settings.

Plus Database.get_level_settings / replace_level_settings accessor
pins and Leveling._refresh_level_guild_cache pins (the TTL-guarded
bot-side cache refresh that makes web writes effective).
"""
import asyncio
import base64
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("JWT_SECRET", "level-settings-unit-test-secret")
os.environ.setdefault("TOKEN_ENCRYPTION_KEY", base64.b64encode(b"\x01" * 32).decode())

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from fastapi import HTTPException
from fastapi.testclient import TestClient

from web.api import main

GUILD = "999888777666555444"
CHANNEL_A = "111222333444555666"
CHANNEL_B = "222333444555666777"
ROLE_A = "111222333444555666"
ROLE_B = "222333444555666777"
ROLE_UNKNOWN = "333444555666777888"


def _empty_settings():
    return {
        "channel_id": None,
        "min_xp": None,
        "max_xp": None,
        "ignored_channel_ids": [],
        "multipliers": [],
    }


class FakeSharedDB:
    def __init__(self):
        self.settings = _empty_settings()
        self.replace_calls = []

    async def get_level_settings(self, guild_id):
        result = dict(self.settings)
        result["ignored_channel_ids"] = list(self.settings["ignored_channel_ids"])
        result["multipliers"] = list(self.settings["multipliers"])
        return result

    async def replace_level_settings(
        self, guild_id, channel_id, min_xp, max_xp, ignored_channel_ids, multipliers
    ):
        self.replace_calls.append(
            (channel_id, min_xp, max_xp, list(ignored_channel_ids), list(multipliers))
        )
        self.settings = {
            "channel_id": channel_id,
            "min_xp": min_xp,
            "max_xp": max_xp,
            "ignored_channel_ids": list(ignored_channel_ids),
            "multipliers": list(multipliers),
        }
        return await self.get_level_settings(guild_id)


class LevelSettingsBase(unittest.TestCase):
    permission = "write"

    def setUp(self):
        self.db = FakeSharedDB()
        self.live_roles = None  # None = payload unavailable (fallback path)
        self._state = {"permission": self.permission}

        async def fake_ensure():
            return None

        def guild_access():
            return {"user_id": "1", "guild_permission": self._state["permission"]}

        def write_access():
            if self._state["permission"] not in ("write", "owner"):
                raise HTTPException(status_code=403, detail="write required")
            return {"user_id": "1", "guild_permission": self._state["permission"]}

        self._patches = [
            mock.patch.object(main, "shared_db", self.db),
            mock.patch.object(main, "_ensure_shared_db_pool", fake_ensure),
            mock.patch.object(main, "RATE_LIMIT", 100000),
            mock.patch.object(main, "_fetch_guild_role_ids", lambda gid: self.live_roles),
        ]
        for p in self._patches:
            p.start()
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
        self.addCleanup(main.app.dependency_overrides.clear)
        self.client = TestClient(main.app, raise_server_exceptions=False)

    def put(self, payload):
        return self.client.put(f"/api/level-settings/{GUILD}", json=payload)

    def full_payload(self, **overrides):
        payload = {
            "channel_id": CHANNEL_A,
            "min_xp": 10,
            "max_xp": 30,
            "ignored_channel_ids": [CHANNEL_B],
            "multipliers": [{"role_id": ROLE_A, "multiplier": 1.5}],
        }
        payload.update(overrides)
        return payload


class TestLevelSettingsApi(LevelSettingsBase):
    def test_get_empty_defaults(self):
        r = self.client.get(f"/api/level-settings/{GUILD}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"guild_id": GUILD, **_empty_settings()})

    def test_put_full_then_get(self):
        r = self.put(self.full_payload())
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertEqual(body["channel_id"], CHANNEL_A)
        self.assertEqual(body["min_xp"], 10)
        self.assertEqual(body["max_xp"], 30)
        self.assertEqual(body["ignored_channel_ids"], [CHANNEL_B])
        self.assertEqual(
            body["multipliers"], [{"role_id": ROLE_A, "multiplier": 1.5}]
        )
        r = self.client.get(f"/api/level-settings/{GUILD}")
        self.assertEqual(r.json()["multipliers"], [{"role_id": ROLE_A, "multiplier": 1.5}])

    def test_put_empty_clears_everything(self):
        self.put(self.full_payload())
        r = self.put({})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["channel_id"], None)
        self.assertEqual(r.json()["min_xp"], None)
        self.assertEqual(r.json()["max_xp"], None)
        self.assertEqual(r.json()["ignored_channel_ids"], [])
        self.assertEqual(r.json()["multipliers"], [])

    def test_channel_mention_form_accepted(self):
        r = self.put(self.full_payload(channel_id=f"<#{CHANNEL_A}>"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["channel_id"], CHANNEL_A)

    def test_invalid_channel_rejected_without_write(self):
        r = self.put(self.full_payload(channel_id="not-a-channel"))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.db.replace_calls, [])

    def test_xp_range_rejected_without_write(self):
        for bad in (
            {"min_xp": -1, "max_xp": 30},
            {"min_xp": 40, "max_xp": 30},
            {"min_xp": None, "max_xp": 10},   # effective min defaults to 15
            {"min_xp": 30, "max_xp": None},   # effective max defaults to 25
        ):
            r = self.put(self.full_payload(**bad))
            self.assertEqual(r.status_code, 400, bad)
        self.assertEqual(self.db.replace_calls, [])

    def test_xp_equal_bounds_and_zero_accepted(self):
        r = self.put(self.full_payload(min_xp=0, max_xp=0))
        self.assertEqual(r.status_code, 200)
        self.assertEqual((r.json()["min_xp"], r.json()["max_xp"]), (0, 0))

    def test_ignored_invalid_entry_rejected_without_write(self):
        r = self.put(self.full_payload(ignored_channel_ids=[CHANNEL_B, "nope"]))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.db.replace_calls, [])

    def test_ignored_duplicates_deduped(self):
        r = self.put(self.full_payload(ignored_channel_ids=[CHANNEL_B, CHANNEL_B]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["ignored_channel_ids"], [CHANNEL_B])

    def test_multiplier_must_be_positive(self):
        for bad in (0, -1.5):
            r = self.put(self.full_payload(
                multipliers=[{"role_id": ROLE_A, "multiplier": bad}]
            ))
            self.assertEqual(r.status_code, 400, bad)
        self.assertEqual(self.db.replace_calls, [])

    def test_multiplier_role_shape_and_duplicates_rejected(self):
        for bad in (
            [{"role_id": "555", "multiplier": 2}],
            [{"role_id": GUILD, "multiplier": 2}],  # @everyone
            [{"role_id": ROLE_A, "multiplier": 2}, {"role_id": ROLE_A, "multiplier": 3}],
        ):
            r = self.put(self.full_payload(multipliers=bad))
            self.assertEqual(r.status_code, 400, bad)
        self.assertEqual(self.db.replace_calls, [])

    def test_multiplier_role_must_exist_in_live_payload_when_available(self):
        self.live_roles = {ROLE_A, ROLE_B}
        r = self.put(self.full_payload(
            multipliers=[{"role_id": ROLE_UNKNOWN, "multiplier": 2}]
        ))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.db.replace_calls, [])
        r = self.put(self.full_payload())
        self.assertEqual(r.status_code, 200)

    def test_multiplier_role_shape_only_when_live_payload_unavailable(self):
        self.live_roles = None
        r = self.put(self.full_payload(
            multipliers=[{"role_id": ROLE_UNKNOWN, "multiplier": 2}]
        ))
        self.assertEqual(r.status_code, 200)

    def test_put_write_gated_but_get_readable(self):
        self._state["permission"] = "read"
        r = self.put(self.full_payload())
        self.assertEqual(r.status_code, 403)
        r = self.client.get(f"/api/level-settings/{GUILD}")
        self.assertEqual(r.status_code, 200)


class TestLevelSettingsDbAccessors(unittest.TestCase):
    def _db(self):
        from core.database import Database

        db = Database.__new__(Database)
        db.calls = []
        db.settings_row = {
            "level_channel_id": CHANNEL_A,
            "min_xp": 10,
            "max_xp": 30,
        }
        db.ignore_rows = [{"channel_id": CHANNEL_B}]
        db.mult_rows = [{"role_id": ROLE_A, "multiplier": 1.5}]

        async def fake_fetchone(query, *args):
            db.calls.append(("fetchone", query, args))
            return dict(db.settings_row) if db.settings_row is not None else None

        async def fake_fetchall(query, *args):
            db.calls.append(("fetchall", query, args))
            if "level_ignores" in query:
                return list(db.ignore_rows)
            return list(db.mult_rows)

        async def fake_execute(query, *args):
            db.calls.append(("execute", query, args))
            return mock.Mock(rowcount=1)

        async def fake_executemany(query, data):
            db.calls.append(("executemany", query, data))
            return mock.Mock(rowcount=len(data))

        db.fetchone = fake_fetchone
        db.fetchall = fake_fetchall
        db.execute = fake_execute
        db.executemany = fake_executemany
        return db

    def test_get_parses_rows(self):
        db = self._db()
        settings = asyncio.run(db.get_level_settings(GUILD))
        self.assertEqual(settings["channel_id"], CHANNEL_A)
        self.assertEqual(settings["min_xp"], 10)
        self.assertEqual(settings["max_xp"], 30)
        self.assertEqual(settings["ignored_channel_ids"], [CHANNEL_B])
        self.assertEqual(settings["multipliers"], [(ROLE_A, 1.5)])
        tables = [c[1] for c in db.calls]
        self.assertIn("level_settings", tables[0])
        self.assertTrue(any("level_ignores" in q for q in tables))
        self.assertTrue(any("level_multipliers" in q for q in tables))

    def test_get_without_row_returns_defaults(self):
        db = self._db()
        db.settings_row = None
        db.ignore_rows = []
        db.mult_rows = []
        settings = asyncio.run(db.get_level_settings(GUILD))
        self.assertEqual(settings, _empty_settings())

    def test_replace_writes_all_three_tables_then_rereads(self):
        db = self._db()
        asyncio.run(db.replace_level_settings(
            GUILD, CHANNEL_A, 10, 30, [CHANNEL_B], [(ROLE_A, 1.5)]
        ))
        kinds = [c[0] for c in db.calls]
        # DELETE+INSERT settings, DELETE+INSERT ignores,
        # DELETE+INSERT multipliers, then the get re-read.
        self.assertEqual(
            kinds[:6],
            ["execute", "execute", "execute", "executemany", "execute", "executemany"],
        )
        self.assertEqual(db.calls[1][2], (GUILD, CHANNEL_A, 10, 30))
        self.assertEqual(db.calls[3][2], [(GUILD, CHANNEL_B)])
        self.assertEqual(db.calls[5][2], [(GUILD, ROLE_A, 1.5)])
        self.assertEqual(kinds[6:], ["fetchone", "fetchall", "fetchall"])

    def test_replace_empty_skips_inserts(self):
        db = self._db()
        asyncio.run(db.replace_level_settings(GUILD, None, None, None, [], []))
        kinds = [c[0] for c in db.calls]
        self.assertNotIn("executemany", kinds)
        # The settings row is still rewritten (NULLs = cog defaults).
        inserts = [c for c in db.calls if c[0] == "execute" and "INSERT INTO level_settings" in c[1]]
        self.assertEqual(inserts[0][2], (GUILD, None, None, None))


class _StubSettingsDB:
    """DB stub for the cog cache-refresh pins (no discord gateway)."""

    def __init__(self, settings=None):
        self.settings = settings
        self.calls = 0

    async def get_level_settings(self, guild_id):
        self.calls += 1
        return self.settings


class TestLevelSettingsCacheRefresh(unittest.TestCase):
    def _cog(self, db):
        import discord
        from discord.ext import commands

        from Commands.leveling import Leveling

        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
        bot.db = db
        cog = Leveling(bot)
        cog.level_settings = {
            GUILD: {"channel_id": 42, "min_xp": 15, "max_xp": 25}
        }
        cog.ignored_channels = {f"{GUILD}:42", "111:222"}
        cog.level_multipliers = {GUILD: {42: 9.9}}
        return cog

    def test_refresh_updates_caches_and_respects_ttl(self):
        db = _StubSettingsDB({
            "channel_id": CHANNEL_A,
            "min_xp": 10,
            "max_xp": 30,
            "ignored_channel_ids": [CHANNEL_B],
            "multipliers": [(ROLE_A, 1.5)],
        })
        cog = self._cog(db)
        asyncio.run(cog._refresh_level_guild_cache(GUILD))
        self.assertEqual(db.calls, 1)
        self.assertEqual(
            cog.level_settings[GUILD],
            {"channel_id": int(CHANNEL_A), "min_xp": 10, "max_xp": 30},
        )
        # This guild's ignores replaced; other guilds untouched.
        self.assertEqual(cog.ignored_channels, {f"{GUILD}:{CHANNEL_B}", "111:222"})
        self.assertEqual(cog.level_multipliers[GUILD], {int(ROLE_A): 1.5})

        # Within the TTL window no second DB read happens.
        asyncio.run(cog._refresh_level_guild_cache(GUILD))
        self.assertEqual(db.calls, 1)

        # After the window passes the refresh runs again and an empty
        # multiplier list clears the guild's multipliers.
        cog._level_settings_refreshed_at[GUILD] = 0.0
        db.settings = _empty_settings()
        asyncio.run(cog._refresh_level_guild_cache(GUILD))
        self.assertEqual(db.calls, 2)
        self.assertNotIn(GUILD, cog.level_multipliers)
        self.assertEqual(cog.ignored_channels, {"111:222"})

    def test_refresh_without_accessor_keeps_cache(self):
        cog = self._cog(SimpleNamespace())  # no get_level_settings
        asyncio.run(cog._refresh_level_guild_cache(GUILD))
        self.assertEqual(
            cog.level_settings[GUILD],
            {"channel_id": 42, "min_xp": 15, "max_xp": 25},
        )
        self.assertEqual(cog.ignored_channels, {f"{GUILD}:42", "111:222"})

    def test_refresh_db_failure_keeps_stale_cache(self):
        class BoomDB:
            async def get_level_settings(self, guild_id):
                raise RuntimeError("db down")

        cog = self._cog(BoomDB())
        asyncio.run(cog._refresh_level_guild_cache(GUILD))
        self.assertEqual(cog.level_settings[GUILD]["channel_id"], 42)


if __name__ == "__main__":
    unittest.main()
