"""FIX-R6-HB pins: H7 surface honesty (ephemeral flag, attachment
placeholder), H5 lifecycle dispatch, H6 per-session DB isolation.
"""

import os
import sys
from types import SimpleNamespace

import discord
import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EMU_DIR = os.path.join(REPO_ROOT, "docs", "night-shift", "ux-sim", "emu")
if EMU_DIR not in sys.path:
    sys.path.insert(0, EMU_DIR)

import engine as emu_engine  # noqa: E402
from engine import EMULATOR, _outputs_to_messages  # noqa: E402


@pytest.fixture(scope="module")
def emu():
    return EMULATOR


def test_h7_ephemeral_flag_reaches_embed_and_message(emu):
    s = emu.create_session("uye", "tr")
    out = {"kind": "send", "content": None,
           "embed": discord.Embed(title="only-you"), "embeds": None,
           "view": None, "modal": None, "ephemeral": True}
    _outputs_to_messages(s, [out])
    msg = s.messages[-1]
    assert msg["ephemeral"] is True
    assert msg["embeds"][0]["ephemeral"] is True


def test_h7_public_embed_carries_ephemeral_false(emu):
    s = emu.create_session("uye", "tr")
    out = {"kind": "send", "content": None,
           "embed": discord.Embed(title="public"), "embeds": None,
           "view": None, "modal": None}
    _outputs_to_messages(s, [out])
    assert s.messages[-1]["embeds"][0]["ephemeral"] is False


def test_h7_attachment_placeholder_is_language_neutral(emu):
    s = emu.create_session("uye", "de")
    out = {"kind": "send", "content": None, "embed": None, "embeds": None,
           "view": None, "modal": None,
           "file": SimpleNamespace(filename="rank-1003.png")}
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
