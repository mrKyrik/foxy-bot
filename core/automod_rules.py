"""Pure AutoMod detectors for the GAP-B2 depth slice (G4).

These helpers are deliberately free of discord.py types: the cog passes
plain values (content strings, mention counts, timestamps) in and gets
plain verdicts out, so every threshold can be pinned in unit tests
without a Discord connection.

Rules:
- mention rate: total mentions (users + roles + @everyone) inside a
  short time window;
- caps ratio: share of uppercase letters in a sufficiently long message;
- duplicates: the same normalized message repeated inside a time window;
- link whitelist: every detected link domain must be whitelisted
  (exact domain or a subdomain of a whitelisted domain).
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# Defaults and bounds (single source of truth for cog + commands + tests)
# ---------------------------------------------------------------------------

MENTION_DEFAULT_THRESHOLD = 5       # mentions allowed inside the window
MENTION_DEFAULT_WINDOW = 10         # seconds
CAPS_DEFAULT_THRESHOLD = 70         # max uppercase percent allowed
CAPS_DEFAULT_MIN_LETTERS = 10       # caps rule only applies at/above this
DUPLICATE_DEFAULT_THRESHOLD = 3     # identical repeats allowed inside window
DUPLICATE_DEFAULT_WINDOW = 30       # seconds
MAX_TIMEOUT_MINUTES = 1440          # 24h cap for the optional punish timeout

# Antispam is deliberately NOT a configurable depth rule: the engine
# hard-codes a sliding window of 5 messages inside 4 seconds (the web
# API rejects threshold/window for it, the dashboard only toggles it).
# Named here so the cog and the tests share one source for the values
# without surfacing a new setting. Zero behavior change.
ANTISPAM_WINDOW_SECONDS = 4.0
ANTISPAM_MESSAGE_LIMIT = 5

# Anticaps has no window: caps is a stateless per-message ratio, so
# ``validate_rule_config`` keeps returning a ``window`` key only for
# stored-shape round-trip compatibility (default 10). The web API
# rejects *changing* it (see web/api/main.py); the engine never reads it.

# Rule key -> threshold bounds (min, max) accepted from guild settings.
THRESHOLD_BOUNDS = {
    "antimention": (1, 20),
    "anticaps": (50, 100),
    "antiduplicate": (2, 10),
}
WINDOW_BOUNDS = (1, 300)

_INVITE_RE = re.compile(
    r"(discord\.gg|discord\.com/invite|discordapp\.com/invite)/[a-zA-Z0-9\-]+",
    re.IGNORECASE,
)
_LINK_RE = re.compile(r"https?://[a-zA-Z0-9\-\.]+\.[a-zA-Z]{2,}", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Config parsing
# ---------------------------------------------------------------------------

def _clamped_int(value, default, low, high):
    try:
        ivalue = int(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, ivalue))


def parse_rule_config(raw, *, default_threshold, default_window):
    """Normalize a stored per-guild rule entry.

    Accepts the legacy bare-bool shape (``True``/``False``) and the dict
    shape ``{"enabled": bool, "threshold": int, "window": int,
    "timeout_minutes": int}``. Unknown/mistyped values fall back to the
    rule defaults; numbers are clamped to their bounds. A dict without
    an explicit ``enabled`` key counts as enabled (it only exists in
    storage once an admin configured the rule).
    """
    if isinstance(raw, dict):
        enabled = bool(raw.get("enabled", True))
        return {
            "enabled": enabled,
            "threshold": raw.get("threshold", default_threshold),
            "window": raw.get("window", default_window),
            "timeout_minutes": raw.get(
                "timeout_minutes", raw.get("timeout", 0)),
        }
    if raw is None:
        return {"enabled": False, "threshold": default_threshold,
                "window": default_window, "timeout_minutes": 0}
    # Legacy bare bool.
    return {"enabled": bool(raw), "threshold": default_threshold,
            "window": default_window, "timeout_minutes": 0}


def validate_rule_config(raw, rule_key):
    """Full normalization for one rule: parse + clamp to its bounds."""
    defaults = {
        "antimention": (MENTION_DEFAULT_THRESHOLD, MENTION_DEFAULT_WINDOW),
        "anticaps": (CAPS_DEFAULT_THRESHOLD, MENTION_DEFAULT_WINDOW),
        "antiduplicate": (DUPLICATE_DEFAULT_THRESHOLD, DUPLICATE_DEFAULT_WINDOW),
    }
    default_threshold, default_window = defaults[rule_key]
    cfg = parse_rule_config(
        raw, default_threshold=default_threshold, default_window=default_window)
    low, high = THRESHOLD_BOUNDS[rule_key]
    cfg["threshold"] = _clamped_int(
        cfg["threshold"], default_threshold, low, high)
    cfg["window"] = _clamped_int(
        cfg["window"], default_window, *WINDOW_BOUNDS)
    cfg["timeout_minutes"] = _clamped_int(
        cfg["timeout_minutes"], 0, 0, MAX_TIMEOUT_MINUTES)
    return cfg


# ---------------------------------------------------------------------------
# Mention rate
# ---------------------------------------------------------------------------

def count_message_mentions(user_count, role_count, everyone=False):
    """Total mention weight of one message (users + roles + @everyone)."""
    total = 0
    for value in (user_count, role_count):
        try:
            total += max(0, int(value))
        except (TypeError, ValueError):
            continue
    if everyone:
        total += 1
    return total


def count_in_window(timestamps, now, window):
    """Count timestamps inside ``(now - window, now]``; prunes the list."""
    cutoff = now - window
    kept = [t for t in timestamps if cutoff < t <= now]
    timestamps[:] = kept
    return len(kept)


# ---------------------------------------------------------------------------
# Caps ratio
# ---------------------------------------------------------------------------

def caps_stats(content):
    """Return ``(uppercase_letters, total_letters)`` for a message."""
    upper = 0
    letters = 0
    for ch in content or "":
        if ch.isalpha():
            letters += 1
            if ch.isupper():
                upper += 1
    return upper, letters


def caps_exceeded(content, max_percent, min_letters=CAPS_DEFAULT_MIN_LETTERS):
    """True when a long-enough message is more than ``max_percent`` caps.

    Messages shorter than ``min_letters`` letters never trigger (short
    shouting like "OK!!" stays legal), and a message with no letters at
    all never triggers.
    """
    upper, letters = caps_stats(content)
    if letters < min_letters or letters == 0:
        return False
    return upper * 100 > max_percent * letters


# ---------------------------------------------------------------------------
# Duplicate detection
# ---------------------------------------------------------------------------

def normalize_duplicate(content):
    """Normalize a message for duplicate comparison (case/space-insensitive)."""
    return " ".join((content or "").split()).lower()


def duplicate_count(history, normalized, now, window):
    """Count repeats of ``normalized`` inside the window; records this hit.

    ``history`` is the caller's per-user list of ``(normalized, ts)``
    pairs; stale entries are pruned in place. Returns the number of
    occurrences of the same normalized content inside the window
    including the current one.
    """
    cutoff = now - window
    history[:] = [(text, ts) for text, ts in history if cutoff < ts <= now]
    count = sum(1 for text, _ in history if text == normalized)
    history.append((normalized, now))
    return count + 1


# ---------------------------------------------------------------------------
# Link domains and whitelist matching
# ---------------------------------------------------------------------------

def extract_link_domains(content):
    """Return the lowercased domains of every URL in the content."""
    domains = []
    for match in _LINK_RE.finditer(content or ""):
        domain = (match.group(0)
                  .replace("http://", "").replace("https://", "")
                  .split("/")[0].split(":")[0].rstrip(".").lower())
        if domain:
            domains.append(domain)
    return domains


def has_invite(content):
    """True when the content contains a Discord invite link."""
    return bool(_INVITE_RE.search(content or ""))


_WHITELIST_DOMAIN_RE = re.compile(
    r"^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$")


def normalize_whitelist_domain(raw):
    """Canonical stored form of one whitelist domain, or None if invalid.

    Single normalizer shared by the Discord slash/panel paths and the
    web API, so every surface stores identically shaped entries:
    surrounding whitespace/case and an ``http(s)://`` scheme, path,
    query, fragment, port and trailing dot are dropped
    (``HTTPS://Example.COM/page?x=1`` -> ``example.com``); anything
    with inner whitespace, a wildcard, an empty label or a missing
    TLD is rejected. Already-canonical domains round-trip unchanged.
    """
    if raw is None:
        return None
    value = str(raw).strip().lower()
    if not value or any(ch.isspace() for ch in value):
        return None
    for scheme in ("https://", "http://"):
        if value.startswith(scheme):
            value = value[len(scheme):]
            break
    value = (value.split("/")[0].split("?")[0].split("#")[0]
             .split(":")[0].rstrip("."))
    if not value or ".." in value or "*" in value:
        return None
    if not _WHITELIST_DOMAIN_RE.match(value):
        return None
    return value


def normalize_whitelist_domains(values):
    """Canonical list for ``values``, or None when any entry is invalid.

    Order-preserving and de-duplicated on the canonical form, so
    ``["google.com", "HTTPS://google.com/page"]`` stores one entry.
    """
    out = []
    for value in values or []:
        normalized = normalize_whitelist_domain(value)
        if normalized is None:
            return None
        if normalized not in out:
            out.append(normalized)
    return out


def domain_whitelisted(domain, whitelist):
    """True when ``domain`` equals a whitelisted entry or is a subdomain.

    Proper suffix matching replaces the old substring check: with
    ``google.com`` whitelisted, ``www.google.com`` passes but
    ``evilgoogle.com`` and ``google.com.evil.example`` do not.
    """
    domain = (domain or "").lower().rstrip(".")
    for entry in whitelist or []:
        wd = str(entry).lower().strip().rstrip(".")
        if wd.startswith("https://"):
            wd = wd[len("https://"):]
        elif wd.startswith("http://"):
            wd = wd[len("http://"):]
        wd = wd.split("/")[0].split(":")[0]
        if not wd:
            continue
        if domain == wd or domain.endswith("." + wd):
            return True
    return False


# ---------------------------------------------------------------------------
# Per-rule punishment, exemptions, and the escalation ladder (GAP-G4R)
# ---------------------------------------------------------------------------

# Every filter name the listener dispatches on, in dispatch order.
RULE_KEYS = (
    "antispam", "antimention", "anticaps", "antiduplicate",
    "antilink", "antiprofanity", "antizalgo",
)

# Punishment actions a rule (or a ladder step) can apply on a violation.
ACTION_DELETE = "delete"
ACTION_WARN = "warn"
ACTION_TIMEOUT = "timeout"
ACTION_KICK = "kick"
PUNISHMENT_ACTIONS = (
    ACTION_DELETE, ACTION_WARN, ACTION_TIMEOUT, ACTION_KICK)
DEFAULT_ACTION = ACTION_DELETE

# Human spellings accepted in commands (canonical values stay English).
ACTION_ALIASES = {
    "delete": ACTION_DELETE, "sil": ACTION_DELETE, "silme": ACTION_DELETE,
    "warn": ACTION_WARN, "uyari": ACTION_WARN, "uyarı": ACTION_WARN,
    "timeout": ACTION_TIMEOUT, "sustur": ACTION_TIMEOUT,
    "susturma": ACTION_TIMEOUT, "mute": ACTION_TIMEOUT,
    "kick": ACTION_KICK, "tekme": ACTION_KICK, "at": ACTION_KICK,
}

LADDER_MAX_COUNT = 1000      # largest violation count a step may target
LADDER_MAX_STEPS = 20        # steps kept per filter


def normalize_action(value):
    """Canonical punishment action for ``value`` or None when unknown."""
    if not isinstance(value, str):
        return None
    return ACTION_ALIASES.get(value.strip().lower())


def _id_list(value):
    """Slug list of snowflake strings: ints/numeric strings, deduped."""
    out = []
    for item in value or []:
        try:
            ivalue = int(item)
        except (TypeError, ValueError):
            continue
        sid = str(ivalue)
        if sid not in out:
            out.append(sid)
    return out


def parse_punishment_config(raw):
    """Normalize one stored punishment entry.

    Shape: ``{"action": str, "timeout_minutes": int,
    "exempt_channels": [snowflake], "exempt_roles": [snowflake]}``.
    Missing/invalid action falls back to delete; the id lists keep
    only int-like entries, in first-seen order without duplicates.
    """
    raw = raw if isinstance(raw, dict) else {}
    action = normalize_action(raw.get("action")) or DEFAULT_ACTION
    return {
        "action": action,
        "timeout_minutes": _clamped_int(
            raw.get("timeout_minutes", raw.get("timeout", 0)),
            0, 0, MAX_TIMEOUT_MINUTES),
        "exempt_channels": _id_list(raw.get("exempt_channels")),
        "exempt_roles": _id_list(raw.get("exempt_roles")),
    }


def validate_punishment_config(raw):
    """Full normalization seam for one punishment entry (parse + clamp)."""
    return parse_punishment_config(raw)


def is_exempt(punishment_cfg, channel_id, role_ids):
    """True when the channel or any author role exempts this filter."""
    cfg = punishment_cfg or {}
    if channel_id is not None and str(channel_id) in (
            cfg.get("exempt_channels") or []):
        return True
    exempt_roles = set(cfg.get("exempt_roles") or [])
    if not exempt_roles:
        return False
    return any(str(r) in exempt_roles for r in role_ids or [])


def parse_ladder(raw):
    """Normalize stored ladder steps for one filter.

    Accepts a list of ``{"count", "action", "timeout_minutes"}`` dicts.
    Steps with an invalid count/action are dropped, counts above the
    cap are clamped away, duplicates keep the last entry, and the
    result is sorted by count ascending (capped at LADDER_MAX_STEPS).
    """
    by_count = {}
    for step in raw or []:
        if not isinstance(step, dict):
            continue
        action = normalize_action(step.get("action"))
        if action is None:
            continue
        count = _clamped_int(step.get("count"), 0, 0, LADDER_MAX_COUNT)
        if count < 1:
            continue
        by_count[count] = {
            "count": count,
            "action": action,
            "timeout_minutes": _clamped_int(
                step.get("timeout_minutes", step.get("timeout", 0)),
                0, 0, MAX_TIMEOUT_MINUTES),
        }
    return [by_count[c] for c in sorted(by_count)][:LADDER_MAX_STEPS]


def validate_ladder(raw):
    """Full normalization seam for one filter's ladder (parse + clamp)."""
    return parse_ladder(raw)


def ladder_step_at(steps, count):
    """The step firing exactly at ``count`` violations, or None."""
    for step in steps or []:
        if step.get("count") == count:
            return step
    return None


def link_verdict(content, whitelist):
    """Classify a message's links: ``(has_link, allowed)``.

    ``allowed`` is True only when the message carries at least one link,
    no invite, and EVERY detected domain is whitelisted. A message with
    invites is a link (``has_link``) but never allowed, preserving the
    previous behaviour that invites cannot be whitelisted.
    """
    domains = extract_link_domains(content)
    if has_invite(content):
        return True, False
    if not domains:
        return False, False
    return True, all(domain_whitelisted(d, whitelist) for d in domains)
