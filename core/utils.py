from __future__ import annotations
"""
core/utils.py
-------------
Shared helpers — the central util module every cog imports.

This file contains:
  • json_load / json_save  — reading legacy JSON data during migration
  • parse_duration          — converts duration strings like "10m", "2h", "1d" to seconds
  • Shared constants
"""

import itertools
import json
import logging
import os
import re
import uuid

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# JSON helpers (migration / legacy data reading)
# ---------------------------------------------------------------------------

def json_load(file) -> dict:
    """
    Read a JSON file safely. Returns {} when missing or corrupt.

    Args:
        file: File path (str or Path)

    Returns:
        dict: The parsed data, or an empty dict
    """
    path = str(file)
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError) as e:
        log.warning("json_load failed (%s): %s", path, e)
        return {}


# Monotonic per-process counter for unique json_save temp names.
_json_save_counter = itertools.count()


def json_save(file, data: dict) -> None:
    """
    Write a dict to a JSON file atomically. Creates the directory if needed.

    The payload is written (``indent=4``, ``ensure_ascii=False``, UTF-8 —
    unchanged) to a unique temp file in the SAME directory, flushed and
    fsynced, the handle is closed, and only then ``os.replace`` swaps it
    onto the target. A crash/power-loss mid-write therefore leaves the
    previous target intact (at worst an orphan ``.*.tmp-*`` file next to
    it); concurrent writers each use their own temp file, so the last
    replace wins with a whole file — never a torn one. Public behavior
    is preserved: returns ``None``, ``OSError`` is logged and swallowed,
    while ``makedirs`` failures and serialization ``TypeError`` still
    propagate (with the temp file cleaned up in both cases).

    Args:
        file: File path (str or Path)
        data: Data to save
    """
    path = str(file)
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    tmp_path = os.path.join(
        directory,
        f".{os.path.basename(path)}.tmp-{os.getpid()}-{next(_json_save_counter)}-{uuid.uuid4().hex[:12]}",
    )
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                # Filesystems without fsync support: the flushed/closed
                # write below still replaces atomically; don't turn a
                # good save into a silent no-op.
                pass
        # Handle is closed here (required before replace on Windows).
        os.replace(tmp_path, path)
    except OSError as e:
        log.error("json_save failed (%s): %s", path, e)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def giveaway_web_cancel_enabled(env=None) -> bool:
    """True only when ``FLOW_GIVEAWAY_WEB_CANCEL_ENABLED`` is explicitly on.

    Shared by the web API (queues a cancel request) and the bot's
    giveaway cog (drains the queue) so both processes read the same
    gate the same way. Default OFF: with it off the API refuses with
    ``feature_disabled`` and the bot ignores queued requests.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_GIVEAWAY_WEB_CANCEL_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")


def giveaway_web_start_enabled(env=None) -> bool:
    """True only when ``FLOW_GIVEAWAY_WEB_START_ENABLED`` is explicitly on.

    Shared by the web API (queues a start request) and the bot's
    giveaway cog (drains the queue through ``_create_giveaway``) so
    both processes read the same gate the same way. Default OFF:
    with it off the API refuses with ``feature_disabled`` and the
    bot ignores queued start requests.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_GIVEAWAY_WEB_START_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")


def giveaway_web_reroll_enabled(env=None) -> bool:
    """True only when ``FLOW_GIVEAWAY_WEB_REROLL_ENABLED`` is explicitly on.

    Shared by the web API (queues a reroll request) and the bot's
    giveaway cog (drains the queue through the history-record reroll
    path) so both processes read the same gate the same way.
    Default OFF: with it off the API refuses with
    ``feature_disabled`` and the bot ignores queued reroll requests.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_GIVEAWAY_WEB_REROLL_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")
def role_menu_web_publish_enabled(env=None) -> bool:
    """True only when ``FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED`` is explicitly on.

    Shared by the web API (queues a role-menu publish request) and the
    bot's RoleMenus cog (drains the queue through ``publish_role_menu``)
    so both processes read the same gate the same way. Default OFF:
    with it off the API refuses with ``feature_disabled`` and the bot
    ignores queued publish requests.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")

def poll_web_end_enabled(env=None) -> bool:
    """True only when ``FLOW_POLL_WEB_END_ENABLED`` is explicitly on.

    Shared by the web API (queues an end request) and the bot's
    poll cog (drains the queue) so both processes read the same
    gate the same way. Default OFF: with it off the API refuses
    with ``feature_disabled`` and the bot ignores queued requests.
    """
    env = os.environ if env is None else env
    return str(env.get("FLOW_POLL_WEB_END_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")


# ---------------------------------------------------------------------------
# Duration parser
# ---------------------------------------------------------------------------

_DURATION_RE = re.compile(r"(?P<value>\d+)\s*(?P<unit>[smhd]?)", re.IGNORECASE)
_UNIT_MAP = {"s": 1, "m": 60, "h": 3600, "d": 86400}


def parse_duration(duration_str: str) -> int:
    """
    Convert duration strings like "10m", "2h30m", "1d" to total seconds.
    Minutes are assumed when no unit is given.

    Args:
        duration_str: Duration string

    Returns:
        int: Total seconds (0 when unparseable)

    Examples:
        >>> parse_duration("30s")  ->  30
        >>> parse_duration("2h")   ->  7200
        >>> parse_duration("1d")   ->  86400
        >>> parse_duration("10")   ->  600   (default unit: minutes)
    """
    if not duration_str:
        return 0

    total = 0
    for match in _DURATION_RE.finditer(duration_str.strip().lower()):
        value = int(match.group("value"))
        unit = match.group("unit") or "m"  # default unit: minutes
        total += value * _UNIT_MAP.get(unit, 60)

    return total


# ---------------------------------------------------------------------------
# Shared constants
# ---------------------------------------------------------------------------

# Confirmation words (for commands that require confirmation)
CONFIRM_WORDS = {"evet", "yes", "onayla", "confirm", "kabul"}
