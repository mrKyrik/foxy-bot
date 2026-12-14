"""GET /api/roles search_roles fallback error-logging tests.

The Discord API error branch must fall through to the DB fallback and log the error; the DB error
branch must return {"roles": []} and log the error. The return behaviour
is pinned in night/discord-live-tests; here only the caplog
size is verified; the behaviour is not pinned again.
"""
import asyncio
import logging
import os
import sys
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)

from web.api import main as api_main  # noqa: E402


class _FakeCursor:
    def __init__(self, rows=None, raise_on_execute=False):
        self._rows = rows or []
        self._raise_on_execute = raise_on_execute

    async def execute(self, query, params=None):
        if self._raise_on_execute:
            raise RuntimeError("SECRET_DB_DOWN")

    async def fetchall(self):
        return self._rows


class _FakeDbCtx:
    """search_roles: async with await get_db_connection() as conn."""

    def __init__(self, cursor):
        self.conn = object()
        self._cursor = cursor

    def cursor(self):
        return self._cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


def _fake_get_db_connection(cursor):
    async def _get(*args, **kwargs):
        return _FakeDbCtx(cursor)

    return _get


def _error_records(caplog):
    return [r for r in caplog.records if r.levelno == logging.ERROR]


def test_discord_error_logs_and_falls_back_to_db(caplog):
    rows = [{"role_id": "r3", "role_name": "Kurtarma"}]
    with patch.object(api_main, "DISCORD_TOKEN", "test-bot-token"), \
            patch.object(api_main.requests, "get",
                         side_effect=ConnectionError("SECRET_ROLES_DOWN")), \
            patch.object(api_main, "get_db_connection",
                         _fake_get_db_connection(_FakeCursor(rows=rows))):
        with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
            result = asyncio.run(api_main.search_roles("g1", q="", _={}))

    assert result == {"roles": [{
        "role_id": "r3", "role_name": "Kurtarma", "role_color": 0,
        "id": "r3", "name": "Kurtarma", "color": 0,
    }]}
    assert "SECRET_ROLES_DOWN" not in str(result)

    errors = _error_records(caplog)
    assert len(errors) == 1
    assert "Discord API roles could not be fetched" in errors[0].getMessage()
    assert errors[0].exc_info is not None
    assert errors[0].exc_info[0] is ConnectionError


def test_db_error_logs_and_returns_empty_roles(caplog):
    with patch.object(api_main, "DISCORD_TOKEN", None), \
            patch.object(api_main, "get_db_connection",
                         _fake_get_db_connection(
                             _FakeCursor(raise_on_execute=True))):
        with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
            result = asyncio.run(api_main.search_roles("g1", q="", _={}))

    assert result == {"roles": []}

    errors = _error_records(caplog)
    assert len(errors) == 1
    assert "DB roles fetch error" in errors[0].getMessage()
    assert errors[0].exc_info is not None
    assert errors[0].exc_info[0] is RuntimeError
