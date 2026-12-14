"""Commands/joingate.py
----------------------
Join gate administration (GAP-2 first slice, GAP-REPORT G3).

Hybrid command group ``joingate``: a server admin turns the gate on,
sets the account-age threshold, the default-avatar filter, blocked
name patterns, the blocked-join action (hold or kick), the optional
hold (quarantine) role, and join-spike protection, then reviews and
releases held members. The members listener applies the settings;
this cog only edits and reports them. The verification button slice
(G2) is configured through the ``verify`` subcommand plus the setup
wizard panel: a gate channel, the role granted after verification,
the wait before expiry, and the single reminder delay.

Storage: ``join_gate_settings`` / ``join_gate_holds`` tables through
the Database accessors in ``core/database.py`` (same pattern as the
welcome settings). Every subcommand is ephemeral and owner-checked
via ``kumiho_check("owner")``, mirroring the AutoMod group.
"""

from __future__ import annotations

import inspect
import logging
import time

import discord
from discord import app_commands
from discord.ext import commands

from core.checks import kumiho_check
from core.embed import bot_thumbnail, standard_embed, usage_embed
from core.i18n import t
from core.join_gate import (
    ACTION_HOLD,
    ACTION_KICK,
    JoinGateSettings,
    validate_name_pattern,
)

log = logging.getLogger(__name__)

_COLOR = discord.Color.orange()

_TOGGLE_CHOICES = [
    app_commands.Choice(name=app_commands.locale_str("automod.toggle_enable"), value="enable"),
    app_commands.Choice(name=app_commands.locale_str("automod.toggle_disable"), value="disable"),
]
_ACTION_CHOICES = [
    app_commands.Choice(name=app_commands.locale_str("joingate.action_hold"), value=ACTION_HOLD),
    app_commands.Choice(name=app_commands.locale_str("joingate.action_kick"), value=ACTION_KICK),
]
_PATTERN_CHOICES = [
    app_commands.Choice(name=app_commands.locale_str("joingate.pattern_add_label"), value="add"),
    app_commands.Choice(name=app_commands.locale_str("joingate.pattern_remove_label"), value="remove"),
    app_commands.Choice(name=app_commands.locale_str("joingate.pattern_list_label"), value="list"),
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


class JoinGate(commands.Cog):
    category = "Moderasyon"
    category_emoji = "🛡️"
    """Join gate settings: account age, avatar, name patterns, join spikes."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # -- settings plumbing --------------------------------------------------

    async def _load_settings(self, guild_id) -> JoinGateSettings:
        """Return the guild settings, or defaults when no row exists yet."""
        getter = getattr(self.bot.db, "get_join_gate_settings", None)
        if getter is not None and inspect.iscoroutinefunction(getter):
            try:
                existing = await getter(str(guild_id))
            except Exception:
                log.warning("join gate: settings load failed guild_id=%s", guild_id, exc_info=True)
                existing = None
            if existing is not None:
                return existing
        return JoinGateSettings(guild_id=str(guild_id))

    async def _save_settings(self, ctx, settings: JoinGateSettings) -> bool:
        setter = getattr(self.bot.db, "set_join_gate_settings", None)
        if setter is None or not inspect.iscoroutinefunction(setter):
            return False
        try:
            await setter(str(ctx.guild.id), settings)
            return True
        except Exception:
            log.warning("join gate: settings save failed guild_id=%s", ctx.guild.id, exc_info=True)
            return False

    async def _saved(self, ctx, loc, body_key, **fmt) -> None:
        embed = standard_embed(
            t("joingate.saved_title", loc),
            t(body_key, loc, **fmt),
            discord.Color.green(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • /joingate",
            fields=[(t("joingate.field_server", loc), f"`{ctx.guild.name}`", True)],
        )
        await _send(ctx, embed=embed)

    async def _usage(self, ctx, loc) -> None:
        await _send(ctx, embed=usage_embed(
            t("joingate.usage_body", loc),
            description=t("joingate.usage_body", loc),
            locale=loc,
        ))

    def _status_fields(self, ctx, loc, settings: JoinGateSettings):
        spike_text = (
            t("joingate.spike_value", loc, threshold=settings.spike_threshold, window=settings.spike_window_seconds)
            if settings.spike_enabled
            else t("joingate.value_off", loc)
        )
        if settings.name_patterns:
            patterns_text = "\n".join(f"`{p}`" for p in settings.name_patterns)[:1000]
        else:
            patterns_text = t("joingate.patterns_value_none", loc)
        fields = [
            (t("joingate.field_enabled", loc), t("joingate.value_on" if settings.enabled else "joingate.value_off", loc), True),
            (t("joingate.field_age", loc), t("joingate.days_value", loc, days=settings.min_account_age_days), True),
            (t("joingate.field_avatar", loc), t("joingate.value_on" if settings.block_default_avatar else "joingate.value_off", loc), True),
            (t("joingate.field_action", loc), t(f"joingate.action_{settings.action}", loc), True),
            (t("joingate.field_spike", loc), spike_text, True),
            (t("joingate.field_server", loc), f"`{ctx.guild.name}`", True),
            (t("joingate.field_name_patterns", loc), patterns_text, False),
        ]
        if settings.paused_until_epoch and settings.paused_until_epoch > time.time():
            fields.append((
                t("joingate.field_pause", loc),
                t("joingate.status_paused_body", loc, when=f"<t:{int(settings.paused_until_epoch)}:R>"),
                False,
            ))
        if settings.verify_enabled or settings.verify_channel_id or settings.verified_role_id:
            channel_text = f"<#{settings.verify_channel_id}>" if settings.verify_channel_id else t("joingate.value_off", loc)
            if settings.verified_role_id:
                role_obj = None
                get_role = getattr(getattr(ctx, "guild", None), "get_role", None)
                if callable(get_role):
                    try:
                        role_obj = get_role(int(settings.verified_role_id))
                    except Exception:
                        role_obj = None
                role_text = role_obj.mention if role_obj is not None else f"<@&{settings.verified_role_id}>"
            else:
                role_text = t("joingate.value_off", loc)
            hold_text = (
                t("joingate.verify_seconds_value", loc, seconds=int(settings.verify_hold_seconds))
                if int(settings.verify_hold_seconds or 0) > 0
                else t("joingate.verify_never_expires", loc)
            )
            fields.append((t("joingate.field_verify", loc), t("joingate.value_on" if settings.verify_enabled else "joingate.value_off", loc), True))
            fields.append((t("joingate.field_verify_channel", loc), channel_text, True))
            fields.append((t("joingate.field_verified_role", loc), role_text, True))
            fields.append((t("joingate.field_verify_hold", loc), hold_text, True))
        return fields

    # -- group root / status -------------------------------------------------

    @commands.hybrid_group(name="joingate", invoke_without_command=True, description=app_commands.locale_str("cmd.joingate.help"))
    @commands.guild_only()
    @kumiho_check("owner")
    async def joingate_group(self, ctx: commands.Context) -> None:
        """Shows the join gate status and its subcommands.

**Usage:** `{prefix}joingate` • `/joingate <subcommand>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        embed = standard_embed(
            t("joingate.group_title", loc),
            t("joingate.group_body", loc),
            _COLOR,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • /joingate",
            fields=[(t("joingate.group_subcommands_field", loc), t("joingate.group_subcommands_field", loc), False)],
        )
        await _send(ctx, embed=embed)

    @joingate_group.command(name="status", description=app_commands.locale_str("cmd.joingate-status.help"))
    @kumiho_check("owner")
    async def joingate_status(self, ctx: commands.Context) -> None:
        """Shows the current join gate settings for this server.

**Usage:** `{prefix}joingate status` • `/joingate status`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        embed = standard_embed(
            t("joingate.group_title", loc),
            t("joingate.group_body", loc),
            _COLOR,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • /joingate status",
            fields=self._status_fields(ctx, loc, settings),
        )
        await _send(ctx, embed=embed)

    # -- simple toggles -------------------------------------------------------

    @joingate_group.command(name="enable", description=app_commands.locale_str("cmd.joingate-enable.help"))
    @kumiho_check("owner")
    async def joingate_enable(self, ctx: commands.Context) -> None:
        """Turns the join gate on for this server.

**Usage:** `{prefix}joingate enable` • `/joingate enable`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        settings.enabled = True
        if await self._save_settings(ctx, settings):
            await self._saved(ctx, loc, "joingate.enable_body")

    @joingate_group.command(name="disable", description=app_commands.locale_str("cmd.joingate-disable.help"))
    @kumiho_check("owner")
    async def joingate_disable(self, ctx: commands.Context) -> None:
        """Turns the join gate off for this server.

**Usage:** `{prefix}joingate disable` • `/joingate disable`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        settings.enabled = False
        if await self._save_settings(ctx, settings):
            await self._saved(ctx, loc, "joingate.disable_body")

    @joingate_group.command(name="age", description=app_commands.locale_str("cmd.joingate-age.help"))
    @kumiho_check("owner")
    @app_commands.describe(days=app_commands.locale_str("joingate.param_days"))
    async def joingate_age(self, ctx: commands.Context, days: int) -> None:
        """Sets the minimum account age for joins (0 turns the filter off).

**Usage:** `{prefix}joingate age <days>` • `/joingate age days:<days>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if days is None or not (0 <= int(days) <= 3650):
            return await self._usage(ctx, loc)
        settings = await self._load_settings(ctx.guild.id)
        settings.min_account_age_days = int(days)
        if await self._save_settings(ctx, settings):
            await self._saved(ctx, loc, "joingate.age_body", days=int(days))

    @joingate_group.command(name="avatar", description=app_commands.locale_str("cmd.joingate-avatar.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action=app_commands.locale_str("joingate.param_action"))
    async def joingate_avatar(self, ctx: commands.Context, action: str = None) -> None:
        """Turns the default-avatar filter on or off.

**Usage:** `{prefix}joingate avatar <enable|disable>` • `/joingate avatar action:<Enable|Disable>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if not action or action.lower() not in ("enable", "disable"):
            return await self._usage(ctx, loc)
        settings = await self._load_settings(ctx.guild.id)
        settings.block_default_avatar = action.lower() == "enable"
        if await self._save_settings(ctx, settings):
            await self._saved(ctx, loc, "joingate.avatar_on_body" if settings.block_default_avatar else "joingate.avatar_off_body")

    @joingate_group.command(name="action", description=app_commands.locale_str("cmd.joingate-action.help"))
    @kumiho_check("owner")
    @app_commands.choices(value=_ACTION_CHOICES)
    @app_commands.describe(value=app_commands.locale_str("joingate.param_value"))
    async def joingate_action(self, ctx: commands.Context, value: str = None) -> None:
        """Chooses whether blocked joins are held for review or kicked.

**Usage:** `{prefix}joingate action <hold|kick>` • `/joingate action value:<Hold|Kick>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if not value or value.lower() not in (ACTION_HOLD, ACTION_KICK):
            return await self._usage(ctx, loc)
        settings = await self._load_settings(ctx.guild.id)
        settings.action = value.lower()
        if await self._save_settings(ctx, settings):
            await self._saved(ctx, loc, "joingate.action_body", action=t(f"joingate.action_{settings.action}", loc))

    @joingate_group.command(name="spike", description=app_commands.locale_str("cmd.joingate-spike.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(
        action=app_commands.locale_str("joingate.param_action"),
        threshold=app_commands.locale_str("joingate.param_threshold"),
        window=app_commands.locale_str("joingate.param_window"),
        pause=app_commands.locale_str("joingate.param_pause"),
    )
    async def joingate_spike(self, ctx: commands.Context, action: str = None, threshold: int = None, window: int = None, pause: int = None) -> None:
        """Turns join-spike protection on or off and tunes its numbers.

**Usage:** `{prefix}joingate spike <enable|disable> [threshold] [window] [pause]` • `/joingate spike action:<Enable|Disable>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if not action or action.lower() not in ("enable", "disable"):
            return await self._usage(ctx, loc)
        if threshold is not None and not (2 <= int(threshold) <= 100):
            return await self._usage(ctx, loc)
        if window is not None and not (5 <= int(window) <= 3600):
            return await self._usage(ctx, loc)
        if pause is not None and not (0 <= int(pause) <= 86400):
            return await self._usage(ctx, loc)
        settings = await self._load_settings(ctx.guild.id)
        settings.spike_enabled = action.lower() == "enable"
        if threshold is not None:
            settings.spike_threshold = int(threshold)
        if window is not None:
            settings.spike_window_seconds = int(window)
        if pause is not None:
            settings.spike_pause_seconds = int(pause)
        if await self._save_settings(ctx, settings):
            if settings.spike_enabled:
                await self._saved(ctx, loc, "joingate.spike_on_body", threshold=settings.spike_threshold, window=settings.spike_window_seconds, pause=settings.spike_pause_seconds)
            else:
                await self._saved(ctx, loc, "joingate.spike_off_body")

    @joingate_group.command(name="holdrole", description=app_commands.locale_str("cmd.joingate-holdrole.help"))
    @kumiho_check("owner")
    @app_commands.describe(role=app_commands.locale_str("joingate.param_member"))
    async def joingate_holdrole(self, ctx: commands.Context, role: discord.Role = None) -> None:
        """Sets the quarantine role given to held members (omit the role to clear it).

**Usage:** `{prefix}joingate holdrole [role]` • `/joingate holdrole role:<role>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        settings = await self._load_settings(ctx.guild.id)
        settings.hold_role_id = str(role.id) if role is not None else None
        if await self._save_settings(ctx, settings):
            if role is not None:
                await self._saved(ctx, loc, "joingate.holdrole_set_body", role=role.mention)
            else:
                await self._saved(ctx, loc, "joingate.holdrole_cleared_body")

    @joingate_group.command(name="verify", description=app_commands.locale_str("cmd.joingate-verify.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(
        action=app_commands.locale_str("joingate.param_action"),
        channel=app_commands.locale_str("joingate.param_channel"),
        role=app_commands.locale_str("joingate.param_role"),
        hold_seconds=app_commands.locale_str("joingate.param_hold_seconds"),
        remind_seconds=app_commands.locale_str("joingate.param_remind_seconds"),
    )
    async def joingate_verify(self, ctx: commands.Context, action: str = None,
                              channel: discord.TextChannel = None, role: discord.Role = None,
                              hold_seconds: int = None, remind_seconds: int = None) -> None:
        """Turns the verification button on/off and sets its channel, role and timings.

**Usage:** `{prefix}joingate verify <enable|disable> [channel] [role] [hold_seconds] [remind_seconds]` • `/joingate verify action:<Enable|Disable>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if action is not None and action.lower() not in ("enable", "disable"):
            return await self._usage(ctx, loc)
        if hold_seconds is not None and not (0 <= int(hold_seconds) <= 2592000):
            return await self._usage(ctx, loc)
        if remind_seconds is not None and not (0 <= int(remind_seconds) <= 2592000):
            return await self._usage(ctx, loc)
        if action is None and channel is None and role is None and hold_seconds is None and remind_seconds is None:
            return await self._usage(ctx, loc)
        settings = await self._load_settings(ctx.guild.id)
        if action is not None:
            settings.verify_enabled = action.lower() == "enable"
        if channel is not None:
            settings.verify_channel_id = str(channel.id)
        if role is not None:
            settings.verified_role_id = str(role.id)
        if hold_seconds is not None:
            settings.verify_hold_seconds = int(hold_seconds)
        if remind_seconds is not None:
            settings.verify_remind_seconds = int(remind_seconds)
        if not await self._save_settings(ctx, settings):
            return
        if action is not None and action.lower() == "disable":
            await self._saved(ctx, loc, "joingate.verify_off_body")
        elif action is not None and action.lower() == "enable":
            channel_text = channel.mention if channel is not None else (f"<#{settings.verify_channel_id}>" if settings.verify_channel_id else t("joingate.value_off", loc))
            await self._saved(ctx, loc, "joingate.verify_on_body", channel=channel_text)
        elif channel is not None:
            await self._saved(ctx, loc, "joingate.verify_channel_body", channel=channel.mention)
        elif role is not None:
            await self._saved(ctx, loc, "joingate.verify_role_body", role=role.mention)
        elif hold_seconds is not None or remind_seconds is not None:
            await self._saved(ctx, loc, "joingate.verify_time_body", seconds=int(settings.verify_hold_seconds), remind=int(settings.verify_remind_seconds))
        else:
            await self._saved(ctx, loc, "joingate.saved_body")

    # -- name patterns ---------------------------------------------------------

    @joingate_group.command(name="pattern", description=app_commands.locale_str("cmd.joingate-pattern.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_PATTERN_CHOICES)
    @app_commands.describe(
        action=app_commands.locale_str("joingate.param_pattern_action"),
        pattern=app_commands.locale_str("joingate.param_pattern"),
    )
    async def joingate_pattern(self, ctx: commands.Context, action: str = None, pattern: str = None) -> None:
        """Adds, removes or lists blocked name patterns (regular expressions).

**Usage:** `{prefix}joingate pattern <add|remove|list> [pattern]` • `/joingate pattern action:<Add|Remove|List>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if not action or action.lower() not in ("add", "remove", "list"):
            return await self._usage(ctx, loc)
        settings = await self._load_settings(ctx.guild.id)
        verb = action.lower()
        if verb == "list":
            value = "\n".join(f"`{p}`" for p in settings.name_patterns)[:1000] or t("joingate.patterns_value_none", loc)
            embed = standard_embed(
                t("joingate.group_title", loc), t("joingate.saved_body", loc), _COLOR,
                thumbnail_url=bot_thumbnail(ctx.bot), footer="Kumiho • /joingate pattern",
                fields=[(t("joingate.pattern_list_field", loc), value, False)],
            )
            return await _send(ctx, embed=embed)
        text = str(pattern or "").strip()
        if not text:
            embed = usage_embed(t("joingate.pattern_empty_body", loc), description=t("joingate.pattern_empty_body", loc), locale=loc)
            return await _send(ctx, embed=embed)
        if verb == "add":
            if validate_name_pattern(text) is not None:
                embed = standard_embed(
                    t("joingate.pattern_invalid_body", loc, pattern=text), t("joingate.pattern_invalid_body", loc, pattern=text),
                    discord.Color.red(), thumbnail_url=bot_thumbnail(ctx.bot), footer="Kumiho • /joingate pattern",
                )
                return await _send(ctx, embed=embed)
            if text not in settings.name_patterns and len(settings.name_patterns) < 20:
                settings.name_patterns.append(text)
                if await self._save_settings(ctx, settings):
                    return await self._saved(ctx, loc, "joingate.pattern_added_body", pattern=text)
            return await self._saved(ctx, loc, "joingate.saved_body")
        # remove
        if text not in settings.name_patterns:
            embed = standard_embed(
                t("joingate.pattern_not_found_body", loc, pattern=text), t("joingate.pattern_not_found_body", loc, pattern=text),
                discord.Color.red(), thumbnail_url=bot_thumbnail(ctx.bot), footer="Kumiho • /joingate pattern",
            )
            return await _send(ctx, embed=embed)
        settings.name_patterns = [p for p in settings.name_patterns if p != text]
        if await self._save_settings(ctx, settings):
            await self._saved(ctx, loc, "joingate.pattern_removed_body", pattern=text)

    # -- holds review -----------------------------------------------------------

    @joingate_group.command(name="holds", description=app_commands.locale_str("cmd.joingate-holds.help"))
    @kumiho_check("owner")
    async def joingate_holds(self, ctx: commands.Context) -> None:
        """Lists the members currently held by the join gate.

**Usage:** `{prefix}joingate holds` • `/joingate holds`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        holds = []
        fetcher = getattr(self.bot.db, "fetch_join_gate_holds", None)
        if fetcher is not None and inspect.iscoroutinefunction(fetcher):
            try:
                holds = await fetcher(str(ctx.guild.id)) or []
            except Exception:
                log.warning("join gate: holds list failed guild_id=%s", ctx.guild.id, exc_info=True)
        if not holds:
            embed = standard_embed(
                t("joingate.holds_empty_title", loc), t("joingate.holds_empty_body", loc), _COLOR,
                thumbnail_url=bot_thumbnail(ctx.bot), footer="Kumiho • /joingate holds",
            )
            return await _send(ctx, embed=embed)
        lines = []
        for hold in holds[:25]:
            user_id = hold.get("user_id", "?")
            reasons = hold.get("reasons") or ""
            lines.append(f"<@{user_id}> (`{user_id}`) — {reasons}")
        embed = standard_embed(
            t("joingate.holds_title", loc), t("joingate.holds_title", loc), _COLOR,
            thumbnail_url=bot_thumbnail(ctx.bot), footer="Kumiho • /joingate holds",
            fields=[(t("joingate.holds_title", loc), "\n".join(lines)[:1000], False)],
        )
        await _send(ctx, embed=embed)

    @joingate_group.command(name="release", description=app_commands.locale_str("cmd.joingate-release.help"))
    @kumiho_check("owner")
    @app_commands.describe(member=app_commands.locale_str("joingate.param_member"))
    async def joingate_release(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Releases a held member from the join gate.

**Usage:** `{prefix}joingate release <member>` • `/joingate release member:<member>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if member is None:
            return await self._usage(ctx, loc)
        guild_id = str(ctx.guild.id)
        hold = None
        fetcher = getattr(self.bot.db, "fetch_join_gate_hold", None)
        if fetcher is not None and inspect.iscoroutinefunction(fetcher):
            try:
                hold = await fetcher(guild_id, str(member.id))
            except Exception:
                log.warning("join gate: hold lookup failed guild_id=%s member_id=%s", guild_id, member.id, exc_info=True)
        if hold is None:
            # A pending verification (no filter-hold row) can be released
            # the same way: clearing the pending state admits the member.
            pending_fetcher = getattr(self.bot.db, "fetch_join_verify_pending", None)
            if pending_fetcher is not None and inspect.iscoroutinefunction(pending_fetcher):
                try:
                    pending = await pending_fetcher(guild_id, str(member.id))
                except Exception:
                    pending = None
                if pending is not None:
                    hold = pending
        if hold is None:
            embed = standard_embed(
                t("joingate.hold_not_found_body", loc, member=member.mention),
                t("joingate.hold_not_found_body", loc, member=member.mention),
                discord.Color.red(), thumbnail_url=bot_thumbnail(ctx.bot), footer="Kumiho • /joingate release",
            )
            return await _send(ctx, embed=embed)
        deleter = getattr(self.bot.db, "delete_join_gate_hold", None)
        if deleter is not None and inspect.iscoroutinefunction(deleter):
            try:
                await deleter(guild_id, str(member.id))
            except Exception:
                log.warning("join gate: hold delete failed guild_id=%s member_id=%s", guild_id, member.id, exc_info=True)
        pending_deleter = getattr(self.bot.db, "delete_join_verify_pending", None)
        if pending_deleter is not None and inspect.iscoroutinefunction(pending_deleter):
            try:
                await pending_deleter(guild_id, str(member.id))
            except Exception:
                log.warning("join gate: pending delete failed guild_id=%s member_id=%s", guild_id, member.id, exc_info=True)
        # Drop the quarantine role again when the member still carries it.
        try:
            settings = await self._load_settings(ctx.guild.id)
            if settings.hold_role_id:
                hold_role = ctx.guild.get_role(int(settings.hold_role_id))
                if hold_role is not None and hold_role in (getattr(member, "roles", None) or []):
                    await member.remove_roles(hold_role, reason=t("joingate.release_admin_reason", loc, moderator=ctx.author.mention))
        except Exception:
            log.warning("join gate: release role removal failed guild_id=%s member_id=%s", guild_id, member.id, exc_info=True)
        logger_meth = getattr(self.bot.db, "log_admin_event", None)
        if logger_meth is not None and inspect.iscoroutinefunction(logger_meth):
            try:
                await logger_meth(guild_id, str(ctx.author.id), "JOIN_GATE_RELEASE", str(member.id), t("joingate.release_admin_reason", loc, moderator=ctx.author.mention))
            except Exception:
                log.warning("join gate: release admin log failed guild_id=%s member_id=%s", guild_id, member.id, exc_info=True)
        await self._saved(ctx, loc, "joingate.hold_released_body", member=member.mention, moderator=ctx.author.mention)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(JoinGate(bot))
