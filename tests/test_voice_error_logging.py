"""Verifies that the prints in the voice delete/kick handlers are logger.error/exception.

Three error points in web/api/main.py:
- delete_voice_room_force ownership check (~1397) -> returns unauthorized, no Discord call
- delete_voice_room_force DB cleanup (~1420) -> error after the Discord delete succeeds,
  still returns success
- kick_voice_room_user ownership check (~1443) -> returns unauthorized, no Discord call
The return values/response schema are pinned by these tests (they were the same before the change).
"""
import asyncio
import os
import sys
import types
import unittest
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("JWT_SECRET", "test-secret-for-voice-logging")

import web.api.main as api_main  # noqa: E402


class _BrokenCursor:
    async def execute(self, *args, **kwargs):
        raise RuntimeError("simulated broken DB")

    async def fetchone(self):  # pragma: no cover - execute raises once
        raise AssertionError("fetchone must not be called")


class _OwnerCursor:
    async def execute(self, *args, **kwargs):
        pass

    async def fetchone(self):
        return {"owner_id": "user-1"}


class _Conn:
    def __init__(self, cursor):
        self._cursor = cursor

    def cursor(self):
        return self._cursor

    async def commit(self):
        pass

    async def close(self):
        pass


def _fake_requests_delete_ok():
    mod = types.ModuleType("requests")

    def _delete(*args, **kwargs):
        return types.SimpleNamespace(status_code=200, text="")

    mod.delete = staticmethod(_delete)
    return mod


class TestVoiceErrorLogging(unittest.TestCase):
    def _broken_conn_factory(self):
        return AsyncMock(return_value=_Conn(_BrokenCursor()))

    def test_delete_owner_check_error_logged_and_fail_closed(self):
        with patch.object(api_main, "get_db_connection", self._broken_conn_factory()):
            with self.assertLogs(api_main.logger, level="ERROR") as cm:
                result = asyncio.run(
                    api_main.delete_voice_room_force(
                        "chan-1", payload={"user_id": "user-1"}
                    )
                )
        self.assertEqual(result, {"error": "You do not have permission to delete this room."})
        self.assertEqual(len(cm.records), 1)
        self.assertIs(cm.records[0].exc_info[0], RuntimeError)
        joined = "\n".join(cm.output)
        self.assertIn("chan-1", joined)
        self.assertIn("user-1", joined)

    def test_kick_owner_check_error_logged_and_fail_closed(self):
        with patch.object(api_main, "get_db_connection", self._broken_conn_factory()):
            with self.assertLogs(api_main.logger, level="ERROR") as cm:
                result = asyncio.run(
                    api_main.kick_voice_room_user(
                        "chan-1", "user-2", payload={"user_id": "user-1"}
                    )
                )
        self.assertEqual(result, {"error": "You do not have permission to kick users from this room."})
        self.assertEqual(len(cm.records), 1)
        self.assertIs(cm.records[0].exc_info[0], RuntimeError)
        joined = "\n".join(cm.output)
        self.assertIn("chan-1", joined)
        self.assertIn("user-1", joined)

    def test_delete_db_cleanup_error_logged_but_success_returned(self):
        # 1st call: ownership check (owner found); 2nd call: DB cleanup (broken)
        conns = [_Conn(_OwnerCursor()), _Conn(_BrokenCursor())]

        async def fake_get_db_connection(*args, **kwargs):
            return conns.pop(0)

        with patch.object(api_main, "get_db_connection", fake_get_db_connection), \
                patch.object(api_main, "DISCORD_TOKEN", "bot-token"), \
                patch.dict(sys.modules, {"requests": _fake_requests_delete_ok()}):
            with self.assertLogs(api_main.logger, level="ERROR") as cm:
                result = asyncio.run(
                    api_main.delete_voice_room_force(
                        "chan-1", payload={"user_id": "user-1"}
                    )
                )
        self.assertEqual(
            result, {"success": True, "message": "Room deleted successfully."}
        )
        self.assertEqual(len(cm.records), 1)
        self.assertIs(cm.records[0].exc_info[0], RuntimeError)
        joined = "\n".join(cm.output)
        self.assertIn("chan-1", joined)


if __name__ == "__main__":
    unittest.main()
