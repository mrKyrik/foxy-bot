"""Shared invite achievement logic (leaderboard rewards).

Used by ``Events/invites.py`` (grant on a counted join) and
``Commands/invites.py`` (retroactive sweep when an admin defines a new
threshold). Invite reward roles live in the ``invite_rewards`` table and
are permanent: once earned they are never revoked, and they never touch
the leveling ``level_rewards`` table.
"""
from __future__ import annotations

import logging

import discord

log = logging.getLogger(__name__)


async def grant_earned_rewards(guild, member, db) -> list:
    """Grant every invite achievement role ``member`` has earned.

    Reads the member's counted-invite total and the guild's thresholds
    from ``db`` and adds each role whose threshold is met and which the
    member does not already hold. Returns the list of granted role
    objects (empty when nothing was earned or already held). Failures on
    a single role (missing role, hierarchy, Forbidden) are logged and
    skipped; they never raise.
    """
    if guild is None or member is None or db is None:
        return []
    try:
        count = await db.get_invite_count(guild.id, member.id)
        rewards = await db.get_invite_rewards(guild.id)
    except Exception:
        log.exception(
            "invite rewards: could not read counts (guild=%s, member=%s)",
            getattr(guild, "id", None), getattr(member, "id", None),
        )
        return []

    held_ids = {getattr(role, "id", None) for role in (getattr(member, "roles", None) or [])}
    granted = []
    for threshold, role_id in rewards or []:
        if count < int(threshold):
            continue
        try:
            role_id_int = int(role_id)
        except (TypeError, ValueError):
            continue
        if role_id_int in held_ids:
            continue
        role = guild.get_role(role_id_int) if hasattr(guild, "get_role") else None
        if role is None:
            log.warning(
                "invite reward role not found (guild=%s, role=%s)",
                guild.id, role_id_int,
            )
            continue
        try:
            await member.add_roles(role, reason=f"Invite achievement: {count} invites")
        except (discord.Forbidden, discord.HTTPException) as exc:
            log.warning(
                "invite reward grant failed (guild=%s, member=%s, role=%s): %s",
                guild.id, member.id, role_id_int, exc,
            )
            continue
        except Exception:
            log.exception(
                "invite reward grant failed (guild=%s, member=%s, role=%s)",
                guild.id, member.id, role_id_int,
            )
            continue
        granted.append(role)
        held_ids.add(role_id_int)
        log.info(
            "invite reward granted (guild=%s, member=%s, role=%s, invites=%s)",
            guild.id, member.id, role_id_int, count,
        )
    return granted
