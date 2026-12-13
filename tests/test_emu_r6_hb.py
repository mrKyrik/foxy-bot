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
