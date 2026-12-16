"""GET /api/channels error-branch logging tests (t_df31d91c, web/api/main.py:1243-1244).

Pinned behaviors (behavior unchanged, only print -> logger.exception):
- DB fetchall failure: an ERROR record (with exc_info and guild_id) +
  empty stdout + a channels=[] result + user_conn.close is still
  called in the finally block
- If both the primary (with deleted_at) and legacy (unfiltered)
  executes fail: the same ERROR record, a channels=[] result
- If the primary execute fails but the legacy one succeeds, the rows
  are returned and there is no ERROR (the inner fallback stays silent)
- Happy path: the rows are returned as-is, no ERROR record, empty stdout
- If there is no connection (None): a channels=[] result, no ERROR record

Pattern: night/logs-print-logger + night/guild-stats-print-logger
(caplog + redirect_stdout); the handler is called directly and the DB
is mocked with a fake async interface. The live DB is not touched.
"""

import asyncio
import io
import logging
import os
import sys
from contextlib import redirect_stdout
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)
import dbtools  # noqa: E402,F401  the JWT_SECRET default is set before the api import

from web.api import main as api_main  # noqa: E402

GUILD_ID = "999888777666555444"
SECRET = "SECRET_DB_DOWN"
ROWS = [
    ("111222333444555666", "genel"),
    ("777888999000111222", "duyurular"),
]
# Handler now normalizes tuple rows to dicts and adds text_capable_channels.
ROWS_TYPED = [
    {"channel_id": "111222333444555666", "channel_name": "genel", "channel_type": None},
    {"channel_id": "777888999000111222", "channel_name": "duyurular", "channel_type": None},
]


class _FakeCursor:
    """The cursor interface consumed by get_channels: execute/fetchall.

    fail_primary: the first execute (with deleted_at) fails (falls back to legacy)
    fail_legacy:  the second, unfiltered execute fails (falls into the outer except)
    fail_all_execute: every execute fails
    fail_fetchall: fetchall fails (falls into the outer except)
    """

    def __init__(self, rows=(), fail_primary=False, fail_legacy=False,
                 fail_all_execute=False, fail_fetchall=False):
        self._rows = list(rows)
        self._fail_primary = fail_primary
        self._fail_legacy = fail_legacy
        self._fail_all_execute = fail_all_execute
        self._fail_fetchall = fail_fetchall
        self.executed = []

    async def execute(self, sql, params=()):
        self.executed.append((sql, params))
        if self._fail_all_execute:
            raise RuntimeError(SECRET)
        if "deleted_at IS NULL" in sql and self._fail_primary:
            raise RuntimeError(SECRET)
        if "deleted_at IS NULL" not in sql and self._fail_legacy:
            raise RuntimeError(SECRET)

    async def fetchall(self):
        if self._fail_fetchall:
            raise RuntimeError(SECRET)
        return list(self._rows)


class _FakeConn:
    def __init__(self, cursor):
        self._cursor = cursor
        self.closed = False

    def cursor(self):
        return self._cursor

    async def close(self):
        self.closed = True


def _factory(conn):
    async def _get_db_connection(*a, **kw):
        return conn

    return _get_db_connection


def _call(conn):
    """Call the handler directly; capture stdout and return (result, stdout)."""
    out = io.StringIO()
    with patch.object(api_main, "get_db_connection", _factory(conn)):
        with redirect_stdout(out):
            result = asyncio.run(api_main.get_channels(GUILD_ID, _={}))
    return result, out.getvalue()


def _error_records(caplog):
    return [r for r in caplog.records if r.levelno == logging.ERROR]


def _assert_single_error(caplog, stdout):
    records = _error_records(caplog)
    assert len(records) == 1, caplog.records
    rec = records[0]
    assert rec.levelno == logging.ERROR
    assert rec.name == api_main.logger.name
    msg = rec.getMessage()
    assert "Channels could not be read" in msg
    assert f"guild_id={GUILD_ID}" in msg
    assert rec.exc_info and rec.exc_info[0] is RuntimeError
    assert SECRET in str(rec.exc_info[1])
    # the old print must not leak out
    assert "Channels could not be read" not in stdout
    assert SECRET not in stdout


def test_fetchall_failure_logs_error_and_returns_empty(caplog):
    cursor = _FakeCursor(rows=ROWS, fail_fetchall=True)
    conn = _FakeConn(cursor)
    with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result, stdout = _call(conn)

    assert result == {"guild_id": GUILD_ID, "channels": [], "text_capable_channels": []}
    assert conn.closed is True
    _assert_single_error(caplog, stdout)


def test_both_execute_failures_log_error_and_return_empty(caplog):
    cursor = _FakeCursor(rows=ROWS, fail_all_execute=True)
    conn = _FakeConn(cursor)
    with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result, stdout = _call(conn)

    assert result == {"guild_id": GUILD_ID, "channels": [], "text_capable_channels": []}
    assert conn.closed is True
    # first the primary with deleted_at, then the unfiltered legacy one is tried
    assert len(cursor.executed) == 2
    assert "deleted_at IS NULL" in cursor.executed[0][0]
    assert "deleted_at IS NULL" not in cursor.executed[1][0]
    _assert_single_error(caplog, stdout)


def test_legacy_fallback_success_returns_rows_without_error(caplog):
    cursor = _FakeCursor(rows=ROWS, fail_primary=True)
    conn = _FakeConn(cursor)
    with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result, stdout = _call(conn)

    assert result == {"guild_id": GUILD_ID, "channels": ROWS_TYPED, "text_capable_channels": ROWS_TYPED}
    assert conn.closed is True
    assert _error_records(caplog) == []
    assert stdout == ""


def test_happy_path_returns_rows_without_error_log(caplog):
    cursor = _FakeCursor(rows=ROWS)
    conn = _FakeConn(cursor)
    with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result, stdout = _call(conn)

    assert result == {"guild_id": GUILD_ID, "channels": ROWS_TYPED, "text_capable_channels": ROWS_TYPED}
    assert conn.closed is True
    assert _error_records(caplog) == []
    assert stdout == ""


def test_no_connection_returns_empty_without_error_log(caplog):
    with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result, stdout = _call(None)

    assert result == {"guild_id": GUILD_ID, "channels": [], "text_capable_channels": []}
    assert _error_records(caplog) == []
    assert stdout == ""
