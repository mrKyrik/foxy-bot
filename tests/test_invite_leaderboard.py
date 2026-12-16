"""Invite leaderboard + achievement rewards (G12) tests.

Covers: counted-join recording rules (first join only, leave/rejoin and
self-invites never count), threshold role granting (grant / already-held /
below-threshold / Forbidden), leaderboard ordering from the DB layer, the
event listener wiring, and the ``reward_add`` retroactive sweep.
No real Discord/DB: fake guild/member/db objects plus direct unit tests
of the ``Database`` accessor logic with stubbed fetch/execute.
"""
import asyncio
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock

os.environ.setdefault("TOKEN", "dummy-token-for-test")
os.environ.setdefault("OWNER_ID", "123456789")
os.environ.setdefault("JWT_SECRET", "kumiho-test-jwt-secret")

import discord

from Commands.invites import Invites
from core.database import Database
from core.invites import grant_earned_rewards
from Events.invites import InviteEvents

GUILD_ID = 555


class FakeInviteDB:
    """In-memory stand-in implementing the invite accessor semantics."""

    def __init__(self):
        self.joins = {}  # (guild_id, user_id) -> inviter_id
        self.rewards = {}  # guild_id -> [(threshold, role_id)]

    async def record_invite_join(self, guild_id, user_id, inviter_id, invite_code=None):
        if not inviter_id or str(inviter_id) == str(user_id):
            return False
        key = (str(guild_id), str(user_id))
        if key in self.joins:
            return False
        self.joins[key] = str(inviter_id)
        return True

    async def get_invite_count(self, guild_id, inviter_id):
        return sum(
            1 for (gid, _), inv in self.joins.items()
            if gid == str(guild_id) and inv == str(inviter_id)
        )

    async def get_invite_leaderboard(self, guild_id, limit=10):
        counts = {}
        for (gid, _), inv in self.joins.items():
            if gid == str(guild_id):
                counts[inv] = counts.get(inv, 0) + 1
        ordered = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
        return ordered[:limit]

    async def set_invite_reward(self, guild_id, min_invites, role_id):
        rows = [(t, r) for t, r in self.rewards.get(str(guild_id), []) if t != int(min_invites)]
        rows.append((int(min_invites), str(role_id)))
        self.rewards[str(guild_id)] = sorted(rows)

    async def remove_invite_reward(self, guild_id, min_invites):
        self.rewards[str(guild_id)] = [
            (t, r) for t, r in self.rewards.get(str(guild_id), []) if t != int(min_invites)
        ]

    async def get_invite_rewards(self, guild_id):
        return list(self.rewards.get(str(guild_id), []))

    async def log_db_event(self, *args, **kwargs):
        return None


def _member(user_id, guild=None, roles=(), bot=False):
    return SimpleNamespace(
        id=user_id,
        guild=guild,
        bot=bot,
        roles=list(roles),
        display_name=f"user{user_id}",
        mention=f"<@{user_id}>",
        name=f"user{user_id}",
        display_avatar=SimpleNamespace(url="https://example.invalid/a.png"),
        add_roles=AsyncMock(),
    )


def _role(role_id):
    return SimpleNamespace(id=role_id, mention=f"<@&{role_id}>", position=1)


def _guild(members=(), roles=()):
    guild = SimpleNamespace(
        id=GUILD_ID,
        get_member=lambda uid: next((m for m in members if m.id == uid), None),
        get_role=lambda rid: next((r for r in roles if r.id == rid), None),
        me=SimpleNamespace(top_role=SimpleNamespace(position=10)),
    )
    return guild


# --- Database accessor logic (stubbed fetch/execute) -----------------------

def test_record_invite_join_rejects_self_invite_without_write():
    db = Database.__new__(Database)
    db.execute = AsyncMock()
    db.fetchone = AsyncMock()
    assert asyncio.run(db.record_invite_join(GUILD_ID, 42, 42)) is False
    db.execute.assert_not_called()
    db.fetchone.assert_not_called()


def test_record_invite_join_rejects_rejoin_without_write():
    db = Database.__new__(Database)
    db.execute = AsyncMock()
    db.fetchone = AsyncMock(return_value={"user_id": "42"})  # already counted
    assert asyncio.run(db.record_invite_join(GUILD_ID, 42, 7, "abc")) is False
    db.execute.assert_not_called()


def test_record_invite_join_inserts_first_join():
    db = Database.__new__(Database)
    db.execute = AsyncMock()
    db.fetchone = AsyncMock(return_value=None)
    assert asyncio.run(db.record_invite_join(GUILD_ID, 42, 7, "abc")) is True
    db.execute.assert_called_once()


def test_get_invite_count_tolerates_none_row():
    db = Database.__new__(Database)
    db.fetchone = AsyncMock(return_value=None)
    assert asyncio.run(db.get_invite_count(GUILD_ID, 7)) == 0


def test_get_invite_leaderboard_parses_rows_and_clamps_limit():
    db = Database.__new__(Database)
    db.fetchall = AsyncMock(return_value=[
        {"inviter_id": "7", "invite_count": 3},
        {"inviter_id": "9", "invite_count": 1},
    ])
    entries = asyncio.run(db.get_invite_leaderboard(GUILD_ID, limit=5000))
    assert entries == [("7", 3), ("9", 1)]
    assert "LIMIT 100" in db.fetchall.call_args.args[0]


# --- grant_earned_rewards ---------------------------------------------------

def test_grant_below_threshold_grants_nothing():
    db = FakeInviteDB()
    asyncio.run(db.record_invite_join(GUILD_ID, 100, 7))
    asyncio.run(db.set_invite_reward(GUILD_ID, 2, 900))
    role = _role(900)
    member = _member(7, roles=[])
    guild = _guild(members=[member], roles=[role])
    granted = asyncio.run(grant_earned_rewards(guild, member, db))
    assert granted == []
    member.add_roles.assert_not_called()


def test_grant_at_threshold_grants_role():
    db = FakeInviteDB()
    asyncio.run(db.record_invite_join(GUILD_ID, 100, 7))
    asyncio.run(db.record_invite_join(GUILD_ID, 101, 7))
    asyncio.run(db.set_invite_reward(GUILD_ID, 2, 900))
    role = _role(900)
    member = _member(7, roles=[])
    guild = _guild(members=[member], roles=[role])
    granted = asyncio.run(grant_earned_rewards(guild, member, db))
    assert granted == [role]
    member.add_roles.assert_awaited_once()


def test_grant_skips_role_already_held():
    db = FakeInviteDB()
    asyncio.run(db.record_invite_join(GUILD_ID, 100, 7))
    asyncio.run(db.set_invite_reward(GUILD_ID, 1, 900))
    role = _role(900)
    member = _member(7, roles=[role])
    guild = _guild(members=[member], roles=[role])
    assert asyncio.run(grant_earned_rewards(guild, member, db)) == []
    member.add_roles.assert_not_called()


def test_grant_forbidden_is_skipped_not_raised():
    db = FakeInviteDB()
    asyncio.run(db.record_invite_join(GUILD_ID, 100, 7))
    asyncio.run(db.set_invite_reward(GUILD_ID, 1, 900))
    role = _role(900)
    member = _member(7, roles=[])
    resp = SimpleNamespace(status=403, reason="Forbidden")
    member.add_roles = AsyncMock(side_effect=discord.Forbidden(resp, "Missing Access"))
    guild = _guild(members=[member], roles=[role])
    assert asyncio.run(grant_earned_rewards(guild, member, db)) == []


# --- Event listener wiring ---------------------------------------------------

def _event_cog(db, guild, members):
    cog = InviteEvents(SimpleNamespace(db=db))
    cog.get_log_channel = AsyncMock(return_value=None)
    guild.get_member = lambda uid: next((m for m in members if m.id == uid), None)
    guild.invites = AsyncMock(return_value=[])
    return cog


def _joining_member(guild, user_id=42, bot=False):
    return _member(user_id, guild=guild, bot=bot)


def test_on_member_join_counts_and_grants_at_threshold():
    db = FakeInviteDB()
    asyncio.run(db.set_invite_reward(GUILD_ID, 1, 900))
    role = _role(900)
    inviter = _member(7, roles=[])
    guild = _guild(members=[inviter], roles=[role])
    cog = _event_cog(db, guild, [inviter])
    cog.invites = {GUILD_ID: {"abc": 0}}
    invite = SimpleNamespace(code="abc", uses=1, inviter=inviter, guild=guild)
    guild.invites = AsyncMock(return_value=[invite])
    member = _joining_member(guild)
    asyncio.run(cog.on_member_join(member))
    assert asyncio.run(db.get_invite_count(GUILD_ID, 7)) == 1
    inviter.add_roles.assert_awaited_once()


def test_on_member_join_logs_structured_inviter_snapshot():
    # Web log views resolve "@<ad>" from details.inviter_id/inviter_name
    # (snapshot survives the inviter leaving); the Discord embed text
    # keeps its mention form unchanged.
    captured = {}

    class CapturingDB(FakeInviteDB):
        async def log_db_event(self, *args, **kwargs):
            captured.update(kwargs)
            captured["_args"] = args

    db = CapturingDB()
    inviter = _member(7, roles=[])
    guild = _guild(members=[inviter], roles=[])
    cog = _event_cog(db, guild, [inviter])
    cog.invites = {GUILD_ID: {"abc": 0}}
    invite = SimpleNamespace(code="abc", uses=1, inviter=inviter, guild=guild)
    guild.invites = AsyncMock(return_value=[invite])
    asyncio.run(cog.on_member_join(_joining_member(guild)))
    details = captured["details"]
    assert details["inviter_id"] == "7"
    assert details["inviter_name"] == "user7"
    assert "<@7>" in details["text"]


def test_on_member_join_rejoin_does_not_recount():
    db = FakeInviteDB()
    asyncio.run(db.record_invite_join(GUILD_ID, 42, 7))  # first join already counted
    inviter = _member(7, roles=[])
    guild = _guild(members=[inviter], roles=[])
    cog = _event_cog(db, guild, [inviter])
    cog.invites = {GUILD_ID: {"abc": 0}}
    invite = SimpleNamespace(code="abc", uses=1, inviter=inviter, guild=guild)
    guild.invites = AsyncMock(return_value=[invite])
    asyncio.run(cog.on_member_join(_joining_member(guild)))
    assert asyncio.run(db.get_invite_count(GUILD_ID, 7)) == 1


def test_on_member_join_bot_invitee_never_counts():
    db = FakeInviteDB()
    inviter = _member(7, roles=[])
    guild = _guild(members=[inviter], roles=[])
    cog = _event_cog(db, guild, [inviter])
    cog.invites = {GUILD_ID: {"abc": 0}}
    invite = SimpleNamespace(code="abc", uses=1, inviter=inviter, guild=guild)
    guild.invites = AsyncMock(return_value=[invite])
    asyncio.run(cog.on_member_join(_joining_member(guild, bot=True)))
    assert asyncio.run(db.get_invite_count(GUILD_ID, 7)) == 0


# --- Commands cog ------------------------------------------------------------

def _ctx(guild, author, db):
    return SimpleNamespace(
        guild=guild,
        author=author,
        interaction=None,
        defer=AsyncMock(),
        send=AsyncMock(),
        db=db,
    )


def test_reward_add_sweeps_existing_qualifying_members():
    db = FakeInviteDB()
    asyncio.run(db.record_invite_join(GUILD_ID, 100, 7))
    asyncio.run(db.record_invite_join(GUILD_ID, 101, 8))
    role = _role(900)
    veteran = _member(7, roles=[])
    newcomer = _member(8, roles=[])
    guild = _guild(members=[veteran, newcomer], roles=[role])
    cog = Invites(SimpleNamespace(db=db))
    ctx = _ctx(guild, _member(1), db)
    asyncio.run(cog.invite_reward_add.callback(cog, ctx, 1, role))
    assert asyncio.run(db.get_invite_rewards(GUILD_ID)) == [(1, "900")]
    veteran.add_roles.assert_awaited_once()
    newcomer.add_roles.assert_awaited_once()
    embed = ctx.send.call_args.kwargs["embed"]
    assert "2" in embed.description  # granted count reported


def test_leaderboard_command_lists_counts_desc():
    db = FakeInviteDB()
    asyncio.run(db.record_invite_join(GUILD_ID, 100, 7))
    asyncio.run(db.record_invite_join(GUILD_ID, 101, 7))
    asyncio.run(db.record_invite_join(GUILD_ID, 102, 8))
    top = _member(7)
    guild = _guild(members=[top], roles=[])
    cog = Invites(SimpleNamespace(db=db))
    ctx = _ctx(guild, _member(1), db)
    asyncio.run(cog.invite_leaderboard.callback(cog, ctx))
    embed = ctx.send.call_args.kwargs["embed"]
    assert embed.description.index("user7") < embed.description.index("8")


def test_count_command_shows_next_threshold():
    db = FakeInviteDB()
    asyncio.run(db.record_invite_join(GUILD_ID, 100, 7))
    asyncio.run(db.set_invite_reward(GUILD_ID, 3, 900))
    role = _role(900)
    me = _member(7)
    guild = _guild(members=[me], roles=[role])
    cog = Invites(SimpleNamespace(db=db))
    ctx = _ctx(guild, me, db)
    asyncio.run(cog.invite_count.callback(cog, ctx, None))
    embed = ctx.send.call_args.kwargs["embed"]
    assert "user7" in embed.description
    assert "<@&900>" in embed.description
