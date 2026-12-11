import asyncio
import os
import sys
import time
import unittest
from datetime import datetime, timezone

# Add project root to path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (test JWT_SECRET varsayılanını import'tan önce kurar)
from core.database import Database, DBRow  # noqa: E402
from web.api.main import get_db_connection, shared_db  # noqa: E402

class TestBackendOracle(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Create a single event loop for all async tests to maintain Oracle Pool binding
        cls.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(cls.loop)
        # Bu sınıf canlı DB'ye ihtiyaç duyar; DB yoksa tüm sınıf net bir sebeple atlanır.
        cls.loop.run_until_complete(dbtools.ensure_pool(require=True))

    @classmethod
    def tearDownClass(cls):
        try:
            cls.loop.run_until_complete(dbtools.close_pool())
        finally:
            cls.loop.close()

    def test_01_dbrow_case_insensitivity(self):
        """Test that DBRow allows accessing columns case-insensitively and via index."""
        row = DBRow(["col_a", "COL_B", "Col_C"], [10, "hello", True])
        self.assertEqual(row["col_a"], 10)
        self.assertEqual(row["COL_A"], 10)
        self.assertEqual(row["col_b"], "hello")
        self.assertEqual(row["COL_B"], "hello")
        self.assertEqual(row[0], 10)
        self.assertEqual(row[1], "hello")
        self.assertEqual(row.get("COL_C"), True)
        self.assertEqual(row.get("col_c"), True)
        self.assertEqual(row.get("Col_C"), True)
        self.assertEqual(row.get("non_existing", "default"), "default")
        self.assertTrue("col_a" in row)
        self.assertTrue("COL_A" in row)
        self.assertTrue("Col_C" in row)

    def test_01b_dbrow_iter_dict_contract(self):
        """__iter__ dict anahtar sözleşmesi: list(row) anahtar verir, değerler
        values()/indeks/anahtar erişiminde kalır; dict(row)/json bozulmaz."""
        import json

        row = DBRow(["A", "B"], [1, 2])
        # Anahtar iterasyonu (kolonlar lowercase normalize edilir)
        self.assertEqual(list(row), ["a", "b"])
        self.assertEqual([k for k in row], ["a", "b"])
        self.assertEqual(list(row.keys()), ["a", "b"])
        self.assertEqual(list(row.values()), [1, 2])
        # Unpack artık değer değil anahtar bağlar (dict sözleşmesi)
        ka, kb = row
        self.assertEqual((ka, kb), ("a", "b"))

        # dict(row) / {**row} / json davranışı değişmez
        self.assertEqual(dict(row), {"a": 1, "b": 2})
        self.assertEqual({**row}, {"a": 1, "b": 2})
        self.assertEqual(json.loads(json.dumps(row)), {"a": 1, "b": 2})

        # İndeks / get / in davranışı değişmez
        self.assertEqual(row[0], 1)
        self.assertEqual(row[1], 2)
        self.assertEqual(row.get("A"), 1)
        self.assertEqual(row.get("b"), 2)
        self.assertTrue("A" in row)
        self.assertTrue("b" in row)
        self.assertFalse(1 in row)

        # fetchall benzeri çok satırlı kullanım: anahtar erişimiyle unpack
        rows = [DBRow(["A", "B"], [1, 2]), DBRow(["A", "B"], [3, 4])]
        pairs = [(r["A"], r["B"]) for r in rows]
        self.assertEqual(pairs, [(1, 2), (3, 4)])
        for r in rows:
            self.assertEqual([r[k] for k in r], list(r.values()))

    def test_02_query_translation(self):
        """Test SQL query translation from SQLite syntax to Oracle SQL syntax."""
        db = shared_db
        # LIMIT conversion
        q1 = db._translate_query("SELECT * FROM test LIMIT 10")
        self.assertIn("FETCH FIRST 10 ROWS ONLY", q1)

        # LEVEL quoting
        q2 = db._translate_query("SELECT level FROM test")
        self.assertIn('"LEVEL"', q2)

        # Parameter substitution (? to :1, :2)
        q3 = db._translate_query("SELECT * FROM test WHERE a = ? AND b = ?")
        self.assertIn(":1", q3)
        self.assertIn(":2", q3)

    def test_03_connection_lifecycle_and_context_manager(self):
        """Test that async with get_db_connection acquires and properly releases connection."""
        async def _run():
            async with await get_db_connection() as conn:
                self.assertIsNotNone(conn)
                self.assertIsNotNone(conn.conn)
                
                # Simple ping
                res = await conn.fetchone("SELECT 1 as num FROM DUAL")
                self.assertIsNotNone(res)
                self.assertEqual(res["num"], 1)

            # After exiting context manager, connection MUST be released
            self.assertIsNone(conn.conn)

        self.loop.run_until_complete(_run())

    def test_04_connection_release_on_exception(self):
        """Test that an exception inside async with block does NOT leak connection."""
        async def _run():
            try:
                async with await get_db_connection() as conn:
                    self.assertIsNotNone(conn.conn)
                    raise ValueError("Simulated unexpected endpoint crash")
            except ValueError:
                pass

            self.assertIsNone(conn.conn)

        self.loop.run_until_complete(_run())

    def test_05_cursor_cleanup_on_connection_close(self):
        """Test that all open cursors are automatically closed when connection closes."""
        async def _run():
            async with await get_db_connection() as conn:
                cur1 = conn.cursor()
                cur2 = conn.cursor()
                self.assertEqual(len(conn._open_cursors), 2)
                await cur1.execute("SELECT 1 FROM DUAL")
                await cur2.execute("SELECT 2 FROM DUAL")

            # Cursors must be cleaned up
            self.assertEqual(len(conn._open_cursors), 0)

        self.loop.run_until_complete(_run())

    def test_06_logs_query_performance_and_indexes(self):
        """Test that logs queries use indexes and return quickly without hanging."""
        async def _run():
            async with await get_db_connection() as conn:
                cursor = conn.cursor()
                test_guild = "123456789012345678"
                query = """
                    SELECT log_id, event_type, timestamp
                    FROM db_event_logs
                    WHERE guild_id = :1
                    ORDER BY timestamp DESC NULLS LAST
                    FETCH FIRST 100 ROWS ONLY
                    """
                # Isınma turu: ilk sorgu ağ/TLS el sıkışma maliyetini taşımasın,
                # ölçüm gerçek sorgu süresini göstersin.
                await cursor.execute(query, (test_guild,))
                await cursor.fetchall()

                t0 = time.perf_counter()
                await cursor.execute(query, (test_guild,))
                rows = await cursor.fetchall()
                duration = time.perf_counter() - t0

                # Eşik, uzak (bulut) Oracle gecikmesini de kapsayacak şekilde 2 sn;
                # indexsiz/tam tarama bu tabloda bunun çok üzerine çıkar.
                self.assertLess(duration, 2.0, f"logs sorgusu {duration:.2f}s sürdü")
                self.assertIsInstance(rows, list)

        self.loop.run_until_complete(_run())

class TestTranslateQueryLiteralProtection(unittest.TestCase):
    """Saf unit testler: _translate_query string literal'ları korumalı (DB gerektirmez)."""

    def setUp(self):
        self.db = Database()

    def test_literal_question_mark_not_counted(self):
        q = self.db._translate_query(
            "SELECT * FROM t WHERE note LIKE '%?%' AND a = ? AND b = ?"
        )
        self.assertEqual(
            q,
            "SELECT * FROM t WHERE note LIKE '%?%' AND a = :1 AND b = :2",
        )

    def test_literal_level_preserved_bare_level_quoted(self):
        q = self.db._translate_query(
            "SELECT level FROM t WHERE note = 'level' AND x LIKE '%level%'"
        )
        self.assertEqual(
            q,
            "SELECT \"LEVEL\" FROM t WHERE note = 'level' AND x LIKE '%level%'",
        )

    def test_literal_limit_preserved_real_limit_converted(self):
        q = self.db._translate_query(
            "SELECT * FROM t WHERE note = 'LIMIT 10' LIMIT 5"
        )
        self.assertEqual(
            q,
            "SELECT * FROM t WHERE note = 'LIMIT 10' FETCH FIRST 5 ROWS ONLY",
        )

    def test_escaped_quote_literal(self):
        q = self.db._translate_query(
            "SELECT * FROM t WHERE name = 'O''Brien ? level' AND a = ?"
        )
        self.assertEqual(
            q,
            "SELECT * FROM t WHERE name = 'O''Brien ? level' AND a = :1",
        )

    def test_double_quoted_identifier_untouched(self):
        q = self.db._translate_query('SELECT "LEVEL" FROM t WHERE level = ?')
        self.assertEqual(q, 'SELECT "LEVEL" FROM t WHERE "LEVEL" = :1')

    def test_comment_content_untouched(self):
        q = self.db._translate_query(
            "SELECT * FROM t -- level ? LIMIT 3\nWHERE a = ?"
        )
        self.assertEqual(q, "SELECT * FROM t -- level ? LIMIT 3\nWHERE a = :1")

    def test_limit_param_existing_behaviour_preserved(self):
        # LIMIT ? -> FETCH FIRST ? ROWS ONLY, sonra ? -> :1 (mevcut davranış)
        q = self.db._translate_query("SELECT * FROM t WHERE a = ? LIMIT ?")
        self.assertEqual(
            q, "SELECT * FROM t WHERE a = :1 FETCH FIRST :2 ROWS ONLY"
        )

    def test_word_boundary_unchanged(self):
        q = self.db._translate_query(
            "SELECT levels, permission_level FROM level_rewards"
        )
        self.assertEqual(q, "SELECT levels, permission_level FROM level_rewards")

    def test_insert_trigger_inside_literal_ignored(self):
        src = "SELECT * FROM t WHERE note = 'INSERT OR REPLACE INTO x (a) VALUES (1)'"
        self.assertEqual(self.db._translate_query(src), src)

    def test_merge_literal_with_comma_intact(self):
        q = self.db._translate_query(
            "INSERT OR REPLACE INTO levels (user_id, guild_id, level) "
            "VALUES (?, ?, 'a,b')"
        )
        # literal bütün kalır; çıplak level sütunu eskisi gibi "LEVEL" olur
        self.assertIn("'a,b' as \"LEVEL\"", q)
        self.assertIn("MERGE INTO levels", q)


if __name__ == "__main__":
    unittest.main()
