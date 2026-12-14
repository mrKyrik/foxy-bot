"""Pin tests for GAP-G21R: member nickname/avatar/role-summary + thread logs.

Covers: nick and avatar embeds (old/new; avatar as links only, no image),
the coalesced role-change summary (incl. same-count swaps), off-toggle
silence, the documented bot-self exceptions (timeout-only updates, bot
audit actor, the bot's own profile), the per-member Discord rate gate,
thread create/delete/archive/unarchive, and the _ensure toggle columns.
"""

import asyncio
import json
import os
from types import SimpleNamespace

import pytest

BOT_ID = 999
GUILD_ID = 42
MEMBER_ID = 222


def _run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


# --------------------------------------------------------------------- fakes
class FakeChannel:
    def __init__(self, cid=88):
        self.id = cid
        self.sent = []

    async def send(self, embed=None, **kwargs):
        self.sent.append(embed)
        return SimpleNamespace(id=1)


class FakeDB:
    def __init__(self, settings=None):
        self.settings = settings if settings is not None else {
            "mod_channel": "88", "mod_role_on": 1,
            "member_nick_on": 1, "member_avatar_on": 1, "thread_state_on": 1,
            "sunucu_channel": None, "mod_channel_on": 1,
        }
        self.db_events = []
        self.admin_events = []
        self.roles_added = []
        self.roles_removed = []

    async def fetchone(self, sql, *args):
        if "log_settings" in sql:
            return self.settings
        return None

    async def log_db_event(self, *args, **kwargs):
        # Normalize both call styles (kwargs in members.py, positional in
        # server.py) to the Database.log_db_event parameter names.
        params = ("guild_id", "event_type", "setting_key", "user_id", "details", "channel_id")
        for name, value in zip(params, args):
            kwargs.setdefault(name, value)
        self.db_events.append(kwargs)

    async def log_admin_event(self, *args, **kwargs):
        self.admin_events.append((args, kwargs))

    async def add_user_role(self, *args):
        self.roles_added.append(args)

    async def remove_user_role(self, *args):
        self.roles_removed.append(args)


def _role(rid, name=None):
    return SimpleNamespace(id=rid, name=name or f"role{rid}", mention=f"<@&{rid}>")


def _member(guild, mid=MEMBER_ID, nick=None, avatar="https://cdn.test/old.png", roles=(), name="User"):
    return SimpleNamespace(
        id=mid, guild=guild, name=name, nick=nick, mention=f"<@{mid}>",
        display_avatar=SimpleNamespace(url=avatar) if avatar is not None else None,
        roles=list(roles), bot=False,
    )


def _audit_gen(entries):
    async def _gen(**kwargs):
        for e in entries:
            yield e
    return _gen


def _guild(audit_entries=None, view_audit=False):
    guild = SimpleNamespace(
        id=GUILD_ID,
        me=SimpleNamespace(guild_permissions=SimpleNamespace(view_audit_log=view_audit)),
        audit_logs=_audit_gen(audit_entries or []),
    )
    chan = FakeChannel(88)
    guild.get_channel = lambda cid: chan
    return guild, chan


def _members_cog(db, guild):
    from Events.members import Members
    return Members(SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_ID)))


def _events_by_type(db):
    return {e.get("event_type"): e for e in db.db_events}


def _field_values(embed):
    return {f.name: f.value for f in embed.fields}


# ------------------------------------------------------------------- members
def test_nick_change_logged_with_old_and_new():
    guild, chan = _guild()
    db = FakeDB()
    cog = _members_cog(db, guild)
    before = _member(guild, nick="OldNick")
    after = _member(guild, nick="NewNick")
    _run(cog.on_member_update(before, after))
    assert len(chan.sent) == 1
    values = _field_values(chan.sent[0])
    assert "OldNick" in values.values() and "NewNick" in values.values()
    ev = _events_by_type(db)["member_nick"]
    assert ev["setting_key"] == "member_nick_on"
    assert ev["details"]["old_nick"] == "OldNick"
    assert ev["details"]["new_nick"] == "NewNick"


def test_nick_toggle_off_sends_no_embed():
    guild, chan = _guild()
    db = FakeDB(dict(FakeDB().settings, member_nick_on=0))
    cog = _members_cog(db, guild)
    _run(cog.on_member_update(_member(guild, nick="A"), _member(guild, nick="B")))
    assert chan.sent == []


def test_avatar_change_logged_as_links_without_image():
    guild, chan = _guild()
    db = FakeDB()
    cog = _members_cog(db, guild)
    before = _member(guild, avatar="https://cdn.test/old.png")
    after = _member(guild, avatar="https://cdn.test/new.png")
    _run(cog.on_member_update(before, after))
    assert len(chan.sent) == 1
    embed = chan.sent[0]
    assert not getattr(embed.image, "url", None) and not getattr(embed.thumbnail, "url", None)
    values = _field_values(embed)
    assert "https://cdn.test/old.png" in values.values()
    assert "https://cdn.test/new.png" in values.values()
    ev = _events_by_type(db)["member_avatar"]
    assert ev["details"]["old_avatar_url"] == "https://cdn.test/old.png"
    assert ev["details"]["new_avatar_url"] == "https://cdn.test/new.png"


def test_avatar_toggle_off_sends_no_embed():
    guild, chan = _guild()
    db = FakeDB(dict(FakeDB().settings, member_avatar_on=0))
    cog = _members_cog(db, guild)
    _run(cog.on_member_update(
        _member(guild, avatar="https://cdn.test/a.png"),
        _member(guild, avatar="https://cdn.test/b.png")))
    assert chan.sent == []


def test_role_swap_same_count_produces_one_summary():
    guild, chan = _guild()
    db = FakeDB()
    cog = _members_cog(db, guild)
    keep, gone, new = _role(1), _role(2), _role(3)
    before = _member(guild, roles=[keep, gone])
    after = _member(guild, roles=[keep, new])
    _run(cog.on_member_update(before, after))
    assert len(chan.sent) == 1
    values = "\n".join(_field_values(chan.sent[0]).values())
    assert "<@&3>" in values and "<@&2>" in values
    types = [e.get("event_type") for e in db.db_events]
    assert types == ["role_add", "role_remove"]
    assert len(db.roles_added) == 1 and len(db.roles_removed) == 1


def test_bulk_role_add_is_one_embed_but_full_db_trail():
    guild, chan = _guild()
    db = FakeDB()
    cog = _members_cog(db, guild)
    added = [_role(10 + i) for i in range(5)]
    _run(cog.on_member_update(_member(guild, roles=[]), _member(guild, roles=added)))
    assert len(chan.sent) == 1
    assert [e.get("event_type") for e in db.db_events] == ["role_add"] * 5


def test_bot_actor_role_change_suppresses_embed_only():
    entry = SimpleNamespace(
        target=SimpleNamespace(id=MEMBER_ID),
        user=SimpleNamespace(id=BOT_ID, mention=f"<@{BOT_ID}>"),
    )
    guild, chan = _guild(audit_entries=[entry], view_audit=True)
    db = FakeDB()
    cog = _members_cog(db, guild)
    _run(cog.on_member_update(_member(guild, roles=[]), _member(guild, roles=[_role(5)])))
    assert chan.sent == []
    assert [e.get("event_type") for e in db.db_events] == ["role_add"]


def test_no_change_and_timeout_only_updates_are_silent():
    guild, chan = _guild()
    db = FakeDB()
    cog = _members_cog(db, guild)
    before = _member(guild, nick="Same", roles=[_role(1)])
    after = _member(guild, nick="Same", roles=[_role(1)])
    after.communication_disabled_until = "2030-01-01"  # timeout-only update
    _run(cog.on_member_update(before, after))
    assert chan.sent == [] and db.db_events == []


def test_bot_own_nick_change_is_not_logged_to_discord():
    guild, chan = _guild()
    db = FakeDB()
    cog = _members_cog(db, guild)
    _run(cog.on_member_update(
        _member(guild, mid=BOT_ID, nick="BotOld"),
        _member(guild, mid=BOT_ID, nick="BotNew")))
    assert chan.sent == []


def test_nick_spam_is_rate_limited():
    guild, chan = _guild()
    db = FakeDB()
    cog = _members_cog(db, guild)
    for i in range(12):
        _run(cog.on_member_update(
            _member(guild, nick=f"nick{i}"), _member(guild, nick=f"nick{i + 1}")))
    assert len(chan.sent) == 10


def test_missing_toggle_columns_count_as_on():
    guild, chan = _guild()
    settings = {"mod_channel": "88", "mod_role_on": 1}  # pre-migration row
    db = FakeDB(settings)
    cog = _members_cog(db, guild)
    _run(cog.on_member_update(_member(guild, nick="A"), _member(guild, nick="B")))
    assert len(chan.sent) == 1


# ------------------------------------------------------------------- threads
def _thread(guild, archived=False, locked=False, tid=777):
    return SimpleNamespace(
        id=tid, guild=guild, name="support-thread", mention=f"<#{tid}>",
        parent=SimpleNamespace(id=77, name="general", mention="<#77>"),
        owner_id=111, archived=archived, locked=locked,
    )


def _server_cog(db):
    from Events.server import ServerEvents
    return ServerEvents(SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_ID)))


@pytest.mark.parametrize("kind,call", [
    ("create", lambda cog, g: cog.on_thread_create(_thread(g))),
    ("delete", lambda cog, g: cog.on_thread_delete(_thread(g))),
])
def test_thread_create_delete_logged(kind, call):
    guild, chan = _guild()
    db = FakeDB()
    cog = _server_cog(db)
    _run(call(cog, guild))
    assert len(chan.sent) == 1
    assert "<#777>" in (chan.sent[0].description or "") or \
        any("777" in v for v in _field_values(chan.sent[0]).values())
    ev = _events_by_type(db)[f"thread_{kind}"]
    assert ev["setting_key"] == "thread_state_on"
    assert ev["details"]["thread_name"] == "support-thread"


def test_thread_archive_and_unarchive_logged():
    guild, chan = _guild()
    db = FakeDB()
    cog = _server_cog(db)
    _run(cog.on_thread_update(_thread(guild, archived=False), _thread(guild, archived=True)))
    _run(cog.on_thread_update(_thread(guild, archived=True), _thread(guild, archived=False)))
    assert len(chan.sent) == 2
    types = {e.get("event_type") for e in db.db_events}
    assert types == {"thread_archived", "thread_unarchived"}


def test_thread_lock_only_flip_is_silent():
    guild, chan = _guild()
    db = FakeDB()
    cog = _server_cog(db)
    _run(cog.on_thread_update(
        _thread(guild, archived=True, locked=False),
        _thread(guild, archived=True, locked=True)))
    assert chan.sent == [] and db.db_events == []


def test_thread_toggle_off_sends_no_embed():
    guild, chan = _guild()
    db = FakeDB(dict(FakeDB().settings, thread_state_on=0))
    cog = _server_cog(db)
    _run(cog.on_thread_create(_thread(guild)))
    assert chan.sent == []


def test_thread_bot_actor_create_suppresses_embed_only():
    entry = SimpleNamespace(
        target=SimpleNamespace(id=777),
        user=SimpleNamespace(id=BOT_ID, mention=f"<@{BOT_ID}>"),
    )
    guild, chan = _guild(audit_entries=[entry], view_audit=True)
    db = FakeDB()
    cog = _server_cog(db)
    _run(cog.on_thread_create(_thread(guild)))
    assert chan.sent == []
    assert _events_by_type(db)["thread_create"]["details"]["thread_name"] == "support-thread"


# ---------------------------------------------------------------------- misc
def test_ensure_member_update_log_columns_attempts_all_tables():
    from core.database import MEMBER_UPDATE_LOG_TOGGLE_COLUMNS, Database

    calls = []

    async def fake_execute(sql, *args):
        calls.append(sql)
        if len(calls) == 1:
            raise RuntimeError("ORA-00955: name is already used")
        return None

    db = object.__new__(Database)
    db.execute = fake_execute
    _run(db._ensure_member_update_log_columns())  # must not raise
    alters = [c for c in calls if c.startswith("ALTER TABLE")]
    assert len(alters) == 6  # 2 tables x 3 toggle columns
    for col in MEMBER_UPDATE_LOG_TOGGLE_COLUMNS:
        assert sum(col in c for c in alters) == 2


def test_new_locale_keys_present_in_all_four_languages():
    root = os.path.join(os.path.dirname(__file__), "..", "locales")
    for lang in ("en", "tr", "de", "fr"):
        with open(os.path.join(root, f"{lang}.json"), encoding="utf-8") as fh:
            data = json.load(fh)
        members = data["events"]["members"]
        for key in ("avatar_changed_title", "nick_changed_title", "roles_summary_title",
                    "role_added_db_text", "rate_suppressed_note"):
            assert key in members, (lang, key)
        for key in ("thread_created_title", "thread_deleted_title",
                    "thread_archived_title", "thread_unarchived_title"):
            assert key in data["events"]["server"], (lang, key)
        for key in ("label_member_nick", "label_member_avatar", "label_thread_state",
                    "row_member_nick", "row_member_avatar", "row_thread_state"):
            assert key in data["logsys"], (lang, key)
        for key in ("toggle_member_nick_on", "toggle_member_avatar_on", "toggle_thread_state_on"):
            assert key in data["setup"]["log"], (lang, key)
