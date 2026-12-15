"""Flow-execution retention pin tests (FLOW12-EXEC-RETAIN).

Audit verdict being pinned: ``flow_executions`` grew append-only --
``record_flow_execution`` was the sole writer and no DELETE /
prune / rotation existed anywhere. The retention added here is a
startup prune in the DB layer: ``Database.prune_old_flow_executions``
deletes rows older than ``FLOW_EXECUTION_RETENTION_DAYS`` (default
90; 0 = off/unlimited), called from ``Database.init`` right after
``_ensure_flow_tables`` (the startup _ensure series). No schema
change: DELETE only, optionally guild-scoped.

Tests drive the REAL ``core.database.Database`` execute path against
a sqlite3-backed fake pool (same harness shape as
test_db_execute_rowcount_contract), extended to reverse-translate
the ``SYSTIMESTAMP - NUMTODSINTERVAL`` window used by the prune.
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

from core.database import Database, flow_execution_retention_days  # noqa: E402

GUILD_A = "910000000000000021"
GUILD_B = "910000000000000022"


def run(coro):
    return asyncio.run(coro)


def _oracle_to_sqlite(query):
    # Retention window first (before SYSTIMESTAMP / :N rewrites):
    # SYSTIMESTAMP - NUMTODSINTERVAL(:1, 'DAY') -> sqlite datetime.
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
CREATE TABLE flow_executions (
    execution_id VARCHAR(40) NOT NULL,
    guild_id VARCHAR(20) NOT NULL,
    rule_id VARCHAR(40),
    outcome VARCHAR(32) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    PRIMARY KEY (execution_id)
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


def seed(raw, execution_id, guild_id, days_ago):
    stamp = (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime(
        "%Y-%m-%d %H:%M:%S")
    raw.execute(
        "INSERT INTO flow_executions (execution_id, guild_id, rule_id,"
        " outcome, created_at) VALUES (?, ?, 'r1', 'executed', ?)",
        (execution_id, guild_id, stamp),
    )
    raw.commit()


def remaining_ids(raw):
    return {r[0] for r in raw.execute("SELECT execution_id FROM flow_executions")}


class TestRetentionEnv(unittest.TestCase):
    def test_default_90_when_unset_or_invalid(self):
        self.assertEqual(flow_execution_retention_days({}), 90)
        self.assertEqual(
            flow_execution_retention_days({"FLOW_EXECUTION_RETENTION_DAYS": "abc"}), 90)
        self.assertEqual(
            flow_execution_retention_days({"FLOW_EXECUTION_RETENTION_DAYS": ""}), 90)

    def test_explicit_values_and_off(self):
        self.assertEqual(
            flow_execution_retention_days({"FLOW_EXECUTION_RETENTION_DAYS": "30"}), 30)
        self.assertEqual(
            flow_execution_retention_days({"FLOW_EXECUTION_RETENTION_DAYS": "0"}), 0)
        self.assertEqual(
            flow_execution_retention_days({"FLOW_EXECUTION_RETENTION_DAYS": "-5"}), 0)


class TestPruneOldFlowExecutions(unittest.TestCase):
    def test_old_row_pruned_fresh_kept(self):
        db, raw = make_db()
        seed(raw, "old-a", GUILD_A, 100)
        seed(raw, "fresh-a", GUILD_A, 1)

        async def _go():
            deleted = await db.prune_old_flow_executions(days=90)
            self.assertEqual(deleted, 1)
            self.assertEqual(remaining_ids(raw), {"fresh-a"})

        run(_go())

    def test_default_env_window_applies_when_days_omitted(self):
        db, raw = make_db()
        seed(raw, "old-a", GUILD_A, 40)
        seed(raw, "fresh-a", GUILD_A, 10)

        async def _go():
            with patch.dict(os.environ, {"FLOW_EXECUTION_RETENTION_DAYS": "30"}):
                deleted = await db.prune_old_flow_executions()
            self.assertEqual(deleted, 1)
            self.assertEqual(remaining_ids(raw), {"fresh-a"})

        run(_go())

    def test_disabled_at_zero_keeps_everything(self):
        db, raw = make_db()
        seed(raw, "ancient-a", GUILD_A, 1000)

        async def _go():
            with patch.dict(os.environ, {"FLOW_EXECUTION_RETENTION_DAYS": "0"}):
                self.assertEqual(await db.prune_old_flow_executions(), 0)
            self.assertEqual(await db.prune_old_flow_executions(days=0), 0)
            self.assertEqual(remaining_ids(raw), {"ancient-a"})

        run(_go())

    def test_guild_isolation_scoped_prune_leaves_other_guild(self):
        db, raw = make_db()
        seed(raw, "old-a", GUILD_A, 100)
        seed(raw, "old-b", GUILD_B, 100)
        seed(raw, "fresh-a", GUILD_A, 1)

        async def _go():
            deleted = await db.prune_old_flow_executions(days=90, guild_id=GUILD_A)
            self.assertEqual(deleted, 1)
            # Other guild's equally-old row and A's fresh row survive.
            self.assertEqual(remaining_ids(raw), {"old-b", "fresh-a"})

        run(_go())

    def test_global_prune_covers_all_guilds(self):
        db, raw = make_db()
        seed(raw, "old-a", GUILD_A, 100)
        seed(raw, "old-b", GUILD_B, 100)
        seed(raw, "fresh-b", GUILD_B, 2)

        async def _go():
            deleted = await db.prune_old_flow_executions(days=90)
            self.assertEqual(deleted, 2)
            self.assertEqual(remaining_ids(raw), {"fresh-b"})

        run(_go())


class TestStartupWiring(unittest.TestCase):
    def test_init_prunes_after_ensuring_flow_tables(self):
        path = os.path.join(PROJECT_ROOT, "core", "database.py")
        with open(path, encoding="utf-8") as fh:
            source = fh.read()
        ensure_at = source.index("await self._ensure_flow_tables()")
        prune_at = source.index("prune_old_flow_executions")
        self.assertGreater(prune_at, ensure_at)
        # The startup call must be inside init()'s ensure_schema block
        # (request-path inits run ensure_schema=False and never prune).
        init_block = source[source.index("async def init("):prune_at]
        self.assertIn("if ensure_schema:", init_block)


if __name__ == "__main__":
    unittest.main()
