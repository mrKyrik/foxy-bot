"""FIX-EMU-A1 contract tests: ``Database.execute()`` must return rowcount.

Root bug: ``Database.execute()`` returned ``None`` while
``Commands/economy.py`` reads ``res.rowcount`` at 13 sites after the UPDATE
already committed (``pay`` debited the sender and crashed before crediting
the recipient).

These tests drive the REAL ``core.database.Database.execute`` /
``fetchone`` / ``fetchall`` code path against a sqlite3-backed fake pool
(the fake only reverse-translates Oracle dialect back to sqlite — MERGE,
PL/SQL ``INSERT OR IGNORE`` blocks, ``:N`` placeholders, ``FETCH FIRST`` —
and mimics the oracledb closed-cursor rule: ``rowcount`` reads -1 after
close). No mock ``rowcount=1`` anywhere: every number asserted here comes
from sqlite itself through ``Database.execute``.
"""
import os
import re
import sqlite3
import sys
import unittest
from types import SimpleNamespace
from unittest import mock
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
for _p in (PROJECT_ROOT, TESTS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import Commands.economy as eco  # noqa: E402
from core.database import Database, ExecuteResult  # noqa: E402

GUILD = 999
AUTHOR = 111
TARGET = 222


# --------------------------------------------------------------------------
# sqlite-backed fake of the oracledb async pool surface Database uses
# --------------------------------------------------------------------------

def _split_top_level_commas(text):
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def _reverse_merge(query):
    m = re.search(
        r"MERGE\s+INTO\s+(\w+)\s+t\s+USING\s*\(\s*SELECT\s+(.+?)\s+FROM\s+DUAL\s*\)\s*s\s+"
        r"ON\s*\((.*?)\)\s*(?:WHEN\s+MATCHED\s+THEN\s+UPDATE\s+SET\s+(.*?)\s*)?"
        r"WHEN\s+NOT\s+MATCHED\s+THEN\s+INSERT\s*\((.*?)\)\s*VALUES\s*\((.*?)\)",
        query, re.IGNORECASE | re.DOTALL,
    )
    if not m:
        return query
    table, using, on_cond, upd, cols_inner, _vals = m.groups()
    expr_by_col = {}
    for item in _split_top_level_commas(using):
        mm = re.match(r"(?is)(.+?)\s+as\s+(\w+)$", item)
        if mm:
            expr_by_col[mm.group(2).strip().lower()] = mm.group(1).strip()
    cols = _split_top_level_commas(cols_inner)
    conflict = re.findall(r"t\.(\w+)\s*=", on_cond)
    values = ", ".join(expr_by_col[c.strip().lower()] for c in cols)
    base = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({values})"
    if upd and upd.strip():
        upd = re.sub(r"\bs\.", "excluded.", upd)
        upd = re.sub(r"\bt\.(\w+)(\s*=)", r"\1\2", upd)
        base += f" ON CONFLICT({', '.join(conflict)}) DO UPDATE SET {upd.strip()}"
    else:
        base += f" ON CONFLICT({', '.join(conflict)}) DO NOTHING"
    return base


def _oracle_to_sqlite(query):
    query = _reverse_merge(query)
    query = re.sub(
        r"(?is)BEGIN\s+(INSERT\s+INTO\s+.*?);\s*EXCEPTION[^;]*;\s*END;",
        lambda m: re.sub(r"(?i)^INSERT\s+INTO", "INSERT OR IGNORE INTO", m.group(1).strip()),
        query,
    )
    query = re.sub(r"(?i)\bFETCH\s+FIRST\s+(\d+)\s+ROWS\s+ONLY", r"LIMIT \1", query)
    query = re.sub(r"(?i)\bFETCH\s+FIRST\s+\?\s+ROWS\s+ONLY", "LIMIT ?", query)
    query = re.sub(r"(?i)\bSYSTIMESTAMP\b", "CURRENT_TIMESTAMP", query)
    query = re.sub(r":\d+", "?", query)
    return query


class _FakeCursor:
    """Wraps a sqlite3 cursor behind the oracledb async-cursor surface.

    Closed-cursor rule mirrors oracledb 4.x: after ``__aexit__``,
    ``rowcount`` reads -1 — so a late capture in ``Database.execute``
    would be caught by these tests.
    """

    def __init__(self, raw):
        self._cur = raw.cursor()
        self.rowfactory = None
        self._closed = False
        self.executed = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        self._closed = True
        self._cur.close()
        return False

    @property
    def rowcount(self):
        if self._closed:
            return -1
        return self._cur.rowcount

    @property
    def description(self):
        return self._cur.description

    async def execute(self, query, args=()):
        sql = _oracle_to_sqlite(query)
        self.executed.append(sql)
        self._cur.execute(sql, tuple(args or ()))
        return self

    async def executemany(self, query, data):
        sql = _oracle_to_sqlite(query)
        self._cur.executemany(sql, [tuple(d) for d in data])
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
        self.commits = 0

    def cursor(self):
        return _FakeCursor(self._raw)

    async def commit(self):
        self.commits += 1
        self._raw.commit()


class _Acquire:
    def __init__(self, conn):
        self._conn = conn

    async def __aenter__(self):
        return self._conn

    async def __aexit__(self, *exc):
        return False


class FakePool:
    """``async with pool.acquire() as conn`` surface over one sqlite3 conn."""

    def __init__(self, raw):
        self.raw = raw
        self.conn = _FakeConn(raw)

    def acquire(self):
        return _Acquire(self.conn)


SCHEMA = """
CREATE TABLE economy (
    user_id TEXT NOT NULL, guild_id TEXT NOT NULL,
    wallet INTEGER NOT NULL DEFAULT 0, bank INTEGER NOT NULL DEFAULT 0,
    daily_cooldown REAL, rob_cooldown REAL,
    padlock_active INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, guild_id)
);
CREATE TABLE economy_extras (
    user_id TEXT NOT NULL, guild_id TEXT NOT NULL,
    married_to TEXT, PRIMARY KEY (user_id, guild_id)
);
CREATE TABLE inventory (
    user_id TEXT NOT NULL, guild_id TEXT NOT NULL,
    item_id TEXT NOT NULL, quantity INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, guild_id, item_id)
);
CREATE TABLE user_preferences (
    user_id TEXT PRIMARY KEY, locale TEXT, locale_source TEXT, updated_at TEXT
);
CREATE TABLE guild_preferences (
    guild_id TEXT PRIMARY KEY, default_locale TEXT, updated_at TEXT
);
CREATE TABLE scratchpad (id INTEGER PRIMARY KEY, note TEXT);
"""


def make_sqlite_database():
    """Real ``Database`` whose pool is the sqlite fake. Returns (db, raw)."""
    raw = sqlite3.connect(":memory:")
    raw.executescript(SCHEMA)
    raw.commit()
    db = Database()
    db.pool = FakePool(raw)
    db._pool_open = True
    return db, raw


def seed_economy(raw, user_id, guild_id=GUILD, wallet=1000, bank=0, padlock_active=0):
    raw.execute(
        "INSERT INTO economy (user_id, guild_id, wallet, bank, padlock_active)"
        " VALUES (?, ?, ?, ?, ?)",
        (str(user_id), str(guild_id), wallet, bank, padlock_active),
    )
    raw.commit()


def seed_inventory(raw, user_id, item_id, quantity, guild_id=GUILD):
    raw.execute(
        "INSERT INTO inventory (user_id, guild_id, item_id, quantity) VALUES (?, ?, ?, ?)",
        (str(user_id), str(guild_id), item_id, quantity),
    )
    raw.commit()


def wallet_of(raw, user_id, guild_id=GUILD):
    row = raw.execute(
        "SELECT wallet, bank, padlock_active FROM economy WHERE user_id=? AND guild_id=?",
        (str(user_id), str(guild_id)),
    ).fetchone()
    return row  # (wallet, bank, padlock_active) or None


def qty_of(raw, user_id, item_id, guild_id=GUILD):
    row = raw.execute(
        "SELECT quantity FROM inventory WHERE user_id=? AND guild_id=? AND item_id=?",
        (str(user_id), str(guild_id), item_id),
    ).fetchone()
    return row[0] if row else 0


# --------------------------------------------------------------------------
# Direct Database.execute contract (sqlite driver)
# --------------------------------------------------------------------------

class TestExecuteRowcountSqlite(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db, self.raw = make_sqlite_database()

    async def test_update_hit_and_miss(self):
        seed_economy(self.raw, AUTHOR, wallet=500)
        hit = await self.db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            200, str(AUTHOR), str(GUILD), 200,
        )
        miss = await self.db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            9999, str(AUTHOR), str(GUILD), 9999,
        )
        self.assertIsInstance(hit, ExecuteResult)
        self.assertEqual((hit.rowcount, miss.rowcount), (1, 0))
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 300)

    async def test_insert_update_delete_rowcounts_defined(self):
        res = await self.db.execute(
            "INSERT INTO scratchpad (id, note) VALUES (?, ?)", 1, "a")
        self.assertEqual(res.rowcount, 1)
        res = await self.db.execute("UPDATE scratchpad SET note=? WHERE id=?", "b", 1)
        self.assertEqual(res.rowcount, 1)
        res = await self.db.execute("UPDATE scratchpad SET note=? WHERE id=?", "b", 99)
        self.assertEqual(res.rowcount, 0)
        res = await self.db.execute("DELETE FROM scratchpad WHERE id=?", 99)
        self.assertEqual(res.rowcount, 0)
        res = await self.db.execute("DELETE FROM scratchpad WHERE id=?", 1)
        self.assertEqual(res.rowcount, 1)

    async def test_upsert_on_conflict_rowcount(self):
        seed_inventory(self.raw, AUTHOR, "common_fish", 1)
        res = await self.db.execute(
            "INSERT INTO inventory (user_id, guild_id, item_id, quantity)"
            " VALUES (?, ?, ?, ?) ON CONFLICT(user_id, guild_id, item_id)"
            " DO UPDATE SET quantity=quantity + excluded.quantity",
            str(AUTHOR), str(GUILD), "common_fish", 2,
        )
        self.assertEqual(res.rowcount, 1)
        self.assertEqual(qty_of(self.raw, AUTHOR, "common_fish"), 3)

    async def test_executemany_rowcount(self):
        res = await self.db.executemany(
            "INSERT INTO scratchpad (id, note) VALUES (?, ?)",
            [(1, "a"), (2, "b"), (3, "c")],
        )
        self.assertEqual(res.rowcount, 3)

    async def test_result_survives_cursor_close(self):
        # FakeCursor.rowcount reads -1 once closed (oracledb rule); the
        # returned object must already hold the pre-close value.
        seed_economy(self.raw, AUTHOR, wallet=500)
        res = await self.db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            100, str(AUTHOR), str(GUILD), 100,
        )
        self.assertEqual(res.rowcount, 1)


# --------------------------------------------------------------------------
# Oracle-thin shaped fake: capture must happen before close AND commit
# --------------------------------------------------------------------------

class _OracleShapeCursor:
    def __init__(self, affected):
        self._affected = affected
        self._closed = False
        self.reads_before_commit = []
        self.committed = False

    @property
    def rowcount(self):
        # oracledb 4.x: -1 when closed; also -1 after commit in this fake
        # to prove Database reads it pre-commit (stricter than real driver).
        if self._closed or self.committed:
            return -1
        return self._affected

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        self._closed = True
        return False

    async def execute(self, query, args=()):
        return self


class _OracleShapeConn:
    def __init__(self, cursor):
        self._cursor = cursor

    def cursor(self):
        return self._cursor

    async def commit(self):
        self._cursor.committed = True


class _OracleShapePool:
    def __init__(self, conn):
        self._conn = conn

    def acquire(self):
        outer = self

        class _Acq:
            async def __aenter__(self):
                return outer._conn

            async def __aexit__(self, *exc):
                return False

        return _Acq()


class TestExecuteRowcountOracleShape(unittest.IsolatedAsyncioTestCase):
    async def test_rowcount_captured_before_commit_and_close(self):
        cursor = _OracleShapeCursor(affected=1)
        db = Database()
        db.pool = _OracleShapePool(_OracleShapeConn(cursor))
        res = await db.execute(
            "UPDATE economy SET wallet=wallet-? WHERE user_id=? AND guild_id=? AND wallet >= ?",
            100, "111", "999", 100,
        )
        self.assertTrue(cursor.committed)          # commit still happened
        self.assertEqual(res.rowcount, 1)          # not the closed -1

    async def test_zero_affected_passes_through(self):
        cursor = _OracleShapeCursor(affected=0)
        db = Database()
        db.pool = _OracleShapePool(_OracleShapeConn(cursor))
        res = await db.execute("DELETE FROM t WHERE id=?", 1)
        self.assertEqual(res.rowcount, 0)


# --------------------------------------------------------------------------
# Economy paths through the REAL Database.execute (the 13 rowcount sites)
# --------------------------------------------------------------------------

def make_ctx(bot, author_id=AUTHOR, guild_id=GUILD, target_id=None):
    msg = SimpleNamespace(edit=AsyncMock())
    author = SimpleNamespace(
        id=author_id, bot=False, mention=f"<@{author_id}>",
        display_name="Player", name="player", display_avatar=None, avatar=None,
    )
    ctx = SimpleNamespace(
        interaction=None,
        guild=SimpleNamespace(id=guild_id),
        author=author,
        channel=SimpleNamespace(id=555),
        bot=bot,
        send=AsyncMock(return_value=msg),
    )
    ctx._msg = msg
    return ctx


def make_member(user_id):
    return SimpleNamespace(
        id=user_id, bot=False, mention=f"<@{user_id}>",
        display_name="Target", name="target", display_avatar=None, avatar=None,
    )


class TestEconomyRealExecutePaths(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db, self.raw = make_sqlite_database()
        self.bot = SimpleNamespace(
            db=self.db,
            wait_for=AsyncMock(return_value=SimpleNamespace(
                content="stand",
                author=SimpleNamespace(id=AUTHOR),
                channel=SimpleNamespace(id=555),
            )),
        )
        self.cog = eco.Economy(self.bot)

    # -- buy / sell helpers (sites :594, :619) -------------------------------

    async def test_buy_stackable_ok(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        code, data = await self.cog.execute_buy(GUILD, AUTHOR, "scratch_card")
        self.assertEqual(code, "ok")
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 800)
        self.assertEqual(qty_of(self.raw, AUTHOR, "scratch_card"), 1)

    async def test_buy_non_stackable_ok_then_owned(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        code, _ = await self.cog.execute_buy(GUILD, AUTHOR, "fishing_rod")
        self.assertEqual(code, "ok")
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 500)
        self.assertEqual(qty_of(self.raw, AUTHOR, "fishing_rod"), 1)
        code, _ = await self.cog.execute_buy(GUILD, AUTHOR, "fishing_rod")
        self.assertEqual(code, "owned")
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 500)

    async def test_buy_insufficient_branch_unchanged(self):
        seed_economy(self.raw, AUTHOR, wallet=100)
        code, data = await self.cog.execute_buy(GUILD, AUTHOR, "fishing_rod")
        self.assertEqual(code, "insufficient")
        self.assertEqual(data["wallet"], 100)
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 100)
        self.assertEqual(qty_of(self.raw, AUTHOR, "fishing_rod"), 0)

    async def test_sell_ok(self):
        seed_economy(self.raw, AUTHOR, wallet=0)
        seed_inventory(self.raw, AUTHOR, "common_fish", 3)
        code, data = await self.cog.execute_sell(GUILD, AUTHOR, "common_fish", "2")
        self.assertEqual(code, "ok")
        self.assertEqual(data["earnings"], 100)
        self.assertEqual(qty_of(self.raw, AUTHOR, "common_fish"), 1)
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 100)

    # -- deposit / withdraw (sites :944, :1013) ------------------------------

    async def test_deposit_ok_and_insufficient(self):
        seed_economy(self.raw, AUTHOR, wallet=1000, bank=100)
        ctx = make_ctx(self.bot)
        await eco.Economy.deposit.callback(self.cog, ctx, "300")
        self.assertEqual(wallet_of(self.raw, AUTHOR)[:2], (700, 400))
        ctx = make_ctx(self.bot)
        await eco.Economy.deposit.callback(self.cog, ctx, "9999")
        self.assertEqual(wallet_of(self.raw, AUTHOR)[:2], (700, 400))

    async def test_withdraw_ok_and_insufficient(self):
        seed_economy(self.raw, AUTHOR, wallet=1000, bank=500)
        ctx = make_ctx(self.bot)
        await eco.Economy.withdraw.callback(self.cog, ctx, "200")
        self.assertEqual(wallet_of(self.raw, AUTHOR)[:2], (1200, 300))
        ctx = make_ctx(self.bot)
        await eco.Economy.withdraw.callback(self.cog, ctx, "9999")
        self.assertEqual(wallet_of(self.raw, AUTHOR)[:2], (1200, 300))

    # -- gambling (sites :1718 slots, :1838 gamble, :1913 roulette,
    #    :1994 blackjack, :2303 scratch) --------------------------------------

    async def test_slots_win_and_insufficient(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        with mock.patch.object(eco.random, "choice", return_value="🍋"), \
                mock.patch.object(eco.asyncio, "sleep", AsyncMock()):
            await eco.Economy.slots.callback(self.cog, make_ctx(self.bot), "100")
        # triple lemon: -100 bet + 300 winnings
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 1200)
        seed_economy(self.raw, AUTHOR + 1, wallet=50)
        await eco.Economy.slots.callback(
            self.cog, make_ctx(self.bot, author_id=AUTHOR + 1), "100")
        self.assertEqual(wallet_of(self.raw, AUTHOR + 1)[0], 50)

    async def test_gamble_coinflip_win_and_insufficient(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        with mock.patch.object(eco.random, "choice", return_value="heads"), \
                mock.patch.object(eco.asyncio, "sleep", AsyncMock()):
            await eco.Economy.gamble.callback(self.cog, make_ctx(self.bot), "heads", "100")
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 1100)
        seed_economy(self.raw, AUTHOR + 1, wallet=50)
        await eco.Economy.gamble.callback(
            self.cog, make_ctx(self.bot, author_id=AUTHOR + 1), "heads", "100")
        self.assertEqual(wallet_of(self.raw, AUTHOR + 1)[0], 50)

    async def test_roulette_win_and_insufficient(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        with mock.patch.object(eco.random, "randint", return_value=7), \
                mock.patch.object(eco.asyncio, "sleep", AsyncMock()):
            await eco.Economy.roulette.callback(self.cog, make_ctx(self.bot), "red", "100")
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 1100)
        seed_economy(self.raw, AUTHOR + 1, wallet=50)
        await eco.Economy.roulette.callback(
            self.cog, make_ctx(self.bot, author_id=AUTHOR + 1), "red", "100")
        self.assertEqual(wallet_of(self.raw, AUTHOR + 1)[0], 50)

    async def test_blackjack_natural_and_insufficient(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        # Unshuffled deck pops A♣ K♣ -> player natural 21, early-return win.
        with mock.patch.object(eco.random, "shuffle", lambda deck: None):
            await eco.Economy.blackjack.callback(self.cog, make_ctx(self.bot), "100")
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 1150)
        seed_economy(self.raw, AUTHOR + 1, wallet=50)
        await eco.Economy.blackjack.callback(
            self.cog, make_ctx(self.bot, author_id=AUTHOR + 1), "100")
        self.assertEqual(wallet_of(self.raw, AUTHOR + 1)[0], 50)

    async def test_scratch_paid_card_and_insufficient(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        with mock.patch.object(eco.random, "random", return_value=0.5), \
                mock.patch.object(eco.random, "randint", return_value=300):
            await eco.Economy.scratch.callback(self.cog, make_ctx(self.bot))
        # -200 card + 300 payout
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 1100)
        seed_economy(self.raw, AUTHOR + 1, wallet=100)
        await eco.Economy.scratch.callback(
            self.cog, make_ctx(self.bot, author_id=AUTHOR + 1))
        self.assertEqual(wallet_of(self.raw, AUTHOR + 1)[0], 100)

    # -- rob (sites :2429 padlock, :2448 success, :2473 caught) --------------

    async def test_rob_padlock_branch(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        seed_economy(self.raw, TARGET, wallet=1000, padlock_active=1)
        with mock.patch.object(eco.random, "randint", return_value=200):
            await eco.Economy.rob.callback(
                self.cog, make_ctx(self.bot), make_member(TARGET))
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 800)
        self.assertEqual(wallet_of(self.raw, TARGET), (1200, 0, 0))

    async def test_rob_success_branch(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        seed_economy(self.raw, TARGET, wallet=1000)
        with mock.patch.object(eco.random, "random", return_value=0.1), \
                mock.patch.object(eco.random, "randint", return_value=20):
            await eco.Economy.rob.callback(
                self.cog, make_ctx(self.bot), make_member(TARGET))
        self.assertEqual(wallet_of(self.raw, TARGET)[0], 800)
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 1200)

    async def test_rob_caught_branch(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        seed_economy(self.raw, TARGET, wallet=1000)
        with mock.patch.object(eco.random, "random", return_value=0.9):
            await eco.Economy.rob.callback(
                self.cog, make_ctx(self.bot), make_member(TARGET))
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 900)
        self.assertEqual(wallet_of(self.raw, TARGET)[0], 1100)

    # -- pay (site :2523; the money-vanishing sev-1 path) ---------------------

    async def test_pay_credits_recipient(self):
        seed_economy(self.raw, AUTHOR, wallet=1000)
        seed_economy(self.raw, TARGET, wallet=500)
        await eco.Economy.pay.callback(
            self.cog, make_ctx(self.bot), make_member(TARGET), 300)
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 700)
        self.assertEqual(wallet_of(self.raw, TARGET)[0], 800)

    async def test_pay_insufficient_keeps_both_balances(self):
        seed_economy(self.raw, AUTHOR, wallet=100)
        seed_economy(self.raw, TARGET, wallet=500)
        await eco.Economy.pay.callback(
            self.cog, make_ctx(self.bot), make_member(TARGET), 300)
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 100)
        self.assertEqual(wallet_of(self.raw, TARGET)[0], 500)

    # -- pay amount validation text (FIX-R3-A1 / R3-04) ------------------------

    async def test_pay_nonpositive_amount_names_amount_field(self):
        # A valid member with -5/0 must get the field-specific invalid-amount
        # error (deposit/withdraw shape), never the missing-parameter embed,
        # and no money may move.
        import json as _json
        with open(os.path.join(PROJECT_ROOT, "locales", "en.json"),
                  encoding="utf-8") as fh:
            eco_loc = _json.load(fh)["economy"]
        seed_economy(self.raw, AUTHOR, wallet=1000)
        seed_economy(self.raw, TARGET, wallet=500)
        for bad in (-5, 0):
            ctx = make_ctx(self.bot)
            await eco.Economy.pay.callback(
                self.cog, ctx, make_member(TARGET), bad)
            embed = ctx.send.call_args.kwargs["embed"]
            self.assertIn(eco_loc["title_invalid_amount"], embed.title)
            self.assertEqual(embed.description,
                             eco_loc["pay_invalid_amount_body"])
            self.assertNotIn(eco_loc["title_missing_param"], embed.title)
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 1000)
        self.assertEqual(wallet_of(self.raw, TARGET)[0], 500)

    async def test_pay_missing_params_keep_missing_param_embed(self):
        # Missing member and/or missing amount keep the pre-existing
        # missing-parameter embed unchanged.
        import json as _json
        with open(os.path.join(PROJECT_ROOT, "locales", "en.json"),
                  encoding="utf-8") as fh:
            eco_loc = _json.load(fh)["economy"]
        seed_economy(self.raw, AUTHOR, wallet=1000)
        seed_economy(self.raw, TARGET, wallet=500)
        for member, amount in ((make_member(TARGET), None), (None, 10),
                               (None, None)):
            ctx = make_ctx(self.bot)
            await eco.Economy.pay.callback(self.cog, ctx, member, amount)
            embed = ctx.send.call_args.kwargs["embed"]
            self.assertIn(eco_loc["title_missing_param"], embed.title)
            self.assertEqual(embed.description,
                             eco_loc["pay_missing_usage"])
        self.assertEqual(wallet_of(self.raw, AUTHOR)[0], 1000)
        self.assertEqual(wallet_of(self.raw, TARGET)[0], 500)


if __name__ == "__main__":
    unittest.main()
