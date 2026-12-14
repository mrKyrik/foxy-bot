from __future__ import annotations
"""
Commands/voiceroles.py
----------------------
Voice-linked roles (GAP G13): map a static voice channel to one or
more roles. Joining the channel grants the role(s); leaving (or
switching away) removes exactly the roles this feature granted.
Roles the member already held from another system are never
recorded, so they survive the leave untouched.

Pinned behavior
---------------
- Configuration requires the Manage Server permission.
- The channel must be a voice channel in the same guild; the role
  must belong to the same guild, must not be @everyone or a managed
  (integration) role, and must sit strictly below the bot's top
  role -- a role at or above the bot's top role cannot be granted
  by the bot, so the mapping is rejected here instead of failing
  silently at join time.
- Multiple mappings per channel and per role are allowed; exact
  duplicates are reported instead of stored twice.
- The guild toggle (enable/disable) stops future grants; roles
  already granted by this feature are still removed when the
  member leaves.
- Dynamic private-voice rooms are out of scope: their channel ids
  are ephemeral, so mappings only make sense for static channels.
  This cog never touches private_voice room ownership.
"""

import inspect
import logging

import discord
from discord.ext import commands

from core.i18n import t

log = logging.getLogger(__name__)

_LEGACY_DEFAULT_LOCALE = "tr"
_CATEGORY = "Genel Araçlar"


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy fallback matches starboard.py."""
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
        log.exception("voice roles: locale resolution failed; continuing in tr")
        return _LEGACY_DEFAULT_LOCALE


# ---------------------------------------------------------------------------
# Storage access: prefer Database accessors, fall back to plain SQL so
# partial test doubles (execute/fetchone/fetchall only) keep working.
#
# The probe must use ``inspect.getattr_static``: a DB double whose
# ``__getattr__`` returns a generic no-op coroutine for every name
# (the emulator FakeDB) otherwise looks like it has every accessor,
# and writes silently vanish (GAPFIX-1 stale-status root cause).
# ---------------------------------------------------------------------------


def _real_accessor(db, name):
    """Return the bound coroutine accessor only when it really exists."""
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


async def _get_mappings(db, guild_id):
    """Return all channel->role mappings for the guild."""
    getter = _real_accessor(db, "get_voice_roles")
    if getter is not None:
        rows = await getter(guild_id)
        return [
            {"channel_id": str(r["channel_id"]), "role_id": str(r["role_id"])}
            for r in rows or ()
        ]
    rows = await db.fetchall(
        "SELECT channel_id, role_id FROM voice_roles WHERE guild_id = ? "
        "ORDER BY channel_id, role_id",
        str(guild_id),
    )
    mappings = []
    for row in rows or ():
        try:
            channel_id, role_id = row["channel_id"], row["role_id"]
        except (KeyError, IndexError, TypeError):
            channel_id, role_id = row[0], row[1]
        mappings.append(
            {"channel_id": str(channel_id), "role_id": str(role_id)}
        )
    return mappings


async def _add_mapping(db, guild_id, channel_id, role_id) -> bool:
    """Store a mapping; True only when it was not already present."""
    adder = _real_accessor(db, "add_voice_role")
    if adder is not None:
        return bool(await adder(guild_id, channel_id, role_id))
    existing = await db.fetchone(
        "SELECT role_id FROM voice_roles "
        "WHERE guild_id = ? AND channel_id = ? AND role_id = ?",
        str(guild_id), str(channel_id), str(role_id),
    )
    if existing is not None:
        return False
    await db.execute(
        "INSERT INTO voice_roles (guild_id, channel_id, role_id, updated_at) "
        "VALUES (?, ?, ?, SYSTIMESTAMP)",
        str(guild_id), str(channel_id), str(role_id),
    )
    return True


async def _remove_mapping(db, guild_id, channel_id, role_id) -> bool:
    """Drop a mapping; True when a row was deleted."""
    remover = _real_accessor(db, "remove_voice_role")
    if remover is not None:
        return bool(await remover(guild_id, channel_id, role_id))
    result = await db.execute(
        "DELETE FROM voice_roles "
        "WHERE guild_id = ? AND channel_id = ? AND role_id = ?",
        str(guild_id), str(channel_id), str(role_id),
    )
    return getattr(result, "rowcount", 0) == 1


async def _get_enabled(db, guild_id) -> bool:
    """Return the guild toggle; no settings row defaults to enabled."""
    getter = _real_accessor(db, "get_voice_role_settings")
    if getter is not None:
        settings = await getter(guild_id)
        if not settings:
            return True
        return bool(settings.get("enabled", True))
    row = await db.fetchone(
        "SELECT enabled FROM voice_role_settings WHERE guild_id = ?",
        str(guild_id),
    )
    if row is None:
        return True
    try:
        enabled = row["enabled"]
    except (KeyError, IndexError, TypeError):
        enabled = row[0]
    return bool(int(enabled)) if enabled is not None else True


async def _set_enabled(db, guild_id, enabled) -> None:
    """Persist the guild toggle."""
    setter = _real_accessor(db, "set_voice_role_enabled")
    if setter is not None:
        await setter(guild_id, enabled)
        return
    await db.execute(
        "INSERT OR REPLACE INTO voice_role_settings "
        "(guild_id, enabled, updated_at) VALUES (?, ?, SYSTIMESTAMP)",
        str(guild_id), 1 if enabled else 0,
    )


class VoiceRoles(commands.Cog):
    category = _CATEGORY
    category_emoji = "🎧"
    """Voice roles: grant roles on voice join, remove them on leave."""

    def __init__(self, bot: commands.Bot) -> None:
        self.category = _CATEGORY
        self.category_emoji = "🎧"
        self.bot = bot

    async def _require_manager(self, ctx) -> bool:
        """Gate the config group: guild-only plus Manage Server."""
        loc = await _resolve_loc(
            getattr(ctx, "bot", None),
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
            interaction=getattr(ctx, "interaction", None),
        )
        if getattr(ctx, "guild", None) is None:
            await ctx.send(t("voiceroles.guild_only", loc))
            return False
        perms = getattr(getattr(ctx, "author", None), "guild_permissions", None)
        if perms is None or not getattr(perms, "manage_guild", False):
            await ctx.send(t("voiceroles.no_permission", loc))
            return False
        return True

    async def _voiceroles_add_error(self, ctx, error) -> None:
        """Argument-specific refusal for add/remove converter failures.

        The global error surface collapses every converter failure into
        one generic message; here the rejected argument is named with
        its accepted forms (channel mention/ID/name, role mention/ID/
        name) so a blind admin can fix the call without guessing.
        Unexpected errors fall through to the global handler untouched.
        """
        loc = await _resolve_loc(
            getattr(self, "bot", None),
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
            interaction=getattr(ctx, "interaction", None),
        )
        err = error
        original = getattr(err, "original", None)
        if isinstance(original, Exception):
            err = original
        if isinstance(err, commands.ChannelNotFound):
            text = t("voiceroles.channel_invalid", loc, argument=str(err.argument))
        elif isinstance(err, commands.RoleNotFound):
            text = t("voiceroles.role_invalid", loc, argument=str(err.argument))
        elif isinstance(err, commands.MissingRequiredArgument):
            text = t("voiceroles.args_missing", loc)
        elif isinstance(err, (commands.BadArgument, commands.BadUnionArgument)):
            text = t("voiceroles.args_invalid", loc)
        else:
            return
        await ctx.send(text)

    @commands.hybrid_group(
        name="voiceroles",
        brief="Voice role settings (Manage Server).",
        description="Map voice channels to roles granted on join.",
    )
    async def voiceroles_group(self, ctx: commands.Context) -> None:
        """Show the voice role mappings. Usage: `{prefix}voiceroles`"""
        if not await self._require_manager(ctx):
            return
        loc = await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=ctx.guild.id,
            interaction=getattr(ctx, "interaction", None),
        )
        enabled = await _get_enabled(self.bot.db, ctx.guild.id)
        mappings = await _get_mappings(self.bot.db, ctx.guild.id)
        if mappings:
            lines = "\n".join(
                t(
                    "voiceroles.mapping_line", loc,
                    channel=f"<#{m['channel_id']}>",
                    role=f"<@&{m['role_id']}>",
                )
                for m in mappings
            )
        else:
            lines = t("voiceroles.no_mappings", loc)
        embed = discord.Embed(
            title=t("voiceroles.title_status", loc),
            description=t(
                "voiceroles.status_body", loc,
                state=t(
                    "voiceroles.state_on" if enabled else "voiceroles.state_off",
                    loc,
                ),
                mappings=lines,
            ),
            color=discord.Color.blurple(),
        )
        await ctx.send(embed=embed)

    @voiceroles_group.command(
        name="add",
        brief="Map a voice channel to a role.",
        description="Grant the role while a member is in the channel.",
    )
    async def voiceroles_add(
        self,
        ctx: commands.Context,
        channel: discord.VoiceChannel,
        role: discord.Role,
    ) -> None:
        """Map a voice channel to a role. Usage: `{prefix}voiceroles add <#channel> <@role>`"""
        if not await self._require_manager(ctx):
            return
        loc = await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=ctx.guild.id,
            interaction=getattr(ctx, "interaction", None),
        )
        if getattr(channel, "guild", None) is not None and channel.guild.id != ctx.guild.id:
            await ctx.send(t("voiceroles.channel_wrong_guild", loc))
            return
        # Direct-call paths (panel/emu surfaces) can hand us a non-voice
        # channel object the converter would have rejected; name the
        # failing argument instead of storing a mapping that never fires.
        _channel_type = getattr(channel, "type", None)
        if _channel_type is not None and _channel_type != discord.ChannelType.voice:
            await ctx.send(t(
                "voiceroles.channel_not_voice", loc,
                channel=f"<#{channel.id}>",
            ))
            return
        if getattr(role, "guild", None) is not None and role.guild.id != ctx.guild.id:
            await ctx.send(t("voiceroles.role_wrong_guild", loc))
            return
        if getattr(role, "is_default", False) or str(getattr(role, "id", "")) == str(ctx.guild.id):
            await ctx.send(t("voiceroles.role_everyone", loc))
            return
        if getattr(role, "managed", False):
            await ctx.send(t("voiceroles.role_managed", loc))
            return
        bot_top = getattr(getattr(ctx.guild, "me", None), "top_role", None)
        bot_pos = getattr(bot_top, "position", None)
        role_pos = getattr(role, "position", None)
        if bot_pos is not None and role_pos is not None and int(role_pos) >= int(bot_pos):
            log.warning(
                "voice roles: mapping rejected (hierarchy) guild=%s channel=%s role=%s",
                ctx.guild.id, channel.id, role.id,
            )
            await ctx.send(t("voiceroles.role_hierarchy", loc))
            return
        added = await _add_mapping(self.bot.db, ctx.guild.id, channel.id, role.id)
        if not added:
            await ctx.send(t(
                "voiceroles.already_mapped", loc,
                channel=f"<#{channel.id}>", role=f"<@&{role.id}>",
            ))
            return
        await ctx.send(t(
            "voiceroles.added_ok", loc,
            channel=f"<#{channel.id}>", role=f"<@&{role.id}>",
        ))

    @voiceroles_group.command(
        name="remove",
        brief="Remove a channel-to-role mapping.",
        description="Stop granting the role for that channel.",
    )
    async def voiceroles_remove(
        self,
        ctx: commands.Context,
        channel: discord.VoiceChannel,
        role: discord.Role,
    ) -> None:
        """Remove a channel-to-role mapping. Usage: `{prefix}voiceroles remove <#channel> <@role>`"""
        if not await self._require_manager(ctx):
            return
        loc = await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=ctx.guild.id,
            interaction=getattr(ctx, "interaction", None),
        )
        removed = await _remove_mapping(self.bot.db, ctx.guild.id, channel.id, role.id)
        if not removed:
            await ctx.send(t(
                "voiceroles.not_mapped", loc,
                channel=f"<#{channel.id}>", role=f"<@&{role.id}>",
            ))
            return
        await ctx.send(t(
            "voiceroles.removed_ok", loc,
            channel=f"<#{channel.id}>", role=f"<@&{role.id}>",
        ))

    @voiceroles_add.error
    async def voiceroles_add_error(self, ctx, error) -> None:
        """Send the argument-specific refusal for add converter failures."""
        await self._voiceroles_add_error(ctx, error)

    @voiceroles_remove.error
    async def voiceroles_remove_error(self, ctx, error) -> None:
        """Send the argument-specific refusal for remove converter failures."""
        await self._voiceroles_add_error(ctx, error)

    @voiceroles_group.command(
        name="enable",
        brief="Turn voice roles on for this server.",
        description="Members joining mapped channels receive the role.",
    )
    async def voiceroles_enable(self, ctx: commands.Context) -> None:
        """Enable voice roles. Usage: `{prefix}voiceroles enable`"""
        if not await self._require_manager(ctx):
            return
        loc = await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=ctx.guild.id,
            interaction=getattr(ctx, "interaction", None),
        )
        await _set_enabled(self.bot.db, ctx.guild.id, True)
        await ctx.send(t("voiceroles.enabled_ok", loc))

    @voiceroles_group.command(
        name="disable",
        brief="Turn voice roles off for this server.",
        description="No new grants; granted roles still come off on leave.",
    )
    async def voiceroles_disable(self, ctx: commands.Context) -> None:
        """Disable voice roles. Usage: `{prefix}voiceroles disable`"""
        if not await self._require_manager(ctx):
            return
        loc = await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=ctx.guild.id,
            interaction=getattr(ctx, "interaction", None),
        )
        await _set_enabled(self.bot.db, ctx.guild.id, False)
        await ctx.send(t("voiceroles.disabled_ok", loc))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VoiceRoles(bot))
