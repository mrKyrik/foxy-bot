"""Pin test: every ``events.messages.*`` key referenced by
``Events/messages.py`` must exist in all four locales (FIX-R7-P1).

Regression guard for EVALUATION-EMU-R7 finding 3b: the edit/delete log
embeds rendered raw i18n keys because their locale entries were missing
in tr/en/de/fr alike. Plural forms follow ``core/i18n.py``: TR uses the
single base key, EN/DE/FR use ``_one``/``_other``.
"""

import re
from pathlib import Path

import pytest

from core.i18n import SUPPORTED_LOCALES, has_key, plural, reload_locales, t

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE = PROJECT_ROOT / "Events" / "messages.py"

# The exact key set the log embeds are built from. If Events/messages.py
# gains a new events.messages.* key, this pin must be extended in the same
# change (and the key added to all four locales).
EXPECTED_KEYS = {
    "events.messages.attachments_field",
    "events.messages.bulk_deleted",
    "events.messages.bulk_deleted_title",
    "events.messages.bulk_samples_field",
    "events.messages.content_field",
    "events.messages.deleted_desc",
    "events.messages.deleted_title",
    "events.messages.diff_field",
    "events.messages.edited_desc",
    "events.messages.edited_title",
    "events.messages.footer_ids",
    "events.messages.mod_deleted_desc",
    "events.messages.mod_deleted_title",
    "events.messages.new_message_field",
    "events.messages.no_content",
    "events.messages.old_message_field",
    "events.messages.suppressed_note",
}

# Placeholders each parameterized key must carry (from the call sites in
# Events/messages.py); parameter-free keys must carry none beyond these.
EXPECTED_PLACEHOLDERS = {
    "events.messages.bulk_deleted": {"count", "channel"},
    "events.messages.deleted_desc": {"author", "channel"},
    "events.messages.edited_desc": {"author", "channel", "url"},
    "events.messages.footer_ids": {"user_id", "message_id"},
    "events.messages.mod_deleted_desc": {"actor", "author", "channel"},
    "events.messages.suppressed_note": {"count"},
}

_PLACEHOLDER_RE = re.compile(r"\{(\w+)\}")


@pytest.fixture(autouse=True)
def fresh_catalog():
    reload_locales()
    yield
    reload_locales()


def _referenced_keys():
    """(all keys, plural keys) referenced via t()/plural() in the source."""
    src = SOURCE.read_text(encoding="utf-8")
    plain = set(re.findall(r'\bt\("(events\.messages\.[^"]+)"', src))
    plur = set(re.findall(r'\bplural\("(events\.messages\.[^"]+)"', src))
    return plain | plur, plur


def _required_forms(key, plural_keys, locale):
    if key in plural_keys:
        return [key] if locale == "tr" else [f"{key}_one", f"{key}_other"]
    return [key]


def test_events_messages_key_set_is_pinned():
    keys, _plural_keys = _referenced_keys()
    assert keys == EXPECTED_KEYS


@pytest.mark.parametrize("locale", SUPPORTED_LOCALES)
def test_every_events_messages_key_exists_in_locale(locale):
    keys, plural_keys = _referenced_keys()
    missing = [
        form
        for key in sorted(keys)
        for form in _required_forms(key, plural_keys, locale)
        if not has_key(form, locale)
    ]
    assert missing == [], f"missing in {locale}: {missing}"


def _flatten(node, prefix=""):
    flat = {}
    for key, value in node.items():
        dotted = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten(value, dotted))
        else:
            flat[dotted] = value
    return flat


@pytest.mark.parametrize("locale", SUPPORTED_LOCALES)
def test_events_messages_placeholders_match_call_sites(locale):
    import json

    catalog = _flatten(
        json.loads((PROJECT_ROOT / "locales" / f"{locale}.json").read_text(encoding="utf-8"))
    )
    keys, plural_keys = _referenced_keys()
    for key in sorted(keys):
        for form in _required_forms(key, plural_keys, locale):
            expected = EXPECTED_PLACEHOLDERS.get(key, set())
            found = set(_PLACEHOLDER_RE.findall(catalog[form]))
            assert found == expected, f"{form} ({locale}): {sorted(found)} != {sorted(expected)}"


@pytest.mark.parametrize("locale", SUPPORTED_LOCALES)
@pytest.mark.parametrize("count", [1, 3])
def test_bulk_deleted_renders_without_raw_key(locale, count):
    # plural() must resolve to a real sentence in every locale: TR uses the
    # base key for any count, the others switch _one/_other at count == 1.
    text = plural("events.messages.bulk_deleted", count, locale, channel="<#2001>")
    assert text != "events.messages.bulk_deleted"
    assert "{count}" not in text
    assert "{channel}" not in text
    assert str(count) in text
    assert "<#2001>" in text


@pytest.mark.parametrize("locale", SUPPORTED_LOCALES)
def test_parameterized_keys_render_fully(locale):
    samples = [
        t("events.messages.mod_deleted_desc", locale, actor="<@9>", author="<@7>", channel="<#2001>"),
        t("events.messages.deleted_desc", locale, author="<@7>", channel="<#2001>"),
        t(
            "events.messages.edited_desc",
            locale,
            author="<@7>",
            channel="<#2001>",
            url="https://discord.com/channels/1/2/3",
        ),
        t("events.messages.footer_ids", locale, user_id=7, message_id=42),
    ]
    for text in samples:
        assert not text.startswith("events.messages."), text
        assert _PLACEHOLDER_RE.search(text) is None, text
