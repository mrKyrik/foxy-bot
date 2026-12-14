"""Setup main menu system-status summary tests (UX-FIX10 / F12, E7a).

New file; does not touch product code. Pins, with fake DB rows, each
system's installed/not-installed/unknown (*None*) state and that one
system's DB error does not break the others/the menu.
"""
import asyncio
import json
import os
import sys
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402

import Commands.administration.setup as setup  # noqa: E402

GUILD_ID = 424242


class FakeDB:
    """fetchone(sql, guild_id): returns a row by table name.

    rows: table -> dict row (None if absent). fail_tables: tables for
    which fetchone raises an error.
    """

    def __init__(self, rows=None, fail_tables=()):
        self.rows = rows or {}
        self.fail_tables = tuple(fail_tables)

    async def fetchone(self, sql, guild_id):
        for table, row in self.rows.items():
            if table in sql:
                if table in self.fail_tables:
                    raise RuntimeError(f"db down: {table}")
                # guild_preferences also carries a locale row.
                return row
        for table in self.fail_tables:
            if table in sql:
                raise RuntimeError(f"db down: {table}")
        return None


def _bot(db):
    return SimpleNamespace(db=db)


def _guild(channels=()):
    return SimpleNamespace(id=GUILD_ID, channels=list(channels))


def _patch_json(monkeypatch, automod=None, giveaways=None):
    def fake_json_load(path):
        name = os.path.basename(str(path))
        if name == "automod.json":
            return automod if automod is not None else {}
        if name == "giveaways.json":
            return giveaways if giveaways is not None else {"active": [], "history": []}
        return {}

    monkeypatch.setattr("core.utils.json_load", fake_json_load)


def _installed_db():
    return FakeDB(rows={
        "log_settings": {"guild_id": str(GUILD_ID), "msg_channel": "111", "ses_channel": None},
        "ticket_settings": {"category_id": "222", "log_channel_id": "333", "support_role_id": None},
        "private_voice_hubs": {"hub_id": "444", "category_id": "555"},
        "level_settings": {"level_channel_id": "666"},
        "custom_forms": {"form_id": "yetkili-alim-1"},
        "suggestion_config": {"channel_id": "777"},
        "guild_preferences": {"default_locale": "en"},
        "welcome_settings": {"welcome_channel_id": "888", "welcome_message": None},
    })


def test_all_systems_installed(monkeypatch):
    _patch_json(
        monkeypatch,
        automod={"antilink": {str(GUILD_ID): True}},
        giveaways={"active": [{"guild_id": str(GUILD_ID)}], "history": []},
    )
    guild = _guild(channels=[SimpleNamespace(type=discord.ChannelType.forum, name="forum")])
    status = asyncio.run(setup._fetch_system_status(_bot(_installed_db()), GUILD_ID, guild=guild))
    assert status == {key: True for key in setup._SYSTEM_STATUS_ORDER}

    text = setup._format_system_status(status, "en")
    assert "System Status" in text
    assert text.count("Installed") == len(setup._SYSTEM_STATUS_ORDER)
    assert "Not installed" not in text
    # System names come from the existing opt_*_label keys.
    assert "AutoMod: ✅ Installed" in text


def test_no_systems_installed(monkeypatch):
    _patch_json(monkeypatch)
    status = asyncio.run(
        setup._fetch_system_status(_bot(FakeDB()), GUILD_ID, guild=_guild())
    )
    assert status == {key: False for key in setup._SYSTEM_STATUS_ORDER}

    text = setup._format_system_status(status, "tr")
    assert "Sistem Durumu" in text
    assert text.count("Kurulu değil") == len(setup._SYSTEM_STATUS_ORDER)


def test_welcome_row_with_null_fields_counts_as_installed(monkeypatch):
    # Automatic channel + default text selection saves a row with NULLs;
    # the row's existence alone counts as "installed" (F4-R2).
    _patch_json(monkeypatch)
    db = FakeDB(rows={"welcome_settings": {"welcome_channel_id": None, "welcome_message": None}})
    status = asyncio.run(setup._fetch_system_status(_bot(db), GUILD_ID, guild=_guild()))
    assert status["welcome"] is True


def test_no_welcome_row_is_not_installed(monkeypatch):
    _patch_json(monkeypatch)
    status = asyncio.run(setup._fetch_system_status(_bot(FakeDB()), GUILD_ID, guild=_guild()))
    assert status["welcome"] is False


def test_channel_less_log_row_is_not_installed(monkeypatch):
    # LogDetailedSettingsDropdown inserts a channel-less row via INSERT OR IGNORE;
    # the row's existence alone does not count as "installed".
    _patch_json(monkeypatch)
    db = FakeDB(rows={"log_settings": {"guild_id": str(GUILD_ID), "msg_channel": None}})
    status = asyncio.run(setup._fetch_system_status(_bot(db), GUILD_ID, guild=_guild()))
    assert status["log"] is False


def test_db_error_is_unknown_and_isolated(monkeypatch):
    _patch_json(monkeypatch, automod={"antispam": {str(GUILD_ID): True}})
    db = _installed_db()
    db.fail_tables = ("ticket_settings",)
    status = asyncio.run(setup._fetch_system_status(_bot(db), GUILD_ID, guild=_guild()))
    assert status["ticket"] is None  # not a fake "not installed"
    assert status["log"] is True
    assert status["automod"] is True

    text = setup._format_system_status(status, "en")
    assert "Ticket System: ❔ Unknown" in text
    assert "Log System: ✅ Installed" in text


def test_missing_db_and_guild_is_all_unknown(monkeypatch):
    # No DB + no guild: DB systems and forum are unknown; automod/
    # giveaway JSON stores are readable, so (empty) "not installed".
    _patch_json(monkeypatch)
    status = asyncio.run(setup._fetch_system_status(_bot(None), GUILD_ID, guild=None))
    assert status == {
        "log": None, "ticket": None, "voice": None, "level": None,
        "form": None, "suggestion": None, "automod": False,
        "forum": None, "giveaway": False, "language": None, "welcome": None,
    }
    # With no guild_id either, everything is unknown without any query.
    status = asyncio.run(setup._fetch_system_status(_bot(None), None, guild=None))
    assert status == {key: None for key in setup._SYSTEM_STATUS_ORDER}


def test_giveaway_quick_setup_channel_counts(monkeypatch):
    # GiveawaySetupView.quick_setup writes no DB/JSON, it only opens a channel.
    _patch_json(monkeypatch)
    guild = _guild(channels=[SimpleNamespace(name="🎉・çekilişler", type=discord.ChannelType.text)])
    status = asyncio.run(setup._fetch_system_status(_bot(FakeDB()), GUILD_ID, guild=guild))
    assert status["giveaway"] is True
    assert status["forum"] is False


def test_main_menu_embed_carries_summary(monkeypatch):
    _patch_json(monkeypatch, automod={"log_channels": {str(GUILD_ID): "999"}})
    guild = _guild()
    embed = asyncio.run(
        setup._build_main_menu_embed(_bot(_installed_db()), "en", GUILD_ID, guild=guild)
    )
    assert embed.title == setup.t("setup.common.main_title", "en")
    assert setup.t("setup.common.main_desc", "en") in embed.description
    assert "📊 System Status" in embed.description
    assert "- AutoMod: ✅ Installed" in embed.description
    # No forum channel -> not-installed row.
    assert "- Forum Systems: ⬜ Not installed" in embed.description


def test_status_locale_keys_exist_in_all_locales():
    for loc in ("tr", "en", "de"):
        path = os.path.join(PROJECT_ROOT, "locales", f"{loc}.json")
        with open(path, encoding="utf-8") as fh:
            main = json.load(fh)["setup"]["main"]
        for key in ("status_installed", "status_not_installed", "status_title", "status_unknown"):
            assert main.get(key), (loc, key)
        # Alphabetical block order: status_* comes after placeholder.
        keys = list(main.keys())
        assert keys.index("placeholder") < keys.index("status_installed")
        assert keys == sorted(keys), loc
