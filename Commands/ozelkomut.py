from __future__ import annotations
"""
Commands/ozelkomut.py
---------------------
Custom commands (GAP G14), first slice: static prefix replies.

``f.ozelkomut ekle <trigger> <response> | embed=... | cooldown=... |
scope=... | role=...`` defines a trigger word; afterwards typing
``f.<trigger>`` makes the bot send the fixed response (plain or as
an embed). Responses may use the send-time template variables
``{user} {username} {server} {channel} {args}`` (see
``core/custom_commands.py``); unknown placeholders stay literal.
``sil`` deletes a definition and ``liste`` shows them
all. The dashboard panel defines the same records through the web
API; both surfaces share the validators in ``core/custom_commands.py``.

Pinned behavior
---------------
- Management requires the Manage Server permission (guild only);
  every subcommand re-checks, including the bare group.
- Triggers are prefix-only by design: they are never registered as
  slash commands (see ``core/custom_commands.py``), so a trigger
  that collides with a built-in command name or alias is rejected
  here instead of being silently shadowed.
- Re-adding an existing trigger overwrites it and says so.
- The optional role gate accepts one role (empty = everyone) and
  rejects @everyone, managed and foreign-guild roles.
- Response text is capped (``MAX_RESPONSE_CHARS``); cooldown is
  0..86400 seconds scoped per member (default) or per channel.
- The panel is the primary definition surface; this cog is the
  in-Discord equivalent with `key=value` options after a `|`.
"""

import inspect
import logging

import discord
from discord.ext import commands

from core.custom_commands import (
    MAX_COOLDOWN_SECONDS,
    MAX_RESPONSE_CHARS,
    normalise_scope,
    validate_cooldown,
    validate_response,
    validate_trigger,
)
from core.i18n import t

log = logging.getLogger(__name__)

_LEGACY_DEFAULT_LOCALE = "tr"
_CATEGORY = "Genel Araçlar"

_TRUE_WORDS = {"1", "true", "yes", "evet", "ja", "oui", "y"}
_FALSE_WORDS = {"0", "false", "no", "hayır", "hayir", "nein", "non", "n"}
_SCOPE_WORDS = {
    "user": "user", "uye": "user", "üye": "user", "member": "user",
    "benutzer": "user", "utilisateur": "user", "membre": "user",
    "channel": "channel", "kanal": "channel", "chan": "channel",
    "salon": "channel",
}


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy fallback matches voiceroles.py."""
    db = getattr(bot, "db", None) if bot is not None else None
    getter = getattr(db, "get_user_locale", None) or getattr(db, "get_guild_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return _LEGACY_DEFAULT_LOCALE
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("custom commands: locale resolution failed; continuing in tr")
        return _LEGACY_DEFAULT_LOCALE


# ---------------------------------------------------------------------------
# Storage access: prefer Database accessors, fall back to plain SQL so
# partial test doubles (execute/fetchone/fetchall only) keep working.
# ---------------------------------------------------------------------------

_COLUMNS = (
    "trigger_name, response_text, use_embed, cooldown_seconds, "
    "cooldown_scope, required_role_id"
)


def _row_to_record(row):
    """Map one custom_commands row (dict or tuple) to a record dict."""
    if row is None:
        return None
    keys = (
        "trigger_name", "response_text", "use_embed", "cooldown_seconds",
        "cooldown_scope", "required_role_id",
    )
    record = {}
    for index, key in enumerate(keys):
        try:
            record[key] = row[key]
        except (KeyError, IndexError, TypeError):
            try:
                record[key] = row[index]
            except (IndexError, TypeError, KeyError):
                return None
    record["use_embed"] = bool(int(record["use_embed"])) if record["use_embed"] is not None else False
    try:
        record["cooldown_seconds"] = int(record["cooldown_seconds"] or 0)
    except (TypeError, ValueError):
        record["cooldown_seconds"] = 0
    record["required_role_id"] = str(record["required_role_id"]) if record["required_role_id"] else None
    return record


async def _get_all(db, guild_id):
    """Return every custom-command record of the guild."""
    getter = getattr(db, "get_custom_commands", None)
    if getter is not None and inspect.iscoroutinefunction(getter):
        rows = await getter(guild_id)
        records = []
        for row in rows or ():
            record = row if isinstance(row, dict) else _row_to_record(row)
            if record is not None:
                records.append(record)
        return records
    rows = await db.fetchall(
        f"SELECT {_COLUMNS} FROM custom_commands "
        "WHERE guild_id = ? ORDER BY trigger_name",
        str(guild_id),
    )
    return [r for r in (_row_to_record(row) for row in rows or ()) if r]


async def _set_record(db, guild_id, record, created_by):
    """Store a record; True when newly created, False when overwritten."""
    setter = getattr(db, "set_custom_command", None)
    if setter is not None and inspect.iscoroutinefunction(setter):
        return bool(await setter(
            guild_id, record["trigger_name"], record["response_text"],
            record["use_embed"], record["cooldown_seconds"],
            record["cooldown_scope"], record["required_role_id"], created_by,
        ))
    existing = await db.fetchone(
        "SELECT trigger_name FROM custom_commands "
        "WHERE guild_id = ? AND trigger_name = ?",
        str(guild_id), record["trigger_name"],
    )
    if existing is None:
        await db.execute(
            "INSERT INTO custom_commands (guild_id, trigger_name, "
            "response_text, use_embed, cooldown_seconds, cooldown_scope, "
            "required_role_id, created_by, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), record["trigger_name"], record["response_text"],
            1 if record["use_embed"] else 0, int(record["cooldown_seconds"]),
            record["cooldown_scope"], record["required_role_id"],
            str(created_by) if created_by else None,
        )
        return True
    await db.execute(
        "UPDATE custom_commands SET response_text = ?, use_embed = ?, "
        "cooldown_seconds = ?, cooldown_scope = ?, required_role_id = ?, "
        "updated_at = SYSTIMESTAMP WHERE guild_id = ? AND trigger_name = ?",
        record["response_text"], 1 if record["use_embed"] else 0,
        int(record["cooldown_seconds"]), record["cooldown_scope"],
        record["required_role_id"], str(guild_id), record["trigger_name"],
    )
    return False


async def _delete_record(db, guild_id, trigger_name) -> bool:
    """Drop one custom command; True when a row was deleted."""
    deleter = getattr(db, "delete_custom_command", None)
    if deleter is not None and inspect.iscoroutinefunction(deleter):
        return bool(await deleter(guild_id, trigger_name))
    result = await db.execute(
        "DELETE FROM custom_commands "
        "WHERE guild_id = ? AND trigger_name = ?",
        str(guild_id), str(trigger_name),
    )
    return getattr(result, "rowcount", 0) == 1


def parse_add_rest(rest: str, loc: str):
    """Parse the `response | key=value ...` tail of the add command.

    Returns ``(response, options, error_key)``; on success
    ``error_key`` is None and options carries ``use_embed``,
    ``cooldown_seconds`` and ``cooldown_scope`` plus the raw
    ``role`` value for the caller to resolve against the guild.
    """
    parts = [part.strip() for part in str(rest or "").split("|")]
    response = parts[0] if parts else ""
    options = {"use_embed": False, "cooldown_seconds": 0,
               "cooldown_scope": "user", "role": None}
    for part in parts[1:]:
        if not part:
            continue
        key, sep, value = part.partition("=")
        if not sep:
            return response, options, "customcommands.option_invalid"
        key = key.strip().lower()
        value = value.strip()
        if key in ("embed", "gömülü", "gomulu"):
            lowered = value.lower()
            if lowered in _TRUE_WORDS:
                options["use_embed"] = True
            elif lowered in _FALSE_WORDS:
                options["use_embed"] = False
            else:
                return response, options, "customcommands.embed_invalid"
        elif key in ("cooldown", "bekleme", "abkühlung", "délai", "delai"):
            seconds, ok = validate_cooldown(value)
            if not ok:
                return response, options, "customcommands.cooldown_invalid"
            options["cooldown_seconds"] = seconds
        elif key in ("scope", "kapsam", "bereich", "portée", "portee"):
            scope = _SCOPE_WORDS.get(value.lower())
            if scope is None:
                return response, options, "customcommands.scope_invalid"
            options["cooldown_scope"] = scope
        elif key in ("role", "rol", "rolle", "rôle", "roleid"):
            options["role"] = value
        else:
            return response, options, "customcommands.option_invalid"
    return response, options, None


def _resolve_role_value(ctx, raw):
    """Resolve a role option (mention, id or name) inside the guild."""
    if raw is None or str(raw).strip() == "":
        return None, True
    guild = getattr(ctx, "guild", None)
    text = str(raw).strip()
    cleaned = text.replace("<@&", "").replace("<@", "").rstrip(">")
    role = None
    if cleaned.isdigit() and guild is not None:
        role = guild.get_role(int(cleaned)) if hasattr(guild, "get_role") else None
    if role is None and guild is not None:
        roles = getattr(guild, "roles", None) or []
        for candidate in roles:
            if getattr(candidate, "name", None) == text:
                role = candidate
                break
    if role is None:
        # A bare numeric id the guild cache missed still counts as a
        # value the caller can reject/accept by id; keep it simple
        # and let the caller report the role as unresolvable.
        return None, False
    return role, True


class CustomCommands(commands.Cog):
    category = _CATEGORY
    category_emoji = "⌨️"
    """Custom commands: static prefix replies defined per guild."""

    def __init__(self, bot: commands.Bot) -> None:
        self.category = _CATEGORY
        self.category_emoji = "⌨️"
        self.bot = bot

    async def _require_manager(self, ctx) -> bool:
        """Gate the management group: guild-only plus Manage Server."""
        loc = await _resolve_loc(
            getattr(ctx, "bot", None),
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
            interaction=getattr(ctx, "interaction", None),
        )
        if getattr(ctx, "guild", None) is None:
            await ctx.send(t("customcommands.guild_only", loc))
            return False
        perms = getattr(getattr(ctx, "author", None), "guild_permissions", None)
        if perms is None or not getattr(perms, "manage_guild", False):
            await ctx.send(t("customcommands.no_permission", loc))
            return False
        return True

    async def _loc(self, ctx) -> str:
        return await _resolve_loc(
            getattr(ctx, "bot", None) or self.bot,
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
            interaction=getattr(ctx, "interaction", None),
        )

    def _list_embed(self, loc, records) -> discord.Embed:
        if records:
            lines = []
            for record in records:
                role_id = record.get("required_role_id")
                lines.append(t(
                    "customcommands.list_line", loc,
                    trigger=record["trigger_name"],
                    prefix="f.",
                    embed=t(
                        "customcommands.embed_yes" if record.get("use_embed")
                        else "customcommands.embed_no", loc,
                    ),
                    cooldown=record.get("cooldown_seconds", 0),
                    scope=t(
                        "customcommands.scope_channel"
                        if normalise_scope(record.get("cooldown_scope")) == "channel"
                        else "customcommands.scope_user", loc,
                    ),
                    role=f"<@&{role_id}>" if role_id else t("customcommands.role_none", loc),
                ))
            body = "\n".join(lines)
        else:
            body = t("customcommands.list_empty", loc)
        return discord.Embed(
            title=t("customcommands.list_title", loc),
            description=body,
            color=discord.Color.blurple(),
        )

    @commands.hybrid_group(
        name="ozelkomut",
        brief="Custom command settings (Manage Server).",
        description="Define static prefix replies: f.<trigger> sends the saved text. Variables: {user} {username} {server} {channel} {args}.",
    )
    async def ozelkomut_group(self, ctx: commands.Context) -> None:
        """List the custom commands. Usage: `{prefix}ozelkomut`"""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        records = await _get_all(self.bot.db, ctx.guild.id)
        await ctx.send(embed=self._list_embed(loc, records))

    @ozelkomut_group.command(
        name="ekle",
        brief="Define a static reply trigger.",
        description="Usage: ozelkomut ekle <trigger> <response> | embed=evet | cooldown=60 | scope=user | role=@role",
    )
    async def ozelkomut_ekle(
        self, ctx: commands.Context, trigger: str, *, rest: str = "",
    ) -> None:
        """Define a custom command. Usage: `{prefix}ozelkomut ekle duyuru Kayitlar acik | embed=evet | cooldown=60`"""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        ok, word, reason = validate_trigger(trigger)
        if not ok:
            await ctx.send(t(f"customcommands.trigger_{reason}", loc, limit=32))
            return
        # Pinned: a trigger never shadows a built-in command/alias
        # (get_command resolves names, aliases and the help command).
        bot = getattr(ctx, "bot", None) or self.bot
        get_command = getattr(bot, "get_command", None)
        if callable(get_command) and get_command(word) is not None:
            await ctx.send(t("customcommands.trigger_collision", loc, trigger=word))
            return
        response, options, error_key = parse_add_rest(rest, loc)
        if error_key is not None:
            await ctx.send(t(error_key, loc, max=MAX_COOLDOWN_SECONDS, limit=MAX_RESPONSE_CHARS))
            return
        ok, reason = validate_response(response, use_embed=options["use_embed"])
        if not ok:
            await ctx.send(t(f"customcommands.response_{reason}", loc, limit=MAX_RESPONSE_CHARS))
            return
        role, role_ok = _resolve_role_value(ctx, options["role"])
        if not role_ok:
            await ctx.send(t("customcommands.role_not_found", loc))
            return
        required_role_id = None
        if role is not None:
            if getattr(role, "guild", None) is not None and role.guild.id != ctx.guild.id:
                await ctx.send(t("customcommands.role_wrong_guild", loc))
                return
            if getattr(role, "is_default", False) or str(getattr(role, "id", "")) == str(ctx.guild.id):
                await ctx.send(t("customcommands.role_everyone", loc))
                return
            if getattr(role, "managed", False):
                await ctx.send(t("customcommands.role_managed", loc))
                return
            required_role_id = str(role.id)
        record = {
            "trigger_name": word,
            "response_text": response,
            "use_embed": options["use_embed"],
            "cooldown_seconds": options["cooldown_seconds"],
            "cooldown_scope": options["cooldown_scope"],
            "required_role_id": required_role_id,
        }
        created = await _set_record(self.bot.db, ctx.guild.id, record, ctx.author.id)
        key = "customcommands.added_ok" if created else "customcommands.updated_ok"
        await ctx.send(t(key, loc, trigger=word, prefix="f."))

    @ozelkomut_group.command(
        name="sil",
        brief="Delete a custom command.",
        description="Usage: ozelkomut sil <trigger>",
    )
    async def ozelkomut_sil(self, ctx: commands.Context, trigger: str) -> None:
        """Delete a custom command. Usage: `{prefix}ozelkomut sil duyuru`"""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        ok, word, _reason = validate_trigger(trigger)
        if not ok:
            await ctx.send(t("customcommands.trigger_invalid", loc, limit=32))
            return
        removed = await _delete_record(self.bot.db, ctx.guild.id, word)
        if not removed:
            await ctx.send(t("customcommands.not_found", loc, trigger=word))
            return
        await ctx.send(t("customcommands.removed_ok", loc, trigger=word))

    @ozelkomut_group.command(
        name="liste",
        brief="List the custom commands.",
        description="Usage: ozelkomut liste",
    )
    async def ozelkomut_liste(self, ctx: commands.Context) -> None:
        """List the custom commands. Usage: `{prefix}ozelkomut liste`"""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        records = await _get_all(self.bot.db, ctx.guild.id)
        await ctx.send(embed=self._list_embed(loc, records))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(CustomCommands(bot))
