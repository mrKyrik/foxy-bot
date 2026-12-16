"""Lifespan behaviour pins: web/api/main.py:42-72 (app wiring :75).

Pinned behaviour (production code unchanged, as it currently is):
- ``FastAPI(..., lifespan=lifespan)`` wiring (main.py:72):
  ``app.router.lifespan_context`` is the ``lifespan`` function itself or,
  as in newer Starlette, the ``merged_lifespan`` wrapper containing it
  (FINAL-4 CI fix: since fastapi>=0.100 is not pinned, CI installs 0.168 /
  starlette 1.10 and gives the wrapped form instead of identity; both are
  evidence of the same wiring).
- happy path order: ``shared_db.init()`` (no args, exactly once) ->
  ``get_db_connection()`` -> single ``ALTER TABLE channel_cache
  ADD (deleted_at TIMESTAMP)`` attempt via cursor -> ``_conn.close()`` -> ``yield``
  to the body (value ``None``) -> on exit ``shared_db.close()`` (exactly once).
- ALTER error is swallowed (main.py:57-58): the connection is still closed via
  ``finally``, the body still yields, the error does not propagate up.
- ``get_db_connection()`` error / falsy return is swallowed/skipped
  (main.py:53, 61-62): ALTER is not attempted, body and shutdown still run.
- If ``_conn.cursor()`` returns ``None``, the ``_c.execute`` AttributeError is
  also swallowed in the same inner block; ``finally`` still closes the connection.
- ``shared_db.init()`` error is swallowed (main.py:63-64) BUT because it is in the
  same try block, the ALTER branch is never entered; the body still yields and
  the ``finally`` shutdown ``shared_db.close()`` is still called (main.py:65-72).
- ``shared_db.close()`` error is swallowed (main.py:71-72): exit finishes cleanly.
- If the body raises an exception, ``finally`` still calls ``close()`` and
  the body exception propagates up (even if close fails,
  the body exception is preserved).

Pattern: tests/test_panel_auth_api.py header (dbtools -> web.api.main import
order) + tests/test_webapi_error_leak.py ``patch.object`` pattern. Here
``shared_db`` and ``get_db_connection`` module globals are patched; the lifespan
body looks up globals at call time (main.py:45-46), so this is sufficient.
Live DB is not touched; TestClient is not used (the async context
manager is called directly, so ordering is proven with an event list).
"""

import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402,F401  (sets the test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402
from web.api.main import app  # noqa: E402

ALTER_SQL = "ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)"
ALTER_SQL_2 = "ALTER TABLE channel_cache ADD (channel_type NUMBER(2))"


class _FakeCursor:
    """The only method used by lifespan: async execute(query)."""

    def __init__(self, events, error=None):
        self.events = events
        self.error = error
        self.queries = []

    async def execute(self, query, params=()):
        self.events.append("cursor.execute")
        self.queries.append(query)
        if self.error is not None:
            raise self.error


class _FakeConn:
    """cursor() is synchronous, close() is async (AsyncOracleConnection contract)."""

    def __init__(self, events, cursor=None, close_error=None):
        self.events = events
        self._cursor = cursor
        self.close_error = close_error
        self.close_calls = 0

    def cursor(self):
        self.events.append("conn.cursor")
        return self._cursor

    async def close(self):
        self.events.append("conn.close")
        self.close_calls += 1
        if self.close_error is not None:
            raise self.close_error


class _FakeSharedDb:
    """Fake standing in for shared_db.init/close, recording calls in the event list."""

    def __init__(self, events, init_error=None, close_error=None):
        self.events = events
        self.init_error = init_error
        self.close_error = close_error
        self.init_calls = []   # args tuple for each call
        self.close_calls = 0

    async def init(self, *args, **kwargs):
        self.events.append("shared.init")
        self.init_calls.append((args, kwargs))
        if self.init_error is not None:
            raise self.init_error

    async def close(self):
        self.events.append("shared.close")
        self.close_calls += 1
        if self.close_error is not None:
            raise self.close_error


def _get_db_connection_factory(events, conn=None, error=None):
    """Async factory that stands in for api_main.get_db_connection."""

    async def _fake_get_db_connection():
        events.append("get_db_connection")
        if error is not None:
            raise error
        return conn

    return _fake_get_db_connection


class TestLifespanPins(unittest.IsolatedAsyncioTestCase):
    def _patched(self, events, *, shared=None, conn=None, get_error=None):
        """Sets up the (shared_fake, patch_cm, patch_cm) triple; used inside a with block."""
        if shared is None:
            shared = _FakeSharedDb(events)
        cm_shared = patch.object(api_main, "shared_db", shared)
        cm_conn = patch.object(
            api_main, "get_db_connection",
            _get_db_connection_factory(events, conn=conn, error=get_error),
        )
        return shared, cm_shared, cm_conn

    async def test_app_wired_with_lifespan(self):
        # main.py:72 FastAPI(..., lifespan=lifespan) wiring is pinned.
        # In old Starlette lifespan_context is lifespan itself; newer
        # Starlette (1.x, fastapi 0.168) wraps it with merged_lifespan and
        # the original function lives in a closure cell. Both are valid.
        ctx = app.router.lifespan_context
        if ctx is not api_main.lifespan:
            # fastapi 0.168: _merge_lifespan_context closes over the real lifespan
            # as original_context; @asynccontextmanager also
            # keeps merged_lifespan behind __wrapped__. Walk the chain.
            found = []
            seen = set()
            queue = [ctx]
            while queue:
                fn = queue.pop()
                if id(fn) in seen:
                    continue
                seen.add(id(fn))
                for cell in (getattr(fn, "__closure__", None) or ()):
                    try:
                        val = cell.cell_contents
                    except ValueError:
                        continue
                    found.append(val)
                    if callable(val):
                        queue.append(val)
                wrapped = getattr(fn, "__wrapped__", None)
                if callable(wrapped):
                    queue.append(wrapped)
            self.assertIn(api_main.lifespan, found)

    async def test_happy_path_order_alter_yield_and_close(self):
        events = []
        cursor = _FakeCursor(events)
        conn = _FakeConn(events, cursor=cursor)
        shared, cm_shared, cm_conn = self._patched(events, conn=conn)

        with cm_shared, cm_conn:
            async with api_main.lifespan(app) as state:
                events.append("body")
                self.assertIsNone(state)  # bare yield (main.py:66)

        # init with no args exactly once; ALTER single attempt, verbatim SQL;
        # _conn.close() BEFORE the body (finally, main.py:59-60),
        # shared.close() AFTER the body (main.py:67-69).
        self.assertEqual(shared.init_calls, [((), {})])
        self.assertEqual(cursor.queries, [ALTER_SQL, ALTER_SQL_2])
        self.assertEqual(conn.close_calls, 1)
        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(
            events,
            ["shared.init", "get_db_connection", "conn.cursor",
             "cursor.execute", "cursor.execute", "conn.close", "body", "shared.close"],
        )

    async def test_alter_failure_swallowed_conn_closed_still_yields(self):
        events = []
        cursor = _FakeCursor(events, error=RuntimeError("ORA-01430: column being added already exists"))
        conn = _FakeConn(events, cursor=cursor)
        shared, cm_shared, cm_conn = self._patched(events, conn=conn)

        # ALTER error (column already exists etc.) does not propagate up (main.py:57-58).
        with cm_shared, cm_conn:
            async with api_main.lifespan(app):
                events.append("body")

        self.assertEqual(cursor.queries, [ALTER_SQL, ALTER_SQL_2])  # attempted
        self.assertEqual(conn.close_calls, 1)          # finally still closed it
        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(
            events,
            ["shared.init", "get_db_connection", "conn.cursor",
             "cursor.execute", "cursor.execute", "conn.close", "body", "shared.close"],
        )

    async def test_cursor_none_failure_swallowed_conn_closed(self):
        # Equivalent of a real broken connection: AsyncOracleConnection(None, None)
        # is truthy but cursor() returns None -> _c.execute AttributeError.
        events = []
        conn = _FakeConn(events, cursor=None)
        shared, cm_shared, cm_conn = self._patched(events, conn=conn)

        with cm_shared, cm_conn:
            async with api_main.lifespan(app):
                events.append("body")

        self.assertEqual(conn.close_calls, 1)
        self.assertEqual(shared.close_calls, 1)
        self.assertIn("body", events)

    async def test_get_db_connection_failure_swallowed(self):
        events = []
        shared, cm_shared, cm_conn = self._patched(
            events, get_error=RuntimeError("havuz yok"))

        with cm_shared, cm_conn:
            async with api_main.lifespan(app):
                events.append("body")

        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(
            events, ["shared.init", "get_db_connection", "body", "shared.close"])

    async def test_get_db_connection_falsy_skips_alter(self):
        # main.py:53 ``if _conn:`` branch: on a falsy return ALTER is not attempted.
        events = []
        shared, cm_shared, cm_conn = self._patched(events, conn=None)

        with cm_shared, cm_conn:
            async with api_main.lifespan(app):
                events.append("body")

        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(
            events, ["shared.init", "get_db_connection", "body", "shared.close"])

    async def test_init_failure_swallowed_still_yields_close_called_alter_skipped(self):
        events = []
        cursor = _FakeCursor(events)
        conn = _FakeConn(events, cursor=cursor)
        shared = _FakeSharedDb(events, init_error=RuntimeError("Oracle unreachable"))
        shared, cm_shared, cm_conn = self._patched(events, shared=shared, conn=conn)

        with cm_shared, cm_conn:
            async with api_main.lifespan(app):
                events.append("body")

        # init error is swallowed (main.py:63-64); because it is in the same try block
        # get_db_connection/ALTER are never attempted; the body still yields and
        # close() in finally is still called (main.py:65-70).
        self.assertEqual(shared.init_calls, [((), {})])
        self.assertEqual(cursor.queries, [])
        self.assertEqual(conn.close_calls, 0)
        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(events, ["shared.init", "body", "shared.close"])

    async def test_close_failure_swallowed_on_exit(self):
        events = []
        cursor = _FakeCursor(events)
        conn = _FakeConn(events, cursor=cursor)
        shared = _FakeSharedDb(events, close_error=RuntimeError("close boom"))
        shared, cm_shared, cm_conn = self._patched(events, shared=shared, conn=conn)

        with cm_shared, cm_conn:
            # close error (main.py:71-72) does not raise an exception on exit.
            async with api_main.lifespan(app):
                events.append("body")

        self.assertEqual(shared.close_calls, 1)
        self.assertEqual(events[-1], "shared.close")
        self.assertIn("body", events)

    async def test_body_exception_propagates_but_close_called(self):
        events = []
        cursor = _FakeCursor(events)
        conn = _FakeConn(events, cursor=cursor)
        shared, cm_shared, cm_conn = self._patched(events, conn=conn)

        with cm_shared, cm_conn:
            with self.assertRaisesRegex(ValueError, "govde-hatasi"):
                async with api_main.lifespan(app):
                    events.append("body")
                    raise ValueError("govde-hatasi")

        # finally (main.py:67-72) also calls close when the body raises;
        # the body exception propagates up unchanged.
        self.assertEqual(shared.close_calls, 1)

    async def test_body_exception_kept_when_close_also_fails(self):
        events = []
        cursor = _FakeCursor(events)
        conn = _FakeConn(events, cursor=cursor)
        shared = _FakeSharedDb(events, close_error=RuntimeError("close boom"))
        shared, cm_shared, cm_conn = self._patched(events, shared=shared, conn=conn)

        with cm_shared, cm_conn:
            with self.assertRaisesRegex(ValueError, "govde-hatasi"):
                async with api_main.lifespan(app):
                    raise ValueError("govde-hatasi")

        # Since the close error is swallowed (main.py:71-72) there is no masking:
        # the exception reaching the caller is the body's.
        self.assertEqual(shared.close_calls, 1)


if __name__ == "__main__":
    unittest.main()
