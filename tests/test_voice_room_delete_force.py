"""DELETE /api/voice_rooms/{channel_id} (delete_voice_room_force) happy-path tests.

Covers web/api/main.py:1381-1425 branches not exercised by
tests/test_voice_owner_fail_closed.py (which only covers broken-DB
fail-closed): owner + Discord 200/204 -> DB DELETE + commit, non-owner
(Discord never called), missing DISCORD_TOKEN, and Discord error status
(DB row must survive).

Handler calls get_db_connection() twice on the success path (ownership
SELECT, then DELETE), does a local `import requests` before
requests.delete(...), and reads the module-global DISCORD_TOKEN — so
tests use a sequential fake-conn factory plus patches on
web.api.main.get_db_connection / web.api.main.DISCORD_TOKEN /
requests.delete.
"""
import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("JWT_SECRET", "test-secret-for-delete-force")

from web.api.main import delete_voice_room_force

CHAN = "chan-1"
OWNER = "user-1"
SUCCESS = {"success": True, "message": "Room deleted successfully."}
NOT_OWNER = {"error": "You do not have permission to delete this room."}
SELECT_SQL = "SELECT owner_id FROM private_voice_rooms WHERE channel_id = ?"
DELETE_SQL = "DELETE FROM private_voice_rooms WHERE channel_id = ?"


class _FakeCursor:
    def __init__(self, conn):
        self._conn = conn

    async def execute(self, sql, params=None):
        self._conn.executed.append((sql, params))

    async def fetchone(self):
        return self._conn.row


class _FakeConn:
    """Recording fake conn: sync cursor(), async execute/fetchone/commit/close."""

    def __init__(self, row=None):
        self.row = row
        self.executed = []
        self.commit = AsyncMock()
        self.close = AsyncMock()

    def cursor(self):
        return _FakeCursor(self)

    def sqls(self):
        return [sql for sql, _ in self.executed]


class TestDeleteVoiceRoomForce(unittest.TestCase):
    def _run(self, conns, user_id=OWNER, token="bot-token", discord_status=200):
        """Call handler with sequential fake conns; return (result, mocks...)."""
        get_conn = AsyncMock(side_effect=list(conns))
        with patch("web.api.main.get_db_connection", new=get_conn), \
             patch("web.api.main.DISCORD_TOKEN", token), \
             patch("requests.delete",
                   return_value=SimpleNamespace(status_code=discord_status)) as mock_del:
            result = asyncio.run(
                delete_voice_room_force(CHAN, payload={"user_id": user_id})
            )
        return result, get_conn, mock_del

    def test_owner_discord_200_success_db_delete_and_commit(self):
        conn_check = _FakeConn(row={"owner_id": OWNER})
        conn_delete = _FakeConn()
        result, get_conn, mock_del = self._run([conn_check, conn_delete], discord_status=200)

        self.assertEqual(result, SUCCESS)
        # Ownership SELECT on conn#1, DELETE + commit on conn#2.
        self.assertEqual(get_conn.await_count, 2)
        self.assertEqual(conn_check.executed, [(SELECT_SQL, (CHAN,))])
        self.assertEqual(conn_delete.executed, [(DELETE_SQL, (CHAN,))])
        conn_delete.commit.assert_awaited_once()
        conn_check.close.assert_awaited_once()
        conn_delete.close.assert_awaited_once()
        # Discord channel deleted with bot token.
        mock_del.assert_called_once_with(
            f"https://discord.com/api/v10/channels/{CHAN}",
            headers={"Authorization": "Bot bot-token"},
            timeout=5,
        )

    def test_owner_discord_204_success_db_delete_and_commit(self):
        conn_check = _FakeConn(row={"owner_id": OWNER})
        conn_delete = _FakeConn()
        result, get_conn, mock_del = self._run([conn_check, conn_delete], discord_status=204)

        self.assertEqual(result, SUCCESS)
        self.assertEqual(get_conn.await_count, 2)
        self.assertEqual(conn_delete.executed, [(DELETE_SQL, (CHAN,))])
        conn_delete.commit.assert_awaited_once()
        mock_del.assert_called_once()

    def test_non_owner_discord_never_called_no_delete(self):
        conn_check = _FakeConn(row={"owner_id": "someone-else"})
        result, get_conn, mock_del = self._run([conn_check])

        self.assertEqual(result, NOT_OWNER)
        mock_del.assert_not_called()
        self.assertEqual(get_conn.await_count, 1)
        self.assertEqual(conn_check.sqls(), [SELECT_SQL])
        conn_check.commit.assert_not_awaited()

    def test_missing_discord_token_no_discord_call_no_delete(self):
        conn_check = _FakeConn(row={"owner_id": OWNER})
        result, get_conn, mock_del = self._run([conn_check], token=None)

        self.assertEqual(result, {"error": "DISCORD_TOKEN not found."})
        mock_del.assert_not_called()
        self.assertEqual(get_conn.await_count, 1)
        conn_check.commit.assert_not_awaited()

    def test_discord_404_no_db_delete(self):
        conn_check = _FakeConn(row={"owner_id": OWNER})
        result, get_conn, mock_del = self._run([conn_check], discord_status=404)

        self.assertEqual(result, {"error": "Discord API Error: 404"})
        mock_del.assert_called_once()
        # DB delete connection never opened; row and commit untouched.
        self.assertEqual(get_conn.await_count, 1)
        self.assertEqual(conn_check.sqls(), [SELECT_SQL])
        conn_check.commit.assert_not_awaited()

    def test_no_user_id_unauthorized_no_db_no_discord(self):
        get_conn = AsyncMock(side_effect=AssertionError("DB açılmamalı"))
        with patch("web.api.main.get_db_connection", new=get_conn), \
             patch("web.api.main.DISCORD_TOKEN", "bot-token"), \
             patch("requests.delete") as mock_del:
            result = asyncio.run(
                delete_voice_room_force(CHAN, payload={})
            )

        self.assertEqual(result, {"error": "Unauthorized request."})
        get_conn.assert_not_awaited()
        mock_del.assert_not_called()


if __name__ == "__main__":
    unittest.main()
