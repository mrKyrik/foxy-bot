"""Shared Oracle connection helpers for tests.

Why it exists:
    * Tests run against a live Oracle Autonomous DB; but tests must not change
      the schema, so the pool is opened with ``ensure_schema=False``
      (no DDL / ALTER TABLE runs, tests stay read-only).
    * The same ``shared_db`` pool is used by more than one test class.
      The pool is closed in each class's tearDownClass; since
      ``Database.close()`` sets the pool to None, the next class can cleanly reopen it.
"""

import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# On machines without .env (CI / fresh clone) so tests can still be collected,
# a test-only, explicitly fake JWT_SECRET default.
TEST_JWT_SECRET = "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
os.environ.setdefault("JWT_SECRET", TEST_JWT_SECRET)

from web.api.main import shared_db  # noqa: E402  (must be imported after the env default is set)


async def ensure_pool(require: bool = True) -> bool:
    """Prepare the connection pool and verify it actually works.

    If ``require=True`` and the database is unreachable, raises
    ``unittest.SkipTest`` (so live DB integration tests do not silently
    give wrong results). If ``require=False``, returns only ``False``;
    API tests keep running without an Oracle connection too
    (endpoints return empty/0).
    """
    try:
        await shared_db.init(ensure_schema=False)
        conn = await shared_db.pool.acquire()
        try:
            cursor = conn.cursor()
            await cursor.execute("SELECT 1 AS num FROM DUAL")
            await cursor.fetchone()
        finally:
            await conn.close()
    except Exception as exc:  # noqa: BLE001 - skip the test whatever the reason
        await close_pool()
        if require:
            raise unittest.SkipTest(
                f"Oracle DB unreachable, live database test skipped: {exc}"
            ) from exc
        return False
    return True


async def close_pool() -> None:
    """Close the shared pool safely (so failures do not pollute tests)."""
    try:
        await shared_db.close()
    except Exception:  # noqa: BLE001
        shared_db.pool = None
