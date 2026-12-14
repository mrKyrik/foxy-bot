"""
Commands/invites.py
-------------------
Invite leaderboard and lightweight invite achievements (G12).

Data layer (separate from leveling; see core/database.py):
  invite_joins    -> guild_id, user_id (invited), inviter_id, invite_code
  invite_rewards  -> guild_id, min_invites, role_id

A valid invite is a non-bot member's first attributed join in the guild;
leave/rejoin cycles never recount the same account (see
``Database.record_invite_join``). Invite achievement roles are permanent
once granted and never interact with the leveling ``level_rewards``
table, which uses its own keys.
"""

from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from core.checks import kumiho_check
from core.embed import EmbedBuilder
from core.i18n import normalize_locale, t
from core.i18n_store import resolve_locale
from core.invites import grant_earned_rewards

log = logging.getLogger(__name__)


def _fmt_num(value, loc: str) -> str:
    """Locale thousands separator: en `1,234`, tr `1.234`."""
    text = f"{int(value):,}"
    return text.replace(",", ".") if normalize_locale(loc) == "tr" else text


async def _resolve_loc(db, user_id=None, guild_id=None) -> str:
    """Resolve the effective locale; legacy DBs without the i18n store keep tr."""
    if db is None or not hasattr(db, "get_user_locale"):
        return "tr"
    try:
        return await resolve_locale(db, user_id=user_id, guild_id=guild_id)
    except Exception:
        log.exception("invites: locale resolution failed; continuing in tr")
        return "tr"


def _embed(emoji: str, color: discord.Color, title: str, description: str, command: str) -> discord.Embed:
    return (
        EmbedBuilder(title=f"{emoji} {title}", description=description, color=color)
        .set_footer(f"Kumiho • {command}")
        .set_timestamp()
        .build()
    )


def _ok(title: str, description: str, command: str) -> discord.Embed:
    return _embed("✅", discord.Color.green(), title, description, command)


def _err(title: str, description: str, command: str) -> discord.Embed:
    return _embed("❌", discord.Color.red(), title, description, command)


def _info(title: str, description: str, command: str) -> discord.Embed:
    return _embed("ℹ️", discord.Color.blurple(), title, description, command)


def _neutral(title: str, description: str, command: str) -> discord.Embed:
    return _embed("•", discord.Color.greyple(), title, description, command)


async def _send(ctx: commands.Context, ephemeral: bool = False, **kwargs):
    """Send after defer: followup on the slash path, ctx.send on the prefix path."""
    interaction = getattr(ctx, "interaction", None)
    if interaction is not None:
        return await interaction.followup.send(ephemeral=ephemeral, **kwargs)
    return await ctx.send(**kwargs)


def _role_above_bot(guild, role) -> bool:
    """True when the bot cannot grant ``role`` (role at/above bot's top role).

    Mirrors the leveling reward hierarchy check. Unknown hierarchy (test
    fixtures) returns False so the save is not blocked on missing data.
    """
    bot_pos = getattr(getattr(guild, "me", None), "top_role", None)
    bot_pos = getattr(bot_pos, "position", None)
    role_pos = getattr(role, "position", None)
    if bot_pos is None or role_pos is None:
        return False
    return role_pos >= bot_pos


class Invites(commands.Cog):
    """Invite leaderboard and invite achievement role rewards."""

    category = "Gelişim ve Ekonomi"

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Gelişim ve Ekonomi"
        self.category_emoji = "⭐"
        self.bot = bot

    @property
    def db(self):
        return self.bot.db

    async def _ctx_loc(self, ctx) -> str:
        user_id = getattr(getattr(ctx, "author", None), "id", None)
        guild_id = getattr(getattr(ctx, "guild", None), "id", None)
        return await _resolve_loc(self.db, user_id=user_id, guild_id=guild_id)

    @commands.hybrid_group(name="invite", invoke_without_command=True, description=app_commands.locale_str("cmd.invite.help"))
    @commands.guild_only()
    async def invite_group(self, ctx: commands.Context) -> None:
        """Show invite leaderboard usage.

**Usage:** `{prefix}invite leaderboard` • `{prefix}invite count` • `/invite leaderboard` • `/invite count`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        await _send(ctx, ephemeral=True, embed=_info(
            t("invites.usage.title", loc),
            t("invites.usage.body", loc),
            "/invite",
        ))

    @invite_group.command(name="leaderboard", description=app_commands.locale_str("cmd.invite-leaderboard.help"))
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    @commands.guild_only()
    @kumiho_check("public")
    async def invite_leaderboard(self, ctx: commands.Context) -> None:
        """Show the invite leaderboard.

**Usage:** `{prefix}invite leaderboard` • `/invite leaderboard`"""
        await ctx.defer(ephemeral=False)
        loc = await self._ctx_loc(ctx)
        entries = await self.db.get_invite_leaderboard(ctx.guild.id, limit=10)
        if not entries:
            return await _send(ctx, ephemeral=False, embed=_neutral(
                t("invites.leaderboard.empty_title", loc),
                t("invites.leaderboard.empty_body", loc),
                "/invite leaderboard",
            ))
        lines = []
        for rank, (inviter_id, count) in enumerate(entries, start=1):
            member = ctx.guild.get_member(int(inviter_id))
            name = member.display_name if member is not None else t(
                "invites.leaderboard.unknown_member", loc, user_id=inviter_id,
            )
            lines.append(t(
                "invites.leaderboard.row", loc,
                rank=_fmt_num(rank, loc), name=name, count=_fmt_num(count, loc),
            ))
        description = "\n".join(lines)
        description += "\n" + t("invites.leaderboard.footer_note", loc)
        await _send(ctx, ephemeral=False, embed=_info(
            t("invites.leaderboard.title", loc),
            description,
            "/invite leaderboard",
        ))

    @invite_group.command(name="count", description=app_commands.locale_str("cmd.invite-count.help"))
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    @commands.guild_only()
    @kumiho_check("public")
    @app_commands.describe(member=app_commands.locale_str("invites.count.param_member"))
    async def invite_count(self, ctx: commands.Context, member: discord.Member = None) -> None:
        """Show a member's counted invites.

**Usage:** `{prefix}invite count [@member]` • `/invite count member:<@member>`"""
        await ctx.defer(ephemeral=False)
        loc = await self._ctx_loc(ctx)
        target = member or ctx.author
        # ``or 0`` / ``or ()``: partial DB surfaces (the emulator
        # no-op FakeDB) answer None — the advertised target-less
        # own-count form must render 0 instead of crashing (GAPFIX-1).
        count = await self.db.get_invite_count(ctx.guild.id, target.id) or 0
        rewards = await self.db.get_invite_rewards(ctx.guild.id) or ()
        next_text = t("invites.count.no_next", loc)
        for threshold, role_id in rewards:
            if threshold > count:
                role = ctx.guild.get_role(int(role_id))
                role_text = role.mention if role else t("invites.count.role_id_text", loc, role_id=role_id)
                next_text = t(
                    "invites.count.next_reward", loc,
                    remaining=_fmt_num(threshold - count, loc), role=role_text,
                )
                break
        await _send(ctx, ephemeral=False, embed=_info(
            t("invites.count.title", loc),
            t(
                "invites.count.body", loc,
                name=target.display_name, count=_fmt_num(count, loc), next=next_text,
            ),
            "/invite count",
        ))

    @invite_group.command(name="reward_add", description=app_commands.locale_str("cmd.invite-reward_add.help"))
    @commands.guild_only()
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        threshold=app_commands.locale_str("invites.reward.param_threshold"),
        role=app_commands.locale_str("invites.reward.param_role"),
    )
    async def invite_reward_add(self, ctx: commands.Context, threshold: int = None, role: discord.Role = None) -> None:
        """Define an invite achievement role reward.

**Usage:** `{prefix}invite reward_add <threshold> <@role>` • `/invite reward_add threshold:<n> role:<@role>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        if threshold is None or role is None:
            return await _send(ctx, ephemeral=True, embed=_err(
                t("invites.reward.missing_title", loc),
                t("invites.reward.missing_body", loc),
                "/invite reward_add",
            ))
        if threshold < 1:
            return await _send(ctx, ephemeral=True, embed=_err(
                t("invites.reward.invalid_title", loc),
                t("invites.reward.invalid_body", loc),
                "/invite reward_add",
            ))
        if _role_above_bot(ctx.guild, role):
            log.warning(
                "invite reward role above bot, save rejected: guild_id=%s role_id=%s",
                ctx.guild.id, role.id,
            )
            return await _send(ctx, ephemeral=True, embed=_err(
                t("invites.reward.above_bot_title", loc),
                t("invites.reward.above_bot_body", loc, role=role.mention),
                "/invite reward_add",
            ))
        await self.db.set_invite_reward(ctx.guild.id, threshold, role.id)
        # Retroactive sweep: members who already meet the new threshold
        # earn the role now instead of waiting for their next invite.
        granted = 0
        for inviter_id, count in await self.db.get_invite_leaderboard(ctx.guild.id, limit=100):
            if count < threshold:
                continue
            member = ctx.guild.get_member(int(inviter_id))
            if member is None:
                continue
            if await grant_earned_rewards(ctx.guild, member, self.db):
                granted += 1
        await _send(ctx, ephemeral=True, embed=_ok(
            t("invites.reward.added_title", loc),
            t(
                "invites.reward.added_body", loc,
                threshold=_fmt_num(threshold, loc), role=role.mention,
                granted=_fmt_num(granted, loc),
            ),
            "/invite reward_add",
        ))

    @invite_group.command(name="reward_remove", description=app_commands.locale_str("cmd.invite-reward_remove.help"))
    @commands.guild_only()
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(threshold=app_commands.locale_str("invites.reward.param_threshold_remove"))
    async def invite_reward_remove(self, ctx: commands.Context, threshold: int = None) -> None:
        """Remove an invite achievement role reward.

**Usage:** `{prefix}invite reward_remove <threshold>` • `/invite reward_remove threshold:<n>`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        if threshold is None:
            return await _send(ctx, ephemeral=True, embed=_err(
                t("invites.reward.missing_title", loc),
                t("invites.reward.missing_body_remove", loc),
                "/invite reward_remove",
            ))
        await self.db.remove_invite_reward(ctx.guild.id, threshold)
        await _send(ctx, ephemeral=True, embed=_ok(
            t("invites.reward.removed_title", loc),
            t("invites.reward.removed_body", loc, threshold=_fmt_num(threshold, loc)),
            "/invite reward_remove",
        ))

    @invite_group.command(name="reward_list", aliases=["rewards"], description=app_commands.locale_str("cmd.invite-reward_list.help"))
    @commands.guild_only()
    @kumiho_check("owner")
    @app_commands.default_permissions(administrator=True)
    async def invite_reward_list(self, ctx: commands.Context) -> None:
        """List the defined invite achievement role rewards.

**Usage:** `{prefix}invite reward_list` • `/invite reward_list`"""
        await ctx.defer(ephemeral=True)
        loc = await self._ctx_loc(ctx)
        rewards = await self.db.get_invite_rewards(ctx.guild.id)
        if not rewards:
            return await _send(ctx, ephemeral=True, embed=_neutral(
                t("invites.reward.none_title", loc),
                t("invites.reward.none_body", loc),
                "/invite reward_list",
            ))
        lines = []
        for threshold, role_id in rewards:
            role = ctx.guild.get_role(int(role_id))
            role_text = role.mention if role else t("invites.reward.id_text", loc, role_id=role_id)
            lines.append(t(
                "invites.reward.list_row", loc,
                threshold=_fmt_num(threshold, loc), role=role_text,
            ))
        await _send(ctx, ephemeral=True, embed=_info(
            t("invites.reward.list_title", loc),
            "\n".join(lines),
            "/invite reward_list",
        ))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Invites(bot))
