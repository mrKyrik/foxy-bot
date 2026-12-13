"""Verifies that the voice ownership checks stay fail-closed when the DB is broken.

When the DB layer raises, the delete/kick endpoint functions must return
unauthorized (the error is now logged). No Discord call must be made at all.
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

    async def fetchone(self):  # pragma: no cover - execute raises once
        raise AssertionError("fetchone must not be called")

    async def commit(self):  # pragma: no cover
        raise AssertionError("commit must not be called")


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
