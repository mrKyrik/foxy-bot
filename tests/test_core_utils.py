"""Direct tests for core.utils: parse_duration / json_load / json_save.

This file PINS the existing behavior; known quirks (e.g. ``1.5h`` ->
18060, ``-5m`` -> 300, an unknown unit) are fixed with separately
marked tests. If the behavior changes, these tests are expected to go
red first. core/utils.py is not changed in this task.
"""

import json

import pytest

from core.utils import json_load, json_save, parse_duration


# ---------------------------------------------------------------------------
# parse_duration — basic units
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "value, expected",
    [
        ("30s", 30),
        ("2h", 7200),
        ("1d", 86400),
        ("10m", 600),
        ("10", 600),  # no unit -> default minutes
        ("5", 300),  # no unit -> default minutes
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
        ("1h 30m", 5400),  # whitespace between units is tolerated
    ],
)
def test_parse_duration_compound(value, expected):
    assert parse_duration(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        ("2H", 7200),  # uppercase unit
        ("1D2H", 93600),
        ("30S", 30),
        (" 2h ", 7200),  # leading/trailing whitespace
        (" 2h30m ", 9000),
    ],
)
def test_parse_duration_case_and_whitespace(value, expected):
    assert parse_duration(value) == expected


@pytest.mark.parametrize("value", ["", None, "abc", "  ", "s", "h"])
def test_parse_duration_unparseable_is_zero(value):
    assert parse_duration(value) == 0


# ---------------------------------------------------------------------------
# parse_duration — known quirks (pin)
# ---------------------------------------------------------------------------


def test_parse_duration_decimal_quirk_1_5h():
    # The regex only captures integers: "1.5h" -> 1 (unitless=minutes, 60)
    # + 5h (18000) = 18060. The decimal part is read as "minutes + hours".
    assert parse_duration("1.5h") == 18060


def test_parse_duration_negative_quirk_minus_5m():
    # The "-" sign is not in the regex; it is ignored and 5m reads as positive.
    assert parse_duration("-5m") == 300


@pytest.mark.parametrize(
    "value, expected",
    [
        ("2w", 120),  # unknown unit 'w' is ignored -> 2 unitless (min)
        ("2h5x", 7500),  # 2h + 5 (unitless, min)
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
    # Bare (directory-less) filename: the dirname is empty -> the "." fallback is used.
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
    # ensure_ascii=False: raw UTF-8 is preserved, there must be no \uXXXX escape.
    assert "İstanbul" in raw
    assert "ğüşiöç ĞÜŞİÖÇ ıI" in raw
    assert "\\u0130" not in raw
    assert json_load(path) == data


def test_json_save_oserror_swallowed(tmp_path):
    # The target is an existing directory: open() raises OSError, json_save swallows it.
    target_dir = tmp_path / "hedef-dizin"
    target_dir.mkdir()
    assert json_save(target_dir, {"a": 1}) is None
    assert target_dir.is_dir()


def test_json_save_makedirs_failure_not_swallowed_quirk(tmp_path):
    # Known quirk (pin): it is OUTSIDE the makedirs try block; if the
    # parent path is a regular file, FileExistsError (an OSError
    # subclass) is raised and reaches the caller unswallowed.
    blocker = tmp_path / "blocker.txt"
    blocker.write_text("dosya", encoding="utf-8")
    with pytest.raises(OSError):
        json_save(blocker / "sub.json", {"a": 1})


def test_json_save_typeerror_pin(tmp_path):
    # Known behavior (pin, no fix): unserializable data reaches the
    # caller as TypeError (only OSError is swallowed).
    with pytest.raises(TypeError):
        json_save(tmp_path / "bad.json", {"s": {1, 2}})


# ---------------------------------------------------------------------------
# json_save — atomicity (temp file + os.replace)
# ---------------------------------------------------------------------------


def _temp_leftovers(tmp_path):
    return [p for p in tmp_path.iterdir() if ".tmp-" in p.name]


def test_json_save_crash_mid_dump_preserves_target_and_cleans_temp(tmp_path, monkeypatch):
    # Simulated crash: dump writes partial content then dies. The old
    # in-place open("w") would leave a torn target; atomic write must
    # leave the previous target byte-identical and no temp orphan.
    path = tmp_path / "data.json"
    json_save(path, {"good": True, "n": 1})
    before = path.read_bytes()

    def exploding_dump(data, f, **kwargs):
        f.write('{"partial": ')
        raise RuntimeError("simulated crash mid-write")

    monkeypatch.setattr("core.utils.json.dump", exploding_dump)
    with pytest.raises(RuntimeError):
        json_save(path, {"good": False})
    monkeypatch.undo()

    assert path.read_bytes() == before
    assert json_load(path) == {"good": True, "n": 1}
    assert _temp_leftovers(tmp_path) == []


def test_json_save_oserror_mid_dump_preserves_target_and_cleans_temp(tmp_path, monkeypatch):
    path = tmp_path / "data.json"
    json_save(path, {"good": True})
    before = path.read_bytes()

    def exploding_dump(data, f, **kwargs):
        f.write('{"partial": ')
        raise OSError("simulated disk failure")

    monkeypatch.setattr("core.utils.json.dump", exploding_dump)
    assert json_save(path, {"good": False}) is None  # OSError swallowed (pinned)
    monkeypatch.undo()

    assert path.read_bytes() == before
    assert _temp_leftovers(tmp_path) == []


def test_json_save_typeerror_leaves_existing_target_untouched(tmp_path):
    path = tmp_path / "data.json"
    json_save(path, {"good": True})
    before = path.read_bytes()
    with pytest.raises(TypeError):
        json_save(path, {"s": {1, 2}})
    assert path.read_bytes() == before
    assert _temp_leftovers(tmp_path) == []


def test_json_save_replace_onto_directory_swallowed_no_temp_left(tmp_path):
    target_dir = tmp_path / "hedef-dizin"
    target_dir.mkdir()
    assert json_save(target_dir, {"a": 1}) is None
    assert target_dir.is_dir()
    assert _temp_leftovers(tmp_path) == []


def test_json_save_preexisting_temp_orphan_does_not_corrupt_target(tmp_path):
    # A crashed writer's orphan temp sitting next to the target must
    # not be mistaken for the target, and the next save still lands whole.
    path = tmp_path / "data.json"
    json_save(path, {"v": 1})
    orphan = tmp_path / ".data.json.tmp-99999-0-deadbeef"
    orphan.write_text('{"torn": ', encoding="utf-8")

    assert json_load(path) == {"v": 1}
    json_save(path, {"v": 2})
    assert json_load(path) == {"v": 2}
    assert orphan.read_text(encoding="utf-8") == '{"torn": '  # untouched, harmless


def test_json_save_concurrent_writers_last_replace_wins_whole_file(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    path = tmp_path / "data.json"
    payloads = [{"writer": i, "blob": "x" * 500, "seq": list(range(50))} for i in range(8)]

    def write(payload):
        for _ in range(10):
            json_save(path, payload)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(write, payloads))

    final_raw = path.read_text(encoding="utf-8")
    final = json.loads(final_raw)  # whole file, never torn/interleaved
    assert final in payloads
    assert _temp_leftovers(tmp_path) == []


def test_json_save_success_leaves_no_temp_files(tmp_path):
    path = tmp_path / "sub" / "data.json"
    json_save(path, {"a": 1})
    json_save(path, {"a": 2})
    assert json_load(path) == {"a": 2}
    assert _temp_leftovers(path.parent) == []
