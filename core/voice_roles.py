"""Voice-linked roles (GAP G13): pure grant/removal decisions.

A member who joins a mapped static voice channel receives the mapped
role(s); leaving (or switching away) removes exactly the roles this
feature granted. Provenance is the pinned rule: a role the member
already held before joining was granted by someone else, so it is
never recorded and never removed here -- the same role handed out by
another system (level rewards, role menus, a moderator) stays intact.

This module stays Discord-free: decisions take plain ids/positions so
the rules can be pinned without a gateway. The listener in
``Events/voice.py`` resolves ids to objects and performs the calls.
"""
from __future__ import annotations

import inspect
import logging

log = logging.getLogger(__name__)


def grant_decision(role, *, guild_id, member_role_ids, bot_top_position) -> str:
    """Decide whether a mapped role should be granted on voice join.

    Returns one of: ``grant``, ``already_has``, ``hierarchy``,
    ``everyone``, ``managed`` or ``missing_role``. ``role`` may be
    None (the mapped role was deleted since the mapping was saved).
    The checks are ordered cheapest-first and never raise on partial
    fake objects: missing attributes degrade to the safe verdict.
    """
    if role is None:
        return "missing_role"
    role_id = getattr(role, "id", None)
    if role_id is None:
        return "missing_role"
    if str(role_id) == str(guild_id):
        return "everyone"
    if getattr(role, "managed", False):
        return "managed"
    if str(role_id) in {str(r) for r in (member_role_ids or ())}:
        return "already_has"
    position = getattr(role, "position", None)
    if (
        position is not None
        and bot_top_position is not None
        and int(position) >= int(bot_top_position)
    ):
        return "hierarchy"
    return "grant"


def removal_decision(role, *, member_role_ids, bot_top_position) -> str:
    """Decide whether a previously granted role should come off on leave.

    Returns ``remove``, ``not_present``, ``hierarchy``,
    ``everyone``, ``managed`` or ``missing_role``. Only roles still
    present on the member are removed; a role that vanished some
    other way is a clean no-op, never an error.
    """
    if role is None:
        return "missing_role"
    role_id = getattr(role, "id", None)
    if role_id is None:
        return "missing_role"
    if getattr(role, "is_default", False) or getattr(role, "name", None) == "@everyone":
        # The default role (@everyone) cannot be added or removed.
        # The name fallback covers fakes that do not expose is_default.
        return "everyone"
    if getattr(role, "managed", False):
        return "managed"
    if str(role_id) not in {str(r) for r in (member_role_ids or ())}:
        return "not_present"
    position = getattr(role, "position", None)
    if (
        position is not None
        and bot_top_position is not None
        and int(position) >= int(bot_top_position)
    ):
        return "hierarchy"
    return "remove"


def parse_mapping_rows(rows) -> list:
    """Normalise mapping rows (dict or tuple) to channel/role dicts."""
    mappings = []
    for row in rows or ():
        if isinstance(row, (str, bytes)):
            log.warning("voice roles: unparseable mapping row %r skipped", row)
            continue
        try:
            if isinstance(row, dict):
                channel_id, role_id = row["channel_id"], row["role_id"]
            else:
                try:
                    channel_id, role_id = row["channel_id"], row["role_id"]
                except (KeyError, IndexError, TypeError):
                    channel_id, role_id = row[0], row[1]
        except (KeyError, IndexError, TypeError):
            log.warning("voice roles: unparseable mapping row %r skipped", row)
            continue
        if channel_id is None or role_id is None:
            continue
        mappings.append(
            {"channel_id": str(channel_id), "role_id": str(role_id)}
        )
    return mappings


def _coroutine_accessor(db, name):
    """Return the bound accessor only when it is a real coroutine.

    ``inspect.getattr_static`` does not trigger ``__getattr__``, so a
    DB double answering every attribute with a generic no-op
    coroutine (the emulator FakeDB) is seen as accessor-less and the
    plain-SQL fallback below takes over (GAPFIX-1 root cause).
    """
    if db is None:
        return None
    try:
        inspect.getattr_static(db, name)
    except AttributeError:
        return None
    accessor = getattr(db, name, None)
    if accessor is not None and inspect.iscoroutinefunction(accessor):
        return accessor
    return None


async def fetch_channel_role_ids(db, guild_id, channel_id):
    """Return mapped role ids for a channel, or None when inert.

    None means "no real DB surface" (legacy fakes): the caller must
    stay inert instead of guessing. An empty list means the feature
    is live but nothing is mapped to this channel.
    """
    accessor = _coroutine_accessor(db, "get_voice_roles")
    if accessor is not None:
        rows = await accessor(guild_id, channel_id)
        return [m["role_id"] for m in parse_mapping_rows(rows)]
    fetchall = _coroutine_accessor(db, "fetchall")
    if fetchall is None:
        return None
    rows = await fetchall(
        "SELECT channel_id, role_id FROM voice_roles "
        "WHERE guild_id = ? AND channel_id = ?",
        str(guild_id), str(channel_id),
    )
    return [m["role_id"] for m in parse_mapping_rows(rows)]


async def fetch_guild_enabled(db, guild_id):
    """Return the guild toggle (default True), or None when inert."""
    accessor = _coroutine_accessor(db, "get_voice_role_settings")
    if accessor is not None:
        settings = await accessor(guild_id)
        if not settings:
            return True
        return bool(settings.get("enabled", True))
    fetchone = _coroutine_accessor(db, "fetchone")
    if fetchone is None:
        return None
    row = await fetchone(
        "SELECT enabled FROM voice_role_settings WHERE guild_id = ?",
        str(guild_id),
    )
    if row is None:
        return True
    try:
        enabled = row["enabled"]
    except (KeyError, IndexError, TypeError):
        enabled = row[0]
    return bool(int(enabled)) if enabled is not None else True
