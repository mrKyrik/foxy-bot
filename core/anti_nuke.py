"""core/anti_nuke.py
------------------
Anti-nuke panic lock (GAP-B2, GAP-REPORT G14): when one administrator
performs many dangerous actions (bans, kicks, role assignments,
channel deletions) inside a short window, the guild is panic-locked
automatically. While locked, the bot's moderation commands are
refused (``stop_actions`` mode, the default) or the bot's own
Administrator permission is temporarily stripped (``strip_admin``
mode). The guild owner can always lock/unlock manually with
``/panic-lock`` / ``/panic-unlock``.

This module owns the settings data shape, the pure threshold
decision, and the in-memory per-actor sliding-window tracker.
``Events/moderation_events.py`` feeds audit log actions into the
tracker, and ``Commands/antinuke.py`` exposes the commands. The
``apply_panic_lock`` / ``release_panic_lock`` helpers at the bottom
duck-type the bot/guild objects (no hard discord.py import at module
level) so both call sites share one lock implementation.

Safety defaults: thresholds are conservative (5 bans / 5 kicks /
10 role changes / 3 channel deletions inside 60 seconds), a
threshold of 0 disables that single action type, and the guild
owner's own actions are never counted (the owner is the recovery
path, never the threat counted here). Detection covers audit-log
actions not performed by this bot (manual Discord UI, other bots,
external tools); actions this bot performs through its own commands
are performed by an already-gated moderator command and are
deliberately not double-counted.

Role-hierarchy safety for ``strip_admin`` mode: Discord forbids a
member from editing a role at or above its own highest role, so a
bot can never strip Administrator from its own top role. The
implementation therefore only attempts the strip on a role strictly
below the bot's highest role; when the Administrator permission
sits on the bot's top role the strip is impossible and the lock
falls back to ``stop_actions`` behaviour (commands refused) with a
warning in the log channel. Roles above the bot are never touched.
"""

from __future__ import annotations

import inspect
import logging
import time
from collections import deque
from dataclasses import dataclass

log = logging.getLogger(__name__)

# Dangerous audit-log action kinds tracked by the panic lock.
ACTION_BAN = "ban"
ACTION_KICK = "kick"
ACTION_ROLE = "role"
ACTION_CHANNEL_DELETE = "channel_delete"
ACTIONS = (ACTION_BAN, ACTION_KICK, ACTION_ROLE, ACTION_CHANNEL_DELETE)

# Lock modes (guild setting).
MODE_STOP_ACTIONS = "stop_actions"
MODE_STRIP_ADMIN = "strip_admin"
MODES = (MODE_STOP_ACTIONS, MODE_STRIP_ADMIN)

# Validation ranges for admin-supplied numbers (command layer).
MIN_WINDOW_SECONDS = 10
MAX_WINDOW_SECONDS = 3600
MIN_THRESHOLD = 0  # 0 disables that action type
MAX_THRESHOLD = 100


def _as_bool(value) -> bool:
    return value in (1, "1", True, "true", "True")


def _as_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@dataclass
class AntiNukeSettings:
    """Per-guild anti-nuke configuration (one ``anti_nuke_settings`` row)."""

    guild_id: str = ""
    enabled: bool = True
    mode: str = MODE_STOP_ACTIONS
    window_seconds: int = 60
    ban_threshold: int = 5
    kick_threshold: int = 5
    role_threshold: int = 10
    channel_delete_threshold: int = 3
    locked: bool = False
    locked_at_epoch: float = 0.0
    locked_by: str = ""
    # Role whose Administrator permission was stripped on lock (restore
    # target on unlock); None when no strip happened.
    strip_role_id: str | None = None

    def threshold_for(self, action: str) -> int:
        """Return the configured threshold for one action kind (0 = off)."""
        return {
            ACTION_BAN: self.ban_threshold,
            ACTION_KICK: self.kick_threshold,
            ACTION_ROLE: self.role_threshold,
            ACTION_CHANNEL_DELETE: self.channel_delete_threshold,
        }.get(action, 0)

    @classmethod
    def from_row(cls, row) -> "AntiNukeSettings":
        """Build settings from a DB row (dict/DBRow/None), tolerating gaps."""
        if row is None:
            return cls()

        def get(key, default=None):
            try:
                value = row[key]
            except (KeyError, IndexError, TypeError):
                return default
            return default if value is None else value

        mode = str(get("lock_mode", MODE_STOP_ACTIONS) or MODE_STOP_ACTIONS).lower()
        if mode not in MODES:
            mode = MODE_STOP_ACTIONS
        strip_role = get("strip_role_id", None)
        return cls(
            guild_id=str(get("guild_id", "") or ""),
            enabled=_as_bool(get("enabled", 1)),
            mode=mode,
            window_seconds=max(1, _as_int(get("window_seconds", 60), 60)),
            ban_threshold=max(0, _as_int(get("ban_threshold", 5), 5)),
            kick_threshold=max(0, _as_int(get("kick_threshold", 5), 5)),
            role_threshold=max(0, _as_int(get("role_threshold", 10), 10)),
            channel_delete_threshold=max(0, _as_int(get("channel_delete_threshold", 3), 3)),
            locked=_as_bool(get("locked", 0)),
            locked_at_epoch=float(_as_int(get("locked_at_epoch", 0), 0)),
            locked_by=str(get("locked_by", "") or ""),
            strip_role_id=str(strip_role) if strip_role else None,
        )


def should_lock(settings: AntiNukeSettings, action: str, recent_count: int) -> bool:
    """True when ``recent_count`` reaches the action's threshold.

    A disabled guard, an already-locked guild, an unknown action, or a
    threshold of 0 (action type turned off) never locks. Normal single
    actions (count far below threshold) are unaffected.
    """
    if settings is None or not settings.enabled or settings.locked:
        return False
    threshold = settings.threshold_for(action)
    if threshold <= 0:
        return False
    return int(recent_count) >= threshold


class ActionTracker:
    """In-memory per-(guild, actor, action) sliding-window counter.

    Timestamps reset on bot restart; the lock state itself is persisted
    in ``anti_nuke_settings`` so an active lock survives restarts even
    though the counters restart.
    """

    def __init__(self) -> None:
        self._events: dict[tuple[str, str, str], deque] = {}

    def record(self, guild_id, actor_id, action: str, now: float, window_seconds: int) -> int:
        """Record one dangerous action; return the count inside the window."""
        key = (str(guild_id), str(actor_id), str(action))
        bucket = self._events.setdefault(key, deque())
        moment = float(now)
        bucket.append(moment)
        cutoff = moment - max(1, int(window_seconds))
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        return len(bucket)

    def recent_count(self, guild_id, actor_id, action: str, now: float, window_seconds: int) -> int:
        """Return the in-window count without recording a new action."""
        bucket = self._events.get((str(guild_id), str(actor_id), str(action)))
        if not bucket:
            return 0
        cutoff = float(now) - max(1, int(window_seconds))
        return sum(1 for ts in bucket if ts >= cutoff)

    def clear_actor(self, guild_id, actor_id) -> None:
        """Drop every tracked action for one actor (after a lock trips)."""
        prefix = (str(guild_id), str(actor_id))
        for key in [k for k in self._events if k[:2] == prefix]:
            del self._events[key]


# Shared tracker: the audit-log listener records, the cog may peek.
TRACKER = ActionTracker()


def _real_coroutine_accessor(db, name):
    """Return the bound coroutine accessor only when it really exists.

    ``inspect.getattr_static`` does not trigger ``__getattr__``, so a
    DB double that answers every attribute with a generic no-op
    coroutine (the emulator FakeDB) is correctly seen as having no
    typed accessor and the plain-SQL fallback takes over. This is
    the GAPFIX-1 stale-status root cause: the no-op made writes
    vanish while reads fell back to defaults.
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


async def fetch_anti_nuke_settings(db, guild_id) -> AntiNukeSettings | None:
    """Read anti-nuke settings through the DB accessor, or None.

    Returns None (guard treated as inert) for missing DB objects and
    legacy fake DBs without a coroutine accessor — the same guard the
    join gate uses, so tests with MagicMock DBs never accidentally
    arm the panic lock. A working accessor with no row yet returns the
    safe defaults. SQL-only DB surfaces are read through the same
    ``anti_nuke_settings`` table.
    """
    if db is None:
        return None
    getter = _real_coroutine_accessor(db, "get_anti_nuke_settings")
    if getter is not None:
        try:
            existing = await getter(str(guild_id))
        except Exception:
            log.warning("anti-nuke: settings read failed guild_id=%s; treating guard as inert", guild_id, exc_info=True)
            return None
        if existing is None:
            return AntiNukeSettings(guild_id=str(guild_id))
        return existing
    fetchone = _real_coroutine_accessor(db, "fetchone")
    if fetchone is None:
        return None
    try:
        row = await fetchone(
            "SELECT * FROM anti_nuke_settings WHERE guild_id = ?",
            str(guild_id),
        )
    except Exception:
        log.warning("anti-nuke: settings read failed guild_id=%s; treating guard as inert", guild_id, exc_info=True)
        return None
    if row is None:
        return AntiNukeSettings(guild_id=str(guild_id))
    settings = AntiNukeSettings.from_row(row)
    settings.guild_id = str(guild_id)
    return settings


async def save_anti_nuke_settings(db, guild_id, settings: AntiNukeSettings) -> bool:
    """Persist the full settings row; False when no DB surface writes."""
    setter = _real_coroutine_accessor(db, "set_anti_nuke_settings")
    if setter is not None:
        try:
            await setter(str(guild_id), settings)
            return True
        except Exception:
            log.warning("anti-nuke: settings save failed guild_id=%s", guild_id, exc_info=True)
            return False
    execute = _real_coroutine_accessor(db, "execute")
    if execute is None:
        return False
    try:
        await execute(
            "INSERT OR REPLACE INTO anti_nuke_settings "
            "(guild_id, enabled, lock_mode, window_seconds, ban_threshold, "
            "kick_threshold, role_threshold, channel_delete_threshold, "
            "locked, locked_at_epoch, locked_by, strip_role_id, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, SYSTIMESTAMP)",
            str(guild_id),
            1 if settings.enabled else 0,
            str(settings.mode),
            int(settings.window_seconds),
            int(settings.ban_threshold),
            int(settings.kick_threshold),
            int(settings.role_threshold),
            int(settings.channel_delete_threshold),
            1 if settings.locked else 0,
            int(settings.locked_at_epoch or 0),
            str(settings.locked_by) if settings.locked_by else None,
            str(settings.strip_role_id) if settings.strip_role_id else None,
        )
        return True
    except Exception:
        log.warning("anti-nuke: settings save failed guild_id=%s", guild_id, exc_info=True)
        return False


def validate_thresholds(window_seconds=None, ban=None, kick=None, role=None, channel_delete=None):
    """Return an error code for out-of-range admin numbers, else None."""
    checks = []
    if window_seconds is not None:
        checks.append((window_seconds, MIN_WINDOW_SECONDS, MAX_WINDOW_SECONDS))
    for value in (ban, kick, role, channel_delete):
        if value is not None:
            checks.append((value, MIN_THRESHOLD, MAX_THRESHOLD))
    for value, low, high in checks:
        try:
            number = int(value)
        except (TypeError, ValueError):
            return "not_a_number"
        if not (low <= number <= high):
            return "out_of_range"
    return None


def now_epoch() -> float:
    """Current time as epoch seconds (isolated for tests)."""
    return time.time()


# -- lock application ---------------------------------------------------------
# These helpers duck-type discord objects (bot/guild/member/role) and
# take pre-rendered localized strings from the caller, so the listener
# and the commands share exactly one lock implementation.


async def _persist_lock_state(db, guild_id, locked, locked_by, at_epoch, strip_role_id_marker) -> None:
    """Persist lock state when the DB accessor exists; never raises.

    SQL-only surfaces persist through the read-modify-write of the
    full settings row, so a lock set on one surface is visible to
    ``status``/``is_guild_locked`` on the same surface.
    """
    setter = _real_coroutine_accessor(db, "set_anti_nuke_lock_state")
    if setter is not None:
        try:
            if strip_role_id_marker is _UNSET_MARKER:
                await setter(str(guild_id), locked, locked_by=str(locked_by or ""), locked_at_epoch=float(at_epoch or 0))
            else:
                await setter(
                    str(guild_id), locked,
                    locked_by=str(locked_by or ""), locked_at_epoch=float(at_epoch or 0),
                    strip_role_id=strip_role_id_marker,
                )
        except Exception:
            log.warning("anti-nuke: lock state persist failed guild_id=%s", guild_id, exc_info=True)
        return
    existing = await fetch_anti_nuke_settings(db, guild_id)
    if existing is None:
        return
    if strip_role_id_marker is not _UNSET_MARKER:
        existing.strip_role_id = str(strip_role_id_marker) if strip_role_id_marker else None
    existing.locked = bool(locked)
    existing.locked_by = str(locked_by or "")
    existing.locked_at_epoch = float(at_epoch or 0)
    await save_anti_nuke_settings(db, guild_id, existing)


_UNSET_MARKER = object()


async def is_guild_locked(db, guild_id) -> bool:
    """True when the guild is panic-locked; False (fail open) otherwise."""
    settings = await fetch_anti_nuke_settings(db, guild_id)
    return bool(settings is not None and settings.locked)


def _bot_admin_role_candidate(guild):
    """Return the highest bot role carrying Administrator that the bot may
    edit (strictly below the bot's top role), or None.

    Discord forbids editing a role at or above the member's own highest
    role, so the bot's top role itself is never a candidate — when
    Administrator sits there, stripping is impossible and the caller
    falls back to stop-actions behaviour. Roles above the bot are
    never touched.
    """
    me = getattr(guild, "me", None)
    if me is None:
        return None
    top_role = getattr(me, "top_role", None)
    roles = getattr(me, "roles", None) or []
    candidates = []
    for role in roles:
        permissions = getattr(role, "permissions", None)
        if permissions is None or not getattr(permissions, "administrator", False):
            continue
        if getattr(role, "is_default", False):
            continue
        if top_role is not None:
            try:
                if not (role < top_role):
                    continue
            except Exception:
                continue
        candidates.append(role)
    if not candidates:
        return None
    candidates.sort(key=lambda r: getattr(r, "position", 0), reverse=True)
    return candidates[0]


async def _try_strip_admin(guild):
    """Remove Administrator from the bot's editable admin role.

    Returns the stripped role id, or None when no role could be
    stripped (top-role case, missing permissions, or a failed edit).
    """
    role = _bot_admin_role_candidate(guild)
    if role is None:
        return None
    try:
        import discord as _discord

        new_permissions = _discord.Permissions(role.permissions.value)
        new_permissions.administrator = False
        await role.edit(permissions=new_permissions, reason="Anti-nuke panic lock")
    except Exception:
        log.warning(
            "anti-nuke: could not strip Administrator from role %s (guild=%s); "
            "falling back to stop-actions",
            getattr(role, "id", "?"), getattr(guild, "id", "?"), exc_info=True,
        )
        return None
    return str(role.id)


async def _restore_admin(guild, strip_role_id) -> bool:
    """Restore Administrator on a previously stripped role. Returns success."""
    if not strip_role_id:
        return False
    role = None
    getter = getattr(guild, "get_role", None)
    if getter is not None:
        try:
            role = getter(int(strip_role_id))
        except Exception:
            role = None
    if role is None:
        return False
    me = getattr(guild, "me", None)
    top_role = getattr(me, "top_role", None) if me is not None else None
    if top_role is not None:
        try:
            if not (role < top_role):
                log.warning("anti-nuke: stripped role is no longer below the bot top role; not restoring")
                return False
        except Exception:
            return False
    try:
        import discord as _discord

        new_permissions = _discord.Permissions(role.permissions.value)
        new_permissions.administrator = True
        await role.edit(permissions=new_permissions, reason="Anti-nuke panic unlock")
    except Exception:
        log.warning("anti-nuke: could not restore Administrator on role %s", strip_role_id, exc_info=True)
        return False
    return True


async def _post_lock_notice(db, guild, embed_factory, dm_text) -> None:
    """Best-effort mod-log post + owner DM; each leg never raises."""
    channel = None
    fetchone = getattr(db, "fetchone", None) if db is not None else None
    if fetchone is not None and inspect.iscoroutinefunction(fetchone):
        try:
            row = await fetchone(
                "SELECT mod_channel FROM log_settings WHERE guild_id=?",
                str(guild.id),
            )
            channel_id = row["mod_channel"] if row else None
            if channel_id:
                channel = guild.get_channel(int(channel_id))
                if channel is None:
                    channel = await guild.fetch_channel(int(channel_id))
        except Exception:
            log.warning("anti-nuke: mod log channel lookup failed guild_id=%s", guild.id, exc_info=True)
            channel = None
    if channel is not None:
        try:
            await channel.send(embed=embed_factory())
        except Exception:
            log.warning("anti-nuke: mod log post failed guild_id=%s", guild.id, exc_info=True)
    owner = getattr(guild, "owner", None)
    if owner is not None and dm_text:
        try:
            await owner.send(dm_text)
        except Exception:
            log.warning("anti-nuke: owner DM failed guild_id=%s", guild.id, exc_info=True)


async def apply_panic_lock(db, guild, settings: AntiNukeSettings, *, actor_id="",
                           embed_factory=None, dm_text="", now: float | None = None) -> bool:
    """Lock a guild now: strip if configured, persist, notify, clear tracker.

    Returns True when this call newly locked the guild, False when it
    was already locked. Notification legs are best-effort and never
    raise; the lock itself is persisted before notifications.
    """
    if settings is None or settings.locked:
        return False
    moment = float(now_epoch() if now is None else now)
    stripped_role_id = None
    if settings.mode == MODE_STRIP_ADMIN:
        stripped_role_id = await _try_strip_admin(guild)
    settings.locked = True
    settings.locked_at_epoch = moment
    settings.locked_by = str(actor_id or "")
    settings.strip_role_id = stripped_role_id
    await _persist_lock_state(db, guild.id, True, actor_id, moment, stripped_role_id)
    logger = getattr(db, "log_admin_event", None) if db is not None else None
    if logger is not None and inspect.iscoroutinefunction(logger):
        try:
            await logger(
                str(guild.id), str(actor_id or ""),
                "ANTI_NUKE_LOCK", str(actor_id or ""),
                f"mode={settings.mode} stripped={stripped_role_id or '-'}",
            )
        except Exception:
            log.warning("anti-nuke: admin event log failed guild_id=%s", guild.id, exc_info=True)
    if embed_factory is not None:
        await _post_lock_notice(db, guild, embed_factory, dm_text)
    if actor_id:
        TRACKER.clear_actor(guild.id, actor_id)
    return True


async def release_panic_lock(db, guild, settings: AntiNukeSettings, *, by_id="",
                             now: float | None = None) -> bool:
    """Unlock a guild: restore a stripped Administrator permission, persist.

    Returns True when this call newly unlocked the guild.
    """
    if settings is None or not settings.locked:
        return False
    if settings.strip_role_id:
        await _restore_admin(guild, settings.strip_role_id)
    settings.locked = False
    settings.locked_at_epoch = 0.0
    settings.locked_by = ""
    settings.strip_role_id = None
    await _persist_lock_state(db, guild.id, False, "", 0, None)
    logger = getattr(db, "log_admin_event", None) if db is not None else None
    if logger is not None and inspect.iscoroutinefunction(logger):
        try:
            await logger(
                str(guild.id), str(by_id or ""), "ANTI_NUKE_UNLOCK",
                str(by_id or ""), "",
            )
        except Exception:
            log.warning("anti-nuke: admin event log failed guild_id=%s", guild.id, exc_info=True)
    return True
