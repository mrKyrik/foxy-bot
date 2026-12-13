"""Behavior tests for POST /api/settings/oda-kurulum/manual/{guild_id} (t_576f4c6f).

Scope: web/api/main.py setup_manual_private_voice (:1483-1504)
- happy path: INSERT ... ON CONFLICT(guild_id) DO UPDATE + commit + success (:1492-1498)
- no connection: DB_CONNECTION_FAILED (:1504)

The DB-exception branch is already pinned in tests/test_webapi_error_leak.py:341-351;
it is not repeated here. The handler is called directly (the
test_webapi_error_leak.py:344-347 pattern): get_db_connection is patched
with a fake conn/None. Product code is unchanged.
"""
import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from web.api import main as api_main


class _FakeCursor:
    """Cursor that records execute calls (product: c = conn.cursor(); await c.execute(...))."""

    def __init__(self):
        self.calls = []

    async def execute(self, sql, params=None):
        self.calls.append((sql, params))


class _FakeConn:
    def __init__(self):
        self.cursor_obj = _FakeCursor()
        self.commit_calls = 0
        self.close_calls = 0

    def cursor(self):
        return self.cursor_obj

    async def commit(self):
        self.commit_calls += 1

    async def close(self):
        self.close_calls += 1


def _conn_factory(holder):
    async def _get(*a, **kw):
        holder["conn"] = _FakeConn()
        return holder["conn"]
    return _get


async def _fake_conn_none(*a, **kw):
    return None


class TestManualVoiceSetupHappy(unittest.IsolatedAsyncioTestCase):
    async def test_happy_upsert_commit_close_success(self):
        holder = {}
        with patch.object(api_main, "get_db_connection", _conn_factory(holder)):
            result = await api_main.setup_manual_private_voice(
                "g1",
                api_main.ManualVoiceSetup(category_id="cat1", hub_id="hub1"),
                _={})
        self.assertEqual(
            result,
            {"success": True, "message": "Oda sistemi başarıyla yapılandırıldı!"})
        conn = holder["conn"]
        self.assertEqual(len(conn.cursor_obj.calls), 1)
        sql, params = conn.cursor_obj.calls[0]
        # INSERT + ON CONFLICT UPDATE schema (main.py:1493-1494)
        self.assertIn("INSERT INTO private_voice_hubs", sql)
        self.assertIn("(guild_id, hub_id, category_id)", sql)
        self.assertIn("VALUES (?, ?, ?)", sql)
        self.assertIn("ON CONFLICT(guild_id) DO UPDATE", sql)
        self.assertIn("hub_id=excluded.hub_id", sql)
        self.assertIn("category_id=excluded.category_id", sql)
        # parameter order (main.py:1495): guild_id, hub_id, category_id
        self.assertEqual(params, ("g1", "hub1", "cat1"))
        self.assertEqual(conn.commit_calls, 1)
        self.assertEqual(conn.close_calls, 1)

    async def test_happy_param_order_not_swapped(self):
        # If hub/category were swapped the assert must fail; use distinguishing values.
        holder = {}
        with patch.object(api_main, "get_db_connection", _conn_factory(holder)):
            result = await api_main.setup_manual_private_voice(
                "guild-XYZ",
                api_main.ManualVoiceSetup(category_id="CAT-AAA", hub_id="HUB-BBB"),
                _={})
        self.assertTrue(result["success"])
        _sql, params = holder["conn"].cursor_obj.calls[0]
        self.assertEqual(params, ("guild-XYZ", "HUB-BBB", "CAT-AAA"))
        self.assertEqual(holder["conn"].commit_calls, 1)
        self.assertEqual(holder["conn"].close_calls, 1)


class TestManualVoiceSetupNoConnection(unittest.IsolatedAsyncioTestCase):
    async def test_no_connection_returns_db_connection_failed(self):
        with patch.object(api_main, "get_db_connection", _fake_conn_none):
            result = await api_main.setup_manual_private_voice(
                "g1",
                api_main.ManualVoiceSetup(category_id="cat1", hub_id="hub1"),
                _={})
        self.assertEqual(result, {"error": "DB_CONNECTION_FAILED"})


if __name__ == "__main__":
    unittest.main()
