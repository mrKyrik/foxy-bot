"""Voice silme/kick handlerlarindaki print'lerin logger.error/exception oldugunu dogrular.

web/api/main.py uc hata noktasi:
- delete_voice_room_force sahiplik kontrolu (~1397) -> yetkisiz doner, Discord cagrisi yok
- delete_voice_room_force DB temizleme (~1420) -> Discord silme basarili sonrasi hata,
  yine de success doner
- kick_voice_room_user sahiplik kontrolu (~1443) -> yetkisiz doner, Discord cagrisi yok
Donus degerleri/response semasi bu testlerle sabitlenir (degisiklik oncesi de ayniydi).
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

    async def fetchone(self):  # pragma: no cover - execute once firlatir
        raise AssertionError("fetchone cagrilmamali")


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
        # 1. cagri: sahiplik kontrolu (owner bulunur); 2. cagri: DB temizleme (kirik)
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
