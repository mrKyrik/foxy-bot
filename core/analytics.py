"""Community analytics (GAP G17): pure ranking and activity decisions.

Discord-free on purpose: rows arrive as plain dicts/tuples (the shapes
``core.database`` returns on Oracle and SQLite alike) and timestamps
arrive as ``datetime`` objects, ISO strings, or epoch seconds, so the
rules can be pinned without a gateway.

Activity roles here are independent of level rewards: reaching a
level never grants/revokes these roles and expiring activity never
touches ``level_rewards``. The window rule is deliberately based on
the counters the bot already keeps -- the last message time in
``channel_message_stats`` (MAX updated_at per member) plus the total
per-member message counter. A member with no counted message falls
back to account age inside the guild (``joined_at``); when neither
signal exists the decision is ``none`` (never guess).
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

log = logging.getLogger(__name__)

DEFAULT_TOP_LIMIT = 10
MAX_TOP_LIMIT = 25
DEFAULT_WINDOW_DAYS = 30
MAX_WINDOW_DAYS = 3650
DEFAULT_MIN_MESSAGES = 1

# Sentinel for "argument not supplied" in partial config updates.
UNSET = object()


def clamp_top_limit(value, default=DEFAULT_TOP_LIMIT) -> int:
    """Clamp a requested top-N to [1, MAX_TOP_LIMIT]."""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    return max(1, min(MAX_TOP_LIMIT, n))


def clamp_window_days(value, default=DEFAULT_WINDOW_DAYS) -> int:
    """Clamp an activity window in days to [1, MAX_WINDOW_DAYS]."""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    return max(1, min(MAX_WINDOW_DAYS, n))


def coerce_timestamp(value):
    """Normalise a DB timestamp to an aware UTC datetime, or None.

    Accepts aware/naive datetimes (naive is read as UTC), ISO-8601
    strings (with a trailing ``Z``), and epoch seconds. Oracle may
    hand back strings depending on the driver path, SQLite returns
    whatever was stored, so every shape is handled here rather than
    at each caller.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return datetime.fromtimestamp(value, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return datetime.fromtimestamp(float(text), tz=timezone.utc)
        except ValueError:
            pass
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            log.warning("analytics: unparseable timestamp %r ignored", value)
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    return None


def _get(row, *names):
    """Read the first present key/index from a dict-like or tuple row."""
    if row is None:
        return None
    for name in names:
        if isinstance(name, int):
            try:
                return row[name]
            except (KeyError, IndexError, TypeError):
                continue
        try:
            value = row[name]
        except (KeyError, IndexError, TypeError):
            continue
        if value is not None:
            return value
    return None


def _to_int(value, default=0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def parse_channel_totals(rows) -> list:
    """Normalise ``{channel_id,total}`` rows into a ranked list.

    Sorted by total descending, then channel id ascending so ties
    render deterministically. Unparseable rows are skipped, never
    fatal -- one corrupt counter must not hide the whole board.
    """
    totals = []
    for row in rows or ():
        if isinstance(row, (str, bytes)):
            log.warning("analytics: unparseable channel-total row %r skipped", row)
            continue
        channel_id = _get(row, "channel_id", 0)
        if channel_id is None:
            continue
        totals.append(
            {
                "channel_id": str(channel_id),
                "total": max(0, _to_int(_get(row, "total", "message_count", 1))),
            }
        )
    totals.sort(key=lambda item: (-item["total"], item["channel_id"]))
    return totals


def parse_member_distribution(rows) -> list:
    """Normalise per-channel rows for one member, with percentages."""
    entries = []
    total = 0
    for row in rows or ():
        if isinstance(row, (str, bytes)):
            log.warning("analytics: unparseable member-stat row %r skipped", row)
            continue
        channel_id = _get(row, "channel_id", 0)
        if channel_id is None:
            continue
        count = max(0, _to_int(_get(row, "message_count", "total", 1)))
        entries.append({"channel_id": str(channel_id), "count": count})
        total += count
    entries.sort(key=lambda item: (-item["count"], item["channel_id"]))
    for entry in entries:
        entry["percent"] = round((entry["count"] * 100.0 / total), 1) if total else 0.0
    return entries


def parse_activity_summaries(rows) -> dict:
    """Normalise guild-wide ``{user_id,total,last_active}`` rows.

    Returns ``{user_id_str: {"total": int, "last_active": datetime|None}}``.
    """
    summaries = {}
    for row in rows or ():
        if isinstance(row, (str, bytes)):
            log.warning("analytics: unparseable activity row %r skipped", row)
            continue
        user_id = _get(row, "user_id", 0)
        if user_id is None:
            continue
        summaries[str(user_id)] = {
            "total": max(0, _to_int(_get(row, "total", "message_count", 1))),
            "last_active": coerce_timestamp(_get(row, "last_active", "updated_at", 2)),
        }
    return summaries


def parse_activity_settings(row):
    """Normalise one activity-role settings row, or None when absent."""
    if row is None:
        return None
    if isinstance(row, (str, bytes)):
        log.warning("analytics: unparseable activity settings row %r ignored", row)
        return None
    enabled_raw = _get(row, "enabled", 0)
    try:
        enabled = bool(int(enabled_raw)) if enabled_raw is not None else False
    except (TypeError, ValueError):
        enabled = False
    active_role = _get(row, "active_role_id", 1)
    inactive_role = _get(row, "inactive_role_id", 2)
    return {
        "enabled": enabled,
        "active_role_id": str(active_role) if active_role is not None else None,
        "inactive_role_id": str(inactive_role) if inactive_role is not None else None,
        "window_days": clamp_window_days(_get(row, "window_days", 3)),
        "min_messages": max(1, _to_int(_get(row, "min_messages", 4), DEFAULT_MIN_MESSAGES)),
    }


def activity_decision(
    *,
    total_messages,
    last_active,
    joined_at,
    now,
    window_days,
    min_messages=DEFAULT_MIN_MESSAGES,
) -> str:
    """Decide ``active`` / ``inactive`` / ``none`` for one member.

    - ``active``: last counted message is inside the window and the
      total counter reaches ``min_messages``.
    - ``inactive``: the last counted message is older than the
      window, or the member never messaged and joined longer ago
      than the window.
    - ``none``: inside the window but below the minimum, recently
      joined and never messaged, or no usable signal at all.
    A future timestamp (clock skew) counts as active, never inactive.
    """
    window = clamp_window_days(window_days)
    moment = coerce_timestamp(now)
    if moment is None:
        return "none"
    last = coerce_timestamp(last_active)
    if last is not None:
        age_seconds = (moment - last).total_seconds()
        if age_seconds < 0:
            age_seconds = 0
        if age_seconds <= window * 86400:
            if _to_int(total_messages) >= max(1, _to_int(min_messages, DEFAULT_MIN_MESSAGES)):
                return "active"
            return "none"
        return "inactive"
    joined = coerce_timestamp(joined_at)
    if joined is not None:
        age_seconds = (moment - joined).total_seconds()
        if age_seconds > window * 86400:
            return "inactive"
    return "none"
