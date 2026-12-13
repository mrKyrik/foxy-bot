"""Voice GET endpoint happy-path tests (web/api/main.py).

Scope (characterization without touching the product):
- GET /api/voice_rooms/{channel_id} (get_voice_room_live): live_data is parsed
  from JSON and returned; if there is no row / live_data is empty, a not-found message.
- GET /api/voice_settings/{user_id} (get_user_voice_settings): the row is converted
  to a dict, is_locked/is_hidden are cast to bool; if there is no row, not-found.

Pattern: tests/test_webapi_error_leak.py (_FakeRaiseDb / AsyncMock cursor).
The mismatch (unauthorized user_id) tests are in a separate file.
"""
import json
import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from web.api import main as api_main


class _FakeCursor:
    def __init__(self, row):
        self._row = row
        self.executed = []

    async def execute(self, sql, params=()):
        self.executed.append((sql, params))

    async def fetchone(self):
        return self._row


class _FakeDb:
    def __init__(self, row):
        self.cur = _FakeCursor(row)
        self.closed = False

    def cursor(self):
        return self.cur

    async def commit(self):
        pass

    async def close(self):
        self.closed = True


def _fake_conn(db):
    async def _conn(*a, **kw):
        return db
    return _conn


class TestGetVoiceRoomLiveHappy(unittest.IsolatedAsyncioTestCase):
    async def test_happy_live_data_json_parsed_and_returned(self):
        live = {"channel_id": "c123", "owner_id": "u1",
                "members": [{"id": "u2", "muted": False}], "locked": True}
        db = _FakeDb({"live_data": json.dumps(live)})
        with patch.object(api_main, "get_db_connection", _fake_conn(db)):
            result = await api_main.get_voice_room_live(
                "c123", _={"user_id": "u1"})
        self.assertEqual(result, live)
        self.assertEqual(len(db.cur.executed), 1)
        sql, params = db.cur.executed[0]
        self.assertIn("SELECT live_data FROM private_voice_rooms", sql)
        self.assertEqual(params, ("c123",))
        self.assertTrue(db.closed)

    async def test_no_row_returns_not_found(self):
        db = _FakeDb(None)
        with patch.object(api_main, "get_db_connection", _fake_conn(db)):
            result = await api_main.get_voice_room_live(
                "yok123", _={"user_id": "u1"})
        self.assertEqual(result, {"error": "The room is not active or has been deleted."})
        self.assertTrue(db.closed)

    async def test_row_with_empty_live_data_returns_not_found(self):
        for empty in (None, ""):
            db = _FakeDb({"live_data": empty})
            with patch.object(api_main, "get_db_connection", _fake_conn(db)):
                result = await api_main.get_voice_room_live(
                    "c123", _={"user_id": "u1"})
            self.assertEqual(
                result, {"error": "The room is not active or has been deleted."},
                f"not-found expected for live_data={empty!r}")


class TestGetUserVoiceSettingsHappy(unittest.IsolatedAsyncioTestCase):
    async def test_happy_row_dict_with_bool_cast(self):
        db = _FakeDb({
            "room_name": "Emir'in Odası",
            "user_limit": 5,
            "bitrate": 64000,
            "is_locked": 1,
            "is_hidden": 0,
        })
        with patch.object(api_main, "get_db_connection", _fake_conn(db)):
            result = await api_main.get_user_voice_settings(
                "u1", payload={"user_id": "u1"})
        self.assertEqual(result, {
            "room_name": "Emir'in Odası",
            "user_limit": 5,
            "bitrate": 64000,
            "is_locked": True,
            "is_hidden": False,
        })
        # bool cast: 1/0 must be exactly True/False (not int 1/0)
        self.assertIs(result["is_locked"], True)
        self.assertIs(result["is_hidden"], False)
        self.assertEqual(len(db.cur.executed), 1)
        sql, params = db.cur.executed[0]
        self.assertIn("FROM private_voice_settings", sql)
        self.assertEqual(params, ("u1",))
        self.assertTrue(db.closed)

    async def test_happy_row_bool_cast_reversed(self):
        db = _FakeDb({
            "room_name": None,
            "user_limit": 0,
            "bitrate": 8000,
            "is_locked": 0,
            "is_hidden": 1,
        })
        with patch.object(api_main, "get_db_connection", _fake_conn(db)):
            result = await api_main.get_user_voice_settings(
                "u2", payload={"user_id": "u2"})
        self.assertIs(result["is_locked"], False)
        self.assertIs(result["is_hidden"], True)
        self.assertIsNone(result["room_name"])
        self.assertEqual(result["user_limit"], 0)
        self.assertEqual(result["bitrate"], 8000)

    async def test_no_row_returns_not_found(self):
        db = _FakeDb(None)
        with patch.object(api_main, "get_db_connection", _fake_conn(db)):
            result = await api_main.get_user_voice_settings(
                "u1", payload={"user_id": "u1"})
        self.assertEqual(result, {"error": "Settings not found."})
        self.assertTrue(db.closed)


if __name__ == "__main__":
    unittest.main()
