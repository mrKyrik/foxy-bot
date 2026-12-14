from __future__ import annotations
"""
Commands/administration/moderation.py
--------------------------------------
Server moderation commands — hybrid (prefix + slash) surface.

Slash tree (FINAL5-G1 grouping, was 22 top-level slots):
    Direct:        /kick, /purge, /warn, /modpanel
    /ban group:    ban, unban, softban
    /timeout grp:  timeout, untimeout
    /ses group:    mute, unmute, deafen, undeafen, disconnect, move
    /kanal group:  olustur, sil, nuke, slowmode
    /kayit group:  liste, uyarilar, uyari-sil

Prefix compatibility: every legacy top-level prefix name (`f.ban`,
`f.unban`, `f.vmute`, `f.slowmode`, ...) keeps working — either through
the group callback (ban/timeout), sub-command aliases (`f.ses vmute`),
or prefix-only shim commands that delegate to the same leaf body, so
no leaf behaviour was removed or changed.

All handlers defer first (``ctx.defer(ephemeral=True)``) and answer via
``core.embed`` helpers. Every action is logged (Python logging +
ADMIN-EVENTS.db).
"""

from core.checks import kumiho_check, evaluate_kumiho_permissions, CommandDisabled, CommandNotAllowed
import inspect
import logging
import typing
import re
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from core.embed import (
    bot_thumbnail,
    error_embed,
    panel_denial_text,
    standard_embed,
    success_embed,
    usage_embed,
)

log = logging.getLogger(__name__)

from core import i18n_store  # noqa: E402
from core.i18n import SUPPORTED_LOCALES  # noqa: E402
from core.i18n import plural as _plural  # noqa: E402
from core.i18n import t as _t  # noqa: E402


# ---------------------------------------------------------------------------
# Locale helpers (I18N-D5): resolve once per handler, then t("mod.*", loc).
# DB-less / non-coroutine DBs (unit-test fakes) keep the legacy "tr" surface,
# matching main._resolve_ctx_locale; real DBs use the user > guild > en chain.
# ---------------------------------------------------------------------------

async def _resolve_loc(bot, *, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale for a moderation surface."""
    db = getattr(bot, "db", None)
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        loc = await i18n_store.resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("moderation: locale resolution failed; falling back to tr")
        return "tr"
    return loc if loc in SUPPORTED_LOCALES else "tr"


async def _resolve_loc_for_ctx(ctx) -> str:
    """Resolve locale from a commands.Context (prefix or hybrid)."""
    guild = getattr(ctx, "guild", None)
    return await _resolve_loc(
        getattr(ctx, "bot", None),
        user_id=getattr(getattr(ctx, "author", None), "id", None),
        guild_id=getattr(guild, "id", None) if guild is not None else None,
        interaction=getattr(ctx, "interaction", None),
    )


async def _resolve_loc_for_interaction(bot, interaction) -> str:
    """Resolve locale from a discord.Interaction (panel/view/modal paths)."""
    guild = getattr(interaction, "guild", None)
    return await _resolve_loc(
        bot,
        user_id=getattr(getattr(interaction, "user", None), "id", None),
        guild_id=getattr(guild, "id", None) if guild is not None else None,
        interaction=interaction,
    )


async def _cog_interaction_loc(moderation_cog, interaction) -> str:
    """Resolve locale via the cog helper; mock cogs degrade to legacy "tr"."""
    fn = getattr(moderation_cog, "_interaction_loc", None)
    if fn is None:
        return "tr"
    try:
        loc = await fn(interaction)
    except Exception:
        return "tr"
    return loc if loc in SUPPORTED_LOCALES else "tr"

# ---------------------------------------------------------------------------
# Visual standard — docs/slash-migration/PLAN.md §3.3 colour palette
# ---------------------------------------------------------------------------
COLOR_SUCCESS = discord.Color.from_str("#2ECC71")
COLOR_ERROR = discord.Color.from_str("#E74C3C")
COLOR_WARNING = discord.Color.from_str("#E67E22")
COLOR_INFO = discord.Color.from_str("#5865F2")
COLOR_NEUTRAL = discord.Color.from_str("#95A5A6")


def _footer(command: str) -> str:
    """Embed footer text: ``Kumiho • /<command>``."""
    return f"Kumiho • /{command}"


# Labels are catalog keys (mod.slowmode_choice_*), resolved per interaction
# locale in slowmode_seconds_autocomplete; values stay fixed choice values.
SLOWMODE_CHOICES: tuple[tuple[str, str], ...] = (
    ("mod.slowmode_choice_off", "off"),
    ("mod.slowmode_choice_5s", "5"),
    ("mod.slowmode_choice_10s", "10"),
    ("mod.slowmode_choice_30s", "30"),
    ("mod.slowmode_choice_60s", "60"),
    ("mod.slowmode_choice_300s", "300"),
)


async def slowmode_seconds_autocomplete(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[str]]:
    """Preset duration suggestions for the ``slowmode`` ``seconds`` option."""
    loc = await _resolve_loc_for_interaction(
        getattr(interaction, "client", None), interaction
    )
    needle = (current or "").strip().lower()
    choices: list[app_commands.Choice[str]] = []
    for label_key, value in SLOWMODE_CHOICES:
        label = _t(label_key, loc)
        if needle and needle not in label.lower() and needle not in value:
            continue
        choices.append(app_commands.Choice(name=label, value=value))
    return choices[:25]


class Moderation(commands.Cog):
    """Server moderation commands. Every action is logged to the database."""

    category = "Moderasyon"
    category_emoji = "🔨"

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Moderasyon"
        self.category_emoji = "🔨"
        self.bot = bot

    # -- anti-nuke panic-lock gate (GAP-B2) --------------------------------
    # While a guild is panic-locked, every moderation command in this cog
    # is refused with a localized notice. The panic commands themselves
    # live in Commands/antinuke.py, so unlocking is never blocked by
    # this gate. The check fails open (commands allowed) when the DB or
    # settings cannot be read: a broken settings lookup must never lock
    # a guild out of moderation forever.
    async def _panic_locked(self, guild_id) -> bool:
        try:
            from core.anti_nuke import is_guild_locked

            return bool(await is_guild_locked(getattr(self.bot, "db", None), guild_id))
        except Exception:
            log.warning("anti-nuke: panic-lock check failed; allowing command", exc_info=True)
            return False

    async def _panic_refusal(self, ctx, loc, footer_key="") -> bool:
        """Send the localized panic-lock refusal; True when the guild is locked.

        Body-level enforcement for warn/kick/ban/timeout: the cog-level
        gate covers normal dispatch, but direct callback invocation
        (confirm views, panel delegation, emulator surfaces) bypasses
        cog checks, so the four destructive bodies re-check here.
        """
        guild = getattr(ctx, "guild", None)
        if guild is None or not await self._panic_locked(getattr(guild, "id", None)):
            return False
        await ctx.send(embed=error_embed(
            _t("antinuke.lock_title", loc),
            _t("antinuke.locked_body", loc),
            thumbnail_url=bot_thumbnail(getattr(ctx, "bot", None)),
            footer=_footer(footer_key or "antinuke"),
        ), ephemeral=True)
        return True

    async def cog_check(self, ctx: commands.Context) -> bool:
        """Refuse prefix moderation commands while panic-locked."""
        guild = getattr(ctx, "guild", None)
        if guild is None:
            return True
        if await self._panic_locked(guild.id):
            raise CommandDisabled(key="antinuke.locked_body")
        return True

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """Refuse slash moderation commands while panic-locked."""
        guild = getattr(interaction, "guild", None)
        if guild is None:
            return True
        if await self._panic_locked(guild.id):
            raise CommandDisabled(key="antinuke.locked_body")
        return True

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    async def _can_use_panel(self, interaction: discord.Interaction) -> bool:
        """Re-evaluate permission on every panel step.

        Cog methods called directly bypass @kumiho_check, so button/modal/
        confirmation steps use this helper. Fail-closed (deny) on error.
        """
        try:
            return bool(await evaluate_kumiho_permissions(interaction, "modpanel", "owner"))
        except Exception:
            return False

    async def _interaction_loc(self, interaction: discord.Interaction) -> str:
        """Resolve the effective locale for a panel interaction."""
        return await _resolve_loc_for_interaction(getattr(self, "bot", None), interaction)

    async def _panel_ctx(self, interaction: discord.Interaction):
        """Build a fake ctx AFTER defer (get_context before defer is forbidden)."""
        ctx = await self.bot.get_context(interaction.message)
        ctx.author = interaction.user
        return ctx

    async def _reauthorize(self, interaction: discord.Interaction, cmd_name: str) -> bool:
        """Re-evaluate the command-specific permission at confirm/undo time.

        The panel flow uses the `modpanel` key; confirmations opened
        directly from a command are checked under their own command name.
        Fail-closed (False) on error. A panic-locked guild additionally
        refuses here so an already-open panel cannot execute a
        moderation action after the lock tripped.
        """
        try:
            guild = getattr(interaction, "guild", None)
            if guild is not None and await self._panic_locked(guild.id):
                return False
            return bool(await evaluate_kumiho_permissions(interaction, cmd_name, "owner"))
        except Exception:
            return False

    @staticmethod
    def _is_confirmed(ctx) -> bool:
        """Confirmed-ctx flag (set by ModConfirmView before executing)."""
        return bool(getattr(ctx, "_kumiho_confirmed", False))

    async def _send_command_confirm(self, ctx, action, payload, summary,
                                    preview: typing.Optional[str] = None,
                                    irreversible: typing.Optional[bool] = None):
        """Show the confirmation view for a direct (non-panel) command via ctx.send."""
        loc = await _resolve_loc_for_ctx(ctx)
        embed = standard_embed(
            _t("mod.confirm_title", loc),
            _confirm_embed_text(summary, preview, irreversible, loc),
            COLOR_WARNING,
            footer=_footer(action),
        )
        view = ModConfirmView(self, owner_id=ctx.author.id, action=action,
                              payload=payload, summary=summary, cmd_name=action, loc=loc)
        await ctx.send(embed=embed, view=view, ephemeral=True)
        return view

    async def _log(
        self,
        ctx: commands.Context,
        action_type: str,
        target_id: int,
        reason: str,
    ) -> None:
        """Log the action to Python logging + ADMIN-EVENTS.db."""
        # Master Log Architecture trigger
        self.bot.dispatch("mod_action", ctx, action_type.lower(), target_id, reason)

        await ctx.bot.db.log_admin_event(
            guild_id=ctx.guild.id,
            admin_id=ctx.author.id,
            action_type=action_type,
            target_id=target_id,
            reason=reason,
        )

    async def can_moderate(self, ctx: commands.Context, user: discord.Member) -> bool:
        """Hierarchy and bot-permission checks."""
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        # Server-owner check (owner bypass)
        if ctx.author.id == ctx.guild.owner_id:
            pass  # Server owner always passes
        elif user.id == ctx.guild.owner_id:
            await ctx.send(embed=error_embed(
                _t("mod.err_hierarchy_title", loc),
                _t("mod.err_hierarchy_owner", loc),
                thumbnail_url=thumb,
                footer=_footer("modpanel"),
            ), ephemeral=True)
            return False
        elif user.top_role.position >= ctx.author.top_role.position:
            await ctx.send(embed=error_embed(
                _t("mod.err_hierarchy_title", loc),
                _t("mod.err_hierarchy_equal", loc),
                thumbnail_url=thumb,
                footer=_footer("modpanel"),
            ), ephemeral=True)
            return False

        # Bot hierarchy check
        if ctx.guild.me.top_role.position <= user.top_role.position and user.id != ctx.guild.owner_id:
            await ctx.send(embed=error_embed(
                _t("mod.err_bot_hierarchy_title", loc),
                _t("mod.err_bot_hierarchy", loc),
                thumbnail_url=thumb,
                footer=_footer("modpanel"),
            ), ephemeral=True)
            return False

        return True

    # ==================================================================
    # Member commands
    # ==================================================================

    @commands.hybrid_command(
        name="kick",
        description=app_commands.locale_str("cmd.kick.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(kick_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_kick_user"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def kick(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        *,
        reason: str = "",
    ) -> None:
        """Kick a user from the server.

**Usage:** `{prefix}kick <@member> [reason]` • `/kick user:@member reason:reason`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if await self._panic_refusal(ctx, loc, "kick"):
            return
        if user is None:
            return await ctx.send(
                embed=usage_embed(
                    _t("mod.usage_kick", loc),
                    description=_t("mod.usage_kick_desc", loc),
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("kick", self, owner_id=ctx.author.id, loc=loc),
                ephemeral=True,
            )

        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_kick", loc),
                thumbnail_url=thumb,
                footer=_footer("kick"),
            ), ephemeral=True)

        if not await self.can_moderate(ctx, user):
            return

        if not self._is_confirmed(ctx):
            await self._send_command_confirm(
                ctx, "kick", {"member": user, "reason": reason},
                _t("mod.kick_confirm_summary", loc, mention=user.mention, reason=reason),
                preview=_t("mod.kick_confirm_preview", loc),
                irreversible=True)
            return

        await user.kick(reason=reason)
        await self._log(ctx, "KICK", user.id, reason)

        embed = success_embed(
            _t("mod.kick_done_title", loc),
            _t("mod.kick_done_body", loc, mention=user.mention, reason=reason),
            thumbnail_url=thumb,
            footer=_footer("kick"),
            fields=[
                (_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True),
                (_t("mod.field_actor", loc), ctx.author.mention, True),
            ],
        )
        await ctx.send(embed=embed)

    @commands.hybrid_group(
        name="ban",
        invoke_without_command=True,
        description=app_commands.locale_str("mod.help_ban_group"),
    )
    @kumiho_check("owner")
    async def ban_group(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        *,
        reason: str = "",
    ) -> None:
        """Ban group entry point.

        Slash: pick a sub-command (`/ban ban|unban|softban`). Legacy
        prefix: bare `f.ban <@member> [reason]` keeps working by
        delegating to the ban leaf with the same parameters.

        **Usage:** `{prefix}ban <@member> [reason]` • `/ban ban user:@member reason:reason`"""
        await self.ban(ctx, user, reason=reason)

    @ban_group.command(
        name="ban",
        description=app_commands.locale_str("cmd.ban.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_ban_user"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def ban(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        *,
        reason: str = "",
    ) -> None:
        """Ban a member from the server.

**Usage:** `{prefix}ban ban <@member> [reason]` • `/ban ban user:@member reason:reason`
Legacy prefix `f.ban <@member> [reason]` also works (group callback delegates here)."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if await self._panic_refusal(ctx, loc, "ban ban"):
            return
        if user is None:
            return await ctx.send(
                embed=usage_embed(
                    _t("mod.usage_ban", loc),
                    description=_t("mod.usage_ban_desc", loc),
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("ban", self, owner_id=ctx.author.id, loc=loc),
                ephemeral=True,
            )

        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_ban", loc),
                thumbnail_url=thumb,
                footer=_footer("ban ban"),
            ), ephemeral=True)

        if not await self.can_moderate(ctx, user):
            return

        if not self._is_confirmed(ctx):
            await self._send_command_confirm(
                ctx, "ban", {"member": user, "reason": reason},
                _t("mod.ban_confirm_summary", loc, mention=user.mention, reason=reason),
                preview=_t("mod.ban_confirm_preview", loc),
                irreversible=False)
            return

        await user.ban(reason=reason)
        await self._log(ctx, "BAN", user.id, reason)

        ban_user_id = user.id

        async def _undo_ban(interaction):
            undo_loc = await _cog_interaction_loc(self, interaction)
            undo_ctx = await self._panel_ctx(interaction)
            undo_ctx._kumiho_confirmed = True
            await self.unban(undo_ctx, ban_user_id, reason=_t("mod.reason_ban_undo", undo_loc))
            return _t("mod.ban_undo_result", undo_loc, user_id=ban_user_id)

        embed = success_embed(
            _t("mod.ban_done_title", loc),
            _t("mod.ban_done_body", loc, mention=user.mention, reason=reason),
            thumbnail_url=thumb,
            footer=_footer("ban ban"),
            fields=[
                (_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True),
                (_t("mod.field_actor", loc), ctx.author.mention, True),
            ],
        )
        await ctx.send(embed=embed, view=ModUndoView(
            self, owner_id=ctx.author.id, on_undo=_undo_ban, cmd_name="unban",
            summary=_t("mod.ban_undo_summary", loc, mention=user.mention), loc=loc))

    @ban_group.command(
        name="unban",
        description=app_commands.locale_str("cmd.unban.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    @app_commands.describe(
        user_id=app_commands.locale_str("mod.param_unban_user_id"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def unban(
        self,
        ctx: commands.Context,
        user_id: int,
        *,
        reason: str = "",
    ) -> None:
        """Remove a member's ban.

**Usage:** `{prefix}ban unban <user_id> [reason]` • `/ban unban user_id:123456789 reason:reason`
Legacy prefix `f.unban` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        reason = reason or _t("mod.reason_not_specified", loc)
        thumb = bot_thumbnail(ctx.bot)
        try:
            user = await self.bot.fetch_user(user_id)
            await ctx.guild.unban(user, reason=reason)
            await self._log(ctx, "UNBAN", user_id, reason)

            embed = success_embed(
                _t("mod.unban_done_title", loc),
                _t("mod.unban_done_body", loc, user=user, reason=reason),
                thumbnail_url=thumb,
                footer=_footer("ban unban"),
                fields=[
                    (_t("mod.field_user_id", loc), f"`{user_id}`", True),
                    (_t("mod.field_actor", loc), ctx.author.mention, True),
                ],
            )
            await ctx.send(embed=embed)
        except discord.NotFound:
            await ctx.send(embed=error_embed(
                _t("mod.unban_not_found_title", loc),
                _t("mod.unban_not_found_body", loc, user_id=user_id),
                thumbnail_url=thumb,
                footer=_footer("ban unban"),
            ))

    @ban_group.command(
        name="softban",
        description=app_commands.locale_str("cmd.softban.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_softban_user"),
        days=app_commands.locale_str("mod.param_softban_days"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def softban(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        days: typing.Optional[int] = 7,
        *,
        reason: str = "",
    ) -> None:
        """Ban a member, delete their recent messages, then instantly unban.

**Usage:** `{prefix}ban softban <@member> [days] [reason]` • `/ban softban user:@member days:7 reason:reason`
Legacy prefix `f.softban` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if user is None:
            return await ctx.send(
                embed=usage_embed(
                    _t("mod.usage_softban", loc),
                    description=_t("mod.usage_softban_desc", loc),
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("softban", self, owner_id=ctx.author.id, loc=loc),
                ephemeral=True,
            )

        reason = reason or _t("mod.softban_default_reason", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_softban", loc),
                thumbnail_url=thumb,
                footer=_footer("ban softban"),
            ))

        if not await self.can_moderate(ctx, user):
            return

        if not self._is_confirmed(ctx):
            preview_days = max(1, min(days or 7, 7))
            await self._send_command_confirm(
                ctx, "softban", {"member": user, "days": days, "reason": reason},
                _t("mod.softban_confirm_summary", loc, mention=user.mention, reason=reason),
                preview=_t("mod.softban_confirm_preview", loc, days=preview_days),
                irreversible=True)
            return

        delete_days = max(1, min(days or 7, 7))
        user_id = user.id
        user_mention = user.mention

        try:
            await ctx.guild.ban(user, reason=f"Softban: {reason}", delete_message_days=delete_days)
            await ctx.guild.unban(discord.Object(id=user_id), reason=_t("mod.softban_auto_unban_reason", loc))
            await self._log(ctx, "SOFTBAN", user_id, _t("mod.softban_log_reason", loc, days=delete_days, reason=reason))

            embed = success_embed(
                _t("mod.softban_done_title", loc),
                _t("mod.softban_done_body", loc, mention=user_mention, days=delete_days),
                thumbnail_url=thumb,
                footer=_footer("ban softban"),
                fields=[
                    (_t("mod.field_target_user", loc), f"{user} (`{user_id}`)", True),
                    (_t("mod.field_message_cleanup", loc), _t("mod.softban_cleanup_value", loc, days=delete_days), True),
                    (_t("mod.field_justification", loc), f"```{reason}```", False),
                ],
            )
            await ctx.send(embed=embed)
        except discord.HTTPException:
            log.exception("Softban failed for user %s", user_id)
            await ctx.send(embed=error_embed(
                _t("mod.softban_failed_title", loc),
                _t("mod.softban_failed_body", loc),
                thumbnail_url=thumb,
                footer=_footer("ban softban"),
            ))


    # Legacy prefix-only shims: same leaf bodies, no slash slot consumed.
    @commands.command(name="unban", description="Removes a banned user's server ban (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    async def unban_prefix(
        self, ctx: commands.Context, user_id: int, *, reason: str = ""
    ) -> None:
        """Legacy prefix alias for `/ban unban` (same leaf body)."""
        await self.unban(ctx, user_id, reason=reason)

    @commands.command(name="softban", description="Bans a member, deletes their recent messages, then instantly unbans (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    async def softban_prefix(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        days: typing.Optional[int] = 7,
        *,
        reason: str = "",
    ) -> None:
        """Legacy prefix alias for `/ban softban` (same leaf body)."""
        await self.softban(ctx, user, days, reason=reason)

    @commands.hybrid_group(
        name="timeout",
        invoke_without_command=True,
        description=app_commands.locale_str("mod.help_timeout_group"),
    )
    @kumiho_check("owner")
    async def timeout_group(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        minutes: typing.Optional[int] = None,
        *,
        reason: str = "",
    ) -> None:
        """Timeout group entry point.

        Slash: pick a sub-command (`/timeout timeout|untimeout`). Legacy
        prefix: bare `f.timeout <@member> [minutes] [reason]` keeps
        working by delegating to the timeout leaf.

        **Usage:** `{prefix}timeout <@member> [minutes] [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`"""
        await self.timeout(ctx, user, minutes, reason=reason)

    @timeout_group.command(
        name="timeout",
        description=app_commands.locale_str("cmd.timeout.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(moderate_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_timeout_user"),
        minutes=app_commands.locale_str("mod.param_timeout_minutes"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def timeout(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        minutes: typing.Optional[int] = None,
        *,
        reason: str = "",
    ) -> None:
        """Timeout a member for the given duration.

**Usage:** `{prefix}timeout timeout <@member> <minutes> [reason]` • `/timeout timeout user:@member minutes:10 reason:reason`
Legacy prefix `f.timeout <@member> [minutes] [reason]` also works (group callback)."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if await self._panic_refusal(ctx, loc, "timeout timeout"):
            return
        if user is None:
            return await ctx.send(
                embed=usage_embed(
                    _t("mod.usage_timeout", loc),
                    description=_t("mod.usage_timeout_desc", loc),
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("timeout", self, owner_id=ctx.author.id, loc=loc),
                ephemeral=True,
            )
        if minutes is None:
            minutes = 10

        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_generic", loc),
                thumbnail_url=thumb,
                footer=_footer("timeout timeout"),
            ))

        if not await self.can_moderate(ctx, user):
            return

        if minutes > 40320:
            return await ctx.send(embed=error_embed(
                _t("mod.err_limit_title", loc),
                _t("mod.timeout_limit_body", loc),
                thumbnail_url=thumb,
                footer=_footer("timeout timeout"),
            ))

        duration = timedelta(minutes=minutes)
        await user.timeout(duration, reason=reason)
        await self._log(ctx, "TIMEOUT", user.id, _t("mod.timeout_log_reason", loc, minutes=minutes, reason=reason))

        timed_out_member = user

        async def _undo_timeout(interaction):
            undo_loc = await _cog_interaction_loc(self, interaction)
            undo_ctx = await self._panel_ctx(interaction)
            undo_ctx._kumiho_confirmed = True
            member = timed_out_member
            guild = getattr(interaction, "guild", None) or undo_ctx.guild
            if guild is not None and getattr(guild, "get_member", None):
                member = guild.get_member(timed_out_member.id) or timed_out_member
            await self.untimeout(undo_ctx, member, reason=_t("mod.reason_timeout_undo", undo_loc))
            return _t("mod.timeout_undo_result", undo_loc, mention=member.mention)

        embed = standard_embed(
            _t("mod.timeout_done_title", loc),
            _t("mod.timeout_done_body", loc, mention=user.mention, minutes=minutes, reason=reason),
            COLOR_WARNING,
            thumbnail_url=thumb,
            footer=_footer("timeout timeout"),
            fields=[
                (_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True),
                (_t("mod.field_duration", loc), _t("mod.timeout_duration_value", loc, minutes=minutes), True),
                (_t("mod.field_actor", loc), ctx.author.mention, True),
            ],
        )
        await ctx.send(embed=embed, view=ModUndoView(
            self, owner_id=ctx.author.id, on_undo=_undo_timeout, cmd_name="untimeout",
            summary=_t("mod.timeout_undo_summary", loc, mention=user.mention), loc=loc))

    @timeout_group.command(
        name="untimeout",
        description=app_commands.locale_str("cmd.untimeout.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(moderate_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_untimeout_user"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def untimeout(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        *,
        reason: str = "",
    ) -> None:
        """Remove a member's timeout.

**Usage:** `{prefix}timeout untimeout <@member> [reason]` • `/timeout untimeout user:@member reason:reason`
Legacy prefix `f.untimeout` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if user is None:
            return await ctx.send(
                embed=usage_embed(
                    _t("mod.usage_untimeout", loc),
                    description=_t("mod.usage_untimeout_desc", loc),
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("timeout", self, owner_id=ctx.author.id, loc=loc),
                ephemeral=True,
            )

        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_generic", loc),
                thumbnail_url=thumb,
                footer=_footer("timeout untimeout"),
            ))

        if not await self.can_moderate(ctx, user):
            return

        await user.timeout(None, reason=reason)
        await self._log(ctx, "UNTIMEOUT", user.id, reason)

        embed = success_embed(
            _t("mod.untimeout_done_title", loc),
            _t("mod.untimeout_done_body", loc, mention=user.mention, reason=reason),
            thumbnail_url=thumb,
            footer=_footer("timeout untimeout"),
            fields=[
                (_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True),
                (_t("mod.field_actor", loc), ctx.author.mention, True),
            ],
        )
        await ctx.send(embed=embed)


    # Legacy prefix-only shims: same leaf bodies, no slash slot consumed.
    @commands.command(name="untimeout", description="Removes a member's timeout (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(moderate_members=True)
    async def untimeout_prefix(
        self, ctx: commands.Context, user: typing.Optional[discord.Member] = None, *, reason: str = ""
    ) -> None:
        """Legacy prefix alias for `/timeout untimeout` (same leaf body)."""
        await self.untimeout(ctx, user, reason=reason)

    # ==================================================================
    # Message commands
    # ==================================================================

    @commands.hybrid_command(
        name="purge",
        description=app_commands.locale_str("cmd.purge.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_messages=True)
    @app_commands.describe(
        amount=app_commands.locale_str("mod.param_purge_amount"),
    )
    async def purge(
        self, ctx: commands.Context, amount: typing.Optional[int] = None
    ) -> None:
        """Bulk-deletes messages in the channel.

**Usage:** `{prefix}purge [amount]` • `/purge amount:25`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if amount is None:
            return await ctx.send(
                embed=usage_embed(
                    _t("mod.usage_purge", loc),
                    description=_t("mod.purge_usage_desc", loc),
                    thumbnail_url=thumb,
                ),
                view=ModPanelView(self, owner_id=ctx.author.id, loc=loc),
                ephemeral=True,
            )

        if amount < 1 or amount > 500:
            return await ctx.send(embed=error_embed(
                _t("mod.err_invalid_amount_title", loc),
                _t("mod.err_invalid_amount_body", loc),
                thumbnail_url=thumb,
                footer=_footer("purge"),
            ))

        if not self._is_confirmed(ctx):
            preview = format_purge_preview(
                amount, await channel_purge_preview(ctx.channel, amount), loc)
            await self._send_command_confirm(
                ctx, "purge", {"amount": amount},
                _t("mod.purge_confirm_summary", loc, channel=getattr(ctx.channel, "mention", None) or _t("mod.this_channel", loc)),
                preview=preview, irreversible=True)
            return

        try:
            deleted = await ctx.channel.purge(limit=amount + 1)
            deleted_count = len(deleted) - 1
            # The mod-log row must carry the channel target plus capped
            # deleted-message samples (author + truncated content), not
            # just the count; the invoking command message is excluded.
            invoke_msg = getattr(ctx, "message", None)
            exclude_ids = {invoke_msg.id} if invoke_msg is not None else set()
            purge_reason = format_purge_log_reason(
                _plural("mod.purge_log_reason", deleted_count, loc),
                deleted,
                exclude_ids=exclude_ids,
                loc=loc,
                channel_label=format_modlog_target(
                    getattr(ctx, "guild", None), "PURGE", ctx.channel.id),
            )
            await self._log(ctx, "PURGE", ctx.channel.id, purge_reason)

            embed = success_embed(
                _t("mod.purge_done_title", loc),
                _plural("mod.purge_done_body", deleted_count, loc),
                thumbnail_url=thumb,
                footer=_footer("purge"),
            )
            msg = await ctx.send(embed=embed)
            try:
                await msg.delete(delay=5)
            except discord.HTTPException:
                pass
        except discord.HTTPException:
            log.exception("Purge failed in channel %s", ctx.channel.id)
            await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.purge_failed_body", loc),
                thumbnail_url=thumb,
                footer=_footer("purge"),
            ))

    @commands.hybrid_group(
        name="kanal",
        invoke_without_command=True,
        description=app_commands.locale_str("mod.help_kanal_group"),
    )
    @kumiho_check("owner")
    async def kanal_group(self, ctx: commands.Context) -> None:
        """Channel group entry point: list sub-commands.

        **Usage:** `{prefix}kanal <olustur|sil|nuke|slowmode>` • `/kanal slowmode seconds:10`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        await ctx.send(embed=standard_embed(
            _t("mod.kanal_group_title", loc),
            _t("mod.kanal_group_body", loc),
            COLOR_INFO,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=_footer("kanal"),
            fields=[(_t("mod.field_subcommands", loc), "`/kanal olustur` · `/kanal sil` · `/kanal nuke` · `/kanal slowmode`", False)],
        ), ephemeral=True)


    @kanal_group.command(
        name="slowmode",
        aliases=["yavasmod", "slow"],
        description=app_commands.locale_str("cmd.slowmode.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    @app_commands.describe(
        seconds=app_commands.locale_str("mod.param_slowmode_seconds"),
        channel=app_commands.locale_str("mod.param_slowmode_channel"),
    )
    @app_commands.autocomplete(seconds=slowmode_seconds_autocomplete)
    async def slowmode(
        self,
        ctx: commands.Context,
        seconds: str = "0",
        channel: typing.Optional[discord.TextChannel] = None,
    ) -> None:
        """Set the channel slowmode delay.

**Usage:** `{prefix}kanal slowmode <seconds/off> [#channel]` • `/kanal slowmode seconds:10 channel:#channel`
Legacy prefix `f.slowmode` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        target_channel = channel or ctx.channel
        sec_str = (seconds or "").lower().replace("sn", "").replace("s", "")
        if sec_str in ("off", "kapat", "0", "none", ""):
            delay = 0
        elif sec_str.isdigit():
            delay = int(sec_str)
        else:
            return await ctx.send(
                embed=usage_embed(
                    _t("mod.usage_slowmode", loc),
                    description=_t("mod.slowmode_invalid_usage_desc", loc),
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )

        if delay < 0 or delay > 21600:
            return await ctx.send(embed=error_embed(
                _t("mod.err_invalid_duration_title", loc),
                _t("mod.slowmode_invalid_duration_body", loc),
                thumbnail_url=thumb,
                footer=_footer("kanal slowmode"),
            ))

        try:
            previous_delay = getattr(target_channel, "slowmode_delay", 0) or 0
            await target_channel.edit(slowmode_delay=delay, reason=_t("mod.slowmode_audit_reason", loc, author=ctx.author))
            await self._log(ctx, "SLOWMODE", target_channel.id, _t("mod.slowmode_log_reason", loc, delay=delay))

            if delay == 0:
                embed = success_embed(
                    _t("mod.slowmode_off_title", loc),
                    _t("mod.slowmode_off_body", loc, channel=target_channel.mention),
                    thumbnail_url=thumb,
                    footer=_footer("kanal slowmode"),
                )
            else:
                embed = standard_embed(
                    _t("mod.slowmode_on_title", loc),
                    _t("mod.slowmode_on_body", loc, channel=target_channel.mention, delay=delay),
                    COLOR_INFO,
                    thumbnail_url=thumb,
                    footer=_footer("kanal slowmode"),
                    fields=[
                        (_t("mod.field_channel", loc), target_channel.mention, True),
                        (_t("mod.field_delay", loc), _t("mod.slowmode_delay_value", loc, delay=delay), True),
                        (_t("mod.field_actor", loc), ctx.author.mention, True),
                    ],
                )

            async def _undo_slowmode(interaction):
                undo_loc = await _cog_interaction_loc(self, interaction)
                undo_ctx = await self._panel_ctx(interaction)
                undo_ctx._kumiho_confirmed = True
                await self.slowmode(undo_ctx, seconds=str(previous_delay),
                                    channel=target_channel)
                return _t("mod.slowmode_undo_result", undo_loc, channel=target_channel.mention, delay=previous_delay)

            await ctx.send(embed=embed, view=ModUndoView(
                self, owner_id=ctx.author.id, on_undo=_undo_slowmode, cmd_name="slowmode",
                summary=_t("mod.slowmode_undo_summary", loc, channel=target_channel.mention), loc=loc))
        except discord.HTTPException:
            log.exception("Slowmode update failed for channel %s", target_channel.id)
            await ctx.send(embed=error_embed(
                _t("mod.err_hata_title", loc),
                _t("mod.slowmode_failed_body", loc),
                thumbnail_url=thumb,
                footer=_footer("kanal slowmode"),
            ))


    # Legacy prefix-only shims for channel commands (no slash slot).
    @commands.command(name="create_channel", description="Creates a new text channel in the server (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def create_channel_prefix(self, ctx: commands.Context, *, channel_name: str) -> None:
        """Legacy prefix alias for `/kanal olustur` (same leaf body)."""
        await self.create_channel(ctx, channel_name=channel_name)

    @commands.command(name="delete_channel", description="Permanently deletes the given text channel (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def delete_channel_prefix(self, ctx: commands.Context, channel: discord.TextChannel) -> None:
        """Legacy prefix alias for `/kanal sil` (same leaf body)."""
        await self.delete_channel(ctx, channel)

    @commands.command(name="nuke", description="Resets a channel by cloning it and deleting the old one (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def nuke_prefix(self, ctx: commands.Context, channel: typing.Optional[discord.TextChannel] = None) -> None:
        """Legacy prefix alias for `/kanal nuke` (same leaf body)."""
        await self.nuke(ctx, channel)

    @commands.command(name="slowmode", aliases=["yavasmod", "slow"], description="Sets the channel slowmode delay (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def slowmode_prefix(self, ctx: commands.Context, seconds: str = "0", channel: typing.Optional[discord.TextChannel] = None) -> None:
        """Legacy prefix alias for `/kanal slowmode` (same leaf body)."""
        await self.slowmode(ctx, seconds, channel)

    # ==================================================================
    # Warning system (/warn direct; /kayit group below)
    # ==================================================================

    @commands.hybrid_command(
        name="warn",
        description=app_commands.locale_str("cmd.warn.help"),
    )
    @kumiho_check("owner")
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_warn_user"),
        reason=app_commands.locale_str("mod.param_warn_reason"),
    )
    async def warn(
        self,
        ctx: commands.Context,
        user: discord.Member,
        *,
        reason: str = "",
    ) -> None:
        """Warn a user and record it in the database.

**Usage:** `{prefix}warn <@member> [reason]` • `/warn user:@member reason:reason`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if await self._panic_refusal(ctx, loc, "warn"):
            return
        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_warn", loc),
                thumbnail_url=thumb,
                footer=_footer("warn"),
            ))

        if not await self.can_moderate(ctx, user):
            return

        db = self.bot.db
        await db.execute(
            """
            INSERT INTO warns (guild_id, user_id, mod_id, reason)
            VALUES (?, ?, ?, ?)
            """,
            str(ctx.guild.id), str(user.id), str(ctx.author.id), reason[:1000],
        )
        await self._log(ctx, "WARN", user.id, reason[:1000])

        # Fetch the user's total warning count
        rows = await db.fetchall(
            "SELECT warn_id FROM warns WHERE guild_id=? AND user_id=?",
            str(ctx.guild.id), str(user.id),
        )
        total = len(rows)

        # Undo needs the just-inserted warn_id (execute() returns None);
        # take the largest id among this user's rows. Fake/legacy DBs may
        # not surface ids -- the undo closure re-resolves then.
        warn_id = None
        for _r in rows or []:
            try:
                _v = _r["warn_id"]
            except Exception:
                continue
            if _v is not None and (warn_id is None or int(_v) > int(warn_id)):
                warn_id = int(_v)

        async def _undo_warn(interaction):
            undo_ctx = await self._panel_ctx(interaction)
            target_warn_id = warn_id
            if target_warn_id is None:
                _rows = await undo_ctx.bot.db.fetchall(
                    "SELECT warn_id FROM warns WHERE guild_id=? AND user_id=? AND mod_id=?",
                    str(ctx.guild.id), str(user.id), str(ctx.author.id),
                )
                for _r in _rows or []:
                    try:
                        _v = _r["warn_id"]
                    except Exception:
                        continue
                    if _v is not None and (target_warn_id is None or int(_v) > int(target_warn_id)):
                        target_warn_id = int(_v)
            if target_warn_id is None:
                raise ValueError("warn undo: warn_id bulunamadi")
            await undo_ctx.bot.db.execute(
                "DELETE FROM warns WHERE warn_id=?", target_warn_id
            )
            undo_loc = await _cog_interaction_loc(self, interaction)
            await self._log(undo_ctx, "WARN-UNDO", user.id,
                            _t("mod.warn_undo_log", undo_loc, warn_id=target_warn_id))
            return _t("mod.warn_undo_result", undo_loc, mention=user.mention, warn_id=target_warn_id)

        embed = standard_embed(
            _t("mod.warn_done_title", loc),
            _t("mod.warn_done_body", loc, mention=user.mention, reason=reason, total=total),
            COLOR_WARNING,
            thumbnail_url=thumb,
            footer=_footer("warn"),
            fields=[
                (_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True),
                (_t("mod.field_total_warns", loc), f"**{total}**", True),
                (_t("mod.field_actor", loc), ctx.author.mention, True),
            ],
        )
        await ctx.send(embed=embed, view=ModUndoView(
            self, owner_id=ctx.author.id, on_undo=_undo_warn, cmd_name="warn",
            summary=_t("mod.warn_undo_summary", loc, mention=user.mention), loc=loc))

    async def _warns_embed(self, guild, user, loc="tr"):
        """Build a user's warnings-list embed (shared command + panel path)."""
        rows = await self.bot.db.fetchall(
            """
            SELECT warn_id, reason, mod_id, timestamp
            FROM warns
            WHERE guild_id=? AND user_id=?
            ORDER BY timestamp DESC
            """,
            str(guild.id), str(user.id),
        )

        if not rows:
            return standard_embed(
                _t("mod.warns_title", loc, name=user.display_name),
                _t("mod.warns_empty", loc),
                COLOR_NEUTRAL,
                footer="Kumiho • /kayit uyarilar",
            )

        description = ""
        for row in rows[:10]:  # Show at most 10
            mod = guild.get_member(int(row["mod_id"])) or f"<@{row['mod_id']}>"
            description += (
                f"**#{row['warn_id']}** — {row['reason']}\n"
                f"{_t('mod.warns_line_actor', loc, mod=mod)} • {row['timestamp'][:10]}\n\n"
            )

        return standard_embed(
            _t("mod.warns_title_count", loc, name=user.display_name, count=len(rows)),
            description.strip(),
            COLOR_WARNING,
            footer="Kumiho • /kayit uyarilar",
        )

    @commands.hybrid_group(
        name="kayit",
        invoke_without_command=True,
        description=app_commands.locale_str("mod.help_kayit_group"),
    )
    @kumiho_check("owner")
    async def kayit_group(self, ctx: commands.Context) -> None:
        """Records group entry point: list sub-commands.

        **Usage:** `{prefix}kayit <liste|uyarilar|uyari-sil>` • `/kayit liste limit:10`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        await ctx.send(embed=standard_embed(
            _t("mod.kayit_group_title", loc),
            _t("mod.kayit_group_body", loc),
            COLOR_INFO,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=_footer("kayit"),
            fields=[(_t("mod.field_subcommands", loc), "`/kayit liste` · `/kayit uyarilar` · `/kayit uyari-sil`", False)],
        ), ephemeral=True)

    @kayit_group.command(
        name="uyarilar",
        aliases=["warns", "warnlist"],
        description=app_commands.locale_str("cmd.uyarilar.help"),
    )
    @kumiho_check("owner")
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_warns_user"),
    )
    async def warns(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
    ) -> None:
        """List a member's warnings.

**Usage:** `{prefix}kayit uyarilar [@member]` • `/kayit uyarilar user:@member`
Legacy prefix `f.warns` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if user is None:
            await ctx.send(
                embed=usage_embed(
                    _t("mod.usage_warns", loc),
                    description=_t("mod.usage_warns_desc", loc),
                    thumbnail_url=thumb,
                ),
                view=MemberSelectView("warns", self, owner_id=ctx.author.id, loc=loc),
                ephemeral=True,
            )
            return
        await ctx.send(embed=await self._warns_embed(ctx.guild, user, loc))

    @kayit_group.command(
        name="uyari-sil",
        aliases=["clearwarn"],
        description=app_commands.locale_str("cmd.uyari-sil.help"),
    )
    @kumiho_check("owner")
    @app_commands.describe(
        warn_id=app_commands.locale_str("mod.param_clearwarn_warn_id"),
    )
    async def clearwarn(self, ctx: commands.Context, warn_id: int) -> None:
        """Delete a warning record.

**Usage:** `{prefix}kayit uyari-sil <warn_id>` • `/kayit uyari-sil warn_id:12`
Legacy prefix `f.clearwarn` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        row = await self.bot.db.fetchone(
            "SELECT user_id, mod_id, reason FROM warns WHERE warn_id=? AND guild_id=?",
            warn_id, str(ctx.guild.id),
        )

        if not row:
            return await ctx.send(embed=error_embed(
                _t("mod.err_not_found_title", loc),
                _t("mod.clearwarn_not_found_body", loc, warn_id=warn_id),
                thumbnail_url=thumb,
                footer=_footer("kayit uyari-sil"),
            ))

        if not self._is_confirmed(ctx):
            def _gate_val(key, default=None):
                if default is None:
                    default = _t("mod.reason_unknown", loc)
                try:
                    return row[key] or default
                except Exception:
                    return default

            await self._send_command_confirm(
                ctx, "clearwarn", {"warn_id": warn_id},
                _t("mod.clearwarn_confirm_summary", loc, warn_id=warn_id),
                preview=_t("mod.clearwarn_confirm_preview", loc, user_id=_gate_val('user_id'), mod_id=_gate_val('mod_id'), reason=_gate_val('reason')),
                irreversible=False)
            return

        # Keep a copy of the row for Undo (skip missing fields safely).
        def _row_val(key, default=None):
            try:
                return row[key]
            except Exception:
                return default

        warn_snapshot = {
            "guild_id": str(ctx.guild.id),
            "user_id": str(_row_val("user_id")),
            "mod_id": str(_row_val("mod_id", ctx.author.id)),
            "reason": (_row_val("reason") or _t("mod.reason_not_specified", loc))[:1000],
        }

        await self.bot.db.execute(
            "DELETE FROM warns WHERE warn_id=?", warn_id
        )
        if hasattr(self.bot, "db"):
            await self.bot.db.log_db_event(ctx.guild.id, "warn_remove", "warn_remove_on", None, _t("mod.clearwarn_db_log", loc, warn_id=warn_id, author_id=ctx.author.id), None, ctx.author)
        await self._log(ctx, "CLEARWARN", int(row["user_id"]), f"warn#{warn_id}")

        async def _undo_clearwarn(interaction):
            undo_ctx = await self._panel_ctx(interaction)
            await undo_ctx.bot.db.execute(
                "INSERT INTO warns (guild_id, user_id, mod_id, reason) VALUES (?, ?, ?, ?)",
                warn_snapshot["guild_id"], warn_snapshot["user_id"],
                warn_snapshot["mod_id"], warn_snapshot["reason"],
            )
            undo_loc = await _cog_interaction_loc(self, interaction)
            await self._log(undo_ctx, "WARN-RESTORE", int(warn_snapshot["user_id"]),
                            _t("mod.clearwarn_undo_log", undo_loc, warn_id=warn_id))
            return _t("mod.clearwarn_undo_result", undo_loc, warn_id=warn_id)

        embed = success_embed(
            _t("mod.clearwarn_done_title", loc),
            _t("mod.clearwarn_done_body", loc, warn_id=warn_id),
            thumbnail_url=thumb,
            footer=_footer("kayit uyari-sil"),
            fields=[(_t("mod.field_warn_id", loc), f"`#{warn_id}`", True), (_t("mod.field_actor", loc), ctx.author.mention, True)],
        )
        await ctx.send(embed=embed, view=ModUndoView(
            self, owner_id=ctx.author.id, on_undo=_undo_clearwarn, cmd_name="clearwarn",
            summary=_t("mod.clearwarn_undo_summary", loc, warn_id=warn_id), loc=loc))

    # ==================================================================
    # Voice commands (slash group /ses; legacy prefix shims after vmove)
    # ==================================================================

    @commands.hybrid_group(
        name="ses",
        invoke_without_command=True,
        description=app_commands.locale_str("mod.help_ses_group"),
    )
    @kumiho_check("owner")
    async def ses_group(self, ctx: commands.Context) -> None:
        """Voice group entry point: list sub-commands.

        **Usage:** `{prefix}ses <mute|unmute|deafen|undeafen|disconnect|move>`
        • `/ses mute user:@member reason:reason`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        await ctx.send(embed=standard_embed(
            _t("mod.ses_group_title", loc),
            _t("mod.ses_group_body", loc),
            COLOR_INFO,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer=_footer("ses"),
            fields=[(_t("mod.field_subcommands", loc), "`/ses mute` · `/ses unmute` · `/ses deafen` · `/ses undeafen` · `/ses disconnect` · `/ses move`", False)],
        ), ephemeral=True)

    @ses_group.command(
        name="mute",
        aliases=["vmute"],
        description=app_commands.locale_str("cmd.mute.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(mute_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_voice_mute_user"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def vmute(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = ""
    ) -> None:
        """Mute a member in a voice channel.

**Usage:** `{prefix}ses mute <@member> [reason]` • `/ses mute user:@member reason:reason`
Legacy prefix `f.vmute` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_generic", loc),
                thumbnail_url=thumb,
                footer=_footer("ses mute"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=error_embed(
                _t("mod.err_not_in_voice_title", loc),
                _t("mod.err_not_in_voice", loc),
                thumbnail_url=thumb,
                footer=_footer("ses mute"),
            ))
        await user.edit(mute=True, reason=reason)
        await self._log(ctx, "VOICE_MUTE", user.id, reason)
        await ctx.send(embed=standard_embed(
            _t("mod.vmute_done_title", loc),
            _t("mod.vmute_done_body", loc, mention=user.mention, reason=reason),
            COLOR_WARNING,
            thumbnail_url=thumb,
            footer=_footer("ses mute"),
            fields=[(_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True), (_t("mod.field_actor", loc), ctx.author.mention, True)],
        ))

    @ses_group.command(
        name="unmute",
        aliases=["vunmute"],
        description=app_commands.locale_str("cmd.unmute.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(mute_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_voice_unmute_user"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def vunmute(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = ""
    ) -> None:
        """Unmute a member in a voice channel.

**Usage:** `{prefix}ses unmute <@member> [reason]` • `/ses unmute user:@member reason:reason`
Legacy prefix `f.vunmute` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_generic", loc),
                thumbnail_url=thumb,
                footer=_footer("ses unmute"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=error_embed(
                _t("mod.err_not_in_voice_title", loc),
                _t("mod.err_not_in_voice", loc),
                thumbnail_url=thumb,
                footer=_footer("ses unmute"),
            ))
        await user.edit(mute=False, reason=reason)
        await self._log(ctx, "VOICE_UNMUTE", user.id, reason)
        await ctx.send(embed=success_embed(
            _t("mod.vunmute_done_title", loc),
            _t("mod.vunmute_done_body", loc, mention=user.mention, reason=reason),
            thumbnail_url=thumb,
            footer=_footer("ses unmute"),
            fields=[(_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True), (_t("mod.field_actor", loc), ctx.author.mention, True)],
        ))

    @ses_group.command(
        name="deafen",
        aliases=["vdeafen"],
        description=app_commands.locale_str("cmd.deafen.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(deafen_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_voice_deafen_user"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def vdeafen(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = ""
    ) -> None:
        """Deafen a member in a voice channel.

**Usage:** `{prefix}ses deafen <@member> [reason]` • `/ses deafen user:@member reason:reason`
Legacy prefix `f.vdeafen` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_generic", loc),
                thumbnail_url=thumb,
                footer=_footer("ses deafen"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=error_embed(
                _t("mod.err_not_in_voice_title", loc),
                _t("mod.err_not_in_voice", loc),
                thumbnail_url=thumb,
                footer=_footer("ses deafen"),
            ))
        await user.edit(deafen=True, reason=reason)
        await self._log(ctx, "VOICE_DEAFEN", user.id, reason)
        await ctx.send(embed=standard_embed(
            _t("mod.vdeafen_done_title", loc),
            _t("mod.vdeafen_done_body", loc, mention=user.mention, reason=reason),
            COLOR_WARNING,
            thumbnail_url=thumb,
            footer=_footer("ses deafen"),
            fields=[(_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True), (_t("mod.field_actor", loc), ctx.author.mention, True)],
        ))

    @ses_group.command(
        name="undeafen",
        aliases=["vundeafen"],
        description=app_commands.locale_str("cmd.undeafen.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(deafen_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_voice_undeafen_user"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def vundeafen(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = ""
    ) -> None:
        """Undeafen a member in a voice channel.

**Usage:** `{prefix}ses undeafen <@member> [reason]` • `/ses undeafen user:@member reason:reason`
Legacy prefix `f.vundeafen` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_generic", loc),
                thumbnail_url=thumb,
                footer=_footer("ses undeafen"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=error_embed(
                _t("mod.err_not_in_voice_title", loc),
                _t("mod.err_not_in_voice", loc),
                thumbnail_url=thumb,
                footer=_footer("ses undeafen"),
            ))
        await user.edit(deafen=False, reason=reason)
        await self._log(ctx, "VOICE_UNDEAFEN", user.id, reason)
        await ctx.send(embed=success_embed(
            _t("mod.vundeafen_done_title", loc),
            _t("mod.vundeafen_done_body", loc, mention=user.mention, reason=reason),
            thumbnail_url=thumb,
            footer=_footer("ses undeafen"),
            fields=[(_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True), (_t("mod.field_actor", loc), ctx.author.mention, True)],
        ))

    @ses_group.command(
        name="disconnect",
        aliases=["vdisconnect"],
        description=app_commands.locale_str("cmd.disconnect.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(move_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_voice_disconnect_user"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def vdisconnect(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = ""
    ) -> None:
        """Disconnect a member from their voice channel.

**Usage:** `{prefix}ses disconnect <@member> [reason]` • `/ses disconnect user:@member reason:reason`
Legacy prefix `f.vdisconnect` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_generic", loc),
                thumbnail_url=thumb,
                footer=_footer("ses disconnect"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice or not user.voice.channel:
            return await ctx.send(embed=error_embed(
                _t("mod.err_not_in_voice_title", loc),
                _t("mod.err_not_in_voice", loc),
                thumbnail_url=thumb,
                footer=_footer("ses disconnect"),
            ))
        if not user.voice.channel.permissions_for(ctx.author).move_members:
            return await ctx.send(embed=error_embed(
                _t("mod.err_permission_title", loc),
                _t("mod.err_no_move_perm_here", loc),
                thumbnail_url=thumb,
                footer=_footer("ses disconnect"),
            ))
        await user.move_to(None, reason=reason)
        await self._log(ctx, "VOICE_DISCONNECT", user.id, reason)
        await ctx.send(embed=success_embed(
            _t("mod.vdisconnect_done_title", loc),
            _t("mod.vdisconnect_done_body", loc, mention=user.mention, reason=reason),
            thumbnail_url=thumb,
            footer=_footer("ses disconnect"),
            fields=[(_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True), (_t("mod.field_actor", loc), ctx.author.mention, True)],
        ))

    @ses_group.command(
        name="move",
        aliases=["vmove"],
        description=app_commands.locale_str("cmd.move.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(move_members=True)
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_voice_move_user"),
        channel=app_commands.locale_str("mod.param_voice_move_channel"),
        reason=app_commands.locale_str("mod.param_reason_audit"),
    )
    async def vmove(
        self,
        ctx: commands.Context,
        user: discord.Member,
        channel: discord.VoiceChannel,
        *,
        reason: str = "",
    ) -> None:
        """Move a member to another voice channel.

**Usage:** `{prefix}ses move <@member> <#voice-channel> [reason]` • `/ses move user:@member channel:voice reason:reason`
Legacy prefix `f.vmove` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        reason = reason or _t("mod.reason_not_specified", loc)
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=error_embed(
                _t("mod.err_action_failed_title", loc),
                _t("mod.err_self_generic", loc),
                thumbnail_url=thumb,
                footer=_footer("ses move"),
            ))
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice or not user.voice.channel:
            return await ctx.send(embed=error_embed(
                _t("mod.err_not_in_voice_title", loc),
                _t("mod.err_not_in_voice", loc),
                thumbnail_url=thumb,
                footer=_footer("ses move"),
            ))
        if not user.voice.channel.permissions_for(ctx.author).move_members:
            return await ctx.send(embed=error_embed(
                _t("mod.err_permission_title", loc),
                _t("mod.err_no_move_perm_here", loc),
                thumbnail_url=thumb,
                footer=_footer("ses move"),
            ))
        if not channel.permissions_for(ctx.author).connect:
            return await ctx.send(embed=error_embed(
                _t("mod.err_permission_title", loc),
                _t("mod.err_no_connect_perm", loc),
                thumbnail_url=thumb,
                footer=_footer("ses move"),
            ))
        await user.move_to(channel, reason=reason)
        await self._log(ctx, "VOICE_MOVE", user.id, f"→ #{channel.name} | {reason}")
        await ctx.send(embed=success_embed(
            _t("mod.vmove_done_title", loc),
            _t("mod.vmove_done_body", loc, mention=user.mention, channel=channel.mention, reason=reason),
            thumbnail_url=thumb,
            footer=_footer("ses move"),
            fields=[
                (_t("mod.field_target_member", loc), f"{user} (`{user.id}`)", True),
                (_t("mod.field_new_channel", loc), channel.mention, True),
                (_t("mod.field_actor", loc), ctx.author.mention, True),
            ],
        ))


    # Legacy prefix-only shims for voice commands (no slash slot).
    @commands.command(name="vmute", description="Mutes a member in a voice channel (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(mute_members=True)
    async def vmute_prefix(self, ctx: commands.Context, user: discord.Member, *, reason: str = "") -> None:
        """Legacy prefix alias for `/ses mute` (same leaf body)."""
        await self.vmute(ctx, user, reason=reason)

    @commands.command(name="vunmute", description="Removes a member's voice mute (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(mute_members=True)
    async def vunmute_prefix(self, ctx: commands.Context, user: discord.Member, *, reason: str = "") -> None:
        """Legacy prefix alias for `/ses unmute` (same leaf body)."""
        await self.vunmute(ctx, user, reason=reason)

    @commands.command(name="vdeafen", description="Deafens a member in a voice channel (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(deafen_members=True)
    async def vdeafen_prefix(self, ctx: commands.Context, user: discord.Member, *, reason: str = "") -> None:
        """Legacy prefix alias for `/ses deafen` (same leaf body)."""
        await self.vdeafen(ctx, user, reason=reason)

    @commands.command(name="vundeafen", description="Removes a member's voice deafen (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(deafen_members=True)
    async def vundeafen_prefix(self, ctx: commands.Context, user: discord.Member, *, reason: str = "") -> None:
        """Legacy prefix alias for `/ses undeafen` (same leaf body)."""
        await self.vundeafen(ctx, user, reason=reason)

    @commands.command(name="vdisconnect", description="Disconnects a member from their voice channel (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(move_members=True)
    async def vdisconnect_prefix(self, ctx: commands.Context, user: discord.Member, *, reason: str = "") -> None:
        """Legacy prefix alias for `/ses disconnect` (same leaf body)."""
        await self.vdisconnect(ctx, user, reason=reason)

    @commands.command(name="vmove", description="Moves a member to another voice channel (legacy prefix path)")
    @kumiho_check("owner")
    @commands.bot_has_permissions(move_members=True)
    async def vmove_prefix(self, ctx: commands.Context, user: discord.Member, channel: discord.VoiceChannel, *, reason: str = "") -> None:
        """Legacy prefix alias for `/ses move` (same leaf body)."""
        await self.vmove(ctx, user, channel, reason=reason)

    # ==================================================================
    # Channel commands (slash group /kanal; legacy prefix shims below)
    # ==================================================================

    @kanal_group.command(
        name="olustur",
        aliases=["create_channel"],
        description=app_commands.locale_str("cmd.olustur.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    @app_commands.describe(
        channel_name=app_commands.locale_str("mod.param_create_channel_name"),
    )
    async def create_channel(self, ctx: commands.Context, *, channel_name: str) -> None:
        """Create a new text channel in the server.

**Usage:** `{prefix}kanal olustur <channel-name>` • `/kanal olustur channel_name:announcements`
Legacy prefix `f.create_channel` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        channel = await ctx.guild.create_text_channel(name=channel_name)
        await self._log(ctx, "CREATE_CHANNEL", channel.id, channel_name)
        await ctx.send(embed=success_embed(
            _t("mod.channel_created_title", loc),
            _t("mod.channel_created_body", loc, channel=channel.mention),
            thumbnail_url=thumb,
            footer=_footer("kanal olustur"),
            fields=[(_t("mod.field_channel", loc), channel.mention, True), (_t("mod.field_actor", loc), ctx.author.mention, True)],
        ))

    @kanal_group.command(
        name="sil",
        aliases=["delete_channel"],
        description=app_commands.locale_str("cmd.sil.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    @app_commands.describe(
        channel=app_commands.locale_str("mod.param_delete_channel"),
    )
    async def delete_channel(
        self, ctx: commands.Context, channel: discord.TextChannel
    ) -> None:
        """Delete a text channel.

**Usage:** `{prefix}kanal sil <#channel>` • `/kanal sil channel:#channel`
Legacy prefix `f.delete_channel` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        if not channel.permissions_for(ctx.author).manage_channels:
            return await ctx.send(embed=error_embed(
                _t("mod.err_permission_title", loc),
                _t("mod.err_delete_channel_perm", loc),
                thumbnail_url=thumb,
                footer=_footer("kanal sil"),
            ))
        if not self._is_confirmed(ctx):
            await self._send_command_confirm(
                ctx, "delete_channel", {"channel": channel},
                _t("mod.delete_channel_confirm_summary", loc, name=channel.name),
                preview=_t("mod.delete_channel_confirm_preview", loc),
                irreversible=True)
            return

        channel_id = channel.id
        channel_name = channel.name
        embed = success_embed(
            _t("mod.channel_deleted_title", loc),
            _t("mod.channel_deleted_body", loc, name=channel_name),
            thumbnail_url=thumb,
            footer=_footer("kanal sil"),
            fields=[(_t("mod.field_channel", loc), f"`#{channel_name}`", True), (_t("mod.field_actor", loc), ctx.author.mention, True)],
        )
        # Reply BEFORE deleting the channel (no followup possible afterwards).
        if getattr(ctx.channel, "id", None) == channel_id:
            await ctx.send(embed=embed, ephemeral=True)
            await channel.delete()
        else:
            await channel.delete()
            await ctx.send(embed=embed, ephemeral=True)
        await self._log(ctx, "DELETE_CHANNEL", channel_id, channel_name)

    @kanal_group.command(
        name="nuke",
        description=app_commands.locale_str("cmd.nuke.help"),
    )
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    @app_commands.describe(
        channel=app_commands.locale_str("mod.param_nuke_channel"),
    )
    async def nuke(
        self, ctx: commands.Context, channel: typing.Optional[discord.TextChannel] = None
    ) -> None:
        """Reset a channel (clone + delete the old channel).

**Usage:** `{prefix}kanal nuke [#channel]` • `/kanal nuke channel:#channel`
Legacy prefix `f.nuke` kept via prefix-only shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        target_channel = channel or ctx.channel
        if not target_channel.permissions_for(ctx.author).manage_channels:
            return await ctx.send(embed=error_embed(
                _t("mod.err_permission_title", loc),
                _t("mod.err_nuke_perm", loc),
                thumbnail_url=thumb,
                footer=_footer("kanal nuke"),
            ))
        if not self._is_confirmed(ctx):
            await self._send_command_confirm(
                ctx, "nuke", {"channel": target_channel},
                _t("mod.nuke_confirm_summary", loc, channel=target_channel.mention),
                preview=_t("mod.nuke_confirm_preview", loc),
                irreversible=True)
            return

        pos = target_channel.position

        new_channel = await target_channel.clone(reason=f"Nuke by {ctx.author}")
        # Send the interaction reply BEFORE deleting the old channel.
        await ctx.send(embed=success_embed(
            _t("mod.nuke_done_title", loc),
            _t("mod.nuke_done_body", loc, author=ctx.author, channel=new_channel.mention),
            thumbnail_url=thumb,
            footer=_footer("kanal nuke"),
            fields=[
                (_t("mod.field_old_channel", loc), f"`#{target_channel.name}`", True),
                (_t("mod.field_new_channel", loc), new_channel.mention, True),
                (_t("mod.field_actor", loc), ctx.author.mention, True),
            ],
        ), ephemeral=True)
        await target_channel.delete(reason=f"Nuke by {ctx.author}")
        await new_channel.edit(position=pos)

        announcement = standard_embed(
            _t("mod.nuke_done_title", loc),
            _t("mod.nuke_announce_body", loc, author=ctx.author),
            COLOR_WARNING,
            thumbnail_url=thumb,
            footer=_footer("kanal nuke"),
        )
        await new_channel.send(embed=announcement)
        await self._log(ctx, "NUKE", new_channel.id, _t("mod.nuke_log_reason", loc, name=new_channel.name))


    # Legacy prefix-only shims for record commands (no slash slot).
    @commands.command(name="warns", aliases=["warnlist"], description="Lists a member's warning records (legacy prefix path)")
    @kumiho_check("owner")
    async def warns_prefix(self, ctx: commands.Context, user: typing.Optional[discord.Member] = None) -> None:
        """Legacy prefix alias for `/kayit uyarilar` (same leaf body)."""
        await self.warns(ctx, user)

    @commands.command(name="clearwarn", description="Deletes a single warning record from the system (legacy prefix path)")
    @kumiho_check("owner")
    async def clearwarn_prefix(self, ctx: commands.Context, warn_id: int) -> None:
        """Legacy prefix alias for `/kayit uyari-sil` (same leaf body)."""
        await self.clearwarn(ctx, warn_id)

    # ==================================================================
    # Mod log history (slash group /kayit, sub-command liste)
    # ==================================================================

    async def _modlogs_embed(self, guild, user=None, loc="tr", limit=10, donem="hepsi"):
        """Build the moderation-history embed (shared by `/kayit liste` and the panel).

        Single source for the list rendering: the command and the modpanel
        "History" button both end up here, so neither duplicates the query
        `donem` (`7g`/`30g`/`hepsi`/day count) filters
        by timestamp at the DB layer (`since`) and again here, so DB fakes
        that ignore `since` still get correct period results here.
        An unknown `donem` returns an error embed naming the valid values
        (central sentinel check — covers `liste`, the `f.modlogs` prefix
        shim and the panel history button, which passes the valid
        default) instead of silently meaning "hepsi".
        """
        strict_days = parse_modlog_period_strict(donem)
        if strict_days is MODLOG_PERIOD_INVALID:
            return standard_embed(
                _t("mod.modlogs_title", loc),
                _t("mod.modlogs_invalid_period", loc, donem=donem, valid="7g, 30g, hepsi"),
                COLOR_ERROR,
                thumbnail_url=bot_thumbnail(self.bot),
                footer=_footer("kayit liste"),
            )
        cap = min(limit, 25)
        days = strict_days
        since = modlog_since(donem)
        kwargs = {
            "guild_id": guild.id,
            "target_id": user.id if user else None,
            "limit": cap,
        }
        try:
            rows = await self.bot.db.fetch_admin_events(since=since, **kwargs)
        except TypeError:
            # Older DB facades/fakes without the `since` kwarg: retry plain,
            # the Python-side filter below still enforces the period.
            rows = await self.bot.db.fetch_admin_events(**kwargs)
        rows = filter_modlog_rows(rows, since)[:cap]

        if not rows:
            if days is not None:
                body = _t("mod.modlogs_empty_period", loc, days=days)
            else:
                body = _t("mod.modlogs_empty", loc)
            return standard_embed(
                _t("mod.modlogs_title", loc),
                body,
                COLOR_NEUTRAL,
                thumbnail_url=bot_thumbnail(self.bot),
                footer=_footer("kayit liste"),
            )

        title = f"📜 Mod Log{f' — {user.display_name}' if user else ''}"
        if days is not None:
            title += _t("mod.modlogs_period_suffix", loc, days=days)
        description = ""
        for row in rows:
            admin = guild.get_member(int(row["admin_id"])) or f"<@{row['admin_id']}>"
            # Channel-target actions (PURGE/SLOWMODE/...) must render as
            # `#name`/`<#id>`; member targets keep the `<@id>` mention.
            target = format_modlog_target(guild, row["action_type"], row["target_id"])
            description += (
                f"**{row['action_type']}** • {row['timestamp'][:16]}\n"
                f"{_t('mod.modlogs_line_target', loc, admin=admin, target=target)}\n"
                f"{_t('mod.modlogs_line_reason', loc, reason=row['reason'])}\n\n"
            )

        return standard_embed(
            title,
            description.strip(),
            COLOR_INFO,
            thumbnail_url=bot_thumbnail(self.bot),
            footer=f"{_footer('kayit liste')} • {_t('mod.modlogs_footer_count', loc, count=len(rows))}",
        )

    @kayit_group.command(
        name="liste",
        aliases=["modlogs", "history", "modlog"],
        description=app_commands.locale_str("cmd.liste.help"),
    )
    @kumiho_check("owner")
    @app_commands.describe(
        user=app_commands.locale_str("mod.param_modlogs_user"),
        limit=app_commands.locale_str("mod.param_modlogs_limit"),
        donem=app_commands.locale_str("mod.param_modlogs_donem"),
    )
    @app_commands.choices(
        donem=[
            app_commands.Choice(name="7g", value="7g"),
            app_commands.Choice(name="30g", value="30g"),
            app_commands.Choice(name="hepsi", value="hepsi"),
        ]
    )
    async def modlogs(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        limit: int = 10,
        donem: str = "hepsi",
    ) -> None:
        """Show the server's moderation action history.

**Usage:** `{prefix}kayit liste [@member] [limit] [donem:7g|30g|hepsi]` • `/kayit liste user:@member limit:10 donem:7g`
Legacy prefix `f.modlogs` (aliases `f.modlog`, `f.history`) kept via shim below."""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        await ctx.send(embed=await self._modlogs_embed(ctx.guild, user, loc, limit=limit, donem=donem))


    @commands.command(name="modlogs", aliases=["history", "modlog"], description="Lists the server's moderation action history (legacy prefix path)")
    @kumiho_check("owner")
    async def modlogs_prefix(self, ctx: commands.Context, user: typing.Optional[discord.Member] = None, limit: int = 10, donem: str = "hepsi") -> None:
        """Legacy prefix alias for `/kayit liste` (same leaf body)."""
        await self.modlogs(ctx, user, limit, donem)

    # ==================================================================
    # Panel
    # ==================================================================

    @commands.hybrid_command(
        name="modpanel",
        aliases=["mod_panel"],
        description=app_commands.locale_str("cmd.modpanel.help"),
    )
    @kumiho_check("owner")
    async def modpanel(self, ctx: commands.Context) -> None:
        """Opens the moderator control panel.

**Usage:** `{prefix}modpanel` • `/modpanel`"""
        await ctx.defer(ephemeral=True)
        loc = await _resolve_loc_for_ctx(ctx)
        thumb = bot_thumbnail(ctx.bot)
        embed = standard_embed(
            _t("mod.panel_title", loc),
            _t("mod.panel_body", loc),
            COLOR_INFO,
            thumbnail_url=thumb,
            footer=_footer("modpanel"),
            fields=[
                (_t("mod.field_member_actions", loc), " • ".join(_t(f"mod.panel_btn_{k}", loc) for k in ("kick", "ban", "softban", "mute", "unban", "warn", "history")), False),
                (_t("mod.field_channel_actions", loc), " • ".join(_t(f"mod.panel_btn_{k}", loc) for k in ("purge", "nuke", "lock", "slowmode")), False),
            ],
        )
        await ctx.send(
            embed=embed,
            view=ModPanelView(self, owner_id=ctx.author.id, loc=loc),
            ephemeral=True,
        )

def parse_timeout_duration(time_str: str) -> int:
    """Parses w-d-h-m string to total minutes."""
    if not time_str:
        return 0
    time_str = time_str.lower().strip()
    pattern = r'(?:(\d+)w)?\s*(?:(\d+)d)?\s*(?:(\d+)h)?\s*(?:(\d+)m)?'
    match = re.match(pattern, time_str)
    if not match:
        return 0
    w, d, h, m = match.groups()
    total_minutes = 0
    if w: total_minutes += int(w) * 7 * 24 * 60
    if d: total_minutes += int(d) * 24 * 60
    if h: total_minutes += int(h) * 60
    if m: total_minutes += int(m)
    return total_minutes

MODLOG_PERIOD_INVALID = object()
"""Sentinel for an unrecognized `donem` value (distinct from None = hepsi)."""


def parse_modlog_period_strict(donem):
    """Strict `/kayit liste` period parse: days, None (= hepsi), or sentinel.

    Same accepted spellings as `parse_modlog_period`; unlike it, an
    unrecognized non-empty value (e.g. `xyzqq`, `0`, `True`) returns
    `MODLOG_PERIOD_INVALID` instead of silently meaning "hepsi", so the
    command layer can reject it and name the valid values.
    """
    if donem is None:
        return None
    if isinstance(donem, bool):
        return MODLOG_PERIOD_INVALID
    if isinstance(donem, int):
        return donem if donem > 0 else MODLOG_PERIOD_INVALID
    text = str(donem).strip().lower()
    for src, dst in (("ı", "i"), ("ş", "s"), ("ğ", "g"), ("ü", "u"),
                     ("ö", "o"), ("ç", "c"), ("â", "a"), ("î", "i"), ("û", "u")):
        text = text.replace(src, dst)
    text = re.sub(r"\s+", " ", text).strip()
    if text in ("", "hepsi", "all", "tum", "tumu", "never", "sonsuz"):
        return None
    if text in ("bu hafta", "hafta", "haftalik", "week", "this week"):
        return 7
    if text in ("bu ay", "ay", "aylik", "month", "this month"):
        return 30
    if text in ("bugun", "today"):
        return 1
    m = re.fullmatch(r"(\d+)\s*(g|gun|d|day|days)?", text)
    if m:
        days = int(m.group(1))
        return days if days > 0 else MODLOG_PERIOD_INVALID
    return MODLOG_PERIOD_INVALID


def parse_modlog_period(donem) -> typing.Optional[int]:
    """Parse a `/kayit liste` period value into a day count.

    Accepts slash choices (`7g`/`30g`/`hepsi`), plain day numbers (`7`,
    `7gun`, `7d`) and TR words (`bu hafta`->7, `bu ay`->30). `hepsi`/`all`
    (and empty/unknown values) return None = no period filter, which keeps
    the parameterless legacy behaviour intact. Use
    `parse_modlog_period_strict` where an unknown value must be rejected
    instead of silently meaning "hepsi".
    """
    result = parse_modlog_period_strict(donem)
    return None if result is MODLOG_PERIOD_INVALID else result


def modlog_since(donem, now=None) -> typing.Optional[str]:
    """Cutoff timestamp (`YYYY-MM-DD HH:MM:SS`, UTC) for a period value.

    None when no period filter applies (`hepsi`). String comparison works
    because admin_events timestamps are stored in this format.
    """
    days = parse_modlog_period(donem)
    if days is None:
        return None
    now = now or datetime.now(timezone.utc)
    return (now - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")


def _modlog_row_ts(row) -> str:
    try:
        ts = row["timestamp"]
    except Exception:
        return ""
    return str(ts) if ts is not None else ""


def filter_modlog_rows(rows, since) -> list:
    """Drop rows older than `since` (defense-in-depth over the DB filter).

    Rows without a readable timestamp are kept (legacy/fake rows); the
    comparison is lexicographic on the stored `YYYY-MM-DD HH:MM:SS` text.
    """
    if not since:
        return list(rows or [])
    kept = []
    for row in rows or []:
        ts = _modlog_row_ts(row)
        if not ts or ts[:19] >= since:
            kept.append(row)
    return kept


def parse_purge_amount(value: str) -> typing.Optional[int]:
    """'25' -> 25; invalid/out-of-range (1-500) -> None."""
    try:
        amt = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    return amt if 1 <= amt <= 500 else None


# Discord bulk-delete limit: messages older than 14 days are deleted one
# by one; pinned messages may be excluded from bulk deletion.
PURGE_OLD_THRESHOLD = timedelta(days=14)

# Mod-log actions whose target_id is a channel id, not a member id.
CHANNEL_TARGET_ACTIONS = frozenset(
    {"PURGE", "SLOWMODE", "CREATE_CHANNEL", "DELETE_CHANNEL", "NUKE"}
)


def format_modlog_target(guild, action_type, target_id) -> str:
    """Render a mod-log target for display.

    Channel-target actions render as ``#name`` when the channel is still
    resolvable on the guild, otherwise as the ``<#id>`` channel mention;
    member targets keep the ``<@id>`` user mention. A channel target must
    never be rendered with the user-mention syntax.
    """
    if str(action_type or "").upper() in CHANNEL_TARGET_ACTIONS:
        channel = None
        get_channel = getattr(guild, "get_channel", None)
        if callable(get_channel):
            try:
                channel = get_channel(int(target_id))
            except (TypeError, ValueError):
                channel = None
        name = getattr(channel, "name", None) if channel is not None else None
        if isinstance(name, str) and name.strip():
            return f"#{name.strip()}"
        return f"<#{target_id}>"
    return f"<@{target_id}>"


# Caps for the deleted-message samples embedded in the PURGE log reason:
# at most 5 samples, each content truncated, and the whole stored reason
# bounded so a large purge cannot bloat the admin-events row.
PURGE_LOG_SAMPLE_LIMIT = 5
PURGE_LOG_CONTENT_CAP = 120
PURGE_LOG_REASON_CAP = 900


def _purge_sample_line(message, content_cap: int = PURGE_LOG_CONTENT_CAP):
    """One ``author: content`` sample line, or None for a contentless message."""
    author = getattr(message, "author", None)
    author_name = getattr(author, "display_name", None)
    if not isinstance(author_name, str) or not author_name.strip():
        author_name = getattr(author, "name", None)
    if not isinstance(author_name, str) or not author_name.strip():
        author_name = str(author) if author is not None else "unknown"
    author_name = " ".join(author_name.split()) or "unknown"

    content = " ".join(str(getattr(message, "content", "") or "").split())
    if not content:
        attachments = getattr(message, "attachments", None)
        first = attachments[0] if isinstance(attachments, (list, tuple)) and attachments else None
        filename = getattr(first, "filename", None) if first is not None else None
        if not isinstance(filename, str) or not filename.strip():
            return None
        content = f"[{filename.strip()}]"
    if len(content) > content_cap:
        content = content[: max(content_cap - 3, 0)].rstrip() + "..."
    return f"{author_name}: {content}"


def purge_deleted_samples(messages, exclude_ids=None,
                          limit: int = PURGE_LOG_SAMPLE_LIMIT,
                          content_cap: int = PURGE_LOG_CONTENT_CAP) -> list:
    """Return up to `limit` ``author: content`` samples from deleted messages.

    Messages whose id is in `exclude_ids` (e.g. the invoking purge command
    message itself) and contentless messages without attachments are skipped.
    """
    excluded = {str(item) for item in (exclude_ids or ())}
    samples = []
    for message in messages or []:
        if len(samples) >= limit:
            break
        if str(getattr(message, "id", "")) in excluded:
            continue
        line = _purge_sample_line(message, content_cap=content_cap)
        if line:
            samples.append(line)
    return samples


def format_purge_log_reason(base_reason, messages, exclude_ids=None,
                            loc: str = "tr", channel_label=None) -> str:
    """Build the stored PURGE log reason: count, channel label, samples.

    The result always starts with `base_reason` (the localized count line),
    then the rendered channel target when given, then the localized samples
    header and up to `PURGE_LOG_SAMPLE_LIMIT` deleted-message samples. The
    whole text is capped at `PURGE_LOG_REASON_CAP` characters.
    """
    lines = [str(base_reason)]
    if channel_label:
        lines.append(str(channel_label))
    samples = purge_deleted_samples(messages, exclude_ids=exclude_ids)
    if samples:
        lines.append(_t("mod.purge_log_samples", loc))
        lines.extend(f"- {sample}" for sample in samples)
    return "\n".join(lines)[:PURGE_LOG_REASON_CAP]


def purge_preview_counts(messages, now=None) -> dict:
    """Reduce a message list to preview counts (pure function, testable).

    Returns: {"found": total, "pinned": pinned, "older_than_14d": older}
    """
    now = now or discord.utils.utcnow()
    found = pinned = older = 0
    for msg in messages or []:
        found += 1
        if getattr(msg, "pinned", False):
            pinned += 1
        created = getattr(msg, "created_at", None)
        if created is not None and now - created >= PURGE_OLD_THRESHOLD:
            older += 1
    return {"found": found, "pinned": pinned, "older_than_14d": older}


def format_purge_preview(amount: int, counts: typing.Optional[dict],
                         loc: str = "tr") -> str:
    """Purge preview text shown to the user before confirmation."""
    if not counts:
        return _t("mod.purge_preview_fallback", loc, amount=amount)
    lines = [
        _t("mod.purge_preview_found", loc, amount=amount, found=counts["found"]),
    ]
    if counts["older_than_14d"]:
        lines.append(
            _plural("mod.purge_preview_old", counts["older_than_14d"], loc)
        )
    if counts["pinned"]:
        lines.append(
            _plural("mod.purge_preview_pinned", counts["pinned"], loc)
        )
    if counts["found"] < amount:
        lines.append(_t("mod.purge_preview_none_left", loc))
    return "\n".join(lines)


async def channel_purge_preview(channel, amount: int) -> typing.Optional[dict]:
    """Read the channel's last `amount` messages and return preview counts.

    Returns None when the channel has no `history()` or the read fails;
    the caller falls back to `format_purge_preview(amount, None)`. A failed
    preview never blocks the confirmation flow (fail-open: the user still
    sees the requested amount at confirmation).
    """
    history = getattr(channel, "history", None)
    if not callable(history):
        return None
    try:
        messages = []
        async for msg in channel.history(limit=amount):
            messages.append(msg)
            if len(messages) >= amount:
                break
        return purge_preview_counts(messages)
    except Exception:
        log.warning("Purge preview could not be read (channel=%s)", getattr(channel, "id", "?"), exc_info=True)
        return None


def _confirm_embed_text(summary, preview: typing.Optional[str] = None,
                        irreversible: typing.Optional[bool] = None,
                        loc: str = "tr") -> str:
    """Confirmation embed body text (shared panel + direct-command path)."""
    parts = [f"**{summary}**"]
    if preview:
        parts.append(preview)
    if irreversible is True:
        parts.append(_t("mod.confirm_irreversible", loc))
    elif irreversible is False:
        parts.append(_t("mod.confirm_reversible", loc))
    else:
        parts.append(_t("mod.confirm_generic", loc))
    return "\n\n".join(parts)


async def _show_confirm(interaction, moderation_cog, action, payload, summary,
                        preview: typing.Optional[str] = None,
                        irreversible: typing.Optional[bool] = None):
    """Show the confirmation view; the caller must have deferred first.

    `preview`: pre-confirmation summary lines (e.g. purge counts).
    `irreversible`: True adds an explicit "cannot be undone" warning;
    False notes undoability; None keeps the generic warning.
    """
    loc = await _cog_interaction_loc(moderation_cog, interaction)
    embed = standard_embed(
        _t("mod.confirm_title", loc),
        _confirm_embed_text(summary, preview, irreversible, loc),
        COLOR_WARNING,
        footer=_footer("modpanel"),
    )
    view = ModConfirmView(moderation_cog, owner_id=interaction.user.id,
                          action=action, payload=payload, summary=summary, loc=loc)
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)
    return view


class ModConfirmView(discord.ui.View):
    """Single confirmation view for destructive mod actions (purge/kick/ban/...).

    Nothing destructive runs before confirmation; non-owners cannot use the
    buttons, and permission is re-evaluated at confirmation time.
    """

    def __init__(self, moderation_cog, owner_id=None, action="", payload=None, summary="", cmd_name=None, loc="tr"):
        super().__init__(timeout=120)
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id
        self.action = action
        self.payload = payload or {}
        self.summary = summary
        # Direct-command confirmations re-check the specific command's
        # permission; panel-opened ones keep None and use _can_use_panel.
        self.cmd_name = cmd_name
        self.done = False
        self.btn_confirm.label = _t("mod.btn_confirm", loc)
        self.btn_cancel.label = _t("mod.btn_cancel", loc)

    async def _loc(self, interaction) -> str:
        return await _cog_interaction_loc(self.moderation_cog, interaction)

    async def _reauthorized(self, interaction) -> bool:
        if self.cmd_name:
            return await self.moderation_cog._reauthorize(interaction, self.cmd_name)
        return await self.moderation_cog._can_use_panel(interaction)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # UX-I: a view without owner_id must not fail open; every call
        # site sends an owner, so the default stays closed.
        return interaction.user.id == self.owner_id

    async def _execute(self, ctx):
        cog = self.moderation_cog
        a, pl = self.action, self.payload
        default_reason = _t("mod.reason_not_specified", await _resolve_loc_for_ctx(ctx))
        if a == "purge":
            await cog.purge(ctx, pl["amount"])
        elif a == "kick":
            await cog.kick(ctx, pl["member"], reason=pl.get("reason") or default_reason)
        elif a == "ban":
            await cog.ban(ctx, pl["member"], reason=pl.get("reason") or default_reason)
        elif a == "softban":
            await cog.softban(ctx, pl["member"], days=pl.get("days", 7), reason=pl.get("reason") or default_reason)
        elif a == "timeout":
            await cog.timeout(ctx, pl["member"], pl["minutes"], reason=pl.get("reason") or default_reason)
        elif a == "untimeout":
            await cog.untimeout(ctx, pl["member"], reason=pl.get("reason") or default_reason)
        elif a == "unban":
            await cog.unban(ctx, pl["user_id"], reason=pl.get("reason") or default_reason)
        elif a == "warn":
            await cog.warn(ctx, pl["member"], reason=pl.get("reason") or default_reason)
        elif a == "nuke":
            await cog.nuke(ctx, pl["channel"])
        elif a == "delete_channel":
            await cog.delete_channel(ctx, pl["channel"])
        elif a == "clearwarn":
            await cog.clearwarn(ctx, pl["warn_id"])
        else:
            raise ValueError(f"Unknown confirmation action: {a!r}")

    @discord.ui.button(label="✅ Confirm", style=discord.ButtonStyle.success, emoji="✅")
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await self._loc(interaction)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(_t("mod.only_owner_confirm", loc), ephemeral=True)
        if self.done:
            return await interaction.followup.send(_t("mod.confirm_already_used", loc), ephemeral=True)
        # Panic lock tripped after the confirm was opened (or is active
        # now): refuse with the localized lock text instead of the
        # generic panel-permission denial, and never execute.
        _panic_check = getattr(self.moderation_cog, "_panic_locked", None)
        if _panic_check is not None:
            _guild = getattr(interaction, "guild", None)
            try:
                _locked = _guild is not None and await _panic_check(getattr(_guild, "id", None))
            except Exception:
                _locked = False
            if _locked:
                return await interaction.followup.send(_t("antinuke.locked_body", loc), ephemeral=True)
        if not await self._reauthorized(interaction):
            return await interaction.followup.send(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        # Build the execution ctx BEFORE claiming the view (R3-07): a
        # ctx-build failure must leave the view usable (cancel still
        # works) instead of stranding it as permanently "already used".
        try:
            ctx = await self.moderation_cog._panel_ctx(interaction)
            # Mark the ctx as confirmed so the command method skips its gate (no double confirm).
            ctx._kumiho_confirmed = True
        except Exception:
            log.exception("ModPanel confirm ctx build failed: %s", self.action)
            return await interaction.followup.send(_t("mod.confirm_failed", loc), ephemeral=True)
        self.done = True
        for item in self.children:
            item.disabled = True
        try:
            await self._execute(ctx)
        except Exception:
            log.exception("ModPanel confirmed action failed: %s", self.action)
            # UX-I: raw error text never reaches the user (UX-B rule); detail stays in logs.
            return await interaction.followup.send(_t("mod.confirm_failed", loc), ephemeral=True)
        await interaction.followup.send(_t("mod.confirm_done", loc, summary=self.summary), ephemeral=True)

    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.secondary, emoji="❌")
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await self._loc(interaction)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(_t("mod.only_owner_confirm", loc), ephemeral=True)
        if self.done:
            return await interaction.followup.send(_t("mod.confirm_already_used", loc), ephemeral=True)
        self.done = True
        for item in self.children:
            item.disabled = True
        await interaction.followup.send(_t("mod.confirm_cancelled", loc, summary=self.summary), ephemeral=True)


class ModUndoView(discord.ui.View):
    """Single-use post-action "Undo" view.

    `on_undo(interaction)` performs the undo and returns the result text.
    Non-owners cannot use the button; permission is re-evaluated at undo
    time (same pattern as the panel). A failed undo tells the user plainly
    that manual fixing may be needed — never swallowed silently.
    """

    def __init__(self, moderation_cog, owner_id=None, on_undo=None, summary="", timeout=180, cmd_name=None, loc="tr"):
        super().__init__(timeout=timeout)
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id
        self.on_undo = on_undo
        self.summary = summary
        self.cmd_name = cmd_name
        self.done = False
        self.btn_undo.label = _t("mod.btn_undo", loc)
        self.btn_dismiss.label = _t("common.close", loc)

    async def _loc(self, interaction) -> str:
        return await _cog_interaction_loc(self.moderation_cog, interaction)

    async def _reauthorized(self, interaction) -> bool:
        if self.cmd_name:
            return await self.moderation_cog._reauthorize(interaction, self.cmd_name)
        return await self.moderation_cog._can_use_panel(interaction)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # UX-I: a view without owner_id must not fail open; every call
        # site sends an owner, so the default stays closed.
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="↩️ Undo", style=discord.ButtonStyle.primary, emoji="↩️")
    async def btn_undo(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await self._loc(interaction)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(_t("mod.only_owner_undo", loc), ephemeral=True)
        if self.done:
            return await interaction.followup.send(_t("mod.undo_already_used", loc), ephemeral=True)
        if not await self._reauthorized(interaction):
            return await interaction.followup.send(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        if self.on_undo is None:
            return await interaction.followup.send(_t("mod.undo_not_defined", loc), ephemeral=True)
        self.done = True
        for item in self.children:
            item.disabled = True
        try:
            result = await self.on_undo(interaction)
        except Exception:
            log.exception("ModPanel undo failed: %s", self.summary)
            # UX-I: raw error text never reaches the user (UX-B rule); detail stays in logs.
            return await interaction.followup.send(
                _t("mod.undo_failed", loc), ephemeral=True)
        await interaction.followup.send(_t("mod.undo_result", loc, result=result or self.summary), ephemeral=True)

    @discord.ui.button(label="Close", style=discord.ButtonStyle.secondary, emoji="✖️")
    async def btn_dismiss(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await self._loc(interaction)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(_t("mod.only_owner_view", loc), ephemeral=True)
        self.done = True
        for item in self.children:
            item.disabled = True
        await interaction.followup.send(_t("mod.undo_dismissed", loc), ephemeral=True)


# E3-8 (F4-R3): localized display label for a modpanel action token.
# The raw token (kick/ban/softban/warn) still drives dispatch; only the
# user-visible modal title / confirmation summary go through this label,
# so a TR panel no longer shows the EN token (e.g. "Warn - alex" next to a TR action word).
_MOD_ACTION_LABEL_KEYS = ("kick", "ban", "softban", "warn")


def _mod_action_label(action: str, loc) -> str:
    if action in _MOD_ACTION_LABEL_KEYS:
        return _t(f"mod.action_label_{action}", loc)
    return action.capitalize()


class ReasonModal(discord.ui.Modal, title='Reason'):
    reason = discord.ui.TextInput(
        label='Reason',
        style=discord.TextStyle.paragraph,
        placeholder='Why are you taking this action? (Optional)',
        required=False,
        max_length=300
    )

    def __init__(self, action: str, member: discord.Member, moderation_cog, loc="tr"):
        super().__init__()
        self.action = action
        self.member = member
        self.moderation_cog = moderation_cog
        self.title = _t("mod.modal_reason_title", loc, action=_mod_action_label(action, loc), member=member.display_name)
        self.reason.label = _t("mod.modal_reason_label", loc)
        self.reason.placeholder = _t("mod.modal_reason_placeholder", loc)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        reason_val = self.reason.value or _t("mod.reason_not_specified", loc)
        if self.action not in ("kick", "ban", "softban", "warn"):
            return await interaction.followup.send(_t("mod.modal_invalid_action", loc), ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        summary = _t("mod.summary_action_reason", loc, mention=self.member.mention, action=_mod_action_label(self.action, loc), reason=reason_val)
        await _show_confirm(interaction, self.moderation_cog, self.action,
                            {"member": self.member, "reason": reason_val}, summary,
                            irreversible=(self.action not in ("ban", "warn")))


class TimeoutModal(discord.ui.Modal, title='Timeout'):
    duration = discord.ui.TextInput(
        label='Duration (w-d-h-m)',
        style=discord.TextStyle.short,
        placeholder='E.g. 1d 2h 30m',
        required=True,
        max_length=50
    )
    reason = discord.ui.TextInput(
        label='Reason',
        style=discord.TextStyle.paragraph,
        placeholder='Why are you muting? (Optional)',
        required=False,
        max_length=300
    )

    def __init__(self, member: discord.Member, moderation_cog, loc="tr"):
        super().__init__()
        self.member = member
        self.moderation_cog = moderation_cog
        self.title = _t("mod.modal_timeout_title", loc)
        self.duration.label = _t("mod.modal_timeout_duration_label", loc)
        self.duration.placeholder = _t("mod.modal_timeout_duration_placeholder", loc)
        self.reason.label = _t("mod.modal_reason_label", loc)
        self.reason.placeholder = _t("mod.modal_timeout_reason_placeholder", loc)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        reason_val = self.reason.value or _t("mod.reason_not_specified", loc)
        minutes = parse_timeout_duration(self.duration.value)
        if minutes <= 0:
            return await interaction.followup.send(_t("mod.timeout_invalid_format", loc), ephemeral=True)
        if minutes > 40320:
            return await interaction.followup.send(_t("mod.timeout_too_long", loc), ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        summary = _t("mod.summary_timeout", loc, mention=self.member.mention, minutes=minutes, reason=reason_val)
        await _show_confirm(interaction, self.moderation_cog, "timeout",
                            {"member": self.member, "minutes": minutes, "reason": reason_val}, summary,
                            irreversible=False)


class PurgeModal(discord.ui.Modal, title='Clear Messages'):
    amount = discord.ui.TextInput(
        label='Number of Messages to Delete',
        style=discord.TextStyle.short,
        placeholder='A number between 1-500',
        required=True,
        max_length=4
    )

    def __init__(self, moderation_cog, loc="tr"):
        super().__init__()
        self.moderation_cog = moderation_cog
        self.title = _t("mod.modal_purge_title", loc)
        self.amount.label = _t("mod.modal_purge_label", loc)
        self.amount.placeholder = _t("mod.modal_purge_placeholder", loc)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        amt = parse_purge_amount(self.amount.value)
        if amt is None:
            return await interaction.followup.send(_t("mod.purge_invalid_number", loc), ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        channel = interaction.channel
        ch_name = getattr(channel, "mention", None) or getattr(channel, "name", None) or _t("mod.this_channel", loc)
        summary = _t("mod.summary_purge", loc, channel=ch_name, amount=amt)
        preview = format_purge_preview(amt, await channel_purge_preview(channel, amt), loc)
        await _show_confirm(interaction, self.moderation_cog, "purge", {"amount": amt}, summary,
                            preview=preview, irreversible=True)


class UnbanModal(discord.ui.Modal, title='Remove Ban (Unban)'):
    user_id_input = discord.ui.TextInput(
        label='User ID',
        style=discord.TextStyle.short,
        placeholder='ID of the user whose ban will be removed',
        required=True,
        max_length=20
    )
    reason = discord.ui.TextInput(
        label='Reason',
        style=discord.TextStyle.paragraph,
        placeholder='Why are you removing the ban? (Optional)',
        required=False,
        max_length=300
    )

    def __init__(self, moderation_cog, loc="tr"):
        super().__init__()
        self.moderation_cog = moderation_cog
        self.title = _t("mod.modal_unban_title", loc)
        self.user_id_input.label = _t("mod.field_user_id", loc)
        self.user_id_input.placeholder = _t("mod.modal_unban_id_placeholder", loc)
        self.reason.label = _t("mod.modal_reason_label", loc)
        self.reason.placeholder = _t("mod.modal_unban_reason_placeholder", loc)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        raw = (self.user_id_input.value or "").strip()
        if not raw.isdigit():
            return await interaction.followup.send(_t("mod.unban_invalid_id", loc), ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        reason_val = self.reason.value or _t("mod.reason_not_specified", loc)
        user_id = int(raw)
        summary = _t("mod.summary_unban", loc, user_id=user_id, reason=reason_val)
        await _show_confirm(interaction, self.moderation_cog, "unban",
                            {"user_id": user_id, "reason": reason_val}, summary)


class SlowmodeModal(discord.ui.Modal, title='Channel Slowmode'):
    seconds = discord.ui.TextInput(
        label='Delay (Seconds or "off")',
        style=discord.TextStyle.short,
        placeholder='E.g. 5, 10, 60 or off',
        required=True,
        max_length=10
    )

    def __init__(self, moderation_cog, loc="tr"):
        super().__init__()
        self.moderation_cog = moderation_cog
        self.title = _t("mod.modal_slowmode_title", loc)
        self.seconds.label = _t("mod.modal_slowmode_label", loc)
        self.seconds.placeholder = _t("mod.modal_slowmode_placeholder", loc)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        ctx = await self.moderation_cog._panel_ctx(interaction)
        await self.moderation_cog.slowmode(ctx, seconds=self.seconds.value.strip(), channel=interaction.channel)
        await interaction.followup.send(_t("mod.slowmode_updated", loc), ephemeral=True)


class MemberSelect(discord.ui.UserSelect):
    def __init__(self, action: str, moderation_cog, owner_id=None, loc="tr"):
        super().__init__(placeholder=_t("mod.member_select_placeholder", loc), min_values=1, max_values=1)
        self.action_type = action
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id

    async def callback(self, interaction: discord.Interaction):
        member = self.values[0]
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        # The modal-opening path cannot defer (the modal is the first
        # response); permission is checked first.
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message(_t("mod.only_owner_panel", loc), ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.response.send_message(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        if not isinstance(member, discord.Member):
            return await interaction.response.send_message(_t("mod.member_select_only_members", loc), ephemeral=True)

        if self.action_type in ["kick", "ban", "softban", "warn"]:
            modal = ReasonModal(self.action_type, member, self.moderation_cog, loc=loc)
            await interaction.response.send_modal(modal)
        elif self.action_type == "warns":
            await interaction.response.defer(ephemeral=True)
            embed = await self.moderation_cog._warns_embed(interaction.guild, member, loc)
            await interaction.followup.send(embed=embed, ephemeral=True)
        elif self.action_type in ("history", "modlogs", "gecmis", "kayit"):
            # Modpanel "History" button: same list as `/kayit liste` for the
            # selected member (shared `_modlogs_embed`, no duplicate logic).
            await interaction.response.defer(ephemeral=True)
            embed = await self.moderation_cog._modlogs_embed(interaction.guild, member, loc)
            await interaction.followup.send(embed=embed, ephemeral=True)
        elif self.action_type == "timeout":
            if member.is_timed_out():
                await interaction.response.defer(ephemeral=True)
                summary = _t("mod.summary_untimeout_panel", loc, mention=member.mention)
                await _show_confirm(interaction, self.moderation_cog, "untimeout",
                                    {"member": member, "reason": _t("mod.reason_panel_untimeout_removed", loc)}, summary)
            else:
                modal = TimeoutModal(member, self.moderation_cog, loc=loc)
                await interaction.response.send_modal(modal)


class MemberSelectView(discord.ui.View):
    def __init__(self, action: str, moderation_cog, owner_id=None, loc="tr"):
        super().__init__(timeout=120)
        self.add_item(MemberSelect(action, moderation_cog, owner_id=owner_id, loc=loc))


class ModPanelView(discord.ui.View):
    """Single entry point `f.modpanel`: button -> (member select/modal) -> confirm -> action."""

    def __init__(self, moderation_cog, owner_id=None, loc="tr"):
        super().__init__(timeout=None)
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id
        self.btn_kick.label = _t("mod.panel_btn_kick", loc)
        self.btn_ban.label = _t("mod.panel_btn_ban", loc)
        self.btn_softban.label = _t("mod.panel_btn_softban", loc)
        self.btn_mute.label = _t("mod.panel_btn_mute", loc)
        self.btn_unban.label = _t("mod.panel_btn_unban", loc)
        self.btn_purge.label = _t("mod.panel_btn_purge", loc)
        self.btn_nuke.label = _t("mod.panel_btn_nuke", loc)
        self.btn_lock.label = _t("mod.panel_btn_lock", loc)
        self.btn_slowmode.label = _t("mod.panel_btn_slowmode", loc)
        self.btn_warn.label = _t("mod.panel_btn_warn", loc)
        self.btn_history.label = _t("mod.panel_btn_history", loc)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # UX-I: a view without owner_id must not fail open; every call
        # site sends an owner, so the default stays closed.
        return interaction.user.id == self.owner_id

    async def _open_member_select(self, interaction, action, prompt):
        await interaction.response.defer(ephemeral=True)
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(_t("mod.only_owner_panel", loc), ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        await interaction.followup.send(prompt, view=MemberSelectView(action, self.moderation_cog, owner_id=self.owner_id, loc=loc), ephemeral=True)

    async def _open_modal_checked(self, interaction, modal):
        # The modal must be the first response; it cannot be deferred, so
        # permission is checked before opening it.
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        if interaction.user.id != self.owner_id:
            return await interaction.response.send_message(_t("mod.only_owner_panel", loc), ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.response.send_message(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="Kick", style=discord.ButtonStyle.danger, emoji="👢", row=0)
    async def btn_kick(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        await self._open_member_select(interaction, "kick", _t("mod.panel_prompt_kick", loc))

    @discord.ui.button(label="Ban", style=discord.ButtonStyle.danger, emoji="🔨", row=0)
    async def btn_ban(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        await self._open_member_select(interaction, "ban", _t("mod.panel_prompt_ban", loc))

    @discord.ui.button(label="Softban", style=discord.ButtonStyle.danger, emoji="🧹", row=0)
    async def btn_softban(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        await self._open_member_select(interaction, "softban", _t("mod.panel_prompt_softban", loc))

    @discord.ui.button(label="Mute/Unmute", style=discord.ButtonStyle.secondary, emoji="⏱️", row=0)
    async def btn_mute(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        await self._open_member_select(interaction, "timeout", _t("mod.panel_prompt_timeout", loc))

    @discord.ui.button(label="Unban", style=discord.ButtonStyle.primary, emoji="✅", row=0)
    async def btn_unban(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        await self._open_modal_checked(interaction, UnbanModal(self.moderation_cog, loc=loc))

    @discord.ui.button(label="Purge", style=discord.ButtonStyle.primary, emoji="🧹", row=1)
    async def btn_purge(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        await self._open_modal_checked(interaction, PurgeModal(self.moderation_cog, loc=loc))

    @discord.ui.button(label="Nuke", style=discord.ButtonStyle.danger, emoji="☢️", row=1)
    async def btn_nuke(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(_t("mod.only_owner_panel", loc), ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        channel = interaction.channel
        ch_name = getattr(channel, "mention", None) or getattr(channel, "name", None) or _t("mod.this_channel", loc)
        await _show_confirm(interaction, self.moderation_cog, "nuke",
                            {"channel": channel}, _t("mod.summary_nuke_panel", loc, channel=ch_name),
                            irreversible=True)

    @discord.ui.button(label="Lock / Unlock", style=discord.ButtonStyle.secondary, emoji="🔒", row=1)
    async def btn_lock(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(_t("mod.only_owner_panel", loc), ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send(panel_denial_text("mod.no_permission_panel", loc, required_key="errors.panel_required_admin_role"), ephemeral=True)
        ctx = await self.moderation_cog._panel_ctx(interaction)
        channel = interaction.channel
        perms = channel.overwrites_for(ctx.guild.default_role)

        if perms.send_messages is False:
            perms.send_messages = None
            await channel.set_permissions(ctx.guild.default_role, overwrite=perms, reason="ModPanel: Unlock")
            await interaction.followup.send(_t("mod.channel_unlocked", loc), ephemeral=True)
        else:
            perms.send_messages = False
            await channel.set_permissions(ctx.guild.default_role, overwrite=perms, reason="ModPanel: Lock")
            await interaction.followup.send(_t("mod.channel_locked", loc), ephemeral=True)

    @discord.ui.button(label="Slowmode", style=discord.ButtonStyle.secondary, emoji="⏳", row=1)
    async def btn_slowmode(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        await self._open_modal_checked(interaction, SlowmodeModal(self.moderation_cog, loc=loc))

    @discord.ui.button(label="Warn", style=discord.ButtonStyle.secondary, emoji="⚠️", row=1)
    async def btn_warn(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        await self._open_member_select(interaction, "warn", _t("mod.panel_prompt_warn", loc))

    @discord.ui.button(label="History", style=discord.ButtonStyle.primary, emoji="📜", row=2)
    async def btn_history(self, interaction: discord.Interaction, button: discord.ui.Button):
        loc = await _cog_interaction_loc(self.moderation_cog, interaction)
        await self._open_member_select(interaction, "history", _t("mod.panel_prompt_history", loc))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Moderation(bot))
