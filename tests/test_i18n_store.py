"""Unit tests for the locale store layer (core/i18n_store.py + DB methods).

Fake-DB pattern follows tests/test_i18n_core.py / test_channel_soft_delete.py:
no live database, asyncio.run around coroutines, a controllable clock
patched into i18n_store._now.
"""

import asyncio
import logging
from pathlib import Path
from types import SimpleNamespace

import pytest

from core import i18n_store
from core.database import TABLE_PRIMARY_KEYS, Database
from core.i18n_store import (
    ERROR_TTL,
    GUILD_TTL,
    USER_TTL,
    invalidate_guild_locale,
    invalidate_user_locale,
    mark_locale_prompt_seen,
    resolve_locale,
    set_guild_locale,
    set_user_locale,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STORE_LOGGER = "core.i18n_store"
DB_LOGGER = "core.database"


class FakeDB:
    """In-memory stand-in for the Database locale accessors."""

    def __init__(self):
        self.users = {}   # user_id -> (locale, source)
        self.guilds = {}  # guild_id -> default_locale
        self.calls = {"get_user": 0, "get_guild": 0}
        self.set_user_calls = []
        self.set_guild_calls = []
        self.prompt_seen_calls = []
        self.fail_user = False
        self.fail_guild = False

    async def get_user_locale(self, user_id):
        self.calls["get_user"] += 1
        if self.fail_user:
            raise RuntimeError("ORA-03135: connection lost")
        return self.users.get(str(user_id))

    async def set_user_locale(self, user_id, locale, source="explicit"):
        self.set_user_calls.append((str(user_id), locale, source))
        self.users[str(user_id)] = (locale, source)

    async def get_guild_locale(self, guild_id):
        self.calls["get_guild"] += 1
        if self.fail_guild:
            raise RuntimeError("ORA-03135: connection lost")
        return self.guilds.get(str(guild_id))

    async def set_guild_locale(self, guild_id, locale):
        self.set_guild_calls.append((str(guild_id), locale))
        self.guilds[str(guild_id)] = locale

    async def mark_locale_prompt_seen(self, user_id):
        self.prompt_seen_calls.append(str(user_id))


def _interaction(locale):
    return SimpleNamespace(locale=locale)


@pytest.fixture(autouse=True)
def fresh_store(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(i18n_store, "_now", lambda: clock[0])
    i18n_store._user_locale_cache.clear()
    i18n_store._guild_locale_cache.clear()
    i18n_store._user_error_keys.clear()
    yield clock
    i18n_store._user_locale_cache.clear()
    i18n_store._guild_locale_cache.clear()
    i18n_store._user_error_keys.clear()


def run(coro):
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# Resolution chain: stored user > guild default > en
# ---------------------------------------------------------------------------


def test_user_preference_beats_guild_default():
    db = FakeDB()
    db.users["1"] = ("tr", "explicit")
    db.guilds["9"] = "en"
    assert run(resolve_locale(db, user_id="1", guild_id="9")) == "tr"


def test_guild_default_beats_english_floor():
    db = FakeDB()
    db.guilds["9"] = "tr"
    assert run(resolve_locale(db, user_id="1", guild_id="9")) == "tr"


def test_defaults_to_en_when_nothing_stored():
    db = FakeDB()
    assert run(resolve_locale(db, user_id="1", guild_id="9")) == "en"
    assert run(resolve_locale(db)) == "en"
    # DM: guild step skipped entirely.
    assert run(resolve_locale(db, user_id="1", guild_id=None)) == "en"


def test_stored_unsupported_locale_normalizes_to_en():
    db = FakeDB()
    db.users["1"] = ("es", "explicit")
    db.guilds["9"] = "tr"
    # The stored row heads the chain; normalize_locale maps es -> en.
    assert run(resolve_locale(db, user_id="1", guild_id="9")) == "en"


def test_int_ids_are_accepted():
    db = FakeDB()
    db.users["1"] = ("tr", "explicit")
    db.guilds["9"] = "en"
    assert run(resolve_locale(db, user_id=1, guild_id=9)) == "tr"


# ---------------------------------------------------------------------------
# Auto-record from interaction.locale
# ---------------------------------------------------------------------------


def test_auto_record_writes_missing_row_and_returns_it():
    db = FakeDB()
    result = run(resolve_locale(db, user_id="1", interaction=_interaction("tr-TR")))
    assert result == "tr"
    assert db.users["1"] == ("tr", "auto")
    assert db.set_user_calls == [("1", "tr", "auto")]


def test_auto_record_updates_existing_auto_row():
    db = FakeDB()
    db.users["1"] = ("en", "auto")
    result = run(resolve_locale(db, user_id="1", interaction=_interaction("tr")))
    assert result == "tr"
    assert db.users["1"] == ("tr", "auto")


@pytest.mark.parametrize("source", ["explicit", "prompt", "tour"])
def test_auto_record_never_overwrites_protected_sources(source):
    db = FakeDB()
    db.users["1"] = ("en", source)
    result = run(resolve_locale(db, user_id="1", interaction=_interaction("tr-TR")))
    assert result == "en"
    assert db.users["1"] == ("en", source)
    assert db.set_user_calls == []


def test_auto_recorded_value_heads_chain_ahead_of_guild():
    # §6.2 flow: auto-record attempt first, then chain resolution, so the
    # freshly recorded user value wins over the guild default.
    db = FakeDB()
    db.guilds["9"] = "en"
    result = run(resolve_locale(db, user_id="1", guild_id="9", interaction=_interaction("tr")))
    assert result == "tr"
    assert db.users["1"] == ("tr", "auto")


def test_unsupported_interaction_locale_is_not_saved():
    db = FakeDB()
    db.guilds["9"] = "tr"
    result = run(resolve_locale(db, user_id="1", guild_id="9", interaction=_interaction("es-ES")))
    assert result == "tr"  # guild step, not the unsupported client locale
    assert db.users == {}
    assert db.set_user_calls == []

    db2 = FakeDB()
    assert run(resolve_locale(db2, user_id="1", interaction=_interaction("pt-BR"))) == "en"
    assert db2.set_user_calls == []


def test_auto_record_accepts_discord_locale_enum():
    discord = pytest.importorskip("discord")
    db = FakeDB()
    result = run(
        resolve_locale(db, user_id="1", interaction=_interaction(discord.Locale.turkish))
    )
    assert result == "tr"
    assert db.users["1"] == ("tr", "auto")


def test_no_interaction_means_no_auto_record():
    db = FakeDB()
    assert run(resolve_locale(db, user_id="1", guild_id="9")) == "en"
    assert db.set_user_calls == []


# ---------------------------------------------------------------------------
# TTL cache / negative cache / invalidation
# ---------------------------------------------------------------------------


def test_user_ttl_cache(fresh_store):
    db = FakeDB()
    db.users["1"] = ("tr", "explicit")
    assert run(resolve_locale(db, user_id="1")) == "tr"
    assert run(resolve_locale(db, user_id="1")) == "tr"
    assert db.calls["get_user"] == 1
    fresh_store[0] += USER_TTL + 1
    assert run(resolve_locale(db, user_id="1")) == "tr"
    assert db.calls["get_user"] == 2


def test_guild_ttl_cache(fresh_store):
    db = FakeDB()
    db.guilds["9"] = "tr"
    assert run(resolve_locale(db, guild_id="9")) == "tr"
    assert run(resolve_locale(db, guild_id="9")) == "tr"
    assert db.calls["get_guild"] == 1
    fresh_store[0] += GUILD_TTL + 1
    assert run(resolve_locale(db, guild_id="9")) == "tr"
    assert db.calls["get_guild"] == 2


def test_negative_cache_for_missing_user(fresh_store):
    db = FakeDB()
    assert run(resolve_locale(db, user_id="1")) == "en"
    assert run(resolve_locale(db, user_id="1")) == "en"
    assert db.calls["get_user"] == 1
    fresh_store[0] += USER_TTL + 1
    assert run(resolve_locale(db, user_id="1")) == "en"
    assert db.calls["get_user"] == 2


def test_set_user_locale_refreshes_cache_immediately():
    db = FakeDB()
    db.users["1"] = ("en", "explicit")
    assert run(resolve_locale(db, user_id="1")) == "en"
    assert db.calls["get_user"] == 1
    assert run(set_user_locale(db, "1", "tr-TR", "explicit")) == "tr"
    # No TTL wait, no refetch: the write invalidated/refreshed the entry.
    assert run(resolve_locale(db, user_id="1")) == "tr"
    assert db.calls["get_user"] == 1
    assert db.users["1"] == ("tr", "explicit")


def test_set_guild_locale_refreshes_cache_immediately():
    db = FakeDB()
    db.guilds["9"] = "en"
    assert run(resolve_locale(db, guild_id="9")) == "en"
    assert run(set_guild_locale(db, "9", "tr")) == "tr"
    assert run(resolve_locale(db, guild_id="9")) == "tr"
    assert db.calls["get_guild"] == 1


def test_invalidate_user_locale_forces_refetch():
    db = FakeDB()
    db.users["1"] = ("en", "explicit")
    assert run(resolve_locale(db, user_id="1")) == "en"
    db.users["1"] = ("tr", "explicit")  # changed behind the cache's back
    assert run(resolve_locale(db, user_id="1")) == "en"  # still cached
    invalidate_user_locale("1")
    assert run(resolve_locale(db, user_id="1")) == "tr"
    assert db.calls["get_user"] == 2


def test_invalidate_guild_locale_forces_refetch():
    db = FakeDB()
    db.guilds["9"] = "en"
    assert run(resolve_locale(db, guild_id="9")) == "en"
    db.guilds["9"] = "tr"
    invalidate_guild_locale("9")
    assert run(resolve_locale(db, guild_id="9")) == "tr"


def test_set_user_locale_unsupported_is_not_saved():
    db = FakeDB()
    db.users["1"] = ("tr", "explicit")
    assert run(set_user_locale(db, "1", "es", "explicit")) == "en"
    assert db.users["1"] == ("tr", "explicit")
    assert db.set_user_calls == []


# ---------------------------------------------------------------------------
# DB error fallback
# ---------------------------------------------------------------------------


def test_db_error_falls_through_chain_and_caches_60s(fresh_store, caplog):
    db = FakeDB()
    db.fail_user = True
    db.guilds["9"] = "tr"
    with caplog.at_level(logging.WARNING, logger=STORE_LOGGER):
        assert run(resolve_locale(db, user_id="1", guild_id="9")) == "tr"
        assert run(resolve_locale(db, user_id="1", guild_id="9")) == "tr"
    assert db.calls["get_user"] == 1  # second call served by the error cache
    assert any("user locale lookup failed" in r.getMessage() for r in caplog.records)
    fresh_store[0] += ERROR_TTL + 1
    assert run(resolve_locale(db, user_id="1", guild_id="9")) == "tr"
    assert db.calls["get_user"] == 2  # retried after 60s


def test_guild_db_error_falls_back_to_en(fresh_store):
    db = FakeDB()
    db.fail_guild = True
    assert run(resolve_locale(db, guild_id="9")) == "en"
    assert run(resolve_locale(db, guild_id="9")) == "en"
    assert db.calls["get_guild"] == 1


def test_db_error_never_auto_records_over_unknown_row():
    # The DB read fails, so the stored source is unknown: auto-record must
    # not write (it could be a protected explicit row).
    db = FakeDB()
    db.fail_user = True
    db.users["1"] = ("en", "explicit")
    result = run(resolve_locale(db, user_id="1", interaction=_interaction("tr")))
    assert result == "en"
    assert db.set_user_calls == []
    assert db.users["1"] == ("en", "explicit")


def test_auto_record_write_failure_does_not_raise():
    db = FakeDB()

    async def failing_set(user_id, locale, source="explicit"):
        raise RuntimeError("ORA-03135: connection lost")

    db.set_user_locale = failing_set
    assert run(resolve_locale(db, user_id="1", interaction=_interaction("tr"))) == "en"


# ---------------------------------------------------------------------------
# Database layer: accessors, PK registry, MERGE translation, prompt flag
# ---------------------------------------------------------------------------


def _capture_db():
    db = Database()
    captured = {"execute": [], "fetchone": []}

    async def fake_execute(query, *args):
        captured["execute"].append((query, args))

    async def fake_fetchone(query, *args):
        captured["fetchone"].append((query, args))
        return captured["row"]

    captured["row"] = None
    db.execute = fake_execute
    db.fetchone = fake_fetchone
    return db, captured


def test_table_primary_keys_registered():
    assert TABLE_PRIMARY_KEYS["user_preferences"] == ["user_id"]
    assert TABLE_PRIMARY_KEYS["guild_preferences"] == ["guild_id"]


def test_database_get_user_locale_roundtrip():
    db, captured = _capture_db()
    captured["row"] = {"locale": "tr", "locale_source": "explicit"}
    assert run(db.get_user_locale("42")) == ("tr", "explicit")
    query, args = captured["fetchone"][0]
    assert "FROM user_preferences" in query
    assert args == ("42",)

    captured["row"] = ("en", "auto")  # tuple rows also work
    assert run(db.get_user_locale(42)) == ("en", "auto")

    captured["row"] = None
    assert run(db.get_user_locale("42")) is None


def test_database_set_user_locale_uses_insert_or_replace():
    db, captured = _capture_db()
    run(db.set_user_locale("42", "tr", "prompt"))
    query, args = captured["execute"][0]
    assert "INSERT OR REPLACE INTO user_preferences" in query
    assert "locale_prompt_seen_at" not in query  # upsert preserves the flag
    assert args == ("42", "tr", "prompt")


def test_database_guild_locale_roundtrip():
    db, captured = _capture_db()
    captured["row"] = {"default_locale": "tr"}
    assert run(db.get_guild_locale("7")) == "tr"
    captured["row"] = None
    assert run(db.get_guild_locale("7")) is None
    run(db.set_guild_locale("7", "en"))
    query, args = captured["execute"][0]
    assert "INSERT OR REPLACE INTO guild_preferences" in query
    assert args == ("7", "en")


def test_database_mark_locale_prompt_seen():
    db, captured = _capture_db()
    run(db.mark_locale_prompt_seen("42"))
    query, args = captured["execute"][0]
    assert "UPDATE user_preferences" in query
    assert "locale_prompt_seen_at = SYSTIMESTAMP" in query
    assert args == ("42",)


def test_store_mark_locale_prompt_seen_delegates():
    db = FakeDB()
    run(mark_locale_prompt_seen(db, 42))
    assert db.prompt_seen_calls == ["42"]


def test_insert_or_replace_translates_to_merge_with_registered_pk():
    db = Database()
    user_sql = db._translate_query(
        "INSERT OR REPLACE INTO user_preferences "
        "(user_id, locale, locale_source, updated_at) VALUES (?, ?, ?, SYSTIMESTAMP)"
    )
    assert "MERGE INTO user_preferences" in user_sql
    assert "t.user_id = s.user_id" in user_sql

    guild_sql = db._translate_query(
        "INSERT OR REPLACE INTO guild_preferences "
        "(guild_id, default_locale, updated_at) VALUES (?, ?, SYSTIMESTAMP)"
    )
    assert "MERGE INTO guild_preferences" in guild_sql
    assert "t.guild_id = s.guild_id" in guild_sql


# ---------------------------------------------------------------------------
# _ensure_i18n_tables: ORA-00955 swallow, other errors logged, never raises
# ---------------------------------------------------------------------------


def test_ensure_i18n_tables_swallows_ora_00955():
    db = Database()
    attempted = []

    async def fake_execute(query, *args):
        attempted.append(query)
        raise Exception("ORA-00955: name is already used by an existing object")

    db.execute = fake_execute
    run(db._ensure_i18n_tables())  # must not raise
    assert len(attempted) == 2
    assert any("CREATE TABLE user_preferences" in q for q in attempted)
    assert any("CREATE TABLE guild_preferences" in q for q in attempted)
    assert all("IF NOT EXISTS" not in q for q in attempted)


def test_ensure_i18n_tables_logs_other_errors_without_raising(caplog):
    db = Database()

    async def fake_execute(query, *args):
        raise Exception("ORA-01031: insufficient privileges")

    db.execute = fake_execute
    with caplog.at_level(logging.ERROR, logger=DB_LOGGER):
        run(db._ensure_i18n_tables())  # must not raise
    errors = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
    assert any("could not be created" in m for m in errors)
    assert any("user_preferences" in m for m in errors)
    assert any("guild_preferences" in m for m in errors)


def test_ensure_i18n_tables_success_path():
    db = Database()
    attempted = []

    async def fake_execute(query, *args):
        attempted.append(query)

    db.execute = fake_execute
    run(db._ensure_i18n_tables())
    assert len(attempted) == 2


def test_init_calls_ensure_i18n_tables_only_with_ensure_schema(monkeypatch):
    import core.database as database_module

    calls = []

    class FakePool:
        pass

    monkeypatch.setattr(
        database_module.oracledb,
        "create_pool_async",
        lambda **kwargs: FakePool(),
    )
    for var in ("DB_USER", "DB_PASSWORD", "DB_DSN"):
        monkeypatch.setenv(var, "fake")

    async def fake_channel_ensure():
        calls.append("channel")

    async def fake_i18n_ensure():
        calls.append("i18n")

    db = Database()
    db._ensure_channel_cache_columns = fake_channel_ensure
    db._ensure_i18n_tables = fake_i18n_ensure
    run(db.init(ensure_schema=True))
    assert calls == ["channel", "i18n"]

    db2 = Database()
    db2._ensure_channel_cache_columns = fake_channel_ensure
    db2._ensure_i18n_tables = fake_i18n_ensure
    run(db2.init(ensure_schema=False))
    assert calls == ["channel", "i18n"]  # unchanged: no DDL requested


# ---------------------------------------------------------------------------
# DDL script deliverable
# ---------------------------------------------------------------------------


def test_i18n_schema_sql_matches_fixed_schema():
    sql = (PROJECT_ROOT / "scripts" / "i18n_schema.sql").read_text(encoding="utf-8")
    assert "CREATE TABLE user_preferences" in sql
    assert "user_id" in sql and "PRIMARY KEY" in sql
    assert "locale_prompt_seen_at" in sql
    assert "CREATE TABLE guild_preferences" in sql
    assert "default_locale" in sql
    # Idempotent re-runs: ORA-00955 (-955) is swallowed in-script.
    assert "SQLCODE = -955" in sql
    # Header documents run order and the bot's no-table fallback.
    assert "Run order" in sql
    assert "fall back to 'en'" in sql
