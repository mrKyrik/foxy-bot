"""core/join_gate.py
-------------------
Join gate filters (GAP-2, first slice): per-guild account-age threshold,
default-avatar filter, name patterns (built-in advertising/raid patterns
plus admin-configured regexes), and join-spike auto-pause.

This module is deliberately Discord-free: it owns the settings data
shape, the pure decision function, and the in-memory join-spike tracker.
``Events/members.py`` applies the decision (kick/hold + mod-log), and
``Events/onboarding.py`` peeks at it read-only to suppress the welcome
for blocked members. The G2 second slice adds the human verification
step: members who pass every filter (but only when verification is
enabled with a channel configured) become *pending* — they are held
without the verified role until they press the Discord-native verify
button in the gate channel (no captcha / third-party service).

Safety defaults: a disabled gate, or a gate with every filter off,
allows every join exactly as before. Unknown facts (missing
``created_at``/``avatar`` attribute) skip only their own filter rather
than blocking: the gate must fail open on partial data, never lock a
whole server out because one attribute was unreadable.
"""

from __future__ import annotations

import inspect
import json
import logging
import re
import time
from collections import deque
from dataclasses import dataclass, field

log = logging.getLogger(__name__)

# Decision reason codes (stored in mod-log reasons and hold rows).
REASON_ACCOUNT_AGE = "account_age"
REASON_DEFAULT_AVATAR = "default_avatar"
REASON_NAME_PATTERN = "name_pattern"
REASON_JOIN_SPIKE = "join_spike"
REASON_SPIKE_TRIGGER = "join_spike_trigger"

ACTION_HOLD = "hold"
ACTION_KICK = "kick"
_ACTIONS = (ACTION_HOLD, ACTION_KICK)

# Verification slice (G2 second slice). A pending member who never
# clicks within ``verify_hold_seconds`` expires (the caller kicks);
# 0 seconds means "never expires" (pending until clicked/released).
DEFAULT_VERIFY_HOLD_SECONDS = 86400  # 24 hours
DEFAULT_VERIFY_REMIND_SECONDS = 3600  # one reminder DM after 1 hour
_MAX_VERIFY_HOLD_SECONDS = 2592000  # 30 days
_MAX_VERIFY_REMIND_SECONDS = 2592000  # 30 days
VERIFY_REASON = "awaiting_verification"

# Built-in advertising/raid name patterns, applied whenever the gate is
# enabled. Kept narrow on purpose: invite links, bare URLs and the
# classic free-item lures. A normal display name containing one of
# these is vanishingly rare.
BUILTIN_NAME_PATTERNS: tuple[str, ...] = (
    r"discord\.gg/",
    r"discord\.com/invite/",
    r"dsc\.gg/",
    r"https?://",
    r"www\.",
    r"free\s+nitro",
    r"steam\s+gift",
    r"discord\s+nitro\s+free",
)

_MAX_PATTERNS = 20
_MAX_PATTERN_LEN = 200


def _as_bool(value) -> bool:
    return value in (1, "1", True, "true", "True")


def _as_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@dataclass
class JoinGateSettings:
    """Per-guild join gate configuration (one ``join_gate_settings`` row)."""

    guild_id: str = ""
    enabled: bool = False
    min_account_age_days: int = 0
    block_default_avatar: bool = False
    name_patterns: list = field(default_factory=list)
    action: str = ACTION_HOLD
    spike_enabled: bool = False
    spike_threshold: int = 5
    spike_window_seconds: int = 60
    spike_pause_seconds: int = 300
    hold_role_id: str | None = None
    paused_until_epoch: float = 0.0
    verify_enabled: bool = False
    verify_channel_id: str | None = None
    verified_role_id: str | None = None
    verify_hold_seconds: int = DEFAULT_VERIFY_HOLD_SECONDS
    verify_remind_seconds: int = DEFAULT_VERIFY_REMIND_SECONDS

    @classmethod
    def from_row(cls, row) -> "JoinGateSettings":
        """Build settings from a DB row (dict/DBRow/None), tolerating gaps."""
        if row is None:
            return cls()

        def get(key, default=None):
            try:
                value = row[key]
            except (KeyError, IndexError, TypeError):
                return default
            return default if value is None else value

        raw_patterns = get("name_patterns", "")
        patterns: list = []
        if raw_patterns:
            try:
                parsed = json.loads(raw_patterns) if isinstance(raw_patterns, str) else raw_patterns
                if isinstance(parsed, list):
                    patterns = [str(p) for p in parsed if str(p).strip()]
            except (TypeError, ValueError):
                log.warning("join gate: unparsable name_patterns for guild %s; ignoring", get("guild_id", "?"))
                patterns = []

        action = str(get("action", ACTION_HOLD) or ACTION_HOLD).lower()
        if action not in _ACTIONS:
            action = ACTION_HOLD

        hold_role = get("hold_role_id", None)
        verify_channel = get("verify_channel_id", None)
        verified_role = get("verified_role_id", None)
        return cls(
            guild_id=str(get("guild_id", "") or ""),
            enabled=_as_bool(get("enabled", 0)),
            min_account_age_days=max(0, _as_int(get("min_account_age_days", 0), 0)),
            block_default_avatar=_as_bool(get("block_default_avatar", 0)),
            name_patterns=patterns[:_MAX_PATTERNS],
            action=action,
            spike_enabled=_as_bool(get("spike_enabled", 0)),
            spike_threshold=max(1, _as_int(get("spike_threshold", 5), 5)),
            spike_window_seconds=max(1, _as_int(get("spike_window_seconds", 60), 60)),
            spike_pause_seconds=max(0, _as_int(get("spike_pause_seconds", 300), 300)),
            hold_role_id=str(hold_role) if hold_role else None,
            paused_until_epoch=float(_as_int(get("paused_until_epoch", 0), 0)),
            verify_enabled=_as_bool(get("verify_enabled", 0)),
            verify_channel_id=str(verify_channel) if verify_channel else None,
            verified_role_id=str(verified_role) if verified_role else None,
            verify_hold_seconds=min(
                _MAX_VERIFY_HOLD_SECONDS,
                max(0, _as_int(get("verify_hold_seconds", DEFAULT_VERIFY_HOLD_SECONDS), DEFAULT_VERIFY_HOLD_SECONDS)),
            ),
            verify_remind_seconds=min(
                _MAX_VERIFY_REMIND_SECONDS,
                max(0, _as_int(get("verify_remind_seconds", DEFAULT_VERIFY_REMIND_SECONDS), DEFAULT_VERIFY_REMIND_SECONDS)),
            ),
        )

    def with_paused_until(self, epoch: float) -> "JoinGateSettings":
        """Return a copy with a new spike-pause deadline (epoch seconds)."""
        import dataclasses

        return dataclasses.replace(self, paused_until_epoch=float(epoch))


@dataclass(frozen=True)
class GateDecision:
    """Outcome of :func:`evaluate_join_gate` for one joining member."""

    blocked: bool
    reasons: tuple = ()
    spike_triggered: bool = False
    paused: bool = False


def validate_name_pattern(pattern: str) -> str | None:
    """Return an error code for an unusable admin pattern, else None."""
    text = str(pattern or "").strip()
    if not text:
        return "empty"
    if len(text) > _MAX_PATTERN_LEN:
        return "too_long"
    try:
        re.compile(text)
    except re.error:
        return "invalid_regex"
    return None


def name_pattern_hit(patterns, texts) -> bool:
    """True when any usable pattern (custom or built-in) matches any text."""
    compiled = []
    for pattern in list(patterns or []) + list(BUILTIN_NAME_PATTERNS):
        try:
            compiled.append(re.compile(str(pattern), re.IGNORECASE))
        except re.error:
            continue  # an invalid stored pattern never blocks by itself
    for text in texts or ():
        if not text:
            continue
        for regex in compiled:
            if regex.search(str(text)):
                return True
    return False


def evaluate_join_gate(
    settings: JoinGateSettings,
    *,
    account_age_days: float | None,
    has_default_avatar: bool | None,
    name_texts,
    recent_joins=(),
    now: float | None = None,
) -> GateDecision:
    """Decide whether one join is blocked by the gate.

    ``recent_joins`` is the list of join epochs inside the spike window
    *including the current join*. ``paused_until_epoch`` on the settings
    blocks every join while a spike pause is active. ``spike_triggered``
    is True only on the join that crosses the threshold while no pause
    is active yet, so the caller logs/persists the pause exactly once.
    """
    if settings is None or not settings.enabled:
        return GateDecision(blocked=False)
    moment = time.time() if now is None else float(now)
    reasons: list[str] = []

    if settings.min_account_age_days > 0 and account_age_days is not None:
        if account_age_days < settings.min_account_age_days:
            reasons.append(REASON_ACCOUNT_AGE)
    if settings.block_default_avatar and has_default_avatar:
        reasons.append(REASON_DEFAULT_AVATAR)
    if name_pattern_hit(settings.name_patterns, name_texts):
        reasons.append(REASON_NAME_PATTERN)

    paused = moment < float(settings.paused_until_epoch or 0)
    spike_triggered = False
    if settings.spike_enabled and not paused:
        window = settings.spike_window_seconds
        recent_count = sum(1 for ts in recent_joins or () if moment - float(ts) <= window)
        if recent_count >= settings.spike_threshold:
            spike_triggered = True
            reasons.append(REASON_SPIKE_TRIGGER)
    if paused:
        reasons.append(REASON_JOIN_SPIKE)

    return GateDecision(
        blocked=bool(reasons),
        reasons=tuple(reasons),
        spike_triggered=spike_triggered,
        paused=paused,
    )


def verification_active(settings) -> bool:
    """True when a filter-passing join must go through verification.

    Requires the gate itself to be on (verification is a gate stage,
    not a standalone feature) and a gate channel to post the button
    to. A verified role is optional: without one the button simply
    clears the pending state.
    """
    return bool(
        settings is not None
        and settings.enabled
        and settings.verify_enabled
        and settings.verify_channel_id
    )


def verify_deadline_epoch(settings, joined_epoch: float) -> int:
    """Expiry epoch for one pending verification (0 = never expires)."""
    hold = int(getattr(settings, "verify_hold_seconds", 0) or 0)
    if hold <= 0:
        return 0
    return int(float(joined_epoch)) + hold


def pending_action_due(pending, now: float) -> str | None:
    """Classify one pending row at ``now``: ``"expire"``, ``"remind"`` or None.

    Pure function over a mapping with ``created_at_epoch`` /
    ``deadline_epoch`` / ``reminded_at_epoch`` and the remind delay
    resolved by the caller into ``remind_at_epoch`` when present.
    Expiry wins over reminder; a row is reminded at most once.
    """
    if pending is None:
        return None
    deadline = int(pending.get("deadline_epoch") or 0)
    if deadline > 0 and float(now) >= deadline:
        return "expire"
    remind_at = pending.get("remind_at_epoch")
    if remind_at is None:
        return None
    if int(pending.get("reminded_at_epoch") or 0) > 0:
        return None
    if float(now) >= float(remind_at):
        return "remind"
    return None


class JoinSpikeTracker:
    """In-memory per-guild join timestamps for spike detection.

    Timestamps reset on bot restart; the pause deadline itself is
    persisted in ``join_gate_settings.paused_until_epoch`` so an active
    pause survives restarts even though the counter restarts.
    """

    def __init__(self) -> None:
        self._joins: dict[str, deque] = {}

    def record(self, guild_id, now: float, window_seconds: int) -> list[float]:
        """Record one join and return timestamps inside the window."""
        key = str(guild_id)
        bucket = self._joins.setdefault(key, deque())
        bucket.append(float(now))
        cutoff = float(now) - max(1, int(window_seconds))
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        return list(bucket)

    def recent(self, guild_id, now: float, window_seconds: int) -> list[float]:
        """Return timestamps inside the window without recording a join."""
        bucket = self._joins.get(str(guild_id))
        if not bucket:
            return []
        cutoff = float(now) - max(1, int(window_seconds))
        return [ts for ts in bucket if ts >= cutoff]


# Shared tracker: the members listener records, any reader may peek.
TRACKER = JoinSpikeTracker()


async def fetch_join_gate_settings(db, guild_id) -> JoinGateSettings | None:
    """Read gate settings through the DB accessor, or None when unavailable.

    Returns None (gate treated as disabled) for missing DB objects and
    legacy fake DBs without a coroutine accessor — the same guard the
    onboarding welcome flow uses, so tests with MagicMock DBs never
    accidentally enable the gate.

    SQL-only DB surfaces (execute/fetchone/fetchall, no typed accessor)
    are read through the same ``join_gate_settings`` table: probing
    with plain ``getattr`` mistakes a ``__getattr__`` no-op coroutine
    for a real accessor, which silently discarded every write — the
    GAPFIX-1 stale-status root cause.
    """
    if db is None:
        return None
    getter = _real_coroutine_accessor(db, "get_join_gate_settings")
    if getter is not None:
        try:
            return await getter(str(guild_id))
        except Exception:
            log.warning("join gate: settings read failed guild_id=%s; treating gate as disabled", guild_id, exc_info=True)
            return None
    fetchone = _real_coroutine_accessor(db, "fetchone")
    if fetchone is None:
        return None
    try:
        row = await fetchone(
            "SELECT * FROM join_gate_settings WHERE guild_id = ?",
            str(guild_id),
        )
    except Exception:
        log.warning("join gate: settings read failed guild_id=%s; treating gate as disabled", guild_id, exc_info=True)
        return None
    if row is None:
        return None
    settings = JoinGateSettings.from_row(row)
    settings.guild_id = str(guild_id)
    return settings


def _real_coroutine_accessor(db, name):
    """Return the bound coroutine accessor only when it really exists.

    ``inspect.getattr_static`` does not trigger ``__getattr__``, so a
    DB double that answers every attribute with a generic no-op
    coroutine (the emulator FakeDB) is correctly seen as having no
    typed accessor and the plain-SQL fallback takes over.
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


async def save_join_gate_settings(db, guild_id, settings: JoinGateSettings) -> bool:
    """Persist the full settings row; False when no DB surface writes.

    Uses the typed accessor when one really exists, else the same
    INSERT OR REPLACE the production accessor runs. Returning False
    (instead of a vacuous no-op success) keeps callers from reporting
    a save that never happened.
    """
    setter = _real_coroutine_accessor(db, "set_join_gate_settings")
    if setter is not None:
        try:
            await setter(str(guild_id), settings)
            return True
        except Exception:
            log.warning("join gate: settings save failed guild_id=%s", guild_id, exc_info=True)
            return False
    execute = _real_coroutine_accessor(db, "execute")
    if execute is None:
        return False
    try:
        await execute(
            "INSERT OR REPLACE INTO join_gate_settings "
            "(guild_id, enabled, min_account_age_days, block_default_avatar, "
            "name_patterns, action, spike_enabled, spike_threshold, "
            "spike_window_seconds, spike_pause_seconds, hold_role_id, "
            "paused_until_epoch, verify_enabled, verify_channel_id, "
            "verified_role_id, verify_hold_seconds, verify_remind_seconds, "
            "updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, SYSTIMESTAMP)",
            str(guild_id),
            1 if settings.enabled else 0,
            int(settings.min_account_age_days),
            1 if settings.block_default_avatar else 0,
            json.dumps(list(settings.name_patterns), ensure_ascii=False),
            str(settings.action),
            1 if settings.spike_enabled else 0,
            int(settings.spike_threshold),
            int(settings.spike_window_seconds),
            int(settings.spike_pause_seconds),
            str(settings.hold_role_id) if settings.hold_role_id else None,
            int(settings.paused_until_epoch or 0),
            1 if getattr(settings, "verify_enabled", False) else 0,
            str(settings.verify_channel_id) if getattr(settings, "verify_channel_id", None) else None,
            str(settings.verified_role_id) if getattr(settings, "verified_role_id", None) else None,
            int(getattr(settings, "verify_hold_seconds", 86400) or 0),
            int(getattr(settings, "verify_remind_seconds", 3600) or 0),
        )
        return True
    except Exception:
        log.warning("join gate: settings save failed guild_id=%s", guild_id, exc_info=True)
        return False


_MISSING = object()


def member_facts(member):
    """Extract (account_age_days, has_default_avatar, name_texts) defensively.

    A missing attribute yields None for that fact (filter skipped),
    never an exception and never a guessed block.
    """
    created_at = getattr(member, "created_at", None)
    age_days = None
    if created_at is not None:
        try:
            age_days = max(0.0, (time.time() - created_at.timestamp()) / 86400.0)
        except Exception:
            age_days = None

    avatar = getattr(member, "avatar", _MISSING)
    if avatar is _MISSING:
        has_default_avatar = None
    else:
        has_default_avatar = avatar is None

    name_texts = []
    for attr in ("name", "display_name", "global_name"):
        value = getattr(member, attr, None)
        if value:
            name_texts.append(str(value))
    return age_days, has_default_avatar, name_texts


def peek_member_blocked(settings: JoinGateSettings | None, member, now: float | None = None) -> bool:
    """Read-only decision (no spike recording) for welcome suppression."""
    if settings is None or not settings.enabled:
        return False
    age_days, has_default_avatar, name_texts = member_facts(member)
    decision = evaluate_join_gate(
        settings,
        account_age_days=age_days,
        has_default_avatar=has_default_avatar,
        name_texts=name_texts,
        recent_joins=(),
        now=now,
    )
    return decision.blocked
