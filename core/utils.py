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

import json
import logging
import os
import re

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


def json_save(file, data: dict) -> None:
    """
    Write a dict to a JSON file. Creates the directory if needed.

    Args:
        file: File path (str or Path)
        data: Data to save
    """
    path = str(file)
    os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except OSError as e:
        log.error("json_save failed (%s): %s", path, e)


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
