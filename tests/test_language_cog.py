"""I18N-S1 tests: /language panel, guild default row, setup language view,
backfill/delete helpers.

Fake-DB / fake-interaction pattern follows tests/test_i18n_store.py and
tests/test_slash_final5_g6.py: no live Discord or Oracle, asyncio.run
around coroutines.
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("TOKEN", "dummy-token-for-test")

import pytest  # noqa: E402

from core import i18n_store  # noqa: E402


def run(coro):
    return asyncio.run(coro)


class FakeDB:
    """In-memory DB: locale accessors + execute() simulation for the
    DELETE / INSERT OR IGNORE statements the store helpers issue."""

    def __init__(self):
        self.users = {}    # user_id -> (locale, source)
        self.guilds = {}   # guild_id -> default_locale
        self.executed = []  # (query, args)
        self.fail_execute = False

    async def get_user_locale(self, user_id):
        return self.users.get(str(user_id))

    async def set_user_locale(self, user_id, locale, source="explicit"):
        self.users[str(user_id)] = (locale, source)

    async def get_guild_locale(self, guild_id):
        return self.guilds.get(str(guild_id))

    async def set_guild_locale(self, guild_id, locale):
        self.guilds[str(guild_id)] = locale

    async def execute(self, query, *args):
        self.executed.append((query, args))
        if self.fail_execute:
            raise RuntimeError("ORA-03135: connection lost")
        q = " ".join(str(query).split()).upper()
        if q.startswith("DELETE FROM USER_PREFERENCES"):
            self.users.pop(str(args[0]), None)
        elif q.startswith("INSERT OR IGNORE INTO GUILD_PREFERENCES"):
            # INSERT OR IGNORE: existing row wins.
            self.guilds.setdefault(str(args[0]), str(args[1]))
        elif q.startswith("INSERT OR REPLACE INTO GUILD_PREFERENCES"):
            self.guilds[str(args[0])] = str(args[1])
        elif q.startswith("INSERT OR REPLACE INTO USER_PREFERENCES"):
            self.users[str(args[0])] = (str(args[1]), str(args[2]))
        return None

    async def fetchone(self, query, *args):
        q = " ".join(str(query).split()).upper()
        if "FROM GUILD_PREFERENCES" in q:
            value = self.guilds.get(str(args[0]))
            return {"default_locale": value} if value is not None else None
        if "FROM LOG_SETTINGS" in q:
            return self.log_row
        return None

    log_row = None


@pytest.fixture(autouse=True)
def fresh_store():
    i18n_store._user_locale_cache.clear()
    i18n_store._guild_locale_cache.clear()
    i18n_store._user_error_keys.clear()
    yield
    i18n_store._user_locale_cache.clear()
    i18n_store._guild_locale_cache.clear()
    i18n_store._user_error_keys.clear()


# ---------------------------------------------------------------------------
# Store helpers: delete + backfill
# ---------------------------------------------------------------------------


def test_delete_user_locale_removes_row_and_cache():
    db = FakeDB()
    db.users["1"] = ("tr", "explicit")
    assert run(i18n_store.resolve_locale(db, user_id="1")) == "tr"  # cached
    run(i18n_store.delete_user_locale(db, 1))
    assert db.users == {}
    # Cache invalidated: resolution falls through instead of serving "tr".
    assert run(i18n_store.resolve_locale(db, user_id="1")) == "en"
    assert any(q.startswith("DELETE FROM user_preferences") for q, _ in db.executed)


def test_backfill_inserts_tr_only_for_missing_rows():
    db = FakeDB()
    db.guilds["9"] = "en"  # admin already chose English: must not be overwritten
    run(i18n_store.backfill_guild_locales(db, ["9", "10", 11]))
    assert db.guilds == {"9": "en", "10": "tr", "11": "tr"}
    # Idempotent: second sweep changes nothing.
    run(i18n_store.backfill_guild_locales(db, ["9", "10", "11"]))
    assert db.guilds == {"9": "en", "10": "tr", "11": "tr"}


def test_backfill_invalidates_negative_guild_cache():
    db = FakeDB()
    assert run(i18n_store.resolve_locale(db, guild_id="9")) == "en"  # negative-cached
    run(i18n_store.backfill_guild_locales(db, ["9"]))
    assert run(i18n_store.resolve_locale(db, guild_id="9")) == "tr"


# ---------------------------------------------------------------------------
# Fake Discord objects for panel tests
# ---------------------------------------------------------------------------


def _perms(manage=False, admin=False):
    return SimpleNamespace(manage_guild=manage, administrator=admin)


def _fake_user(user_id=1, manage=False, admin=False):
    return SimpleNamespace(
        id=user_id, guild_permissions=_perms(manage, admin), roles=[]
    )


def _fake_channel(cid=555, fail=False):
    channel = SimpleNamespace(id=cid)
    if fail:
        channel.send = AsyncMock(side_effect=RuntimeError("missing access"))
    else:
        channel.send = AsyncMock()
    return channel


def _fake_guild(guild_id=9, owner_id=999, channel=None):
    guild = SimpleNamespace(id=guild_id, owner_id=owner_id)
    guild.get_channel = lambda cid: channel if channel is not None and cid == channel.id else None
    guild.fetch_channel = AsyncMock(return_value=channel)
    return guild


class FakeInteraction:
    def __init__(self, user, guild, bot=None):
        self.user = user
        self.author = user
        self.guild = guild
        self.bot = bot
        self.client = bot
        self.response = SimpleNamespace(
            defer=AsyncMock(),
            edit_message=AsyncMock(),
            send_message=AsyncMock(),
        )
        self.followup = SimpleNamespace(send=AsyncMock())
        self.edit_original_response = AsyncMock()
        self.message = SimpleNamespace(embeds=[])
        self.data = {"values": []}

    def last_embed(self):
        call = (
            self.response.edit_message.call_args
            or self.edit_original_response.call_args
        )
        return call.kwargs.get("embed") if call else None


def _button(view, custom_id):
    return next(c for c in view.children if getattr(c, "custom_id", None) == custom_id)


def _panel(db, user, guild, **kwargs):
    from Commands.administration.language import LanguagePanelView

    bot = SimpleNamespace(db=db)
    return LanguagePanelView(
        bot,
        owner_id=user.id,
        active_locale=kwargs.pop("active_locale", "en"),
        guild_id=guild.id if guild else None,
        **kwargs,
    )


# ---------------------------------------------------------------------------
# Language panel: selection / reset / timeout / undo
# ---------------------------------------------------------------------------


def test_active_language_button_disabled_with_check():
    db = FakeDB()
    user = _fake_user()
    guild = _fake_guild()
    view = _panel(db, user, guild, active_locale="tr", user_locale="tr", guild_locale="en")
    tr_btn = _button(view, "lang_tr")
    en_btn = _button(view, "lang_en")
    assert tr_btn.disabled is True
    assert "✅" in tr_btn.label and "Türkçe" in tr_btn.label
    assert en_btn.disabled is False
    # Summary line shows active + guild default.
    desc = view.build_embed().description
    assert "Şu an: **Türkçe**" in desc
    assert "Sunucu varsayılanı" in desc and "English" in desc


def test_panel_texts_follow_active_locale_single_language():
    db = FakeDB()
    user = _fake_user()
    guild = _fake_guild()
    en_view = _panel(db, user, guild, active_locale="en", user_locale="en", guild_locale="tr", can_manage=True)
    en_embed = en_view.build_embed()
    assert en_embed.title == "🌐 Your language"
    assert "Currently: **English** (your preference)" in en_embed.description
    assert "Server default: **Türkçe**" in en_embed.description
    assert "Pick a language or reset yours." in en_embed.description
    assert "Şu an" not in en_embed.description and "Bir dil seç" not in en_embed.description
    assert _button(en_view, "lang_reset").label == "Reset"
    assert _button(en_view, "guild_tr").label == "Server: Türkçe ✅"  # current guild default
    tr_view = _panel(db, user, guild, active_locale="tr", user_locale="tr", guild_locale="en", can_manage=True)
    tr_embed = tr_view.build_embed()
    assert tr_embed.title == "🌐 Dilin"
    assert "Şu an: **Türkçe** (tercihin)" in tr_embed.description
    assert "Currently" not in tr_embed.description
    assert _button(tr_view, "lang_reset").label == "Sıfırla"
    assert _button(tr_view, "guild_en").label == "Sunucu: English ✅"  # current guild default


def test_select_language_writes_explicit_and_confirms_bilingual():
    # EMU-16: confirmation is a SINGLE line (in the new language); the old language confirmation line is gone.
    # (The test name historically said "bilingual"; the behaviour is now single-line.)
    db = FakeDB()
    db.users["1"] = ("tr", "explicit")
    db.guilds["9"] = "en"
    user = _fake_user()
    guild = _fake_guild()
    view = _panel(
        db, user, guild, active_locale="tr", user_locale="tr", guild_locale="en"
    )
    ix = FakeInteraction(user, guild, bot=view.bot)
    run(_button(view, "lang_en").callback(ix))
    assert db.users["1"] == ("en", "explicit")
    embed = ix.last_embed()
    # EMU-16: new language first AND only; previous-language line removed.
    assert "✅ Language set to English." in embed.description
    assert "✅ Dil Türkçe olarak ayarlandı." not in embed.description
    assert embed.description.count("✅") == 1
    # English button now the disabled/active one; undo appears.
    assert _button(view, "lang_en").disabled is True
    undo = _button(view, "lang_undo")
    assert "Switch back" in undo.label  # the panel language is now EN
    # Cache was refreshed by the store write: resolve sees English.
    assert run(i18n_store.resolve_locale(db, user_id="1", guild_id="9")) == "en"


def test_undo_button_restores_previous_language():
    db = FakeDB()
    db.users["1"] = ("tr", "explicit")
    user = _fake_user()
    guild = _fake_guild()
    view = _panel(db, user, guild, active_locale="tr", user_locale="tr")
    ix = FakeInteraction(user, guild, bot=view.bot)
    run(_button(view, "lang_en").callback(ix))
    run(_button(view, "lang_undo").callback(ix))
    assert db.users["1"] == ("tr", "explicit")
    assert all(getattr(c, "custom_id", None) != "lang_undo" for c in view.children)


def test_reset_deletes_preference_and_names_guild_default():
    db = FakeDB()
    db.users["1"] = ("tr", "explicit")
    db.guilds["9"] = "en"
    user = _fake_user()
    guild = _fake_guild()
    view = _panel(
        db, user, guild, active_locale="tr", user_locale="tr", guild_locale="en"
    )
    ix = FakeInteraction(user, guild, bot=view.bot)
    run(_button(view, "lang_reset").callback(ix))
    assert db.users == {}
    desc = ix.last_embed().description
    assert "Your preference was deleted; the server default now applies" in desc
    assert "English" in desc
    # Active language fell back to the guild default; reset now disabled.
    assert _button(view, "lang_en").disabled is True
    assert _button(view, "lang_reset").disabled is True


def test_panel_timeout_disables_buttons_but_keeps_message():
    db = FakeDB()
    user = _fake_user()
    guild = _fake_guild()
    view = _panel(db, user, guild, active_locale="en", user_locale="en")
    fake_message = SimpleNamespace(edit=AsyncMock(), delete=AsyncMock())
    view.message = fake_message
    run(view.on_timeout())
    assert all(c.disabled for c in view.children)
    fake_message.edit.assert_awaited_once()
    fake_message.delete.assert_not_awaited()


def test_panel_rejects_other_users():
    db = FakeDB()
    user = _fake_user(1)
    other = _fake_user(2)
    guild = _fake_guild()
    view = _panel(db, user, guild, active_locale="en")
    ix = FakeInteraction(other, guild, bot=view.bot)
    assert run(view.interaction_check(ix)) is False
    ix.response.send_message.assert_awaited()
    assert ix.response.send_message.call_args.kwargs.get("ephemeral") is True


def test_no_cooldown_attribute_on_command():
    from Commands.administration.language import Language

    cmd = Language.language_cmd
    assert getattr(cmd, "cooldowns", None) in (None, []) or not getattr(cmd, "cooldowns", None)
    assert "dil" in (cmd.aliases or [])
    assert cmd.name == "language"


# ---------------------------------------------------------------------------
# Guild default row: visibility + confirmed change + audit best-effort
# ---------------------------------------------------------------------------


def test_guild_row_hidden_without_manage_guild():
    db = FakeDB()
    user = _fake_user(manage=False)
    guild = _fake_guild()
    view = _panel(
        db, user, guild, active_locale="en", guild_locale="en", can_manage=False
    )
    assert not any(str(getattr(c, "custom_id", "")).startswith("guild_") for c in view.children)


def test_guild_row_visible_with_manage_guild():
    db = FakeDB()
    user = _fake_user(manage=True)
    guild = _fake_guild()
    view = _panel(
        db, user, guild, active_locale="en", guild_locale="en", can_manage=True
    )
    en_btn = _button(view, "guild_en")
    tr_btn = _button(view, "guild_tr")
    assert en_btn.disabled is True and "✅" in en_btn.label  # current default
    assert tr_btn.disabled is False


def _open_guild_confirm(db, user, guild, target="tr"):
    view = _panel(
        db, user, guild, active_locale="en", guild_locale="en", can_manage=True
    )
    ix = FakeInteraction(user, guild, bot=view.bot)
    run(view.open_guild_confirm(ix, target))
    call = ix.response.edit_message.call_args
    return view, ix, call.kwargs["view"]


def test_guild_locale_change_requires_confirm_and_audits():
    db = FakeDB()
    db.guilds["9"] = "en"
    channel = _fake_channel()
    db.log_row = {"mod_channel": "555"}
    user = _fake_user(manage=True)
    guild = _fake_guild(channel=channel)
    view, ix, confirm = _open_guild_confirm(db, user, guild, "tr")
    # Nothing written before confirmation.
    assert db.guilds["9"] == "en"
    run(_button(confirm, "guild_locale_confirm").callback(ix))
    assert db.guilds["9"] == "tr"
    channel.send.assert_awaited_once()
    audit_embed = channel.send.call_args.kwargs["embed"]
    assert "Türkçe" in audit_embed.description
    # Panel restored as the edited message's view.
    assert ix.edit_original_response.call_args.kwargs["view"] is view


def test_guild_locale_cancel_writes_nothing():
    db = FakeDB()
    db.guilds["9"] = "en"
    user = _fake_user(manage=True)
    guild = _fake_guild()
    view, ix, confirm = _open_guild_confirm(db, user, guild, "tr")
    run(_button(confirm, "guild_locale_cancel").callback(ix))
    assert db.guilds["9"] == "en"
    assert ix.edit_original_response.call_args.kwargs["view"] is view


def test_guild_locale_confirm_rechecks_permission():
    db = FakeDB()
    db.guilds["9"] = "en"
    user = _fake_user(manage=True)
    guild = _fake_guild()
    view, ix, confirm = _open_guild_confirm(db, user, guild, "tr")
    # Permission revoked at confirmation time: there must be no write.
    user.guild_permissions = _perms(manage=False, admin=False)
    run(_button(confirm, "guild_locale_confirm").callback(ix))
    assert db.guilds["9"] == "en"
    ix.followup.send.assert_awaited()


def test_guild_locale_audit_failure_is_best_effort():
    db = FakeDB()
    db.guilds["9"] = "en"
    channel = _fake_channel(fail=True)
    db.log_row = {"mod_channel": "555"}
    user = _fake_user(manage=True)
    guild = _fake_guild(channel=channel)
    view, ix, confirm = _open_guild_confirm(db, user, guild, "tr")
    run(_button(confirm, "guild_locale_confirm").callback(ix))  # must not raise
    assert db.guilds["9"] == "tr"


# ---------------------------------------------------------------------------
# Command entry point + on_ready backfill (once per process)
# ---------------------------------------------------------------------------


def _fake_ctx(db, user, guild):
    ctx = SimpleNamespace(
        author=user,
        guild=guild,
        interaction=None,
        bot=SimpleNamespace(db=db, guilds=[guild] if guild else []),
    )
    ctx.send = AsyncMock(return_value=SimpleNamespace(edit=AsyncMock()))
    return ctx


def test_language_command_opens_ephemeral_panel_with_guild_row_for_manager():
    from Commands.administration.language import Language

    db = FakeDB()
    db.users["1"] = ("tr", "explicit")
    db.guilds["9"] = "en"
    user = _fake_user(manage=True)
    guild = _fake_guild()
    cog = Language.__new__(Language)
    cog.bot = SimpleNamespace(db=db, guilds=[guild])
    cog._backfill_done = False
    ctx = _fake_ctx(db, user, guild)
    run(Language.language_cmd.callback(cog, ctx))
    ctx.send.assert_awaited_once()
    kwargs = ctx.send.call_args.kwargs
    view = kwargs["view"]
    assert any(str(getattr(c, "custom_id", "")).startswith("guild_") for c in view.children)
    assert _button(view, "lang_tr").disabled is True


def test_language_command_hides_guild_row_from_non_manager():
    from Commands.administration.language import Language

    db = FakeDB()
    db.guilds["9"] = "en"
    user = _fake_user(manage=False)
    guild = _fake_guild()
    cog = Language.__new__(Language)
    cog.bot = SimpleNamespace(db=db, guilds=[guild])
    cog._backfill_done = False
    ctx = _fake_ctx(db, user, guild)
    run(Language.language_cmd.callback(cog, ctx))
    view = ctx.send.call_args.kwargs["view"]
    assert not any(str(getattr(c, "custom_id", "")).startswith("guild_") for c in view.children)


def test_on_ready_backfill_runs_once_per_process():
    from Commands.administration.language import Language

    db = FakeDB()
    db.guilds["9"] = "en"  # existing row: never overwritten by backfill
    g9 = SimpleNamespace(id=9)
    g10 = SimpleNamespace(id=10)
    bot = SimpleNamespace(db=db, guilds=[g9, g10])
    cog = Language(bot)
    run(cog.on_ready())
    assert db.guilds == {"9": "en", "10": "tr"}
    executed_after_first = len(db.executed)
    run(cog.on_ready())  # second on_ready: flag blocks re-sweep
    assert len(db.executed) == executed_after_first
    assert db.guilds == {"9": "en", "10": "tr"}


# ---------------------------------------------------------------------------
# Setup panel: LanguageSetupView + dropdown routing
# ---------------------------------------------------------------------------


def test_setup_dropdown_has_language_option_and_routes():
    from Commands.administration.setup import LanguageSetupView, SetupDropdown

    db = FakeDB()
    db.guilds["9"] = "en"
    bot = SimpleNamespace(db=db)
    dropdown = SetupDropdown(bot)
    option = next(o for o in dropdown.options if o.value == "language")
    assert option.label == "Dil"  # default locale TR, single-language
    dropdown._values = ["language"]
    user = _fake_user(admin=True)
    guild = _fake_guild()
    ix = FakeInteraction(user, guild, bot=bot)
    run(dropdown.callback(ix))
    ix.response.edit_message.assert_awaited_once()
    kwargs = ix.response.edit_message.call_args.kwargs
    assert isinstance(kwargs["view"], LanguageSetupView)
    assert kwargs["view"].timeout is None  # persistent panel (LogToggleView pattern)
    desc = kwargs["embed"].description
    # the callback resolves locale EN: the panel text must be single-language EN.
    assert "Active language" in desc and "English" in desc
    assert "Aktif dil" not in desc
    # The panel text states that a factory reset does not delete the language.
    assert "does not delete" in desc and "guild_preferences" in desc


def test_language_setup_select_has_two_options():
    from Commands.administration.setup import LanguageSetupView, LanguageSelect

    bot = SimpleNamespace(db=FakeDB())
    view = LanguageSetupView(bot, active_locale="tr")
    select = next(c for c in view.children if isinstance(c, LanguageSelect))
    values = {o.value: o.label for o in select.options}
    assert values == {"en": "English", "tr": "Türkçe"}
    assert "Türkçe" in view.build_embed().description


def test_language_setup_callback_writes_and_audits_for_admin():
    from Commands.administration.setup import LanguageSetupView

    db = FakeDB()
    db.guilds["9"] = "en"
    channel = _fake_channel()
    db.log_row = {"mod_channel": "555"}
    bot = SimpleNamespace(db=db)
    user = _fake_user(admin=True)
    guild = _fake_guild(channel=channel)
    view = LanguageSetupView(bot, active_locale="en")
    ix = FakeInteraction(user, guild, bot=bot)
    ix.data = {"values": ["tr"]}
    run(view.language_callback(ix))
    assert db.guilds["9"] == "tr"
    ix.edit_original_response.assert_awaited_once()
    kwargs = ix.edit_original_response.call_args.kwargs
    assert kwargs["view"].active_locale == "tr"
    assert "Türkçe" in kwargs["embed"].description
    channel.send.assert_awaited_once()  # audit was written best-effort


def test_language_setup_callback_rejects_unauthorized_user():
    from Commands.administration.setup import LanguageSetupView

    db = FakeDB()
    db.guilds["9"] = "en"
    bot = SimpleNamespace(db=db)
    user = _fake_user(manage=False, admin=False)  # not the guild owner either (999)
    guild = _fake_guild()
    view = LanguageSetupView(bot, active_locale="en")
    ix = FakeInteraction(user, guild, bot=bot)
    ix.data = {"values": ["tr"]}
    run(view.language_callback(ix))
    assert db.guilds["9"] == "en"  # no write happened
    ix.response.send_message.assert_awaited_once()
    assert ix.response.send_message.call_args.kwargs.get("ephemeral") is True
    ix.edit_original_response.assert_not_awaited()


def test_language_setup_callback_rejects_invalid_value():
    from Commands.administration.setup import LanguageSetupView

    db = FakeDB()
    db.guilds["9"] = "en"
    bot = SimpleNamespace(db=db)
    user = _fake_user(admin=True)
    guild = _fake_guild()
    view = LanguageSetupView(bot, active_locale="en")
    ix = FakeInteraction(user, guild, bot=bot)
    ix.data = {"values": ["de"]}
    run(view.language_callback(ix))
    assert db.guilds["9"] == "en"
    ix.followup.send.assert_awaited_once()
