"""Pin test for the private_voice empty-room cleanup 'channel123' failure.

Live incident: the cleanup loop runs every 5 minutes and dies on a poison
DB row whose id is the literal string 'channel123':

    Commands.private_voice Error during empty-room cleanup:
    invalid literal for int() with base 10: 'channel123'

Because the bare ``int(...)`` sat inside one outer try, that single row
aborted the entire sweep (later rooms unchecked, hub/orphan section never
reached) and the row was never removed, so the error repeated forever.

Expected behavior after the fix:
- a malformed (non-snowflake) room row is purged and the sweep continues;
- a malformed hub row is purged and later hubs are still scanned;
- valid empty rooms / orphan channels are still deleted;
- no "Error during empty-room cleanup" is logged.
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.private_voice as pv  # noqa: E402


class FakeDB:
    """Preset room/hub rows plus recorded execute calls."""

    def __init__(self, rooms, hubs):
        self._rooms = rooms
        self._hubs = hubs
        self.executed = []

    async def fetchall(self, sql, *args):
        if "private_voice_hubs" in sql:
            return list(self._hubs)
        if "private_voice_rooms" in sql:
            return list(self._rooms)
        return []

    async def execute(self, sql, *args):
        self.executed.append((sql, args))


def _channel(cid, members=()):
    return SimpleNamespace(
        id=cid,
        name=f"ch{cid}",
        members=list(members),
        guild=SimpleNamespace(id=1),
        delete=AsyncMock(),
    )


def _cog(db, channels):
    bot = SimpleNamespace(db=db, get_channel=lambda cid: channels.get(cid))
    cog = pv.PrivateVoice.__new__(pv.PrivateVoice)
    cog.bot = bot
    return cog


class TestParseSnowflake(unittest.TestCase):
    def test_valid_forms(self):
        parse = pv._parse_snowflake
        self.assertEqual(parse("123"), 123)
        self.assertEqual(parse(123), 123)
        self.assertEqual(parse(" 456 "), 456)

    def test_malformed_forms_return_none(self):
        parse = pv._parse_snowflake
        for bad in ("channel123", "cat1", "", None, 12.5, "12a3", "-5"):
            self.assertIsNone(parse(bad), bad)

    def test_digits_are_never_extracted_from_a_prefixed_string(self):
        # 'channel123' must not silently become channel 123.
        self.assertIsNone(pv._parse_snowflake("channel123"))


class TestCleanupMalformedRows(unittest.IsolatedAsyncioTestCase):
    async def test_poison_room_and_hub_rows_do_not_abort_the_sweep(self):
        empty_room = _channel(111)
        occupied_room = _channel(222, members=[object()])
        orphan = _channel(902)
        hub_channel = _channel(901)
        category = SimpleNamespace(
            id=900, voice_channels=[hub_channel, orphan],
            guild=SimpleNamespace(id=1),
        )
        channels = {111: empty_room, 222: occupied_room, 900: category}

        db = FakeDB(
            rooms=[("channel123",), ("111",), ("222",)],
            hubs=[("channel123", "hubX", "g-poison"), ("900", "901", "g2")],
        )
        cog = _cog(db, channels)

        with self.assertLogs(pv.log, level="WARNING") as logs:
            await pv.PrivateVoice.cleanup_empty_rooms.coro(cog)

        joined = "\n".join(logs.output)
        self.assertNotIn("Error during empty-room cleanup", joined)

        # Poison rows purged (dead state that can never resolve to Discord).
        deletes = [(sql, str(args)) for sql, args in db.executed
                   if sql.startswith("DELETE")]
        self.assertTrue(
            any("private_voice_rooms" in sql and "channel123" in flat
                for sql, flat in deletes),
            deletes,
        )
        self.assertTrue(
            any("private_voice_hubs" in sql and "g-poison" in flat
                for sql, flat in deletes),
            deletes,
        )

        # The sweep continued past both poison rows.
        empty_room.delete.assert_awaited_once()
        orphan.delete.assert_awaited_once()
        occupied_room.delete.assert_not_awaited()
        hub_channel.delete.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
