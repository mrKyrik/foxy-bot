"""core.utils dogrudan testleri: parse_duration / json_load / json_save.

Bu dosya mevcut davranisi PINLER; bilinen tuhafliklar (orn. ``1.5h`` ->
18060, ``-5m`` -> 300, bilinmeyen birim) ayrica isaretlenmis testlerle
sabitlenir. Davranis degisirse once bu testlerin kirmizi olmasi beklenir.
core/utils.py bu gorevde degistirilmez.
"""

import json

import pytest

from core.utils import json_load, json_save, parse_duration


# ---------------------------------------------------------------------------
# parse_duration — temel birimler
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "value, expected",
    [
        ("30s", 30),
        ("2h", 7200),
        ("1d", 86400),
        ("10m", 600),
        ("10", 600),  # birimsiz -> varsayilan dakika
        ("5", 300),  # birimsiz -> varsayilan dakika
        ("0s", 0),
    ],
)
def test_parse_duration_single_units(value, expected):
    assert parse_duration(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        ("2h30m", 9000),
        ("1d2h3m4s", 93784),
        ("1h30m15s", 5415),
        ("1h 30m", 5400),  # birimler arasi bosluk tolere edilir
    ],
)
def test_parse_duration_compound(value, expected):
    assert parse_duration(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        ("2H", 7200),  # buyuk harf birim
        ("1D2H", 93600),
        ("30S", 30),
        (" 2h ", 7200),  # bas/son bosluk
        (" 2h30m ", 9000),
    ],
)
def test_parse_duration_case_and_whitespace(value, expected):
    assert parse_duration(value) == expected


@pytest.mark.parametrize("value", ["", None, "abc", "  ", "s", "h"])
def test_parse_duration_unparseable_is_zero(value):
    assert parse_duration(value) == 0


# ---------------------------------------------------------------------------
# parse_duration — bilinen tuhafliklar (pin)
# ---------------------------------------------------------------------------


def test_parse_duration_decimal_quirk_1_5h():
    # Regex yalniz tam sayi yakalar: "1.5h" -> 1 (birimsiz=dakika, 60)
    # + 5h (18000) = 18060. Ondalik kismi "dakika + saat" gibi okunur.
    assert parse_duration("1.5h") == 18060


def test_parse_duration_negative_quirk_minus_5m():
    # "-" isareti regex'te yoktur; yoksayilir, 5m pozitif okunur.
    assert parse_duration("-5m") == 300


@pytest.mark.parametrize(
    "value, expected",
    [
        ("2w", 120),  # bilinmeyen birim 'w' yoksayilir -> 2 birimsiz (dk)
        ("2h5x", 7500),  # 2h + 5 (birimsiz, dk)
    ],
)
def test_parse_duration_unknown_unit_ignored(value, expected):
    assert parse_duration(value) == expected


# ---------------------------------------------------------------------------
# json_load
# ---------------------------------------------------------------------------


def test_json_load_missing_file_returns_empty_dict(tmp_path):
    assert json_load(tmp_path / "yok.json") == {}


def test_json_load_corrupt_returns_empty_dict(tmp_path):
    path = tmp_path / "bozuk.json"
    path.write_text("{ not json", encoding="utf-8")
    assert json_load(path) == {}


def test_json_load_empty_file_returns_empty_dict(tmp_path):
    path = tmp_path / "bos.json"
    path.write_text("", encoding="utf-8")
    assert json_load(path) == {}


@pytest.mark.parametrize(
    "payload", ['[1, 2]', '"metin"', "42", "null", "true"]
)
def test_json_load_non_dict_returns_empty_dict(tmp_path, payload):
    path = tmp_path / "dict-disi.json"
    path.write_text(payload, encoding="utf-8")
    assert json_load(path) == {}


def test_json_load_directory_returns_empty_dict(tmp_path):
    assert json_load(tmp_path) == {}


def test_json_load_valid_dict_and_empty_dict(tmp_path):
    path = tmp_path / "gecerli.json"
    path.write_text('{"a": 1, "b": {"c": [1, 2]}}', encoding="utf-8")
    assert json_load(path) == {"a": 1, "b": {"c": [1, 2]}}

    path.write_text("{}", encoding="utf-8")
    assert json_load(path) == {}


def test_json_load_accepts_str_path(tmp_path):
    path = tmp_path / "str-yol.json"
    path.write_text('{"x": 1}', encoding="utf-8")
    assert json_load(str(path)) == {"x": 1}


# ---------------------------------------------------------------------------
# json_save
# ---------------------------------------------------------------------------


def test_json_save_roundtrip(tmp_path):
    path = tmp_path / "data.json"
    data = {"a": 1, "nested": {"liste": [1, 2, 3]}, "metin": "merhaba"}
    assert json_save(path, data) is None
    assert json.loads(path.read_text(encoding="utf-8")) == data
    assert json_load(path) == data


def test_json_save_creates_nested_directories(tmp_path):
    path = tmp_path / "a" / "b" / "c" / "deep.json"
    json_save(path, {"derin": True})
    assert path.is_file()
    assert json_load(path) == {"derin": True}


def test_json_save_bare_filename(tmp_path, monkeypatch):
    # Dizinsiz (bare) filename: dirname bos -> "." fallback'i kullanilir.
    monkeypatch.chdir(tmp_path)
    json_save("bare.json", {"bare": 1})
    target = tmp_path / "bare.json"
    assert target.is_file()
    assert json_load("bare.json") == {"bare": 1}


def test_json_save_turkish_unicode_preserved(tmp_path):
    path = tmp_path / "turkce.json"
    data = {"sehir": "İstanbul", "karakterler": "ğüşiöç ĞÜŞİÖÇ ıI"}
    json_save(path, data)
    raw = path.read_text(encoding="utf-8")
    # ensure_ascii=False: ham UTF-8 korunur, \uXXXX kacisi olmamali.
    assert "İstanbul" in raw
    assert "ğüşiöç ĞÜŞİÖÇ ıI" in raw
    assert "\\u0130" not in raw
    assert json_load(path) == data


def test_json_save_oserror_swallowed(tmp_path):
    # Hedef mevcut bir dizin: open() OSError firlatir, json_save yutar.
    target_dir = tmp_path / "hedef-dizin"
    target_dir.mkdir()
    assert json_save(target_dir, {"a": 1}) is None
    assert target_dir.is_dir()


def test_json_save_makedirs_failure_not_swallowed_quirk(tmp_path):
    # Bilinen tuhaflik (pin): makedirs try blogunun DISINDADIR; ebeveyn yol
    # duzenli bir dosya ise FileExistsError (OSError alt sinifi) firlatilir
    # ve yutulmadan cagirana ulasir.
    blocker = tmp_path / "blocker.txt"
    blocker.write_text("dosya", encoding="utf-8")
    with pytest.raises(OSError):
        json_save(blocker / "sub.json", {"a": 1})


def test_json_save_typeerror_pin(tmp_path):
    # Bilinen davranis (pin, duzeltme yok): serilestirilemeyen veri
    # TypeError olarak cagirana ulasir (yalniz OSError yutulur).
    with pytest.raises(TypeError):
        json_save(tmp_path / "bad.json", {"s": {1, 2}})
