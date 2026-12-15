"""FIX-R6-HA pins: fake guild/channel/message/locale surfaces (H1-H4, H9).

# Ordering note: this file sorts after tests/test_ux_emulator.py on
# purpose. The first engine act loads cogs through discord.py
# load_extension, which re-execs already-imported Commands.* modules;
# tests that imported those modules at collection and run afterwards
# would then compare stale class objects. Running after the existing
# emulator tests keeps that one-time load where the suite already
# expects it.
Covers the discord.py converter internals the fakes must satisfy
(RoleConverter guild._roles, GuildChannelConverter guild.<kind>_channels
+ isinstance), the sent-message return value, the suggestions
first-touch id column, and locale coherence — at unit level and through
real emu acts for panel-permission / log-set / category-permissions /
giveaway-start / suggest-send.
"""

import asyncio
import json
import os
import sys

import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EMU_DIR = os.path.join(REPO_ROOT, "docs", "night-shift", "ux-sim", "emu")
UXSIM_DIR = os.path.join(REPO_ROOT, "docs", "night-shift", "ux-sim")
for _p in (EMU_DIR, UXSIM_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

import fixtures as fx  # noqa: E402
from engine import EMULATOR  # noqa: E402


class _Ctx:
    def __init__(self, guild, author):
        self.guild = guild
        self.author = author
        self.bot = None
        self.channel = guild.text_channels[0]


def _act(session, payload):
    EMULATOR.act(session, payload)
    return session.state()


def _all_text(session):
    parts = []
    for msg in session.state()["messages"]:
        parts.append(msg["content"] or "")
        for emb in msg["embeds"]:
            parts.append(emb.get("title") or "")
            parts.append(emb.get("description") or "")
            for f in emb.get("fields") or []:
                parts.append(f.get("name") or "")
                parts.append(f.get("value") or "")
    return "\n".join(parts)


def _last_bot_embed_text(session):
    for msg in reversed(session.state()["messages"]):
        if msg["author"]["bot"] and msg["embeds"]:
            emb = msg["embeds"][0]
            return (emb.get("title") or "") + "\n" + (emb.get("description") or "")
    return ""


# ---------------------------------------------------------------------------
# H1: converter surface (unit level)
# ---------------------------------------------------------------------------

def test_converters_resolve_by_name():
    async def scenario():
        server = fx.make_example_server()
        guild = server.guild
        ctx = _Ctx(guild, server.kurucu)
        role = await commands.RoleConverter().convert(ctx, "Moderatör")
        assert role is server.rol_mod
        text = await commands.TextChannelConverter().convert(ctx, "duyurular")
        assert text is server.kanal_duyurular
        assert isinstance(text, discord.TextChannel)
        category = await guild.create_category("Loglar")
        voice = await guild.create_voice_channel("ses-1", category=category)
        assert await commands.CategoryChannelConverter().convert(
            ctx, "Loglar") is category
        assert isinstance(category, discord.CategoryChannel)
        assert await commands.VoiceChannelConverter().convert(
            ctx, "ses-1") is voice
        assert isinstance(voice, discord.VoiceChannel)
        assert category in guild.categories
        assert voice in category.channels
        assert server.rol_mod.id in guild._roles

    asyncio.run(scenario())


def test_mention_and_bare_id_forms_miss_snowflake_regex():
    # Documented boundary (emu README): fake ids are 4-digit, discord.py
    # mention/id regexes require 15-20 digits, so only name forms convert.
    async def scenario():
        server = fx.make_example_server()
        ctx = _Ctx(server.guild, server.kurucu)
        with pytest.raises(commands.RoleNotFound):
            await commands.RoleConverter().convert(ctx, "<@&4002>")
        with pytest.raises(commands.RoleNotFound):
            await commands.RoleConverter().convert(ctx, "4002")
        with pytest.raises(commands.ChannelNotFound):
            await commands.TextChannelConverter().convert(ctx, "<#2001>")
        with pytest.raises(commands.ChannelNotFound):
            await commands.TextChannelConverter().convert(ctx, "2001")

    asyncio.run(scenario())


# ---------------------------------------------------------------------------
# H2/H3/H4/H9: unit pins
# ---------------------------------------------------------------------------

def test_fake_channel_send_message_surface():
    async def scenario():
        server = fx.make_example_server()
        channel = server.kanal_genel
        first = await channel.send(content="one")
        second = await channel.send(embed=object())
        assert first.id != second.id
        assert await channel.fetch_message(first.id) is first
        await first.add_reaction("🎉")
        await first.add_reaction("🎉")
        reaction = discord.utils.get(first.reactions, emoji="🎉")
        # FLOW12-EMUFakeReact: one reactor per user like real
        # Discord -- the two anonymous adds are both the bot author,
        # so count derives from the deduped users() store (was a
        # count-only counter that incremented per call).
        assert reaction is not None and reaction.count == 1
        assert [u.id async for u in reaction.users()] == [server.bot_uye.id]
        await first.add_reaction("🎉", user=server.uye)
        await first.add_reaction("🎉", user=server.uye)
        assert reaction.count == 2
        assert [u.id async for u in reaction.users()] == [
            server.bot_uye.id, server.uye.id]
        await first.edit(content="edited")
        assert first.content == "edited"
        await first.delete()
        with pytest.raises(discord.NotFound):
            await channel.fetch_message(first.id)

    asyncio.run(scenario())


def test_fake_member_str_is_name():
    server = fx.make_example_server()
    assert str(server.uye) == "alex"
    assert f"Hedef: {server.uye}" == "Hedef: alex"
    assert "alex" in repr(server.uye)


def test_fakedb_suggestions_first_touch_id():
    async def scenario():
        db = fx.FakeDB()
        await db.execute(
            "INSERT INTO suggestions (guild_id, author_id, text, status, reason) "
            "VALUES (?, ?, ?, ?, ?)", "3001", "1003", "hello", "pending", "")
        row = await db.fetchone(
            "SELECT suggestion_id FROM suggestions WHERE guild_id=? "
            "AND author_id=? ORDER BY suggestion_id DESC LIMIT 1",
            "3001", "1003")
        assert row["suggestion_id"] == 1

    asyncio.run(scenario())


def test_fakedb_locale_none_and_delete_sync():
    async def scenario():
        from core import i18n_store

        db = fx.FakeDB(locale="tr")
        assert await db.get_user_locale("42") is None
        await i18n_store.set_user_locale(db, "42", "tr")
        assert await db.get_user_locale("42") == ("tr", "explicit")
        await i18n_store.delete_user_locale(db, "42")
        assert await db.get_user_locale("42") is None
        assert str(42) not in db.users
        # Chain falls through: guild default, then en.
        await db.set_guild_locale("3001", "de")
        assert await i18n_store.resolve_locale(
            db, user_id="42", guild_id="3001") == "de"
        assert await i18n_store.resolve_locale(db, user_id="42") == "en"

    asyncio.run(scenario())


# ---------------------------------------------------------------------------
# Engine pins: role/channel-converted commands + giveaway + suggest
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def emu():
    return EMULATOR


def test_engine_panel_permission_add_by_role_name(emu):
    s = emu.create_session("kurucu", "tr")
    _act(s, {"type": "message", "content": "f.panel-yetki ekle Moderatör read"})
    text = _all_text(s)
    assert "AttributeError" not in text
    assert "<@&4002>" in text  # granted embed names the role


def test_engine_log_set_by_channel_name(emu):
    s = emu.create_session("kurucu", "tr")
    _act(s, {"type": "message", "content": "f.log set mod mod-log"})
    text = _all_text(s)
    assert "AttributeError" not in text
    assert "<#2003>" in text  # success line names the converted channel


def test_engine_category_permissions_sync_by_category_name(emu):
    s = emu.create_session("kurucu", "tr")
    asyncio.run(s.server.guild.create_category("Loglar"))
    _act(s, {"type": "message",
             "content": "f.kategori-izinleri senkronize Loglar"})
    text = _all_text(s)
    assert "AttributeError" not in text
    assert "Loglar" in _last_bot_embed_text(s)


def test_engine_giveaway_start_creates_record(emu):
    path = os.path.join(REPO_ROOT, "Data", "giveaways.json")
    before = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            before = fh.read()
    try:
        s = emu.create_session("kurucu", "tr")
        _act(s, {"type": "message", "content": "f.giveaway start 1m Nitro"})
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        assert any(entry.get("prize") == "Nitro" for entry in data["active"])
        _act(s, {"type": "message", "content": "f.giveaway list"})
        assert "Nitro" in _all_text(s) or "Çekiliş" in _all_text(s)
    finally:
        if before is None:
            if os.path.exists(path):
                os.remove(path)
        else:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(before)


def test_engine_suggest_card_shows_real_id(emu):
    s = emu.create_session("kurucu", "tr")
    _act(s, {"type": "message", "content": "f.suggest channel genel"})
    _act(s, {"type": "message", "content": "f.suggest send yeni ozellik fikri"})
    text = _all_text(s)
    assert "#None" not in text
    assert "#1" in text


def test_engine_language_reset_sticks(emu):
    # N20 pin: after lang_reset the reopened panel keeps the
    # server-default attribution instead of resurrecting the preference.
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.dil"})
    _act(s, {"type": "button", "button_id": "lang_en"})
    assert "English" in _all_text(s)
    _act(s, {"type": "button", "button_id": "lang_reset"})
    _act(s, {"type": "message", "content": "f.dil"})
    panel = _last_bot_embed_text(s)
    assert "sunucu varsayılanı" in panel
    assert "(tercihin)" not in panel
