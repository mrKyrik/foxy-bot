"""core/server_snapshot.py
--------------------------
Guild structure snapshot + additive restore (GAP-G7R, GAP-REPORT G7).

The anti-nuke panic lock (``core/anti_nuke.py``) can freeze a guild
while a rogue administrator destroys it, but until now nothing could
undo the damage. This module owns the recovery half:

* ``capture_snapshot`` reads a duck-typed guild (categories, channels,
  roles: name, position, permission summary, channel type) into a
  plain JSON-serializable dict. Exactly one snapshot per guild is
  kept (the newest overwrites the old) — a single recovery image is
  deliberate: it bounds storage and avoids keeping stale structures
  an attacker could aim the restore at.
* ``plan_restore`` is the pure decision layer: given the stored
  snapshot and the guild's current structure, it lists the roles,
  categories and channels that are missing. Matching is by id first,
  then by (type, parent name, name, position), so a second restore
  does not duplicate what the first one already recreated under a
  fresh Discord id.
* ``apply_restore`` executes a plan against a duck-typed guild. It
  only ever *creates* — restore is additive and never deletes or
  edits anything that still exists. Roles at or above the bot's own
  top role are never created (Discord hierarchy safety); they are
  reported as skipped instead. Per-item failures are collected and
  never abort the rest of the restore.

Documented size limits (the "large server" contract): a snapshot
keeps at most ``MAX_SNAPSHOT_CHANNELS`` channels, ``MAX_SNAPSHOT_ROLES``
roles and ``MAX_SNAPSHOT_CATEGORIES`` categories (the platform caps
are 500 channels / 250 roles per guild, so the limits only bite on
truncated reads). Anything beyond the caps is dropped lowest-priority
first (highest position number last) and reported in the snapshot's
``truncated`` counts and in the restore log. Channel topics are
stored capped at ``MAX_TOPIC_CHARS`` characters.

This module duck-types discord objects and never imports discord at
module level (mirroring ``core/anti_nuke.py``), so unit tests can
drive it with plain fakes.
"""

from __future__ import annotations

import json
import logging
import time

log = logging.getLogger(__name__)

SNAPSHOT_VERSION = 1

# Documented snapshot caps (see module docstring).
MAX_SNAPSHOT_CHANNELS = 500
MAX_SNAPSHOT_ROLES = 250
MAX_SNAPSHOT_CATEGORIES = 50
MAX_TOPIC_CHARS = 1024

# Channel types restore knows how to recreate, mapped to the
# ``guild.create_*_channel`` method name. Unknown types fall back to
# a text channel of the same name (structure > fidelity in a crisis).
CHANNEL_TYPE_METHODS = {
    "text": "create_text_channel",
    "voice": "create_voice_channel",
    "forum": "create_forum_channel",
    "stage_voice": "create_stage_channel",
    "stage": "create_stage_channel",
}


def now_epoch() -> float:
    """Current time as epoch seconds (isolated for tests)."""
    return time.time()


def _as_int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _type_name(channel) -> str:
    """Normalise a channel's ``type`` attribute to a plain string."""
    raw = getattr(channel, "type", None)
    name = getattr(raw, "name", None) or str(raw or "text")
    return name.lower()


def _permissions_value(obj) -> int:
    """Return the integer bitfield of a discord Permissions-like object."""
    permissions = getattr(obj, "permissions", None)
    if permissions is None:
        return 0
    return _as_int(getattr(permissions, "value", permissions), 0)


def _colour_value(role) -> int:
    colour = getattr(role, "colour", None) or getattr(role, "color", None)
    return _as_int(getattr(colour, "value", colour), 0)


def _serialize_overwrites(channel, role_ids: set) -> list:
    """Serialize ``channel.overwrites`` (target -> PermissionOverwrite)."""
    rows = []
    overwrites = getattr(channel, "overwrites", None) or {}
    try:
        items = overwrites.items()
    except AttributeError:
        return rows
    for target, overwrite in items:
        target_id = getattr(target, "id", None)
        if target_id is None:
            continue
        rows.append({
            "target_id": str(target_id),
            "target_type": "role" if int(_as_int(target_id, -1)) in role_ids else "member",
            "allow": _as_int(getattr(overwrite, "allow", 0), 0)
            if not hasattr(getattr(overwrite, "allow", None), "value")
            else _as_int(getattr(overwrite.allow, "value", 0), 0),
            "deny": _as_int(getattr(overwrite, "deny", 0), 0)
            if not hasattr(getattr(overwrite, "deny", None), "value")
            else _as_int(getattr(overwrite.deny, "value", 0), 0),
        })
    return rows


def capture_snapshot(guild, *, taken_by: str = "", taken_at: float | None = None) -> dict:
    """Capture one guild's structure into a JSON-serializable dict.

    Duck-typed: needs ``guild.id``, ``guild.roles``, ``guild.categories``
    and ``guild.channels`` (category entries inside ``channels`` are
    skipped — categories come from ``guild.categories``). The default
    ``@everyone`` role is excluded (it cannot be recreated). Managed
    (integration/bot) roles are recorded with ``managed=True`` so the
    planner can skip them. Ordering is by position; documented caps
    truncate from the tail and are reported in ``truncated``.
    """
    roles = []
    role_ids = set()
    for role in getattr(guild, "roles", None) or []:
        if getattr(role, "is_default", False):
            continue
        role_id = _as_int(getattr(role, "id", 0), 0)
        if not role_id:
            continue
        role_ids.add(role_id)
        roles.append({
            "id": str(role_id),
            "name": str(getattr(role, "name", "") or ""),
            "position": _as_int(getattr(role, "position", 0), 0),
            "color": _colour_value(role),
            "permissions": _permissions_value(role),
            "hoist": bool(getattr(role, "hoist", False)),
            "mentionable": bool(getattr(role, "mentionable", False)),
            "managed": bool(getattr(role, "managed", False)),
        })
    roles.sort(key=lambda r: r["position"])
    truncated_roles = max(0, len(roles) - MAX_SNAPSHOT_ROLES)
    roles = roles[:MAX_SNAPSHOT_ROLES]

    categories = []
    category_name_by_id = {}
    category_sources = list(getattr(guild, "categories", None) or [])
    if not category_sources:
        # Duck-typed guilds may only expose ``channels`` (with the
        # category entries inside); derive categories from those.
        category_sources = [
            c for c in (getattr(guild, "channels", None) or [])
            if _type_name(c) == "category"
        ]
    for category in category_sources:
        cid = _as_int(getattr(category, "id", 0), 0)
        if not cid:
            continue
        name = str(getattr(category, "name", "") or "")
        category_name_by_id[cid] = name
        categories.append({
            "id": str(cid),
            "name": name,
            "position": _as_int(getattr(category, "position", 0), 0),
            "overwrites": _serialize_overwrites(category, role_ids),
        })
    categories.sort(key=lambda c: c["position"])
    truncated_categories = max(0, len(categories) - MAX_SNAPSHOT_CATEGORIES)
    categories = categories[:MAX_SNAPSHOT_CATEGORIES]

    channels = []
    seen_ids = set()
    for channel in getattr(guild, "channels", None) or []:
        cid = _as_int(getattr(channel, "id", 0), 0)
        if not cid or cid in seen_ids:
            continue
        type_name = _type_name(channel)
        if type_name == "category":
            continue
        seen_ids.add(cid)
        parent = getattr(channel, "category", None)
        parent_id = _as_int(getattr(parent, "id", 0), 0) if parent is not None else 0
        topic = getattr(channel, "topic", None)
        channels.append({
            "id": str(cid),
            "name": str(getattr(channel, "name", "") or ""),
            "type": type_name,
            "position": _as_int(getattr(channel, "position", 0), 0),
            "category_id": str(parent_id) if parent_id else None,
            "category_name": category_name_by_id.get(parent_id)
            or (str(getattr(parent, "name", "") or "") if parent is not None else ""),
            "topic": (str(topic)[:MAX_TOPIC_CHARS] if topic else None),
            "overwrites": _serialize_overwrites(channel, role_ids),
        })
    channels.sort(key=lambda c: (c["category_name"], c["position"]))
    truncated_channels = max(0, len(channels) - MAX_SNAPSHOT_CHANNELS)
    channels = channels[:MAX_SNAPSHOT_CHANNELS]

    return {
        "version": SNAPSHOT_VERSION,
        "guild_id": str(getattr(guild, "id", "") or ""),
        "taken_at": float(now_epoch() if taken_at is None else taken_at),
        "taken_by": str(taken_by or ""),
        "counts": {
            "roles": len(roles),
            "categories": len(categories),
            "channels": len(channels),
        },
        "truncated": {
            "roles": truncated_roles,
            "categories": truncated_categories,
            "channels": truncated_channels,
        },
        "roles": roles,
        "categories": categories,
        "channels": channels,
    }


def snapshot_to_json(snapshot: dict) -> str:
    """Serialize a snapshot dict for storage (compact, sorted keys)."""
    return json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def snapshot_from_json(raw) -> dict | None:
    """Parse a stored snapshot; None for empty/corrupt/non-dict payloads."""
    if not raw:
        return None
    if isinstance(raw, dict):
        parsed = raw
    else:
        try:
            parsed = json.loads(str(raw))
        except (TypeError, ValueError):
            log.warning("server snapshot: stored payload is not valid JSON; ignoring")
            return None
    if not isinstance(parsed, dict) or int(parsed.get("version", 0) or 0) != SNAPSHOT_VERSION:
        return None
    for key in ("roles", "categories", "channels"):
        if not isinstance(parsed.get(key), list):
            parsed[key] = []
    return parsed


def bot_top_position(guild) -> int:
    """Position of the bot's top role; 0 (create nothing) when unknown.

    Failing closed on an unknown hierarchy is deliberate: a restore
    that cannot prove a role sits below the bot must not create it.
    """
    me = getattr(guild, "me", None)
    top = getattr(me, "top_role", None) if me is not None else None
    return _as_int(getattr(top, "position", 0), 0)


def _channel_key(entry: dict) -> tuple:
    return (
        str(entry.get("type", "text")),
        str(entry.get("category_name", "") or ""),
        str(entry.get("name", "") or ""),
        _as_int(entry.get("position", 0), 0),
    )


def plan_restore(snapshot: dict, current: dict, bot_top: int) -> dict:
    """Pure restore plan: what is missing, what must be skipped.

    ``current`` is a snapshot-shaped dict of the guild's live
    structure (see ``capture_snapshot``). A role/channel/category is
    present when its id matches, or when a same-name entry matches
    (roles/categories by name; channels by type+parent-name+name+
    position) — the fallback that keeps a re-restore idempotent
    after Discord assigned fresh ids to recreated entries.

    Returns ``{"roles": [...], "categories": [...], "channels": [...],
    "skipped_roles": [{"name", "position", "reason"}], "unchanged": n}``
    where roles are sorted low-to-high (Hierarchy-safe creation order)
    and skipped managed/above-bot roles are listed, never created.
    """
    current_role_ids = {str(r.get("id")) for r in current.get("roles", [])}
    current_role_names = {str(r.get("name", "")).lower() for r in current.get("roles", [])}
    current_cat_ids = {str(c.get("id")) for c in current.get("categories", [])}
    current_cat_names = {str(c.get("name", "")).lower() for c in current.get("categories", [])}
    current_channel_ids = {str(c.get("id")) for c in current.get("channels", [])}
    current_channel_keys = {_channel_key(c) for c in current.get("channels", [])}

    roles_to_create = []
    skipped_roles = []
    unchanged = 0
    for role in sorted(snapshot.get("roles", []), key=lambda r: _as_int(r.get("position", 0), 0)):
        if str(role.get("id")) in current_role_ids or str(role.get("name", "")).lower() in current_role_names:
            unchanged += 1
            continue
        if role.get("managed"):
            skipped_roles.append({
                "name": str(role.get("name", "")), "position": _as_int(role.get("position", 0), 0),
                "reason": "managed",
            })
            continue
        if _as_int(role.get("position", 0), 0) >= int(bot_top):
            skipped_roles.append({
                "name": str(role.get("name", "")), "position": _as_int(role.get("position", 0), 0),
                "reason": "above_bot",
            })
            continue
        roles_to_create.append(role)

    categories_to_create = []
    for category in sorted(snapshot.get("categories", []), key=lambda c: _as_int(c.get("position", 0), 0)):
        if str(category.get("id")) in current_cat_ids or str(category.get("name", "")).lower() in current_cat_names:
            unchanged += 1
            continue
        categories_to_create.append(category)

    channels_to_create = []
    for channel in snapshot.get("channels", []):
        if str(channel.get("id")) in current_channel_ids or _channel_key(channel) in current_channel_keys:
            unchanged += 1
            continue
        channels_to_create.append(channel)

    return {
        "roles": roles_to_create,
        "categories": categories_to_create,
        "channels": channels_to_create,
        "skipped_roles": skipped_roles,
        "unchanged": unchanged,
    }


def _discord_permissions(value: int):
    """Build a discord.Permissions from an int when discord is importable."""
    try:
        import discord as _discord

        return _discord.Permissions(_as_int(value, 0))
    except Exception:
        return _as_int(value, 0)


def _discord_colour(value: int):
    try:
        import discord as _discord

        return _discord.Colour(_as_int(value, 0))
    except Exception:
        return _as_int(value, 0)


def _build_overwrites(entries, role_map: dict) -> dict:
    """Build a ``{role: PermissionOverwrite}`` dict for channel creation.

    Member-targeted overwrites and overwrites for roles the restore
    did not (re)create are dropped silently — a partially-restored
    channel is strictly better than no channel at all.
    """
    built = {}
    try:
        import discord as _discord
    except Exception:
        return built
    for entry in entries or []:
        if entry.get("target_type") != "role":
            continue
        role = role_map.get(str(entry.get("target_id", "")))
        if role is None:
            continue
        allow = _discord.Permissions(_as_int(entry.get("allow", 0), 0))
        deny = _discord.Permissions(_as_int(entry.get("deny", 0), 0))
        built[role] = _discord.PermissionOverwrite.from_pair(allow, deny)
    return built


async def apply_restore(guild, plan: dict) -> dict:
    """Create every missing entry in ``plan``; never deletes or edits.

    Returns ``{"roles_created", "categories_created", "channels_created",
    "errors": [str]}``. Each creation is isolated: one failure is
    collected into ``errors`` and the restore continues with the rest.
    """
    result = {
        "roles_created": 0,
        "categories_created": 0,
        "channels_created": 0,
        "errors": [],
    }
    role_map = {}
    # Pre-map roles that already exist (by snapshot id) so channel
    # overwrites can reference them; created roles are added below.
    existing_roles = {}
    for role in getattr(guild, "roles", None) or []:
        existing_roles[str(getattr(role, "id", ""))] = role

    create_role = getattr(guild, "create_role", None)
    for entry in plan.get("roles", []):
        if create_role is None:
            result["errors"].append(f"role {entry.get('name')}: guild has no create_role")
            continue
        try:
            created = await create_role(
                name=str(entry.get("name", "") or "role"),
                permissions=_discord_permissions(entry.get("permissions", 0)),
                colour=_discord_colour(entry.get("color", 0)),
                hoist=bool(entry.get("hoist", False)),
                mentionable=bool(entry.get("mentionable", False)),
                reason="Kumiho server restore (GAP-G7R)",
            )
        except Exception as exc:  # per-item isolation: keep restoring the rest
            result["errors"].append(f"role {entry.get('name')}: {exc}")
            log.warning("restore: role creation failed name=%s guild=%s", entry.get("name"), getattr(guild, "id", "?"), exc_info=True)
            continue
        role_map[str(entry.get("id", ""))] = created
        result["roles_created"] += 1
    for old_id, role in existing_roles.items():
        role_map.setdefault(old_id, role)

    category_map = {}
    existing_categories = {}
    categories_now = getattr(guild, "categories", None)
    if categories_now is None:
        categories_now = [
            c for c in (getattr(guild, "channels", None) or [])
            if _type_name(c) == "category"
        ]
    for category in categories_now or []:
        existing_categories[str(getattr(category, "id", ""))] = category
        existing_categories.setdefault(
            f"name:{str(getattr(category, 'name', '')).lower()}", category,
        )
    create_category = getattr(guild, "create_category", None)
    for entry in plan.get("categories", []):
        if create_category is None:
            result["errors"].append(f"category {entry.get('name')}: guild has no create_category")
            continue
        try:
            created = await create_category(
                name=str(entry.get("name", "") or "category"),
                overwrites=_build_overwrites(entry.get("overwrites"), role_map),
                position=_as_int(entry.get("position", 0), 0),
                reason="Kumiho server restore (GAP-G7R)",
            )
        except Exception as exc:
            result["errors"].append(f"category {entry.get('name')}: {exc}")
            log.warning("restore: category creation failed name=%s guild=%s", entry.get("name"), getattr(guild, "id", "?"), exc_info=True)
            continue
        category_map[str(entry.get("id", ""))] = created
        result["categories_created"] += 1
    for key, category in existing_categories.items():
        category_map.setdefault(key, category)

    for entry in plan.get("channels", []):
        method_name = CHANNEL_TYPE_METHODS.get(str(entry.get("type", "text")), "create_text_channel")
        creator = getattr(guild, method_name, None) or getattr(guild, "create_text_channel", None)
        if creator is None:
            result["errors"].append(f"channel {entry.get('name')}: guild cannot create channels")
            continue
        category = None
        old_category_id = entry.get("category_id")
        if old_category_id:
            category = category_map.get(str(old_category_id))
        if category is None and entry.get("category_name"):
            category = category_map.get(f"name:{str(entry.get('category_name')).lower()}")
        kwargs = {
            "name": str(entry.get("name", "") or "channel"),
            "category": category,
            "overwrites": _build_overwrites(entry.get("overwrites"), role_map),
            "position": _as_int(entry.get("position", 0), 0),
            "reason": "Kumiho server restore (GAP-G7R)",
        }
        if entry.get("type") in ("text", "forum") and entry.get("topic"):
            kwargs["topic"] = str(entry.get("topic"))[:MAX_TOPIC_CHARS]
        try:
            await creator(**kwargs)
        except Exception as exc:
            result["errors"].append(f"channel {entry.get('name')}: {exc}")
            log.warning("restore: channel creation failed name=%s guild=%s", entry.get("name"), getattr(guild, "id", "?"), exc_info=True)
            continue
        result["channels_created"] += 1
    return result
