"""FIX-R6-P9: the help tour must surface AutoMod, giveaway and private voice.

Evaluation N8/N16/N11: none of the three surfaces was reachable from
``f.tur``. These tests pin the three new entries, their locale keys in
all four locales, and the unchanged pre-existing entries.
"""

import json
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import core.onboarding as ob  # noqa: E402
from core.i18n import t  # noqa: E402

NEW_SURFACES = (
    ("moderasyon", "f.automod", "tour.entry_automod"),
    ("eglence", "/giveaway", "tour.entry_giveaway"),
    ("genel", "/oda-kurulum", "tour.entry_oda_kurulum"),
)

PRE_EXISTING = {
    "genel": ["/ping", "/about", "/avatar", "/userinfo", "/owners"],
    "eglence": ["/8ball", "/trivia", "/joke", "/meme", "/dog", "/cat"],
    "ekonomi": ["/daily", "/wallet", "/work", "/profile"],
    "seviye": ["/rank", "/leaderboard xp", "/level"],
    "bilet": ["/ticket", "/ticket setup"],
    "moderasyon": ["f.modpanel", "f.kick", "f.ban", "f.purge", "f.warn", "f.modlogs"],
}


def test_three_surfaces_are_tour_entries():
    for category_key, usage, _key in NEW_SURFACES:
        usages = [u for u, _desc in ob.get_category(category_key)["entries"]]
        assert usage in usages, (category_key, usage, usages)


def test_three_surfaces_render_on_category_embeds_tr_and_en():
    for category_key, usage, locale_key in NEW_SURFACES:
        for loc in ("tr", "en"):
            embed = ob.build_category_embed(category_key, locale=loc)
            fields = {f.name: f.value for f in embed.fields}
            assert f"`{usage}`" in fields, (category_key, usage, loc)
            assert fields[f"`{usage}`"] == t(locale_key, loc)
            assert fields[f"`{usage}`"] != locale_key


def test_new_entry_locale_keys_exist_in_all_four_locales():
    for loc in ("tr", "en", "de", "fr"):
        with open(os.path.join(PROJECT_ROOT, "locales", f"{loc}.json"), encoding="utf-8") as fh:
            tour = json.load(fh)["tour"]
        for _category_key, _usage, locale_key in NEW_SURFACES:
            bare = locale_key.split(".", 1)[1]
            value = tour.get(bare, "")
            assert value.strip(), (loc, locale_key)
            assert value.endswith("."), (loc, locale_key, value)


def test_moderasyon_stays_f_prefixed_with_automod_last():
    usages = [u for u, _desc in ob.get_category("moderasyon")["entries"]]
    assert all(u.startswith("f.") for u in usages)
    assert usages[-1] == "f.automod"


def test_pre_existing_entries_unchanged_and_in_order():
    for category_key, expected in PRE_EXISTING.items():
        usages = [u for u, _desc in ob.get_category(category_key)["entries"]]
        # Every pre-existing entry is still present, in its original order,
        # before any newly appended entry.
        assert usages[: len(expected)] == expected, (category_key, usages)


def test_no_category_added_or_removed():
    assert [c["key"] for c in ob.CATEGORIES] == [
        "genel",
        "eglence",
        "ekonomi",
        "seviye",
        "bilet",
        "moderasyon",
    ]
