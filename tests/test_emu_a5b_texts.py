"""FIX-EMU-A5b (t_c449f609) regression pins.

Covers EMU-09/16/20/22/23 text-bundle acceptance:
- tour closing no longer claims every category was seen (4 locales)
- moderation tour entries are prefix-first and mention warn/history surfaces
- language panel offers DE/FR and confirms in a single new-language line
- cmd.ticket.help + the systematic docstring scan keys exist in 4 locales
"""
import asyncio
import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-test")

import pytest  # noqa: E402

import core.onboarding as ob  # noqa: E402
from core.i18n import has_key, t  # noqa: E402

LOCALES = ("tr", "en", "de", "fr")


def run(coro):
    return asyncio.run(coro)


# --- EMU-09: neutral tour closing -------------------------------------------

@pytest.mark.parametrize("loc,claim", [
    ("tr", "Tüm kategorileri gördün"),
    ("en", "seen every category"),
    ("de", "alle Kategorien gesehen"),
    ("fr", "toutes les catégories"),
])
def test_tour_done_body_makes_no_universal_claim(loc, claim):
    body = t("tour.done_body", loc)
    assert claim not in body
    assert body != "tour.done_body"  # key resolved, not echoed
    assert len(body) > 30


# --- EMU-22/23: moderation tour entries -------------------------------------

def test_moderation_entries_are_prefix_first():
    usages = [u for u, _ in ob.get_category("moderasyon")["entries"]]
    assert usages, "moderation category needs entries"
    assert all(u.startswith("f.") for u in usages), usages
    assert "f.purge" in usages and "f.modpanel" in usages


def test_moderation_entries_mention_warn_and_history_surfaces():
    usages = [u for u, _ in ob.get_category("moderasyon")["entries"]]
    assert "f.warn" in usages
    assert "f.modlogs" in usages
    for loc in LOCALES:
        for key in ("tour.entry_warn", "tour.entry_modlogs", "tour.entry_modpanel"):
            assert has_key(key, loc), (key, loc)
            assert t(key, loc) != key
    # panel entry names its History surface; warn entry names Undo
    assert "Geçmiş" in t("tour.entry_modpanel", "tr")
    assert "Geri Al" in t("tour.entry_warn", "tr")


# --- EMU-16: language panel --------------------------------------------------


class _FakeDB:
    def __init__(self):
        self.users = {}

    async def set_user_locale(self, user_id, locale, source="explicit"):
        self.users[str(user_id)] = (locale, source)

    async def execute(self, query, *args):
        q = " ".join(str(query).split()).upper()
        if q.startswith("INSERT OR REPLACE INTO USER_PREFERENCES"):
            self.users[str(args[0])] = (str(args[1]), str(args[2]))
        return None

    async def fetchone(self, query, *args):
        return None


class _FakeResponse:
    def __init__(self):
        self.edit_message = AsyncMock()
        self.send_message = AsyncMock()
        self.defer = AsyncMock()


def _panel(db, active="tr", guild_locale="en", can_manage=True):
    from Commands.administration.language import LanguagePanelView

    bot = SimpleNamespace(db=db)
    return LanguagePanelView(
        bot, owner_id=1, active_locale=active, user_locale=active,
        guild_locale=guild_locale, guild_id=9, can_manage=can_manage,
    )


def _button(view, custom_id):
    return next(c for c in view.children if getattr(c, "custom_id", None) == custom_id)


def test_language_panel_offers_all_four_languages():
    from Commands.administration.language import SUPPORTED

    assert SUPPORTED == ("tr", "en", "de", "fr", "es")
    view = _panel(_FakeDB())
    for code in ("de", "fr", "es"):
        assert _button(view, f"lang_{code}").disabled is False
        assert _button(view, f"guild_{code}")  # manager row too
    # row 0 must fit Discord's 5-per-row limit (5 languages; reset sits on row 1)
    assert sum(1 for c in view.children if c.row == 0) <= 5


def test_select_francais_confirms_single_line_in_new_language():
    db = _FakeDB()
    user = SimpleNamespace(id=1)
    guild = SimpleNamespace(id=9, owner_id=999)
    view = _panel(db, active="tr")
    ix = SimpleNamespace(
        user=user, guild=guild, bot=view.bot, response=_FakeResponse(),
    )
    run(_button(view, "lang_fr").callback(ix))
    assert db.users["1"][0] == "fr"
    embed = ix.response.edit_message.call_args.kwargs["embed"]
    assert "Langue définie sur le français." in embed.description
    assert "Dil Türkçe olarak ayarlandı." not in embed.description
    assert "Language set to English." not in embed.description
    assert embed.description.count("✅") == 1
    # undo path still offered
    assert _button(view, "lang_undo") is not None


def test_guild_confirm_other_uses_current_guild_locale():
    from Commands.administration.language import GuildLocaleConfirmView

    panel = SimpleNamespace(guild_locale="de", active_locale="tr")
    view = GuildLocaleConfirmView(
        SimpleNamespace(db=_FakeDB()), 1, "fr", panel, loc="tr"
    )
    desc = view.build_embed().description
    assert "Deutsch" in desc  # {other} = current guild default (de)
    assert "Français" in desc  # {target}


# --- EMU-20: cmd.*.help systematic keys --------------------------------------

# The 77 keys from the 2026-12-13 runtime scan (302 commands walked;
# docstring present but no cmd.*.help key). Children use dashed keys.
SCAN_KEYS = [
    "8ball", "bite", "blush", "boop", "carpanpanel", "cat", "choose",
    "clearwarn", "coinflip", "create_channel", "cry", "cuddle", "dance",
    "delete_channel", "dog", "fact", "formpanel", "forumpanel", "funpanel",
    "highfive", "howaustic", "howgay", "hug", "iq", "joke", "kiss", "laugh",
    "lick", "love", "meme", "mock", "modlogs", "pat", "poke", "punch",
    "roll", "rps", "say", "slap", "tickle", "trivia", "vdeafen",
    "vdisconnect", "vmove", "vmute", "vundeafen", "vunmute", "warns",
    "wave", "whitelistpanel", "yeet",
    "automod-whitelist-add", "automod-whitelist-remove",
    "farm-harvest", "farm-plant", "farm-status", "farm-water",
    "forum-create", "forum-delete", "forum-post",
    "forum_create", "forum_delete", "forum_post",
    "inventory-use", "owner-ban",
    "panel-permission-add", "panel-permission-list", "panel-permission-remove",
    "perk-color", "perk-title",
    "rage", "rage-add", "rage-list", "rage-remove",
    "ticket", "ticket-add", "ticket-remove",
]


@pytest.mark.parametrize("loc", LOCALES)
def test_scan_cmd_help_keys_exist_in_all_locales(loc):
    for key in SCAN_KEYS:
        full = f"cmd.{key}.help"
        assert has_key(full, loc), full
        value = t(full, loc)
        assert value != full and len(value) >= 3


def test_ticket_help_is_localized_not_the_docstring():
    assert t("cmd.ticket.help", "tr") == "Destek bileti kurulum panelini açar."
    assert t("cmd.ticket.help", "en") == "Opens the support ticket setup panel."
    assert t("cmd.ticket.help", "tr") != t("cmd.ticket.help", "en")
