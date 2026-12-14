"""Privacy-safe intent-gap counters for AI Phase 0 (no model calls).

Only normalized command tokens and catalog command names are ever
counted. Raw message content, argument values, mentions, e-mail
addresses, URLs and long digit runs (user/channel IDs) never leave
this module: they are masked to fixed buckets before storage.
"""

from __future__ import annotations

import inspect
import logging
import re

log = logging.getLogger(__name__)

KIND_UNKNOWN_COMMAND = "unknown_command"
KIND_HELP_HIT = "help_hit"
KIND_HELP_MISS = "help_miss"
KIND_INVALID_ARGUMENT = "invalid_argument"

METRIC_KINDS = frozenset(
    {
        KIND_UNKNOWN_COMMAND,
        KIND_HELP_HIT,
        KIND_HELP_MISS,
        KIND_INVALID_ARGUMENT,
    }
)

_MAX_TOKEN_LEN = 48
_MAX_KEY_LEN = 160
_LONG_DIGITS = re.compile(r"\d{4,}")
_TOKEN_JUNK = re.compile(r"[^\w-]", re.UNICODE)


def normalize_intent_token(raw) -> str | None:
    """Return a storage-safe bucket for a single typed token, or None.

    The first whitespace-separated token is taken, lower-cased and
    stripped of punctuation. Mentions/e-mails collapse to
    ``"mention"``, URLs to ``"url"``, pure or digit-heavy tokens to
    ``"id"``; digit runs of 4+ inside a word become ``"#"``. Nothing
    beyond the first token is ever returned.
    """
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    lowered = text.lower()
    if "://" in lowered or lowered.startswith("www."):
        return "url"
    first = lowered.split()[0]
    if "@" in first or first.startswith("<@") or first.startswith("<#"):
        return "mention"
    token = _TOKEN_JUNK.sub("", first)
    if not token:
        return None
    token = _LONG_DIGITS.sub("#", token)
    if not any(ch.isalpha() for ch in token):
        return "id"
    return token[:_MAX_TOKEN_LEN]


def normalize_help_query(raw) -> str | None:
    """Normalize a help search string (first token only, never the rest)."""
    return normalize_intent_token(raw)


def help_hit_key(qualified_name) -> str | None:
    """Storage key for a resolved help page: its catalog command path."""
    if not qualified_name:
        return "bot_help"
    parts = []
    for part in str(qualified_name).split():
        token = normalize_intent_token(part)
        if token:
            parts.append(token)
    return " ".join(parts)[:_MAX_KEY_LEN] or "bot_help"


def invalid_argument_key(qualified_name, kind) -> str | None:
    """Storage key for an invalid-argument repeat: command path + kind.

    Argument values are never included; ``kind`` is the classifier
    kind (``missing_argument`` / ``bad_argument``) only.
    """
    if kind not in ("missing_argument", "bad_argument"):
        return None
    base = help_hit_key(qualified_name)
    if not base:
        return None
    return f"{base}:{kind}"[:_MAX_KEY_LEN]


def extract_unknown_token(ctx) -> str | None:
    """Normalized first token of an unknown-command attempt from ctx.

    Prefers ``ctx.invoked_with`` (already a single token); falls back
    to the first token after the prefix in the raw message content.
    The remainder of the message is never read into the result.
    """
    invoked = getattr(ctx, "invoked_with", None)
    if invoked:
        return normalize_intent_token(invoked)
    message = getattr(ctx, "message", None)
    content = getattr(message, "content", "") or ""
    prefix = getattr(ctx, "prefix", None) or "f."
    if content.startswith(prefix):
        content = content[len(prefix):]
    return normalize_intent_token(content)


def qualified_command_name(command) -> str | None:
    """Catalog qualified name of a command object, or None."""
    if command is None:
        return None
    return (
        getattr(command, "qualified_name", None)
        or getattr(command, "name", None)
        or (str(command) if str(command) else None)
    )


async def record_intent_metric(bot, kind, key) -> bool:
    """Best-effort counter increment; never raises, never blocks callers.

    Legacy/fake DB objects without ``record_intent_metric`` stay
    inert. Any failure is logged and reported as False so the error
    and help flows that call this keep their existing behavior.
    """
    if kind not in METRIC_KINDS or not key:
        return False
    db = getattr(bot, "db", None)
    recorder = getattr(db, "record_intent_metric", None)
    if recorder is None or not inspect.iscoroutinefunction(recorder):
        return False
    try:
        await recorder(kind, key)
        return True
    except Exception:
        log.exception("Intent metric recording failed (kind=%s)", kind)
        return False
