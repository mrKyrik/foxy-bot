"""I18N-S1 tests: /language panel, guild default row, setup language view,
backfill/delete helpers.

Fake-DB / fake-interaction pattern follows tests/test_i18n_store.py and
tests/test_slash_final5_g6.py: no live Discord or Oracle, asyncio.run
around coroutines.
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")

import pytest  # noqa: E402

from core import i18n_store  # noqa: E402


def run(coro):
    return asyncio.run(coro)


class FakeDB:
    """In-memory DB: locale accessors + execute() simulation for the
    DELETE / INSERT OR IGNORE statements the store helpers issue."""

    def __init__(self):
        self.users = {}    # user_id -> (locale, source)
        self.guilds = {}   # guild_id -> default_locale
        self.executed = []  # (query, args)
        self.fail_execute = False

    async def get_user_locale(self, user_id):
        return self.users.get(str(user_id))

    async def set_user_locale(self, user_id, locale, source="explicit"):
        self.users[str(user_id)] = (locale, source)

    async def get_guild_locale(self, guild_id):
        return self.guilds.get(str(guild_id))

    async def set_guild_locale(self, guild_id, locale):
        self.guilds[str(guild_id)] = locale

    async def execute(self, query, *args):
        self.executed.append((query, args))
        if self.fail_execute:
            raise RuntimeError("ORA-03135: connection lost")
        q = " ".join(str(query).split()).upper()
        if q.startswith("DELETE FROM USER_PREFERENCES"):
            self.users.pop(str(args[0]), None)
        elif q.startswith("INSERT OR IGNORE INTO GUILD_PREFERENCES"):
            # INSERT OR IGNORE: existing row wins.
            self.guilds.setdefault(str(args[0]), str(args[1]))
        elif q.startswith("INSERT OR REPLACE INTO GUILD_PREFERENCES"):
            self.guilds[str(args[0])] = str(args[1])
        elif q.startswith("INSERT OR REPLACE INTO USER_PREFERENCES"):
            self.users[str(args[0])] = (str(args[1]), str(args[2]))
        return None

    async def fetchone(self, query, *args):
        q = " ".join(str(query).split()).upper()
        if "FROM GUILD_PREFERENCES" in q:
            value = self.guilds.get(str(args[0]))
            return {"default_locale": value} if value is not None else None
        if "FROM LOG_SETTINGS" in q:
            return self.log_row
        return None

    log_row = None


@pytest.fixture(autouse=True)
def fresh_store():
    i18n_store._user_locale_cache.clear()
    i18n_store._guild_locale_cache.clear()
    i18n_store._user_error_keys.clear()
    yield
    i18n_store._user_locale_cache.clear()
    i18n_store._guild_locale_cache.clear()
    i18n_store._user_error_keys.clear()


# ---------------------------------------------------------------------------
# Store helpers: delete + backfill
# ---------------------------------------------------------------------------


def test_delete_user_locale_removes_row_and_cache():
    db = FakeDB()
    db.users["1"] = ("tr", "explicit")
    assert run(i18n_store.resolve_locale(db, user_id="1")) == "tr"  # cached
    run(i18n_store.delete_user_locale(db, 1))
    assert db.users == {}
    # Cache invalidated: resolution falls through instead of serving "tr".
    assert run(i18n_store.resolve_locale(db, user_id="1")) == "en"
    assert any(q.startswith("DELETE FROM user_preferences") for q, _ in db.executed)


def test_backfill_inserts_tr_only_for_missing_rows():
    db = FakeDB()
    db.guilds["9"] = "en"  # admin already chose English: must not be overwritten
    run(i18n_store.backfill_guild_locales(db, ["9", "10", 11]))
    assert db.guilds == {"9": "en", "10": "tr", "11": "tr"}
    # Idempotent: second sweep changes nothing.
    run(i18n_store.backfill_guild_locales(db, ["9", "10", "11"]))
    assert db.guilds == {"9": "en", "10": "tr", "11": "tr"}


def test_backfill_invalidates_negative_guild_cache():
    db = FakeDB()
    assert run(i18n_store.resolve_locale(db, guild_id="9")) == "en"  # negative-cached
    run(i18n_store.backfill_guild_locales(db, ["9"]))
    assert run(i18n_store.resolve_locale(db, guild_id="9")) == "tr"
