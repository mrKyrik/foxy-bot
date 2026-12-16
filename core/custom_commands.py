"""Custom commands (GAP G14), first slice: static prefix replies.

A guild admin defines a trigger word and a fixed response; typing
``f.<trigger>`` (the bot prefix, or a mention of the bot) makes the
bot send that response, optionally as an embed. Triggers are
prefix-only BY DESIGN: they are never registered as slash commands
(a trigger is just a word looked up in the guild's custom-command
table at message time), so there is no slash registration, no sync
step and no collision with the global slash budget.

Template variables (substituted at send time, before the mention
sanitiser — so a substituted name containing ``@everyone`` is still
neutralised):

- ``{user}`` — the invoking member as mention text (``<@id>``)
- ``{username}`` — the invoking member's display name
- ``{server}`` — the guild name
- ``{channel}`` — the invoking channel as mention text (``<#id>``)
- ``{args}`` — everything typed after the trigger word (``""`` when
  nothing follows it)

Unknown ``{placeholders}`` are left literal. The ``MAX_RESPONSE_CHARS``
cap is enforced again AFTER substitution (and sanitising), so a
short stored response that expands past the cap is truncated at the
cap instead of failing Discord's message limit.

Pinned rules
------------
- A trigger never shadows a built-in bot command: creators (the
  ``f.ozelkomut`` management commands and the dashboard API) must
  reject any name the bot already resolves (command name or alias,
  including ``help`` and the management group itself).
- Responses can never mass-ping: ``@everyone``/``@here`` are broken
  with a zero-width space at send time, and every send also carries
  ``AllowedMentions(everyone=False, users=False, roles=False)``.
- One documented length cap applies to the stored response text
  (``MAX_RESPONSE_CHARS``) for both plain and embed sends.
- Role gate: an empty required role means everyone may trigger; a
  set role means only members holding it (plus the guild owner) may.
  A denied trigger is silent — no reply, so a gated word cannot be
  used to spam the channel.
- Cooldown: one window per trigger, scoped per member (default) or
  per channel. Cooldown state is in-memory (a restart resets it);
  the configured seconds are stored in the DB row.

This module stays Discord-free: decisions take plain ids/strings so
the rules can be pinned without a gateway. The listener hook in
``main.py`` and the management cog resolve ids to objects.
"""
from __future__ import annotations

import logging
import re

log = logging.getLogger(__name__)

# Documented caps. The response cap is the plain-message cap; embed
# descriptions allow more on Discord, but one cap keeps the panel,
# the management commands and the DB column in agreement.
MAX_TRIGGER_CHARS = 32
MAX_RESPONSE_CHARS = 2000
MAX_COOLDOWN_SECONDS = 24 * 60 * 60
DEFAULT_COOLDOWN_SCOPE = "user"
COOLDOWN_SCOPES = ("user", "channel")

# Words that can never be triggers, whatever the bot resolves today:
# the management group (both spellings) and the English alias.
RESERVED_TRIGGERS = frozenset({"ozelkomut", "özelkomut", "customcommand", "customcommands"})

# A trigger is one word of letters (incl. Turkish), digits, "_" or "-".
_TRIGGER_RE = re.compile(r"^[^\W_][\w-]*$", re.UNICODE)
_MASS_MENTION_RE = re.compile(r"@(everyone|here)", re.IGNORECASE)
_ZWSP = "\u200b"

# Template variables substituted at send time (see module docstring).
# ``{args}`` is the remainder after the trigger word, captured by
# ``parse_invocation_with_args``.
TEMPLATE_VARIABLES = ("user", "username", "server", "channel", "args")
_TEMPLATE_RE = re.compile(r"\{(user|username|server|channel|args)\}")


def normalise_trigger(raw) -> str:
    """Return the bare trigger word for ``raw`` (``""`` when unusable).

    A leading bot prefix typed by the admin (``f.``, ``!`` or ``/``,
    possibly repeated) is stripped, surrounding whitespace removed
    and the word lower-cased, so panel input ``!Duyuru`` and message
    input ``f.duyuru`` land on the same stored key.
    """
    if not isinstance(raw, str):
        return ""
    word = raw.strip()
    changed = True
    while changed and word:
        changed = False
        lowered = word.lower()
        for prefix in ("f.", "!", "/"):
            if lowered.startswith(prefix) and len(word) > len(prefix):
                word = word[len(prefix):].strip()
                changed = True
                break
    return word.lower()


def validate_trigger(raw) -> tuple:
    """Validate a proposed trigger; return ``(ok, normalised, reason)``.

    Reasons: ``ok``, ``empty``, ``too_long``, ``bad_chars``,
    ``reserved``. Built-in collision is NOT decided here — only the
    caller holding the bot can resolve names/aliases.
    """
    word = normalise_trigger(raw)
    if not word:
        return False, word, "empty"
    if len(word) > MAX_TRIGGER_CHARS:
        return False, word, "too_long"
    if not _TRIGGER_RE.match(word):
        return False, word, "bad_chars"
    if word in RESERVED_TRIGGERS:
        return False, word, "reserved"
    return True, word, "ok"


def validate_response(text, *, use_embed=False) -> tuple:
    """Validate a proposed response; return ``(ok, reason)``.

    Reasons: ``ok``, ``empty``, ``too_long``. ``use_embed`` does not
    change the cap (one documented cap, see module docstring).
    """
    if not isinstance(text, str) or not text.strip():
        return False, "empty"
    if len(text) > MAX_RESPONSE_CHARS:
        return False, "too_long"
    return True, "ok"


def validate_cooldown(value) -> tuple:
    """Return ``(seconds, ok)`` for a proposed cooldown value."""
    try:
        seconds = int(value)
    except (TypeError, ValueError):
        return 0, False
    if seconds < 0 or seconds > MAX_COOLDOWN_SECONDS:
        return 0, False
    return seconds, True


def normalise_scope(value) -> str:
    """Return a valid cooldown scope, defaulting to per-member."""
    scope = str(value or "").strip().lower()
    return scope if scope in COOLDOWN_SCOPES else DEFAULT_COOLDOWN_SCOPE


def sanitise_response(text) -> str:
    """Break mass mentions so ``@everyone``/``@here`` can never render.

    A zero-width space after the ``@`` keeps the text readable while
    guaranteeing Discord treats it as plain text. This is the first
    of two layers; the send site also passes an all-off
    ``AllowedMentions`` so user/role mention markup cannot ping
    either.
    """
    if not text:
        return ""
    return _MASS_MENTION_RE.sub(lambda m: "@" + _ZWSP + m.group(1), str(text))


def substitute_variables(text, *, user="", username="", server="", channel="", args="") -> str:
    """Replace the documented template variables in ``text``.

    Only ``TEMPLATE_VARIABLES`` are substituted; unknown
    ``{placeholders}`` stay literal. Missing/``None`` values become
    ``""``. This runs BEFORE ``sanitise_response`` at the send site,
    so ``@everyone``/``@here`` introduced by a substituted value
    (a display name, ``{args}``, ...) is still neutralised.
    """
    if not isinstance(text, str):
        text = "" if text is None else str(text)
    values = {
        "user": user, "username": username, "server": server,
        "channel": channel, "args": args,
    }
    return _TEMPLATE_RE.sub(
        lambda m: "" if values[m.group(1)] is None else str(values[m.group(1)]),
        text,
    )


def render_response_text(text, *, user="", username="", server="", channel="", args="",
                         max_chars=MAX_RESPONSE_CHARS) -> str:
    """Full send-time rendering: substitute, sanitise, then cap.

    The cap applies AFTER substitution (stored-text validation alone
    cannot see how far ``{args}``/names expand the message), so an
    expanded response is truncated to ``max_chars`` rather than
    exceeding Discord's plain-message limit.
    """
    rendered = sanitise_response(substitute_variables(
        text, user=user, username=username, server=server,
        channel=channel, args=args,
    ))
    if max_chars is not None and len(rendered) > int(max_chars):
        rendered = rendered[: int(max_chars)]
    return rendered


def parse_invocation_with_args(content, *, bot_id=None):
    """Return ``(trigger, args)`` a message invokes, or None.

    Same prefix/trigger rules as ``parse_invocation``; ``args`` is
    everything after the first word with surrounding whitespace
    stripped (``""`` when nothing follows). Capturing the remainder
    is one ``split(None, 1)`` on already-stripped text, for both the
    ``f.`` prefix and the bot-mention prefix.
    """
    if not isinstance(content, str) or not content:
        return None
    rest = None
    if content.startswith("f."):
        rest = content[2:]
    elif bot_id is not None:
        for mention in (f"<@{bot_id}>", f"<@!{bot_id}>"):
            if content.startswith(mention):
                rest = content[len(mention):]
                break
    if rest is None:
        return None
    rest = rest.strip()
    if not rest:
        return None
    parts = rest.split(None, 1)
    word = parts[0].lower()
    if not _TRIGGER_RE.match(word) or len(word) > MAX_TRIGGER_CHARS:
        return None
    args = parts[1].strip() if len(parts) > 1 else ""
    return word, args


def parse_invocation(content, *, bot_id=None):
    """Return the trigger word a message invokes, or None.

    Accepts the ``f.`` prefix and a bot mention prefix
    (``<@id>`` / ``<@!id>``), matching ``when_mentioned_or("f.")``.
    Anything after the first word is ignored here; use
    ``parse_invocation_with_args`` when the ``{args}`` remainder is
    needed.
    """
    parsed = parse_invocation_with_args(content, bot_id=bot_id)
    return parsed[0] if parsed is not None else None


def role_allowed(record, *, member_role_ids, is_guild_owner=False) -> bool:
    """Decide the role gate for one custom-command record.

    No required role -> everyone. A required role -> only holders
    of that role; the guild owner always passes (Discord owners do
    not implicitly hold every role object).
    """
    required = (record or {}).get("required_role_id")
    if not required:
        return True
    if is_guild_owner:
        return True
    return str(required) in {str(r) for r in (member_role_ids or ())}


def cooldown_key(record, *, guild_id, author_id, channel_id):
    """Return the in-memory cooldown key for this trigger + scope."""
    trigger = str((record or {}).get("trigger_name", ""))
    if normalise_scope((record or {}).get("cooldown_scope")) == "channel":
        return (str(guild_id), trigger, "channel", str(channel_id))
    return (str(guild_id), trigger, "user", str(author_id))


class CooldownTracker:
    """Fixed-window cooldowns with an injectable clock.

    ``check`` returns ``(allowed, remaining_seconds)``; only an
    allowed call stamps the window (a denied attempt never extends
    it). State is memory-only by design (see module docstring).
    """

    def __init__(self):
        self._stamps = {}

    def check(self, key, cooldown_seconds, now) -> tuple:
        cooldown = int(cooldown_seconds or 0)
        if cooldown <= 0:
            return True, 0
        last = self._stamps.get(key)
        if last is not None:
            remaining = cooldown - (float(now) - float(last))
            if remaining > 0:
                return False, remaining
        self._stamps[key] = float(now)
        if len(self._stamps) > 10000:  # bound growth: drop expired stamps
            cutoff = float(now) - MAX_COOLDOWN_SECONDS
            self._stamps = {k: v for k, v in self._stamps.items() if v >= cutoff}
        return True, 0

    def reset(self) -> None:
        self._stamps.clear()


def parse_row(row):
    """Normalise one DB row (dict or tuple) to a record dict, or None."""
    if row is None or isinstance(row, (str, bytes)):
        return None
    keys = (
        "trigger_name", "response_text", "use_embed", "cooldown_seconds",
        "cooldown_scope", "required_role_id",
    )
    try:
        if isinstance(row, dict):
            values = [row[k] for k in keys]
        else:
            values = [row[i] for i in range(len(keys))]
    except (KeyError, IndexError, TypeError):
        log.warning("custom commands: unparseable row %r skipped", row)
        return None
    trigger, response, use_embed, cooldown, scope, role_id = values
    if not trigger or response is None:
        return None
    try:
        cooldown_seconds = int(cooldown or 0)
    except (TypeError, ValueError):
        cooldown_seconds = 0
    return {
        "trigger_name": str(trigger),
        "response_text": str(response),
        "use_embed": bool(int(use_embed)) if use_embed is not None else False,
        "cooldown_seconds": max(0, cooldown_seconds),
        "cooldown_scope": normalise_scope(scope),
        "required_role_id": str(role_id) if role_id else None,
    }


def parse_rows(rows) -> list:
    """Normalise DB rows to records, skipping unparseable ones."""
    records = []
    for row in rows or ():
        record = parse_row(row)
        if record is not None:
            records.append(record)
    return records
