"""FIX-R6-HC pins: fixture completeness (H8).

# Ordering note: this file sorts after tests/test_ux_emulator.py on
# purpose (same reason as test_ux_r6_ha_pins.py): the first engine act
# loads cogs through discord.py load_extension, which re-execs
# already-imported Commands.* modules; running after the existing
# emulator tests keeps that one-time load where the suite expects it.

Covers the H8 seed surface: a real category with channels under it in
the example guild (category-converting commands resolve against it),
one seeded open ticket channel (visible in STATE with its
active_tickets row), opt-in hidden/forum channel types, and the
explicit automod_grant session flag (granted session reaches
f.automod; the default ungranted moderator session is denied).
"""

import asyncio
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
            parts.append(str(emb.get("fields") or ""))
    return "\n".join(parts)


def _last_bot_embed_text(session):
    for msg in reversed(session.state()["messages"]):
        if msg["author"]["bot"] and msg["embeds"]:
            emb = msg["embeds"][0]
            return (emb.get("title") or "") + "\n" + (emb.get("description") or "")
    return ""


def _fetchall(session, sql):
    return asyncio.run(session.db.fetchall(sql))


@pytest.fixture(scope="module")
def emu():
    return EMULATOR


# ---------------------------------------------------------------------------
# Category seed: real category with channels under it (unit + engine)
# ---------------------------------------------------------------------------

def test_seeded_category_in_example_guild():
    async def scenario():
        server = fx.make_example_server()
        guild = server.guild
        kategori = server.kanal_kategori
        assert kategori.name == fx.CATEGORY_NAME
        assert isinstance(kategori, discord.CategoryChannel)
        assert kategori in guild.categories
        # Channels under the seeded category resolve back to it.
        assert server.kanal_genel.category is kategori
        assert server.kanal_duyurular.category is kategori
        assert {c.name for c in kategori.channels} == {"genel", "duyurular"}
        # The CategoryChannel converter resolves the seeded category
        # by name against a bare fixture guild (no engine-created
        # category needed).
        ctx = _Ctx(guild, server.kurucu)
        assert await commands.CategoryChannelConverter().convert(
            ctx, fx.CATEGORY_NAME) is kategori

    asyncio.run(scenario())


def test_engine_category_command_resolves_seeded_category(emu):
    s = emu.create_session("kurucu", "tr")
    # No category is created at runtime here: resolution must come
    # from the fixture seed alone (N10 pin).
    _act(s, {"type": "message",
             "content": f"f.kategori-izinleri senkronize {fx.CATEGORY_NAME}"})
    text = _all_text(s)
    assert "AttributeError" not in text
    assert "ChannelNotFound" not in text
    # The confirm prompt names the seeded category and its channels.
    assert fx.CATEGORY_NAME in _last_bot_embed_text(s)


# ---------------------------------------------------------------------------
# Ticket seed: channel in STATE + one open active_tickets row
# ---------------------------------------------------------------------------

def test_ticket_channel_visible_in_state_with_seeded_row(emu):
    s = emu.create_session("uye", "tr")
    channels = {c["name"]: c for c in s.state()["guild"]["channels"]}
    assert fx.TICKET_CHANNEL_NAME in channels
    assert channels[fx.TICKET_CHANNEL_NAME]["id"] == str(fx.TICKET_CHANNEL_ID)
    assert channels[fx.TICKET_CHANNEL_NAME]["type"] == "text"
    rows = _fetchall(
        s,
        "SELECT ticket_id, guild_id, channel_id, owner_id, status "
        "FROM active_tickets")
    assert len(rows) == 1
    row = rows[0]
    assert row["ticket_id"] == fx.EXAMPLE_TICKET_ID
    assert row["guild_id"] == str(fx.GUILD_ID)
    assert row["channel_id"] == str(fx.TICKET_CHANNEL_ID)
    assert row["owner_id"] == str(fx.UYE_ID)
    assert row["status"] == "open"
    # The seeded ticket channel is an ordinary act target in STATE.
    _act(s, {"type": "message", "content": "f.ping",
             "channel_id": str(fx.TICKET_CHANNEL_ID)})
    bot_msgs = [m for m in s.state()["messages"]
                if m["author"]["bot"]
                and m.get("channel_id") == str(fx.TICKET_CHANNEL_ID)]
    assert bot_msgs, "bot reply must land in the seeded ticket channel"


# ---------------------------------------------------------------------------
# Hidden/forum channel types: opt-in only
# ---------------------------------------------------------------------------

def test_hidden_and_forum_channels_are_opt_in_only(emu):
    # Default sessions carry neither type.
    s = emu.create_session("uye", "tr")
    names = {c["name"] for c in s.state()["guild"]["channels"]}
    assert fx.HIDDEN_CHANNEL_NAME not in names
    assert fx.FORUM_CHANNEL_NAME not in names
    server = fx.make_example_server()
    assert server.kanal_gizli is None and server.kanal_forum is None

    # Explicit opt-in seeds both, with their real types in STATE.
    s2 = emu.create_session("uye", "tr", hidden_channel=True,
                            forum_channel=True)
    by_name = {c["name"]: c for c in s2.state()["guild"]["channels"]}
    assert by_name[fx.HIDDEN_CHANNEL_NAME]["hidden"] is True
    assert by_name[fx.HIDDEN_CHANNEL_NAME]["type"] == "text"
    assert by_name[fx.FORUM_CHANNEL_NAME]["type"] == "forum"
    assert by_name[fx.FORUM_CHANNEL_NAME]["hidden"] is False


def test_hidden_channel_permissions_and_forum_type_unit():
    server = fx.make_example_server(include_hidden=True, include_forum=True)
    guild = server.guild
    hidden = server.kanal_gizli
    assert hidden is not None and hidden.hidden is True
    # Invisible to a plain member, visible to bot/admin/owner.
    assert hidden.permissions_for(server.uye).view_channel is False
    assert hidden.permissions_for(server.uye).send_messages is False
    assert hidden.permissions_for(guild.me).view_channel is True
    assert hidden.permissions_for(server.kurucu).view_channel is True
    forum = server.kanal_forum
    assert forum is not None
    assert isinstance(forum, discord.ForumChannel)
    assert guild.forum_channels == [forum]
    assert forum not in guild.text_channels


# ---------------------------------------------------------------------------
# AutoMod grant flag: explicit opt-in only (positive + negative pins)
# ---------------------------------------------------------------------------

def test_automod_denied_without_grant_and_open_with_grant(emu):
    # Negative pin: since FIX-R8-H1 the default session carries NO
    # moderator seed at all (and no automod root), so a plain
    # moderator session is denied.
    s = emu.create_session("p3", "tr")
    assert s.automod_grant is False
    _act(s, {"type": "message", "content": "f.automod"})
    text = _all_text(s)
    assert "Yetki reddedildi" in text
    rows = _fetchall(
        s,
        "SELECT command_name FROM command_permissions "
        "WHERE command_name = 'automod'")
    assert rows == []

    # Positive pin: the explicit flag seeds the automod root and the
    # same persona reaches the AutoMod setup panel.
    s2 = emu.create_session("p3", "tr", moderator_grant=True,
                               automod_grant=True)
    assert s2.automod_grant is True
    rows2 = _fetchall(
        s2,
        "SELECT command_name, allowed_roles FROM command_permissions "
        "WHERE command_name = 'automod'")
    assert len(rows2) == 1
    assert str(fx.MODERATOR_ROLE_ID) in rows2[0]["allowed_roles"]
    _act(s2, {"type": "message", "content": "f.automod"})
    text2 = _all_text(s2)
    assert "Yetki reddedildi" not in text2
    assert "Oto-Moderasyon" in text2


def test_automod_grant_alone_when_moderator_grant_off(emu):
    # automod_grant must not silently widen into the full special-role
    # seed when moderator_grant=False: only the automod row lands.
    s = emu.create_session("p3", "tr", moderator_grant=False,
                           automod_grant=True)
    rows = _fetchall(
        s, "SELECT command_name FROM command_permissions ORDER BY command_name")
    assert [r["command_name"] for r in rows] == ["automod"]
    _act(s, {"type": "message", "content": "f.automod"})
    assert "Oto-Moderasyon" in _all_text(s)
