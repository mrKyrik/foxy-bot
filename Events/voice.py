from __future__ import annotations
import logging
import discord
import time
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
        log.warning("voice: locale resolution failed (guild=%s): %s", guild_id, exc)
        return "tr"

class VoiceEvents(commands.Cog):
    """Logs voice join/leave/channel-switch events and computes durations."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.sessions = {}  # {member_id: join_timestamp}

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        if getattr(self, "voice_synced", False):
            return
        self.voice_synced = True

        log.info("Scanning and synchronizing voice channels...")
        events = []
        for guild in self.bot.guilds:
            # Kill-switch check
            if hasattr(self.bot, "db"):
                db_row = await self.bot.db.fetchone("SELECT * FROM db_log_settings WHERE guild_id=?", str(guild.id))
                if db_row and dict(db_row).get("ses_join_on") == 0:
                    continue

            loc = await _resolve_loc(self.bot, guild_id=guild.id)
            for channel in guild.voice_channels:
                for member in channel.members:
                    if member.bot: continue
                    self.sessions[member.id] = time.time()
                    
                    if hasattr(self.bot, "db"):
                        await self.bot.db.update_user_cache(str(member.id), member.name, member.display_avatar.url)
                        await self.bot.db.update_channel_cache(str(guild.id), str(channel.id), channel.name)

                    details = {
                        "username": str(member.name),
                        "avatar_url": member.display_avatar.url if member.display_avatar else None,
                        "text": t("events.voice.joined_sync_text", loc, channel=f"<#{channel.id}>")
                    }
                    events.append((
                        guild.id,
                        "ses_join",
                        str(member.id),
                        details,
                        str(channel.id)
                    ))
                    
        if events and hasattr(self.bot.db, "log_db_events_bulk"):
            await self.bot.db.log_db_events_bulk(events)
            log.info("%s members' voice state synchronized.", len(events))

    async def get_log_settings(self, guild: discord.Guild) -> tuple[discord.TextChannel | None, dict | None]:
        row = await self.bot.db.fetchone("SELECT ses_channel, ses_join_on, ses_switch_on, ses_stream_on FROM log_settings WHERE guild_id=?", str(guild.id))
        settings = dict(row) if row else None
        if not settings or not settings.get("ses_channel"): return None, None
        try: 
            channel = guild.get_channel(int(settings["ses_channel"])) or await guild.fetch_channel(int(settings["ses_channel"]))
            return channel, settings
        except (ValueError, TypeError, discord.NotFound, discord.Forbidden, discord.HTTPException, discord.InvalidData) as exc:
            log.warning("could not resolve ses_channel (guild=%s, channel=%s): %s", guild.id, settings["ses_channel"], exc)
            return None, None

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState) -> None:
        if member.bot: return
        
        # Update the user's name and avatar
        await self.bot.db.update_user_cache(str(member.id), member.name, member.display_avatar.url)

        loc = await _resolve_loc(self.bot, user_id=member.id, guild_id=member.guild.id)
        log_channel, settings = await self.get_log_settings(member.guild)
        send_embed = bool(log_channel and settings)

        embed = discord.Embed(timestamp=discord.utils.utcnow())
        embed.set_author(name=str(member), icon_url=member.display_avatar.url)

        # 1. Join
        if before.channel is None and after.channel is not None:
            self.sessions[member.id] = time.time()
            
            # Cache the channel name
            await self.bot.db.update_channel_cache(str(member.guild.id), str(after.channel.id), after.channel.name)
            
            # DB log
            db_details = {
                "username": str(member.name),
                "avatar_url": member.display_avatar.url if member.display_avatar else None,
                "text": t("events.voice.joined_text", loc, channel=f"<#{after.channel.id}>")
            }
            await self.bot.db.log_db_event(member.guild.id, "ses_join", "ses_join_on", str(member.id), db_details, channel_id=str(after.channel.id))
            
            if send_embed and settings["ses_join_on"]:
                embed.title = t("events.voice.joined_title", loc)
                embed.color = discord.Color.green()
                embed.description = t("events.voice.joined_body", loc, user=member.mention, user_id=member.id, channel=after.channel.mention)
                try: await log_channel.send(embed=embed)
                except discord.Forbidden as exc:
                    log.warning("could not send ses_join log (guild=%s, channel=%s, member=%s): %s", member.guild.id, log_channel.id, member.id, exc)

        # 2. Leave
        elif before.channel is not None and after.channel is None:
            join_time = self.sessions.pop(member.id, None)
            duration_str = t("events.voice.duration_unknown", loc)
            if join_time:
                diff = int(time.time() - join_time)
                mins, secs = divmod(diff, 60)
                hours, mins = divmod(mins, 60)
                duration_str = (
                    t("events.voice.duration_hms", loc, hours=hours, mins=mins, secs=secs)
                    if hours > 0
                    else t("events.voice.duration_hm", loc, mins=mins, secs=secs)
                )
                
            # DB log
            db_details = {
                "username": str(member.name),
                "avatar_url": member.display_avatar.url if member.display_avatar else None,
                "duration": duration_str,
                "text": t("events.voice.left_text", loc, channel=f"<#{before.channel.id}>", duration=duration_str)
            }
            await self.bot.db.log_db_event(member.guild.id, "ses_leave", "ses_join_on", str(member.id), db_details, channel_id=str(before.channel.id))
                
            if send_embed and settings["ses_join_on"]:
                embed.title = t("events.voice.left_title", loc)
                embed.color = discord.Color.red()
                embed.description = t("events.voice.left_body", loc, user=member.mention, user_id=member.id, channel=before.channel.mention, duration=duration_str)
                try: await log_channel.send(embed=embed)
                except discord.Forbidden as exc:
                    log.warning("could not send ses_leave log (guild=%s, channel=%s, member=%s): %s", member.guild.id, log_channel.id, member.id, exc)

        # 3. Switch
        elif before.channel and after.channel and before.channel != after.channel:
            # Cache the channel names
            await self.bot.db.update_channel_cache(str(member.guild.id), str(before.channel.id), before.channel.name)
            await self.bot.db.update_channel_cache(str(member.guild.id), str(after.channel.id), after.channel.name)
            
            # Log the switch as a leave from the old channel + a join to the new one
            db_details_leave = {
                "username": str(member.name),
                "avatar_url": member.display_avatar.url if member.display_avatar else None,
                "text": t("events.voice.switch_leave_text", loc, channel=f"<#{before.channel.id}>")
            }
            db_details_join = {
                "username": str(member.name),
                "avatar_url": member.display_avatar.url if member.display_avatar else None,
                "text": t("events.voice.switch_join_text", loc, channel=f"<#{after.channel.id}>")
            }
            await self.bot.db.log_db_event(member.guild.id, "ses_switch_leave", "ses_join_on", str(member.id), db_details_leave, channel_id=str(before.channel.id))
            await self.bot.db.log_db_event(member.guild.id, "ses_switch_join", "ses_join_on", str(member.id), db_details_join, channel_id=str(after.channel.id))
            
            if send_embed and settings["ses_switch_on"]:
                embed.title = t("events.voice.switch_title", loc)
                embed.color = discord.Color.blue()
                embed.description = t("events.voice.switch_body", loc, user=member.mention, user_id=member.id, old_channel=before.channel.mention, new_channel=after.channel.mention)
                try: await log_channel.send(embed=embed)
                except discord.Forbidden as exc:
                    log.warning("could not send ses_switch log (guild=%s, channel=%s, member=%s): %s", member.guild.id, log_channel.id, member.id, exc)

        # 4. Stream / camera
        channel_id = str(after.channel.id) if after.channel else (str(before.channel.id) if before.channel else None)
        if not channel_id: return

        if before.self_stream != after.self_stream:
            # Open/closed event depending on the new state
            event_name = "ses_stream_on" if after.self_stream else "ses_stream_off"

            # DB log
            db_details = {
                "username": str(member.name),
                "avatar_url": member.display_avatar.url if member.display_avatar else None,
                "text": t("events.voice.stream_on_text" if after.self_stream else "events.voice.stream_off_text", loc, channel=f"<#{channel_id}>")
            }
            await self.bot.db.log_db_event(member.guild.id, event_name, "ses_stream_on", str(member.id), db_details, channel_id=channel_id)
            
            if send_embed and settings.get("ses_stream_on"):
                embed.title = t("events.voice.stream_on_title" if after.self_stream else "events.voice.stream_off_title", loc)
                embed.color = discord.Color.purple()
                embed.description = t("events.voice.media_body", loc, user=member.mention, channel=f"<#{channel_id}>")
                try: await log_channel.send(embed=embed)
                except discord.Forbidden as exc:
                    log.warning("could not send ses_stream log (guild=%s, channel=%s, member=%s): %s", member.guild.id, log_channel.id, member.id, exc)

        if before.self_video != after.self_video:
            evt_type = "ses_camera_on" if after.self_video else "ses_camera_off"
            db_details = {
                "username": str(member.name),
                "avatar_url": member.display_avatar.url if member.display_avatar else None,
                "text": t("events.voice.camera_on_text" if after.self_video else "events.voice.camera_off_text", loc, channel=f"<#{channel_id}>")
            }
            await self.bot.db.log_db_event(member.guild.id, evt_type, "ses_camera_on", str(member.id), db_details, channel_id=channel_id)
            
            if send_embed and settings.get("ses_camera_on"):
                embed.title = t("events.voice.camera_on_title" if after.self_video else "events.voice.camera_off_title", loc)
                embed.color = discord.Color.teal()
                embed.description = t("events.voice.media_body", loc, user=member.mention, channel=f"<#{channel_id}>")
                try: await log_channel.send(embed=embed)
                except discord.Forbidden as exc:
                    log.warning("could not send ses_camera log (guild=%s, channel=%s, member=%s): %s", member.guild.id, log_channel.id, member.id, exc)

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VoiceEvents(bot))
