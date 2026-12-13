"""Bozuk DB durumunda voice sahiplik kontrollerinin fail-closed kaldigini dogrular.

DB katmani hata firlattiginda delete/kick endpoint fonksiyonlari yetkisiz
donmeli (hata artik loglanir). Discord cagrisi hic yapilmamalidir.
"""
import asyncio
import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("JWT_SECRET", "test-secret-for-fail-closed")

from web.api.main import delete_voice_room_force, kick_voice_room_user


class _BrokenCursor:
    async def execute(self, *args, **kwargs):
        raise RuntimeError("simulated broken DB")

    async def fetchone(self):  # pragma: no cover - execute once firlatir
        raise AssertionError("fetchone cagrilmamali")

    async def commit(self):  # pragma: no cover
        raise AssertionError("commit cagrilmamali")


class _BrokenConn:
    def cursor(self):
        return _BrokenCursor()

    async def close(self):
        pass


class TestVoiceOwnerFailClosed(unittest.TestCase):
    def _run_broken_db(self, coro_factory):
        conn = _BrokenConn()
        with patch("web.api.main.get_db_connection", new=AsyncMock(return_value=conn)):
            return asyncio.run(coro_factory())

    def test_delete_broken_db_unauthorized(self):
        result = self._run_broken_db(
            lambda: delete_voice_room_force("chan-1", payload={"user_id": "user-1"})
        )
        self.assertEqual(result, {"error": "You do not have permission to delete this room."})

    def test_kick_broken_db_unauthorized(self):
        result = self._run_broken_db(
            lambda: kick_voice_room_user("chan-1", "user-2", payload={"user_id": "user-1"})
        )
        self.assertEqual(result, {"error": "You do not have permission to kick users from this room."})


if __name__ == "__main__":
    unittest.main()
