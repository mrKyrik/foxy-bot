"""DEC-D1: mention prefix (`when_mentioned_or("f.")`) dispatch tests.

Pins the owner-approved behaviour: a known command invoked by
mentioning the bot dispatches, an unknown mention command lands on
the existing CommandNotFound path (suggestion embed or the plain
not-found text — never silent), a plain greeting mention falls onto
the same CommandNotFound path, and the `f.` prefix plus slash
invocation keep working. Dispatch runs through the emulator's real
Context subclass (`EmuContext`) against the real `main.bot`; no
network or real Discord connection is involved.
"""
import os
import sys
from types import SimpleNamespace

import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EMU_DIR = os.path.join(REPO_ROOT, "docs", "night-shift", "ux-sim", "emu")
for path in (REPO_ROOT, EMU_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)

os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ.setdefault("OWNER_ID", "123456789")

import discord  # noqa: E402
import main  # noqa: E402
from discord.ext import commands  # noqa: E402
from engine import EMULATOR  # noqa: E402


@pytest.fixture(scope="module")
def emu():
    return EMULATOR


def _bot_messages(session):
    return [m for m in session.state()["messages"] if m["author"]["bot"]]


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


class TestPrefixResolution:
    """The product prefix callable resolves to mentions + "f."."""

    def test_main_bot_prefix_is_the_when_mentioned_or_callable(self):
        # A plain "f." string would mean the DEC-D1 change regressed.
        assert callable(main.bot.command_prefix)

    def test_resolved_prefixes_include_mentions_and_f(self):
        import asyncio

        async def _resolve():
            fresh = commands.Bot(
                command_prefix=main.bot.command_prefix,
                intents=discord.Intents.default(),
            )
            fresh._connection.user = SimpleNamespace(id=424242)
            try:
                return await fresh.get_prefix(SimpleNamespace())
            finally:
                await fresh.close()

        prefixes = asyncio.run(_resolve())
        assert "<@424242> " in prefixes
        assert "<@!424242> " in prefixes
        assert "f." in prefixes


class TestMentionDispatch:
    def test_mention_known_command_dispatches(self, emu):
        s = emu.create_session("uye", "tr")
        _act(s, {"type": "mention", "content": "ping"})
        assert "Pong" in _all_text(s)

    def test_mention_help_dispatches(self, emu):
        s = emu.create_session("uye", "tr")
        _act(s, {"type": "mention", "content": "help"})
        assert _bot_messages(s), "mention help must open the help center"

    def test_mention_typo_shows_suggestion_embed(self, emu):
        s = emu.create_session("uye", "tr")
        _act(s, {"type": "mention", "content": "pnig"})
        text = _all_text(s)
        # The existing CommandNotFound suggestion embed, not silence.
        assert "Bunu mu demek istediniz?" in text
        assert "ping" in text

    def test_mention_unknown_command_shows_not_found(self, emu):
        s = emu.create_session("uye", "tr")
        _act(s, {"type": "mention", "content": "bilinmeyenxyzqq"})
        assert _bot_messages(s), "unknown mention command must not be silent"
        assert "bulunamadı" in _all_text(s)

    def test_plain_greeting_mention_takes_command_not_found_path(self, emu):
        # Accepted behaviour (owner decision): "@bot merhaba" is treated
        # as an unknown command word and answered by the existing
        # CommandNotFound path instead of a greeting reply.
        s = emu.create_session("uye", "tr")
        _act(s, {"type": "mention", "content": "merhaba"})
        assert _bot_messages(s)
        assert "bulunamadı" in _all_text(s)

    def test_f_prefix_regression(self, emu):
        s = emu.create_session("uye", "tr")
        _act(s, {"type": "message", "content": "f.ping"})
        assert "Pong" in _all_text(s)

    def test_slash_regression(self, emu):
        s = emu.create_session("uye", "tr")
        _act(s, {"type": "slash", "content": "ping"})
        assert "Pong" in _all_text(s)
