"""
Commands/reputation.py
----------------------
Member reputation (rep) system (GAP G20).

A member gives +1 rep to another member, either through the hybrid
``rep`` command (``f.rep <@member>`` / ``/rep member:<@member>``) or
the literal ``+rep <@member>`` message pattern. The rules live in
``core/rep.py`` and are pinned there: no self-rep, no rep for bots, a
rolling daily giving limit, and a same-pair repeat window. Bare
``rep`` (or ``rep count [@member]``) shows a total, and
``rep leaderboard`` ranks the guild.

Threshold roles are permanent once granted and live in the separate
``rep_rewards`` table -- rep never reads or writes the leveling
``level_rewards``, the invite ``invite_rewards``, or ragepoints.
Defining a new threshold sweeps members who already meet it, like
the invite achievement precedent in ``Commands/invites.py``.
"""

from __future__ import annotations

import inspect
import logging
import math
import time

import discord
from discord.ext import commands

from core.i18n import normalize_locale, t
from core.rep import (
    DAILY_LIMIT,
    DAILY_WINDOW_SECONDS,
    SAME_TARGET_COOLDOWN_SECONDS,
    decide_rep,
    earned_role_ids,
    next_reward,
    parse_plus_rep,
)

log = logging.getLogger(__name__)

_LEGACY_DEFAULT_LOCALE = "tr"
_CATEGORY = "Gelişim ve Ekonomi"


def _fmt_num(value, loc: str) -> str:
    """Locale thousands separator: en `1,234`, tr `1.234`."""
    text = f"{int(value):,}"
    return text.replace(",", ".") if normalize_locale(loc) == "tr" else text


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
        log.exception("rep: locale resolution failed; continuing in tr")
        return _LEGACY_DEFAULT_LOCALE


def _role_above_bot(guild, role) -> bool:
    """True when the bot cannot grant ``role`` (at/above the bot's top role).

    Mirrors the leveling reward hierarchy check in Commands/invites.py.
    Unknown hierarchy (test fixtures) returns False so a save is not
    blocked on missing data.
    """
    bot_pos = getattr(getattr(guild, "me", None), "top_role", None)
    bot_pos = getattr(bot_pos, "position", None)
    role_pos = getattr(role, "position", None)
    if bot_pos is None or role_pos is None:
        return False
    return int(role_pos) >= int(bot_pos)


class Reputation(commands.Cog):
    category = _CATEGORY
    category_emoji = "🏅"
    """Reputation: give +rep, track totals, grant threshold roles."""

    def __init__(self, bot: commands.Bot) -> None:
        self.category = _CATEGORY
        self.category_emoji = "🏅"
        self.bot = bot
        # Indirection so tests can pin the clock without monkeypatching
        # the time module globally.
        self.now_fn = time.time

    # -- shared helpers ---------------------------------------------------

    async def _bot_db(self):
        return getattr(self.bot, "db", None)

    async def _ctx_loc(self, ctx) -> str:
        return await _resolve_loc(
            getattr(ctx, "bot", None) or self.bot,
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
            interaction=getattr(ctx, "interaction", None),
        )

    async def _require_manager(self, ctx, reply) -> bool:
        """Gate the reward config: guild-only plus Manage Server."""
        loc = await self._ctx_loc(ctx)
        if getattr(ctx, "guild", None) is None:
            await reply(t("rep.guild_only", loc))
            return False
        perms = getattr(getattr(ctx, "author", None), "guild_permissions", None)
        if perms is None or not getattr(perms, "manage_guild", False):
            await reply(t("rep.no_permission", loc))
            return False
        return True

    async def _grant_earned(self, guild, member, total) -> list:
        """Grant every rep threshold role ``member`` has earned.

        Mirrors ``core/invites.grant_earned_rewards``: roles already
        held are skipped, and a missing role, a hierarchy failure, or
        a Discord Forbidden is logged and skipped -- never raised.
        """
        db = await self._bot_db()
        if guild is None or member is None or db is None:
            return []
        try:
            rewards = await db.get_rep_rewards(guild.id)
        except Exception:
            log.exception(
                "rep rewards: could not read thresholds (guild=%s, member=%s)",
                getattr(guild, "id", None), getattr(member, "id", None),
            )
            return []
        held_ids = {
            str(getattr(role, "id", ""))
            for role in (getattr(member, "roles", None) or [])
        }
        granted = []
        for role_id in earned_role_ids(total, rewards, held_ids):
            try:
                role_id_int = int(role_id)
            except (TypeError, ValueError):
                continue
            role = guild.get_role(role_id_int) if hasattr(guild, "get_role") else None
            if role is None:
                log.warning(
                    "rep reward role not found (guild=%s, role=%s)",
                    guild.id, role_id_int,
                )
                continue
            if _role_above_bot(guild, role):
                log.warning(
                    "rep reward role above bot top role, grant skipped "
                    "(guild=%s, member=%s, role=%s)",
                    guild.id, member.id, role_id_int,
                )
                continue
            try:
                await member.add_roles(
                    role, reason=f"Rep threshold reached: {total} rep"
                )
            except (discord.Forbidden, discord.HTTPException) as exc:
                log.warning(
                    "rep reward grant failed (guild=%s, member=%s, role=%s): %s",
                    guild.id, member.id, role_id_int, exc,
                )
                continue
            except Exception:
                log.exception(
                    "rep reward grant failed (guild=%s, member=%s, role=%s)",
                    guild.id, member.id, role_id_int,
                )
                continue
            granted.append(role)
            held_ids.add(str(role_id_int))
            log.info(
                "rep reward granted (guild=%s, member=%s, role=%s, rep=%s)",
                guild.id, member.id, role_id_int, total,
            )
        return granted

    async def _attempt_rep(self, guild, giver, target, loc, reply) -> bool:
        """Run one rep gift end to end; True only when the rep landed."""
        if guild is None or giver is None:
            await reply(t("rep.guild_only", loc))
            return False
        if target is None:
            await reply(t("rep.usage", loc, prefix="+rep"))
            return False
        db = await self._bot_db()
        now = int(self.now_fn())
        daily_given = await db.get_rep_given_count(
            guild.id, giver.id, now - DAILY_WINDOW_SECONDS
        )
        last_at = await db.get_last_rep_at(guild.id, giver.id, target.id)
        verdict = decide_rep(
            giver_id=giver.id,
            target_id=target.id,
            target_is_bot=bool(getattr(target, "bot", False)),
            daily_given_count=daily_given,
            seconds_since_last_pair=(
                None if last_at is None else now - int(last_at)
            ),
        )
        if verdict == "self":
            await reply(t("rep.self_rejected", loc, member=target.mention))
            return False
        if verdict == "bot":
            await reply(t("rep.bot_rejected", loc, member=target.mention))
            return False
        if verdict == "daily_limit":
            await reply(t(
                "rep.daily_limit_reached", loc,
                member=target.mention, limit=_fmt_num(DAILY_LIMIT, loc),
            ))
            return False
        if verdict == "same_target_cooldown":
            remaining = SAME_TARGET_COOLDOWN_SECONDS - (now - int(last_at))
            hours = max(1, math.ceil(remaining / 3600))
            await reply(t(
                "rep.same_target_cooldown", loc,
                member=target.mention, hours=_fmt_num(hours, loc),
            ))
            return False
        await db.record_rep(guild.id, giver.id, target.id, now)
        total = await db.get_rep_total(guild.id, target.id)
        granted = await self._grant_earned(guild, target, total)
        body = t(
            "rep.given_ok", loc,
            giver=giver.mention, target=target.mention,
            total=_fmt_num(total, loc),
        )
        if granted:
            body += "\n" + t(
                "rep.reward_earned", loc,
                roles=", ".join(role.mention for role in granted),
            )
        log.info(
            "rep given (guild=%s, giver=%s, target=%s, total=%s)",
            guild.id, giver.id, target.id, total,
        )
        await reply(body)
        return True

    async def _show_count(self, ctx, guild, member, reply) -> None:
        """Show one member's rep total and next threshold, if any."""
        loc = await self._ctx_loc(ctx)
        db = await self._bot_db()
        target = member or ctx.author
        total = await db.get_rep_total(guild.id, target.id)
        rewards = await db.get_rep_rewards(guild.id)
        upcoming = next_reward(total, rewards)
        if upcoming is None:
            next_text = t("rep.count.no_next", loc)
        else:
            threshold, role_id = upcoming
            role = guild.get_role(int(role_id)) if hasattr(guild, "get_role") else None
            role_text = role.mention if role is not None else t(
                "rep.count.role_id_text", loc, role_id=role_id
            )
            next_text = t(
                "rep.count.next_reward", loc,
                remaining=_fmt_num(threshold - total, loc), role=role_text,
            )
        embed = discord.Embed(
            title=t("rep.count.title", loc),
            description=t(
                "rep.count.body", loc,
                name=target.display_name, total=_fmt_num(total, loc),
                next=next_text,
            ),
            color=discord.Color.gold(),
        )
        await reply(embed=embed)

    # -- literal +rep pattern ---------------------------------------------

    @commands.Cog.listener()
    async def on_message(self, message) -> None:
        """Handle the literal ``+rep <@member>`` message pattern.

        Content that starts with the bot prefix can never match (the
        pattern requires a leading ``+``), so this cannot double-fire
        with normal command dispatch. Bot authors and DMs are ignored.
        """
        author = getattr(message, "author", None)
        guild = getattr(message, "guild", None)
        if author is None or guild is None or getattr(author, "bot", False):
            return
        target_id = parse_plus_rep(getattr(message, "content", ""))
        if target_id is None:
            return
        channel = getattr(message, "channel", None)
        if channel is None or not hasattr(channel, "send"):
            return

        async def _reply(text=None, embed=None):
            if embed is not None:
                await channel.send(embed=embed)
            else:
                await channel.send(text)

        loc = await _resolve_loc(
            self.bot, user_id=author.id, guild_id=guild.id
        )
        if target_id == "":
            await _reply(t("rep.usage", loc, prefix="+rep"))
            return
        target = guild.get_member(int(target_id)) if hasattr(guild, "get_member") else None
        if target is None:
            await _reply(t("rep.member_not_found", loc, user_id=target_id))
            return
        await self._attempt_rep(guild, author, target, loc, _reply)

    # -- hybrid command group ----------------------------------------------

    @commands.hybrid_group(
        name="rep",
        brief="Reputation: give +rep to helpful members.",
        description="Give rep, check totals, and climb the leaderboard.",
        invoke_without_command=True,
    )
    async def rep_group(
        self, ctx: commands.Context, member: discord.Member = None
    ) -> None:
        """Give rep to a member, or show your own total. Usage: `{prefix}rep <@member>` • `{prefix}rep` • `+rep <@member>`"""
        async def _reply(text=None, embed=None):
            if embed is not None:
                await ctx.send(embed=embed)
            else:
                await ctx.send(text)

        guild = getattr(ctx, "guild", None)
        if guild is None:
            await _reply(t("rep.guild_only", await self._ctx_loc(ctx)))
            return
        if member is None:
            await self._show_count(ctx, guild, None, _reply)
            return
        await self._attempt_rep(
            guild, ctx.author, member, await self._ctx_loc(ctx), _reply
        )

    @rep_group.command(
        name="count",
        brief="Show a member's rep total.",
        description="Show your own rep total, or another member's.",
    )
    async def rep_count(
        self, ctx: commands.Context, member: discord.Member = None
    ) -> None:
        """Show a member's rep total. Usage: `{prefix}rep count [@member]`"""

        async def _reply(text=None, embed=None):
            if embed is not None:
                await ctx.send(embed=embed)
            else:
                await ctx.send(text)

        guild = getattr(ctx, "guild", None)
        if guild is None:
            await _reply(t("rep.guild_only", await self._ctx_loc(ctx)))
            return
        await self._show_count(ctx, guild, member, _reply)

    @rep_group.command(
        name="leaderboard",
        brief="Show the rep leaderboard.",
        description="Rank members by the rep they have received.",
    )
    async def rep_leaderboard(self, ctx: commands.Context) -> None:
        """Show the rep leaderboard. Usage: `{prefix}rep leaderboard`"""

        async def _reply(text=None, embed=None):
            if embed is not None:
                await ctx.send(embed=embed)
            else:
                await ctx.send(text)

        guild = getattr(ctx, "guild", None)
        loc = await self._ctx_loc(ctx)
        if guild is None:
            await _reply(t("rep.guild_only", loc))
            return
        db = await self._bot_db()
        entries = await db.get_rep_leaderboard(guild.id, limit=10)
        if not entries:
            embed = discord.Embed(
                title=t("rep.leaderboard.empty_title", loc),
                description=t("rep.leaderboard.empty_body", loc),
                color=discord.Color.greyple(),
            )
            await _reply(embed=embed)
            return
        lines = []
        for rank, (user_id, total) in enumerate(entries, start=1):
            member = guild.get_member(int(user_id)) if hasattr(guild, "get_member") else None
            name = member.display_name if member is not None else t(
                "rep.leaderboard.unknown_member", loc, user_id=user_id
            )
            lines.append(t(
                "rep.leaderboard.row", loc,
                rank=_fmt_num(rank, loc), name=name,
                total=_fmt_num(total, loc),
            ))
        embed = discord.Embed(
            title=t("rep.leaderboard.title", loc),
            description="\n".join(lines),
            color=discord.Color.gold(),
        )
        await _reply(embed=embed)

    @rep_group.command(
        name="reward_add",
        brief="Set a rep threshold role reward (Manage Server).",
        description="Members reaching the rep threshold receive the role.",
    )
    async def rep_reward_add(
        self, ctx: commands.Context, threshold: int = None, role: discord.Role = None
    ) -> None:
        """Set a rep threshold role reward. Usage: `{prefix}rep reward_add <threshold> <@role>`"""

        async def _reply(text=None, embed=None):
            if embed is not None:
                await ctx.send(embed=embed)
            else:
                await ctx.send(text)

        if not await self._require_manager(ctx, _reply):
            return
        loc = await self._ctx_loc(ctx)
        guild = ctx.guild
        if threshold is None or role is None:
            await _reply(t("rep.reward.missing", loc))
            return
        if int(threshold) < 1:
            await _reply(t("rep.reward.invalid", loc))
            return
        if getattr(role, "guild", None) is not None and role.guild.id != guild.id:
            await _reply(t("rep.reward.role_wrong_guild", loc))
            return
        if getattr(role, "is_default", False) or str(getattr(role, "id", "")) == str(guild.id):
            await _reply(t("rep.reward.role_everyone", loc))
            return
        if getattr(role, "managed", False):
            await _reply(t("rep.reward.role_managed", loc))
            return
        if _role_above_bot(guild, role):
            log.warning(
                "rep reward role above bot, save rejected: guild_id=%s role_id=%s",
                guild.id, role.id,
            )
            await _reply(t("rep.reward.role_hierarchy", loc))
            return
        db = await self._bot_db()
        await db.set_rep_reward(guild.id, int(threshold), role.id)
        # Retroactive sweep: members who already meet the new threshold
        # earn the role now instead of waiting for their next rep gift.
        granted = 0
        for user_id, total in await db.get_rep_leaderboard(guild.id, limit=100):
            if total < int(threshold):
                continue
            member = guild.get_member(int(user_id)) if hasattr(guild, "get_member") else None
            if member is None:
                continue
            if await self._grant_earned(guild, member, total):
                granted += 1
        await _reply(t(
            "rep.reward.added_ok", loc,
            threshold=_fmt_num(threshold, loc), role=role.mention,
            granted=_fmt_num(granted, loc),
        ))

    @rep_group.command(
        name="reward_remove",
        brief="Remove a rep threshold role reward (Manage Server).",
        description="Stop granting the role at that rep threshold.",
    )
    async def rep_reward_remove(
        self, ctx: commands.Context, threshold: int = None
    ) -> None:
        """Remove a rep threshold role reward. Usage: `{prefix}rep reward_remove <threshold>`"""

        async def _reply(text=None, embed=None):
            if embed is not None:
                await ctx.send(embed=embed)
            else:
                await ctx.send(text)

        if not await self._require_manager(ctx, _reply):
            return
        loc = await self._ctx_loc(ctx)
        if threshold is None:
            await _reply(t("rep.reward.missing", loc))
            return
        db = await self._bot_db()
        removed = await db.remove_rep_reward(ctx.guild.id, int(threshold))
        if not removed:
            await _reply(t(
                "rep.reward.not_defined", loc,
                threshold=_fmt_num(threshold, loc),
            ))
            return
        await _reply(t(
            "rep.reward.removed_ok", loc,
            threshold=_fmt_num(threshold, loc),
        ))

    @rep_group.command(
        name="reward_list",
        brief="List rep threshold role rewards (Manage Server).",
        description="Show every defined rep threshold and its role.",
    )
    async def rep_reward_list(self, ctx: commands.Context) -> None:
        """List the rep threshold role rewards. Usage: `{prefix}rep reward_list`"""

        async def _reply(text=None, embed=None):
            if embed is not None:
                await ctx.send(embed=embed)
            else:
                await ctx.send(text)

        if not await self._require_manager(ctx, _reply):
            return
        loc = await self._ctx_loc(ctx)
        db = await self._bot_db()
        rewards = await db.get_rep_rewards(ctx.guild.id)
        if not rewards:
            await _reply(t("rep.reward.none", loc))
            return
        lines = []
        for threshold, role_id in rewards:
            role = ctx.guild.get_role(int(role_id)) if hasattr(ctx.guild, "get_role") else None
            role_text = role.mention if role is not None else t(
                "rep.reward.role_id_text", loc, role_id=role_id
            )
            lines.append(t(
                "rep.reward.list_row", loc,
                threshold=_fmt_num(threshold, loc), role=role_text,
            ))
        embed = discord.Embed(
            title=t("rep.reward.list_title", loc),
            description="\n".join(lines),
            color=discord.Color.gold(),
        )
        await _reply(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Reputation(bot))
