import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.database import Database  # noqa: E402


def _norm(sql: str) -> str:
    return " ".join(sql.split())


class TestTranslateMergeValues(unittest.TestCase):
    """INSERT OR REPLACE -> MERGE translation: balanced parentheses + literal awareness."""

    def setUp(self):
        self.db = Database()

    def translate(self, sql):
        return _norm(self.db._translate_query(sql))

    def test_plain_placeholders_regression(self):
        q = self.translate(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (?, ?, ?)"
        )
        self.assertIn(
            "SELECT :1 as user_id, :2 as guild_id, :3 as xp FROM DUAL", q
        )
        self.assertIn("MERGE INTO levels t", q)
        self.assertIn("WHEN MATCHED THEN UPDATE SET t.xp = s.xp", q)
        self.assertIn(
            "WHEN NOT MATCHED THEN INSERT (user_id, guild_id, xp) "
            "VALUES (s.user_id, s.guild_id, s.xp)",
            q,
        )

    def test_nested_function_value(self):
        # The old regex cut at the first ')': f(1, 2 as user_id ...
        q = self.translate(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (f(1,2), ?, ?)"
        )
        self.assertIn(
            "SELECT f(1,2) as user_id, :1 as guild_id, :2 as xp FROM DUAL", q
        )
        self.assertNotIn("2 as user_id", q)

    def test_nested_function_with_placeholder(self):
        q = self.translate(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (?, NVL(?, 0), COALESCE(?, ?, 7))"
        )
        self.assertIn(
            "SELECT :1 as user_id, NVL(:2, 0) as guild_id, "
            "COALESCE(:3, :4, 7) as xp FROM DUAL",
            q,
        )

    def test_doubly_nested_value(self):
        q = self.translate(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (?, ?, g(h(1,2), (3+4)))"
        )
        self.assertIn("g(h(1,2), (3+4)) as xp FROM DUAL", q)

    def test_scalar_subquery_value(self):
        q = self.translate(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (?, ?, (SELECT MAX(xp) FROM other_t))"
        )
        self.assertIn(
            ":1 as user_id, :2 as guild_id, "
            "(SELECT MAX(xp) FROM other_t) as xp FROM DUAL",
            q,
        )

    def test_literal_with_closing_paren(self):
        # A ')' inside a literal must not end the VALUES group
        q = self.translate(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (?, 'x)y', ?)"
        )
        self.assertIn(
            "SELECT :1 as user_id, 'x)y' as guild_id, :2 as xp FROM DUAL", q
        )

    def test_literal_with_open_paren_comma_and_question(self):
        # Parentheses/commas inside a literal do not split; '?' does not consume the counter
        q = self.translate(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (?, '(?,x)', ?)"
        )
        self.assertIn(
            "SELECT :1 as user_id, '(?,x)' as guild_id, :2 as xp FROM DUAL", q
        )

    def test_literal_with_escaped_quote_and_paren(self):
        q = self.translate(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (?, 'a'')b', ?)"
        )
        self.assertIn(
            "SELECT :1 as user_id, 'a'')b' as guild_id, :2 as xp FROM DUAL", q
        )

    def test_literal_with_comma_regression(self):
        q = self.translate(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (?, ?, 'a,b')"
        )
        self.assertIn("'a,b' as xp FROM DUAL", q)
        self.assertIn("MERGE INTO levels", q)

    def test_nested_function_and_literal_combined(self):
        q = self.translate(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (f('a)b', ?), ?, 'x(y')"
        )
        self.assertIn(
            "SELECT f('a)b', :1) as user_id, :2 as guild_id, "
            "'x(y' as xp FROM DUAL",
            q,
        )

    def test_unbalanced_values_falls_through_unchanged(self):
        src = (
            "INSERT OR REPLACE INTO levels (user_id, guild_id, xp) "
            "VALUES (f(1,2), ?"
        )
        q = self.translate(src)
        self.assertNotIn("MERGE INTO", q)
        # The branch is not applied; the later ? -> :n conversion still works
        self.assertIn("VALUES (f(1,2), :1", q)

    def test_trigger_inside_literal_ignored(self):
        src = "SELECT * FROM t WHERE note = 'INSERT OR REPLACE INTO x (a) VALUES (1)'"
        self.assertEqual(self.db._translate_query(src), src)

    def test_on_conflict_regression(self):
        q = self.translate(
            "INSERT INTO levels (user_id, guild_id, xp) VALUES (?, ?, ?) "
            "ON CONFLICT (user_id, guild_id) DO UPDATE SET xp = excluded.xp"
        )
        self.assertIn(
            "SELECT :1 as user_id, :2 as guild_id, :3 as xp FROM DUAL", q
        )
        self.assertIn("MERGE INTO levels t", q)
        self.assertIn("WHEN MATCHED THEN UPDATE SET xp = s.xp", q)

    def test_insert_or_ignore_regression(self):
        q = self.translate(
            "INSERT OR IGNORE INTO levels (user_id, guild_id) VALUES (?, ?)"
        )
        self.assertEqual(
            q,
            "BEGIN INSERT INTO levels (user_id, guild_id) VALUES (:1, :2); "
            "EXCEPTION WHEN DUP_VAL_ON_INDEX THEN NULL; END;",
        )


if __name__ == "__main__":
    unittest.main()
