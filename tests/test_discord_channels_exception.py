"""GET /api/discord-channels exception branch tests (t_61b643b2).

get_discord_channels_live: the no-token and non-200 branches are preserved as-is;
requests exception (Timeout) and malformed payload (missing type/id)
return logger.exception + generic {'error': ...} (raw error does not leak);
the 200 type-parsing behavior is pinned without regression.
The handler is called directly; `import requests` is stubbed via sys.modules.
"""
import os
import sys
import types
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("JWT_SECRET", "test-discord-channels-secret")

from web.api import main as api_main


GENERIC_ERROR = "Channels could not be obtained. Please try again later."


class _FakeTimeout(Exception):
    pass


class _Resp:
    def __init__(self, status_code, payload=None, json_exc=None):
        self.status_code = status_code
        self._payload = payload
        self._json_exc = json_exc

    def json(self):
        if self._json_exc is not None:
            raise self._json_exc
        return self._payload


def _fake_requests(get):
    mod = types.ModuleType("requests")
    mod.Timeout = _FakeTimeout
    mod.get = get
    return mod


def _call(get):
    mod = _fake_requests(get)
    with patch.object(api_main, "DISCORD_TOKEN", "bot-token"), \
         patch.dict(sys.modules, {"requests": mod}):
        return api_main.get_discord_channels_live("g123", {})


class TestDiscordChannelsException(unittest.TestCase):

    def test_timeout_returns_generic_error_and_logs(self):
        def get(url, headers=None, **kw):
            raise _FakeTimeout("SECRET_TIMEOUT host=discord.internal")
        with self.assertLogs(api_main.logger, level="ERROR") as cm:
            result = _call(get)
        self.assertEqual(result, {"error": GENERIC_ERROR})
        self.assertNotIn("SECRET_TIMEOUT", result["error"])
        self.assertNotIn("discord.internal", result["error"])
        self.assertTrue(any("g123" in line for line in cm.output))

    def test_missing_type_returns_generic_error(self):
        def get(url, headers=None, **kw):
            return _Resp(200, [{"id": "1", "name": "genel"}])  # no type
        with self.assertLogs(api_main.logger, level="ERROR"):
            result = _call(get)
        self.assertEqual(result, {"error": GENERIC_ERROR})

    def test_missing_id_returns_generic_error(self):
        def get(url, headers=None, **kw):
            return _Resp(200, [{"type": 0, "name": "genel"}])  # no id
        with self.assertLogs(api_main.logger, level="ERROR"):
            result = _call(get)
        self.assertEqual(result, {"error": GENERIC_ERROR})

    def test_bad_json_returns_generic_error(self):
        def get(url, headers=None, **kw):
            return _Resp(200, json_exc=ValueError("SECRET_BADJSON"))
        with self.assertLogs(api_main.logger, level="ERROR"):
            result = _call(get)
        self.assertEqual(result, {"error": GENERIC_ERROR})
        self.assertNotIn("SECRET_BADJSON", result["error"])

    def test_non_list_payload_returns_generic_error(self):
        def get(url, headers=None, **kw):
            return _Resp(200, {"message": "Unknown Guild"})
        with self.assertLogs(api_main.logger, level="ERROR"):
            result = _call(get)
        self.assertEqual(result, {"error": GENERIC_ERROR})

    def test_token_missing_preserved(self):
        def get(url, headers=None, **kw):
            raise AssertionError("requests.get must not be called when there is no token")
        mod = _fake_requests(get)
        with patch.object(api_main, "DISCORD_TOKEN", None), \
             patch.dict(sys.modules, {"requests": mod}):
            result = api_main.get_discord_channels_live("g123", {})
        self.assertEqual(result, {"error": "DISCORD_TOKEN not found."})

    def test_non_200_preserved(self):
        def get(url, headers=None, **kw):
            return _Resp(403, {"message": "Missing Access"})
        result = _call(get)
        self.assertEqual(result, {"error": "Discord API Error: 403"})

    def test_200_type_parsing_regression(self):
        payload = [
            {"id": "cat1", "name": "Kat1", "type": 4},
            {"id": "vc1", "name": "Ses1", "type": 2, "parent_id": "cat1"},
            {"id": "tc1", "name": "Yazi1", "type": 0, "parent_id": "cat1"},
            {"id": "tc2", "name": "Duyuru", "type": 5, "parent_id": None},
            {"id": "x1", "name": "Diger", "type": 13},
        ]

        def get(url, headers=None, **kw):
            return _Resp(200, payload)

        result = _call(get)
        self.assertEqual(result, {
            "guild_id": "g123",
            "categories": [{"id": "cat1", "name": "Kat1"}],
            "voice_channels": [
                {"id": "vc1", "name": "Ses1", "parent_id": "cat1"}],
            "text_channels": [
                {"channel_id": "tc1", "channel_name": "Yazi1",
                 "parent_id": "cat1"},
                {"channel_id": "tc2", "channel_name": "Duyuru",
                 "parent_id": None},
            ],
            "channels": [
                {"channel_id": "tc1", "channel_name": "Yazi1",
                 "parent_id": "cat1"},
                {"channel_id": "tc2", "channel_name": "Duyuru",
                 "parent_id": None},
            ],
        })


if __name__ == "__main__":
    unittest.main()
