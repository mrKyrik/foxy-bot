"""Flow15 fresh-guild log-toggle defaults alignment (backend contract).

Persona P21 residual: a fresh guild could display every log switch as
``on`` in the web panel while no settings row said so. The GET payload
defaulted an absent ``db_log_settings`` row (and NULL toggle values) to
``"on"``, but every row-creation path used a bare
``INSERT OR IGNORE INTO ... (guild_id) VALUES (?)`` — no toggle value
was written, so a created row carried NULL toggles. Bot readers treat
NULL as off (``== 1`` / truthy checks in Events/*, ``log_db_event``'s
``!= 1`` suppression, ``f.db``'s ``row.get(col, 0)`` display), so the
panel showed on while Discord-side logging stayed off.

Canonical fresh-guild default pinned here: ON (1) for every toggle —
the same default ``_ensure_member_update_log_columns`` documents
("New columns default to 1 (on), like the other log toggles"),
``f.setup`` quick-setup materializes, and ``log_db_event`` assumes for
an absent row. The fix makes the value explicit in the INSERT column
list of every row-creation path (``INSERT OR IGNORE`` still never
overwrites an existing row, so an explicit user-off survives).

Contract per toggle, for every toggle in ``TOGGLE_COLUMNS``:
absent db row payload == created log_settings row == created
db_log_settings row == payload over the created rows.
"""

import os
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    sys.path.insert(0, _p)

os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ.setdefault("OWNER_ID", "123456789")

import dbtools  # noqa: E402,F401  (sets the test JWT_SECRET default)
from core.database import Database  # noqa: E402
from web.api import main as api_main  # noqa: E402

GUILD = "777888999000111222"
TOGGLES = list(api_main.TOGGLE_COLUMNS)

_INSERT_RE = re.compile(
    r"INSERT\s+OR\s+IGNORE\s+INTO\s+(\w+)\s*\(([^)]+)\)\s*VALUES\s*\(([^)]+)\)",
    re.IGNORECASE,
)
_UPDATE_RE = re.compile(
    r"UPDATE\s+(\w+)\s+SET\s+(\w+)\s*=\s*\?", re.IGNORECASE)


def apply_insert(store, sql, params):
    """Apply an INSERT OR IGNORE to ``store`` (table -> row dict).

    Simulates a schema with no toggle defaults: columns not listed in
    the INSERT land as None — exactly what a bare (guild_id) insert
    produces. Listed columns take their VALUES entry (``?`` consumes
    the next param, a bare number is that number).
    """
    m = _INSERT_RE.search(sql)
    if not m:
        return False
    table = m.group(1).lower()
    cols = [c.strip().lower() for c in m.group(2).split(",")]
    vals = [v.strip() for v in m.group(3).split(",")]
    store.setdefault(table, {})
    if store[table]:
        return True  # INSERT OR IGNORE: existing row untouched
    row = {tk: None for tk in TOGGLES}
    params_iter = iter(params or ())
    for col, val in zip(cols, vals):
        if val == "?":
            row[col] = next(params_iter, None)
        elif val.lower() == "null":
            row[col] = None
        else:
            try:
                row[col] = int(val)
            except ValueError:
                row[col] = val
    store[table] = row
    return True


def apply_update(store, sql, params):
    m = _UPDATE_RE.search(sql)
    if not m or not params:
        return False
    table, col = m.group(1).lower(), m.group(2).lower()
    if table in store and store[table]:
        store[table][col] = params[0]
    return True


# --------------------------------------------------------------- API fake

class _FakeCursor:
    def __init__(self, db):
        self._db = db
        self._kind = None

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        low = " ".join(str(sql).lower().split())
        if not apply_insert(self._db.store, sql, params) and \
                not apply_update(self._db.store, sql, params):
            if "from db_log_settings" in low:
                self._kind = "db"
            elif "from log_settings" in low:
                self._kind = "channels"
            elif "from private_voice_hubs" in low:
                self._kind = "pv"
            elif "from ticket_settings" in low:
                self._kind = "ticket"

    async def fetchone(self):
        if self._kind == "db":
            return self._db.store.get("db_log_settings") or None
        if self._kind == "channels":
            return self._db.store.get("log_settings") or None
        return None


class _FakeConn:
    def __init__(self, store=None):
        self.store = store if store is not None else {}
        self.executed = []

    def cursor(self):
        return _FakeCursor(self)

    async def commit(self):
        pass

    async def close(self):
        pass


def _factory(conn):
    async def _get(*a, **kw):
        return conn
    return _get


# ------------------------------------------------------------- core fake

class _CoreDB(Database):
    """Database stand-in: execute() applies inserts to an in-memory store."""

    def __init__(self):
        self.store = {}
        self.executed = []

    async def execute(self, query, *args):
        self.executed.append((query, args))
        apply_insert(self.store, query, args)
        apply_update(self.store, query, args)
        return None

    async def fetchone(self, query, *args):
        low = query.lower()
        if "from db_log_settings" in low:
            return self.store.get("db_log_settings") or None
        if "from log_settings" in low:
            return self.store.get("log_settings") or None
        return None


# ------------------------------------------------------------------ tests

class TestFreshGuildToggleDefaultsAlign(unittest.IsolatedAsyncioTestCase):

    async def test_absent_row_payload_is_all_on(self):
        """Baseline (already true): no db_log_settings row -> all on."""
        conn = _FakeConn()
        with patch.object(api_main, "get_db_connection", _factory(conn)):
            result = await api_main.get_log_settings(GUILD, _={})
        self.assertEqual(result["settings"], {tk: "on" for tk in TOGGLES})

    async def test_ensure_row_materializes_on_in_both_tables(self):
        """Guild-join / on_ready heal: created rows must SAY on (1).

        Reproduces P21: before the fix the bare insert left every
        toggle NULL, which bot ``== 1`` readers treat as off while
        the panel payload showed on.
        """
        db = _CoreDB()
        self.assertTrue(await db.ensure_log_settings_row(GUILD))
        # Idempotent: a repeat join/heal must not flip anything.
        self.assertTrue(await db.ensure_log_settings_row(GUILD))
        for table in ("log_settings", "db_log_settings"):
            row = db.store.get(table)
            self.assertIsNotNone(row, f"{table} row was not created")
            for tk in TOGGLES:
                self.assertEqual(row.get(tk), 1, f"{table}.{tk} != 1")

    async def test_payload_over_created_rows_matches_absent_payload(self):
        """Created-row payload == absent-row payload, per toggle."""
        db = _CoreDB()
        await db.ensure_log_settings_row(GUILD)
        conn = _FakeConn(store=db.store)
        with patch.object(api_main, "get_db_connection", _factory(conn)):
            created = await api_main.get_log_settings(GUILD, _={})
        conn2 = _FakeConn()
        with patch.object(api_main, "get_db_connection", _factory(conn2)):
            absent = await api_main.get_log_settings(GUILD, _={})
        self.assertEqual(created["settings"], absent["settings"])
        self.assertEqual(created["settings"], {tk: "on" for tk in TOGGLES})

    async def test_log_db_event_absent_row_insert_materializes_on(self):
        """First db event for a guild creates its db row: defaults on."""
        db = _CoreDB()
        await db.log_db_event(GUILD, "msg_delete", "msg_delete_on", "42",
                              {"text": "x"})
        row = db.store.get("db_log_settings")
        self.assertIsNotNone(row, "log_db_event did not create the db row")
        for tk in TOGGLES:
            self.assertEqual(row.get(tk), 1, f"db_log_settings.{tk} != 1")

    async def test_api_first_toggle_off_keeps_other_toggles_on(self):
        """Web POST on a fresh guild: rows created with on-defaults,
        only the toggled column flips."""
        conn = _FakeConn()
        update = api_main.LogSettingsUpdate(
            setting_name="msg_delete_on", state="off")
        with patch.object(api_main, "get_db_connection", _factory(conn)):
            await api_main.update_log_setting(GUILD, update, _={})
        for table in ("log_settings", "db_log_settings"):
            row = conn.store.get(table)
            self.assertIsNotNone(row, f"{table} row was not created")
            self.assertEqual(row.get("msg_delete_on"), 0, table)
            for tk in TOGGLES:
                if tk != "msg_delete_on":
                    self.assertEqual(row.get(tk), 1, f"{table}.{tk} != 1")

    async def test_api_first_channel_write_materializes_on(self):
        """Web channel POST on a fresh guild creates an on-default row."""
        conn = _FakeConn()
        update = api_main.ChannelSettingUpdate(
            column="msg_channel", channel_id="333444555666777888")
        with patch.object(api_main, "get_db_connection", _factory(conn)):
            await api_main.update_channel_setting(GUILD, update, _={})
        row = conn.store.get("log_settings")
        self.assertIsNotNone(row)
        for tk in TOGGLES:
            self.assertEqual(row.get(tk), 1, f"log_settings.{tk} != 1")

    async def test_existing_user_off_survives_ensure(self):
        """INSERT OR IGNORE semantics: an explicit off is never flipped
        back on by a later guild-join / on_ready heal."""
        db = _CoreDB()
        db.store["log_settings"] = {tk: 1 for tk in TOGGLES}
        db.store["log_settings"]["msg_delete_on"] = 0
        db.store["db_log_settings"] = {tk: 1 for tk in TOGGLES}
        db.store["db_log_settings"]["msg_delete_on"] = 0
        await db.ensure_log_settings_row(GUILD)
        self.assertEqual(db.store["log_settings"]["msg_delete_on"], 0)
        self.assertEqual(db.store["db_log_settings"]["msg_delete_on"], 0)


class TestToggleColumnListsAgree(unittest.TestCase):
    def test_core_and_api_toggle_lists_identical(self):
        from core.database import LOG_TOGGLE_COLUMNS
        self.assertEqual(list(LOG_TOGGLE_COLUMNS), TOGGLES)

    def test_dashboard_toggle_ids_match_backend(self):
        src = (Path(PROJECT_ROOT) / "web" / "dashboard" / "src" / "pages"
               / "SettingsPage.jsx").read_text(encoding="utf-8")
        dash_ids = re.findall(r"\{\s*id:\s*'(\w+_on)'", src)
        # SETTINGS_MAP entries only (first occurrence per id, in order).
        seen = list(dict.fromkeys(dash_ids))
        self.assertEqual(sorted(seen), sorted(TOGGLES))

    def test_no_bare_log_row_insert_remains_in_product_code(self):
        """Every creation path writes the toggle defaults explicitly;
        a bare (guild_id) insert would recreate the NULL mismatch."""
        bare = re.compile(
            r"INSERT\s+OR\s+IGNORE\s+INTO\s+(?:db_)?log_settings\s*"
            r"\(\s*guild_id\s*\)\s*VALUES\s*\(\s*\?\s*\)",
            re.IGNORECASE)
        files = [
            "core/database.py", "web/api/main.py", "main.py",
            "Commands/administration/settings.py",
            "Commands/administration/db_settings.py",
            "Commands/administration/setup.py",
        ]
        offenders = []
        for rel in files:
            text = (Path(PROJECT_ROOT) / rel).read_text(encoding="utf-8")
            if bare.search(text):
                offenders.append(rel)
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
