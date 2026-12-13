"""Direct tests for the core.database SQL segment helpers (pure unit, no DB).

Scope: _split_sql_segments / _code_only / _apply_outside_literals /
_split_top_level_commas and _translate_query's block-comment integration.
The known product bug (MERGE regex) is not pinned here; it is marked xfail.
"""

import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.database import (  # noqa: E402
    Database,
    _apply_outside_literals,
    _code_only,
    _split_sql_segments,
    _split_top_level_commas,
)


class TestSplitSqlSegments(unittest.TestCase):
    def test_empty_string(self):
        self.assertEqual(_split_sql_segments(""), [])

    def test_plain_code_single_unprotected_segment(self):
        self.assertEqual(
            _split_sql_segments("SELECT 1"), [("SELECT 1", False)]
        )

    def test_mixed_segments_exact(self):
        q = "SELECT 'a,b' , \"x\"\"y\" FROM t -- hi?\nWHERE a=? /* b? */"
        self.assertEqual(
            _split_sql_segments(q),
            [
                ("SELECT ", False),
                ("'a,b'", True),
                (" , ", False),
                ('"x""y"', True),
                (" FROM t ", False),
                ("-- hi?", True),
                ("\nWHERE a=? ", False),
                ("/* b? */", True),
            ],
        )

    def test_block_comment_segment(self):
        self.assertEqual(
            _split_sql_segments("SELECT /*x*/y"),
            [("SELECT ", False), ("/*x*/", True), ("y", False)],
        )

    def test_empty_block_comment_is_complete(self):
        self.assertEqual(_split_sql_segments("/**/"), [("/**/", True)])

    def test_slash_star_slash_is_unterminated(self):
        # There is no closing "*/" in "/*/"; the block comment runs to EOF.
        self.assertEqual(_split_sql_segments("/*/"), [("/*/", True)])

    def test_block_comments_do_not_nest(self):
        # The first "*/" closes the block; the rest is a code segment (SQL standard).
        self.assertEqual(
            _split_sql_segments("/* a /* b */ c */"),
            [("/* a /* b */", True), (" c */", False)],
        )

    def test_unterminated_string_eof(self):
        self.assertEqual(
            _split_sql_segments("SELECT 'unterminated"),
            [("SELECT ", False), ("'unterminated", True)],
        )

    def test_unterminated_double_quote_eof(self):
        self.assertEqual(_split_sql_segments('"abc'), [('"abc', True)])

    def test_unterminated_block_comment_eof(self):
        self.assertEqual(
            _split_sql_segments("SELECT /* abc"),
            [("SELECT ", False), ("/* abc", True)],
        )

    def test_lone_quote_at_eof(self):
        self.assertEqual(_split_sql_segments("'"), [("'", True)])

    def test_doubled_single_quote_escape_stays_one_literal(self):
        self.assertEqual(
            _split_sql_segments("'O''Brien ?'"),
            [("'O''Brien ?'", True)],
        )
        self.assertEqual(
            _split_sql_segments("'a''b'"), [("'a''b'", True)]
        )

    def test_doubled_double_quote_escape_stays_one_identifier(self):
        self.assertEqual(
            _split_sql_segments('"a""b ?"'), [('"a""b ?"', True)]
        )

    def test_trailing_escaped_quote_is_unterminated(self):
        # 'a'' : the trailing '' is an escape, so the literal runs to EOF without closing.
        self.assertEqual(_split_sql_segments("'a''"), [("'a''", True)])

    def test_adjacent_literals_are_separate_segments(self):
        self.assertEqual(
            _split_sql_segments("'a' 'b'"),
            [("'a'", True), (" ", False), ("'b'", True)],
        )

    def test_line_comment_to_eof_and_to_newline(self):
        self.assertEqual(
            _split_sql_segments("-- tail"), [("-- tail", True)]
        )
        # A line comment does not include the '\n' character; '\n' is in the code segment.
        self.assertEqual(
            _split_sql_segments("--tail\nx"),
            [("--tail", True), ("\nx", False)],
        )

    def test_single_dash_and_slash_are_code(self):
        self.assertEqual(
            _split_sql_segments("a-b/c"), [("a-b/c", False)]
        )

    def test_comment_markers_inside_string_and_vice_versa(self):
        # /* inside a string does not start a comment.
        self.assertEqual(
            _split_sql_segments("SELECT '/* ?' , ?"),
            [("SELECT ", False), ("'/* ?'", True), (" , ?", False)],
        )
        # ' inside a block comment does not start a literal.
        self.assertEqual(
            _split_sql_segments("SELECT /* ' ? */ ?"),
            [("SELECT ", False), ("/* ' ? */", True), (" ?", False)],
        )

    def test_round_trip_join_equals_original(self):
        cases = [
            "",
            "SELECT 1",
            "SELECT 'a''b', \"c\"\"d\" /* e */ -- f\nWHERE x = ?",
            "'unterminated",
            '"unterminated',
            "/* unterminated",
            "/*/",
            "'a''",
            "'",
            "a-b/c --tail",
            "INSERT OR REPLACE INTO t (a) VALUES ('x,y') /* ' ? */",
            "SELECT '/* not a comment' , \"-- not a comment\"",
        ]
        for q in cases:
            with self.subTest(q=q):
                segments = _split_sql_segments(q)
                self.assertEqual("".join(t for t, _ in segments), q)
                # No empty segment is produced.
                self.assertTrue(all(t for t, _ in segments))


class TestCodeOnlyAndApplyOutsideLiterals(unittest.TestCase):
    def test_code_only_strips_literal_dq_and_both_comments(self):
        q = (
            "SELECT /* ? level INSERT OR REPLACE INTO */ 'x?' "
            "-- ? level\n, level, \"L?\" FROM t"
        )
        self.assertEqual(_code_only(q), "SELECT   \n, level,  FROM t")

    def test_code_only_excludes_triggers_in_block_comment(self):
        self.assertEqual(
            _code_only("/* INSERT OR REPLACE INTO */ SELECT"), " SELECT"
        )

    def test_apply_outside_literals_skips_block_comment_content(self):
        q = "a '?' /*? level*/ \"?\" --?\n ?"
        self.assertEqual(
            _apply_outside_literals(q, lambda s: s.replace("?", "<P>")),
            "a '?' /*? level*/ \"?\" --?\n <P>",
        )

    def test_apply_outside_literals_does_not_touch_trigger_in_block(self):
        q = "/* level ? LIMIT 1 */ level ? LIMIT 1"
        func = lambda s: s.replace("level", "L").replace("?", "P")  # noqa: E731
        self.assertEqual(
            _apply_outside_literals(q, func),
            "/* level ? LIMIT 1 */ L P LIMIT 1",
        )

    def test_apply_only_calls_func_on_code_segments(self):
        seen = []

        def collect(seg):
            seen.append(seg)
            return seg

        out = _apply_outside_literals("a 'x' /*y*/ b", collect)
        self.assertEqual(out, "a 'x' /*y*/ b")
        self.assertEqual(seen, ["a ", " ", " b"])

    def test_apply_on_protected_only_never_calls_func(self):
        seen = []
        out = _apply_outside_literals(
            "'x'/*y*/", lambda s: seen.append(s) or "Z"
        )
        self.assertEqual(out, "'x'/*y*/")
        self.assertEqual(seen, [])

    def test_apply_empty_query(self):
        self.assertEqual(_apply_outside_literals("", lambda s: "Z"), "")


class TestSplitTopLevelCommas(unittest.TestCase):
    def test_empty_string_returns_single_empty(self):
        self.assertEqual(_split_top_level_commas(""), [""])

    def test_single_value_no_comma(self):
        self.assertEqual(_split_top_level_commas("a"), ["a"])

    def test_plain_commas(self):
        self.assertEqual(
            _split_top_level_commas("a,b,c"), ["a", "b", "c"]
        )

    def test_nested_parens_do_not_split(self):
        self.assertEqual(
            _split_top_level_commas("f(a,b),c"), ["f(a,b)", "c"]
        )
        self.assertEqual(
            _split_top_level_commas("f(a,(b,c)),d"),
            ["f(a,(b,c))", "d"],
        )

    def test_comma_inside_single_quoted_literal(self):
        self.assertEqual(
            _split_top_level_commas("'a,b',c"), ["'a,b'", "c"]
        )

    def test_comma_inside_double_quoted_identifier(self):
        self.assertEqual(
            _split_top_level_commas('"a,b",c'), ['"a,b"', "c"]
        )

    def test_comma_inside_block_comment(self):
        self.assertEqual(
            _split_top_level_commas("/*a,b*/,c"), ["/*a,b*/", "c"]
        )
        self.assertEqual(
            _split_top_level_commas("a, /*x,y*/ b"),
            ["a", " /*x,y*/ b"],
        )

    def test_comma_inside_line_comment(self):
        self.assertEqual(
            _split_top_level_commas("--a,b\nc,d"), ["--a,b\nc", "d"]
        )

    def test_escaped_quote_literal_with_comma(self):
        self.assertEqual(
            _split_top_level_commas("'O''B,x',y"), ["'O''B,x'", "y"]
        )

    def test_paren_inside_literal_does_not_change_depth(self):
        # '(' inside a literal: depth does not increase, the comma splits.
        self.assertEqual(
            _split_top_level_commas("'(',a"), ["'('", "a"]
        )
        # ')' inside a literal: depth does not decrease, the comma does not split.
        self.assertEqual(
            _split_top_level_commas("(')',a"), ["(')',a"]
        )
        self.assertEqual(
            _split_top_level_commas("f(')',x),y"), ["f(')',x)", "y"]
        )

    def test_unbalanced_close_paren_clamps_at_zero(self):
        # depth is clamped with max(0, ...); an extra ')' does not block the next comma.
        self.assertEqual(_split_top_level_commas("a),b"), ["a)", "b"])

    def test_unbalanced_open_paren_never_splits(self):
        self.assertEqual(_split_top_level_commas("f(a,b"), ["f(a,b"])

    def test_trailing_and_leading_commas(self):
        self.assertEqual(_split_top_level_commas("a,"), ["a", ""])
        self.assertEqual(_split_top_level_commas(",a"), ["", "a"])
        self.assertEqual(_split_top_level_commas(","), ["", ""])


class TestTranslateQueryBlockCommentIntegration(unittest.TestCase):
    def setUp(self):
        self.db = Database()

    def test_block_comment_before_placeholder_numbering(self):
        # A '?' inside a block comment does not consume a placeholder number; 'level'/'LIMIT' are not translated.
        q = self.db._translate_query(
            "SELECT /* ? level LIMIT 1 INSERT OR REPLACE INTO x (a) "
            "VALUES (1) */ level, ? LIMIT 2"
        )
        self.assertEqual(
            q,
            "SELECT /* ? level LIMIT 1 INSERT OR REPLACE INTO x (a) "
            "VALUES (1) */ \"LEVEL\", :1 FETCH FIRST 2 ROWS ONLY",
        )

    def test_placeholder_numbering_around_block_comment(self):
        q = self.db._translate_query(
            "SELECT a = ? /* ? */ AND b = ?"
        )
        self.assertEqual(q, "SELECT a = :1 /* ? */ AND b = :2")

    def test_insert_or_ignore_trigger_in_block_comment_ignored(self):
        src = (
            "SELECT * FROM t /* INSERT OR IGNORE INTO x VALUES (1) */ "
            "WHERE a = ?"
        )
        self.assertEqual(
            self.db._translate_query(src),
            "SELECT * FROM t /* INSERT OR IGNORE INTO x VALUES (1) */ "
            "WHERE a = :1",
        )

    def test_on_conflict_trigger_in_block_comment_ignored(self):
        src = "SELECT * FROM t /* ON CONFLICT DO UPDATE */ WHERE a = ?"
        self.assertEqual(
            self.db._translate_query(src),
            "SELECT * FROM t /* ON CONFLICT DO UPDATE */ WHERE a = :1",
        )

    def test_unterminated_block_comment_protects_rest(self):
        q = self.db._translate_query("SELECT ? /* ? level")
        self.assertEqual(q, "SELECT :1 /* ? level")

    def test_unterminated_string_protects_rest(self):
        src = "SELECT ' ? level"
        self.assertEqual(self.db._translate_query(src), src)


class TestTranslateQueryKnownMergeBug(unittest.TestCase):
    """INSERT OR REPLACE MERGE translation also works with nested-function VALUES
    (verified after FINAL-4 merge; the previous expectedFailure was removed)."""

    def setUp(self):
        self.db = Database()


    def test_insert_or_replace_nested_function_in_values(self):
        q = self.db._translate_query(
            "INSERT OR REPLACE INTO t (a, b) VALUES (f(1, 2), ?)"
        )
        self.assertIn("f(1, 2) as a", q)
        self.assertIn(":1 as b", q)
        self.assertIn("MERGE INTO t t", q)

    def test_insert_or_ignore_nested_function_in_values(self):
        # The INSERT OR IGNORE branch does not use the same regex (it wraps with re.sub);
        # nested-function VALUES is preserved here without issues.
        q = self.db._translate_query(
            "INSERT OR IGNORE INTO t (a, b) VALUES (f(1, 2), ?)"
        )
        self.assertIn("f(1, 2)", q)
        self.assertIn("BEGIN INSERT INTO t", q)

    def test_on_conflict_nested_function_in_values(self):
        # Although the ON CONFLICT branch (:317) regex is NON-greedy, the \s*ON\s+CONFLICT
        # anchor finds the correct closing via backtracking; nested-function
        # VALUES currently works — kept as a regression pin.
        q = self.db._translate_query(
            "INSERT INTO t (a, b) VALUES (f(1, 2), ?) "
            "ON CONFLICT (a) DO UPDATE SET b = excluded.b"
        )
        self.assertIn("f(1, 2) as a", q)
        self.assertIn("MERGE INTO t t", q)


if __name__ == "__main__":
    unittest.main()
