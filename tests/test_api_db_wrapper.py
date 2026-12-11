"""Mock-based tests for web.api.main DB wrappers (no real Oracle needed).

Covers P1-4 fixes:
- fetch_kumiho_db_data closes the connection on the error path (was: leak).
- AsyncOracleConnection.close() rolls back before pool release.
- AsyncOracleConnection.execute() closes its cursor when execute raises.
- AsyncOracleCursor.close() prunes itself from the owner's _open_cursors.
- Wrapper cleanup failures are printed, not silently swallowed.
"""
import asyncio
import os
import sys
import unittest

os.environ.setdefault("JWT_SECRET", "test-smoke-secret")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import web.api.main as main_module
from web.api.main import AsyncOracleConnection, AsyncOracleCursor


class FakeCursor:
    def __init__(self, fail_execute=False, fail_close=False):
        self.fail_execute = fail_execute
        self.fail_close = fail_close
        self.closed = False
        self.description = None

    async def execute(self, query, params=()):
        if self.fail_execute:
            raise RuntimeError("boom execute")

    async def fetchone(self):
        return None

    async def fetchall(self):
        return []

    async def close(self):
        self.closed = True
        if self.fail_close:
            raise RuntimeError("boom close")


class FakeConn:
    def __init__(self, cursor=None):
        self._cursor = cursor or FakeCursor()
        self.rolled_back = False
        self.committed = False

    def cursor(self):
        return self._cursor

    async def commit(self):
        self.committed = True

    async def rollback(self):
        self.rolled_back = True


class FakePool:
    def __init__(self, events):
        self.events = events
        self.released = []

    async def release(self, conn):
        self.events.append("release")
        self.released.append(conn)


class TestDBWrapperCleanup(unittest.TestCase):
    def test_fetch_kumiho_db_data_closes_conn_on_error(self):
        """Regression: execute failure must not leak pooled conn/cursor."""
        raw_cursor = FakeCursor(fail_execute=True)
        raw_conn = FakeConn(raw_cursor)
        events = []
        pool = FakePool(events)

        async def fake_get_db_connection(db_path=None):
            return AsyncOracleConnection(raw_conn, pool)

        orig = main_module.get_db_connection
        main_module.get_db_connection = fake_get_db_connection
        try:
            guilds, roles = asyncio.run(main_module.fetch_kumiho_db_data())
        finally:
            main_module.get_db_connection = orig

        self.assertEqual(guilds, set())
        self.assertEqual(roles, {})
        self.assertTrue(raw_cursor.closed, "cursor must be closed on error path")
        self.assertIs(raw_conn.rolled_back, True)
        self.assertEqual(pool.released, [raw_conn], "conn must return to pool")

    def test_connection_close_rolls_back_before_release(self):
        raw_conn = FakeConn()
        events = []
        pool = FakePool(events)
        order = []
        orig_rollback = raw_conn.rollback

        async def rollback_spy():
            order.append("rollback")
            await orig_rollback()

        raw_conn.rollback = rollback_spy
        orig_release = pool.release

        async def release_spy(conn):
            order.append("release")
            await orig_release(conn)

        pool.release = release_spy

        conn = AsyncOracleConnection(raw_conn, pool)
        asyncio.run(conn.close())

        self.assertEqual(order, ["rollback", "release"])
        self.assertIsNone(conn.conn, "conn ref cleared after close (existing contract)")

    def test_connection_execute_closes_cursor_on_error(self):
        raw_cursor = FakeCursor(fail_execute=True)
        raw_conn = FakeConn(raw_cursor)
        conn = AsyncOracleConnection(raw_conn, FakePool([]))

        with self.assertRaises(RuntimeError):
            asyncio.run(conn.execute("SELECT 1"))

        self.assertTrue(raw_cursor.closed)
        self.assertEqual(conn._open_cursors, [], "failed cursor pruned from owner")

    def test_cursor_close_prunes_owner_list_and_is_idempotent(self):
        raw_conn = FakeConn()
        conn = AsyncOracleConnection(raw_conn, FakePool([]))
        cur = conn.cursor()
        self.assertIsNotNone(cur)
        assert cur is not None
        self.assertEqual(len(conn._open_cursors), 1)

        async def _run():
            await cur.close()
            await cur.close()  # double close must not raise

        asyncio.run(_run())
        self.assertEqual(conn._open_cursors, [])
        self.assertIsNone(cur.cursor)

    def test_cursor_close_failure_is_logged_not_swallowed(self):
        raw_cursor = FakeCursor(fail_close=True)
        cur = AsyncOracleCursor(raw_cursor)
        out = []

        class _Cap:
            def write(self, s):
                out.append(s)

            def flush(self):
                pass

        old = sys.stdout
        sys.stdout = _Cap()
        try:
            asyncio.run(cur.close())  # must not raise
        finally:
            sys.stdout = old

        self.assertIn("cursor close error", "".join(out))
        self.assertIsNone(cur.cursor, "cursor ref cleared even when close fails")


if __name__ == "__main__":
    unittest.main()
