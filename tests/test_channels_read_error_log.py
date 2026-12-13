"""GET /api/channels hata-dali loglama testleri (t_df31d91c, web/api/main.py:1243-1244).

Pinlenenler (davranis degismedi, sadece print -> logger.exception):
- DB fetchall hatasi: ERROR kaydi (exc_info'lu, guild_id'li) + stdout bos
  + channels=[] donusu + user_conn.close finally'de yine cagrilir
- Birincil (deleted_at'li) ve legacy (filtresiz) execute ikisi de cokerse:
  ayni ERROR kaydi, channels=[] donusu
- Birincil execute cokup legacy basarili olursa satirlar doner, ERROR yok
  (ic fallback sessiz kalmaya devam eder)
- Happy path: satirlar oldugu gibi doner, ERROR kaydi yok, stdout bos
- Baglanti yoksa (None): channels=[] doner, ERROR kaydi yok

Desen: night/logs-print-logger + night/guild-stats-print-logger
(caplog + redirect_stdout); handler dogrudan cagrilir, DB sahte async
arayuzle mock'lanir. Canli DB'ye dokunulmaz.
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
import dbtools  # noqa: E402,F401  JWT_SECRET varsayilani api importundan once

from web.api import main as api_main  # noqa: E402

GUILD_ID = "999888777666555444"
SECRET = "SECRET_DB_DOWN"
ROWS = [
    ("111222333444555666", "genel"),
    ("777888999000111222", "duyurular"),
]


class _FakeCursor:
    """get_channels'in tukettigi cursor arayuzu: execute/fetchall.

    fail_primary: deleted_at'li ilk execute cokar (legacy fallback'e duser)
    fail_legacy:  filtresiz ikinci execute cokar (dis except'e duser)
    fail_all_execute: her execute cokar
    fail_fetchall: fetchall cokar (dis except'e duser)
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
    """Handler'i dogrudan cagir; stdout'u yakala, (result, stdout) don."""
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
    # eski print yola cikmamali
    assert "Channels could not be read" not in stdout
    assert SECRET not in stdout


def test_fetchall_failure_logs_error_and_returns_empty(caplog):
    cursor = _FakeCursor(rows=ROWS, fail_fetchall=True)
    conn = _FakeConn(cursor)
    with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result, stdout = _call(conn)

    assert result == {"guild_id": GUILD_ID, "channels": []}
    assert conn.closed is True
    _assert_single_error(caplog, stdout)


def test_both_execute_failures_log_error_and_return_empty(caplog):
    cursor = _FakeCursor(rows=ROWS, fail_all_execute=True)
    conn = _FakeConn(cursor)
    with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result, stdout = _call(conn)

    assert result == {"guild_id": GUILD_ID, "channels": []}
    assert conn.closed is True
    # once deleted_at'li birincil, sonra filtresiz legacy denenir
    assert len(cursor.executed) == 2
    assert "deleted_at IS NULL" in cursor.executed[0][0]
    assert "deleted_at IS NULL" not in cursor.executed[1][0]
    _assert_single_error(caplog, stdout)


def test_legacy_fallback_success_returns_rows_without_error(caplog):
    cursor = _FakeCursor(rows=ROWS, fail_primary=True)
    conn = _FakeConn(cursor)
    with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result, stdout = _call(conn)

    assert result == {"guild_id": GUILD_ID, "channels": ROWS}
    assert conn.closed is True
    assert _error_records(caplog) == []
    assert stdout == ""


def test_happy_path_returns_rows_without_error_log(caplog):
    cursor = _FakeCursor(rows=ROWS)
    conn = _FakeConn(cursor)
    with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result, stdout = _call(conn)

    assert result == {"guild_id": GUILD_ID, "channels": ROWS}
    assert conn.closed is True
    assert _error_records(caplog) == []
    assert stdout == ""


def test_no_connection_returns_empty_without_error_log(caplog):
    with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
        result, stdout = _call(None)

    assert result == {"guild_id": GUILD_ID, "channels": []}
    assert _error_records(caplog) == []
    assert stdout == ""
