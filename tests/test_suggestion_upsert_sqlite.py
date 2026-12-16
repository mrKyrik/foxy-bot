"""Suggestion-config column-wipe regression (real SQLite).

Both writers (web/api/main.py, Commands/suggestions.py) used to run
single-column INSERT OR REPLACE statements. Under SQLite REPLACE
semantics the second write deletes and re-inserts the row, nulling the
sibling column (Oracle MERGE masked it in prod; fake DBs masked it in
tests). The statements extracted here are taken from the actual
sources, so reverting either writer to INSERT OR REPLACE fails this.
"""
import base64
import os
import re
import sqlite3
import sys
import unittest

os.environ.setdefault("JWT_SECRET", "suggestion-upsert-unit-test-secret")
os.environ.setdefault("TOKEN_ENCRYPTION_KEY", base64.b64encode(b"\x01" * 32).decode())

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from web.api import main as api_main  # noqa: E402

GUILD = "999888777"
BOARD = "123456789012345678"
LOG = "123456789012345679"


def _extract_upsert(source_path, column):
    text = open(source_path, encoding="utf-8").read()
    m = re.search(
        r"INSERT INTO suggestion_config \(guild_id, " + column +
        r"\) VALUES \(\?, \?\) ON CONFLICT\(guild_id\) DO UPDATE SET " +
        column + r"=excluded\." + column, text)
    assert m, f"no ON CONFLICT upsert for {column} in {source_path}"
    return m.group(0)


class TestSuggestionUpsertRealSqlite(unittest.TestCase):
    def _db(self):
        conn = sqlite3.connect(":memory:")
        conn.execute(
            "CREATE TABLE suggestion_config "
            "(guild_id TEXT PRIMARY KEY, channel_id TEXT, log_channel_id TEXT)")
        return conn

    def _apply(self, conn, board_sql, log_sql, order):
        seq = [(board_sql, BOARD), (log_sql, LOG)] if order == "board-first" else [(log_sql, LOG), (board_sql, BOARD)]
        for sql, value in seq:
            conn.execute(sql, (GUILD, value))
        return conn.execute(
            "SELECT channel_id, log_channel_id FROM suggestion_config WHERE guild_id = ?",
            (GUILD,)).fetchone()

    def test_api_and_cog_upserts_preserve_sibling_column(self):
        pairs = {
            "api": (api_main.SUGGESTION_CHANNEL_UPSERT, api_main.SUGGESTION_LOG_CHANNEL_UPSERT),
            "cog": (
                _extract_upsert(os.path.join(PROJECT_ROOT, "Commands", "suggestions.py"), "channel_id"),
                _extract_upsert(os.path.join(PROJECT_ROOT, "Commands", "suggestions.py"), "log_channel_id"),
            ),
        }
        for name, (board_sql, log_sql) in pairs.items():
            for order in ("board-first", "log-first"):
                with self.subTest(writer=name, order=order):
                    row = self._apply(self._db(), board_sql, log_sql, order)
                    self.assertEqual(row, (BOARD, LOG))

    def test_api_sources_have_no_insert_or_replace_for_suggestion_config(self):
        for rel in (os.path.join("web", "api", "main.py"), os.path.join("Commands", "suggestions.py")):
            text = open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8").read()
            self.assertNotRegex(
                text, r"INSERT OR REPLACE INTO suggestion_config",
                f"{rel} still uses INSERT OR REPLACE for suggestion_config")


if __name__ == "__main__":
    unittest.main()
