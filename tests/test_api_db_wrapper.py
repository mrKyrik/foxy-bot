"""Mock-based tests for web.api.main DB wrappers (no real Oracle needed).

Covers P1-4 fixes:
- fetch_kumiho_db_data closes the connection on the error path (was: leak).
- AsyncOracleConnection.close() rolls back before pool release.
- AsyncOracleConnection.execute() closes its cursor when execute raises.
- AsyncOracleCursor.close() prunes itself from the owner's _open_cursors.
- Wrapper cleanup failures are printed, not silently swallowed.
- P2-4 execute() contract: FakeCursor captures the SQL/params actually
  sent to Oracle, pinning _translate_query behavior end-to-end through
  AsyncOracleCursor.execute (ON CONFLICT -> MERGE, ? -> :1/:2, literals
  untouched, list params -> tuple).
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
        self.executed = []  # (query, params) pairs actually sent to Oracle

    async def execute(self, query, params=()):
        self.executed.append((query, params))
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


class TestAsyncOracleCursorExecuteContract(unittest.TestCase):
    """P2-4: AsyncOracleCursor.execute translation contract, via FakeCursor SQL capture."""

    def _cursor(self, **kwargs):
        raw = FakeCursor(**kwargs)
        return raw, AsyncOracleCursor(raw)

    def test_docstring_documents_contract(self):
        doc = AsyncOracleCursor.execute.__doc__ or ""
        self.assertIn("SQLite", doc)
        self.assertIn("_translate_query", doc)
        self.assertIn("ON CONFLICT", doc)
        self.assertIn("INSERT", doc)
        self.assertIn("tuple", doc)

    def test_question_placeholders_become_numbered_binds(self):
        raw, cur = self._cursor()
        result = asyncio.run(
            cur.execute("SELECT * FROM t WHERE a = ? AND b = ?", (1, "x"))
        )
        self.assertIs(result, cur, "execute returns self for chaining")
        self.assertEqual(
            raw.executed,
            [("SELECT * FROM t WHERE a = :1 AND b = :2", (1, "x"))],
        )

    def test_list_params_converted_to_tuple(self):
        raw, cur = self._cursor()
        asyncio.run(cur.execute("SELECT * FROM t WHERE a = ?", [7]))
        self.assertEqual(raw.executed, [("SELECT * FROM t WHERE a = :1", (7,))])

    def test_on_conflict_translated_to_merge(self):
        raw, cur = self._cursor()
        asyncio.run(
            cur.execute(
                "INSERT INTO t (a, b) VALUES (?,?) "
                "ON CONFLICT (a) DO UPDATE SET b = excluded.b",
                (1, 2),
            )
        )
        [(sql, params)] = raw.executed
        self.assertEqual(params, (1, 2))
        self.assertTrue(sql.startswith("MERGE INTO t t USING"), sql)
        self.assertIn("ON (t.a = s.a)", sql)
        self.assertIn("WHEN MATCHED THEN UPDATE SET b = s.b", sql)
        self.assertIn("WHEN NOT MATCHED THEN INSERT (a, b) VALUES (s.a, s.b)", sql)
        self.assertIn(":1 as a, :2 as b", sql)
        self.assertNotIn("ON CONFLICT", sql)
        self.assertNotIn("?", sql)

    def test_literal_question_and_level_untouched(self):
        raw, cur = self._cursor()
        asyncio.run(
            cur.execute(
                "SELECT '%?%', level, 'level ?' FROM t WHERE x = ?",
                ("v",),
            )
        )
        [(sql, params)] = raw.executed
        # Bare `level` is quoted, literal '?'/'level' stay put and
        # consume no bind number -> the only real placeholder is :1.
        self.assertEqual(sql, "SELECT '%?%', \"LEVEL\", 'level ?' FROM t WHERE x = :1")
        self.assertEqual(params, ("v",))

    def test_error_propagates_without_query_or_params_in_log(self):
        raw, cur = self._cursor(fail_execute=True)
        secret = "s3cret-param-value"
        with self.assertLogs("web.api.main", level="ERROR") as logs:
            with self.assertRaises(RuntimeError):
                asyncio.run(
                    cur.execute(
                        "SELECT * FROM t WHERE token = ?", (secret,)
                    )
                )
        joined = "\n".join(logs.output)
        self.assertIn("boom execute", joined)
        self.assertNotIn(secret, joined)
        self.assertNotIn("token = ?", joined)

    def test_missing_cursor_raises_runtime_error(self):
        cur = AsyncOracleCursor(None)
        with self.assertRaises(RuntimeError):
            asyncio.run(cur.execute("SELECT ?", (1,)))


if __name__ == "__main__":
    unittest.main()
