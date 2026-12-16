"""Flow13 P12: zero-guild dead end for newly invited servers.

Before: inviting the bot to a fresh server only synced the channel
cache (main.on_guild_join); no ``log_settings`` row was created, so
the web panel guild picker (DB fallback in ``resolve_allowed_guilds``
reads ``log_settings`` guild ids) never listed the server, and the
dashboard showed an eternal empty panel with no invite CTA.

Fix pinned here:
- Bot: ``Database.ensure_log_settings_row`` is an idempotent
  ``INSERT OR IGNORE`` into both log tables with every toggle
  explicitly on (flow15-freshdefaults; was a bare guild_id-only
  insert whose NULL toggles disagreed with the panel's on-display),
  called from ``main.on_guild_join`` and the ``on_ready`` cache sync
  (heals pre-existing rowless guilds).
- API: after the join row exists, ``resolve_allowed_guilds`` includes
  the guild via the DB fallback when the bot-guilds fetch fails, and
  via the bot list when it succeeds (rowless race window).
- Web: NoGuildState carries the invite CTA (BOT_INVITE_URL), the
  f.log first-setup step and a full re-check (POST /auth/refresh via
  GuildContext.refreshGuilds) — stale-JWT guild snapshot refetch.
"""

import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    sys.path.insert(0, _p)

os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ.setdefault("OWNER_ID", "123456789")

import main  # noqa: E402
import dbtools  # noqa: E402,F401  (sets the test JWT_SECRET default)
from core.database import Database  # noqa: E402
from web.api import main as api_main  # noqa: E402

NEW_GUILD = "777888999000111222"
USER_ID = "111222333444555666"


# ---------------------------------------------------------------- fake DBs

class _RecordingDB:
    """Minimal bot.db stand-in recording every call."""

    def __init__(self):
        self.calls = []
        self.log_settings_guilds = set()

    async def bulk_sync_channel_cache(self, guild_id, channel_list):
        self.calls.append(("bulk_sync_channel_cache", guild_id, channel_list))

    async def ensure_log_settings_row(self, guild_id):
        self.calls.append(("ensure_log_settings_row", guild_id))
        self.log_settings_guilds.add(str(guild_id))
        return True


def _fake_guild(gid=NEW_GUILD):
    return SimpleNamespace(
        id=int(gid),
        name="Yeni Sunucu",
        channels=[SimpleNamespace(id=101, name="genel"),
                  SimpleNamespace(id=102, name="loglar")],
    )


# ---------------------------------------------------------------- bot join

class TestGuildJoinCreatesLogSettingsRow(unittest.IsolatedAsyncioTestCase):
    async def test_on_guild_join_syncs_channels_and_ensures_row(self):
        fake_db = _RecordingDB()
        missing = object()
        original_db = getattr(main.bot, "db", missing)
        main.bot.db = fake_db
        try:
            await main.on_guild_join(_fake_guild())
        finally:
            if original_db is missing:
                del main.bot.db
            else:
                main.bot.db = original_db
        kinds = [c[0] for c in fake_db.calls]
        self.assertIn("bulk_sync_channel_cache", kinds)
        self.assertIn(("ensure_log_settings_row", NEW_GUILD), fake_db.calls)
        self.assertIn(NEW_GUILD, fake_db.log_settings_guilds)

    async def test_ensure_row_materializes_on_defaults_no_updates(self):
        """Created rows say on: explicit 1s in both log tables, no UPDATEs.

        Flow15 supersedes the flow13 bare-insert pin: a bare
        ``(guild_id)`` insert left toggles NULL (bot readers treat
        NULL as off) while the panel payload showed on.
        """
        from core.database import LOG_TOGGLE_COLUMNS, log_row_insert_sql

        executed = []

        async def _execute(query, *args):
            executed.append((query, args))

        db = Database.__new__(Database)
        db.execute = _execute
        self.assertTrue(await db.ensure_log_settings_row(12345))
        self.assertEqual(len(executed), 2)  # log_settings + db_log_settings
        self.assertEqual(executed[0][0], log_row_insert_sql("log_settings"))
        self.assertEqual(executed[1][0], log_row_insert_sql("db_log_settings"))
        for query, args in executed:
            self.assertEqual(args, ("12345",))  # int ids normalized to str
            self.assertTrue(query.lower().startswith("insert or ignore"))
            for tk in LOG_TOGGLE_COLUMNS:
                self.assertIn(tk, query)

    async def test_ensure_row_idempotent_and_failure_swallowed(self):
        db = Database.__new__(Database)
        calls = []

        async def _execute(query, *args):
            calls.append((query, args))

        db.execute = _execute
        self.assertTrue(await db.ensure_log_settings_row(NEW_GUILD))
        self.assertTrue(await db.ensure_log_settings_row(NEW_GUILD))
        self.assertEqual(len(calls), 4)  # 2 inserts per call; repeat join harmless

        async def _boom(query, *args):
            raise RuntimeError("SECRET_DB_DOWN")

        db.execute = _boom
        # Guild join must never break on a settings-row failure.
        self.assertFalse(await db.ensure_log_settings_row(NEW_GUILD))


# ------------------------------------------------------- API eligibility

class _FakeResp:
    def __init__(self, status=200, payload=None, exc=None):
        self.status = status
        self._payload = payload
        self._exc = exc

    async def __aenter__(self):
        if self._exc is not None:
            raise self._exc
        return self

    async def __aexit__(self, *a):
        return False

    async def json(self):
        return self._payload


class _FakeSession:
    def __init__(self, routes=None):
        self.routes = dict(routes or {})

    def get(self, url, headers=None, timeout=None):
        return self.routes.get(
            url, _FakeResp(status=404, payload={}))


def _user_guild(gid=NEW_GUILD):
    return {"id": gid, "name": "Yeni Sunucu", "icon": None,
            "owner": True, "permissions": 0}


class TestNewGuildPanelEligibility(unittest.IsolatedAsyncioTestCase):
    async def _resolve(self, *, bot_resp, db_guilds):
        session = _FakeSession({
            "https://discord.com/api/v10/users/@me/guilds": bot_resp,
        })
        fetch = AsyncMock(return_value=(set(db_guilds), {}))
        with patch.object(api_main, "fetch_kumiho_db_data", fetch), \
                patch.dict(os.environ, {
                    "OWNER_ID": "999000111222333444",
                    "DISCORD_TOKEN": "test-bot-token",
                }, clear=True):
            return await api_main.resolve_allowed_guilds(
                session, {"id": USER_ID}, [_user_guild()])

    async def test_db_fallback_includes_just_joined_guild_after_bot_fix(self):
        """Bot-guilds fetch down; the row on_guild_join created carries it."""
        allowed, _owned, formatted = await self._resolve(
            bot_resp=_FakeResp(403, {}), db_guilds={NEW_GUILD})
        self.assertEqual(allowed, [NEW_GUILD])
        self.assertEqual([g["id"] for g in formatted], [NEW_GUILD])

    async def test_bot_list_includes_guild_in_rowless_race_window(self):
        """Even before the row lands, the live bot list includes it."""
        bot_guild = {"id": NEW_GUILD, "name": "Yeni Sunucu", "icon": None,
                     "owner": False, "permissions": 0}
        allowed, _owned, _fmt = await self._resolve(
            bot_resp=_FakeResp(200, [bot_guild]), db_guilds=set())
        self.assertEqual(allowed, [NEW_GUILD])

    async def test_without_row_and_without_bot_list_guild_stays_hidden(self):
        """Pins the pre-fix dead end: DB knows other guilds, not this one."""
        allowed, _owned, _fmt = await self._resolve(
            bot_resp=_FakeResp(403, {}), db_guilds={"555666777"})
        self.assertEqual(allowed, [])


# --------------------------------------------------------- dashboard wiring

DASH = Path(PROJECT_ROOT) / "web" / "dashboard" / "src"


class TestZeroGuildDashboardWiring(unittest.TestCase):
    def test_no_guild_state_has_invite_cta_and_recheck(self):
        src = (DASH / "components" / "NoGuildState.jsx").read_text(encoding="utf-8")
        self.assertIn("BOT_INVITE_URL", src)
        self.assertIn("guild.none_invite", src)
        self.assertIn("guild.none_setup_step", src)
        self.assertIn("guild.none_check_again", src)
        self.assertIn("refreshGuilds({ full: true })", src)

    def test_invite_url_matches_bot_onboarding_pattern(self):
        cfg = (DASH / "config.js").read_text(encoding="utf-8")
        self.assertIn("discord.com/oauth2/authorize", cfg)
        self.assertIn("VITE_DISCORD_CLIENT_ID", cfg)
        self.assertIn("1514724443824328744", cfg)
        self.assertIn("permissions=8", cfg)
        self.assertIn("scope=bot%20applications.commands", cfg)
        # Full re-check: refresh endpoint (live re-derive) then /guilds.
        self.assertIn("/auth/refresh", cfg)
        self.assertIn("refreshAccessTokenAndGuilds", cfg)

    def test_guild_context_exposes_refresh_guilds(self):
        src = (DASH / "GuildContext.jsx").read_text(encoding="utf-8")
        self.assertIn("refreshGuilds", src)
        self.assertIn("refreshAccessTokenAndGuilds", src)

    def test_picker_refetches_on_open(self):
        for rel in ("components/MainSidebar.jsx", "layouts/LogSystemLayout.jsx"):
            src = (DASH / rel).read_text(encoding="utf-8")
            self.assertIn("onFocus={() => refreshGuilds?.()}", src, rel)

    def test_zero_guild_keys_localized_x5(self):
        for loc in ("tr", "en", "de", "es", "fr"):
            text = (DASH / "i18n" / "locales" / loc / "common.js").read_text(
                encoding="utf-8")
            for key in ("guild.none_invite", "guild.none_setup_step",
                        "guild.none_check_again"):
                self.assertIn(key, text, f"{loc}:{key}")


if __name__ == "__main__":
    unittest.main()
