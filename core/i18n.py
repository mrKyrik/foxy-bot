"""Pure i18n core: locale normalization, key lookup, and interpolation.

This module is deliberately DB-free (see docs/night-shift/i18n-research/
01-mimari.md §3): it only loads the JSON locale files under ``locales/``,
resolves dotted keys with an ``en`` fallback, and fills ``{param}``
placeholders. Persisting user/guild language preferences is the job of a
separate store layer; cogs just pass a resolved locale into :func:`t`.

Contract:
- ``t()`` never raises for a missing key or a missing parameter. A missing
  key falls back locale -> ``en`` -> the key itself; a missing parameter
  stays in the text as ``{param}``. Both log one warning per key.
- ``en.json`` is the source language. New keys are added there first.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import discord

log = logging.getLogger(__name__)

SUPPORTED_LOCALES = ("en", "tr", "de", "fr", "es")
DEFAULT_LOCALE = "en"
PLACEHOLDER = re.compile(r"\{(\w+)\}")

_LOCALES_DIR = Path(__file__).resolve().parent.parent / "locales"

# Flat dotted-key catalogs: locale code -> {dotted key: text}.
_LOCALES: dict[str, dict[str, str]] = {}
_warned_missing_keys: set[tuple[str, str]] = set()
_warned_missing_params: set[tuple[str, str]] = set()

# Per-guild string overrides (GAP G16): guild_id -> {dotted key: text}.
# This registry is deliberately plain in-memory state: ``t()`` stays
# synchronous and DB-free, and the async store layer
# (``core.i18n_store``) fills/refreshes these entries from the
# ``guild_string_overrides`` table. A guild with no entry here (or an
# empty mapping) resolves exactly like a guild that never opted in.
_GUILD_OVERRIDES: dict[str, dict[str, str]] = {}


def set_guild_overrides(guild_id, mapping: dict[str, str] | None) -> None:
    """Replace the cached override mapping for one guild (copy stored).

    ``None`` or an empty mapping clears the guild's entry, so lookups
    fall back to the locale catalog exactly as before.
    """
    gid = str(guild_id)
    cleaned = {
        str(key): str(text)
        for key, text in (mapping or {}).items()
        if text is not None and str(text) != ""
    }
    if cleaned:
        _GUILD_OVERRIDES[gid] = cleaned
    else:
        _GUILD_OVERRIDES.pop(gid, None)


def get_guild_override(guild_id, key: str) -> str | None:
    """Return the cached guild override text for ``key``, or None."""
    if guild_id is None:
        return None
    return _GUILD_OVERRIDES.get(str(guild_id), {}).get(key)


def clear_guild_overrides(guild_id=None) -> None:
    """Drop cached overrides for one guild, or for every guild."""
    if guild_id is None:
        _GUILD_OVERRIDES.clear()
    else:
        _GUILD_OVERRIDES.pop(str(guild_id), None)


def _flatten(node: object, prefix: str = "") -> dict[str, str]:
    """Flatten nested JSON dicts into dotted keys; keep only string leaves."""
    flat: dict[str, str] = {}
    if isinstance(node, dict):
        for key, value in node.items():
            dotted = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(value, dict):
                flat.update(_flatten(value, dotted))
            elif isinstance(value, str):
                flat[dotted] = value
            else:
                log.warning("i18n: ignoring non-string value for key %s", dotted)
    return flat


def _load_locale_file(locale: str) -> dict[str, str]:
    path = _LOCALES_DIR / f"{locale}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        log.error("i18n: locale file not found: %s", path)
        return {}
    except (OSError, ValueError) as exc:  # ValueError covers JSONDecodeError
        log.error("i18n: could not load locale file %s: %s", path, exc)
        return {}
    return _flatten(data)


def reload_locales() -> None:
    """(Re)read every supported locale file into memory and reset warnings."""
    _LOCALES.clear()
    for locale in SUPPORTED_LOCALES:
        _LOCALES[locale] = _load_locale_file(locale)
    _warned_missing_keys.clear()
    _warned_missing_params.clear()


def normalize_locale(raw: str | discord.Locale | None) -> str:
    """Reduce a raw locale to a supported primary language code.

    Takes the part before ``-``/``_`` (``en-US`` -> ``en``, ``tr-TR`` ->
    ``tr``, ``de-DE`` -> ``de``, ``fr-FR`` -> ``fr``, ``es-ES`` -> ``es``). Accepts plain strings and ``discord.Locale`` enum members
    (anything exposing a string ``.value`` or ``str()``). Unsupported or
    empty values fall back to :data:`DEFAULT_LOCALE`.
    """
    if raw is None:
        return DEFAULT_LOCALE
    value = getattr(raw, "value", raw)
    code = str(value).strip().lower()
    code = re.split(r"[-_]", code, maxsplit=1)[0].strip()
    return code if code in SUPPORTED_LOCALES else DEFAULT_LOCALE


def _warn_missing_key(key: str, locale: str) -> None:
    marker = (key, locale)
    if marker not in _warned_missing_keys:
        _warned_missing_keys.add(marker)
        log.warning("i18n: missing key %r for locale %r", key, locale)


def _warn_missing_param(key: str, param: str) -> None:
    marker = (key, param)
    if marker not in _warned_missing_params:
        _warned_missing_params.add(marker)
        log.warning("i18n: missing parameter %r for key %r", param, key)


def _interpolate(text: str, key: str, params: dict) -> str:
    def replace(match: re.Match) -> str:
        name = match.group(1)
        if name in params:
            return str(params[name])
        _warn_missing_param(key, name)
        return match.group(0)

    return PLACEHOLDER.sub(replace, text)


def _resolve(candidates: list[str], locales: list[str]) -> str | None:
    for locale in locales:
        catalog = _LOCALES.get(locale, {})
        for candidate in candidates:
            text = catalog.get(candidate)
            if text is not None:
                return text
    return None


def t(key: str, locale: str | discord.Locale | None = None, *, guild_id=None, **params) -> str:
    """Translate ``key`` for ``locale`` with ``{param}`` interpolation.

    Fallback chain: requested locale -> ``en`` -> the key itself. A gap in
    the requested locale silently uses ``en``; only a key missing everywhere
    logs a (one-time) warning and returns itself. Missing parameters stay
    in the output as ``{param}`` and also warn once per key/parameter.

    When ``guild_id`` is given and that guild has a cached string
    override for ``key`` (see :func:`set_guild_overrides`), the override
    text wins over every locale and is interpolated with the same
    parameters. Guilds without an override resolve exactly as before.
    """
    loc = normalize_locale(locale)
    override = get_guild_override(guild_id, key) if guild_id is not None else None
    if override is not None:
        return _interpolate(override, key, params)
    text = _resolve([key], [loc, DEFAULT_LOCALE])
    if text is None:
        _warn_missing_key(key, loc)
        return key
    return _interpolate(text, key, params)


def _plural_candidate(key: str, count: int, locale: str) -> str:
    if locale == "tr":
        return key
    return f"{key}_one" if count == 1 else f"{key}_other"


def plural(key: str, count: int, locale: str | discord.Locale | None = None, **params) -> str:
    """Translate a countable message.

    Turkish has a single form (the base key); English selects ``key_one``
    for ``count == 1`` and ``key_other`` otherwise. If the selected form is
    missing, the other locale's form and then the base key are tried before
    giving up and returning ``key`` itself. ``{count}`` is available as a
    parameter unless the caller passes an explicit ``count``.
    """
    loc = normalize_locale(locale)
    candidates = list(
        dict.fromkeys(
            [
                _plural_candidate(key, count, loc),
                _plural_candidate(key, count, DEFAULT_LOCALE),
                key,
            ]
        )
    )
    params.setdefault("count", count)
    text = _resolve(candidates, [loc, DEFAULT_LOCALE])
    if text is None:
        _warn_missing_key(key, loc)
        return key
    return _interpolate(text, key, params)


def has_key(key: str, locale: str | discord.Locale | None) -> bool:
    """Return True if ``key`` exists in exactly ``locale`` (no fallback)."""
    loc = normalize_locale(locale)
    return key in _LOCALES.get(loc, {})


reload_locales()
