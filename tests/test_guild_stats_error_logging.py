"""get_guild_stats error logging + fallback tests (t_d14ebe4e).

Pins that, with no Oracle connection, logger.warning fires, and on a query error
logger.error(..., exc_info=True) fires; the handler keeps swallowing the error and
returning 200/zeros (with partial totals), and the return schema is unchanged.
The handler is called directly; the DB connection is mocked with a fake async interface.
"""
import json
import logging
import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from web.api import main as api_main


class _FakeCursor:
    """Cursor interface consumed by get_guild_stats: execute/fetchone/fetchall."""

    def __init__(self, counts=None, rows=(), fail_on=None):
        self._counts = counts or {}
        self._rows = list(rows)
        self._fail_on = fail_on  # callable(sql)->bool
        self.executed = []
        self._pending = None

    async def execute(self, sql, params=()):
        self.executed.append(sql)
        if self._fail_on and self._fail_on(sql):
            raise RuntimeError("boom-stats")
        if "UNION ALL" in sql:
            self._pending = None
        elif "db_event_logs" in sql:
            self._pending = {"c": self._counts.get("event_logs", 0)}
        elif "admin_events" in sql:
            self._pending = {"c": self._counts.get("admin_events", 0)}
        elif "warns" in sql:
            self._pending = {"c": self._counts.get("warns", 0)}
        else:
            self._pending = None

    async def fetchone(self):
        return self._pending

    async def fetchall(self):
        return list(self._rows)


class _FakeConn:
    """.conn + .cursor() + async close() (main.py:946-1035)."""

    def __init__(self, cursor, has_conn=True):
        self._cursor = cursor
        self.conn = object() if has_conn else None
        self.closed = False

    def cursor(self):
        return self._cursor

    async def close(self):
        self.closed = True


async def _factory_for(conn):
    async def _get_db_connection(*a, **kw):
        return conn
    return _get_db_connection


GUILD_ID = "999888777666555444"
PAYLOAD = {"guild_permission": "admin"}
ZERO_RESULT = {
    "total_logs": 0,
    "total_warns": 0,
    "total_admin_actions": 0,
    "recent_logs": [],
    "top_channels": [],
    "guild_permission": "admin",
}


class GetGuildStatsErrorLoggingTests(unittest.IsolatedAsyncioTestCase):

    async def _call(self, conn):
        factory = await _factory_for(conn)
        with patch.object(api_main, "get_db_connection", factory):
            return await api_main.get_guild_stats(GUILD_ID, payload=dict(PAYLOAD))

    async def test_no_connection_logs_warning_and_returns_zeros(self):
        cursor = _FakeCursor(counts={"event_logs": 5})
        conn = _FakeConn(cursor, has_conn=False)
        with self.assertLogs(api_main.logger, level="WARNING") as logs:
            result = await self._call(conn)

        self.assertEqual(result, ZERO_RESULT)
        self.assertEqual(cursor.executed, [])
        self.assertEqual(len(logs.records), 1)
        self.assertEqual(logs.records[0].levelno, logging.WARNING)
        self.assertIn("stats: no Oracle connection", logs.output[0])

    async def test_none_connection_logs_warning_and_returns_zeros(self):
        with self.assertLogs(api_main.logger, level="WARNING") as logs:
            result = await self._call(None)

        self.assertEqual(result, ZERO_RESULT)
        self.assertEqual(len(logs.records), 1)
        self.assertEqual(logs.records[0].levelno, logging.WARNING)
        self.assertIn("stats: no Oracle connection", logs.output[0])

    async def test_first_query_failure_logs_error_exc_info_and_returns_zeros(self):
        cursor = _FakeCursor(fail_on=lambda sql: "db_event_logs" in sql and "UNION" not in sql)
        conn = _FakeConn(cursor)
        with self.assertLogs(api_main.logger, level="ERROR") as logs:
            result = await self._call(conn)

        self.assertEqual(result, ZERO_RESULT)
        self.assertTrue(conn.closed)
        joined = "\n".join(logs.output)
        self.assertIn("Error in get_guild_stats", joined)
        self.assertIn("boom-stats", joined)
        self.assertTrue(any(rec.exc_info for rec in logs.records))

    async def test_mid_query_failure_keeps_partial_totals(self):
        # if the warns query blows up, the previous totals are kept and the error is logged
        cursor = _FakeCursor(
            counts={"event_logs": 3, "admin_events": 4, "warns": 9},
            fail_on=lambda sql: "FROM warns" in sql,
        )
        conn = _FakeConn(cursor)
        with self.assertLogs(api_main.logger, level="ERROR") as logs:
            result = await self._call(conn)

        self.assertEqual(result, {
            "total_logs": 7,
            "total_warns": 0,
            "total_admin_actions": 4,
            "recent_logs": [],
            "top_channels": [],
            "guild_permission": "admin",
        })
        self.assertTrue(conn.closed)
        self.assertIn("Error in get_guild_stats", "\n".join(logs.output))
        self.assertTrue(any(rec.exc_info for rec in logs.records))

    async def test_success_returns_counts_and_recent_logs_without_error_log(self):
        row = {
            "id": 1,
            "event_type": "message_delete",
            "raw_ts": "2026-01-01",
            "details": json.dumps({"username": "alice", "avatar_url": "http://x/a.png", "text": "selam"}),
            "username": None,
            "avatar_url": None,
        }
        cursor = _FakeCursor(
            counts={"event_logs": 3, "admin_events": 4, "warns": 2},
            rows=[row],
        )
        conn = _FakeConn(cursor)
        with self.assertNoLogs(api_main.logger, level="WARNING"):
            result = await self._call(conn)

        self.assertEqual(result["total_logs"], 7)
        self.assertEqual(result["total_admin_actions"], 4)
        self.assertEqual(result["total_warns"], 2)
        self.assertEqual(result["guild_permission"], "admin")
        self.assertTrue(conn.closed)
        self.assertEqual(len(result["recent_logs"]), 1)
        recent = result["recent_logs"][0]
        self.assertNotIn("raw_ts", recent)
        self.assertEqual(recent["username"], "alice")
        self.assertEqual(recent["avatar_url"], "http://x/a.png")
        self.assertEqual(recent["details_text"], "selam")


if __name__ == "__main__":
    unittest.main()
