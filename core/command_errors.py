"""core/command_errors.py — Central command-error formatter (UX-B).

Rule: users never see raw exception/traceback text (``str(error)``).
Every error becomes an embed with a polite localized explanation +
(when known) a usage example + a ❓ help button. The raw error goes
only to the caller's log.

Usage:
    from core.command_errors import build_error_message, unwrap_error
    embed, view, kind = build_error_message(ctx, error)
    await ctx.send(embed=embed, view=view)
"""
from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from core.checks import CommandDisabled, CommandNotAllowed
from core.i18n import has_key, normalize_locale, plural, t as _t

# Legacy default: direct callers (and the pre-i18n test suite) expect the
# Turkish texts this module always produced. The bot's error handlers
# resolve the real locale and pass it explicitly.
DEFAULT_ERROR_LOCALE = "tr"

__all__ = [
    "unwrap_error",
    "is_db_error",
    "format_retry_after",
    "usage_example",
    "classify_error",
    "build_error_message",
    "HelpButtonView",
    "EXPECTED_KINDS",
]

# Error kinds counted as user errors: callers must not log these with
# log.exception, at most a warning; the user gets an embed.
EXPECTED_KINDS = {
    "not_found",
    "disabled",
    "not_allowed",
    "not_owner",
    "cooldown",
    "missing_permissions",
    "bot_missing_permissions",
    "member_not_found",
    "missing_argument",
    "bad_argument",
    "check_failure",
    "forbidden",
}

_DB_MODULES = {"oracledb", "sqlite3", "cx_Oracle", "asyncpg", "aiosqlite", "aiomysql"}
_DB_TYPE_NAMES = {"DatabaseError", "OperationalError", "InterfaceError"}


def unwrap_error(error):
    """Unwrap a CommandInvokeError (prefix + app_commands) chain."""
    seen = set()
    while isinstance(
        error, (commands.CommandInvokeError, app_commands.CommandInvokeError)
    ):
        original = getattr(error, "original", None)
        if original is None or id(error) in seen:
            break
        seen.add(id(error))
        error = original
    return error


def is_db_error(error) -> bool:
    """Is this error a database access error? (by module/class name, ignoring the message)"""
    err = unwrap_error(error)
    module = (type(err).__module__ or "").split(".")[0]
    if module in _DB_MODULES:
        return True
    return type(err).__name__ in _DB_TYPE_NAMES and module != "builtins"


def _loc(locale) -> str:
    return normalize_locale(locale) if locale else DEFAULT_ERROR_LOCALE


def format_retry_after(seconds, locale=None) -> str:
    loc = _loc(locale)
    try:
        total = int(round(float(seconds)))
    except (TypeError, ValueError):
        return _t("errors.duration_few_seconds", loc)
    if total < 1:
        return _t("errors.duration_less_than_second", loc)
    if total < 60:
        return plural("errors.duration_seconds", total, loc)
    minutes, secs = divmod(total, 60)
    if secs:
        # Compose from the two pluralized fragments: the combined
        # duration_minutes_seconds template cannot pick a singular/plural
        # form per fragment (e.g. EN "1 minute 1 second"). All four
        # locales use minutes-then-seconds order, so joining is safe.
        return (
            f"{plural('errors.duration_minutes', minutes, loc, minutes=minutes)} "
            f"{plural('errors.duration_seconds', secs, loc)}"
        )
    return plural("errors.duration_minutes", minutes, loc, minutes=minutes)


class HelpButtonView(discord.ui.View):
    """❓ Usage-example button: on click shows the usage example/hint ephemerally.

    FIX-EMU-A2: the label promises exactly what the click does — it
    shows the usage example, it does not open a help panel.
    """

    def __init__(self, help_text: str, timeout: float = 60, owner_id=None, locale=None):
        super().__init__(timeout=timeout)
        self.help_text = help_text
        self.owner_id = owner_id
        self.locale = _loc(locale)
        self._stop_on_click = True
        # The decorator label is only a placeholder; always re-label
        # from the catalog in the resolved locale.
        if self.children:
            _btn = self.children[0]
            if getattr(_btn, "label", None) is not None:
                _btn.label = _t("errors.help_button", self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # UX-I: only the user who got the error may open the help; otherwise
        # a third party could press the button on a public prefix error
        # embed and stop() the view (same pattern as UX-A "Try").
        if self.owner_id is None:
            return True
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                _t("errors.help_button_owner_only", self.locale), ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="❓ Example usage", style=discord.ButtonStyle.secondary)
    async def _help_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if interaction.response.is_done():
                await interaction.followup.send(self.help_text, ephemeral=True)
            else:
                await interaction.response.send_message(self.help_text, ephemeral=True)
        except discord.HTTPException:
            pass
        self.stop()


def _command_of(ctx):
    """Get the command object from ctx (Context or Interaction)."""
    if ctx is None:
        return None
    cmd = getattr(ctx, "command", None)
    return cmd


def _is_interaction(ctx) -> bool:
    return isinstance(ctx, discord.Interaction)


def usage_example(ctx, command=None) -> str | None:
    """Usage-example text for a command (e.g. '`f.kick <member> [reason]`').

    Returns None when it cannot be produced; the caller falls back to
    the `f.help` hint.
    """
    cmd = command if command is not None else _command_of(ctx)
    if cmd is None:
        return None
    qname = (
        getattr(cmd, "qualified_name", None)
        or getattr(cmd, "name", None)
        or getattr(cmd, "root_parent", None)
    )
    if hasattr(qname, "qualified_name"):
        qname = qname.qualified_name
    if not qname:
        return None

    prefix = "/" if _is_interaction(ctx) else (getattr(ctx, "prefix", None) or "f.")
    parts = []
    params = getattr(cmd, "params", None)
    if isinstance(params, dict):
        for pname, param in params.items():
            required = bool(getattr(param, "required", True))
            parts.append(f"<{pname}>" if required else f"[{pname}]")
    else:
        for param in getattr(cmd, "parameters", []) or []:
            pname = getattr(param, "name", None)
            if not pname:
                continue
            required = bool(getattr(param, "required", True))
            parts.append(f"<{pname}>" if required else f"[{pname}]")
    suffix = (" " + " ".join(parts)) if parts else ""
    return f"`{prefix}{qname}{suffix}`"


def _help_hint(ctx, command=None, locale=None) -> str:
    loc = _loc(locale)
    cmd = command if command is not None else _command_of(ctx)
    qname = None
    if cmd is not None:
        qname = getattr(cmd, "qualified_name", None) or getattr(cmd, "name", None)
    prefix = "/" if _is_interaction(ctx) else (getattr(ctx, "prefix", None) or "f.")
    if _is_interaction(ctx):
        return _t("errors.help_hint_slash", loc)
    if qname:
        return _t("errors.help_hint_command", loc, prefix=prefix, command=qname)
    return _t("errors.help_hint_generic", loc, prefix=prefix)


def _perm_label(perm: str, loc: str) -> str:
    """Convert a Discord permission flag to a readable localized label (E13).

    For unknown/new flags, humanizes the raw name instead of printing
    the key (`kick_members` -> `Kick Members`).
    """
    key = f"errors.permissions.{perm}"
    if has_key(key, loc) or has_key(key, "en"):
        return _t(key, loc)
    return str(perm).replace("_", " ").title()


def _perm_labels(perms, loc: str) -> str:
    labels = [_perm_label(str(p), loc) for p in (perms or [])]
    return ", ".join(f"`{label}`" for label in labels)


def _keyed_body(err, loc, fallback_key):
    """Render a key-carrying check failure (handler prints t(key, locale))."""
    key = getattr(err, "key", None)
    params = getattr(err, "params", None) or {}
    if key:
        return _t(key, loc, **params)
    return _t(fallback_key, loc)


def _keyed_title(err, loc, fallback_key):
    """Title sibling of `_keyed_body` (FIX-EMU-A2).

    When the carried key ends in `_body` and its `_title` counterpart
    exists (e.g. `economy.cog_banned_body` -> `economy.cog_banned_title`),
    the title comes from that key; otherwise the branch fallback title
    is kept, so existing keys without a title pair are unchanged.
    """
    key = getattr(err, "key", None)
    params = getattr(err, "params", None) or {}
    if key and key.endswith("_body"):
        title_key = key[: -len("_body")] + "_title"
        if has_key(title_key, loc) or has_key(title_key, "en"):
            return _t(title_key, loc, **params)
    return _t(fallback_key, loc)


def _converter_type_names(err) -> list:
    """Readable converter type names for a conversion failure (Role, Member, ...)."""
    raw = getattr(err, "converters", None)
    if not raw:
        converter = getattr(err, "converter", None)
        raw = [converter] if converter is not None else []
    names = []
    for converter in raw or []:
        name = getattr(converter, "__name__", None) or str(converter)
        if name.endswith("Converter"):
            name = name[: -len("Converter")]
        if name and name not in names:
            names.append(name)
    return names


def _bad_argument_body(err, loc) -> str:
    """bad_argument body plus an argument hint when the failed parameter is known.

    The hint names the parameter and the converter types that were tried
    (e.g. a Role|Member|User union); raw error text is never included.
    """
    body = _t("errors.bad_argument_body", loc)
    param = getattr(err, "param", None)
    pname = getattr(param, "name", None)
    expected = _converter_type_names(err)
    if pname and expected:
        joined = ", ".join(f"`{name}`" for name in expected)
        body += f"\n{_t('errors.bad_argument_hint', loc, param=pname, expected=joined)}"
    return body


def classify_error(ctx, error, locale=None):
    """(kind, title, description) — description'a ham hata metni ASLA girmez."""
    loc = _loc(locale)
    err = unwrap_error(error)
    usage = usage_example(ctx)
    usage_line = f"\n\n{_t('errors.usage_example_label', loc)} {usage}" if usage else ""
    hint_line = f"\n{_help_hint(ctx, locale=loc)}"

    # Order matters: CommandDisabled/CommandNotAllowed, NotOwner,
    # MissingPermissions and MemberNotFound are CheckFailure/BadArgument subclasses.
    if isinstance(err, (commands.CommandNotFound, app_commands.CommandNotFound)):
        return (
            "not_found",
            _t("errors.not_found_title", loc),
            _t("errors.not_found_body", loc) + hint_line,
        )
    if isinstance(err, CommandDisabled):
        return (
            "disabled",
            _keyed_title(err, loc, "errors.command_disabled_title"),
            _keyed_body(err, loc, "errors.command_disabled_body") + hint_line,
        )
    if isinstance(err, CommandNotAllowed):
        return (
            "not_allowed",
            _keyed_title(err, loc, "errors.not_allowed_title"),
            _keyed_body(err, loc, "errors.not_allowed_body") + hint_line,
        )
    if isinstance(err, commands.NotOwner):
        return (
            "not_owner",
            _t("errors.not_owner_title", loc),
            _t("errors.not_owner_body", loc) + hint_line,
        )
    if isinstance(
        err, (commands.CommandOnCooldown, app_commands.CommandOnCooldown)
    ):
        wait = format_retry_after(getattr(err, "retry_after", None), locale=loc)
        return (
            "cooldown",
            _t("errors.cooldown_title", loc),
            _t("errors.cooldown_body", loc, wait=wait) + hint_line,
        )
    if isinstance(
        err, (commands.BotMissingPermissions,)
    ):
        missing = (
            _perm_labels(getattr(err, "missing_permissions", None), loc)
            or _t("errors.generic_permissions", loc)
        )
        return (
            "bot_missing_permissions",
            _t("errors.bot_missing_permissions_title", loc),
            _t("errors.bot_missing_body_full", loc, perms=missing) + hint_line,
        )
    if isinstance(
        err, (commands.MissingPermissions, app_commands.MissingPermissions)
    ):
        missing = (
            _perm_labels(getattr(err, "missing_permissions", None), loc)
            or _t("errors.generic_permissions", loc)
        )
        body = _t("errors.missing_permissions_body", loc, perms=missing)
        hint_key = "errors.missing_permissions_hint"
        if has_key(hint_key, loc) or has_key(hint_key, "en"):
            body += f"\n{_t(hint_key, loc)}"
        return (
            "missing_permissions",
            _t("errors.not_allowed_title", loc),
            body + hint_line,
        )
    if isinstance(err, commands.MemberNotFound):
        return (
            "member_not_found",
            _t("errors.member_not_found_title", loc),
            _t("errors.member_not_found_body_full", loc)
            + usage_line
            + hint_line,
        )
    if isinstance(err, commands.MissingRequiredArgument):
        param = getattr(err, "param", None)
        pname = getattr(param, "name", None) or (str(param) if param else _t("errors.generic_argument", loc))
        return (
            "missing_argument",
            _t("errors.missing_argument_title", loc),
            _t("errors.missing_argument_body", loc, param=pname)
            + usage_line
            + hint_line,
        )
    # Converter failures are user input errors, not unexpected faults:
    # BadUnionArgument is a UserInputError sibling (not a BadArgument) and
    # ConversionError wraps the failing converter plus its root cause.
    # Both classify as bad_argument (already in EXPECTED_KINDS, so the
    # handlers do not log them at ERROR level).
    if isinstance(err, (commands.BadUnionArgument, commands.ConversionError)):
        return (
            "bad_argument",
            _t("errors.bad_argument_title", loc),
            _bad_argument_body(err, loc)
            + usage_line
            + hint_line,
        )
    if isinstance(err, commands.BadArgument):
        return (
            "bad_argument",
            _t("errors.bad_argument_title", loc),
            _bad_argument_body(err, loc)
            + usage_line
            + hint_line,
        )
    if isinstance(err, discord.Forbidden):
        return (
            "forbidden",
            _t("errors.forbidden_title", loc),
            _t("errors.forbidden_body", loc),
        )
    if is_db_error(err):
        return (
            "db_error",
            _t("errors.db_error_title", loc),
            _t("errors.db_error_body", loc) + hint_line,
        )
    if isinstance(err, (commands.CheckFailure, app_commands.CheckFailure)):
        return (
            "check_failure",
            _t("errors.check_failure_title", loc),
            _t("errors.check_failure_body", loc) + hint_line,
        )
    return (
        "unexpected",
        _t("errors.unexpected_title", loc),
        _t("errors.unexpected_body", loc) + hint_line,
    )


def build_error_message(ctx, error, locale=None):
    """Produce (embed, view, kind). The embed never contains raw error text."""
    loc = _loc(locale)
    kind, title, description = classify_error(ctx, error, locale=loc)
    color = discord.Color.orange() if kind in {"cooldown", "disabled", "db_error"} else discord.Color.red()
    embed = discord.Embed(title=title, description=description, color=color)
    usage = usage_example(ctx)
    if usage:
        help_text = (
            f"{_t('errors.usage_example_label', loc)} {usage}\n\n{_help_hint(ctx, locale=loc)}\n\n"
            + _t("errors.help_all_commands", loc)
        )
    else:
        help_text = _help_hint(ctx, locale=loc)
    # UX-I: the help button belongs to whoever received the error (Context.author / Interaction.user).
    _actor = getattr(ctx, "author", None) or getattr(ctx, "user", None)
    owner_id = getattr(_actor, "id", None)
    return embed, HelpButtonView(help_text, owner_id=owner_id, locale=loc), kind
