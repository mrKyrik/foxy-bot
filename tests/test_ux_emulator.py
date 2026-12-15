"""EMU-CORE tests: session API with real bot renders.

Scope: open session -> f.help -> category page; f.tur start ->
category button -> tur:next second step; unknown-command error text;
permission error; modpanel (member selection -> modal -> confirmation); button-id
determinism; HTTP contract (ephemeral port).
"""

import json
import os
import re
import sys
import threading
import urllib.request

import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EMU_DIR = os.path.join(REPO_ROOT, "docs", "night-shift", "ux-sim", "emu")
if EMU_DIR not in sys.path:
    sys.path.insert(0, EMU_DIR)

from engine import EMULATOR, _HANDLE  # noqa: E402


def _last_bot_embed(session):
    for msg in reversed(session.state()["messages"]):
        if msg["author"]["bot"] and msg["embeds"]:
            return msg["embeds"][0]
    return None


def _all_text(session):
    parts = []
    for msg in session.state()["messages"]:
        parts.append(msg["content"])
        for emb in msg["embeds"]:
            parts.append(emb["title"])
            parts.append(emb["description"])
            for f in emb["fields"]:
                parts.append(f["name"] + f["value"])
    return "\n".join(parts)


def _act(session, payload):
    EMULATOR.act(session, payload)
    return session.state()


def _act_dm(session, content):
    return _act(session, {"type": "message", "content": content, "channel_id": "dm"})


def _bot_titles(state):
    return [m["embeds"][0]["title"] for m in state["messages"]
            if m["author"]["bot"] and m["embeds"]]


@pytest.fixture(scope="module")
def emu():
    return EMULATOR


def test_session_create_shape(emu):
    s = emu.create_session("uye", "tr")
    state = s.state()
    assert state["session_id"] == s.session_id
    names = [c["name"] for c in state["guild"]["channels"]]
    assert names[:4] == ["genel", "duyurular", "mod-log", "ticketler"]
    role_names = [r["name"] for r in state["guild"]["roles"]]
    assert {"Kurucu", "Moderatör", "Üye"} <= set(role_names)
    # each session has separate state
    s2 = emu.create_session("uye", "tr")
    assert s2.session_id != s.session_id
    # FIX-R6-HB (H5): session creation is a join — the welcome DM is
    # the first bot message of every session.
    msgs2 = s2.state()["messages"]
    assert msgs2 and msgs2[0]["author"]["bot"] and msgs2[0].get("channel_id") == "dm"


def test_help_landing_and_category_page(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.help"})
    embed = _last_bot_embed(s)
    assert embed["title"]  # real MyHelp title
    selects = embed["selects"]
    assert selects and selects[0]["id"] == "help:category"
    assert selects[0]["options"]
    first_value = selects[0]["options"][0]["value"]
    _act(s, {"type": "select", "select_id": "help:category",
             "values": [first_value]})
    page = _last_bot_embed(s)
    assert page["fields"], "category page must contain command fields"
    assert any(b["id"] == "help:next" for b in page["buttons"])


def test_tur_flow_next_step(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.tur"})
    landing = _last_bot_embed(s)
    ids = [b["id"] for b in landing["buttons"]]
    assert "tur:category:genel" in ids
    _act(s, {"type": "button", "button_id": "tur:category:genel"})
    cat = _last_bot_embed(s)
    assert cat["title"] != landing["title"]
    assert any(b["id"] == "tur:next" for b in cat["buttons"])
    _act(s, {"type": "button", "button_id": "tur:next"})
    nxt = _last_bot_embed(s)
    assert nxt["title"] != cat["title"], "second tour step must be rendered"
    # the previous category message is not overwritten; it is preserved
    titles = [m["embeds"][0]["title"] for m in s.state()["messages"]
              if m["author"]["bot"] and m["embeds"]]
    assert cat["title"] in titles


def test_unknown_command_error_text(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.bilinmeyenkomutxyz"})
    text = _all_text(s)
    assert "bulunamadı" in text  # real build_error_message text


def test_permission_error_for_plain_member(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.ban alex"})
    embed = _last_bot_embed(s)
    assert "Yetki" in embed["title"] or "yetki" in embed["description"].lower()


def test_ping_real_render(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.ping"})
    embed = _last_bot_embed(s)
    assert "Pong" in embed["title"]


def test_modpanel_warn_flow_to_confirm(emu):
    s = emu.create_session("kurucu", "tr")
    _act(s, {"type": "message", "content": "f.modpanel"})
    panel = _last_bot_embed(s)
    assert any(b["id"] == "modpanel:warn" for b in panel["buttons"])
    _act(s, {"type": "button", "button_id": "modpanel:warn"})
    sel = _last_bot_embed(s)
    assert sel["selects"] and sel["selects"][0]["id"] == "modpanel:member_select"
    member_values = {o["value"] for o in sel["selects"][0]["options"]}
    assert "1003" in member_values  # alex
    _act(s, {"type": "select", "select_id": "modpanel:member_select",
             "values": ["1003"]})
    modal_msg = s.state()["messages"][-1]
    assert "modal" in modal_msg["content"]
    _act(s, {"type": "modal_submit", "modal_id": "modal:reason",
             "values": {"*": "test sebebi"}})
    confirm = _last_bot_embed(s)
    ids = [b["id"] for b in confirm["buttons"]]
    assert "modconfirm:warn:confirm" in ids


def test_button_id_determinism(emu):
    collected = []
    for _ in range(2):
        s = emu.create_session("uye", "tr")
        _act(s, {"type": "message", "content": "f.tur"})
        collected.append([b["id"] for b in _last_bot_embed(s)["buttons"]])
    assert collected[0] == collected[1]
    assert "tur:invite" in collected[0]


def test_transcript_records_actions(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.help"})
    _act(s, {"type": "message", "content": "f.ping"})
    md = emu.transcript(s)
    assert "f.help" in md and "f.ping" in md
    assert md.startswith("# ")


# ---------------------------------------------------------------------------
# EMU-DM: DM context (channel_id="dm") — real DM behaviour is pinned.
# Flaws are not hidden: the test pins whatever happens in a DM today.
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# HARNESS-EMU-1: persona memberships + real dispatch pins.
# ---------------------------------------------------------------------------
def test_persona_memberships_p1_to_p5(emu):
    owner_id = None
    members = {}
    for pid in ("p1", "p2", "p3", "p4", "p5"):
        s = emu.create_session(pid, "tr")
        members[pid] = s.member
        owner_id = s.server.guild.owner_id
    p1, p2, p3, p4, p5 = (members[p] for p in ("p1", "p2", "p3", "p4", "p5"))
    # p1: plain member
    assert p1.id != owner_id
    assert not p1.guild_permissions.administrator
    assert not p1.guild_permissions.moderate_members
    # p2: founder — owner_id must match + administrator
    assert p2.id == owner_id
    assert p2.guild_permissions.administrator
    # p3: moderator — has mod permissions, not administrator/owner
    assert p3.id != owner_id
    assert p3.guild_permissions.moderate_members
    assert p3.guild_permissions.manage_messages
    assert not p3.guild_permissions.administrator
    # p4: administrator template (not owner)
    assert p4.id != owner_id
    assert p4.guild_permissions.administrator
    # p5: event template — manage_guild/manage_channels, not administrator
    assert p5.id != owner_id
    assert p5.guild_permissions.manage_guild
    assert p5.guild_permissions.manage_channels
    assert not p5.guild_permissions.administrator
    # all five personas are separate members
    assert len({m.id for m in members.values()}) == 5


def test_p4_administrator_permissions_expanded_like_live_discord(emu):
    # S24 (flow3 persona report): the yonetici/p4 template used raw
    # Permissions(administrator=True); discord.py does not expand that
    # into individual flags, so manage_guild gates (e.g. Commands/flows.py
    # flow commands) denied p4 even though live Discord guild_permissions
    # for an administrator is Permissions.all(). Pin the expansion.
    import discord

    s = emu.create_session("p4", "en")
    perms = s.member.guild_permissions
    assert perms.administrator
    assert perms.manage_guild
    assert perms == discord.Permissions.all()


def test_p2_setup_panel_opens_real_dispatch(emu):
    # EMU-05 evidence: the founder persona passes the real check chain and opens the panel.
    s = emu.create_session("p2", "tr")
    _act(s, {"type": "message", "content": "f.setup"})
    embed = _last_bot_embed(s)
    assert "Kurulum" in embed["title"]
    assert any(sel["id"] == "setup:menu" for sel in embed["selects"])
    assert "STUB" not in emu.transcript(s)


def test_suggest_text_path_real_error(emu):
    # EMU-10/§2.5: the keyword-only text path reaches the real callback; if the channel
    # is not configured, the product's own error embed is printed (not a stub).
    s = emu.create_session("p2", "tr")
    _act(s, {"type": "message", "content": "f.suggest guzel bir ozellik ekleyin"})
    embed = _last_bot_embed(s)
    assert "Öneri Kanalı Ayarlanmamış" in embed["title"]
    md = emu.transcript(s)
    assert "gercek dispatch" in md and "STUB" not in md


def test_rank_reaches_real_callback_not_stub(emu):
    # rank: the real callback runs; the HE-2 stateful FakeDB fetchone roundtrip
    # actually creates the profile row and prints the level card (under HE-1 the
    # central error embed was showing). There must absolutely be no stub.
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "message", "content": "f.rank"})
    embed = _last_bot_embed(s)
    assert embed["title"] != "rank"
    assert "Bir şeyler ters gitti" not in embed["title"]
    # With Pillow present the card goes out as a PNG file (embed title empty);
    # the emulator marks the attachment as "[attachment: ...]". In the
    # embed fallback the title holds "Seviye". Both are real cards.
    assert "Seviye" in embed["title"] or "attachment:" in embed["description"]
    md = emu.transcript(s)
    assert "gercek dispatch" in md and "STUB" not in md


def test_group_subcommand_real_dispatch(emu):
    # Group/subcommand routing goes through the real invoke path.
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "message", "content": "f.giveaway list"})
    embed = _last_bot_embed(s)
    assert "Çekiliş Yok" in embed["title"]
    assert "STUB" not in emu.transcript(s)


def test_moderator_real_check_chain(emu):
    # Ungranted moderator (FIX-R2-H2 negative pin; FIX-R8-H1: this is
    # now the DEFAULT session -- no seed flag at all): purge/modpanel
    # hit the product's real permission denial (no DB special role,
    # product gate is owner-default) -- exactly one denial embed per
    # command, no stub, no panel.
    s = emu.create_session("p3", "tr")
    assert s.moderator_grant is False
    _act(s, {"type": "message", "content": "f.purge 5"})
    embed = _last_bot_embed(s)
    assert "Yetki" in embed["title"]
    # FIX-R6-HB (H5): titles[0] is the join welcome DM; the denial is
    # still the only post-join bot reply, exactly once.
    titles = _bot_titles(s.state())
    assert titles[-1] == "❌ Yetki reddedildi" and titles.count("❌ Yetki reddedildi") == 1
    # the denial embed carries only the product's help button --
    # no panel/confirm controls at all
    assert [b["id"] for b in embed["buttons"]] == ["helpbutton:_help_button"]
    _act(s, {"type": "message", "content": "f.modpanel"})
    panel = _last_bot_embed(s)
    assert panel["title"] == "❌ Yetki reddedildi"
    assert not [b for b in panel["buttons"] if b["id"].startswith("modpanel")]
    titles = _bot_titles(s.state())
    assert titles[-1] == "❌ Yetki reddedildi" and titles.count("❌ Yetki reddedildi") == 2
    md = emu.transcript(s)
    assert "gercek dispatch" in md and "STUB" not in md


def test_moderator_grant_modpanel_and_warn_flow(emu):
    # FIX-R2-H2 (R2-03): the granted moderator persona (DB special role
    # 4002, NOT administrator) really opens the panel and runs the
    # warn flow to its confirmation step.
    s = emu.create_session("p3", "tr", moderator_grant=True)
    assert s.moderator_grant is True
    assert not s.member.guild_permissions.administrator
    _act(s, {"type": "message", "content": "f.modpanel"})
    panel = _last_bot_embed(s)
    assert "Yetki reddedildi" not in panel["title"]
    assert any(b["id"] == "modpanel:warn" for b in panel["buttons"])
    _act(s, {"type": "button", "button_id": "modpanel:warn"})
    sel = _last_bot_embed(s)
    assert sel["selects"] and sel["selects"][0]["id"] == "modpanel:member_select"
    _act(s, {"type": "select", "select_id": "modpanel:member_select",
             "values": ["1003"]})
    modal_msg = s.state()["messages"][-1]
    assert "modal" in modal_msg["content"]
    _act(s, {"type": "modal_submit", "modal_id": "modal:reason",
             "values": {"*": "test sebebi"}})
    confirm = _last_bot_embed(s)
    assert "modconfirm:warn:confirm" in [b["id"] for b in confirm["buttons"]]
    assert "STUB" not in emu.transcript(s)


def test_moderator_grant_purge_reaches_confirm(emu):
    # FIX-R2-H2: granted p3 runs f.purge through the real check chain
    # to the confirmation step (no denial, no stub).
    s = emu.create_session("p3", "tr", moderator_grant=True)
    _act(s, {"type": "message", "content": "f.purge 5"})
    embed = _last_bot_embed(s)
    assert "Yetki reddedildi" not in embed["title"]
    assert "modconfirm:purge:confirm" in [b["id"] for b in embed["buttons"]]
    md = emu.transcript(s)
    assert "gercek dispatch" in md and "STUB" not in md


def test_moderator_grant_covers_kayit_and_modlogs(emu):
    # FIX-R2-H2: the seed covers all five root keys, not just the panel.
    for content in ("f.kayit", "f.modlogs"):
        s = emu.create_session("p3", "tr", moderator_grant=True)
        _act(s, {"type": "message", "content": content})
        assert "Yetki reddedildi" not in _bot_titles(s.state())


def test_dm_channel_in_state(emu):
    s = emu.create_session("uye", "tr")
    channels = s.state()["guild"]["channels"]
    dm = [c for c in channels if c["id"] == "dm"]
    assert dm == [{"id": "dm", "name": "DM — Kumiho", "topic": "",
                   "type": "dm", "guild_id": None,
                   "category_id": None, "hidden": False}]
    # the guild channels remain unchanged (the DM is added as the last element)
    assert [c["name"] for c in channels[:4]] == ["genel", "duyurular", "mod-log", "ticketler"]
    assert channels[0]["type"] == "text" and channels[0]["guild_id"]


def test_dm_help_works_session_alive_and_spam_free(emu):
    s = emu.create_session("uye", "tr")
    state = _act_dm(s, "f.help")
    titles = _bot_titles(state)
    # FIX-EMU-A2: Economy cog_check is side-effect-free, so help
    # filter_commands (can_run per command) sends nothing; DM f.help
    # renders only the real help center landing.
    # FIX-R6-HB (H5): the join welcome DM precedes the act replies.
    # EMU-HB2: the seeded guild poll/starboard posts (channel-tagged
    # 2001/2002) also precede the act — the DM assertions below scope
    # to dm-tagged messages only.
    assert titles[-1] == "❓ Etkileşimli Yardım Merkezi ❓"
    assert titles.count("❓ Etkileşimli Yardım Merkezi ❓") == 1
    # DM messages carry the dm tag (including the welcome DM)
    dm_titles = [m["embeds"][0]["title"] for m in state["messages"]
                 if m.get("channel_id") == "dm" and m["author"]["bot"]
                 and m["embeds"]]
    assert dm_titles[-1] == "❓ Etkileşimli Yardım Merkezi ❓"
    assert dm_titles.count("❓ Etkileşimli Yardım Merkezi ❓") == 1
    # The session did not drop: work can continue in the guild context
    state = _act(s, {"type": "message", "content": "f.ping"})
    assert "Pong" in _bot_titles(state)[-1]


def test_dm_ping_and_tur_work(emu):
    s = emu.create_session("uye", "tr")
    state = _act_dm(s, "f.ping")
    assert "Pong" in _bot_titles(state)[-1]
    state = _act_dm(s, "f.tur")
    landing = state["messages"][-1]["embeds"][0]
    assert any(b["id"] == "tur:category:genel" for b in landing["buttons"])


def test_dm_guild_only_rank_pinned(emu):
    # f.rank @commands.guild_only: in a DM the real check denial appears as a single error
    # embed (NOT a stub rank card).
    s = emu.create_session("uye", "tr")
    state = _act_dm(s, "f.rank")
    titles = _bot_titles(state)
    # FIX-R6-HB (H5): post-join titles only (welcome DM is titles[0]).
    # EMU-HB2: scope to dm-tagged titles (seeded guild posts excluded).
    dm_titles = [m["embeds"][0]["title"] for m in state["messages"]
                 if m.get("channel_id") == "dm" and m["author"]["bot"]
                 and m["embeds"]]
    assert dm_titles[1:] == ["❌ İşlem yapılamadı"]
    assert "rank" not in titles


def test_dm_daily_pinned(emu):
    # f.daily DM: side-effect-free cog_check raises keyed
    # CommandNotAllowed; the central formatter renders exactly one
    # definitive embed with the keyed title (FIX-EMU-A2).
    s = emu.create_session("uye", "tr")
    state = _act_dm(s, "f.daily")
    # FIX-R6-HB (H5): post-join titles only (welcome DM is titles[0]).
    # EMU-HB2: scope to dm-tagged titles (seeded guild posts excluded).
    dm_titles = [m["embeds"][0]["title"] for m in state["messages"]
                 if m.get("channel_id") == "dm" and m["author"]["bot"]
                 and m["embeds"]]
    assert dm_titles[1:] == ["Sunucu Gerekli"]



def test_no_channel_id_guild_behavior_regression(emu):
    # with no channel_id: guild behaviour exactly — no spam, no channel tag.
    s = emu.create_session("uye", "tr")
    state = _act(s, {"type": "message", "content": "f.help"})
    titles = _bot_titles(state)
    assert "❌ Sunucu Gerekli" not in titles
    assert titles[-1] == "❓ Etkileşimli Yardım Merkezi ❓"
    # FIX-R6-HB (H5): the join welcome DM (messages[0]) is the only
    # channel-tagged message; act replies stay tag-free as before.
    # EMU-HB2: the seeded poll (2001) / starboard (2002) posts are the
    # only other channel-tagged messages; the channel-less act reply
    # itself (last message) stays tag-free.
    assert "channel_id" not in state["messages"][0] or \
        state["messages"][0].get("channel_id") == "dm"
    assert all(m.get("channel_id") in (None, "2001", "2002")
               for m in state["messages"][1:])
    assert "channel_id" not in state["messages"][-1]


def test_unknown_channel_keeps_session(emu):
    s = emu.create_session("uye", "tr")
    state = _act(s, {"type": "message", "content": "f.ping",
                     "channel_id": "yokboyle"})
    # FIX-R6-HB (H5): user-visible contents (join welcome excluded).
    assert [m["content"] for m in state["messages"]
            if not m["author"]["bot"]] == ["f.ping"]
    state = _act(s, {"type": "message", "content": "f.ping"})
    assert "Pong" in _bot_titles(state)[-1]


def test_client_act_message_dm_payload(emu):
    from client import EmuClient

    bodies = []

    def fake_transport(method, url, body, headers):
        bodies.append(json.loads(body.decode()) if body else None)
        return 200, json.dumps({"ok": True, "state": {"session_id": "x"}}).encode()

    client = EmuClient(base_url="http://emu.test", transport=fake_transport)
    client.act_message("emu-1", "f.help")
    assert bodies[-1] == {"type": "message", "content": "f.help"}
    client.act_message("emu-1", "f.help", channel_id="dm")
    assert bodies[-1] == {"type": "message", "content": "f.help", "channel_id": "dm"}


# ---------------------------------------------------------------------------
# HARNESS-EMU-2/3: stateful FakeDB (FIX-EMU-A1 contract) roundtrips.
# ---------------------------------------------------------------------------
def test_fakedb_insert_or_ignore_fetchone_roundtrip_and_rowcount():
    import asyncio

    import fixtures as fx

    async def scenario():
        db = fx.FakeDB(locale="tr")
        sql = ("INSERT OR IGNORE INTO levels (user_id, guild_id, xp, level, "
               "message_count) VALUES (?, ?, 0, 0, 0)")
        r1 = await db.execute(sql, "1003", "3001")
        r2 = await db.execute(sql, "1003", "3001")
        assert r1.rowcount == 1
        assert r2.rowcount == 0  # OR IGNORE: row exists, nothing inserted
        profile = await db.fetchone(
            "SELECT xp, level FROM levels WHERE user_id = ? AND guild_id = ?",
            "1003", "3001")
        assert profile is not None
        assert profile["xp"] == 0 and profile["level"] == 0
        rank = await db.fetchone(
            "SELECT COUNT(*) as rank FROM levels WHERE guild_id = ? "
            "AND (level > ? OR (level = ? AND xp > ?))", "3001", 0, 0, 0)
        assert rank["rank"] == 0
        # Conditional-update rowcount (economy wallet pattern): funded
        # update affects 1 row, underfunded update affects 0 and the
        # balance is untouched.
        await db.execute(
            "INSERT INTO wallets (user_id, guild_id, wallet) VALUES (?, ?, 100)",
            "1003", "3001")
        deduct = ("UPDATE wallets SET wallet = wallet - ? "
                  "WHERE user_id = ? AND guild_id = ? AND wallet >= ?")
        ok = await db.execute(deduct, 30, "1003", "3001", 30)
        assert ok.rowcount == 1
        no = await db.execute(deduct, 999, "1003", "3001", 999)
        assert no.rowcount == 0
        row = await db.fetchone(
            "SELECT wallet FROM wallets WHERE user_id = ? AND guild_id = ?",
            "1003", "3001")
        assert row["wallet"] == 70
        assert row[0] == 70  # DBRow-style int index

    asyncio.run(scenario())


# ---------------------------------------------------------------------------
# HARNESS-EMU-2/4: act types (slash/edit/reply/mention), state bot member,
# modal field keys in state (EMU-11/18/19/23).
# ---------------------------------------------------------------------------
def test_state_exposes_bot_member_and_mention(emu):
    s = emu.create_session("uye", "tr")
    bot = s.state()["bot"]
    assert bot["mention"] == f"<@{bot['id']}>"
    assert bot["id"] and bot["name"]


def test_slash_act_dispatches_hybrid_command(emu):
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "slash", "command": "ping"})
    assert "Pong" in _last_bot_embed(s)["title"]
    user_msgs = [m["content"] for m in s.state()["messages"]
                 if not m["author"]["bot"]]
    assert user_msgs[-1] == "/ping"
    assert "slash" in emu.transcript(s)


def test_slash_act_with_options(emu):
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "slash", "command": "userinfo",
             "options": {"member": "alex"}})
    text = _all_text(s)
    assert "alex" in text
    assert "STUB" not in emu.transcript(s)


def test_edit_act_is_product_noop_pin(emu):
    # EMU-19: the product never re-runs commands on edit
    # (main.on_message only); the emulator pins exactly that.
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "message", "content": "f.ping"})
    before = len(_bot_messages(s))
    user_msg = [m for m in s.state()["messages"] if not m["author"]["bot"]][0]
    _act(s, {"type": "edit", "message_id": user_msg["id"],
             "content": "f.ping"})
    assert len(_bot_messages(s)) == before
    edited = [m for m in s.state()["messages"] if m["id"] == user_msg["id"]][0]
    assert edited.get("edited") is True
    assert "no-op" in emu.transcript(s)


def test_reply_meta_carried_on_message_act(emu):
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "message", "content": "f.ping", "reply_to": "m1"})
    # FIX-R6-HB (H5): messages[0] is the join welcome; reply meta
    # rides the first user message.
    first = next(m for m in s.state()["messages"] if not m["author"]["bot"])
    assert first["reply_to"] == "m1"
    assert "Pong" in _last_bot_embed(s)["title"]


def test_mention_act_dispatches_via_when_mentioned_or(emu):
    # DEC-D1 + CONF-1: product prefix resolves the mention forms, so
    # the double-prefix mention act "<@bot> f.help" now dispatches
    # the help command itself (the invoker word is "help", not
    # "f.help") and opens the help center instead of answering with
    # the CommandNotFound suggestion embed.
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "mention", "content": "f.help"})
    # FIX-R6-HB (H5): session creation fires on_member_join -> welcome DM
    # is the first bot message. CONF-1: the mention act dispatches via
    # the prefix callable and lands on the real help center embed.
    bots = _bot_messages(s)
    assert bots and bots[0].get("channel_id") == "dm"
    embed = _last_bot_embed(s)
    assert "Yardım Merkezi" in embed["title"]
    assert embed["selects"] and embed["selects"][0]["id"] == "help:category"
    user_msgs = [m for m in s.state()["messages"] if not m["author"]["bot"]]
    assert user_msgs[0]["content"].startswith("<@")
    assert "mention" in emu.transcript(s)


def test_modal_field_keys_visible_in_state(emu):
    s = emu.create_session("kurucu", "tr")
    _act(s, {"type": "message", "content": "f.modpanel"})
    _act(s, {"type": "button", "button_id": "modpanel:warn"})
    _act(s, {"type": "select", "select_id": "modpanel:member_select",
             "values": ["1003"]})
    modals = s.state()["modals"]
    assert "modal:reason" in modals
    fields = modals["modal:reason"]["fields"]
    assert fields and fields[0]["key"]
    assert fields[0]["label"] in fields[0].values() or fields[0]["key"]
    # Submit by the exposed field key lands on the confirm step.
    _act(s, {"type": "modal_submit", "modal_id": "modal:reason",
             "values": {fields[0]["key"]: "test sebebi"}})
    assert "modconfirm:warn:confirm" in \
        [b["id"] for b in _last_bot_embed(s)["buttons"]]


def test_client_new_act_payloads(emu):
    import json as _json

    from client import EmuClient

    bodies = []

    def fake_transport(method, url, body, headers):
        bodies.append(_json.loads(body.decode()) if body else None)
        return 200, _json.dumps({"ok": True, "state": {"session_id": "x"}}).encode()

    client = EmuClient(base_url="http://emu.test", transport=fake_transport)
    client.act_slash("emu-1", "ping")
    assert bodies[-1] == {"type": "slash", "command": "ping"}
    client.act_slash("emu-1", "pay", {"member": "alex", "amount": 10})
    assert bodies[-1]["options"]["amount"] == 10
    client.act_mention("emu-1", "f.help")
    assert bodies[-1] == {"type": "mention", "content": "f.help"}
    client.act_edit("emu-1", "f.ping", message_id="m1")
    assert bodies[-1] == {"type": "edit", "content": "f.ping", "message_id": "m1"}
    client.act_message("emu-1", "f.ping", reply_to="m2")
    assert bodies[-1] == {"type": "message", "content": "f.ping", "reply_to": "m2"}


# ---------------------------------------------------------------------------
# HARNESS-EMU-2/3: unknown-command suggestion path + locale persistence
# (EMU-13/17). The suggestion embed comes from the real dispatch ->
# main.on_command_error -> _handle_command_error chain (HE-1), pinned
# here so a regression to the generic error embed is caught.
# ---------------------------------------------------------------------------
def test_unknown_command_suggestion_embed_via_main_handler(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.hepl"})
    embed = _last_bot_embed(s)
    assert "Bunu mu demek istediniz" in embed["title"]
    assert "f.help" in embed["description"]
    assert any(b["id"] == "commandsuggestion:try_again" for b in embed["buttons"])
    assert "STUB" not in emu.transcript(s)


def test_language_choice_persists_next_ping_new_language(emu):
    # EMU-17: picking English in the language panel must stick; the
    # next f.ping answers in English (Latency), not the session seed.
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "message", "content": "f.language"})
    _act(s, {"type": "button", "button_id": "lang_en"})
    _act(s, {"type": "message", "content": "f.ping"})
    embed = _last_bot_embed(s)
    assert "Pong" in embed["title"]
    assert "Latency" in embed["description"]
    assert "Gecikme" not in embed["description"]


# ---------------------------------------------------------------------------
# HARNESS-EMU-2/2: message-bound controls, ephemeral isolation, select
# option passthrough + native Channel/Role selects (EMU-08/12/25).
# ---------------------------------------------------------------------------
def _bot_messages(session):
    return [m for m in session.state()["messages"] if m["author"]["bot"]]


def test_tour_flow_completes_without_loop(emu):
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "message", "content": "f.tur"})
    _act(s, {"type": "button", "button_id": "tur:category:genel"})
    titles = []
    for _ in range(10):
        emb = _bot_messages(s)[-1]["embeds"][0]
        titles.append(emb["title"])
        if "tamam" in emb["title"]:
            break
        assert any(b["id"] == "tur:next" for b in emb["buttons"])
        _act(s, {"type": "button", "button_id": "tur:next"})
    else:
        raise AssertionError(f"tour did not finish: {titles}")
    # Linear: every category exactly once, no repeated title while advancing
    assert len(titles) == len(set(titles)), titles
    assert "tamam" in titles[-1]


def test_stopped_tour_control_refused_by_message_id(emu):
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "message", "content": "f.tur"})
    _act(s, {"type": "button", "button_id": "tur:category:genel"})
    cat_msg = _bot_messages(s)[-1]
    _act(s, {"type": "button", "button_id": "tur:next"})
    before = len(_bot_messages(s))
    # The retired panel's next button (bound to the old message) is dead:
    # Discord refuses it, and so must the emulator.
    _act(s, {"type": "button", "button_id": "tur:next",
             "message_id": cat_msg["id"]})
    assert len(_bot_messages(s)) == before
    assert "stopped/disabled" in emu.transcript(s)


def test_tour_try_demo_ephemeral_keeps_main_panel(emu):
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "message", "content": "f.tur"})
    _act(s, {"type": "button", "button_id": "tur:category:genel"})
    main_msg = _bot_messages(s)[-1]
    _act(s, {"type": "button", "button_id": "tur:try"})
    preview = _bot_messages(s)[-1]
    assert preview.get("ephemeral") is True
    # Main panel untouched: still its own message, buttons enabled.
    main_now = [m for m in s.state()["messages"] if m["id"] == main_msg["id"]][0]
    assert not main_now["embeds"][0]["buttons"][0]["disabled"]
    # ...and its Next still advances from the main message.
    _act(s, {"type": "button", "button_id": "tur:next",
             "message_id": main_msg["id"]})
    assert _bot_messages(s)[-1]["embeds"][0]["title"] != main_msg["embeds"][0]["title"]


def test_select_options_description_emoji_passthrough(emu):
    s = emu.create_session("p2", "tr")
    _act(s, {"type": "message", "content": "f.setup"})
    _act(s, {"type": "select", "select_id": "setup:menu", "values": ["log"]})
    opts = _bot_messages(s)[-1]["embeds"][0]["selects"][0]["options"]
    assert opts, "log setup select options expected"
    assert all("description" in o and "emoji" in o for o in opts)
    assert any(o["description"] and o["emoji"] for o in opts)


def test_native_channel_role_selects_filled_from_fake_guild(emu):
    s = emu.create_session("p2", "tr")
    _act(s, {"type": "message", "content": "f.setup"})
    _act(s, {"type": "select", "select_id": "setup:menu", "values": ["ticket"]})
    selects = _bot_messages(s)[-1]["embeds"][0]["selects"]
    assert len(selects) >= 3
    # FIX-R6-HC (H8): with the seeded category the ticket setup panel
    # gains a category select, so locate each select by its options
    # instead of assuming fixed positions.
    value_sets = [{o["value"] for o in sel["options"]} for sel in selects]
    chan_sel = next(sel for sel, vals in zip(selects, value_sets)
                    if {"2001", "2002", "2003"} <= vals)
    assert any("2101" in vals for vals in value_sets)
    role_sel = next(sel for sel, vals in zip(selects, value_sets)
                    if {"4001", "4002", "4003"} <= vals)
    assert role_sel is not chan_sel
    # Selecting a channel resolves to the fake channel object the
    # product callback reads (values[0].id) — no crash, panel updates.
    _act(s, {"type": "select", "select_id": chan_sel["id"],
             "values": ["2003"]})
    assert "STUB" not in emu.transcript(s)


def test_r8p5_http_seed_flags_open_both_chains(emu):
    # EMU-R8-P5: the HTTP layer must forward the opt-in seed flags
    # (giveaway_grant + suggest_channel) into create_session, so a
    # persona session opened over HTTP can run both chains in ONE
    # session. Before the fix the server dropped the flags and the
    # granted p5 start / member suggest stayed denied/unset.
    from server import make_server

    _purge_r7h1_giveaway_records()
    srv = make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"

    def _post(path, body):
        req = urllib.request.Request(
            base + path,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _http_text(state):
        parts = []
        for msg in state["messages"]:
            parts.append(msg.get("content") or "")
            for emb in msg.get("embeds") or []:
                parts.append(emb.get("title") or "")
                parts.append(emb.get("description") or "")
                for f in emb.get("fields") or []:
                    parts.append(f.get("name", "") + f.get("value", ""))
        return "\n".join(parts)

    try:
        payload = _post("/api/session", {
            "persona_id": "p5", "locale": "tr",
            "giveaway_grant": True, "suggest_channel": True})
        sid = payload["session_id"]
        state = _post(f"/api/session/{sid}/act", {
            "type": "message",
            "content": "f.giveaway start 10m R8P5PrizeHttp 1"})["state"]
        text = _http_text(state)
        assert "YENİ ÇEKİLİŞ" in text, text[-800:]
        assert "Yetki reddedildi" not in text
        state = _post(f"/api/session/{sid}/act", {
            "type": "message",
            "content": "f.suggest R8P5 http topluluk film gecesi"})["state"]
        text = _http_text(state)
        assert "Öneriniz Gönderildi" in text, text[-800:]
        assert "Öneri Kanalı Ayarlanmamış" not in text
    finally:
        srv.shutdown()
        srv.server_close()
        _purge_r7h1_giveaway_records()


def test_http_contract(emu):
    from server import make_server

    srv = make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        req = urllib.request.Request(
            base + "/api/session",
            data=json.dumps({"persona_id": "uye", "locale": "tr"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode())
        assert payload["session_id"]
        assert payload["state"]["guild"]["name"]

        sid = payload["session_id"]
        req = urllib.request.Request(
            base + f"/api/session/{sid}/act",
            data=json.dumps({"type": "message", "content": "f.ping"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode())
        assert payload["ok"] is True
        assert "Pong" in json.dumps(payload["state"], ensure_ascii=False)

        with urllib.request.urlopen(base + f"/api/session/{sid}/transcript",
                                     timeout=30) as resp:
            md = resp.read().decode()
        assert "f.ping" in md
    finally:
        srv.shutdown()
        srv.server_close()


def test_hb2_http_unknown_act_refused_and_actor_role_validated(emu):
    # EMU-HB2 (d)/(c) at the HTTP envelope: unknown act types answer
    # ok:false + reason (never ok:true), and an unknown actor_role is
    # refused at session creation with 400 invalid_actor_role.
    from server import make_server

    srv = make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"

    def _post(path, body):
        req = urllib.request.Request(
            base + path,
            data=json.dumps(body, ensure_ascii=False).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode())

    try:
        status, payload = _post("/api/session", {
            "persona_id": "uye", "locale": "tr", "actor_role": "moderator"})
        assert status == 200
        assert payload["state"]["actor_role"] == "moderator"
        sid = payload["session_id"]

        status, payload = _post(f"/api/session/{sid}/act",
                                {"type": "voice_enter", "channel_id": "2001"})
        assert payload["ok"] is False
        assert "voice_enter" in str(payload.get("reason") or "")

        status, payload = _post("/api/session", {
            "persona_id": "uye", "locale": "tr", "actor_role": "superuser"})
        assert status == 400
        assert payload["ok"] is False
        assert payload["error"] == "invalid_actor_role"
        assert "superuser" in str(payload.get("reason") or "")
    finally:
        srv.shutdown()
        srv.server_close()


# ---------------------------------------------------------------------------
# FIX-R2-B1 pins (R2-01): FakeDB column defaults on first-touch rows.
# Product inserts only id columns and relies on real-schema DEFAULTs;
# the lazy table must carry them so ``SELECT *`` subscripts don't
# KeyError (economy wallet, ticket_counter).
# ---------------------------------------------------------------------------
def test_fakedb_first_touch_rows_carry_schema_defaults():
    import asyncio

    import fixtures as fx

    async def scenario():
        db = fx.FakeDB(locale="tr")
        # economy: _ensure_economy inserts (user_id, guild_id) only.
        await db.execute(
            "INSERT OR IGNORE INTO economy (user_id, guild_id) VALUES (?, ?)",
            "1003", "3001")
        eco = await db.fetchone(
            "SELECT * FROM economy WHERE user_id = ? AND guild_id = ?",
            "1003", "3001")
        assert eco["wallet"] == 0
        assert eco["bank"] == 0
        assert eco["padlock_active"] == 0
        assert eco["daily_cooldown"] is None  # presence-only column
        # ticket_settings: setup inserts (guild_id) only.
        await db.execute(
            "INSERT OR IGNORE INTO ticket_settings (guild_id) VALUES (?)",
            "3001")
        settings = await db.fetchone(
            "SELECT * FROM ticket_settings WHERE guild_id = ?", "3001")
        assert settings["ticket_counter"] == 0
        assert settings["category_id"] is None
        # inventory / command_permissions / levels defaults.
        await db.execute(
            "INSERT INTO inventory (user_id, guild_id, item_id) "
            "VALUES (?, ?, ?)", "1003", "3001", "wheat_seeds")
        inv = await db.fetchone(
            "SELECT quantity FROM inventory WHERE item_id = ?",
            "wheat_seeds")
        assert inv["quantity"] == 0
        await db.execute(
            "INSERT INTO command_permissions (guild_id, command_name) "
            "VALUES (?, ?)", "3001", "purge")
        perm = await db.fetchone(
            "SELECT is_enabled, allowed_roles FROM command_permissions "
            "WHERE command_name = ?", "purge")
        assert perm["is_enabled"] == 1
        assert perm["allowed_roles"] == "[]"
        await db.execute(
            "INSERT OR IGNORE INTO levels (user_id, guild_id) VALUES (?, ?)",
            "1003", "3001")
        lvl = await db.fetchone(
            "SELECT xp, level, message_count FROM levels "
            "WHERE user_id = ?", "1003")
        assert (lvl["xp"], lvl["level"], lvl["message_count"]) == (0, 0, 0)

    asyncio.run(scenario())


def test_p5_pazar_balance_renders_and_buy_lands_in_inventory(emu):
    # R2-01 pin: btn_balance used to die with KeyError('wallet') and the
    # buy confirm never reached inventory.
    s = emu.create_session("p5", "tr")
    _act(s, {"type": "message", "content": "f.pazar"})
    _act(s, {"type": "button", "button_id": "econpanel:btn_balance"})
    embed = _last_bot_embed(s)
    assert "Bakiye" in embed["title"]
    assert "0" in embed["description"]  # fresh wallet renders, no crash
    # Fund via daily (first-touch economy row, cooldown columns), then
    # buy the cheapest stackable and confirm.
    _act(s, {"type": "message", "content": "f.daily"})
    assert "Günlük" in _last_bot_embed(s)["title"]
    _act(s, {"type": "message", "content": "f.pazar"})
    _act(s, {"type": "button", "button_id": "econpanel:btn_buy"})
    _act(s, {"type": "select", "select_id": "econitemselect:_on_select",
             "values": ["wheat_seeds"]})
    assert "econconfirm:confirm" in \
        [b["id"] for b in _last_bot_embed(s)["buttons"]]
    _act(s, {"type": "button", "button_id": "econconfirm:confirm"})
    _act(s, {"type": "message", "content": "f.inv"})
    assert "Wheat Seeds" in _all_text(s)
    assert "KeyError" not in emu.transcript(s)
    assert "act hatasi" not in emu.transcript(s)


def test_p2_open_ticket_btn_opens_reason_modal(emu):
    # R2-01 pin: open_ticket_btn used to die with KeyError('ticket_counter')
    # before send_modal.
    s = emu.create_session("p2", "tr")
    _act(s, {"type": "message", "content": "f.ticket"})
    for select_id, value in (("ticketsetup:0", "2004"),
                             ("ticketsetup:1", "2003"),
                             ("ticketsetup:2", "4004")):
        _act(s, {"type": "select", "select_id": select_id, "values": [value]})
    _act(s, {"type": "button", "button_id": "ticketsetup:save_setup"})
    _act(s, {"type": "message", "content": "f.ticket setup"})
    _act(s, {"type": "button", "button_id": "open_ticket_btn"})
    assert "modal:ticketreason" in s.state()["modals"]
    assert "act hatasi" not in emu.transcript(s)


# ---------------------------------------------------------------------------
# FIX-R2-B3 pins (R2-05): FakeGuild mutation surface. setup.py
# quick-setup chains call guild.create_category/create_text_channel/
# create_voice_channel and category.set_permissions(guild.default_role).
# ---------------------------------------------------------------------------
def test_fakeguild_create_surface_unit():
    import asyncio

    import fixtures as fx

    async def scenario():
        server = fx.make_example_server()
        guild = server.guild
        before = len(guild.channels)
        category = await guild.create_category("Kumiho Loglar",
                                               reason="Log quick setup")
        await category.set_permissions(guild.default_role,
                                       view_channel=False)
        text = await guild.create_text_channel(
            name="ticket-log", category=category, topic="log")
        voice = await guild.create_voice_channel(
            name="hub", category=category)
        via_category = await category.create_text_channel(name="alt")
        assert guild.get_channel(category.id) is category
        assert guild.get_channel(text.id) is text
        assert text.category is category and voice.category is category
        assert via_category.category is category
        assert len(guild.channels) == before + 4
        assert guild.default_role.name == "@everyone"
        assert category.overwrites and \
            category.overwrites[0][0] is guild.default_role

    asyncio.run(scenario())


def test_p2_log_and_ticket_quick_setup_complete_visibly(emu):
    # R2-05 pin: both buttons used to die with AttributeError
    # ('FakeGuild' object has no attribute 'create_category').
    s = emu.create_session("p2", "tr")
    _act(s, {"type": "message", "content": "f.log"})
    _act(s, {"type": "button", "button_id": "logsetup:quick_setup"})
    names = [c["name"] for c in s.state()["guild"]["channels"]]
    # Log quick-setup creates its category + log channels and (product
    # side, setup.py) builds the done embed without sending it; the
    # created channels in guild state are the visible completion.
    assert "Kumiho Loglar" in names
    assert "📝-mesaj-log" in names
    assert "AttributeError" not in emu.transcript(s)
    assert "act hatasi" not in emu.transcript(s)

    s2 = emu.create_session("p2", "tr")
    _act(s2, {"type": "message", "content": "f.ticket"})
    _act(s2, {"type": "button", "button_id": "ticketsetup:quick_setup"})
    embed = _last_bot_embed(s2)
    assert "Hızlı kurulum tamamlandı" in embed["description"]
    names2 = [c["name"] for c in s2.state()["guild"]["channels"]]
    assert "🎫 Ticket Sistemi" in names2
    assert "📁・ticket-log" in names2
    assert "act hatasi" not in emu.transcript(s2)


def test_lang4_en_log_quick_setup_creates_english_names(emu):
    # LANG-4 pin: an EN session's log quick setup creates the English
    # category/channel names (TR sessions keep the legacy names above).
    s = emu.create_session("p2", "en")
    _act(s, {"type": "message", "content": "f.log"})
    _act(s, {"type": "button", "button_id": "logsetup:quick_setup"})
    names = [c["name"] for c in s.state()["guild"]["channels"]]
    assert "Kumiho Logs" in names
    assert "📝-message-log" in names
    assert "⚠️-warn-log" in names
    assert "Kumiho Loglar" not in names
    assert "📝-mesaj-log" not in names
    assert "AttributeError" not in emu.transcript(s)
    assert "act hatasi" not in emu.transcript(s)


# ---------------------------------------------------------------------------
# FIX-R2-B4 pins (R2-07/R2-08): FakeMessage.delete + FakeMember fields.
# ---------------------------------------------------------------------------
def test_fake_member_profile_fields_unit():
    import fixtures as fx

    server = fx.make_example_server()
    m = server.uye
    assert str(m.status).lower() == "online"
    assert m.activity is None
    assert m.created_at.timestamp() > 0
    assert m.joined_at is not None and m.joined_at.timestamp() > 0
    assert m.color.value != 0
    assert m.banner is not None
    assert m.banner.with_format("png").url.endswith(".png")
    assert m.banner.is_animated() is False


def test_fake_message_delete_records():
    import asyncio

    from fakes import FakeMessage

    async def scenario():
        msg = FakeMessage([])
        assert msg.deleted is False
        await msg.delete()
        assert msg.deleted is True

    asyncio.run(scenario())


def test_p1_userinfo_and_banner_render(emu):
    # R2-08 pin: both used to die on missing FakeMember attributes
    # (banner additionally hit the unconnected fetch_user http seam).
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "message", "content": "f.userinfo"})
    embed = _last_bot_embed(s)
    assert "Kullanıcı Bilgisi" in embed["title"]
    assert "Bir şeyler ters gitti" not in embed["title"]
    _act(s, {"type": "message", "content": "f.banner"})
    embed = _last_bot_embed(s)
    assert "Bir şeyler ters gitti" not in embed["title"]
    assert "Banner" in embed["title"] or "banner" in embed["description"]
    assert "act hatasi" not in emu.transcript(s)


def test_suggestion_dene_button_completes_retry(emu):
    # R2-07 pin: the Dene (try-again) button used to die with AttributeError ('FakeMessage'
    # object has no attribute 'delete'); the corrected command must
    # now re-run and render in the same act.
    s = emu.create_session("p1", "tr")
    _act(s, {"type": "message", "content": "f.hepl"})
    assert any(b["id"] == "commandsuggestion:try_again"
               for b in _last_bot_embed(s)["buttons"])
    _act(s, {"type": "button", "button_id": "commandsuggestion:try_again"})
    embed = _last_bot_embed(s)
    assert "Etkileşimli Yardım Merkezi" in embed["title"]
    assert "act hatasi" not in emu.transcript(s)


# ---------------------------------------------------------------------------
# FIX-R3-H1 pins (R3-01/R3-02): member-argument commands resolve through
# the real MemberConverter against the fakes, and modconfirm execution
# completes through get_context(interaction.message).
# ---------------------------------------------------------------------------
def test_r3h1_pay_moves_balance_and_wallet_renders_target(emu):
    s = emu.create_session("p5", "tr")
    _act(s, {"type": "message", "content": "f.daily"})
    _act(s, {"type": "message", "content": "f.pay alex 10"})
    assert any("Para Gönderildi" in t for t in _bot_titles(s.state()))
    _act(s, {"type": "message", "content": "f.wallet alex"})
    embed = _last_bot_embed(s)
    assert "alex Bakiyesi" in embed["title"]
    wallet_field = next(f for f in embed["fields"] if "Cüzdan" in f["name"])
    assert "`10`" in wallet_field["value"]
    assert "act hatasi" not in emu.transcript(s)


def test_r3h1_direct_warn_executes_with_undo_view(emu):
    s = emu.create_session("p3", "tr", moderator_grant=True)
    _act(s, {"type": "message", "content": "f.warn alex spam sebebi"})
    embed = _last_bot_embed(s)
    assert "Uyarı Verildi" in embed["title"]
    assert "modundo:btn_undo" in [b["id"] for b in embed["buttons"]]
    assert "act hatasi" not in emu.transcript(s)


def test_r3h1_modlogs_member_and_period_positional(emu):
    s = emu.create_session("p3", "tr", moderator_grant=True)
    _act(s, {"type": "message", "content": "f.modlogs alex 10 hafta"})
    text = _all_text(s)
    assert "Son 7 günde" in text
    assert "Bir şeyler ters gitti" not in text


def test_r3h1_purge_confirm_completes_with_summary(emu):
    s = emu.create_session("p3", "tr", moderator_grant=True)
    _act(s, {"type": "message", "content": "f.purge 5"})
    _act(s, {"type": "button", "button_id": "modconfirm:purge:confirm"})
    assert any("Mesajlar Silindi" in t for t in _bot_titles(s.state()))
    assert "act hatasi" not in emu.transcript(s)


def test_r3h1_panel_warn_confirm_records_and_shows_undo(emu):
    s = emu.create_session("kurucu", "tr")
    _act(s, {"type": "message", "content": "f.modpanel"})
    _act(s, {"type": "button", "button_id": "modpanel:warn"})
    _act(s, {"type": "select", "select_id": "modpanel:member_select",
             "values": ["1003"]})
    _act(s, {"type": "modal_submit", "modal_id": "modal:reason",
             "values": {"*": "panel sebebi"}})
    _act(s, {"type": "button", "button_id": "modconfirm:warn:confirm"})
    titles = _bot_titles(s.state())
    assert any("Uyarı Verildi" in t for t in titles)
    all_buttons = [b["id"] for m in s.state()["messages"]
                   if m["author"]["bot"] for e in m["embeds"]
                   for b in e["buttons"]]
    assert "modundo:btn_undo" in all_buttons
    assert "act hatasi" not in emu.transcript(s)
def _last_bot_text(session):
    embed = _last_bot_embed(session)
    if embed is None:
        return ""
    return "\n".join(
        [embed["title"], embed["description"]]
        + [f["name"] + f["value"] for f in embed["fields"]])


def test_r3h2_pay_cooldown_expires_on_virtual_clock(emu):
    # R3-05/B3 pin: a failed f.pay burns the 1/5s token in prepare
    # (before parsing); an immediate retry shows the cooldown; after
    # advance_time +6s the retry passes the cooldown check. The
    # downstream outcome of the passing retry depends on sibling
    # cards (member conversion / amount validation), so the
    # assertion is only "no cooldown embed any more".
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.pay uye -5"})
    assert "beklemelisiniz" not in _last_bot_text(s)
    _act(s, {"type": "message", "content": "f.pay uye 10"})
    assert "beklemelisiniz" in _last_bot_text(s)  # inside the window
    before = s._clock
    _act(s, {"type": "advance_time", "seconds": 6})
    assert (s._clock - before).total_seconds() >= 6
    assert "advance_time" in emu.transcript(s)
    _act(s, {"type": "message", "content": "f.pay uye 10"})
    assert "beklemelisiniz" not in _last_bot_text(s)  # window expired


def test_r3h2_advance_time_rejects_invalid_values(emu):
    s = emu.create_session("uye", "tr")
    before = s._clock
    for payload in ({"type": "advance_time", "seconds": 0},
                    {"type": "advance_time", "seconds": -3},
                    {"type": "advance_time", "seconds": "abc"},
                    {"type": "advance_time"}):
        _act(s, payload)
    text = emu.transcript(s)
    assert text.count("advance_time reddedildi") == 4
    assert "sanal saat ilerletildi" not in text
    # refused advances never move the clock backwards (only the
    # per-act STATE ticks advance it)
    assert s._clock >= before


def test_r3h2_time_time_restored_after_act(emu):
    import time as _time

    real = _time.time
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.ping"})
    assert _time.time is real  # patch never leaks outside an act


def test_r3h2_fresh_session_not_cooldown_blocked(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.pay uye -5"})
    _act(s, {"type": "message", "content": "f.pay uye 10"})
    assert "beklemelisiniz" in _last_bot_text(s)
    s2 = emu.create_session("uye", "tr")  # buckets reset per session
    _act(s2, {"type": "message", "content": "f.pay uye 10"})
    assert "beklemelisiniz" not in _last_bot_text(s2)


# ---------------------------------------------------------------------------
# FIX-R4-H pins (F1/F2a/F2b/F3): FakeDB warns schema (generated warn_id +
# timestamp), sqlite-backed admin_events, FakeGuild.icon.
# ---------------------------------------------------------------------------
def _fake_db():
    return _HANDLE.bot.db


def _warn_rows():
    with _fake_db()._lock:
        return _fake_db()._conn.execute(
            "SELECT warn_id, timestamp FROM warns ORDER BY warn_id").fetchall()


def test_r4h_warn_row_generated_id_timestamp_and_undo_deletes_it(emu):
    s = emu.create_session("p3", "tr", moderator_grant=True)
    _act(s, {"type": "message", "content": "f.warn alex tekrar eden spam"})
    embed = _last_bot_embed(s)
    assert "Uyarı Verildi" in embed["title"]
    assert "Toplam Uyarı:** 1" in embed["description"]
    rows = _warn_rows()
    assert len(rows) == 1
    warn_id, ts = rows[0]
    assert warn_id is not None and int(warn_id) >= 1
    assert ts and re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", str(ts))
    # warn_id is the PRIMARY KEY (first-touch creation, never ALTER-added)
    with _fake_db()._lock:
        info = _fake_db()._conn.execute(
            "PRAGMA table_info(warns)").fetchall()
    pk_cols = [r[1] for r in info if r[5]]
    assert pk_cols == ["warn_id"]
    _act(s, {"type": "button", "button_id": "modundo:btn_undo"})
    assert _warn_rows() == []
    assert "Geri alma uygulanamadı" not in _all_text(s)
    # counter really dropped: empty list now, next warn counts from 1
    _act(s, {"type": "message", "content": "f.kayit uyarilar alex"})
    assert "uyarısı yok" in _last_bot_embed(s)["description"]
    _act(s, {"type": "message", "content": "f.warn alex ikinci spam"})
    assert "Toplam Uyarı:** 1" in _last_bot_embed(s)["description"]
    assert "act hatasi" not in emu.transcript(s)


def test_r4h_kayit_uyarilar_typed_and_select_paths_render_dated_list(emu):
    s = emu.create_session("p3", "tr", moderator_grant=True)
    _act(s, {"type": "message", "content": "f.warn alex spam sebebi"})
    _act(s, {"type": "message", "content": "f.kayit uyarilar alex"})
    embed = _last_bot_embed(s)
    assert "Uyarılar (1 toplam)" in embed["title"]
    assert "**#1**" in embed["description"]
    assert "spam sebebi" in embed["description"]
    assert re.search(r"\d{4}-\d{2}-\d{2}", embed["description"])
    assert "Bir şeyler ters gitti" not in _all_text(s)
    # no-arg select path renders the same dated list (was an act error)
    _act(s, {"type": "message", "content": "f.kayit uyarilar"})
    usage = _last_bot_embed(s)
    assert usage["selects"]
    _act(s, {"type": "select", "select_id": usage["selects"][0]["id"],
             "values": ["1003"]})
    embed = _last_bot_embed(s)
    assert "Uyarılar (1 toplam)" in embed["title"]
    assert "**#1**" in embed["description"]
    assert re.search(r"\d{4}-\d{2}-\d{2}", embed["description"])
    assert "act hatasi" not in emu.transcript(s)


def test_r4h_warn_visible_panel_history_modlogs_and_ages_out_7g(emu):
    s = emu.create_session("p3", "tr", moderator_grant=True)
    _act(s, {"type": "message", "content": "f.warn alex spam sebebi"})
    # the panel History view shows the recorded WARN (admin_events row)
    _act(s, {"type": "message", "content": "f.modpanel"})
    _act(s, {"type": "button", "button_id": "modpanel:history"})
    hist = _last_bot_embed(s)
    assert hist["selects"]
    _act(s, {"type": "select", "select_id": hist["selects"][0]["id"],
             "values": ["1003"]})
    embed = _last_bot_embed(s)
    assert "Mod Log" in embed["title"]
    assert "WARN" in embed["description"]
    assert "spam sebebi" in embed["description"]
    # f.modlogs ('hepsi' = all) shows it too
    _act(s, {"type": "message", "content": "f.modlogs alex 10 hepsi"})
    embed = _last_bot_embed(s)
    assert "WARN" in embed["description"]
    assert "spam sebebi" in embed["description"]
    # age every admin_events row: the 7g window must exclude it
    db = _fake_db()
    with db._lock:
        db._conn.execute(
            "UPDATE admin_events SET timestamp='2020-01-01 00:00:00'")
        db._conn.commit()
    _act(s, {"type": "message", "content": "f.modlogs alex 10 7g"})
    embed = _last_bot_embed(s)
    assert "Son 7 günde kayıt bulunamadı" in embed["description"]
    assert "spam sebebi" not in embed["description"]
    assert "act hatasi" not in emu.transcript(s)


def test_r4h_wallet_leaderboard_prefix_and_slash_ranked_empty_neutral(emu):
    s = emu.create_session("p5", "tr")
    # empty economy: neutral embed preserved (no icon crash either way)
    _act(s, {"type": "message", "content": "f.wallet leaderboard"})
    embed = _last_bot_embed(s)
    assert "Liderlik Tablosu Boş" in embed["title"]
    assert "henüz ekonomi profili yok" in embed["description"]
    # funded guild: ranked embed, prefix spelling
    _act(s, {"type": "message", "content": "f.daily"})
    _act(s, {"type": "message", "content": "f.wallet leaderboard"})
    embed = _last_bot_embed(s)
    assert "Zenginlik Sıralaması" in embed["title"]
    assert "**#1**" in embed["description"] and "coin" in embed["description"]
    # slash spelling (with an advance past the cooldown window)
    _act(s, {"type": "advance_time", "seconds": 6})
    _act(s, {"type": "slash", "command": "wallet leaderboard"})
    embed = _last_bot_embed(s)
    assert "Zenginlik Sıralaması" in embed["title"]
    assert "**#1**" in embed["description"]
    assert "Bir şeyler ters gitti" not in _all_text(s)
    assert "act hatasi" not in emu.transcript(s)



# -- FIX-R6-HB pins (H7/H5/H6) ---------------------------------------------
# NOTE: these live here (not a separate test file) so the emulator bot
# only loads cogs at this file's slot in the full-suite order; loading
# it ~100 files earlier pollutes other suites sharing main.bot (R6-HB).
import discord as _discord_hb  # noqa: E402
from types import SimpleNamespace as _NS_hb  # noqa: E402

import engine as emu_engine  # noqa: E402
from engine import _outputs_to_messages  # noqa: E402

def test_h7_ephemeral_flag_reaches_embed_and_message(emu):
    s = emu.create_session("uye", "tr")
    out = {"kind": "send", "content": None,
           "embed": _discord_hb.Embed(title="only-you"), "embeds": None,
           "view": None, "modal": None, "ephemeral": True}
    _outputs_to_messages(s, [out])
    msg = s.messages[-1]
    assert msg["ephemeral"] is True
    assert msg["embeds"][0]["ephemeral"] is True


def test_h7_public_embed_carries_ephemeral_false(emu):
    s = emu.create_session("uye", "tr")
    out = {"kind": "send", "content": None,
           "embed": _discord_hb.Embed(title="public"), "embeds": None,
           "view": None, "modal": None}
    _outputs_to_messages(s, [out])
    assert s.messages[-1]["embeds"][0]["ephemeral"] is False


def test_h7_attachment_placeholder_is_language_neutral(emu):
    s = emu.create_session("uye", "de")
    out = {"kind": "send", "content": None, "embed": None, "embeds": None,
           "view": None, "modal": None,
           "file": _NS_hb(filename="rank-1003.png")}
    _outputs_to_messages(s, [out])
    assert s.messages[-1]["embeds"][0]["description"] == \
        "[attachment: rank-1003.png]"


# -- H5 lifecycle dispatch -------------------------------------------------

def _session_db(session):
    return getattr(session, "db", None) or emu_engine._HANDLE.bot.db


def test_h5_join_fires_welcome_dm(emu):
    s = emu.create_session("uye", "tr")
    msgs = s.state()["messages"]
    assert msgs, "member_join welcome must be visible at session open"
    welcome = msgs[0]
    assert welcome["author"]["bot"] is True
    assert welcome.get("channel_id") == "dm"
    assert welcome["embeds"] and welcome["embeds"][0]["title"]
    assert "on_member_join" in emu.transcript(s)


def test_h5_edit_fires_log_listener_without_redispatch(emu):
    s = emu.create_session("uye", "tr")
    db = _session_db(s)

    async def _seed():
        await db.execute(
            "INSERT OR REPLACE INTO log_settings "
            "(guild_id, msg_channel, msg_edit_on, msg_delete_on, "
            "mod_channel, mod_msg_on) VALUES (?,?,?,?,?,?)",
            str(s.server.guild.id), "2003", 1, 1, "", 0)

    emu_engine._HANDLE.run(_seed())
    emu.act(s, {"type": "message", "content": "merhaba dunya"})
    uid = [m["id"] for m in s.state()["messages"]
           if not m["author"]["bot"]][-1]
    bot_before = sum(1 for m in s.state()["messages"] if m["author"]["bot"])
    emu.act(s, {"type": "edit", "message_id": uid,
                "content": "f.ping"})
    # Listener leg: the edited_title log embed (old/new fields) lands.
    log_rows = [m for m in s.state()["messages"]
                if m["author"]["bot"] and any(
                    f["value"] == "merhaba dunya"
                    for e in m["embeds"] for f in e["fields"])]
    assert log_rows, "on_message_edit log listener must write its row"
    # No-re-dispatch pin: editing into a command never re-runs it —
    # exactly one bot message (the log row) was added, no ping reply.
    bot_after = sum(1 for m in s.state()["messages"] if m["author"]["bot"])
    assert bot_after == bot_before + 1
    assert "komut tekrar kosulmadi" in emu.transcript(s)


def test_h5_voice_join_leave_dispatch(emu):
    s = emu.create_session("uye", "tr")
    emu.act(s, {"type": "voice_join", "channel_id": "2001"})
    assert s.member.voice.channel is not None
    assert "voice_join" in emu.transcript(s)
    emu.act(s, {"type": "voice_leave", "channel_id": "2001"})
    assert s.member.voice.channel is None
    assert "voice_leave" in emu.transcript(s)


def test_h5_reaction_records_and_refuses_unknown(emu):
    s = emu.create_session("uye", "tr")
    emu.act(s, {"type": "message", "content": "selam"})
    uid = [m["id"] for m in s.state()["messages"]
           if not m["author"]["bot"]][-1]
    emu.act(s, {"type": "reaction", "message_id": uid, "emoji": "👍"})
    target = next(m for m in s.state()["messages"] if m["id"] == uid)
    assert target["reactions"] and target["reactions"][0]["emoji"] == "👍"
    emu.act(s, {"type": "reaction", "message_id": "m999", "emoji": "👍"})
    assert "bilinmeyen mesaj" in emu.transcript(s)
    emu.act(s, {"type": "nonsense_type"})
    assert "bilinmeyen eylem turu" in emu.transcript(s)


# -- H6 session isolation (per-session FakeDB) ------------------------------

def test_h6_second_session_accepted_and_isolated(emu):
    # Chosen behaviour (README "Session isolation"): a second live
    # session is ACCEPTED (never refused) and owns a separate
    # FakeDB, so creating/using it cannot wipe the first session.
    s1 = emu.create_session("p1", "en")
    emu.act(s1, {"type": "message", "content": "f.daily"})
    db1 = _session_db(s1)
    wallets1 = emu_engine._HANDLE.run(
        db1.fetchall("SELECT user_id, wallet FROM economy"))
    assert wallets1, "s1 daily must persist a wallet row"

    s2 = emu.create_session("p1", "tr")
    assert s2.session_id != s1.session_id
    db2 = _session_db(s2)
    assert db2 is not db1
    emu.act(s2, {"type": "message", "content": "f.ping"})

    # s1's rows and locale survive s2's creation and acts.
    wallets1_after = emu_engine._HANDLE.run(
        db1.fetchall("SELECT user_id, wallet FROM economy"))
    assert [tuple(r) for r in wallets1_after] == [tuple(r) for r in wallets1]
    assert s1.locale == "en"
    assert db1.users[str(s1.member.id)][0] == "en"
    assert db2.users[str(s2.member.id)][0] == "tr"

    # Returning to s1 swaps its DB back in (bot.db follows the act).
    emu.act(s1, {"type": "message", "content": "f.ping"})
    assert emu_engine._HANDLE.bot.db is db1
    assert s1.locale == "en"
def test_dec_d1_mention_known_command_dispatches(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "mention", "content": "ping"})
    assert "Pong" in _all_text(s)


def test_dec_d1_mention_help_dispatches(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "mention", "content": "help"})
    assert _bot_messages(s), "mention help must open the help center"


def test_dec_d1_mention_typo_shows_suggestion_embed(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "mention", "content": "pnig"})
    text = _all_text(s)
    # The existing CommandNotFound suggestion embed, not silence.
    assert "Bunu mu demek istediniz?" in text
    assert "ping" in text


def test_dec_d1_mention_unknown_command_shows_not_found(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "mention", "content": "bilinmeyenxyzqq"})
    assert _bot_messages(s), "unknown mention command must not be silent"
    assert "bulunamadı" in _all_text(s)


def test_dec_d1_plain_greeting_mention_takes_command_not_found_path(emu):
    # Accepted behaviour (owner decision): "@bot merhaba" is treated
    # as an unknown command word and answered by the existing
    # CommandNotFound path instead of a greeting reply.
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "mention", "content": "merhaba"})
    assert _bot_messages(s)
    assert "bulunamadı" in _all_text(s)


def test_dec_d1_f_prefix_regression(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.ping"})
    assert "Pong" in _all_text(s)


def test_dec_d1_slash_regression(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "slash", "content": "ping"})
    assert "Pong" in _all_text(s)


# -- FIX-R7-H1: capture sends fetchable + reaction users surface -------
# Root cause (EVALUATION-EMU-R7 finding 2/6): capture sends were
# never registered in the channel's _sent_messages and ids reset
# to 99001 per act, so giveaway end/reroll/edit and suggest status
# all died at fetch_message with NotFound; reaction acts also
# never mirrored onto the fetched message, so reaction.users()
# read empty.

def _state_msg_text(msg):
    parts = [msg["content"]]
    for emb in msg["embeds"]:
        parts.append(emb["title"] + " " + emb["description"])
        parts.extend(f["name"] + "=" + f["value"] for f in emb["fields"])
    return "\n".join(parts)


def _find_capture(session, state_id):
    for ch in list(session.server.guild.channels) + [session.dm_channel]:
        for cand in getattr(ch, "_sent_messages", []) or []:
            if getattr(cand, "state_message_id", None) == state_id:
                return cand
    return None


def _reaction_users(reaction):
    async def _collect():
        return [u async for u in reaction.users()]

    return emu_engine._HANDLE.run(_collect())


def _purge_r7h1_giveaway_records():
    # The product store is cwd-relative (Data/giveaways.json): the
    # emu server runs from the emu dir, pytest from the repo root.
    # Leftover records from a failed run would collide with this
    # run's fresh-process capture ids, so drop ours from both.
    for path in (os.path.join(REPO_ROOT, "Data", "giveaways.json"),
                 os.path.join(EMU_DIR, "Data", "giveaways.json")):
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        changed = False
        for key in ("active", "history"):
            kept = [
                r for r in data.get(key, [])
                if not str(r.get("prize", "")).startswith(
                    ("R7H1Prize", "R8P5Prize"))]
            changed = changed or len(kept) != len(data.get(key, []))
            data[key] = kept
        if changed:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=4)


def test_r7h1_giveaway_start_reaction_end_reroll_chain(emu):
    _purge_r7h1_giveaway_records()
    s = emu.create_session("p2", "tr")
    _act(s, {"type": "message",
             "content": "f.giveaway start 10m R7H1Prize 1"})
    match = re.search(r"Mesaj ID=?`(\d+)`", _all_text(s))
    assert match, "start confirmation must carry the stored message id"
    record_id = match.group(1)

    announcement = next(
        m for m in s.state()["messages"]
        if m["author"]["bot"]
        and "R7H1Prize" in _state_msg_text(m))
    # The captured send is fetchable by the stored id, bound to
    # the announcement STATE row.
    sent = _find_capture(s, announcement["id"])
    assert sent is not None and str(sent.id) == record_id

    emu.act(s, {"type": "reaction", "message_id": announcement["id"],
                "emoji": "🎉"})
    import discord as _discord
    reaction = _discord.utils.get(sent.reactions, emoji="🎉")
    assert reaction is not None
    entrants = [u for u in _reaction_users(reaction) if not u.bot]
    assert [u.id for u in entrants] == [s.member.id]

    _act(s, {"type": "message",
             "content": f"f.giveaway end {record_id}"})
    text = _all_text(s)
    assert "kazandınız" in text, "end must post the winner announcement"
    assert f"<@{s.member.id}>" in text
    ended_card = next(m for m in s.state()["messages"]
                      if m["id"] == announcement["id"])
    assert "YENİ ÇEKİLİŞ" not in _state_msg_text(ended_card), \
        "end must edit the announcement card itself"

    _act(s, {"type": "message",
             "content": f"f.giveaway reroll {record_id}"})
    # G6: the sole entrant is also the sole past winner, so the reroll
    # pool is exhausted — the command must say so clearly instead of
    # re-picking the same person.
    assert "Uygun katılımcı kalmadı" in _all_text(s), \
        "reroll with no eligible entrants left must answer clearly"
    assert "YENİDEN ÇEKİM" not in _all_text(s), \
        "reroll must not announce the previous winner again"

    # Id allocation stays unique across acts (no 99001-style reset).
    _act(s, {"type": "message",
             "content": "f.giveaway start 10m R7H1PrizeSecond 1"})
    match2 = re.findall(r"Mesaj ID=?`(\d+)`", _all_text(s))
    assert match2 and match2[-1] != record_id
    _act(s, {"type": "message",
             "content": f"f.giveaway end {match2[-1]}"})
    # Leave the shared store clean for later tests (the surface
    # snapshot reads giveaway presence from this file).
    _purge_r7h1_giveaway_records()


def test_r7h1_suggest_card_fetch_and_status_edit(emu):
    s = emu.create_session("p2", "tr")
    _act(s, {"type": "message", "content": "f.suggest channel genel"})
    _act(s, {"type": "message",
             "content": "f.oneri R7H1 topluluk film gecesi onerisi"})
    card = next(
        m for m in s.state()["messages"]
        if m["author"]["bot"]
        and "R7H1 topluluk film gecesi" in _state_msg_text(m))
    sent = _find_capture(s, card["id"])
    assert sent is not None, "suggest card send must be fetchable"

    emu.act(s, {"type": "reaction", "message_id": card["id"],
                "emoji": "👍"})

    _act(s, {"type": "message",
             "content": "f.suggest approve 1 R7H1 kabul sebebi"})
    text = _all_text(s)
    assert "Öneri Mesajına Ulaşılamadı" not in text
    assert "Onaylandı" in text
    updated = next(m for m in s.state()["messages"]
                   if m["id"] == card["id"])
    assert "Onaylandı" in _state_msg_text(updated), \
        "status change must edit the suggestion card itself"
    assert sent.edits, "the fetched card fake must record the edit"


def test_r7hf_giveaway_grant_seed_opens_start_for_p5(emu):
    # FIX-R7-HF (H-R7-2): the "Etkinlik" persona (p5, role 4006) gets
    # the giveaway root only under the opt-in giveaway_grant seed.
    # Negative pin first: a default p5 session keeps the product's
    # real denial; the granted session opens typed start.
    _purge_r7h1_giveaway_records()
    denied = emu.create_session("p5", "tr")
    assert denied.giveaway_grant is False
    _act(denied, {"type": "message",
                  "content": "f.giveaway start 10m R7H1PrizeHF 1"})
    assert "❌ Yetki reddedildi" in _bot_titles(denied.state())
    assert "YENİ ÇEKİLİŞ" not in _all_text(denied)

    granted = emu.create_session("p5", "tr", giveaway_grant=True)
    assert granted.giveaway_grant is True
    _act(granted, {"type": "message",
                   "content": "f.giveaway start 10m R7H1PrizeHF 1"})
    text = _all_text(granted)
    assert "YENİ ÇEKİLİŞ" in text
    assert "Çekiliş Başlatıldı" in text
    assert "act hatasi" not in emu.transcript(granted)
    _purge_r7h1_giveaway_records()


def test_r7hf_purge_log_reason_carries_deleted_samples(emu):
    # FIX-R7-HF (H-R7-3): a plain user message recorded on the
    # channel is returned by purge() with author+content intact, so
    # the PURGE mod-log reason carries the deleted-message sample
    # in emu exactly as in product.
    s = emu.create_session("p3", "tr", moderator_grant=True)
    _act(s, {"type": "message", "content": "r7hf silinecek DEL789"})
    _act(s, {"type": "message", "content": "f.purge 5"})
    _act(s, {"type": "button", "button_id": "modconfirm:purge:confirm"})
    assert any("Mesajlar Silindi" in t for t in _bot_titles(s.state()))
    rows = emu_engine._HANDLE.run(s.db.fetchall(
        "SELECT reason FROM admin_events WHERE action_type = 'PURGE'"))
    reasons = [r["reason"] for r in rows]
    assert reasons, "purge must write a PURGE admin_events row"
    sample = f"{s.member.display_name}: r7hf silinecek DEL789"
    assert any(sample in reason for reason in reasons), reasons
    assert "act hatasi" not in emu.transcript(s)


def test_r7hf_suggest_channel_seed_member_submits(emu):
    # FIX-R7-HF (H-R7-5): with the opt-in suggestion-channel seed a
    # plain member persona submits in its own session — no admin
    # proxy needed to configure the board channel first.
    s = emu.create_session("uye", "tr", suggest_channel=True)
    assert s.suggest_channel is True
    _act(s, {"type": "message",
             "content": "f.suggest R7HF topluluk film gecesi"})
    text = _all_text(s)
    assert "Öneri Kanalı Ayarlanmamış" not in text
    assert "Öneriniz Gönderildi" in text
    assert "R7HF topluluk film gecesi" in text
    assert "act hatasi" not in emu.transcript(s)
# FIX-R7-HE (H-R7-4): a typed bot mention in a plain message act must
# take the same dispatch path as the mention act (product prefix is
# when_mentioned_or("f.")); other-user mentions and plain text stay
# plain messages with no bot reply.
def test_he_typed_mention_ping_dispatches(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "<@1009> ping"})
    assert "Pong" in _all_text(s)


def test_he_typed_nick_mention_ping_dispatches(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "<@!1009> ping"})
    assert "Pong" in _all_text(s)


def test_he_typed_mention_other_user_stays_plain(emu):
    s = emu.create_session("uye", "tr")
    bots_before = len(_bot_messages(s))
    _act(s, {"type": "message", "content": "<@1003> ping"})
    assert len(_bot_messages(s)) == bots_before
    assert "Pong" not in _all_text(s)


def test_he_plain_text_still_not_dispatched(emu):
    s = emu.create_session("uye", "tr")
    bots_before = len(_bot_messages(s))
    _act(s, {"type": "message", "content": "merhaba ping"})
    assert len(_bot_messages(s)) == bots_before


# CONF-1: the double-prefix mention form ("@bot f.help") must dispatch
# the bare command. The product prefix callable resolves the
# mention+"f." variants longest-first; these pins cover every
# acceptance surface on the real dispatch path (bot member id 1009).
def test_conf1_typed_mention_f_help_opens_help_center(emu):
    for content in ("<@1009> f.help", "<@!1009> f.help"):
        s = emu.create_session("uye", "tr")
        _act(s, {"type": "message", "content": content})
        embed = _last_bot_embed(s)
        assert "Yardım Merkezi" in embed["title"], content
        assert embed["selects"] and embed["selects"][0]["id"] == "help:category", content


def test_conf1_mention_help_and_f_help_land_on_same_center(emu):
    titles = []
    for content in ("f.help", "<@1009> help", "<@1009> f.help"):
        s = emu.create_session("uye", "tr")
        _act(s, {"type": "message", "content": content})
        titles.append(_last_bot_embed(s)["title"])
    assert titles[0] == titles[1] == titles[2]
    assert "Yardım Merkezi" in titles[0]


def test_conf1_typed_mention_f_ping_pongs(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "<@1009> f.ping"})
    assert "Pong" in _last_bot_embed(s)["title"]


def test_conf1_typed_mention_pnig_gets_suggestion_embed(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "<@1009> pnig"})
    embed = _last_bot_embed(s)
    assert "Bunu mu demek istediniz" in embed["title"]
    assert "<@1009> ping" in embed["description"]


def test_conf1_typed_mention_unknown_word_gets_not_found_text(emu):
    # DEC-D1 preserved: a mention word with no near command still gets
    # the plain CommandNotFound text, not the suggestion embed.
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "<@1009> merhaba"})
    text = _all_text(s)
    assert "Komut bulunamadı" in text
    assert "Bunu mu demek istediniz" not in text
    assert "Yardım Merkezi" not in text


def test_conf1_prefix_and_slash_regressions(emu):
    s = emu.create_session("uye", "tr")
    _act(s, {"type": "message", "content": "f.ping"})
    assert "Pong" in _last_bot_embed(s)["title"]
    s2 = emu.create_session("uye", "tr")
    _act(s2, {"type": "slash", "command": "ping"})
    assert "Pong" in _last_bot_embed(s2)["title"]
    s3 = emu.create_session("uye", "tr")
    _act(s3, {"type": "slash", "command": "help"})
    assert "Yardım Merkezi" in _last_bot_embed(s3)["title"]


# FIX-R7-HE (H-R7-6): directed captures render under their DESTINATION
# channel in STATE — a member DM (the seam the suggestion-status DM
# uses: author.send) carries channel_id "dm" even during a guild act,
# and a log-channel send carries that channel, while a plain reply in
# the act's own/default channel keeps the legacy tag shape.
def _he_capture(session, send_getter):
    import asyncio

    outputs = []
    patched = emu_engine._install_capture(session, outputs)

    async def go():
        await send_getter(session)(embed=_discord_hb.Embed(title="he-tag"))

    try:
        asyncio.run(go())
    finally:
        emu_engine._restore_capture(*patched)
    return outputs


def test_he_member_dm_capture_tagged_dm_in_guild_act(emu):
    s = emu.create_session("uye", "tr")
    s._active_channel_id = "2001"
    outputs = _he_capture(s, lambda s: s.member.send)
    _outputs_to_messages(s, outputs)
    msg = s.messages[-1]
    assert msg.get("channel_id") == "dm"
    assert msg.get("channel_name") == "DM — Kumiho"


def test_he_log_channel_capture_tagged_with_destination(emu):
    s = emu.create_session("uye", "tr")
    s._active_channel_id = "2001"
    outputs = _he_capture(s, lambda s: s.server.kanal_mod_log.send)
    _outputs_to_messages(s, outputs)
    msg = s.messages[-1]
    assert msg.get("channel_id") == "2003"
    assert msg.get("channel_name") == "mod-log"


def test_he_default_channel_reply_stays_tag_free(emu):
    s = emu.create_session("uye", "tr")
    outputs = _he_capture(s, lambda s: s.server.kanal_genel.send)
    _outputs_to_messages(s, outputs)
    assert "channel_id" not in s.messages[-1]


# -- EMU-HB2 pins (P1/P2/P3 harness findings) --------------------------------

def _hb2_all_buttons(state):
    found = []
    for msg in state["messages"]:
        for emb in msg.get("embeds") or []:
            for btn in emb.get("buttons") or []:
                found.append((msg, btn))
    return found


def test_hb2_setup_send_panel_button_materializes_panel_message(emu):
    # P2 S4: the ticket setup panel confirms "panel sent" but the panel
    # message (open_ticket_btn) never appeared in STATE, because sends
    # issued during a button act were never captured into outputs.
    s = emu.create_session("kurucu", "tr")
    _act(s, {"type": "message", "content": "f.setup"})
    _act(s, {"type": "select", "select_id": "setup:menu", "values": ["ticket"]})
    send_panel = [b for _m, b in _hb2_all_buttons(s.state())
                  if "Gönder" in (b.get("label") or "")]
    assert send_panel, "send-panel button must be visible in STATE"
    _act(s, {"type": "button", "button_id": send_panel[0]["id"]})
    panel_buttons = [b for _m, b in _hb2_all_buttons(s.state())
                     if b.get("id") == "open_ticket_btn"]
    assert panel_buttons, "ticket panel message must materialize in STATE"


def test_hb2_form_sablon_appeal_button_materializes_in_created_channel(emu):
    # P2 S3: `f.form sablon` creates new channels mid-act and posts the
    # appeal button there; that send bypassed capture entirely.
    s = emu.create_session("kurucu", "tr")
    known_channel_ids = {str(c.id) for c in s.server.guild.channels}
    _act(s, {"type": "message", "content": "f.form sablon"})
    created = [c for c in s.server.guild.channels
               if str(c.id) not in known_channel_ids]
    assert created, "appeal template must create its log channel"
    buttons_in_created = [
        b for m, b in _hb2_all_buttons(s.state())
        if str(m.get("channel_id")) in {str(c.id) for c in created}
    ]
    assert buttons_in_created, "appeal button must be visible in STATE"


def test_hb2_voice_join_grants_mapped_role_and_leave_removes_it(emu):
    # P3 S3: voice-role grant on join could not be exercised — the fake
    # member had no add_roles/remove_roles and FakeDB had no voice-role
    # accessors, so the real listener silently no-opped.
    s = emu.create_session("uye", "tr")
    db = _session_db(s)

    async def _seed_mapping():
        await db.add_voice_role(str(s.server.guild.id), "2001", "4004")

    emu_engine._HANDLE.run(_seed_mapping())
    assert getattr(s.server.guild, "bitrate_limit", None), \
        "FakeGuild must expose bitrate_limit (private_voice crash)"
    emu.act(s, {"type": "voice_join", "channel_id": "2001"})
    role_ids = {str(r.id) for r in s.member.roles}
    assert "4004" in role_ids, "voice join must grant the mapped role"
    emu.act(s, {"type": "voice_leave", "channel_id": "2001"})
    role_ids = {str(r.id) for r in s.member.roles}
    assert "4004" not in role_ids, "voice leave must remove the granted role"


def test_hb2_private_voice_hub_join_creates_room(emu):
    # P3/private_voice crash logs: hub join died on missing
    # guild.bitrate_limit / member.move_to / channel.delete surfaces.
    s = emu.create_session("uye", "tr")
    db = _session_db(s)

    async def _seed_hub():
        await db.execute(
            "INSERT INTO private_voice_hubs (guild_id, category_id, hub_id) "
            "VALUES (?, ?, ?)", str(s.server.guild.id), "2101", "2001")

    emu_engine._HANDLE.run(_seed_hub())
    before_channels = {c.id for c in s.server.guild.channels}
    emu.act(s, {"type": "voice_join", "channel_id": "2001"})
    new_channels = [c for c in s.server.guild.channels
                    if c.id not in before_channels]
    assert new_channels, "hub join must create the member's voice room"

    async def _room_row():
        return await db.fetchone(
            "SELECT channel_id FROM private_voice_rooms WHERE owner_id=?",
            str(s.member.id))

    assert emu_engine._HANDLE.run(_room_row()) is not None


def test_hb2_unknown_act_is_refused_and_delete_act_works(emu):
    # P3 friction 5: unknown act types and delete shapes returned
    # ok:true with zero effect; the contract must refuse loudly and a
    # real delete act must fire on_message_delete.
    s = emu.create_session("uye", "tr")
    emu.act(s, {"type": "voice_enter", "channel_id": "2001"})
    last = getattr(s, "_last_act", {})
    assert last.get("ok") is False, "unknown act must be refused, not ok:true"
    assert "voice_enter" in str(last.get("reason") or "")

    _act(s, {"type": "message", "content": "silinecek mesaj hb2"})
    uid = [m["id"] for m in s.state()["messages"]
           if not m["author"]["bot"]][-1]
    emu.act(s, {"type": "delete", "message_id": uid})
    last = getattr(s, "_last_act", {})
    assert last.get("ok") is True
    remaining = [m["id"] for m in s.state()["messages"]]
    assert uid not in remaining, "deleted message must leave STATE"
    assert "message_delete" in emu.transcript(s)

    emu.act(s, {"type": "delete", "message_id": "m999"})
    assert getattr(s, "_last_act", {}).get("ok") is False


def test_hb2_actor_role_applied_and_unknown_rejected(emu):
    # P3: actor_role=moderator|admin was silently ignored (fell back to
    # the default member alex). It must select the member or refuse.
    s = emu.create_session("uye", "tr", actor_role="moderator")
    assert s.member.name == "deniz", "actor_role=moderator must apply"
    assert s.state().get("actor_role") == "moderator"
    try:
        emu.create_session("uye", "tr", actor_role="superuser")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown actor_role must raise, not fall back")


def test_hb2_seeded_open_poll_is_votable_and_starboard_record_exists(emu):
    # P1: no pre-opened poll (vote leg impossible) and no starboard
    # entry existed in the fixture guild.
    s = emu.create_session("uye", "tr")
    state = s.state()
    poll_msgs = [m for m in state["messages"]
                 if any(b.get("id") == "poll:vote:0"
                        for e in m.get("embeds") or []
                        for b in e.get("buttons") or [])]
    assert poll_msgs, "seeded open poll must be visible with vote buttons"
    poll_msg = poll_msgs[0]
    assert str(poll_msg.get("channel_id")) == "2001"

    _act(s, {"type": "message", "content": "f.poll list"})
    assert "film gecesi" in _all_text(s), "poll list must show the seeded poll"

    _act(s, {"type": "button", "button_id": "poll:vote:0",
             "message_id": poll_msg["id"]})
    updated = next(m for m in s.state()["messages"] if m["id"] == poll_msg["id"])
    desc = "\n".join(e.get("description") or "" for e in updated["embeds"])
    assert "%100" in desc, "seeded poll vote must count and re-render"

    star_msgs = [m for m in s.state()["messages"]
                 if str(m.get("channel_id")) == "2002" and m["author"]["bot"]
                 and m.get("embeds")]
    assert star_msgs, "seeded starboard post must be visible in #duyurular"
    db = _session_db(s)

    async def _entry():
        return await db.fetchone(
            "SELECT star_count FROM starboard_entries WHERE guild_id=?",
            str(s.server.guild.id))

    row = emu_engine._HANDLE.run(_entry())
    assert row is not None and int(row["star_count"]) == 5

    # Cleanup (giveaway-pin pattern): the counted vote persisted to
    # the shared polls.json fixture store — reset the seeded record's
    # votes so the committed fixture stays byte-stable across runs.
    _poll_path = os.path.join(REPO_ROOT, "docs", "night-shift", "ux-sim",
                              "emu", "Data", "polls.json")
    with open(_poll_path, encoding="utf-8") as fh:
        _data = json.load(fh)
    for _rec in _data.get("active", []):
        if _rec.get("message_id") == 99100:
            _rec["votes"] = {}
    with open(_poll_path, "w", encoding="utf-8") as fh:
        json.dump(_data, fh, indent=4, ensure_ascii=False)


# -- FLOW5-EMU-MESSAGE pin ---------------------------------------------------
# A plain emu chat act is a real gateway message: it must run the real
# Messages.on_message cog listener so message_created content rules
# fire live in the emulator (persona-p3 BLOCKED-HARNESS: the emu
# command path reproduced only main.on_message, so the listener --
# and every content rule -- never ran). The guards stay in the
# product listener and are pinned here end-to-end: feature env off
# and DM acts stay silent. Bot-author skipping is the listener's own
# guard, pinned live in tests/test_flows_p3_content.py
# (test_bot_author_ignored_live); emu chat acts are always authored
# by the human persona member, so it cannot be driven via an act.
def test_flow5_content_rule_fires_from_plain_chat_act(emu, monkeypatch):
    from core import flows as fc

    monkeypatch.setenv("FLOW_CONTENT_TRIGGERS_ENABLED", "1")
    s = emu.create_session("kurucu", "tr")
    marker = "FLOW5PIN-YANIT yardim geliyor"
    rec = {
        "id": "ruleflow5pin", "name": "pin-yardim",
        "event_type": "message_created",
        "guild_id": str(s.server.guild.id),
        "conditions": [{"kind": "content_contains", "literal": "yardim"}],
        "actions": [{"kind": "send_message", "template": marker,
                     "channel_id": None}],
        "state": "enabled", "created_by": str(s.member.id),
        "owner_role_ids_snapshot": [str(r.id) for r in s.member.roles],
        "cooldown_seconds": 0,
    }
    rec["tier"] = fc.rule_tier(rec)
    rec["version"] = fc.rule_version(rec)
    s.db.flow_rules[rec["id"]] = rec

    def _pin_count():
        return sum(1 for m in s.state()["messages"]
                   if marker in (m["content"] or ""))

    assert _pin_count() == 0
    # Plain (non-command) chat act -> content rule fires via the
    # real Messages.on_message listener and renders into STATE.
    _act(s, {"type": "message", "content": "yardim lazim bana"})
    assert _pin_count() == 1
    executed = [e for e in s.db.flow_executions
                if e.get("rule_id") == rec["id"]
                and e.get("outcome") == "executed"]
    assert executed and executed[0]["action_kind"] == "send_message"
    assert "on_message listener" in emu.transcript(s)

    # DM act: guild-only guard in the listener keeps it silent.
    _act_dm(s, "yardim dm iletisi")
    assert _pin_count() == 1

    # Feature off: FLOW_CONTENT_TRIGGERS_ENABLED=0 is a silent no-op.
    monkeypatch.setenv("FLOW_CONTENT_TRIGGERS_ENABLED", "0")
    _act(s, {"type": "message", "content": "yardim ikinci kez"})
    assert _pin_count() == 1
    assert "act hatasi" not in emu.transcript(s)


def test_cog_tick_loops_survive_and_drain_web_giveaway_start(
        emu, tmp_path, monkeypatch, request):
    # FLOW12-EMUTICK (emu-scenarios §9): cog tick loops used to die
    # permanently at load -- the emu bot never logs in, so
    # bot.wait_until_ready() raised RuntimeError (Client._ready is
    # MISSING until login) and tasks.Loop re-raised it, killing e.g.
    # Giveaways.check_active_giveaways before any tick ran. The
    # harness now installs a set ready-event before load_cogs().
    # Prove at the fake-harness level (no Discord): the cog loads,
    # its loop task is alive, a tick executes without dying, and a
    # queued web-start request drains into an active record.
    s = emu.create_session("p2", "tr")
    # Teardown isolation (test pollution): the manual tick below
    # drains the web-start request through _create_giveaway, which
    # resolves the guild locale via bot.db (the session FakeDB:
    # locale "tr", no guild row -> get_guild_locale falls back to
    # "tr"). i18n_store then TTL-caches
    # _guild_locale_cache["3001"] == "tr" (GUILD_TTL) in its
    # module-global cache. This is the last test in the file, so no
    # later create_session clears it (engine clears user/guild
    # caches only on session creation), and the stale entry shadows
    # a later FakeDB's direct set_guild_locale("3001", "de"):
    # resolve_locale returns "tr" where
    # test_fakedb_locale_none_and_delete_sync expects "de".
    # Drop this session's user/guild/override entries via the public
    # invalidators on teardown; monkeypatch restores the gw module
    # attrs (DB_FILE/REQUESTS_*) and the env gate itself.
    def _drop_locale_caches():
        from core import i18n_store

        i18n_store.invalidate_guild_locale(s.server.guild.id)
        i18n_store.invalidate_user_locale(s.member.id)
        i18n_store.invalidate_guild_overrides(s.server.guild.id)

    request.addfinalizer(_drop_locale_caches)
    bot = _HANDLE.bot
    assert bot.is_ready()
    cog = bot.get_cog("Giveaways")
    assert cog is not None
    loop = cog.check_active_giveaways
    # The first tick already fired while cogs were loading; the loop
    # task must still be alive (pre-fix it finished with RuntimeError).
    assert loop.is_running()

    # Patch the COG's own module globals, not a plain import's:
    # discord.py's extension loader can instantiate a distinct
    # Commands.giveaways module object from an earlier plain import
    # (e.g. test_giveaway_web_start_bot collected in the same
    # process), and the tick reads DB_FILE/REQUESTS_* from its own
    # module object.
    gw = sys.modules[type(cog).__module__]

    db_file = tmp_path / "giveaways.json"
    requests_dir = tmp_path / "giveaway_requests"
    requests_dir.mkdir()
    db_file.write_text(json.dumps({"active": [], "history": []}),
                       encoding="utf-8")
    monkeypatch.setattr(gw, "DB_FILE", db_file)
    monkeypatch.setattr(gw, "REQUESTS_DIR", requests_dir)
    monkeypatch.setattr(gw, "REQUESTS_FILE",
                        tmp_path / "giveaway_requests.json")
    guild_id = s.server.guild.id
    channel_id = s.server.kanal_genel.id
    req_path = requests_dir / "req-0000000000001-emutick.json"
    req_path.write_text(json.dumps({
        "guild_id": str(guild_id), "channel_id": str(channel_id),
        "prize": "EmuTickPrize", "winners_count": 1,
        "duration_minutes": 60, "action": "start",
        "requested_by": str(s.member.id), "requested_at": 123.0,
    }), encoding="utf-8")
    monkeypatch.setenv("FLOW_GIVEAWAY_WEB_START_ENABLED", "1")

    async def _tick():
        await cog.check_active_giveaways.coro(cog)

    _HANDLE.run(_tick())
    data = json.loads(db_file.read_text(encoding="utf-8"))
    assert len(data["active"]) == 1
    rec = data["active"][0]
    assert rec["prize"] == "EmuTickPrize"
    assert rec["guild_id"] == guild_id
    assert rec["channel_id"] == channel_id
    assert not req_path.exists()  # drained request file cleared
    # A second tick still runs and the loop task never died.
    _HANDLE.run(_tick())
    assert loop.is_running()


def test_web_started_giveaway_end_and_reroll_read_fixture_reaction_users(
        emu, tmp_path, monkeypatch, request):
    # FLOW12-EMUFakeReact (emu-scenarios §10): a tick-created giveaway
    # announcement is a fixtures FakeSentMessage (FakeChannel.send),
    # not a capture send, so _end_giveaway's
    # ``[u async for u in reaction.users() if not u.bot]`` raised
    # AttributeError and killed check_active_giveaways, leaving the
    # web cancel request stuck. Fixtures now record reactors in the
    # same store add_reaction writes (product's own 🎉 add seeds the
    # bot author; seeding a member passes user=member, the engine
    # reaction-act shape), and users() yields them.
    s = emu.create_session("p2", "tr")
    # Same locale-cache teardown isolation as the tick test above:
    # _resolve_loc caches guild 3001 == "tr" module-globally.
    def _drop_locale_caches():
        from core import i18n_store

        i18n_store.invalidate_guild_locale(s.server.guild.id)
        i18n_store.invalidate_user_locale(s.member.id)
        i18n_store.invalidate_guild_overrides(s.server.guild.id)

    request.addfinalizer(_drop_locale_caches)
    bot = _HANDLE.bot
    cog = bot.get_cog("Giveaways")
    assert cog is not None
    gw = sys.modules[type(cog).__module__]

    db_file = tmp_path / "giveaways.json"
    requests_dir = tmp_path / "giveaway_requests"
    requests_dir.mkdir()
    db_file.write_text(json.dumps({"active": [], "history": []}),
                       encoding="utf-8")
    monkeypatch.setattr(gw, "DB_FILE", db_file)
    monkeypatch.setattr(gw, "REQUESTS_DIR", requests_dir)
    monkeypatch.setattr(gw, "REQUESTS_FILE",
                        tmp_path / "giveaway_requests.json")
    guild_id = s.server.guild.id
    channel_id = s.server.kanal_genel.id
    req_path = requests_dir / "req-0000000000002-emufake.json"
    req_path.write_text(json.dumps({
        "guild_id": str(guild_id), "channel_id": str(channel_id),
        "prize": "EmuFakePrize", "winners_count": 1,
        "duration_minutes": 60, "action": "start",
        "requested_by": str(s.member.id), "requested_at": 123.0,
    }), encoding="utf-8")
    monkeypatch.setenv("FLOW_GIVEAWAY_WEB_START_ENABLED", "1")

    async def scenario():
        import discord

        await cog.check_active_giveaways.coro(cog)
        data = json.loads(db_file.read_text(encoding="utf-8"))
        assert len(data["active"]) == 1
        assert not req_path.exists()  # web-start drain created it
        rec = data["active"][0]

        # The tick-sent announcement is the fixtures message, fetched
        # back exactly like _end_giveaway/_reroll_history_giveaway do.
        announcement = await s.server.kanal_genel.fetch_message(
            rec["message_id"])
        reaction = discord.utils.get(announcement.reactions, emoji="🎉")
        assert reaction is not None
        # _create_giveaway's product add_reaction("🎉") seeded the bot
        # author in the same store users() reads.
        assert [u.id async for u in reaction.users()] == [
            s.server.guild.me.id]

        reactor_other = next(
            m for m in s.server.guild.members
            if m.id != s.member.id and not m.bot)
        # Fixture seeding API (engine reaction act passes user= too);
        # a repeat add by the same member stays one entrant.
        await announcement.add_reaction("🎉", user=s.member)
        await announcement.add_reaction("🎉", user=s.member)
        await announcement.add_reaction("🎉", user=reactor_other)
        assert [u.id async for u in reaction.users()] == [
            s.server.guild.me.id, s.member.id, reactor_other.id]

        data = gw._load()
        outcome = await cog._end_giveaway(data["active"][0], data)
        assert outcome is None  # announcement reached, winner drawn
        assert len(data["history"]) == 1
        first_winners = data["history"][0]["winners"]
        assert len(first_winners) == 1
        assert first_winners[0] in (s.member.id, reactor_other.id)

        # Reroll on the same message draws the other entrant
        # (past winners excluded from the pool).
        assert await cog._reroll_history_giveaway(
            data["history"][0], data) is True
        assert set(data["history"][0]["winners"]) == {
            s.member.id, reactor_other.id}

    _HANDLE.run(scenario())


def test_tick_sent_giveaway_announcement_in_state_reaction_act_draws(
        emu, tmp_path, monkeypatch, request):
    # FLOW12-EMUSTATE (emu-scenarios §11 leg 2): a tick-created
    # giveaway announcement (web-start drain -> fixtures
    # FakeChannel.send) got no STATE row, so a later session reaction
    # act on the real message id was refused ("bilinmeyen mesaj:
    # 9701") and winner seeding was impossible in emu. Tick/cog sends
    # now mirror into the active session STATE exactly like act-sent
    # ones (same record shape, same fake<->row binding), and the
    # reaction act resolves both the STATE id and the real numeric
    # id onto the one FakeSentMessage (_users single store).
    s = emu.create_session("p2", "tr")
    # Same locale-cache teardown isolation as the tick tests above:
    # _resolve_loc caches guild 3001 == "tr" module-globally and a
    # stale entry would shadow a later FakeDB's guild locale.
    def _drop_locale_caches():
        from core import i18n_store

        i18n_store.invalidate_guild_locale(s.server.guild.id)
        i18n_store.invalidate_user_locale(s.member.id)
        i18n_store.invalidate_guild_overrides(s.server.guild.id)

    request.addfinalizer(_drop_locale_caches)
    bot = _HANDLE.bot
    cog = bot.get_cog("Giveaways")
    assert cog is not None
    gw = sys.modules[type(cog).__module__]

    db_file = tmp_path / "giveaways.json"
    requests_dir = tmp_path / "giveaway_requests"
    requests_dir.mkdir()
    db_file.write_text(json.dumps({"active": [], "history": []}),
                       encoding="utf-8")
    monkeypatch.setattr(gw, "DB_FILE", db_file)
    monkeypatch.setattr(gw, "REQUESTS_DIR", requests_dir)
    monkeypatch.setattr(gw, "REQUESTS_FILE",
                        tmp_path / "giveaway_requests.json")
    guild_id = s.server.guild.id
    channel_id = s.server.kanal_genel.id
    req_path = requests_dir / "req-0000000000003-emustate.json"
    req_path.write_text(json.dumps({
        "guild_id": str(guild_id), "channel_id": str(channel_id),
        "prize": "EmuStatePrize", "winners_count": 1,
        "duration_minutes": 60, "action": "start",
        "requested_by": str(s.member.id), "requested_at": 123.0,
    }), encoding="utf-8")
    monkeypatch.setenv("FLOW_GIVEAWAY_WEB_START_ENABLED", "1")

    async def _tick():
        await cog.check_active_giveaways.coro(cog)

    _HANDLE.run(_tick())
    data = json.loads(db_file.read_text(encoding="utf-8"))
    assert len(data["active"]) == 1 and not req_path.exists()
    rec = data["active"][0]
    real_id = rec["message_id"]

    # The tick-created announcement appears in STATE as a bot row of
    # the act-sent shape, carrying the prize.
    state = s.state()

    def _row_text(m):
        parts = [m["content"]]
        for e in m["embeds"]:
            parts.append(e["title"] + e["description"])
            parts.extend(f["name"] + f["value"] for f in e["fields"])
        return "\n".join(parts)

    row = next(
        (m for m in state["messages"]
         if m["author"]["bot"] and "EmuStatePrize" in _row_text(m)),
        None)
    assert row is not None, "tick announcement must appear in STATE"
    assert set(row) >= {"id", "author", "content", "embeds", "timestamp"}
    state_id = row["id"]

    # An unknown numeric id is still refused (numeric resolution is
    # a fallback onto the binding, not a blanket pass).
    EMULATOR.act(s, {"type": "reaction",
                     "message_id": "4242424242", "emoji": "🎉"})
    assert s._last_act["ok"] is False

    # Reaction act by the session member on the REAL message id
    # (the §11 attempted form, refused pre-fix) succeeds.
    EMULATOR.act(s, {"type": "reaction",
                     "message_id": str(real_id), "emoji": "🎉"})
    assert s._last_act["ok"] is True, s._last_act

    # It lands in the single store: the fetched FakeSentMessage's
    # 🎉 FakeReaction._users (bot seed from _create_giveaway + the
    # member), and in the STATE row's reactions list.
    async def _check_reaction():
        import discord

        announcement = await s.server.kanal_genel.fetch_message(real_id)
        reaction = discord.utils.get(announcement.reactions, emoji="🎉")
        assert reaction is not None
        return reaction

    reaction = _HANDLE.run(_check_reaction())
    assert [u.id for u in reaction._users] == [
        s.server.guild.me.id, s.member.id]
    state_row = next(m for m in s.state()["messages"]
                     if m["id"] == state_id)
    assert any(r["emoji"] == "🎉" and r["user_id"] == str(s.member.id)
               for r in state_row.get("reactions", []))

    # _end_giveaway draws that member (the only non-bot entrant).
    async def _end():
        data = gw._load()
        outcome = await cog._end_giveaway(data["active"][0], data)
        return outcome, data

    outcome, data = _HANDLE.run(_end())
    assert outcome is None
    assert len(data["history"]) == 1
    assert data["history"][0]["winners"] == [s.member.id]
