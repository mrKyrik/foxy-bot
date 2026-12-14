"""Moderation parser tests — ``parse_timeout_duration`` / ``parse_purge_amount``.

Scope: direct unit tests of the two pure module-level parsers in
``Commands/administration/moderation.py`` (:1389 and :1406). Production code
is unchanged; behavior is pinned. The expected values are not hypothetical,
they were verified by running:

- ``parse_timeout_duration``: total minutes for ``w/d/h/m`` (w=10080, d=1440,
  h=60, m=1); empty/invalid -> ``0`` (the caller ``TimeoutModal.on_submit``
  at :1555 rejects with ``minutes <= 0``). The regex uses ``re.match`` with
  ordered ``w,d,h,m`` groups and has no end anchor: trailing/out-of-order
  segments are silently ignored (pinned below).
- ``parse_purge_amount``: ``int(str(value).strip())``; outside ``1..500`` or
  a conversion error -> ``None`` (the caller ``PurgeModal.on_submit`` at
  :1582 rejects with ``amt is None``). Because it goes through ``str()``,
  float inputs (``25.0`` -> ``"25.0"``) return ``None``; int ``25`` passes.

Note: the untracked copy at ``Commands/moderation.py:240 parse_time`` is out
of scope.
"""
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for path in (PROJECT_ROOT, os.path.dirname(__file__)):
    if path not in sys.path:
        sys.path.insert(0, path)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)

from Commands.administration.moderation import (  # noqa: E402
    parse_purge_amount,
    parse_timeout_duration,
)


class TestParseTimeoutDuration(unittest.TestCase):
    def test_single_units(self):
        cases = {
            "1w": 10080,
            "2w": 20160,
            "1d": 1440,
            "2d": 2880,
            "1h": 60,
            "2h": 120,
            "1m": 1,
            "30m": 30,
            "90m": 90,
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(parse_timeout_duration(value), expected)

    def test_combinations(self):
        cases = {
            "1w1d1h1m": 11581,          # 10080+1440+60+1
            "1d2h30m": 1590,           # 1440+120+30
            "1d 2h 30m": 1590,         # with spaces
            "1d2h": 1560,              # without spaces
            "2h30m": 150,
            "1w2d": 12960,             # 10080+2880
            "4w": 40320,               # caller's 28-day upper limit
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(parse_timeout_duration(value), expected)

    def test_uppercase_and_whitespace(self):
        cases = {
            "1W2D3H4M": 13144,         # 10080+2880+180+4, via .lower()
            "1D": 1440,
            "2H": 120,
            "45M": 45,
            " 1d  2h ": 1560,          # leading/trailing + inner double space
            "\t1h\t30m\n": 90,
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(parse_timeout_duration(value), expected)

    def test_empty_and_invalid_return_zero(self):
        # 0 falls into the caller's `minutes <= 0` rejection (invalid format).
        for value in ("", " ", None, "abc", "10", "1x", "-5m", "0m", "0d0h",
                      "1.5h", "m", "d1", "1.5d"):
            with self.subTest(value=value):
                self.assertEqual(parse_timeout_duration(value), 0)

    def test_trailing_and_out_of_order_segments_ignored(self):
        # Pinned existing behavior: re.match has no end anchor; trailing
        # residual/out-of-order segments are silently ignored.
        cases = {
            "1d abc": 1440,            # trailing text is ignored
            "30m1d": 30,               # the d after m does not fit the group
            "30m 1d": 30,
            "2h15": 120,               # trailing number without a unit is ignored
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(parse_timeout_duration(value), expected)

    def test_non_string_input_raises(self):
        # Pinned existing behavior: unreachable in production because callers
        # only pass a TextInput str; a truthy non-str input raises
        # AttributeError in `.lower()`, while a falsy number returns 0 early.
        for value in (5, 1.5):
            with self.subTest(value=value):
                with self.assertRaises(AttributeError):
                    parse_timeout_duration(value)  # type: ignore[arg-type]
        for value in (0, 0.0):
            with self.subTest(value=value):
                self.assertEqual(parse_timeout_duration(value), 0)  # type: ignore[arg-type]


class TestParsePurgeAmount(unittest.TestCase):
    def test_valid_values(self):
        cases = {
            "1": 1,
            "25": 25,
            "250": 250,
            "500": 500,
            " 25 ": 25,                # strip
            "025": 25,                 # int() accepts a leading zero
            "+25": 25,                 # int() accepts a signed value
            25: 25,                    # int input passes through str()
            1: 1,
            500: 500,
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                result = parse_purge_amount(value)
                self.assertEqual(result, expected)
                self.assertIsInstance(result, int)

    def test_boundaries(self):
        self.assertEqual(parse_purge_amount("1"), 1)
        self.assertEqual(parse_purge_amount("500"), 500)
        # Out of range -> None (including 0; never returns 0).
        for value in ("0", "501", "-5", "1000", 0, 501, -1):
            with self.subTest(value=value):
                self.assertIsNone(parse_purge_amount(value))

    def test_empty_and_invalid_return_none(self):
        for value in ("", "  ", "abc", "25abc", "abc25", "-", "+", "2 5"):
            with self.subTest(value=value):
                self.assertIsNone(parse_purge_amount(value))

    def test_float_and_text_inputs_return_none(self):
        # str(value) -> int(): a decimal point/word cannot convert -> None.
        for value in ("2.5", "25.0", 25.0, 2.5, None, True, False):
            with self.subTest(value=value):
                self.assertIsNone(parse_purge_amount(value))


if __name__ == "__main__":
    unittest.main()
