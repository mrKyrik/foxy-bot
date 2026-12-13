"""Moderasyon parser testleri — ``parse_timeout_duration`` / ``parse_purge_amount``.

Kapsam: ``Commands/administration/moderation.py`` modül-düzeyi iki saf
parser'ın doğrudan birim testleri (:1389 ve :1406). Ürün kodu değişmez;
davranış pinlenir. Beklenen değerler farazi değil, çalıştırılarak doğrulandı:

- ``parse_timeout_duration``: ``w/d/h/m`` toplam dakika (w=10080, d=1440,
  h=60, m=1); boş/geçersiz -> ``0`` (çağıran ``TimeoutModal.on_submit``
  :1555 ``minutes <= 0`` ile reddeder). Regex ``re.match`` ile sıralı
  ``w,d,h,m`` gruplarıdır ve son-anchor yoktur: sondaki/üst-düzensiz
  parçalar sessizce yok sayılır (aşağıda pinli).
- ``parse_purge_amount``: ``int(str(value).strip())``; ``1..500`` dışı veya
  dönüşüm hatası -> ``None`` (çağıran ``PurgeModal.on_submit`` :1582
  ``amt is None`` ile reddeder). ``str()`` üzerinden geçtiği için float
  girdiler (``25.0`` -> ``"25.0"``) ``None`` döner; int ``25`` geçer.

Not: ``Commands/moderation.py:240 parse_time`` untracked kopyası kapsam dışı.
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
            "1d 2h 30m": 1590,         # boşluklu
            "1d2h": 1560,              # boşluksuz
            "2h30m": 150,
            "1w2d": 12960,             # 10080+2880
            "4w": 40320,               # çağıranın 28 gün üst sınırı
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(parse_timeout_duration(value), expected)

    def test_uppercase_and_whitespace(self):
        cases = {
            "1W2D3H4M": 13144,         # 10080+2880+180+4, .lower() ile
            "1D": 1440,
            "2H": 120,
            "45M": 45,
            " 1d  2h ": 1560,          # baş/son + iç çift boşluk
            "\t1h\t30m\n": 90,
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(parse_timeout_duration(value), expected)

    def test_empty_and_invalid_return_zero(self):
        # 0, çağıranın `minutes <= 0` reddine düşer (geçersiz format).
        for value in ("", " ", None, "abc", "10", "1x", "-5m", "0m", "0d0h",
                      "1.5h", "m", "d1", "1.5d"):
            with self.subTest(value=value):
                self.assertEqual(parse_timeout_duration(value), 0)

    def test_trailing_and_out_of_order_segments_ignored(self):
        # Pinli mevcut davranış: re.match son-anchor'sızdır; sondaki
        # artık/üst-düzensiz parçalar sessizce yok sayılır.
        cases = {
            "1d abc": 1440,            # sondaki metin yok sayılır
            "30m1d": 30,               # m'den sonraki d gruba sığmaz
            "30m 1d": 30,
            "2h15": 120,               # birimsiz sondaki sayı yok sayılır
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(parse_timeout_duration(value), expected)

    def test_non_string_input_raises(self):
        # Pinli mevcut davranış: çağıranlar yalnız TextInput str'si
        # geçirdiğinden üretimde erişilemez; truthy str-dışı girdi
        # `.lower()`'da AttributeError verir, falsy sayı ise erken 0 döner.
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
            "025": 25,                 # int() ön-sıfırı kabul eder
            "+25": 25,                 # int() işaretli kabul eder
            25: 25,                    # int girdi str() üzerinden geçer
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
        # Aralık dışı -> None (0 dahil; asla 0 dönmez).
        for value in ("0", "501", "-5", "1000", 0, 501, -1):
            with self.subTest(value=value):
                self.assertIsNone(parse_purge_amount(value))

    def test_empty_and_invalid_return_none(self):
        for value in ("", "  ", "abc", "25abc", "abc25", "-", "+", "2 5"):
            with self.subTest(value=value):
                self.assertIsNone(parse_purge_amount(value))

    def test_float_and_text_inputs_return_none(self):
        # str(value) -> int(): ondalık nokta/kelime dönüşemez -> None.
        for value in ("2.5", "25.0", 25.0, 2.5, None, True, False):
            with self.subTest(value=value):
                self.assertIsNone(parse_purge_amount(value))


if __name__ == "__main__":
    unittest.main()
