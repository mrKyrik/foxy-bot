"""invites Forbidden cache protection test.

If guild.invites() raises Forbidden in on_member_join, the old cache must
not be emptied (previously the unconditional write with new_invites=[]
wiped the cache); the Forbidden branch of update_invites_cache must also
emit log.warning instead of a silent pass. The success path stays the same.
No real Discord/DB: fake guild/member/bot objects.
"""
import asyncio
import copy
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord

from Events.invites import InviteEvents

GUILD_ID = 999


def _forbidden():
    resp = SimpleNamespace(status=403, reason="Forbidden")
    return discord.Forbidden(resp, "Missing Access")


def _cog():
    # bot has no db -> on_member_join does not enter the DB log branch; the log channel is mocked
    cog = InviteEvents(SimpleNamespace())
    cog.get_log_channel = AsyncMock(return_value=None)
    return cog


def _member(guild):
    return SimpleNamespace(
        guild=guild,
        id=42,
        name="uye",
        mention="<@42>",
        display_avatar=SimpleNamespace(url="https://example.invalid/a.png"),
    )


def _invite(code, uses):
    return SimpleNamespace(code=code, uses=uses, inviter=None, guild=None)


def test_on_member_join_forbidden_preserves_cache_and_warns(caplog):
    cog = _cog()
    cog.invites = {GUILD_ID: {"abc": 3, "xyz": 1}}
    before = copy.deepcopy(cog.invites)
    guild = SimpleNamespace(id=GUILD_ID, invites=AsyncMock(side_effect=_forbidden()))

    with caplog.at_level(logging.WARNING, logger="Events.invites"):
        asyncio.run(cog.on_member_join(_member(guild)))

    assert cog.invites == before
    assert "could not fetch invites" in caplog.text


def test_update_invites_cache_forbidden_preserves_cache_and_warns(caplog):
    cog = _cog()
    cog.invites = {GUILD_ID: {"abc": 3}}
    before = copy.deepcopy(cog.invites)
    guild = SimpleNamespace(id=GUILD_ID, invites=AsyncMock(side_effect=_forbidden()))

    with caplog.at_level(logging.WARNING, logger="Events.invites"):
        asyncio.run(cog.update_invites_cache(guild))

    assert cog.invites == before
    assert "could not fetch invites" in caplog.text


def test_on_member_join_success_updates_cache():
    cog = _cog()
    cog.invites = {GUILD_ID: {"abc": 3}}
    guild = SimpleNamespace(
        id=GUILD_ID, invites=AsyncMock(return_value=[_invite("abc", 5)])
    )

    asyncio.run(cog.on_member_join(_member(guild)))

    assert cog.invites == {GUILD_ID: {"abc": 5}}


def test_update_invites_cache_success_updates_cache():
    cog = _cog()
    guild = SimpleNamespace(
        id=GUILD_ID,
        invites=AsyncMock(return_value=[_invite("abc", 2), _invite("xyz", 0)]),
    )

    asyncio.run(cog.update_invites_cache(guild))

    assert cog.invites == {GUILD_ID: {"abc": 2, "xyz": 0}}
