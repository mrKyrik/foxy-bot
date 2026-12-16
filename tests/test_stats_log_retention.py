"""Stats/log retention pin tests (FLOW13-RETENTION, P06-F5).

Audit verdict being pinned: ``channel_message_stats`` and
``db_event_logs`` grew unbounded -- the only bounded table was
``flow_executions`` (FLOW12j). The fix mirrors that precedent:
``Database.prune_old_channel_stats`` (by ``updated_at``) and
``Database.prune_old_db_event_logs`` (by ``timestamp``) DELETE rows
older than ``FLOW_STATS_RETENTION_DAYS`` / ``FLOW_LOG_RETENTION_DAYS``
(default 365 each; <= 0 = off), called from ``Database.init`` in the
startup ensure_schema series (logs beside the executions prune;
stats right after ``_ensure_analytics_tables`` so a first-boot DB
cannot error the DELETE). DELETE-only, optionally guild-scoped.

Tests drive the REAL ``core.database.Database`` execute path against
a sqlite3-backed fake pool (same harness as
test_flow_execution_retention), extended schemas for both tables.
"""
import asyncio
import os
import re
import sqlite3
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from core.database import (  # noqa: E402
    Database,
    channel_stats_retention_days,
    db_event_log_retention_days,
)

GUILD_A = "910000000000000031"
GUILD_B = "910000000000000032"
CHANNEL_A = "910000000000000041"
USER_A = "910000000000000051"


def run(coro):
    return asyncio.run(coro)


def _oracle_to_sqlite(query):
    query = re.sub(
        r"(?i)SYSTIMESTAMP\s*-\s*NUMTODSINTERVAL\(\s*(:\d+|\?)\s*,\s*'DAY'\s*\)",
        r"datetime('now', '-' || \1 || ' days')",
        query,
    )
    query = re.sub(r"(?i)\bSYSTIMESTAMP\b", "CURRENT_TIMESTAMP", query)
    query = re.sub(r":\d+", "?", query)
    return query


class _FakeCursor:
    def __init__(self, raw):
        self._cur = raw.cursor()
        self.rowfactory = None
        self._closed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        self._closed = True
        self._cur.close()
        return False

    @property
    def rowcount(self):
        return -1 if self._closed else self._cur.rowcount

    @property
    def description(self):
        return self._cur.description

    async def execute(self, query, args=()):
        self._cur.execute(_oracle_to_sqlite(query), tuple(args or ()))
        return self

    async def fetchone(self):
        row = self._cur.fetchone()
        if row is None:
            return None
        return self.rowfactory(*row) if self.rowfactory else row

    async def fetchall(self):
        rows = self._cur.fetchall()
        if self.rowfactory:
            return [self.rowfactory(*r) for r in rows]
        return rows


class _FakeConn:
    def __init__(self, raw):
        self._raw = raw
        self.autocommit = True

    def cursor(self):
        return _FakeCursor(self._raw)

    async def commit(self):
        self._raw.commit()


class _Acquire:
    def __init__(self, conn):
        self._conn = conn

    async def __aenter__(self):
        return self._conn

    async def __aexit__(self, *exc):
        return False


class FakePool:
    def __init__(self, raw):
        self.conn = _FakeConn(raw)

    def acquire(self):
        return _Acquire(self.conn)


SCHEMA = """
CREATE TABLE channel_message_stats (
    guild_id VARCHAR(20) NOT NULL,
    channel_id VARCHAR(20) NOT NULL,
    user_id VARCHAR(20) NOT NULL,
    message_count NUMBER(12) DEFAULT 0 NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    PRIMARY KEY (guild_id, channel_id, user_id)
);
CREATE TABLE db_event_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id VARCHAR(20),
    event_type VARCHAR(64),
    user_id VARCHAR(20),
    details VARCHAR(2000),
    channel_id VARCHAR(20),
    timestamp TIMESTAMP NOT NULL
);
"""


def make_db():
    raw = sqlite3.connect(":memory:")
    raw.executescript(SCHEMA)
    raw.commit()
    db = Database()
    db.pool = FakePool(raw)
    db._pool_open = True
    return db, raw


def _stamp(days_ago):
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime(
        "%Y-%m-%d %H:%M:%S")


def seed_stat(raw, guild_id, days_ago, user_id=USER_A):
    raw.execute(
        "INSERT INTO channel_message_stats (guild_id, channel_id, user_id,"
        " message_count, updated_at) VALUES (?, ?, ?, 7, ?)",
        (guild_id, CHANNEL_A, user_id, _stamp(days_ago)),
    )
    raw.commit()


def seed_log(raw, guild_id, days_ago):
    cur = raw.execute(
        "INSERT INTO db_event_logs (guild_id, event_type, user_id, details,"
        " channel_id, timestamp) VALUES (?, 'msg_delete', ?, '{}', ?, ?)",
        (guild_id, USER_A, CHANNEL_A, _stamp(days_ago)),
    )
    raw.commit()
    return cur.lastrowid


def remaining_stats(raw):
    return {(r[0], r[2]) for r in raw.execute(
        "SELECT guild_id, channel_id, user_id FROM channel_message_stats")}


def remaining_logs(raw):
    return {r[0] for r in raw.execute("SELECT log_id FROM db_event_logs")}


class TestRetentionEnv(unittest.TestCase):
    def test_stats_default_365_when_unset_or_invalid(self):
        self.assertEqual(channel_stats_retention_days({}), 365)
        self.assertEqual(
            channel_stats_retention_days({"FLOW_STATS_RETENTION_DAYS": "abc"}), 365)
        self.assertEqual(
            channel_stats_retention_days({"FLOW_STATS_RETENTION_DAYS": ""}), 365)

    def test_log_default_365_when_unset_or_invalid(self):
        self.assertEqual(db_event_log_retention_days({}), 365)
        self.assertEqual(
            db_event_log_retention_days({"FLOW_LOG_RETENTION_DAYS": "abc"}), 365)
        self.assertEqual(
            db_event_log_retention_days({"FLOW_LOG_RETENTION_DAYS": ""}), 365)

    def test_explicit_values_and_off(self):
        self.assertEqual(
            channel_stats_retention_days({"FLOW_STATS_RETENTION_DAYS": "30"}), 30)
        self.assertEqual(
            channel_stats_retention_days({"FLOW_STATS_RETENTION_DAYS": "0"}), 0)
        self.assertEqual(
            channel_stats_retention_days({"FLOW_STATS_RETENTION_DAYS": "-5"}), 0)
        self.assertEqual(
            db_event_log_retention_days({"FLOW_LOG_RETENTION_DAYS": "90"}), 90)
        self.assertEqual(
            db_event_log_retention_days({"FLOW_LOG_RETENTION_DAYS": "0"}), 0)
        self.assertEqual(
            db_event_log_retention_days({"FLOW_LOG_RETENTION_DAYS": "-1"}), 0)


class TestPruneOldChannelStats(unittest.TestCase):
    def test_old_row_pruned_fresh_kept(self):
        db, raw = make_db()
        seed_stat(raw, GUILD_A, 400)
        seed_stat(raw, GUILD_A, 1, user_id="910000000000000052")

        async def _go():
            deleted = await db.prune_old_channel_stats(days=365)
            self.assertEqual(deleted, 1)
            self.assertEqual(remaining_stats(raw), {(GUILD_A, "910000000000000052")})

        run(_go())

    def test_default_env_window_applies_when_days_omitted(self):
        db, raw = make_db()
        seed_stat(raw, GUILD_A, 40)
        seed_stat(raw, GUILD_A, 10, user_id="910000000000000052")

        async def _go():
            with patch.dict(os.environ, {"FLOW_STATS_RETENTION_DAYS": "30"}):
                deleted = await db.prune_old_channel_stats()
            self.assertEqual(deleted, 1)
            self.assertEqual(remaining_stats(raw), {(GUILD_A, "910000000000000052")})

        run(_go())

    def test_disabled_at_zero_keeps_everything(self):
        db, raw = make_db()
        seed_stat(raw, GUILD_A, 5000)

        async def _go():
            with patch.dict(os.environ, {"FLOW_STATS_RETENTION_DAYS": "0"}):
                self.assertEqual(await db.prune_old_channel_stats(), 0)
            self.assertEqual(await db.prune_old_channel_stats(days=0), 0)
            self.assertEqual(await db.prune_old_channel_stats(days=-3), 0)
            self.assertEqual(await db.prune_old_channel_stats(days="abc"), 0)
            self.assertEqual(remaining_stats(raw), {(GUILD_A, USER_A)})

        run(_go())

    def test_guild_scoped_prune_leaves_other_guild(self):
        db, raw = make_db()
        seed_stat(raw, GUILD_A, 400)
        seed_stat(raw, GUILD_B, 400)
        seed_stat(raw, GUILD_A, 1, user_id="910000000000000052")

        async def _go():
            deleted = await db.prune_old_channel_stats(days=365, guild_id=GUILD_A)
            self.assertEqual(deleted, 1)
            self.assertEqual(
                remaining_stats(raw),
                {(GUILD_B, USER_A), (GUILD_A, "910000000000000052")},
            )

        run(_go())


class TestPruneOldDbEventLogs(unittest.TestCase):
    def test_old_row_pruned_fresh_kept(self):
        db, raw = make_db()
        old = seed_log(raw, GUILD_A, 400)
        fresh = seed_log(raw, GUILD_A, 1)

        async def _go():
            deleted = await db.prune_old_db_event_logs(days=365)
            self.assertEqual(deleted, 1)
            self.assertEqual(remaining_logs(raw), {fresh})
            self.assertNotIn(old, remaining_logs(raw))

        run(_go())

    def test_default_env_window_applies_when_days_omitted(self):
        db, raw = make_db()
        seed_log(raw, GUILD_A, 40)
        fresh = seed_log(raw, GUILD_A, 10)

        async def _go():
            with patch.dict(os.environ, {"FLOW_LOG_RETENTION_DAYS": "30"}):
                deleted = await db.prune_old_db_event_logs()
            self.assertEqual(deleted, 1)
            self.assertEqual(remaining_logs(raw), {fresh})

        run(_go())

    def test_disabled_at_zero_keeps_everything(self):
        db, raw = make_db()
        ancient = seed_log(raw, GUILD_A, 5000)

        async def _go():
            with patch.dict(os.environ, {"FLOW_LOG_RETENTION_DAYS": "0"}):
                self.assertEqual(await db.prune_old_db_event_logs(), 0)
            self.assertEqual(await db.prune_old_db_event_logs(days=0), 0)
            self.assertEqual(await db.prune_old_db_event_logs(days=-3), 0)
            self.assertEqual(await db.prune_old_db_event_logs(days="abc"), 0)
            self.assertEqual(remaining_logs(raw), {ancient})

        run(_go())

    def test_guild_scoped_prune_leaves_other_guild(self):
        db, raw = make_db()
        seed_log(raw, GUILD_A, 400)
        other = seed_log(raw, GUILD_B, 400)
        fresh = seed_log(raw, GUILD_A, 1)

        async def _go():
            deleted = await db.prune_old_db_event_logs(days=365, guild_id=GUILD_A)
            self.assertEqual(deleted, 1)
            self.assertEqual(remaining_logs(raw), {other, fresh})

        run(_go())


class TestStartupWiring(unittest.TestCase):
    def test_init_prunes_both_tables_in_ensure_schema_series(self):
        path = os.path.join(PROJECT_ROOT, "core", "database.py")
        with open(path, encoding="utf-8") as fh:
            source = fh.read()
        init_at = source.index("async def init(")
        flow_prune = source.index("prune_old_flow_executions", init_at)
        log_prune = source.index("prune_old_db_event_logs", init_at)
        ensure_analytics = source.index("await self._ensure_analytics_tables()", init_at)
        stats_prune = source.index("prune_old_channel_stats", init_at)
        # Logs prune sits with the executions prune (same startup
        # block); stats prune follows the analytics-table ensure so
        # a first-boot DB cannot error. Both inside init()'s
        # ensure_schema guard (request-path inits never prune).
        self.assertGreater(log_prune, flow_prune)
        self.assertGreater(stats_prune, ensure_analytics)
        init_block = source[init_at:log_prune]
        self.assertIn("if ensure_schema:", init_block)


if __name__ == "__main__":
    unittest.main()
