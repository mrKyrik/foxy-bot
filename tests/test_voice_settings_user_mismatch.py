"""Voice settings user_id mismatch tests (t_3f4ddde0).

Pins the web/api/main.py GET get_user_voice_settings (1299-1301) and
PATCH update_user_voice_settings (1327-1329) branches:
when the payload user_id does not match the path user_id (or the payload
is empty) the handler must return {"error": "Unauthorized request."} without ever going to the DB
and get_db_connection must not be called.

The existing test_webapi_error_leak.py:320-339 tested only a matching user_id;
the mismatch branches were not covered.
"""
import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)

from web.api import main as api_main


class TestVoiceSettingsUserIdMismatch(unittest.IsolatedAsyncioTestCase):
    async def test_get_voice_settings_mismatched_user_id_unauthorized(self):
        mock_conn = AsyncMock()
        with patch.object(api_main, "get_db_connection", mock_conn):
            result = await api_main.get_user_voice_settings(
                "u1", payload={"user_id": "u2"})
        self.assertEqual(result, {"error": "Unauthorized request."})
        mock_conn.assert_not_awaited()

    async def test_get_voice_settings_empty_payload_unauthorized(self):
        mock_conn = AsyncMock()
        with patch.object(api_main, "get_db_connection", mock_conn):
            result = await api_main.get_user_voice_settings(
                "u1", payload={})
        self.assertEqual(result, {"error": "Unauthorized request."})
        mock_conn.assert_not_awaited()

    async def test_patch_voice_settings_mismatched_user_id_unauthorized(self):
        mock_conn = AsyncMock()
        with patch.object(api_main, "get_db_connection", mock_conn):
            result = await api_main.update_user_voice_settings(
                "u1", api_main.PrivateVoiceSettingsUpdate(),
                guild_id="g1", payload={"user_id": "u2"})
        self.assertEqual(result, {"error": "Unauthorized request."})
        mock_conn.assert_not_awaited()

    async def test_patch_voice_settings_empty_payload_unauthorized(self):
        mock_conn = AsyncMock()
        with patch.object(api_main, "get_db_connection", mock_conn):
            result = await api_main.update_user_voice_settings(
                "u1", api_main.PrivateVoiceSettingsUpdate(),
                guild_id="g1", payload={})
        self.assertEqual(result, {"error": "Unauthorized request."})
        mock_conn.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
