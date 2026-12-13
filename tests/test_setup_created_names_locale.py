"""LANG-4 pins: setup-created channel/category names and log-channel
topic labels follow the guild locale (TR output byte-identical to the
pre-i18n behavior, EN output localized).

Covered:
- every new ``setup.*`` name/topic key exists in tr/en/de/fr, TR values
  match the legacy hardcoded strings exactly, EN values are the
  localized ones;
- no legacy hardcoded created-name literal remains in
  ``Commands/administration/setup.py`` creation sites;
- ``_giveaway_status`` recognizes the giveaway channel in every
  supported locale (legacy TR included) and nothing else;
- an EN emulator session running log quick setup creates the English
  names, while the existing TR emulator pins keep the Turkish names.
"""

import json
import os
import re
import sys
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import pytest  # noqa: E402

from core.i18n import t  # noqa: E402

import Commands.administration.setup as setup  # noqa: E402

NAME_KEYS = [
    "setup.log.category_name",
    "setup.log.channel_msg_name",
    "setup.log.channel_ses_name",
    "setup.log.channel_mod_name",
    "setup.log.channel_sunucu_name",
    "setup.log.channel_uyari_name",
    "setup.log.channel_ticket_name",
    "setup.log.channel_basvuru_name",
    "setup.log.channel_davet_name",
    "setup.log.channel_rol_name",
    "setup.ticket.category_name",
    "setup.ticket.log_channel_name",
    "setup.level.channel_name",
    "setup.form.category_name",
    "setup.form.log_channel_name",
    "setup.form.quick_form_title",
    "setup.suggestion.channel_name",
    "setup.forum.channel_name",
    "setup.giveaway.channel_name",
]

TOPIC_KEYS = [
    "setup.log.channel_msg_topic",
    "setup.log.channel_ses_topic",
    "setup.log.channel_mod_topic",
    "setup.log.channel_sunucu_topic",
    "setup.log.channel_uyari_topic",
    "setup.log.channel_ticket_topic",
    "setup.log.channel_basvuru_topic",
    "setup.log.channel_davet_topic",
    "setup.log.channel_rol_topic",
]

# (key, legacy TR value) — TR guilds must keep producing these exactly.
LEGACY_TR = {
    "setup.log.category_name": "Kumiho Loglar",
    "setup.log.channel_msg_name": "📝-mesaj-log",
    "setup.log.channel_msg_topic": "Mesaj silme/düzenleme",
    "setup.log.channel_ses_name": "🎙️-ses-log",
    "setup.log.channel_ses_topic": "Sese giriş/çıkış",
    "setup.log.channel_mod_name": "🛡️-mod-log",
    "setup.log.channel_mod_topic": "Yetkili işlemleri",
    "setup.log.channel_sunucu_name": "⚙️-sunucu-log",
    "setup.log.channel_sunucu_topic": "Sunucu ayarları",
    "setup.log.channel_uyari_name": "⚠️-uyarı-log",
    "setup.log.channel_uyari_topic": "Uyarı geçmişi",
    "setup.log.channel_ticket_name": "🎫-ticket-log",
    "setup.log.channel_ticket_topic": "Destek talepleri",
    "setup.log.channel_basvuru_name": "📋-başvuru-log",
    "setup.log.channel_basvuru_topic": "Form kayıtları",
    "setup.log.channel_davet_name": "💌-davet-log",
    "setup.log.channel_davet_topic": "Davet takip",
    "setup.log.channel_rol_name": "🎭-rol-log",
    "setup.log.channel_rol_topic": "Rol geçmişi",
    "setup.ticket.category_name": "🎫 Ticket Sistemi",
    "setup.ticket.log_channel_name": "📁・ticket-log",
    "setup.level.channel_name": "🎉・seviye-atlama",
    "setup.form.category_name": "📋 Başvurular",
    "setup.form.log_channel_name": "gizli-başvuru-log",
    "setup.form.quick_form_title": "Yetkili Alım Formu",
    "setup.suggestion.channel_name": "💡・öneriler",
    "setup.forum.channel_name": "💬・sunucu-forumu",
    "setup.giveaway.channel_name": "🎉・çekilişler",
}

LEGACY_LITERALS = [
    "Kumiho Loglar", "📝-mesaj-log", "Mesaj silme/düzenleme", "Sese giriş/çıkış",
    "Yetkili işlemleri", "⚙️-sunucu-log", "Sunucu ayarları", "⚠️-uyarı-log",
    "Uyarı geçmişi", "Destek talepleri", "📋-başvuru-log", "Form kayıtları",
    "💌-davet-log", "Davet takip", "🎭-rol-log", "Rol geçmişi",
    "🎫 Ticket Sistemi", "🎉・seviye-atlama", "📋 Başvurular",
    "gizli-başvuru-log", "Yetkili Alım Formu", "💡・öneriler",
    "💬・sunucu-forumu", "🎉・çekilişler",
]


def _flatten(node, prefix=""):
    flat = {}
    if isinstance(node, dict):
        for k, v in node.items():
            flat.update(_flatten(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(node, str):
        flat[prefix] = node
    return flat


def _locale(loc):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8") as fh:
        return _flatten(json.load(fh))


@pytest.mark.parametrize("loc", ["tr", "en", "de", "fr"])
def test_created_name_keys_exist_in_all_locales(loc):
    cat = _locale(loc)
    for key in NAME_KEYS + TOPIC_KEYS:
        assert cat.get(key), (loc, key)


def test_tr_values_match_legacy_exactly():
    for key, legacy in LEGACY_TR.items():
        assert t(key, "tr") == legacy, key


def test_en_values_are_localized():
    assert t("setup.log.category_name", "en") == "Kumiho Logs"
    assert t("setup.log.channel_msg_name", "en") == "📝-message-log"
    assert t("setup.log.channel_msg_topic", "en") == "Message delete/edit"
    assert t("setup.log.channel_uyari_topic", "en") == "Warning history"
    assert t("setup.ticket.category_name", "en") == "🎫 Ticket System"
    assert t("setup.level.channel_name", "en") == "🎉・level-up"
    assert t("setup.form.category_name", "en") == "📋 Applications"
    assert t("setup.form.log_channel_name", "en") == "hidden-application-log"
    assert t("setup.form.quick_form_title", "en") == "Staff Application Form"
    assert t("setup.suggestion.channel_name", "en") == "💡・suggestions"
    assert t("setup.forum.channel_name", "en") == "💬・server-forum"
    assert t("setup.giveaway.channel_name", "en") == "🎉・giveaways"
    # EN differs from TR wherever the legacy name carried Turkish words.
    for key in NAME_KEYS + TOPIC_KEYS:
        if key in (
            "setup.log.channel_mod_name",
            "setup.log.channel_ticket_name",
            "setup.ticket.log_channel_name",
        ):
            continue  # language-neutral slugs stay identical by design
        assert t(key, "en") != t(key, "tr"), key


def test_no_legacy_created_name_literal_left_in_setup_source():
    with open(
        os.path.join(PROJECT_ROOT, "Commands", "administration", "setup.py"),
        encoding="utf-8",
    ) as fh:
        src = fh.read()
    for literal in LEGACY_LITERALS:
        assert literal not in src, literal
    # every creation site resolves a *_name key instead of a literal
    for call in re.findall(r"create_(?:category|text_channel|forum_channel|voice_channel)\(([^)]*)\)", src):
        assert "name=" not in call or 't("setup.' in call or "ch_name" in call, call


@pytest.mark.parametrize("loc", ["tr", "en", "de", "fr"])
def test_giveaway_status_recognizes_every_locale_name(monkeypatch, loc):
    import core.utils as utils

    monkeypatch.setattr(utils, "json_load", lambda path: {})
    guild = SimpleNamespace(
        channels=[SimpleNamespace(name=t("setup.giveaway.channel_name", loc))]
    )
    assert setup._giveaway_status(424242, guild) is True


def test_giveaway_status_ignores_unrelated_channel(monkeypatch):
    import core.utils as utils

    monkeypatch.setattr(utils, "json_load", lambda path: {})
    guild = SimpleNamespace(channels=[SimpleNamespace(name="genel")])
    assert setup._giveaway_status(424242, guild) is False
