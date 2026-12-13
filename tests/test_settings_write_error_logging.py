"""Settings-write error branches: pins for logger.error(exc_info=True) instead of print.

The Ticket settings / Settings write / Channel write handlers must return
a generic 500 on a DB error (the error text must not leak into the body)
and must log the error to the ``web.api.main`` logger at ERROR level with
exc_info.
"""

import asyncio
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx
import jwt
import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)
import dbtools  # noqa: E402,F401  JWT_SECRET default must be set before the api import

from web.api import main as api_main  # noqa: E402

GUILD_ID = "999888777666555444"
USER_ID = "111222333444555666"
CHANNEL_ID = "333444555666777888"
SECRET = "SECRET_DB_DOWN"


def _owner_headers():
    tok = jwt.encode(
        {
            "type": "access",
            "user_id": USER_ID,
            "allowed_guilds": [GUILD_ID],
            "owned_guilds": [GUILD_ID],
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        },
        api_main.JWT_SECRET,
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {tok}"}


class _Cursor:
    def __init__(self, db):
        self._db = db

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        if self._db.raising:
            raise RuntimeError(SECRET)

    async def fetchone(self):
        return {"guild_id": GUILD_ID}

    async def fetchall(self):
        return []


class _FakeDb:
    """Handlers call cursor()/commit()/close() directly; verify_* use
    ``async with await get_db_connection()`` -- support both."""

    def __init__(self, raising):
        self.raising = raising
        self.executed = []
        self.committed = False
        self.closed = False

    def cursor(self):
        return _Cursor(self)

    async def commit(self):
        self.committed = True

    async def close(self):
        self.closed = True

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        await self.close()
        return False


def _factory(db):
    async def _get_db_connection(*a, **kw):
        return db

    return _get_db_connection


async def _post(path, body, db):
    api_main.ip_request_counts.clear()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api_main.app), base_url="http://test"
    ) as client:
        return await client.post(path, json=body, headers=_owner_headers())


CASES = [
    (
        f"/api/settings/tickets/{GUILD_ID}",
        {"category_id": CHANNEL_ID},
        "Ticket settings could not be updated.",
        "Ticket settings update error",
    ),
    (
        f"/api/settings/{GUILD_ID}",
        {"setting_name": "msg_delete_on", "state": "on"},
        "Settings could not be saved.",
        "Settings write error",
    ),
    (
        f"/api/channel-setting/{GUILD_ID}",
        {"column": "msg_channel", "channel_id": CHANNEL_ID},
        "Channel could not be saved.",
        "Channel write error",
    ),
]


@pytest.mark.parametrize("path,body,detail,prefix", CASES)
def test_write_db_error_logs_error_with_exc_info_and_generic_500(
    caplog, capsys, path, body, detail, prefix
):
    db = _FakeDb(raising=True)
    with patch.object(api_main, "get_db_connection", _factory(db)):
        with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
            res = asyncio.run(_post(path, body, db))

    # The generic 500 contract is preserved as-is; the error text does not leak into the body.
    assert res.status_code == 500
    assert res.json().get("detail") == detail
    assert SECRET not in res.text
    assert db.committed is False
    assert db.closed is True

    # The error is logged with logger.error(..., exc_info=True) instead of print().
    assert prefix not in capsys.readouterr().out
    errors = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert len(errors) == 1
    rec = errors[0]
    assert rec.name == api_main.logger.name
    assert prefix in rec.getMessage()
    assert rec.exc_info is not None
    assert rec.exc_info[0] is RuntimeError
    assert SECRET in str(rec.exc_info[1])


@pytest.mark.parametrize("path,body,detail,prefix", CASES)
def test_write_success_does_not_log_error(path, body, detail, prefix, caplog):
    db = _FakeDb(raising=False)
    with patch.object(api_main, "get_db_connection", _factory(db)):
        with caplog.at_level(logging.ERROR, logger=api_main.logger.name):
            res = asyncio.run(_post(path, body, db))

    assert res.status_code == 200
    assert db.committed is True
    assert db.closed is True
    assert [r for r in caplog.records if r.levelno >= logging.ERROR] == []
