from __future__ import annotations
"""
Commands/starboard.py
---------------------
Starboard: when a message collects enough ⭐ reactions, a copy is posted
to the guild's starboard channel (content + jump link + star count).

Pinned behavior
---------------
- Threshold crossing posts exactly once per message; further stars only
  edit the starboard embed's count (never a second post).
- Dropping below the threshold deletes the starboard message and its
  entry row, so a later re-crossing posts once again.
- Disabling starboard or changing its channel does not migrate or delete
  existing posts; later updates/removals target the channel and message
  recorded on the entry.
- Ignored: DM reactions, bot-authored messages, messages already inside
  the starboard channel itself, non-⭐ reactions, and guilds without a
  configured starboard channel.
- Configuration requires the Manage Server permission. The target
  channel must belong to the same guild and the bot must be able to send
  messages and embed links there, otherwise the setting is rejected.
"""

import inspect
import logging

import discord
from discord.ext import commands

from core.i18n import t

log = logging.getLogger(__name__)

STAR_EMOJI = "⭐"
MIN_THRESHOLD = 1
MAX_THRESHOLD = 25
DEFAULT_THRESHOLD = 3
_LEGACY_DEFAULT_LOCALE = "tr"
_CATEGORY = "Genel Araçlar"


def _is_star(emoji) -> bool:
    """Return True when a reaction emoji is the ⭐ star (VS16-tolerant)."""
    return str(emoji).replace("️", "") == STAR_EMOJI


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy fallback matches suggestions.py."""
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
        log.exception("starboard: locale resolution failed; continuing in tr")
        return _LEGACY_DEFAULT_LOCALE


# ---------------------------------------------------------------------------
# Storage access: prefer Database accessors, fall back to plain SQL so
# partial test doubles (execute/fetchone only) keep working.
# ---------------------------------------------------------------------------


async def _get_settings(db, guild_id):
    getter = getattr(db, "get_starboard_settings", None)
    if getter is not None and inspect.iscoroutinefunction(getter):
        return await getter(guild_id)
    row = await db.fetchone(
        "SELECT channel_id, threshold FROM starboard_settings WHERE guild_id = ?",
        str(guild_id),
    )
    if row is None:
        return None
    try:
        channel_id, threshold = row["channel_id"], row["threshold"]
    except (KeyError, IndexError, TypeError):
        channel_id, threshold = row[0], row[1]
    return {
        "channel_id": str(channel_id) if channel_id is not None else None,
        "threshold": int(threshold) if threshold is not None else DEFAULT_THRESHOLD,
    }


async def _set_channel(db, guild_id, channel_id):
    setter = getattr(db, "set_starboard_settings", None)
    if setter is not None and inspect.iscoroutinefunction(setter):
        return await setter(guild_id, channel_id=channel_id)
    existing = await _get_settings(db, guild_id) or {
        "channel_id": None,
        "threshold": DEFAULT_THRESHOLD,
    }
    await db.execute(
        "INSERT OR REPLACE INTO starboard_settings "
        "(guild_id, channel_id, threshold, updated_at) VALUES (?, ?, ?, SYSTIMESTAMP)",
        str(guild_id),
        str(channel_id) if channel_id is not None else None,
        existing["threshold"],
    )


async def _set_threshold(db, guild_id, threshold):
    setter = getattr(db, "set_starboard_settings", None)
    if setter is not None and inspect.iscoroutinefunction(setter):
        return await setter(guild_id, threshold=threshold)
    existing = await _get_settings(db, guild_id) or {
        "channel_id": None,
        "threshold": DEFAULT_THRESHOLD,
    }
    await db.execute(
        "INSERT OR REPLACE INTO starboard_settings "
        "(guild_id, channel_id, threshold, updated_at) VALUES (?, ?, ?, SYSTIMESTAMP)",
        str(guild_id),
        existing["channel_id"],
        int(threshold),
    )


async def _get_entry(db, guild_id, message_id):
    getter = getattr(db, "get_starboard_entry", None)
    if getter is not None and inspect.iscoroutinefunction(getter):
        return await getter(guild_id, message_id)
    row = await db.fetchone(
        "SELECT channel_id, starboard_message_id, star_count FROM starboard_entries "
        "WHERE guild_id = ? AND message_id = ?",
        str(guild_id), str(message_id),
    )
    if row is None:
        return None
    try:
        channel_id = row["channel_id"]
        sb_id = row["starboard_message_id"]
        count = row["star_count"]
    except (KeyError, IndexError, TypeError):
        channel_id, sb_id, count = row[0], row[1], row[2]
    return {
        "channel_id": str(channel_id),
        "starboard_message_id": str(sb_id),
        "star_count": int(count) if count is not None else 0,
    }


async def _upsert_entry(db, guild_id, message_id, channel_id, sb_message_id, count):
    setter = getattr(db, "upsert_starboard_entry", None)
    if setter is not None and inspect.iscoroutinefunction(setter):
        return await setter(guild_id, message_id, channel_id, sb_message_id, count)
    await db.execute(
        "INSERT OR REPLACE INTO starboard_entries "
        "(guild_id, message_id, channel_id, starboard_message_id, star_count, updated_at) "
        "VALUES (?, ?, ?, ?, ?, SYSTIMESTAMP)",
        str(guild_id), str(message_id), str(channel_id), str(sb_message_id), int(count),
    )


async def _delete_entry(db, guild_id, message_id):
    deleter = getattr(db, "delete_starboard_entry", None)
    if deleter is not None and inspect.iscoroutinefunction(deleter):
        return await deleter(guild_id, message_id)
    await db.execute(
        "DELETE FROM starboard_entries WHERE guild_id = ? AND message_id = ?",
        str(guild_id), str(message_id),
    )


def build_starboard_embed(message, star_count, loc) -> discord.Embed:
    """Build the starboard post embed for a message and its star count."""
    content = (getattr(message, "content", "") or "").strip()
    if len(content) > 1000:
        content = content[:997] + "..."
    if not content:
        content = t("starboard.no_content", loc)
    embed = discord.Embed(
        title=t("starboard.title", loc, count=star_count),
        description=content,
        color=discord.Color.gold(),
        timestamp=getattr(message, "created_at", None),
    )
    author = getattr(message, "author", None)
    if author is not None:
        embed.set_author(
            name=getattr(author, "display_name", None) or str(author),
            icon_url=getattr(getattr(author, "display_avatar", None), "url", None),
        )
    channel = getattr(message, "channel", None)
    jump_url = getattr(message, "jump_url", None)
    channel_name = getattr(channel, "name", None)
    fields = []
    if channel_name:
        fields.append((
            t("starboard.field_channel", loc),
            f"<#{channel.id}>" if getattr(channel, "id", None) else str(channel_name),
        ))
    if jump_url:
        fields.append((
            t("starboard.field_jump", loc),
            f"[{t('starboard.jump_label', loc)}]({jump_url})",
        ))
    for name, value in fields:
        embed.add_field(name=name, value=value, inline=True)
    for attachment in getattr(message, "attachments", []) or []:
        url = getattr(attachment, "url", "") or ""
        ctype = getattr(attachment, "content_type", "") or ""
        if "image" in ctype or url.lower().split("?")[0].endswith(
            (".png", ".jpg", ".jpeg", ".gif", ".webp")
        ):
            embed.set_image(url=url)
            break
    embed.set_footer(text=t("starboard.footer", loc, count=star_count))
    return embed


async def _resolve_channel(bot, guild, channel_id):
    """Resolve a channel by id through the guild cache, then the bot."""
    if guild is not None:
        channel = guild.get_channel(int(channel_id))
        if channel is not None:
            return channel
    channel = bot.get_channel(int(channel_id)) if bot is not None else None
    if channel is not None:
        return channel
    try:
        return await bot.fetch_channel(int(channel_id))
    except Exception:
        log.warning("starboard: channel %s could not be resolved", channel_id)
        return None


class Starboard(commands.Cog):
    category = _CATEGORY
    category_emoji = "⭐"
    """Starboard: highlight messages that reach the ⭐ threshold."""

    def __init__(self, bot: commands.Bot) -> None:
        self.category = _CATEGORY
        self.category_emoji = "⭐"
        self.bot = bot

    # -- reaction sync ---------------------------------------------------

    async def _handle_reaction(self, payload) -> None:
        """Fetch the reacted message and sync its starboard post."""
        if getattr(payload, "guild_id", None) is None:
            return  # DM reactions never reach a guild starboard.
        if not _is_star(getattr(payload, "emoji", "")):
            return
        channel = self.bot.get_channel(payload.channel_id)
        if channel is None:
            try:
                channel = await self.bot.fetch_channel(payload.channel_id)
            except Exception:
                log.debug("starboard: channel %s not fetchable", payload.channel_id)
                return
        try:
            message = await channel.fetch_message(payload.message_id)
        except discord.HTTPException:
            log.debug("starboard: message %s not fetchable", payload.message_id)
            return
        star_count = sum(
            getattr(reaction, "count", 0)
            for reaction in getattr(message, "reactions", []) or []
            if _is_star(getattr(reaction, "emoji", ""))
        )
        await self._sync_starboard(message, star_count)

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload) -> None:
        """Sync the starboard whenever a ⭐ reaction is added."""
        await self._handle_reaction(payload)

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload) -> None:
        """Sync the starboard whenever a ⭐ reaction is removed."""
        await self._handle_reaction(payload)

    async def _fetch_entry_message(self, guild, entry):
        """Fetch the recorded starboard message for an entry, or None."""
        channel = await _resolve_channel(self.bot, guild, entry["channel_id"])
        if channel is None:
            return None
        try:
            return await channel.fetch_message(int(entry["starboard_message_id"]))
        except discord.NotFound:
            return None
        except discord.HTTPException:
            log.warning("starboard: entry message %s fetch failed",
                        entry["starboard_message_id"], exc_info=True)
            return None

    async def _sync_starboard(self, message, star_count) -> str:
        """Apply the pinned starboard rules for one message/count pair.

        Returns an outcome token: ``disabled``, ``invalid_threshold``,
        ``ignored_starboard_channel``, ``ignored_bot``,
        ``channel_missing``, ``posted``, ``updated``, ``reposted``,
        ``removed_below_threshold`` or ``below_threshold``.
        """
        guild = getattr(message, "guild", None)
        if guild is None:
            return "disabled"
        db = self.bot.db
        settings = await _get_settings(db, guild.id)
        if not settings or not settings.get("channel_id"):
            return "disabled"
        threshold = settings.get("threshold", DEFAULT_THRESHOLD)
        if not isinstance(threshold, int) or not (
            MIN_THRESHOLD <= threshold <= MAX_THRESHOLD
        ):
            log.warning("starboard: invalid threshold %r for guild %s",
                        threshold, guild.id)
            return "invalid_threshold"
        source_channel = getattr(message, "channel", None)
        if source_channel is not None and str(getattr(source_channel, "id", "")) == str(
            settings["channel_id"]
        ):
            return "ignored_starboard_channel"
        if getattr(getattr(message, "author", None), "bot", False):
            return "ignored_bot"

        entry = await _get_entry(db, guild.id, message.id)
        loc = await _resolve_loc(self.bot, guild_id=guild.id)

        if star_count >= threshold:
            if entry is not None:
                existing = await self._fetch_entry_message(guild, entry)
                if existing is not None:
                    if entry.get("star_count") != star_count:
                        try:
                            await existing.edit(
                                embed=build_starboard_embed(message, star_count, loc)
                            )
                        except discord.HTTPException:
                            log.warning(
                                "starboard: count update failed for message %s",
                                message.id, exc_info=True,
                            )
                            return "updated"
                        await _upsert_entry(
                            db, guild.id, message.id, existing.channel.id,
                            existing.id, star_count,
                        )
                    return "updated"
                # The recorded post is gone (deleted by hand): drop the
                # stale entry and fall through to a fresh single post.
                await _delete_entry(db, guild.id, message.id)
                entry = "stale"
            star_channel = await _resolve_channel(
                self.bot, guild, settings["channel_id"]
            )
            if star_channel is None:
                log.warning("starboard: configured channel %s missing in guild %s",
                            settings["channel_id"], guild.id)
                return "channel_missing"
            try:
                sent = await star_channel.send(
                    embed=build_starboard_embed(message, star_count, loc),
                    allowed_mentions=discord.AllowedMentions(
                        everyone=False, roles=False, users=False
                    ),
                )
            except discord.HTTPException:
                log.warning("starboard: post failed in channel %s",
                            star_channel.id, exc_info=True)
                return "channel_missing"
            await _upsert_entry(
                db, guild.id, message.id, star_channel.id, sent.id, star_count
            )
            return "reposted" if entry == "stale" else "posted"

        # Below threshold: remove the post and its entry (pinned rule).
        if entry is not None:
            existing = await self._fetch_entry_message(guild, entry)
            if existing is not None:
                try:
                    await existing.delete()
                except discord.NotFound:
                    pass
                except discord.HTTPException:
                    log.warning("starboard: delete failed for message %s",
                                existing.id, exc_info=True)
            await _delete_entry(db, guild.id, message.id)
            return "removed_below_threshold"
        return "below_threshold"

    # -- configuration ----------------------------------------------------

    async def _require_manager(self, ctx) -> bool:
        """Gate the config group: guild-only plus Manage Server."""
        loc = await _resolve_loc(
            getattr(ctx, "bot", None),
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
            interaction=getattr(ctx, "interaction", None),
        )
        if getattr(ctx, "guild", None) is None:
            await ctx.send(t("starboard.guild_only", loc))
            return False
        perms = getattr(getattr(ctx, "author", None), "guild_permissions", None)
        if perms is None or not getattr(perms, "manage_guild", False):
            await ctx.send(t("starboard.no_permission", loc))
            return False
        return True

    @commands.hybrid_group(
        name="starboard",
        brief="Starboard settings (Manage Server).",
        description="Configure the starboard channel and ⭐ threshold.",
    )
    async def starboard_group(self, ctx: commands.Context) -> None:
        """Show the starboard settings. Usage: `{prefix}starboard`"""
        if not await self._require_manager(ctx):
            return
        loc = await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=ctx.guild.id,
            interaction=getattr(ctx, "interaction", None),
        )
        settings = await _get_settings(self.bot.db, ctx.guild.id) or {
            "channel_id": None,
            "threshold": DEFAULT_THRESHOLD,
        }
        channel_id = settings.get("channel_id")
        channel_text = f"<#{channel_id}>" if channel_id else t("starboard.not_set", loc)
        embed = discord.Embed(
            title=t("starboard.title_status", loc),
            description=t(
                "starboard.status_body", loc,
                channel=channel_text, threshold=settings.get("threshold"),
            ),
            color=discord.Color.gold(),
        )
        embed.add_field(
            name=t("starboard.field_behavior", loc),
            value=t("starboard.below_behavior", loc),
            inline=False,
        )
        await ctx.send(embed=embed)

    @starboard_group.command(
        name="channel",
        brief="Set the starboard channel.",
        description="Set where starred messages are posted.",
    )
    async def starboard_channel(
        self, ctx: commands.Context, channel: discord.TextChannel
    ) -> None:
        """Set the starboard channel. Usage: `{prefix}starboard channel <#channel>`"""
        if not await self._require_manager(ctx):
            return
        loc = await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=ctx.guild.id,
            interaction=getattr(ctx, "interaction", None),
        )
        if channel.guild is not None and channel.guild.id != ctx.guild.id:
            await ctx.send(t("starboard.channel_wrong_guild", loc))
            return
        me = ctx.guild.me
        perms = channel.permissions_for(me) if me is not None else None
        if perms is None or not (
            getattr(perms, "send_messages", False)
            and getattr(perms, "embed_links", False)
        ):
            await ctx.send(t("starboard.channel_no_permission", loc))
            return
        await _set_channel(self.bot.db, ctx.guild.id, channel.id)
        await ctx.send(t("starboard.channel_ok", loc, channel=f"<#{channel.id}>"))

    @starboard_group.command(
        name="threshold",
        brief="Set the ⭐ threshold.",
        description="Set how many ⭐ reactions a message needs.",
    )
    async def starboard_threshold(
        self, ctx: commands.Context, threshold: int
    ) -> None:
        """Set the ⭐ threshold. Usage: `{prefix}starboard threshold <count>`"""
        if not await self._require_manager(ctx):
            return
        loc = await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=ctx.guild.id,
            interaction=getattr(ctx, "interaction", None),
        )
        if not (MIN_THRESHOLD <= threshold <= MAX_THRESHOLD):
            await ctx.send(t(
                "starboard.invalid_threshold", loc,
                min=MIN_THRESHOLD, max=MAX_THRESHOLD,
            ))
            return
        await _set_threshold(self.bot.db, ctx.guild.id, threshold)
        await ctx.send(t("starboard.threshold_ok", loc, threshold=threshold))

    @starboard_group.command(
        name="disable",
        brief="Disable the starboard.",
        description="Clear the starboard channel; existing posts stay.",
    )
    async def starboard_disable(self, ctx: commands.Context) -> None:
        """Disable the starboard. Usage: `{prefix}starboard disable`"""
        if not await self._require_manager(ctx):
            return
        loc = await _resolve_loc(
            ctx.bot,
            user_id=getattr(ctx.author, "id", None),
            guild_id=ctx.guild.id,
            interaction=getattr(ctx, "interaction", None),
        )
        await _set_channel(self.bot.db, ctx.guild.id, None)
        await ctx.send(t("starboard.disabled_ok", loc))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Starboard(bot))
