"""Persisted locale resolution: user/guild preferences with TTL caching.

Resolution chain (see docs/night-shift/i18n-research/01-mimari.md §6):

1. Auto-record attempt (slash only): when an interaction carries a
   supported ``locale``, persist it with ``source='auto'`` -- but only
   when the user has no row yet, or the existing row is itself ``auto``.
   Rows with source ``explicit``/``prompt``/``tour`` are never touched by
   auto-record.
2. Stored user preference (``user_preferences.locale``).
3. Guild default (``guild_preferences.default_locale``), when in a guild.
4. ``en`` (:data:`core.i18n.DEFAULT_LOCALE`).

Unsupported locales (e.g. ``de``) normalize to ``en`` and are never
saved. DB failures never propagate: they are logged, resolution falls
through the chain, and the miss is negatively cached for 60 seconds so
an Oracle outage cannot hammer the pool on every command.
"""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

from core.i18n import (
    DEFAULT_LOCALE,
    SUPPORTED_LOCALES,
    clear_guild_overrides,
    normalize_locale,
    set_guild_overrides,
)
from core.string_overrides import OVERRIDABLE_KEY_SET

if TYPE_CHECKING:
    import discord

log = logging.getLogger(__name__)

USER_TTL = 600        # 10 minutes
GUILD_TTL = 1800      # 30 minutes (admins rarely change the guild default)
ERROR_TTL = 60        # negative-cache lifetime after a DB error
OVERRIDE_TTL = 1800   # 30 minutes (mirrors GUILD_TTL)
MAX_OVERRIDE_LENGTH = 1000  # matches welcome_settings.welcome_message

# Sources an auto-record must never overwrite.
PROTECTED_SOURCES = frozenset({"explicit", "prompt", "tour"})

# user_id -> ((locale, source) | None, expiry); None = negative cache entry.
_user_locale_cache: dict[str, tuple[tuple[str, str] | None, float]] = {}
# guild_id -> (default_locale | None, expiry); None = negative cache entry.
_guild_locale_cache: dict[str, tuple[str | None, float]] = {}
# guild_id -> ({key: text} | None, expiry); None = error negative cache.
_guild_override_cache: dict[str, tuple[dict[str, str] | None, float]] = {}
# User keys whose negative entry came from a DB error (60s), not from a
# successful "no row" read. Auto-record must not write for these: the
# stored source is unknown and could be a protected explicit choice.
_user_error_keys: set[str] = set()


def _now() -> float:
    return time.monotonic()


def _supported_code(raw: str | discord.Locale | None) -> str | None:
    """Return the supported primary code for ``raw``, or None if unsupported."""
    if raw is None:
        return None
    value = getattr(raw, "value", raw)
    code = str(value).strip().lower().replace("_", "-").split("-", 1)[0].strip()
    return code if code in SUPPORTED_LOCALES else None


def _cache_lookup(cache: dict, key: str):
    """Return ``(hit, value)``; expired entries count as misses and are dropped."""
    entry = cache.get(key)
    if entry is None:
        return False, None
    value, expiry = entry
    if expiry <= _now():
        cache.pop(key, None)
        return False, None
    return True, value


def invalidate_user_locale(user_id) -> None:
    """Drop any cached user entry (positive, negative, or error) immediately."""
    key = str(user_id)
    _user_locale_cache.pop(key, None)
    _user_error_keys.discard(key)


def invalidate_guild_locale(guild_id) -> None:
    """Drop any cached guild entry (positive, negative, or error) immediately."""
    _guild_locale_cache.pop(str(guild_id), None)


def invalidate_guild_overrides(guild_id) -> None:
    """Drop cached string overrides for one guild (store + sync registry)."""
    gid = str(guild_id)
    _guild_override_cache.pop(gid, None)
    clear_guild_overrides(gid)


async def _fetch_user_locale(db, user_id: str) -> tuple[tuple[str, str] | None, bool]:
    """Return ``(entry, ok)``: entry is ``(locale, source)`` or None (no row).

    ``ok`` is False only when the value is unknown because the DB read
    failed (freshly or from the 60s error-negative cache); callers must
    not auto-record in that case.
    """
    hit, value = _cache_lookup(_user_locale_cache, user_id)
    if hit:
        if value is None and user_id in _user_error_keys:
            return None, False
        return value, True
    try:
        entry = await db.get_user_locale(user_id)
    except Exception as exc:
        log.warning("i18n_store: user locale lookup failed for %s: %s", user_id, exc)
        _user_locale_cache[user_id] = (None, _now() + ERROR_TTL)
        _user_error_keys.add(user_id)
        return None, False
    _user_locale_cache[user_id] = (entry, _now() + USER_TTL)
    _user_error_keys.discard(user_id)
    return entry, True


async def _fetch_guild_locale(db, guild_id: str) -> tuple[str | None, bool]:
    """Return ``(default_locale_or_None, ok)`` with guild TTL / error caching."""
    hit, value = _cache_lookup(_guild_locale_cache, guild_id)
    if hit:
        return value, True
    try:
        entry = await db.get_guild_locale(guild_id)
    except Exception as exc:
        log.warning("i18n_store: guild locale lookup failed for %s: %s", guild_id, exc)
        _guild_locale_cache[guild_id] = (None, _now() + ERROR_TTL)
        return None, False
    _guild_locale_cache[guild_id] = (entry, _now() + GUILD_TTL)
    return entry, True


async def _maybe_auto_record(db, user_id: str, interaction, entry, fetch_ok: bool):
    """Persist ``interaction.locale`` as ``source='auto'`` when allowed.

    Allowed when there is no stored row, or the stored row is itself
    ``auto``. Protected sources (explicit/prompt/tour) and unknown rows
    (failed fetch) are left untouched. Unsupported interaction locales
    are never saved.
    """
    if not fetch_ok:
        return entry
    code = _supported_code(getattr(interaction, "locale", None))
    if code is None:
        return entry
    if entry is not None:
        stored_locale, source = entry
        if source in PROTECTED_SOURCES or source != "auto":
            return entry
        if _supported_code(stored_locale) == code:
            return entry
    try:
        await db.set_user_locale(user_id, code, "auto")
    except Exception as exc:
        log.warning("i18n_store: auto-record failed for %s: %s", user_id, exc)
        return entry
    invalidate_user_locale(user_id)
    _user_locale_cache[user_id] = ((code, "auto"), _now() + USER_TTL)
    return code, "auto"


async def resolve_locale(db, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale: user > guild default > ``en``.

    When ``interaction`` is given (slash), an auto-record attempt runs
    first (see module docstring); the recorded/current user value then
    heads the chain. Never raises for DB or locale problems.
    """
    if user_id is not None:
        uid = str(user_id)
        entry, fetch_ok = await _fetch_user_locale(db, uid)
        if interaction is not None:
            entry = await _maybe_auto_record(db, uid, interaction, entry, fetch_ok)
        if entry is not None:
            return normalize_locale(entry[0])
    if guild_id is not None:
        guild_locale, _ok = await _fetch_guild_locale(db, str(guild_id))
        if guild_locale:
            return normalize_locale(guild_locale)
    return DEFAULT_LOCALE


async def set_user_locale(db, user_id, locale, source: str = "explicit") -> str:
    """Persist a user locale through the DB layer and refresh the cache.

    Normalizes first; an unsupported locale is not saved and ``en`` is
    returned. Returns the locale that is now in effect for the user.
    """
    code = _supported_code(locale)
    if code is None:
        log.warning(
            "i18n_store: unsupported locale %r for user %s not saved; "
            "falling back to %r",
            locale, user_id, DEFAULT_LOCALE,
        )
        return DEFAULT_LOCALE
    uid = str(user_id)
    await db.set_user_locale(uid, code, str(source))
    invalidate_user_locale(uid)
    _user_locale_cache[uid] = ((code, str(source)), _now() + USER_TTL)
    return code


async def set_guild_locale(db, guild_id, locale) -> str:
    """Persist a guild default locale through the DB layer and refresh the cache.

    Normalizes first; an unsupported locale is not saved and ``en`` is
    returned. Returns the locale now stored as the guild default.
    """
    code = _supported_code(locale)
    if code is None:
        log.warning(
            "i18n_store: unsupported locale %r for guild %s not saved; "
            "falling back to %r",
            locale, guild_id, DEFAULT_LOCALE,
        )
        return DEFAULT_LOCALE
    gid = str(guild_id)
    await db.set_guild_locale(gid, code)
    invalidate_guild_locale(gid)
    _guild_locale_cache[gid] = (code, _now() + GUILD_TTL)
    return code


async def mark_locale_prompt_seen(db, user_id) -> None:
    """Mark the locale prompt as seen for a user (delegates to the DB layer)."""
    await db.mark_locale_prompt_seen(str(user_id))


async def delete_user_locale(db, user_id) -> None:
    """Delete a user's stored preference so the chain falls to the guild
    default (or ``en``). Invalidates the cache entry immediately."""
    uid = str(user_id)
    await db.execute("DELETE FROM user_preferences WHERE user_id = ?", uid)
    invalidate_user_locale(uid)


async def backfill_guild_locales(db, guild_ids, default_locale: str = "tr") -> int:
    """Insert ``default_locale`` for guilds that have no ``guild_preferences``
    row yet. ``INSERT OR IGNORE`` semantics: an existing row is never
    overwritten, so re-running after an admin picked a language is safe.
    Returns how many guild ids were processed. Cache entries for the
    touched guilds are invalidated so a preceding negative-cache entry
    (``None``) cannot shadow the freshly written default."""
    code = _supported_code(default_locale) or "tr"
    count = 0
    for guild_id in guild_ids:
        gid = str(guild_id)
        await db.execute(
            "INSERT OR IGNORE INTO guild_preferences "
            "(guild_id, default_locale) VALUES (?, ?)",
            gid, code,
        )
        invalidate_guild_locale(gid)
        count += 1
    return count


# --- Per-guild string overrides (GAP G16) ---------------------------------
# Async store layer over ``guild_string_overrides``. Reads are TTL-cached
# and mirrored into the synchronous ``core.i18n`` registry so ``t()`` can
# apply them without awaiting. Fail-open everywhere: a DB failure logs,
# negatively caches for ERROR_TTL, and leaves the guild on locale defaults.


def _clean_override_mapping(raw) -> dict[str, str]:
    """Keep only non-empty string pairs from a DB/cache mapping."""
    cleaned: dict[str, str] = {}
    if not raw:
        return cleaned
    items = raw.items() if isinstance(raw, dict) else []
    for key, text in items:
        if key is None or text is None:
            continue
        text_str = str(text)
        if text_str.strip():
            cleaned[str(key)] = text_str
    return cleaned


async def _fetch_guild_overrides(db, guild_id: str) -> dict[str, str]:
    """Fetch one guild's overrides (DB accessor, else raw SELECT).

    Mirrors ``fetch_welcome_settings``: the real ``core.database``
    accessor is used when present; otherwise a raw SELECT is tried
    (test fakes). Any failure yields ``{}`` (locale defaults).
    """
    getter = getattr(db, "get_guild_string_overrides", None)
    if callable(getter):
        raw = await getter(guild_id)
        if isinstance(raw, dict):
            return _clean_override_mapping(raw)
        return {}
    rows = await db.fetchall(
        "SELECT string_key, text FROM guild_string_overrides WHERE guild_id = ?",
        guild_id,
    )
    mapping: dict[str, str] = {}
    for row in rows or []:
        try:
            key, text = row["string_key"], row["text"]
        except (KeyError, IndexError, TypeError):
            key, text = row[0], row[1]
        if key is not None and text is not None and str(text).strip():
            mapping[str(key)] = str(text)
    return mapping


async def refresh_guild_overrides(db, guild_id) -> dict[str, str]:
    """(Re)load one guild's overrides into both caches; return the mapping.

    A cache hit inside OVERRIDE_TTL is served without a DB read. On DB
    error the guild is negatively cached for ERROR_TTL and the sync
    registry is cleared, so ``t()`` falls back to locale defaults.
    Never raises.
    """
    gid = str(guild_id)
    hit, value = _cache_lookup(_guild_override_cache, gid)
    if hit:
        mapping = value or {}
        set_guild_overrides(gid, mapping)
        return dict(mapping)
    if db is None:
        set_guild_overrides(gid, {})
        return {}
    try:
        mapping = _clean_override_mapping(await _fetch_guild_overrides(db, gid))
    except Exception as exc:
        log.warning("i18n_store: guild override lookup failed for %s: %s", gid, exc)
        _guild_override_cache[gid] = (None, _now() + ERROR_TTL)
        set_guild_overrides(gid, {})
        return {}
    _guild_override_cache[gid] = (dict(mapping), _now() + OVERRIDE_TTL)
    set_guild_overrides(gid, mapping)
    return dict(mapping)


async def get_guild_overrides(db, guild_id) -> dict[str, str]:
    """Return the guild's cached/fresh override mapping (never raises)."""
    return await refresh_guild_overrides(db, guild_id)


def _validate_override(key: str, text: str) -> str:
    """Validate one override write; return the cleaned text to store."""
    if key not in OVERRIDABLE_KEY_SET:
        raise ValueError(f"string key {key!r} is not overridable")
    cleaned = str(text).strip() if text is not None else ""
    if len(cleaned) > MAX_OVERRIDE_LENGTH:
        raise ValueError(
            f"override text exceeds {MAX_OVERRIDE_LENGTH} characters"
        )
    return cleaned


async def set_guild_string_override(db, guild_id, key: str, text: str) -> dict[str, str]:
    """Persist one override (blank text deletes it) and refresh caches.

    Only curated keys (``core.string_overrides.OVERRIDABLE_KEYS``) are
    accepted; other keys and overlong text raise ``ValueError`` before
    any DB write. Returns the guild's resulting override mapping.
    """
    cleaned = _validate_override(str(key), text)
    gid = str(guild_id)
    if cleaned:
        setter = getattr(db, "set_guild_string_override", None)
        if callable(setter):
            await setter(gid, str(key), cleaned)
        else:
            await db.execute(
                "INSERT OR REPLACE INTO guild_string_overrides "
                "(guild_id, string_key, text, updated_at) VALUES (?, ?, ?, SYSTIMESTAMP)",
                gid, str(key), cleaned,
            )
    else:
        await delete_guild_string_override(db, gid, str(key))
        return await get_guild_overrides(db, gid)
    invalidate_guild_overrides(gid)
    return await refresh_guild_overrides(db, gid)


async def delete_guild_string_override(db, guild_id, key: str) -> None:
    """Delete one override row and refresh the guild's caches."""
    if str(key) not in OVERRIDABLE_KEY_SET:
        raise ValueError(f"string key {key!r} is not overridable")
    gid = str(guild_id)
    deleter = getattr(db, "delete_guild_string_override", None)
    if callable(deleter):
        await deleter(gid, str(key))
    else:
        await db.execute(
            "DELETE FROM guild_string_overrides WHERE guild_id = ? AND string_key = ?",
            gid, str(key),
        )
    invalidate_guild_overrides(gid)
