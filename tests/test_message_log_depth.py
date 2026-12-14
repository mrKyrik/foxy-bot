"""Pin tests for GAP-B3 LogDepth (G21): message delete/edit log depth.

Covers the documented 1000-char content cap (embed + DB), attachment
listing (including attachment-only deletes), the edit diff summary,
the per-author Discord-send rate gate with coalesced suppression, the
off-toggle silence, and the bot-author exclusion.
"""

import asyncio
from types import SimpleNamespace

import pytest

from Events.messages import (
    MESSAGE_LOG_CONTENT_CAP,
    Messages,
    _attachment_names,
    _cap_content,
    _edit_diff_summary,
)


def _run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


# ---------------------------------------------------------------- fakes
class FakeDB:
    def __init__(self, settings):
        self.settings = settings
        self.db_events = []

    async def fetchone(self, sql, *args):
        if "log_settings" in sql:
            return self.settings
        return None  # locale lookups -> default

    async def log_db_event(self, **kwargs):
        self.db_events.append(kwargs)


class FakeChannel:
    def __init__(self, cid):
        self.id = cid
        self.mention = f"<#{cid}>"
        self.sent = []

    async def send(self, embed=None, **kwargs):
        self.sent.append(embed)
        return SimpleNamespace(id=999)


def _author(uid=111, bot=False):
    return SimpleNamespace(
        id=uid, bot=bot, name="user", display_name="User",
        mention=f"<@{uid}>", display_avatar=SimpleNamespace(url="https://cdn.test/a.png"),
    )


def _message(content="hello world", author=None, attachments=(), channel=None, guild=None):
    guild = guild or SimpleNamespace(
        id=42, get_channel=lambda cid: _LOG_CHANNEL[0],
        me=SimpleNamespace(guild_permissions=SimpleNamespace(view_audit_log=False)),
    )
    return SimpleNamespace(
        id=555, guild=guild, author=author or _author(),
        channel=channel or SimpleNamespace(id=77, mention="<#77>"),
        content=content, attachments=list(attachments),
        jump_url="https://discord.test/m/555",
    )


_LOG_CHANNEL = [None]
_SETTINGS_ON = {
    "msg_channel": "88", "msg_delete_on": 1, "msg_edit_on": 1,
    "mod_channel": None, "mod_msg_on": 0,
}


def _make_cog(settings=None):
    _LOG_CHANNEL[0] = FakeChannel(88)
    db = FakeDB(dict(_SETTINGS_ON) if settings is None else settings)
    cog = Messages(SimpleNamespace(db=db))
    return cog, db, _LOG_CHANNEL[0]


# ---------------------------------------------------------------- helpers
def test_content_cap_is_documented_1000():
    assert MESSAGE_LOG_CONTENT_CAP == 1000
    text, truncated = _cap_content("x" * 5000)
    assert len(text) <= 1000 and text.endswith("...")
    assert truncated is True
    text, truncated = _cap_content("short")
    assert text == "short" and truncated is False


def test_attachment_names_capped_and_stripped():
    msg = SimpleNamespace(attachments=[
        SimpleNamespace(filename=f"f{i}.png") for i in range(15)
    ])
    names = _attachment_names(msg)
    assert len(names) == 10 and names[0] == "f0.png"


def test_edit_diff_summary_marks_removed_and_added():
    summary = _edit_diff_summary("the quick brown fox", "the slow brown fox jumps")
    assert "- quick" in summary
    assert "+ slow jumps" in summary  # added words share one '+' line


def test_edit_diff_summary_empty_for_identical_words():
    assert _edit_diff_summary("same words here", "same  words   here") == ""


def test_rate_gate_suppresses_then_coalesces():
    cog, _db, _chan = _make_cog()
    results = [cog._log_rate_gate(42, 111, "msg_delete", now=1000.0) for _ in range(15)]
    allowed = [r for r in results if r[0]]
    assert len(allowed) == 10
    # Next window: first allowed send reports the coalesced suppressions.
    allowed_next, suppressed = cog._log_rate_gate(42, 111, "msg_delete", now=2000.0)
    assert allowed_next is True and suppressed == 5


def test_rate_gate_is_per_author_and_kind():
    cog, _db, _chan = _make_cog()
    for _ in range(10):
        cog._log_rate_gate(42, 111, "msg_delete", now=1000.0)
    assert cog._log_rate_gate(42, 111, "msg_delete", now=1000.0)[0] is False
    assert cog._log_rate_gate(42, 222, "msg_delete", now=1000.0)[0] is True
    assert cog._log_rate_gate(42, 111, "msg_edit", now=1000.0)[0] is True


# ---------------------------------------------------------------- handlers
def test_delete_logs_content_and_attachments():
    cog, db, log_channel = _make_cog()
    msg = _message(attachments=[SimpleNamespace(filename="evidence.png")])
    _run(cog.on_message_delete(msg))
    assert len(log_channel.sent) == 1
    fields = {f.name: f.value for f in log_channel.sent[0].fields}
    assert "hello world" in fields.values()
    assert any("evidence.png" in v for v in fields.values())
    details = db.db_events[0]["details"]
    assert details["attachments"] == ["evidence.png"]
    assert details["content_truncated"] is False


def test_delete_attachment_only_message_is_logged():
    cog, db, log_channel = _make_cog()
    msg = _message(content="", attachments=[SimpleNamespace(filename="a.jpg")])
    _run(cog.on_message_delete(msg))
    assert len(log_channel.sent) == 1
    assert db.db_events[0]["details"]["attachments"] == ["a.jpg"]


def test_delete_empty_message_without_attachments_skipped():
    cog, db, log_channel = _make_cog()
    _run(cog.on_message_delete(_message(content="")))
    assert log_channel.sent == [] and db.db_events == []


def test_delete_bot_author_never_logged():
    cog, db, log_channel = _make_cog()
    _run(cog.on_message_delete(_message(author=_author(bot=True))))
    assert log_channel.sent == [] and db.db_events == []


def test_delete_toggle_off_sends_no_discord_embed():
    settings = dict(_SETTINGS_ON, msg_delete_on=0)
    cog, _db, log_channel = _make_cog(settings)
    _run(cog.on_message_delete(_message()))
    assert log_channel.sent == []
    # DB gating lives in log_db_event (db_log_settings); the Discord
    # layer must stay silent while the toggle is off.


def test_delete_content_capped_in_embed_and_db():
    cog, db, log_channel = _make_cog()
    _run(cog.on_message_delete(_message(content="y" * 3000)))
    embed = log_channel.sent[0]
    field_values = [f.value for f in embed.fields]
    assert all(len(v) <= 1024 for v in field_values)
    details = db.db_events[0]["details"]
    assert len(details["content"]) <= MESSAGE_LOG_CONTENT_CAP
    assert details["content_truncated"] is True


def test_edit_logs_old_new_and_diff():
    cog, db, log_channel = _make_cog()
    before = _message(content="meet at noon")
    after = _message(content="meet at midnight")
    _run(cog.on_message_edit(before, after))
    assert len(log_channel.sent) == 1
    values = "\n".join(f.value for f in log_channel.sent[0].fields)
    assert "meet at noon" in values and "meet at midnight" in values
    assert "- noon" in values and "+ midnight" in values  # diff field
    details = db.db_events[0]["details"]
    assert details["old_content"] == "meet at noon"
    assert details["new_content"] == "meet at midnight"


def test_edit_bot_author_never_logged():
    cog, db, log_channel = _make_cog()
    _run(cog.on_message_edit(_message(author=_author(bot=True)),
                             _message(content="new", author=_author(bot=True))))
    assert log_channel.sent == [] and db.db_events == []


def test_delete_spam_rate_limited_after_ten():
    cog, _db, log_channel = _make_cog()
    for _ in range(12):
        _run(cog.on_message_delete(_message()))
    assert len(log_channel.sent) == 10


def test_bulk_delete_excludes_bot_authors():
    cog, _db, log_channel = _make_cog()
    guild = _message().guild
    msgs = [
        _message(content="real one", guild=guild),
        _message(content="bot spam", author=_author(uid=999, bot=True), guild=guild),
    ]
    _run(cog.on_bulk_message_delete(msgs))
    if log_channel.sent:
        embed = log_channel.sent[0]
        text = embed.description or ""
        assert "bot spam" not in text
        for f in embed.fields:
            assert "bot spam" not in f.value
