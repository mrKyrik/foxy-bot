from __future__ import annotations
"""
Commands/analytics.py
---------------------
Community analytics (GAP G17): per-channel message counters, a
per-member statistics surface, and activity roles that are granted
AND removed when the member's activity window expires.

Pinned behavior
---------------
- Every non-bot guild message increments ``channel_message_stats``
  for (guild, channel, author). This is deliberately NOT coupled to
  leveling XP: the 60-second XP cooldown and the XP channel-ignore
  list must not undercount real conversation.
- ``analytics channels`` ranks channels by total counted messages;
  ``analytics member`` summarises one member (level/XP from
  ``levels``, wallet/bank from ``economy``, message-counter split
  by channel, last activity).
- Activity roles are independent of level rewards: this cog never
  reads or writes ``level_rewards``. A member is ``active`` when
  their last counted message is inside the configured window and
  their total counter reaches the minimum; ``inactive`` when the
  last message is older than the window, or they never messaged
  and joined longer ago than the window.
- Provenance copies the voice-roles rule (G13): only roles this
  feature granted are recorded and later removed. A role the
  member already held from another system is never recorded, so
  expiring here cannot strip it.
- Large-guild limit: the hourly sweep runs ONE aggregate query per
  guild and iterates Discord's cached member list in memory.
  Members Discord has not cached are not reconciled (no per-member
  fetch storm); they join the sweep once they are cached.
- Configuration requires the Manage Server permission; the role
  must belong to the same guild, must not be @everyone or managed,
  and must sit strictly below the bot's top role.
"""

import inspect
import logging
from datetime import datetime, timezone

import discord
from discord.ext import commands, tasks

from core.analytics import (
    activity_decision,
    clamp_top_limit,
    clamp_window_days,
    parse_activity_settings,
    parse_activity_summaries,
    parse_channel_totals,
    parse_member_distribution,
)
from core.i18n import t
from core.voice_roles import grant_decision, removal_decision

log = logging.getLogger(__name__)

_LEGACY_DEFAULT_LOCALE = "tr"
_CATEGORY = "Genel Araçlar"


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
        log.exception("analytics: locale resolution failed; continuing in tr")
        return _LEGACY_DEFAULT_LOCALE


def _accessor(db, name):
    """Return the bound DB accessor only when it is a real coroutine."""
    accessor = getattr(db, name, None) if db is not None else None
    if accessor is not None and inspect.iscoroutinefunction(accessor):
        return accessor
    return None


async def _db_call(db, name, *args, fallback=None, **kwargs):
    """Call a Database accessor, or the plain-SQL fallback, or None.

    Partial test doubles (execute/fetchone/fetchall only) keep
    working via the SQL fallback; a DB with neither stays inert.
    """
    accessor = _accessor(db, name)
    if accessor is not None:
        return await accessor(*args, **kwargs)
    if fallback is None or db is None:
        return None
    return await fallback()


async def _increment_stat(db, guild_id, channel_id, user_id) -> None:
    """Count one message; inert when the DB has no accessor/SQL surface."""

    async def _sql():
        await db.execute(
            "INSERT OR IGNORE INTO channel_message_stats "
            "(guild_id, channel_id, user_id, message_count) VALUES (?, ?, ?, 0)",
            str(guild_id), str(channel_id), str(user_id),
        )
        await db.execute(
            "UPDATE channel_message_stats "
            "SET message_count = message_count + 1, updated_at = SYSTIMESTAMP "
            "WHERE guild_id = ? AND channel_id = ? AND user_id = ?",
            str(guild_id), str(channel_id), str(user_id),
        )

    await _db_call(
        db,
        "increment_channel_message_stat",
        guild_id, channel_id, user_id,
        fallback=_sql if db is not None and hasattr(db, "execute") else None,
    )


async def _get_top_channels(db, guild_id):
    rows = await _db_call(db, "get_top_channel_stats", guild_id)
    if rows is None and db is not None and hasattr(db, "fetchall"):
        rows = await db.fetchall(
            "SELECT channel_id, SUM(message_count) AS total "
            "FROM channel_message_stats WHERE guild_id = ? GROUP BY channel_id",
            str(guild_id),
        )
    return parse_channel_totals(rows or ())


async def _get_member_rows(db, guild_id, user_id):
    rows = await _db_call(db, "get_member_channel_stats", guild_id, user_id)
    if rows is None and db is not None and hasattr(db, "fetchall"):
        rows = await db.fetchall(
            "SELECT channel_id, message_count FROM channel_message_stats "
            "WHERE guild_id = ? AND user_id = ?",
            str(guild_id), str(user_id),
        )
    return rows or ()


async def _get_summaries(db, guild_id):
    rows = await _db_call(db, "get_guild_activity_summaries", guild_id)
    if rows is None and db is not None and hasattr(db, "fetchall"):
        rows = await db.fetchall(
            "SELECT user_id, SUM(message_count) AS total, "
            "MAX(updated_at) AS last_active "
            "FROM channel_message_stats WHERE guild_id = ? GROUP BY user_id",
            str(guild_id),
        )
    return parse_activity_summaries(rows or ())


async def _get_settings(db, guild_id):
    settings = await _db_call(db, "get_activity_role_settings", guild_id)
    if settings is not None:
        return settings
    if db is None or not hasattr(db, "fetchone"):
        return None
    row = await db.fetchone(
        "SELECT enabled, active_role_id, inactive_role_id, window_days, "
        "min_messages FROM activity_role_settings WHERE guild_id = ?",
        str(guild_id),
    )
    return parse_activity_settings(row)


async def _set_config(db, guild_id, **fields):
    result = await _db_call(
        db, "set_activity_role_config", guild_id, **fields
    )
    if result is not None:
        return result
    existing = await _get_settings(db, guild_id) or {
        "enabled": False,
        "active_role_id": None,
        "inactive_role_id": None,
        "window_days": 30,
        "min_messages": 1,
    }
    merged = {**existing, **fields}
    # ANALYTICS_UNSET means "keep"; the SQL path only receives real values.
    from core.database import ANALYTICS_UNSET

    merged = {
        key: (existing.get(key) if value is ANALYTICS_UNSET else value)
        for key, value in merged.items()
    }
    await db.execute(
        "INSERT OR REPLACE INTO activity_role_settings "
        "(guild_id, enabled, active_role_id, inactive_role_id, window_days, "
        "min_messages, updated_at) VALUES (?, ?, ?, ?, ?, ?, SYSTIMESTAMP)",
        str(guild_id),
        1 if merged["enabled"] else 0,
        str(merged["active_role_id"]) if merged["active_role_id"] is not None else None,
        str(merged["inactive_role_id"]) if merged["inactive_role_id"] is not None else None,
        int(merged["window_days"]),
        int(merged["min_messages"]),
    )
    return merged


async def _clear_settings(db, guild_id) -> bool:
    result = await _db_call(db, "clear_activity_role_settings", guild_id)
    if result is not None:
        return bool(result)
    if db is None or not hasattr(db, "execute"):
        return False
    outcome = await db.execute(
        "DELETE FROM activity_role_settings WHERE guild_id = ?", str(guild_id)
    )
    return getattr(outcome, "rowcount", 0) == 1


async def _get_grants(db, guild_id):
    rows = await _db_call(db, "get_activity_role_grants", guild_id)
    if rows is None and db is not None and hasattr(db, "fetchall"):
        rows = await db.fetchall(
            "SELECT user_id, role_id FROM activity_role_grants WHERE guild_id = ?",
            str(guild_id),
        )
    grants = set()
    for row in rows or ():
        try:
            grants.add((str(row["user_id"]), str(row["role_id"])))
        except (KeyError, IndexError, TypeError):
            try:
                grants.add((str(row[0]), str(row[1])))
            except (IndexError, TypeError):
                continue
    return grants


async def _record_grant(db, guild_id, user_id, role_id) -> None:
    done = await _db_call(
        db, "record_activity_role_grant", guild_id, user_id, role_id
    )
    if done is None and db is not None and hasattr(db, "execute"):
        await db.execute(
            "INSERT OR REPLACE INTO activity_role_grants "
            "(guild_id, user_id, role_id, granted_at) VALUES (?, ?, ?, SYSTIMESTAMP)",
            str(guild_id), str(user_id), str(role_id),
        )


async def _forget_grant(db, guild_id, user_id, role_id) -> None:
    done = await _db_call(
        db, "remove_activity_role_grant", guild_id, user_id, role_id
    )
    if done is None and db is not None and hasattr(db, "execute"):
        await db.execute(
            "DELETE FROM activity_role_grants "
            "WHERE guild_id = ? AND user_id = ? AND role_id = ?",
            str(guild_id), str(user_id), str(role_id),
        )


def _row_value(row, *names):
    """Read the first present key/index from a DB row, or None."""
    if row is None:
        return None
    for name in names:
        try:
            value = row[name]
        except (KeyError, IndexError, TypeError):
            continue
        if value is not None:
            return value
    return None


class Analytics(commands.Cog):
    category = _CATEGORY
    category_emoji = "📊"
    """Community analytics: channel counters, member stats, activity roles."""

    def __init__(self, bot: commands.Bot) -> None:
        self.category = _CATEGORY
        self.category_emoji = "📊"
        self.bot = bot
        self.activity_sweep.start()

    def cog_unload(self) -> None:
        self.activity_sweep.cancel()

    # ------------------------------------------------------------------
    # Message counter
    # ------------------------------------------------------------------

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        """Count every non-bot guild message (no XP cooldown coupling)."""
        if getattr(message.author, "bot", False) or getattr(message, "guild", None) is None:
            return
        try:
            await _increment_stat(
                self.bot.db,
                message.guild.id,
                message.channel.id,
                message.author.id,
            )
        except Exception:
            log.exception(
                "analytics: message counter failed guild=%s channel=%s user=%s",
                getattr(message.guild, "id", None),
                getattr(message.channel, "id", None),
                getattr(message.author, "id", None),
            )

    # ------------------------------------------------------------------
    # Activity-role reconciliation
    # ------------------------------------------------------------------

    @tasks.loop(minutes=60.0)
    async def activity_sweep(self) -> None:
        """Hourly sweep over every guild with activity roles enabled."""
        for guild in list(getattr(self.bot, "guilds", []) or ()):
            try:
                await self.reconcile_guild(guild)
            except Exception:
                log.exception(
                    "analytics: activity sweep failed guild=%s",
                    getattr(guild, "id", None),
                )

    @activity_sweep.before_loop
    async def _before_sweep(self) -> None:
        await self.bot.wait_until_ready()

    async def reconcile_guild(self, guild, now=None) -> dict:
        """Grant/expire activity roles for one guild; returns counters.

        Expired = the member no longer satisfies the window rule for
        a role this feature granted; it is removed and its
        provenance row deleted. Foreign roles are never touched.
        """
        counters = {"granted": 0, "removed": 0, "skipped": 0, "inert": False}
        db = self.bot.db
        settings = await _get_settings(db, guild.id)
        if not settings or not settings.get("enabled"):
            counters["inert"] = True
            return counters
        active_role_id = settings.get("active_role_id")
        inactive_role_id = settings.get("inactive_role_id")
        if not active_role_id and not inactive_role_id:
            counters["inert"] = True
            return counters
        moment = now or datetime.now(timezone.utc)
        summaries = await _get_summaries(db, guild.id)
        grants = await _get_grants(db, guild.id)
        bot_top = getattr(getattr(guild, "me", None), "top_role", None)
        bot_top_position = getattr(bot_top, "position", None)
        get_role = getattr(guild, "get_role", None)

        for member in list(getattr(guild, "members", []) or ()):
            if getattr(member, "bot", False):
                continue
            summary = summaries.get(str(member.id), {"total": 0, "last_active": None})
            kind = activity_decision(
                total_messages=summary["total"],
                last_active=summary["last_active"],
                joined_at=getattr(member, "joined_at", None),
                now=moment,
                window_days=settings["window_days"],
                min_messages=settings["min_messages"],
            )
            desired_role_id = (
                active_role_id
                if kind == "active"
                else inactive_role_id
                if kind == "inactive"
                else None
            )
            member_role_ids = {
                str(getattr(role, "id", "")) for role in (getattr(member, "roles", []) or ())
            }
            # Expire every feature-granted role that is no longer desired.
            for role_id in (active_role_id, inactive_role_id):
                if not role_id or str(role_id) == str(desired_role_id):
                    continue
                if (str(member.id), str(role_id)) not in grants:
                    continue
                role = get_role(int(role_id)) if get_role is not None else None
                verdict = removal_decision(
                    role,
                    member_role_ids=member_role_ids,
                    bot_top_position=bot_top_position,
                )
                if verdict == "remove":
                    try:
                        await member.remove_roles(role, reason="Activity role expired")
                    except Exception:
                        log.exception(
                            "analytics: activity role removal failed guild=%s user=%s role=%s",
                            guild.id, member.id, role_id,
                        )
                        counters["skipped"] += 1
                        continue
                    await _forget_grant(db, guild.id, member.id, role_id)
                    grants.discard((str(member.id), str(role_id)))
                    member_role_ids.discard(str(role_id))
                    counters["removed"] += 1
                elif verdict == "not_present":
                    await _forget_grant(db, guild.id, member.id, role_id)
                    grants.discard((str(member.id), str(role_id)))
                else:
                    counters["skipped"] += 1
            if not desired_role_id:
                continue
            if str(desired_role_id) in member_role_ids:
                # Already held: a foreign grant stays unrecorded (provenance).
                continue
            role = get_role(int(desired_role_id)) if get_role is not None else None
            verdict = grant_decision(
                role,
                guild_id=guild.id,
                member_role_ids=member_role_ids,
                bot_top_position=bot_top_position,
            )
            if verdict != "grant":
                counters["skipped"] += 1
                continue
            try:
                await member.add_roles(role, reason="Activity role")
            except Exception:
                log.exception(
                    "analytics: activity role grant failed guild=%s user=%s role=%s",
                    guild.id, member.id, desired_role_id,
                )
                counters["skipped"] += 1
                continue
            await _record_grant(db, guild.id, member.id, desired_role_id)
            grants.add((str(member.id), str(desired_role_id)))
            counters["granted"] += 1
        return counters

    # ------------------------------------------------------------------
    # Command helpers
    # ------------------------------------------------------------------

    async def _require_manager(self, ctx) -> bool:
        """Gate the config commands: guild-only plus Manage Server."""
        loc = await _resolve_loc(
            getattr(ctx, "bot", None),
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
            interaction=getattr(ctx, "interaction", None),
        )
        if getattr(ctx, "guild", None) is None:
            await ctx.send(t("analytics.guild_only", loc))
            return False
        perms = getattr(getattr(ctx, "author", None), "guild_permissions", None)
        if perms is None or not getattr(perms, "manage_guild", False):
            await ctx.send(t("analytics.no_permission", loc))
            return False
        return True

    async def _validate_role(self, ctx, role) -> bool:
        """Reject cross-guild, @everyone, managed and >= bot-top roles."""
        loc = await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=ctx.guild.id,
            interaction=getattr(ctx, "interaction", None),
        )
        if getattr(role, "guild", None) is not None and role.guild.id != ctx.guild.id:
            await ctx.send(t("analytics.activity_role_wrong_guild", loc))
            return False
        if getattr(role, "is_default", False) or str(getattr(role, "id", "")) == str(ctx.guild.id):
            await ctx.send(t("analytics.activity_role_everyone", loc))
            return False
        if getattr(role, "managed", False):
            await ctx.send(t("analytics.activity_role_managed", loc))
            return False
        bot_pos = getattr(getattr(getattr(ctx.guild, "me", None), "top_role", None), "position", None)
        role_pos = getattr(role, "position", None)
        if bot_pos is not None and role_pos is not None and int(role_pos) >= int(bot_pos):
            log.warning(
                "analytics: activity role rejected (hierarchy) guild=%s role=%s",
                ctx.guild.id, role.id,
            )
            await ctx.send(t("analytics.activity_role_hierarchy", loc))
            return False
        return True

    async def _loc(self, ctx) -> str:
        return await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=getattr(ctx.guild, "id", None),
            interaction=getattr(ctx, "interaction", None),
        )

    # ------------------------------------------------------------------
    # Commands
    # ------------------------------------------------------------------

    @commands.hybrid_group(
        name="analytics",
        brief="Community analytics and activity roles.",
        description="Channel counters, member statistics and activity roles.",
    )
    async def analytics_group(self, ctx: commands.Context) -> None:
        """Show the busiest channels. Usage: `{prefix}analytics`"""
        if getattr(ctx, "guild", None) is None:
            loc = await self._loc(ctx)
            await ctx.send(t("analytics.guild_only", loc))
            return
        await self._send_top_channels(ctx, 10)

    async def _send_top_channels(self, ctx, limit) -> None:
        loc = await self._loc(ctx)
        limit = clamp_top_limit(limit)
        totals = await _get_top_channels(self.bot.db, ctx.guild.id)
        if totals:
            lines = "\n".join(
                t(
                    "analytics.channels_line", loc,
                    rank=index + 1,
                    channel=f"<#{entry['channel_id']}>",
                    total=entry["total"],
                )
                for index, entry in enumerate(totals[:limit])
            )
        else:
            lines = t("analytics.channels_empty", loc)
        embed = discord.Embed(
            title=t("analytics.channels_title", loc),
            description=t("analytics.status_body", loc, body=lines),
            color=discord.Color.blurple(),
        )
        await ctx.send(embed=embed)

    @analytics_group.command(
        name="channels",
        brief="Show the busiest channels by message count.",
        description="Rank channels by counted messages.",
    )
    async def analytics_channels(
        self, ctx: commands.Context, limit: int = 10
    ) -> None:
        """Usage: `{prefix}analytics channels [limit]`"""
        if getattr(ctx, "guild", None) is None:
            loc = await self._loc(ctx)
            await ctx.send(t("analytics.guild_only", loc))
            return
        await self._send_top_channels(ctx, limit)

    @analytics_group.command(
        name="member",
        brief="Show one member's level, balance and channel split.",
        description="Per-member statistics summary.",
    )
    async def analytics_member(
        self, ctx: commands.Context, member: discord.Member = None
    ) -> None:
        """Usage: `{prefix}analytics member [@user]`"""
        if getattr(ctx, "guild", None) is None:
            loc = await self._loc(ctx)
            await ctx.send(t("analytics.guild_only", loc))
            return
        target = member or ctx.author
        loc = await self._loc(ctx)
        db = self.bot.db
        level_row = None
        eco_row = None
        if db is not None and hasattr(db, "fetchone"):
            try:
                level_row = await db.fetchone(
                    "SELECT xp, level, message_count FROM levels "
                    "WHERE user_id = ? AND guild_id = ?",
                    str(target.id), str(ctx.guild.id),
                )
            except Exception:
                log.exception("analytics: member level lookup failed")
            try:
                eco_row = await db.fetchone(
                    "SELECT wallet, bank FROM economy "
                    "WHERE user_id = ? AND guild_id = ?",
                    str(target.id), str(ctx.guild.id),
                )
            except Exception:
                log.exception("analytics: member economy lookup failed")
        distribution = parse_member_distribution(
            await _get_member_rows(db, ctx.guild.id, target.id)
        )
        total_messages = sum(entry["count"] for entry in distribution)
        summaries = await _get_summaries(db, ctx.guild.id)
        last_active = summaries.get(str(target.id), {}).get("last_active")
        last_text = last_active.isoformat() if last_active is not None else "-"
        if level_row is not None:
            level_line = t(
                "analytics.member_level_line", loc,
                level=_row_value(level_row, "level", 1),
                xp=_row_value(level_row, "xp", 0),
            )
        else:
            level_line = t("analytics.member_no_level_line", loc)
        if eco_row is not None:
            wallet = _row_value(eco_row, "wallet", 0) or 0
            bank = _row_value(eco_row, "bank", 1) or 0
            balance_line = t(
                "analytics.member_balance_line", loc,
                wallet=wallet, bank=bank, total=wallet + bank,
            )
        else:
            balance_line = t("analytics.member_no_economy_line", loc)
        if distribution:
            dist_lines = "\n".join(
                t(
                    "analytics.distribution_line", loc,
                    channel=f"<#{entry['channel_id']}>",
                    count=entry["count"],
                    percent=entry["percent"],
                )
                for entry in distribution[:5]
            )
        else:
            dist_lines = t("analytics.distribution_empty", loc)
        body = "\n".join(
            [
                t(
                    "analytics.member_stats_body", loc,
                    mention=target.mention,
                    messages=total_messages,
                    last_active=last_text,
                ),
                level_line,
                balance_line,
                dist_lines,
            ]
        )
        embed = discord.Embed(
            title=t("analytics.member_stats_title", loc),
            description=body,
            color=discord.Color.blurple(),
        )
        await ctx.send(embed=embed)

    @analytics_group.command(
        name="activity",
        brief="Show the activity-role configuration.",
        description="Activity role status (Manage Server).",
    )
    async def analytics_activity(self, ctx: commands.Context) -> None:
        """Usage: `{prefix}analytics activity`"""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        settings = await _get_settings(self.bot.db, ctx.guild.id)
        if not settings:
            await ctx.send(t("analytics.activity_not_configured", loc))
            return
        await ctx.send(t(
            "analytics.activity_status_body", loc,
            state="on" if settings["enabled"] else "off",
            active=f"<@&{settings['active_role_id']}>" if settings["active_role_id"] else "-",
            inactive=f"<@&{settings['inactive_role_id']}>" if settings["inactive_role_id"] else "-",
            window=settings["window_days"],
            min_messages=settings["min_messages"],
        ))

    @analytics_group.command(
        name="activity-set-active",
        brief="Set the active-member role and window.",
        description="Grant this role to members active inside the window.",
    )
    async def analytics_activity_set_active(
        self,
        ctx: commands.Context,
        role: discord.Role,
        days: int = 30,
        min_messages: int = 1,
    ) -> None:
        """Usage: `{prefix}analytics activity-set-active <@role> [days] [min]`"""
        if not await self._require_manager(ctx):
            return
        if not await self._validate_role(ctx, role):
            return
        loc = await self._loc(ctx)
        await _set_config(
            self.bot.db, ctx.guild.id,
            active_role_id=str(role.id),
            window_days=clamp_window_days(days),
            min_messages=max(1, int(min_messages)),
        )
        await ctx.send(t(
            "analytics.activity_set_active_ok", loc,
            role=f"<@&{role.id}>",
            window=clamp_window_days(days),
            min_messages=max(1, int(min_messages)),
        ))

    @analytics_group.command(
        name="activity-set-inactive",
        brief="Set the inactive-member role and window.",
        description="Grant this role to members idle beyond the window.",
    )
    async def analytics_activity_set_inactive(
        self,
        ctx: commands.Context,
        role: discord.Role,
        days: int = 30,
    ) -> None:
        """Usage: `{prefix}analytics activity-set-inactive <@role> [days]`"""
        if not await self._require_manager(ctx):
            return
        if not await self._validate_role(ctx, role):
            return
        loc = await self._loc(ctx)
        await _set_config(
            self.bot.db, ctx.guild.id,
            inactive_role_id=str(role.id),
            window_days=clamp_window_days(days),
        )
        await ctx.send(t(
            "analytics.activity_set_inactive_ok", loc,
            role=f"<@&{role.id}>",
            window=clamp_window_days(days),
        ))

    @analytics_group.command(
        name="activity-enable",
        brief="Turn activity roles on.",
        description="Start granting and expiring activity roles.",
    )
    async def analytics_activity_enable(self, ctx: commands.Context) -> None:
        """Usage: `{prefix}analytics activity-enable`"""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        await _set_config(self.bot.db, ctx.guild.id, enabled=True)
        await ctx.send(t("analytics.activity_enabled_ok", loc))

    @analytics_group.command(
        name="activity-disable",
        brief="Turn activity roles off.",
        description="Stop granting; already-granted roles stay until expiry runs again.",
    )
    async def analytics_activity_disable(self, ctx: commands.Context) -> None:
        """Usage: `{prefix}analytics activity-disable`"""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        await _set_config(self.bot.db, ctx.guild.id, enabled=False)
        await ctx.send(t("analytics.activity_disabled_ok", loc))

    @analytics_group.command(
        name="activity-clear",
        brief="Clear the activity-role configuration.",
        description="Delete the guild's activity-role settings row.",
    )
    async def analytics_activity_clear(self, ctx: commands.Context) -> None:
        """Usage: `{prefix}analytics activity-clear`"""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        await _clear_settings(self.bot.db, ctx.guild.id)
        await ctx.send(t("analytics.activity_cleared_ok", loc))

    @analytics_group.command(
        name="activity-sync",
        brief="Reconcile activity roles now.",
        description="Grant and expire activity roles immediately.",
    )
    async def analytics_activity_sync(self, ctx: commands.Context) -> None:
        """Usage: `{prefix}analytics activity-sync`"""
        if not await self._require_manager(ctx):
            return
        loc = await self._loc(ctx)
        counters = await self.reconcile_guild(ctx.guild)
        await ctx.send(t(
            "analytics.activity_sync_done", loc,
            granted=counters["granted"],
            removed=counters["removed"],
            skipped=counters["skipped"],
        ))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Analytics(bot))
