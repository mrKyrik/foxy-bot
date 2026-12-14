"""get_global_stats error logging + fallback tests (t_06ced8d3).

Pins that guilds_in_db / total_users query errors are logged with
logger.error(..., exc_info=True) and that the fallback values (0) / return
schema are preserved. The handler is called directly; the DB connection is
mocked with a fake async-CM.
"""
import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from web.api import main as api_main


class _FakeCursor:
    """Cursor interface consumed by get_global_stats: execute/fetchone."""

    def __init__(self, rows, fail_on=()):
        self._rows = rows
        self._fail_on = set(fail_on)
        self.executed = []
        self._pending = None

    async def execute(self, sql, params=()):
        self.executed.append(sql)
        table = "channel_cache" if "channel_cache" in sql else "user_cache"
        if table in self._fail_on:
            raise RuntimeError(f"boom-{table}")
        self._pending = self._rows[table]

    async def fetchone(self):
        return self._pending


class _FakeConn:
    """async-CM + .conn + .cursor() (main.py:910-914)."""

    def __init__(self, cursor, has_conn=True):
        self._cursor = cursor
        self.conn = object() if has_conn else None

    def cursor(self):
        return self._cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False


async def _conn_factory(conn):
    async def _get_db_connection(*a, **kw):
        return conn
    return _get_db_connection


class GetGlobalStatsErrorLoggingTests(unittest.IsolatedAsyncioTestCase):

    async def _call(self, cursor, has_conn=True):
        conn = _FakeConn(cursor, has_conn=has_conn)
        factory = await _conn_factory(conn)
        with patch.object(api_main, "get_db_connection", factory):
            return await api_main.get_global_stats()

    async def test_guilds_query_failure_logs_error_and_falls_back_to_zero(self):
        cursor = _FakeCursor(
            {"channel_cache": {"c": 7}, "user_cache": {"c": 42}},
            fail_on={"channel_cache"},
        )
        with self.assertLogs(api_main.logger, level="ERROR") as logs:
            result = await self._call(cursor)

        # Fallback pin: guilds 0, the other query still runs and returns the real value
        self.assertEqual(result, {"total_guilds": 0, "total_users": 42})
        self.assertEqual(len(cursor.executed), 2)
        joined = "\n".join(logs.output)
        self.assertIn("Error fetching guilds_in_db", joined)
        self.assertIn("boom-channel_cache", joined)
        self.assertNotIn("Error fetching total_users", joined)

    async def test_total_users_query_failure_logs_error_and_falls_back_to_zero(self):
        cursor = _FakeCursor(
            {"channel_cache": {"c": 7}, "user_cache": {"c": 42}},
            fail_on={"user_cache"},
        )
        with self.assertLogs(api_main.logger, level="ERROR") as logs:
            result = await self._call(cursor)

        self.assertEqual(result, {"total_guilds": 7, "total_users": 0})
        self.assertEqual(len(cursor.executed), 2)
        joined = "\n".join(logs.output)
        self.assertIn("Error fetching total_users", joined)
        self.assertIn("boom-user_cache", joined)
        self.assertNotIn("Error fetching guilds_in_db", joined)

    async def test_both_queries_failure_log_both_and_return_zeros(self):
        cursor = _FakeCursor(
            {"channel_cache": {"c": 7}, "user_cache": {"c": 42}},
            fail_on={"channel_cache", "user_cache"},
        )
        with self.assertLogs(api_main.logger, level="ERROR") as logs:
            result = await self._call(cursor)

        self.assertEqual(result, {"total_guilds": 0, "total_users": 0})
        joined = "\n".join(logs.output)
        self.assertIn("Error fetching guilds_in_db", joined)
        self.assertIn("boom-channel_cache", joined)
        self.assertIn("Error fetching total_users", joined)
        self.assertIn("boom-user_cache", joined)
        # exc_info=True: each record alone carries a traceback
        self.assertTrue(any(rec.exc_info for rec in logs.records))

    async def test_no_connection_returns_zeros_without_error_log(self):
        cursor = _FakeCursor({"channel_cache": {"c": 7}, "user_cache": {"c": 42}})
        with self.assertNoLogs(api_main.logger, level="ERROR"):
            result = await self._call(cursor, has_conn=False)

        self.assertEqual(result, {"total_guilds": 0, "total_users": 0})
        self.assertEqual(cursor.executed, [])

    async def test_success_returns_counts_without_error_log(self):
        cursor = _FakeCursor({"channel_cache": {"c": 3}, "user_cache": {"c": 99}})
        with self.assertNoLogs(api_main.logger, level="ERROR"):
            result = await self._call(cursor)

        self.assertEqual(result, {"total_guilds": 3, "total_users": 99})

    async def test_none_row_yields_zero_without_error_log(self):
        cursor = _FakeCursor({"channel_cache": None, "user_cache": None})
        with self.assertNoLogs(api_main.logger, level="ERROR"):
            result = await self._call(cursor)

        self.assertEqual(result, {"total_guilds": 0, "total_users": 0})


if __name__ == "__main__":
    unittest.main()
