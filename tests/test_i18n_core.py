"""Unit tests for the pure i18n core (core/i18n.py + locales/*.json)."""

import json
import logging
import re
from pathlib import Path

import pytest

from core import i18n
from core.i18n import (
    DEFAULT_LOCALE,
    PLACEHOLDER,
    SUPPORTED_LOCALES,
    has_key,
    normalize_locale,
    plural,
    reload_locales,
    t,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOCALES_DIR = PROJECT_ROOT / "locales"
LOGGER_NAME = "core.i18n"


@pytest.fixture(autouse=True)
def fresh_catalog():
    reload_locales()
    yield
    reload_locales()


def _flatten(node, prefix=""):
    flat = {}
    for key, value in node.items():
        dotted = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten(value, dotted))
        else:
            flat[dotted] = value
    return flat


def _raw_catalog(locale):
    return _flatten(json.loads((LOCALES_DIR / f"{locale}.json").read_text(encoding="utf-8")))


def _base_key(key):
    """Strip an English plural suffix so en/tr sets can be compared (§9.2)."""
    return re.sub(r"_(one|other)$", "", key)


# ---------------------------------------------------------------------------
# Constants and normalize_locale
# ---------------------------------------------------------------------------


def test_supported_locales_and_defaults():
    assert SUPPORTED_LOCALES == ("en", "tr", "de", "fr", "es")
    assert DEFAULT_LOCALE == "en"
    assert PLACEHOLDER.pattern == r"\{(\w+)\}"


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("en-US", "en"),
        ("en-GB", "en"),
        ("en_US", "en"),
        ("en", "en"),
        ("tr-TR", "tr"),
        ("tr", "tr"),
        ("TR-TR", "tr"),
        ("de", "de"),
        ("de-DE", "de"),
        ("de_DE", "de"),
        ("DE-DE", "de"),
        ("fr", "fr"),
        ("fr-FR", "fr"),
        ("fr_FR", "fr"),
        ("FR-FR", "fr"),
        ("es-ES", "es"),
        ("es_ES", "es"),
        ("ES-ES", "es"),
        ("es", "es"),
        (None, "en"),
        ("", "en"),
    ],
)
def test_normalize_locale_from_string(raw, expected):
    assert normalize_locale(raw) == expected


def test_normalize_locale_from_discord_locale():
    discord = pytest.importorskip("discord")
    assert normalize_locale(discord.Locale.turkish) == "tr"
    assert normalize_locale(discord.Locale.german) == "de"
    assert normalize_locale(discord.Locale.british_english) == "en"
    assert normalize_locale(discord.Locale.french) == "fr"
    assert normalize_locale(discord.Locale.spain_spanish) == "es"


# ---------------------------------------------------------------------------
# t(): resolution, fallback chain, interpolation
# ---------------------------------------------------------------------------


def test_t_returns_text_for_requested_locale():
    assert t("errors.command_not_found", "en") == "❌ Command not found!"
    assert t("errors.command_not_found", "tr") == "❌ Komut bulunamadı!"
    assert t("common.yes", "tr") == "Evet"


def test_t_defaults_to_english():
    assert t("errors.command_not_found") == "❌ Command not found!"
    assert t("errors.command_not_found", None) == "❌ Command not found!"


def test_t_falls_back_to_english_when_locale_entry_missing(monkeypatch):
    monkeypatch.delitem(i18n._LOCALES["tr"], "errors.command_not_found")
    assert t("errors.command_not_found", "tr") == "❌ Command not found!"


def test_t_returns_key_when_missing_everywhere():
    assert t("errors.no_such_key", "tr") == "errors.no_such_key"
    assert t("errors.no_such_key", "en") == "errors.no_such_key"
    assert t("totally.unknown.key") == "totally.unknown.key"


def test_t_missing_key_warns_only_once_per_key(caplog):
    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        assert t("errors.no_such_key", "en") == "errors.no_such_key"
        assert t("errors.no_such_key", "en") == "errors.no_such_key"
        assert t("errors.no_such_key", "en") == "errors.no_such_key"
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert "errors.no_such_key" in warnings[0].getMessage()


def test_t_fallback_to_english_does_not_warn(caplog):
    monkeypatch_target = i18n._LOCALES["tr"].pop("errors.command_not_found")
    try:
        with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
            assert t("errors.command_not_found", "tr") == "❌ Command not found!"
        assert not [r for r in caplog.records if r.levelno == logging.WARNING]
    finally:
        i18n._LOCALES["tr"]["errors.command_not_found"] = monkeypatch_target


def test_t_fills_placeholders():
    assert t("errors.missing_argument", "en", param="amount") == "❌ Missing argument: `amount`"
    assert t("errors.missing_permissions", "tr", perms="ban_members") == (
        "❌ Bu komutu kullanabilmek için şu yetkilere sahip olmalısınız: **ban_members**"
    )
    assert (
        t("errors.dm_fallback_no_send_permission", "en", guild="Kumiho", channel="general")
        == "❌ I don't have permission to send messages or embeds in the **general** "
        "channel of the **Kumiho** server, so I couldn't deliver the result there. "
        "Please inform a server administrator of this situation."
    )


def test_t_converts_param_values_to_str():
    assert t("errors.missing_argument", "en", param=42) == "❌ Missing argument: `42`"


def test_t_missing_param_stays_in_text_without_raising():
    result = t("errors.missing_argument", "en")
    assert result == "❌ Missing argument: `{param}`"


def test_t_missing_param_warns_only_once_per_key_and_param(caplog):
    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        t("errors.missing_argument", "en")
        t("errors.missing_argument", "en")
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert "param" in warnings[0].getMessage()


def test_t_ignores_extra_params():
    assert t("common.yes", "en", unused="x") == "Yes"


def test_t_never_raises_on_bad_input():
    assert t("", "en") == ""
    assert t("common.yes", "xx-YY") == "Yes"
    # de/fr catalogs are complete now; placeholders survive translation.
    assert "{perms}" in t("errors.missing_permissions", "de")
    # fr translations landed: French catalog serves its own keys directly.
    assert t("common.yes", "fr") == "Oui"
    assert t("common.yes", "fr-FR") == "Oui"
    assert t("common.yes", "es") == "Sí"
    assert t("common.yes", "es-ES") == "Sí"


# ---------------------------------------------------------------------------
# German (de): supported locale, empty skeleton catalog (transition period)
# ---------------------------------------------------------------------------


def test_de_missing_key_falls_back_to_english(monkeypatch):
    # de catalog is complete now; simulate a missing de key and verify
    # the de -> en fallback chain.
    monkeypatch.delitem(i18n._LOCALES["de"], "errors.command_not_found", raising=False)
    assert t("errors.command_not_found", "de") == "❌ Command not found!"
    assert t("errors.command_not_found", "de-DE") == "❌ Command not found!"
    monkeypatch.delitem(i18n._LOCALES["de"], "common.yes", raising=False)
    assert t("common.yes", "de") == t("common.yes", "en")


def test_de_fallback_to_english_does_not_warn(caplog, monkeypatch):
    monkeypatch.delitem(i18n._LOCALES["de"], "errors.command_not_found", raising=False)
    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        assert t("errors.command_not_found", "de") == "❌ Command not found!"
    assert not [r for r in caplog.records if r.levelno == logging.WARNING]


def test_de_missing_key_everywhere_returns_key_itself():
    assert t("errors.no_such_key", "de") == "errors.no_such_key"


def test_de_value_present_returns_german_text(monkeypatch):
    monkeypatch.setitem(
        i18n._LOCALES["de"], "errors.command_not_found", "❌ Befehl nicht gefunden!"
    )
    assert t("errors.command_not_found", "de") == "❌ Befehl nicht gefunden!"
    assert t("errors.command_not_found", "de-DE") == "❌ Befehl nicht gefunden!"
    # Other locales are unaffected by the injected de entry.
    assert t("errors.command_not_found", "en") == "❌ Command not found!"
    assert t("errors.command_not_found", "tr") == "❌ Komut bulunamadı!"


def test_de_value_interpolates_placeholders(monkeypatch):
    monkeypatch.setitem(
        i18n._LOCALES["de"], "errors.missing_argument", "❌ Fehlendes Argument: `{param}`"
    )
    assert t("errors.missing_argument", "de", param="amount") == "❌ Fehlendes Argument: `amount`"


def test_de_has_key_checks_exact_locale(monkeypatch):
    # Catalog is complete; remove the key to exercise the exact-locale check.
    monkeypatch.delitem(i18n._LOCALES["de"], "errors.command_not_found", raising=False)
    assert has_key("errors.command_not_found", "de") is False
    monkeypatch.setitem(i18n._LOCALES["de"], "errors.command_not_found", "❌ Befehl nicht gefunden!")
    assert has_key("errors.command_not_found", "de") is True
    assert has_key("errors.command_not_found", "de-DE") is True


def test_de_plural_prefers_german_then_falls_back_to_english(monkeypatch):
    monkeypatch.setitem(i18n._LOCALES["en"], "test.points_one", "You gained {amount} point!")
    monkeypatch.setitem(i18n._LOCALES["en"], "test.points_other", "You gained {amount} points!")
    # No de entry yet: de uses the en one/other forms (de -> en chain).
    assert plural("test.points", 1, "de", amount=1) == "You gained 1 point!"
    assert plural("test.points", 5, "de", amount=5) == "You gained 5 points!"
    monkeypatch.setitem(i18n._LOCALES["de"], "test.points_one", "Du hast {amount} Punkt erhalten!")
    monkeypatch.setitem(
        i18n._LOCALES["de"], "test.points_other", "Du hast {amount} Punkte erhalten!"
    )
    assert plural("test.points", 1, "de", amount=1) == "Du hast 1 Punkt erhalten!"
    assert plural("test.points", 5, "de", amount=5) == "Du hast 5 Punkte erhalten!"


# ---------------------------------------------------------------------------
# French (fr): supported locale, empty skeleton catalog (transition period)
# Parity is NOT required yet; fr keys must only ever be a subset of en.
# ---------------------------------------------------------------------------


def test_fr_missing_key_falls_back_to_english(monkeypatch):
    # fr catalog starts empty; a missing fr key uses the fr -> en chain.
    monkeypatch.delitem(i18n._LOCALES["fr"], "errors.command_not_found", raising=False)
    assert t("errors.command_not_found", "fr") == "❌ Command not found!"
    assert t("errors.command_not_found", "fr-FR") == "❌ Command not found!"
    monkeypatch.delitem(i18n._LOCALES["fr"], "common.yes", raising=False)
    assert t("common.yes", "fr") == t("common.yes", "en")


def test_fr_fallback_to_english_does_not_warn(caplog, monkeypatch):
    monkeypatch.delitem(i18n._LOCALES["fr"], "errors.command_not_found", raising=False)
    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        assert t("errors.command_not_found", "fr") == "❌ Command not found!"
    assert not [r for r in caplog.records if r.levelno == logging.WARNING]


def test_fr_missing_key_everywhere_returns_key_itself():
    assert t("errors.no_such_key", "fr") == "errors.no_such_key"


def test_fr_value_present_returns_french_text(monkeypatch):
    monkeypatch.setitem(
        i18n._LOCALES["fr"], "errors.command_not_found", "❌ Commande introuvable !"
    )
    assert t("errors.command_not_found", "fr") == "❌ Commande introuvable !"
    assert t("errors.command_not_found", "fr-FR") == "❌ Commande introuvable !"
    # Other locales are unaffected by the injected fr entry.
    assert t("errors.command_not_found", "en") == "❌ Command not found!"
    assert t("errors.command_not_found", "tr") == "❌ Komut bulunamadı!"


def test_fr_value_interpolates_placeholders(monkeypatch):
    monkeypatch.setitem(
        i18n._LOCALES["fr"], "errors.missing_argument", "❌ Argument manquant : `{param}`"
    )
    assert t("errors.missing_argument", "fr", param="amount") == "❌ Argument manquant : `amount`"


def test_fr_has_key_checks_exact_locale(monkeypatch):
    monkeypatch.delitem(i18n._LOCALES["fr"], "errors.command_not_found", raising=False)
    assert has_key("errors.command_not_found", "fr") is False
    monkeypatch.setitem(i18n._LOCALES["fr"], "errors.command_not_found", "❌ Commande introuvable !")
    assert has_key("errors.command_not_found", "fr") is True
    assert has_key("errors.command_not_found", "fr-FR") is True


def test_fr_plural_prefers_french_then_falls_back_to_english(monkeypatch):
    monkeypatch.setitem(i18n._LOCALES["en"], "test.points_one", "You gained {amount} point!")
    monkeypatch.setitem(i18n._LOCALES["en"], "test.points_other", "You gained {amount} points!")
    # No fr entry yet: fr uses the en one/other forms (fr -> en chain).
    assert plural("test.points", 1, "fr", amount=1) == "You gained 1 point!"
    assert plural("test.points", 5, "fr", amount=5) == "You gained 5 points!"
    monkeypatch.setitem(i18n._LOCALES["fr"], "test.points_one", "Vous avez gagné {amount} point !")
    monkeypatch.setitem(
        i18n._LOCALES["fr"], "test.points_other", "Vous avez gagné {amount} points !"
    )
    assert plural("test.points", 1, "fr", amount=1) == "Vous avez gagné 1 point !"
    assert plural("test.points", 5, "fr", amount=5) == "Vous avez gagné 5 points !"


# ---------------------------------------------------------------------------
# plural()
# ---------------------------------------------------------------------------


@pytest.fixture
def plural_catalog(monkeypatch):
    monkeypatch.setitem(i18n._LOCALES["en"], "test.points_one", "You gained {amount} point!")
    monkeypatch.setitem(i18n._LOCALES["en"], "test.points_other", "You gained {amount} points!")
    monkeypatch.setitem(i18n._LOCALES["tr"], "test.points", "{amount} puan kazandın!")


def test_plural_english_one_and_other(plural_catalog):
    assert plural("test.points", 1, "en", amount=1) == "You gained 1 point!"
    assert plural("test.points", 5, "en", amount=5) == "You gained 5 points!"
    assert plural("test.points", 0, "en", amount=0) == "You gained 0 points!"


def test_plural_turkish_uses_single_form(plural_catalog):
    assert plural("test.points", 1, "tr", amount=1) == "1 puan kazandın!"
    assert plural("test.points", 5, "tr", amount=5) == "5 puan kazandın!"


def test_plural_exposes_count_placeholder(plural_catalog):
    monkeypatch_text = "{count} point(s)"
    i18n._LOCALES["en"]["test.counted_one"] = monkeypatch_text
    i18n._LOCALES["en"]["test.counted_other"] = monkeypatch_text
    assert plural("test.counted", 1, "en") == "1 point(s)"
    assert plural("test.counted", 7, "en") == "7 point(s)"


def test_plural_falls_back_to_english_form_when_turkish_missing(monkeypatch):
    monkeypatch.setitem(i18n._LOCALES["en"], "test.thing_one", "one thing")
    monkeypatch.setitem(i18n._LOCALES["en"], "test.thing_other", "things")
    assert plural("test.thing", 1, "tr") == "one thing"
    assert plural("test.thing", 3, "tr") == "things"


def test_plural_missing_key_returns_key_itself():
    assert plural("test.absent", 1, "en") == "test.absent"
    assert plural("test.absent", 9, "tr") == "test.absent"


def test_plural_missing_param_keeps_placeholder(plural_catalog):
    assert plural("test.points", 2, "en") == "You gained {amount} points!"


# ---------------------------------------------------------------------------
# has_key() and reload_locales()
# ---------------------------------------------------------------------------


def test_has_key_checks_exact_locale():
    assert has_key("errors.command_not_found", "en") is True
    assert has_key("errors.command_not_found", "tr") is True
    assert has_key("errors.no_such_key", "en") is False


def test_has_key_has_no_fallback(monkeypatch):
    monkeypatch.delitem(i18n._LOCALES["tr"], "errors.command_not_found")
    assert has_key("errors.command_not_found", "tr") is False
    assert has_key("errors.command_not_found", "en") is True


def test_reload_locales_rereads_files(tmp_path, monkeypatch):
    (tmp_path / "en.json").write_text(
        json.dumps({"common": {"yes": "Affirmative"}}), encoding="utf-8"
    )
    (tmp_path / "tr.json").write_text(
        json.dumps({"common": {"yes": "Olumlu"}}), encoding="utf-8"
    )
    (tmp_path / "de.json").write_text(
        json.dumps({"common": {"yes": "Ja"}}), encoding="utf-8"
    )
    (tmp_path / "fr.json").write_text(
        json.dumps({"common": {"yes": "Oui"}}), encoding="utf-8"
    )
    monkeypatch.setattr(i18n, "_LOCALES_DIR", tmp_path)
    reload_locales()
    assert t("common.yes", "en") == "Affirmative"
    assert t("common.yes", "tr") == "Olumlu"
    assert t("common.yes", "de") == "Ja"
    assert t("common.yes", "fr") == "Oui"


def test_reload_locales_clears_missing_key_warnings(caplog):
    with caplog.at_level(logging.WARNING, logger=LOGGER_NAME):
        t("errors.no_such_key", "en")
        reload_locales()
        t("errors.no_such_key", "en")
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 2


# ---------------------------------------------------------------------------
# Locale files: en/tr parity (keys and placeholders) for every key
# ---------------------------------------------------------------------------


def test_locale_files_exist_and_are_valid_json():
    for locale in SUPPORTED_LOCALES:
        path = LOCALES_DIR / f"{locale}.json"
        assert path.is_file(), f"missing locale file: {path}"
        _raw_catalog(locale)  # raises if invalid JSON


def test_en_tr_key_parity():
    en_base = {_base_key(k) for k in _raw_catalog("en")}
    tr_keys = set(_raw_catalog("tr"))
    assert en_base == tr_keys


def test_fr_is_subset_of_en():
    # Transition period: fr parity is not required (empty skeleton, filled
    # by parallel translation cards), but every fr key that does exist must
    # be a real en key — never a key en does not have.
    en_keys = set(_raw_catalog("en"))
    fr_keys = set(_raw_catalog("fr"))
    assert fr_keys <= en_keys
    # Any fr value present must carry the same placeholders as its en source.
    en_catalog = _raw_catalog("en")
    fr_catalog = _raw_catalog("fr")
    for key, fr_text in fr_catalog.items():
        assert set(PLACEHOLDER.findall(fr_text)) == set(PLACEHOLDER.findall(en_catalog[key])), key


def test_es_is_exact_en_parity():
    # G19: the Spanish catalog was shipped as a full EN-parity translation,
    # so its key set (plural suffixes included) and per-key placeholder
    # sets must match EN exactly — no subset/transition allowance.
    en_catalog = _raw_catalog("en")
    es_catalog = _raw_catalog("es")
    assert set(es_catalog) == set(en_catalog)
    for key, es_text in es_catalog.items():
        assert set(PLACEHOLDER.findall(es_text)) == set(PLACEHOLDER.findall(en_catalog[key])), key


def test_turkish_file_has_no_english_plural_suffixes():
    for key in _raw_catalog("tr"):
        assert not key.endswith("_one") and not key.endswith("_other"), key


def test_en_tr_placeholder_parity_for_every_key():
    en_catalog = _raw_catalog("en")
    tr_catalog = _raw_catalog("tr")
    en_by_base = {}
    for key, text in en_catalog.items():
        en_by_base.setdefault(_base_key(key), set()).update(PLACEHOLDER.findall(text))
    for base_key, en_params in en_by_base.items():
        tr_text = tr_catalog[base_key]
        assert set(PLACEHOLDER.findall(tr_text)) == en_params, base_key


def test_every_locale_value_is_a_nonempty_string():
    for locale in SUPPORTED_LOCALES:
        for key, text in _raw_catalog(locale).items():
            assert isinstance(text, str) and text.strip(), f"{locale}:{key}"


def test_module_catalog_matches_locale_files():
    for locale in SUPPORTED_LOCALES:
        assert i18n._LOCALES[locale] == _raw_catalog(locale)


def test_seeded_error_and_common_keys_present():
    # de is an empty skeleton during the transition period (no parity yet),
    # so the seeded-key check applies to en/tr only; de is covered by the
    # fallback tests above.
    for locale in ("en", "tr"):
        catalog = _raw_catalog(locale)
        assert "errors.command_not_found" in catalog
        assert "errors.missing_argument" in catalog
        assert "errors.unexpected_error" in catalog
        assert "common.yes" in catalog
        assert "common.cancel" in catalog
        assert "common.loading" in catalog
