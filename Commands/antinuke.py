"""Commands/antinuke.py
----------------------
Anti-nuke panic lock commands (GAP-B2, GAP-REPORT G14).

``/panic-lock`` and ``/panic-unlock`` force the guild lock on and off;
every command here is restricted to the guild owner (stricter than the
usual admin-level ``kumiho_check("owner")``), because the owner is the
recovery path: a compromised administrator must not be able to unlock
or re-tune the guard that just stopped them. While the guild is
locked, the Moderation cog refuses its commands (see
``core/anti_nuke.py``); unlocking restores normal behaviour and, in
strip-admin mode, restores the Administrator permission that was
temporarily removed.

Automatic locking lives in ``Events/moderation_events.py``: dangerous
audit-log actions (ban/kick/role change/channel deletion) by one
actor inside the configured window trip the same lock.
"""

from __future__ import annotations

import inspect
import logging

import discord
from discord import app_commands
from discord.ext import commands

from core.anti_nuke import (
    ACTION_BAN,
    ACTION_CHANNEL_DELETE,
    ACTION_KICK,
    ACTION_ROLE,
    MODE_STOP_ACTIONS,
    MODE_STRIP_ADMIN,
    AntiNukeSettings,
    apply_panic_lock,
    fetch_anti_nuke_settings,
    release_panic_lock,
    validate_thresholds,
)
from core.checks import CommandNotAllowed
from core.embed import bot_thumbnail, standard_embed, usage_embed
from core.i18n import t

log = logging.getLogger(__name__)

_COLOR = discord.Color.red()

_MODE_CHOICES = [
    app_commands.Choice(name=app_commands.locale_str("antinuke.mode_stop_actions_label"), value=MODE_STOP_ACTIONS),
    app_commands.Choice(name=app_commands.locale_str("antinuke.mode_strip_admin_label"), value=MODE_STRIP_ADMIN),
]


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy fake DBs keep 'tr' (main rule)."""
    db = getattr(bot, "db", None) if bot is not None else None
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("locale resolution failed; falling back to 'tr'")
        return "tr"


async def _ctx_loc(ctx) -> str:
    interaction = getattr(ctx, "interaction", None)
    bot = getattr(ctx, "bot", None)
    if bot is None and interaction is not None:
        bot = getattr(interaction, "client", None)
    return await _resolve_loc(
        bot,
        user_id=getattr(getattr(ctx, "author", None), "id", None),
        guild_id=getattr(getattr(ctx, "guild", None), "id", None),
        interaction=interaction,
    )


async def _send(ctx: commands.Context, ephemeral: bool = True, **kwargs):
    """Reply after defer: followup on slash (visibility preserved), ctx.send on prefix."""
    interaction = getattr(ctx, "interaction", None)
    if interaction is not None:
        return await interaction.followup.send(ephemeral=ephemeral, **kwargs)
    return await ctx.send(**kwargs)


def _guild_owner_only():
    """Check decorator: only the guild owner passes (never admins)."""

    def decorator(func):
        async def predicate(ctx):
            guild = getattr(ctx, "guild", None)
            author = getattr(ctx, "author", None)
            if guild is None or author is None or author.id != getattr(guild, "owner_id", None):
                raise CommandNotAllowed(key="antinuke.owner_only_body")
            return True

        return commands.check(predicate)(func)

    return decorator


def lock_embed(loc: str, *, actor_mention: str, action_label: str, count: int,
               window: int, mode: str, settings: AntiNukeSettings) -> discord.Embed:
    """Build the panic-lock notice embed (mod-log channel leg)."""
    embed = discord.Embed(
        title=t("antinuke.lock_title", loc),
        color=_COLOR,
        timestamp=discord.utils.utcnow(),
    )
    embed.add_field(
        name=t("antinuke.field_actor", loc),
        value=actor_mention or "-",
        inline=True,
    )
    embed.add_field(
        name=t("antinuke.field_action", loc),
        value=f"{action_label} ×{count} / {window}s",
        inline=True,
    )
    embed.add_field(
        name=t("antinuke.field_mode", loc),
        value=t(f"antinuke.mode_{settings.mode}_label", loc),
        inline=True,
    )
    embed.description = t("antinuke.lock_body", loc, guild=settings.guild_id or "")
    return embed


def lock_dm_text(loc: str, *, action_label: str, count: int, window: int) -> str:
    """Build the owner DM text for an automatic/manual lock."""
    return t(
        "antinuke.lock_dm_body", loc,
        action=action_label, count=count, window=window,
    )


class AntiNuke(commands.Cog):
    category = "Moderasyon"
    category_emoji = "🛡️"
    """Panic-lock commands and anti-nuke settings (guild owner only)."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # -- settings plumbing --------------------------------------------------

    async def _load_settings(self, guild_id) -> AntiNukeSettings:
        """Return the guild settings, or safe defaults when no row exists."""
        existing = await fetch_anti_nuke_settings(getattr(self.bot, "db", None), guild_id)
        if existing is not None:
            return existing
        return AntiNukeSettings(guild_id=str(guild_id))

    async def _save_settings(self, guild_id, settings: AntiNukeSettings) -> bool:
        setter = getattr(self.bot.db, "set_anti_nuke_settings", None)
        if setter is None or not inspect.iscoroutinefunction(setter):
            return False
        try:
            await setter(str(guild_id), settings)
            return True
        except Exception:
            log.warning("anti-nuke: settings save failed guild_id=%s", guild_id, exc_info=True)
            return False

    async def _saved(self, ctx, loc, body_key, **fmt) -> None:
        embed = standard_embed(
            t("antinuke.saved_title", loc),
            t(body_key, loc, **fmt),
            discord.Color.green(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • /anti-nuke",
            fields=[(t("antinuke.field_server", loc), f"`{ctx.guild.name}`", True)],
        )
        await _send(ctx, embed=embed)

    async def _usage(self, ctx, loc) -> None:
        await _send(ctx, embed=usage_embed(
            t("antinuke.usage_body", loc),
            description=t("antinuke.usage_body", loc),
            locale=loc,
        ))

    def _status_fields(self, ctx, loc, settings: AntiNukeSettings):
        lock_text = t("antinuke.value_off", loc)
        if settings.locked:
            lock_text = t("antinuke.locked_value", loc, by=settings.locked_by or "-")
        return [
            (t("antinuke.field_enabled", loc), t("antinuke.value_on" if settings.enabled else "antinuke.value_off", loc), True),
            (t("antinuke.field_locked", loc), lock_text, True),
            (t("antinuke.field_mode_setting", loc), t(f"antinuke.mode_{settings.mode}_label", loc), True),
            (t("antinuke.field_window", loc), t("antinuke.seconds_value", loc, seconds=settings.window_seconds), True),
            (t("antinuke.field_thresholds", loc), t(
                "antinuke.thresholds_value", loc,
                ban=settings.ban_threshold, kick=settings.kick_threshold,
                role=settings.role_threshold, channel_delete=settings.channel_delete_threshold,
            ), False),
            (t("antinuke.field_server", loc), f"`{ctx.guild.name}`", True),
        ]

    async def _status_embed(self, ctx, loc, settings, footer="Kumiho • /anti-nuke status"):
        return standard_embed(
            t("antinuke.group_title", loc),
            t("antinuke.group_body", loc),
            _COLOR,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=footer,
            fields=self._status_fields(ctx, loc, settings),
        )

    # -- manual panic lock ----------------------------------------------------

    @commands.hybrid_command(name="panic-lock", description=app_commands.locale_str("cmd.panic-lock.help"))
    @commands.guild_only()
    @_guild_owner_only()
    async def panic_lock(self, ctx: commands.Context) -> None:
        """Immediately panic-locks this server (guild owner only).

       **Usage:** `{prefix}panic-lock` • `/panic-lock`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        # Persist the current row first so lock state/mode survive restart.
        await self._save_settings(ctx.guild.id, settings)
        actor = ctx.author.mention if hasattr(ctx.author, "mention") else str(ctx.author.id)

        def _factory():
            return lock_embed(
                loc, actor_mention=actor,
                action_label=t("antinuke.action_manual", loc), count=1,
                window=settings.window_seconds, mode=settings.mode, settings=settings,
            )

        newly = await apply_panic_lock(
            self.bot.db, ctx.guild, settings,
            actor_id=str(ctx.author.id),
            embed_factory=_factory,
            dm_text=lock_dm_text(loc, action_label=t("antinuke.action_manual", loc), count=1, window=settings.window_seconds),
        )
        body_key = "antinuke.locked_now_body" if newly else "antinuke.already_locked_body"
        embed = standard_embed(
            t("antinuke.lock_title", loc),
            t(body_key, loc),
            _COLOR,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • /panic-lock",
        )
        await _send(ctx, embed=embed)

    @commands.hybrid_command(name="panic-unlock", description=app_commands.locale_str("cmd.panic-unlock.help"))
    @commands.guild_only()
    @_guild_owner_only()
    async def panic_unlock(self, ctx: commands.Context) -> None:
        """Releases the panic lock (guild owner only).

       **Usage:** `{prefix}panic-unlock` • `/panic-unlock`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        newly = await release_panic_lock(
            self.bot.db, ctx.guild, settings, by_id=str(ctx.author.id),
        )
        body_key = "antinuke.unlocked_now_body" if newly else "antinuke.not_locked_body"
        embed = standard_embed(
            t("antinuke.unlock_title", loc),
            t(body_key, loc),
            discord.Color.green(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • /panic-unlock",
        )
        await _send(ctx, embed=embed)

    # -- settings group --------------------------------------------------------

    @commands.hybrid_group(name="anti-nuke", invoke_without_command=True, description=app_commands.locale_str("cmd.anti-nuke.help"))
    @commands.guild_only()
    @_guild_owner_only()
    async def antinuke_group(self, ctx: commands.Context) -> None:
        """Shows the anti-nuke status and its subcommands.

**Usage:** `{prefix}anti-nuke` • `/anti-nuke <subcommand>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        await _send(ctx, embed=await self._status_embed(ctx, loc, settings, footer="Kumiho • /anti-nuke"))

    @antinuke_group.command(name="status", description=app_commands.locale_str("cmd.anti-nuke-status.help"))
    @_guild_owner_only()
    async def antinuke_status(self, ctx: commands.Context) -> None:
        """Shows the current anti-nuke settings for this server.

**Usage:** `{prefix}anti-nuke status` • `/anti-nuke status`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        await _send(ctx, embed=await self._status_embed(ctx, loc, settings))

    @antinuke_group.command(name="enable", description=app_commands.locale_str("cmd.anti-nuke-enable.help"))
    @_guild_owner_only()
    async def antinuke_enable(self, ctx: commands.Context) -> None:
        """Turns automatic anti-nuke locking on for this server.

**Usage:** `{prefix}anti-nuke enable` • `/anti-nuke enable`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        settings.enabled = True
        if await self._save_settings(ctx.guild.id, settings):
            await self._saved(ctx, loc, "antinuke.enable_body")

    @antinuke_group.command(name="disable", description=app_commands.locale_str("cmd.anti-nuke-disable.help"))
    @_guild_owner_only()
    async def antinuke_disable(self, ctx: commands.Context) -> None:
        """Turns automatic anti-nuke locking off (manual panic-lock still works).

**Usage:** `{prefix}anti-nuke disable` • `/anti-nuke disable`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        settings.enabled = False
        if await self._save_settings(ctx.guild.id, settings):
            await self._saved(ctx, loc, "antinuke.disable_body")

    @antinuke_group.command(name="mode", description=app_commands.locale_str("cmd.anti-nuke-mode.help"))
    @_guild_owner_only()
    @app_commands.choices(mode=_MODE_CHOICES)
    @app_commands.describe(mode=app_commands.locale_str("antinuke.param_mode"))
    async def antinuke_mode(self, ctx: commands.Context, mode: str = None) -> None:
        """Chooses what a panic lock does: stop bot mod actions, or strip admin.

**Usage:** `{prefix}anti-nuke mode <stop_actions|strip_admin>` • `/anti-nuke mode mode:<StopActions|StripAdmin>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if not mode or mode.lower() not in (MODE_STOP_ACTIONS, MODE_STRIP_ADMIN):
            return await self._usage(ctx, loc)
        settings = await self._load_settings(ctx.guild.id)
        settings.mode = mode.lower()
        if await self._save_settings(ctx.guild.id, settings):
            await self._saved(ctx, loc, "antinuke.mode_body", mode=t(f"antinuke.mode_{settings.mode}_label", loc))

    @antinuke_group.command(name="thresholds", description=app_commands.locale_str("cmd.anti-nuke-thresholds.help"))
    @_guild_owner_only()
    @app_commands.describe(
        window=app_commands.locale_str("antinuke.param_window"),
        ban=app_commands.locale_str("antinuke.param_ban"),
        kick=app_commands.locale_str("antinuke.param_kick"),
        role=app_commands.locale_str("antinuke.param_role"),
        channel_delete=app_commands.locale_str("antinuke.param_channel_delete"),
    )
    async def antinuke_thresholds(
        self, ctx: commands.Context,
        window: int = None, ban: int = None, kick: int = None,
        role: int = None, channel_delete: int = None,
    ) -> None:
        """Tunes the detection window and per-action thresholds (0 turns one off).

**Usage:** `{prefix}anti-nuke thresholds [window] [ban] [kick] [role] [channel_delete]` • `/anti-nuke thresholds window:<seconds>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if validate_thresholds(window_seconds=window, ban=ban, kick=kick, role=role, channel_delete=channel_delete) is not None:
            return await self._usage(ctx, loc)
        settings = await self._load_settings(ctx.guild.id)
        if window is not None:
            settings.window_seconds = int(window)
        if ban is not None:
            settings.ban_threshold = int(ban)
        if kick is not None:
            settings.kick_threshold = int(kick)
        if role is not None:
            settings.role_threshold = int(role)
        if channel_delete is not None:
            settings.channel_delete_threshold = int(channel_delete)
        if await self._save_settings(ctx.guild.id, settings):
            await self._saved(
                ctx, loc, "antinuke.thresholds_body",
                window=settings.window_seconds,
                ban=settings.ban_threshold, kick=settings.kick_threshold,
                role=settings.role_threshold, channel_delete=settings.channel_delete_threshold,
            )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AntiNuke(bot))
