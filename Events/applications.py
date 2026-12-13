from __future__ import annotations
import logging
import discord
from discord.ext import commands

from core.i18n import t
from core.i18n_store import resolve_locale

log = logging.getLogger(__name__)

async def _resolve_loc(bot, user_id=None, guild_id=None) -> str:
    """Resolve locale (user > guild > en); legacy "tr" for a fake/missing db.

    Mirrors main._resolve_ctx_locale: a db without coroutine locale getters
    (e.g. MagicMock fakes) does not behave like a real DB, so the legacy
    Turkish behaviour is preserved instead of silently falling back to en.
    """
    db = getattr(bot, "db", None)
    if db is None:
        return "tr"
    import inspect

    usable = any(
        inspect.iscoroutinefunction(getattr(db, name, None))
        for name in ("get_user_locale", "get_guild_locale")
    )
    if not usable:
        return "tr"
    try:
        return await resolve_locale(db, user_id=user_id, guild_id=guild_id)
    except Exception as exc:  # resolve_locale is documented not to raise
        log.warning("applications: locale resolution failed (guild=%s): %s", guild_id, exc)
        return "tr"


class ApplicationEvents(commands.Cog):
    """Captures application outcomes (tag changes) in forum channels and posts them to the application log channel."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def get_log_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        row = await self.bot.db.fetchone("SELECT basvuru_channel FROM log_settings WHERE guild_id=?", str(guild.id))
        if not row or not row["basvuru_channel"]: return None
        try: return guild.get_channel(int(row["basvuru_channel"])) or await guild.fetch_channel(int(row["basvuru_channel"]))
        except (ValueError, TypeError, discord.NotFound, discord.Forbidden, discord.HTTPException, discord.InvalidData) as exc:
            log.warning("could not resolve basvuru_channel (guild=%s, channel=%s): %s", guild.id, row["basvuru_channel"], exc)
            return None

    @commands.Cog.listener()
    async def on_thread_update(self, before: discord.Thread, after: discord.Thread):
        # Only consider threads inside a forum channel
        if not isinstance(after.parent, discord.ForumChannel):
            return

        # Tag change check
        before_tags = set(before.applied_tags)
        after_tags = set(after.applied_tags)
        added_tags = after_tags - before_tags

        if not added_tags:
            return

        log_channel = await self.get_log_channel(after.guild)
        discord_on = bool(log_channel)
        loc = await _resolve_loc(self.bot, user_id=after.owner_id, guild_id=after.guild.id)

        for tag in added_tags:
            tag_name = tag.name.lower()
            if "kabul" in tag_name or "onay" in tag_name or "accept" in tag_name or "approved" in tag_name:
                if hasattr(self.bot, "db"):
                    await self.bot.db.log_db_event(
                        guild_id=after.guild.id, 
                        event_type="app_accept", 
                        setting_key="app_accept_on", 
                        user_id=str(after.owner_id), 
                        details={
                            "username": str(after.owner_id),  # Only the ID is available; the UI can resolve the name.
                            "avatar_url": None,
                            "text": t("events.applications.accepted_text", loc, title=after.name, forum=after.parent.name)
                        }
                    )
                
                if discord_on:
                    embed = discord.Embed(
                        title=t("events.applications.accepted_title", loc),
                        description=t("events.applications.body", loc, title=after.name, link=after.mention, forum=after.parent.mention, owner=f"<@{after.owner_id}>"),
                        color=discord.Color.green(),
                        timestamp=discord.utils.utcnow()
                    )
                    try: await log_channel.send(embed=embed)
                    except discord.Forbidden as exc:
                        log.warning("could not send app_accept log (guild=%s, channel=%s, thread=%s): %s", after.guild.id, log_channel.id, after.id, exc)
            
            elif "red" in tag_name or "iptal" in tag_name or "reject" in tag_name or "denied" in tag_name or "cancel" in tag_name:
                if hasattr(self.bot, "db"):
                    await self.bot.db.log_db_event(
                        guild_id=after.guild.id, 
                        event_type="app_reject", 
                        setting_key="app_reject_on", 
                        user_id=str(after.owner_id), 
                        details={
                            "username": str(after.owner_id),
                            "avatar_url": None,
                            "text": t("events.applications.rejected_text", loc, title=after.name, forum=after.parent.name)
                        }
                    )

                if discord_on:
                    embed = discord.Embed(
                        title=t("events.applications.rejected_title", loc),
                        description=t("events.applications.body", loc, title=after.name, link=after.mention, forum=after.parent.mention, owner=f"<@{after.owner_id}>"),
                        color=discord.Color.red(),
                        timestamp=discord.utils.utcnow()
                    )
                    try: await log_channel.send(embed=embed)
                    except discord.Forbidden as exc:
                        log.warning("could not send app_reject log (guild=%s, channel=%s, thread=%s): %s", after.guild.id, log_channel.id, after.id, exc)

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ApplicationEvents(bot))
