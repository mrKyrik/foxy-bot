"""Oda-kurulum POST/DELETE API tests: setup_private_voice / delete_private_voice.

Scope (web/api/main.py):
- POST /api/settings/oda-kurulum/{guild_id} (setup_private_voice, :592-637):
  category non-201 -> 400 (:606-07), hub non-201 -> 400 (:618-19),
  happy 201+201 -> upsert + commit + id return (:624-637).
- DELETE /api/settings/oda-kurulum/{guild_id} (delete_private_voice, :639-667):
  no row -> success without a Discord call; row present -> delete hub+category
  (:660-63); Discord exception swallowed -> still success (:664-67).

Pattern: tests/test_webapi_error_leak.py (handlers called directly);
api_main.requests.post/delete + fake get_db_connection are mocked.
No live DB / Discord is touched; production code is unchanged (characterization).
"""

import os
import sys
import unittest
from unittest.mock import patch

from fastapi import HTTPException

os.environ.setdefault("JWT_SECRET", "test-smoke-secret")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from web.api import main as api_main  # noqa: E402

GUILD_ID = "123456789012345678"
CATEGORY_ID = "222333444555666777"
HUB_ID = "333444555666777888"


class _FakeResp:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


class _FakeCursor:
    def __init__(self, db):
        self._db = db

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))

    async def fetchone(self):
        return self._db.row


class _FakeConn:
    """The conn interface expected by setup/delete_private_voice (cursor/commit/close)."""

    def __init__(self, row=None):
        self.row = row
        self.executed = []
        self.committed = False
        self.closed = False

    def cursor(self):
        return _FakeCursor(self)

    async def commit(self):
        self.committed = True

    async def close(self):
        self.closed = True


def _fake_connection_factory(conn, calls):
    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return conn

    return _get_db_connection


class TestSetupPrivateVoice(unittest.IsolatedAsyncioTestCase):
    async def test_category_non_201_returns_400(self):
        conn = _FakeConn()
        calls = []
        with patch.object(api_main.requests, "post",
                          return_value=_FakeResp(403)) as mock_post, \
             patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(conn, calls)):
            with self.assertRaises(HTTPException) as cm:
                await api_main.setup_private_voice(GUILD_ID, {})
        self.assertEqual(cm.exception.status_code, 400)
        self.assertEqual(cm.exception.detail,
                         "The category could not be created. Check the bot's permissions.")
        self.assertEqual(mock_post.call_count, 1)
        # Only the locale read touches the DB (one SELECT, no writes) before the POST.
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(conn.executed), 1)
        self.assertIn("guild_preferences", conn.executed[0][0])

    async def test_hub_non_201_returns_400(self):
        conn = _FakeConn()
        calls = []
        responses = [_FakeResp(201, {"id": CATEGORY_ID}), _FakeResp(500)]
        with patch.object(api_main.requests, "post",
                          side_effect=responses) as mock_post, \
             patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(conn, calls)):
            with self.assertRaises(HTTPException) as cm:
                await api_main.setup_private_voice(GUILD_ID, {})
        self.assertEqual(cm.exception.status_code, 400)
        self.assertEqual(cm.exception.detail, "The voice channel could not be created.")
        self.assertEqual(mock_post.call_count, 2)
        # Only the locale read touches the DB (one SELECT, no writes).
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(conn.executed), 1)
        self.assertIn("guild_preferences", conn.executed[0][0])

    async def test_happy_path_upserts_and_returns_ids(self):
        conn = _FakeConn()
        calls = []
        responses = [_FakeResp(201, {"id": CATEGORY_ID}),
                     _FakeResp(201, {"id": HUB_ID})]
        with patch.object(api_main.requests, "post",
                          side_effect=responses) as mock_post, \
             patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(conn, calls)):
            result = await api_main.setup_private_voice(GUILD_ID, {})

        self.assertEqual(result, {"status": "success",
                                  "hub_id": HUB_ID,
                                  "category_id": CATEGORY_ID})
        self.assertEqual(mock_post.call_count, 2)

        cat_call, vc_call = mock_post.call_args_list
        cat_url, cat_kw = cat_call.args[0], cat_call.kwargs
        self.assertTrue(cat_url.endswith(f"/guilds/{GUILD_ID}/channels"))
        self.assertEqual(cat_kw["json"], {"name": "🎙️ Private Rooms", "type": 4})
        self.assertEqual(cat_kw["timeout"], 5)
        self.assertTrue(cat_kw["headers"]["Authorization"].startswith("Bot "))

        vc_url, vc_kw = vc_call.args[0], vc_call.kwargs
        self.assertTrue(vc_url.endswith(f"/guilds/{GUILD_ID}/channels"))
        self.assertEqual(vc_kw["json"], {"name": "➕ Create Room", "type": 2,
                                         "parent_id": CATEGORY_ID})
        self.assertEqual(vc_kw["timeout"], 5)

        self.assertEqual(len(conn.executed), 2)
        self.assertIn("guild_preferences", conn.executed[0][0])
        sql, params = conn.executed[1]
        self.assertIn("INSERT INTO private_voice_hubs", sql)
        self.assertIn("ON CONFLICT(guild_id) DO UPDATE", sql)
        self.assertEqual(params, (GUILD_ID, str(HUB_ID), str(CATEGORY_ID)))
        self.assertTrue(conn.committed)
        self.assertTrue(conn.closed)


    async def test_happy_path_uses_guild_locale_channel_names(self):
        # Locale-aware pin (LANG-1): the created names come from
        # locales/<guild locale>.json setup.voice -- the bot's own keys.
        import json as _json
        import os as _os

        for locale in ("tr", "de"):
            conn = _FakeConn(row={"default_locale": locale})
            calls = []
            responses = [_FakeResp(201, {"id": CATEGORY_ID}),
                         _FakeResp(201, {"id": HUB_ID})]
            with patch.object(api_main.requests, "post",
                              side_effect=responses) as mock_post, \
                 patch.object(api_main, "get_db_connection",
                              _fake_connection_factory(conn, calls)):
                result = await api_main.setup_private_voice(GUILD_ID, {})
            self.assertEqual(result["status"], "success")
            cat_kw = mock_post.call_args_list[0][1]
            vc_kw = mock_post.call_args_list[1][1]
            locale_path = _os.path.join(PROJECT_ROOT, "locales", f"{locale}.json")
            with open(locale_path, encoding="utf-8") as fh:
                voice = _json.load(fh)["setup"]["voice"]
            self.assertEqual(cat_kw["json"]["name"], voice["category_name"])
            self.assertEqual(vc_kw["json"]["name"], voice["hub_channel_name"])


class TestDeletePrivateVoice(unittest.IsolatedAsyncioTestCase):
    async def test_no_row_returns_success_without_discord_calls(self):
        conn = _FakeConn(row=None)
        calls = []
        with patch.object(api_main.requests, "delete") as mock_delete, \
             patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(conn, calls)):
            result = await api_main.delete_private_voice(GUILD_ID, {})

        self.assertEqual(result, {"status": "success"})
        mock_delete.assert_not_called()
        # Even with no row, the DB record delete + commit run unconditionally (:652-53).
        sqls = [sql for sql, _ in conn.executed]
        self.assertTrue(any("DELETE FROM private_voice_hubs" in s for s in sqls))
        self.assertTrue(conn.committed)
        self.assertTrue(conn.closed)

    async def test_row_deletes_hub_then_category_on_discord(self):
        conn = _FakeConn(row={"hub_id": HUB_ID, "category_id": CATEGORY_ID})
        calls = []
        with patch.object(api_main.requests, "delete") as mock_delete, \
             patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(conn, calls)):
            result = await api_main.delete_private_voice(GUILD_ID, {})

        self.assertEqual(result, {"status": "success"})
        self.assertEqual(mock_delete.call_count, 2)
        urls = [c.args[0] for c in mock_delete.call_args_list]
        self.assertEqual(urls, [
            f"https://discord.com/api/v10/channels/{HUB_ID}",
            f"https://discord.com/api/v10/channels/{CATEGORY_ID}",
        ])
        for c in mock_delete.call_args_list:
            self.assertEqual(c.kwargs["timeout"], 5)
            self.assertTrue(c.kwargs["headers"]["Authorization"].startswith("Bot "))
        sqls = [sql for sql, _ in conn.executed]
        self.assertTrue(any("SELECT hub_id, category_id FROM private_voice_hubs" in s
                            for s in sqls))
        self.assertTrue(any("DELETE FROM private_voice_hubs" in s for s in sqls))
        self.assertTrue(conn.committed)
        self.assertTrue(conn.closed)

    async def test_discord_exception_is_swallowed_returns_success(self):
        conn = _FakeConn(row={"hub_id": HUB_ID, "category_id": CATEGORY_ID})
        calls = []
        with patch.object(api_main.requests, "delete",
                          side_effect=RuntimeError("SECRET_DISCORD_DOWN")) as mock_delete, \
             patch.object(api_main, "get_db_connection",
                          _fake_connection_factory(conn, calls)):
            result = await api_main.delete_private_voice(GUILD_ID, {})

        self.assertEqual(result, {"status": "success"})
        # The try block covers both deletes (:659-65): the first error skips the second.
        self.assertEqual(mock_delete.call_count, 1)
        self.assertTrue(conn.committed)


if __name__ == "__main__":
    unittest.main()
