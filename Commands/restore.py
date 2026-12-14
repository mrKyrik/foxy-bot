"""Commands/restore.py
----------------------
Guild structure snapshot + additive restore (GAP-G7R, GAP-REPORT G7).

``/snapshot`` stores the guild's current structure (categories,
channels, roles) as the single active recovery image, overwriting
any previous one; a background loop refreshes it every six hours so
a fresh image exists even if nobody runs the command by hand.
``/restore`` recreates whatever is missing from that image — roles,
categories and channels that were deleted since. Restore is
additive only: it never deletes or edits anything that still
exists, and every difference it acts on (created, skipped,
failed) is reported in the reply and written to the admin-event
log.

Both commands are guild-owner-only (never admins), matching the
panic lock in ``Commands/antinuke.py``: the owner is the recovery
path, and a compromised administrator must not be able to aim a
restore — or overwrite the recovery image — either. Roles at or
above the bot's own top role are never created; they are listed
as skipped in the reply and the log instead.

Size contract: snapshots cap at 500 channels / 250 roles / 50
categories (the platform limits). On a larger reading the tail is
dropped and reported in the snapshot summary, so a huge guild
degrades to a partial image instead of failing outright.
"""

from __future__ import annotations

import asyncio
import inspect
import logging

import discord
from discord import app_commands
from discord.ext import commands, tasks

from core.checks import CommandNotAllowed
from core.embed import bot_thumbnail, standard_embed
from core.i18n import t
from core.server_snapshot import (
    apply_restore,
    bot_top_position,
    capture_snapshot,
    plan_restore,
)

log = logging.getLogger(__name__)

_COLOR = discord.Color.blurple()
_PERIODIC_HOURS = 6
_DISPLAY_CAP = 900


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
        log.exception("restore: locale resolution failed; falling back to 'tr'")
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


async def _save_snapshot(db, guild, taken_by: str) -> dict | None:
    """Capture and store the guild snapshot; None when storage is unavailable."""
    setter = getattr(db, "set_server_snapshot", None) if db is not None else None
    if setter is None or not inspect.iscoroutinefunction(setter):
        return None
    snapshot = capture_snapshot(guild, taken_by=taken_by)
    try:
        await setter(str(guild.id), snapshot)
    except Exception:
        log.warning("restore: snapshot save failed guild_id=%s", guild.id, exc_info=True)
        return None
    return snapshot


async def _load_snapshot(db, guild_id) -> dict | None:
    """Load the stored snapshot through the DB accessor, or None."""
    getter = getattr(db, "get_server_snapshot", None) if db is not None else None
    if getter is None or not inspect.iscoroutinefunction(getter):
        return None
    try:
        return await getter(str(guild_id))
    except Exception:
        log.warning("restore: snapshot load failed guild_id=%s", guild_id, exc_info=True)
        return None


async def _log_admin_event(db, guild_id, actor_id, action_type, reason) -> None:
    """Best-effort admin-event log row; never raises."""
    logger = getattr(db, "log_admin_event", None) if db is not None else None
    if logger is None or not inspect.iscoroutinefunction(logger):
        return
    try:
        await logger(str(guild_id), str(actor_id or ""), action_type, str(actor_id or ""), reason)
    except Exception:
        log.warning("restore: admin event log failed guild_id=%s", guild_id, exc_info=True)


def _join_capped(names) -> str:
    """Join display names, capping the field at embed-safe length."""
    text = ", ".join(names)
    if len(text) > _DISPLAY_CAP:
        text = text[:_DISPLAY_CAP] + "…"
    return text or "-"


class ServerSnapshot(commands.Cog):
    category = "Moderasyon"
    category_emoji = "🛡️"
    """Guild snapshot + additive restore commands (guild owner only)."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            # No running loop yet (unit-test construction); production
            # loads cogs inside the loop so this normally starts.
            log.debug("restore: periodic snapshot loop not started (no running loop)")
        else:
            self._periodic_snapshot.start()

    async def cog_unload(self) -> None:
        self._periodic_snapshot.cancel()

    @tasks.loop(hours=_PERIODIC_HOURS)
    async def _periodic_snapshot(self) -> None:
        """Refresh every guild's recovery image (single active snapshot)."""
        db = getattr(self.bot, "db", None)
        if db is None:
            return
        for guild in getattr(self.bot, "guilds", None) or []:
            await _save_snapshot(db, guild, taken_by="periodic")

    @_periodic_snapshot.before_loop
    async def _before_periodic(self) -> None:
        await self.bot.wait_until_ready()

    # -- manual snapshot -------------------------------------------------------

    @commands.hybrid_command(name="snapshot", description=app_commands.locale_str("cmd.snapshot.help"))
    @commands.guild_only()
    @_guild_owner_only()
    async def snapshot(self, ctx: commands.Context) -> None:
        """Stores a fresh recovery image of this server's structure (owner only).

        **Usage:** `{prefix}snapshot` • `/snapshot`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        snapshot = await _save_snapshot(self.bot.db, ctx.guild, taken_by=str(ctx.author.id))
        if snapshot is None:
            embed = standard_embed(
                t("restore.title", loc),
                t("restore.unavailable_body", loc),
                discord.Color.red(),
                thumbnail_url=bot_thumbnail(ctx.bot),
                footer="Kumiho • /snapshot",
            )
            await _send(ctx, embed=embed)
            return
        await _log_admin_event(
            self.bot.db, ctx.guild.id, ctx.author.id, "SERVER_SNAPSHOT",
            "roles={roles} categories={categories} channels={channels} truncated={truncated}".format(
                roles=snapshot["counts"]["roles"],
                categories=snapshot["counts"]["categories"],
                channels=snapshot["counts"]["channels"],
                truncated=sum(snapshot.get("truncated", {}).values()),
            ),
        )
        truncated_total = sum(snapshot.get("truncated", {}).values())
        embed = standard_embed(
            t("restore.title", loc),
            t("restore.snapshot_body", loc),
            discord.Color.green(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • /snapshot",
            fields=[
                (t("restore.field_summary", loc), t(
                    "restore.summary_value", loc,
                    roles=snapshot["counts"]["roles"],
                    categories=snapshot["counts"]["categories"],
                    channels=snapshot["counts"]["channels"],
                ), False),
                (t("restore.field_truncated", loc), t(
                    "restore.truncated_value", loc,
                    roles=snapshot["truncated"]["roles"],
                    categories=snapshot["truncated"]["categories"],
                    channels=snapshot["truncated"]["channels"],
                ), False),
            ],
        )
        if truncated_total:
            embed.description = t("restore.snapshot_body", loc) + " " + t("restore.truncated_note", loc)
        await _send(ctx, embed=embed)

    # -- additive restore ------------------------------------------------------

    @commands.hybrid_command(name="restore", description=app_commands.locale_str("cmd.restore.help"))
    @commands.guild_only()
    @_guild_owner_only()
    async def restore(self, ctx: commands.Context) -> None:
        """Recreates deleted roles, categories and channels from the snapshot (owner only).

        **Usage:** `{prefix}restore` • `/restore`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        snapshot = await _load_snapshot(self.bot.db, ctx.guild.id)
        if snapshot is None:
            embed = standard_embed(
                t("restore.title", loc),
                t("restore.no_snapshot_body", loc),
                discord.Color.red(),
                thumbnail_url=bot_thumbnail(ctx.bot),
                footer="Kumiho • /restore",
            )
            await _send(ctx, embed=embed)
            return

        current = capture_snapshot(ctx.guild)
        plan = plan_restore(snapshot, current, bot_top_position(ctx.guild))
        nothing = not (plan["roles"] or plan["categories"] or plan["channels"])
        result = await apply_restore(ctx.guild, plan)
        skipped_names = [entry["name"] for entry in plan["skipped_roles"]]
        reason = (
            f"roles_created={result['roles_created']} "
            f"categories_created={result['categories_created']} "
            f"channels_created={result['channels_created']} "
            f"unchanged={plan['unchanged']} "
            f"skipped_roles={len(skipped_names)} "
            f"errors={len(result['errors'])}"
        )
        await _log_admin_event(
            self.bot.db, ctx.guild.id, ctx.author.id, "SERVER_RESTORE", reason,
        )
        log.info(
            "restore: guild=%s actor=%s %s skipped=%s errors=%s",
            ctx.guild.id, ctx.author.id, reason, skipped_names, result["errors"],
        )

        fields = [
            (t("restore.field_counts", loc), t(
                "restore.counts_value", loc,
                roles=result["roles_created"],
                categories=result["categories_created"],
                channels=result["channels_created"],
                unchanged=plan["unchanged"],
            ), False),
        ]
        if skipped_names:
            fields.append((t("restore.field_skipped", loc), _join_capped(skipped_names), False))
        if result["errors"]:
            fields.append((t("restore.field_errors", loc), _join_capped(result["errors"]), False))
        body_key = "restore.nothing_body" if nothing and not result["errors"] else "restore.done_body"
        embed = standard_embed(
            t("restore.title", loc),
            t(body_key, loc),
            discord.Color.green() if not result["errors"] else discord.Color.orange(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • /restore",
            fields=fields,
        )
        await _send(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ServerSnapshot(bot))
