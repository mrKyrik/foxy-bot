"""core/database sessiz except:pass bloklari artik log.warning yayinlamali.

Uc blok da davranisi aynen korumali: hicbir sey raise etmez, details
degismez, asil insert denemesi surer.
"""
import json
import unittest
from unittest.mock import AsyncMock, patch

import core.database as dbmod
from core.database import Database


class TestDbSilentExceptWarning(unittest.IsolatedAsyncioTestCase):
    async def _run_insert_ignore_failure(self):
        db = Database()
        # Ayar satiri yok -> INSERT OR IGNORE dalina girilir; ilk execute raise eder,
        # ikinci execute (asıl db_event_logs insert'i) basarili olur.
        db.fetchone = AsyncMock(return_value=None)
        db.execute = AsyncMock(side_effect=[RuntimeError("ignore-boom"), None])
        with patch.object(dbmod, "log") as mock_log:
            await db.log_db_event(
                111, "evt", "evt_on", 222, {"msg": "x"}, channel_id=None
            )
        return db, mock_log

    async def test_insert_or_ignore_failure_warns_and_continues(self):
        db, mock_log = await self._run_insert_ignore_failure()
        mock_log.warning.assert_called_once()
        args = mock_log.warning.call_args.args
        self.assertIn("db_log_settings INSERT OR IGNORE", args[0])
        self.assertIsInstance(args[1], RuntimeError)
        # Raise yok: asıl insert denemesi de yapıldı (2 execute cagrisi).
        self.assertEqual(db.execute.await_count, 2)
        main_sql = db.execute.await_args_list[1].args[0]
        self.assertIn("INSERT INTO db_event_logs", main_sql)
        details_str = db.execute.await_args_list[1].args[4]
        self.assertEqual(json.loads(details_str), {"msg": "x"})

    async def test_single_snapshot_failure_warns_and_keeps_details(self):
        db = Database()
        db.fetchone = AsyncMock(side_effect=RuntimeError("snapshot-boom"))
        db.execute = AsyncMock(return_value=None)
        details = {"msg": "x"}
        with patch.object(dbmod, "log") as mock_log:
            await db.log_db_event(
                111, "evt", None, 222, details, channel_id=333
            )
        mock_log.warning.assert_called_once()
        args = mock_log.warning.call_args.args
        self.assertIn("log_db_event channel-name snapshot", args[0])
        self.assertIsInstance(args[1], RuntimeError)
        # Insert denemesi surdu, details degismedi (kanal adi gomme yok).
        db.execute.assert_awaited_once()
        details_str = db.execute.await_args_list[0].args[4]
        self.assertEqual(json.loads(details_str), {"msg": "x"})
        self.assertEqual(details, {"msg": "x"})

    async def test_bulk_snapshot_failure_warns_and_still_inserts(self):
        db = Database()
        db.fetchone = AsyncMock(side_effect=RuntimeError("bulk-boom"))
        db.executemany = AsyncMock(return_value=None)
        events = [
            (111, "evt1", 222, {"a": 1}, 333),
            (111, "evt2", 444, {"b": 2}, 555),
        ]
        with patch.object(dbmod, "log") as mock_log:
            await db.log_db_events_bulk(events)
        # Her event icin ayri warning; bulk insert yine de denendi.
        self.assertEqual(mock_log.warning.call_count, 2)
        for call in mock_log.warning.call_args_list:
            self.assertIn("log_db_events_bulk channel-name snapshot", call.args[0])
            self.assertIsInstance(call.args[1], RuntimeError)
        db.executemany.assert_awaited_once()
        insert_data = db.executemany.await_args.args[1]
        self.assertEqual(len(insert_data), 2)
        self.assertEqual(json.loads(insert_data[0][3]), {"a": 1})
        self.assertEqual(json.loads(insert_data[1][3]), {"b": 2})


if __name__ == "__main__":
    unittest.main()
