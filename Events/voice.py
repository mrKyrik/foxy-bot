from __future__ import annotations
import logging
import discord
import time
from discord.ext import commands

from core.i18n import t
from core.i18n_store import resolve_locale
from core.voice_roles import (
    fetch_channel_role_ids,
    fetch_guild_enabled,
    grant_decision,
    removal_decision,
)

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
        # Provenance ledger for voice roles (GAP G13):
        # {(guild_id, member_id, channel_id): {role_id, ...}} holding
        # exactly the roles this feature granted, so a leave only
        # removes what we added -- a role the member already held
        # (granted by another system) is never recorded or removed.
        self.voice_role_grants = {}

    # -- voice-linked roles (GAP G13) ------------------------------------

    @staticmethod
    def _member_role_ids(member) -> set:
        """Return the member's current role ids as strings."""
        roles = getattr(member, "roles", None) or ()
        return {str(getattr(r, "id", "")) for r in roles}

    @staticmethod
    def _bot_top_position(guild):
        """Return the bot's top role position in the guild, or None."""
        top = getattr(getattr(guild, "me", None), "top_role", None)
        return getattr(top, "position", None)

    @staticmethod
    def _resolve_role(guild, role_id):
        """Resolve a role id on the guild, tolerating fake objects."""
        getter = getattr(guild, "get_role", None)
        if getter is None:
            return None
        try:
            return getter(int(role_id))
        except (TypeError, ValueError):
            return None

    async def _voice_leave_bot_initiated(self, member, action) -> bool:
        """True when this bot disconnected/moved the member from voice.

        Resolves the audit-log actor for a recent (<=10s) ``action``
        entry (``member_disconnect`` for a leave, ``member_move`` for
        a channel switch) targeting ``member``: bot-initiated only
        when the entry's user is this bot itself, so a mod kick from
        voice executed through the bot never fires timeout-on-leave
        rules (catalog E6). Every failure mode — no audit-log
        permission, fake/missing guild surface, stale or foreign
        entry — falls back to False (the member's own leave) and
        never raises into the voice listener.
        """
        try:
            guild = getattr(member, "guild", None)
            bot_user = getattr(self.bot, "user", None)
            if guild is None or bot_user is None:
                return False
            me = getattr(guild, "me", None)
            perms = getattr(me, "guild_permissions", None)
            if not bool(getattr(perms, "view_audit_log", False)):
                return False
            audit_logs = getattr(guild, "audit_logs", None)
            if audit_logs is None:
                return False
            now = discord.utils.utcnow()
            async for entry in audit_logs(action=action, limit=5):
                target = getattr(entry, "target", None)
                if target is None or getattr(target, "id", None) != member.id:
                    continue
                created = getattr(entry, "created_at", None)
                age = 0.0
                if created is not None:
                    try:
                        age = (now - created).total_seconds()
                    except Exception:
                        age = 0.0
                if age < -5 or age > 10:
                    return False  # newest-first: older entries only stale
                user = getattr(entry, "user", None)
                return user is not None and getattr(user, "id", None) == bot_user.id
            return False
        except Exception:
            log.warning(
                "voice: bot-initiated audit lookup failed guild=%s member=%s",
                getattr(getattr(member, "guild", None), "id", None),
                getattr(member, "id", None),
                exc_info=True,
            )
            return False

    async def _apply_voice_role_grants(self, member, channel, *, adopt_existing=False) -> None:
        """Grant mapped roles for a voice join (best effort, never raises).

        Inert when the DB has no real voice-role accessors (legacy
        fakes) or when the guild toggle is off. Only roles the member
        did not already have are added and recorded; with
        ``adopt_existing`` (restart sync) a mapped role already
        present is recorded too, so the eventual leave still cleans
        it up. Hierarchy/managed/@everyone rejections are logged.
        """
        try:
            db = getattr(self.bot, "db", None)
            if db is None or channel is None:
                return
            guild = member.guild
            role_ids = await fetch_channel_role_ids(db, guild.id, channel.id)
            if role_ids is None:
                return  # legacy/fake DB: stay inert
            if not role_ids:
                return
            enabled = await fetch_guild_enabled(db, guild.id)
            if enabled is not True:
                return  # disabled (None handled above via role_ids)
            key = (str(guild.id), str(member.id), str(channel.id))
            bot_top = self._bot_top_position(guild)
            held = self._member_role_ids(member)
            granted = self.voice_role_grants.setdefault(key, set())
            for role_id in role_ids:
                role = self._resolve_role(guild, role_id)
                decision = grant_decision(
                    role,
                    guild_id=guild.id,
                    member_role_ids=held,
                    bot_top_position=bot_top,
                )
                if decision == "already_has":
                    if adopt_existing:
                        granted.add(str(role_id))
                    continue
                if decision != "grant":
                    log.warning(
                        "voice roles: grant skipped (%s) guild=%s member=%s channel=%s role=%s",
                        decision, guild.id, member.id, channel.id, role_id,
                    )
                    continue
                try:
                    await member.add_roles(role)
                except discord.Forbidden as exc:
                    log.warning(
                        "voice roles: add_roles forbidden (hierarchy) guild=%s member=%s channel=%s role=%s: %s",
                        guild.id, member.id, channel.id, role_id, exc,
                    )
                    continue
                except discord.HTTPException as exc:
                    log.warning(
                        "voice roles: add_roles failed guild=%s member=%s channel=%s role=%s: %s",
                        guild.id, member.id, channel.id, role_id, exc,
                    )
                    continue
                granted.add(str(role_id))
                held.add(str(role_id))
            if not granted:
                self.voice_role_grants.pop(key, None)
        except Exception as exc:
            log.warning(
                "voice roles: grant pass failed guild=%s member=%s channel=%s: %s",
                getattr(getattr(member, "guild", None), "id", None),
                getattr(member, "id", None),
                getattr(channel, "id", None),
                exc,
            )

    async def _apply_voice_role_removals(self, member, channel) -> None:
        """Remove exactly the roles this feature granted (best effort).

        Runs regardless of the guild toggle: roles we granted must
        come off on leave even if the feature was switched off while
        the member was inside. Roles granted by other systems were
        never recorded, so they survive untouched.
        """
        try:
            if channel is None:
                return
            guild = member.guild
            key = (str(guild.id), str(member.id), str(channel.id))
            granted = self.voice_role_grants.pop(key, None)
            if not granted:
                return
            bot_top = self._bot_top_position(guild)
            held = self._member_role_ids(member)
            for role_id in sorted(granted):
                role = self._resolve_role(guild, role_id)
                decision = removal_decision(
                    role,
                    member_role_ids=held,
                    bot_top_position=bot_top,
                )
                if decision == "not_present":
                    continue
                if decision != "remove":
                    log.warning(
                        "voice roles: removal skipped (%s) guild=%s member=%s channel=%s role=%s",
                        decision, guild.id, member.id, channel.id, role_id,
                    )
                    continue
                try:
                    await member.remove_roles(role)
                except discord.Forbidden as exc:
                    log.warning(
                        "voice roles: remove_roles forbidden (hierarchy) guild=%s member=%s channel=%s role=%s: %s",
                        guild.id, member.id, channel.id, role_id, exc,
                    )
                    continue
                except discord.HTTPException as exc:
                    log.warning(
                        "voice roles: remove_roles failed guild=%s member=%s channel=%s role=%s: %s",
                        guild.id, member.id, channel.id, role_id, exc,
                    )
                    continue
                held.discard(str(role_id))
        except Exception as exc:
            log.warning(
                "voice roles: removal pass failed guild=%s member=%s channel=%s: %s",
                getattr(getattr(member, "guild", None), "id", None),
                getattr(member, "id", None),
                getattr(channel, "id", None),
                exc,
            )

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

        # Voice roles (GAP G13): adopt already-present mapped roles
        # for members found in voice after a restart, so their leave
        # still removes them. Independent of the ses-log kill-switch
        # above; inert on legacy/fake DBs.
        for guild in self.bot.guilds:
            for channel in guild.voice_channels:
                for member in channel.members:
                    if member.bot:
                        continue
                    await self._apply_voice_role_grants(
                        member, channel, adopt_existing=True
                    )

    async def get_log_settings(self, guild: discord.Guild) -> tuple[discord.TextChannel | None, dict | None]:
        row = await self.bot.db.fetchone("SELECT ses_channel, ses_join_on, ses_switch_on, ses_stream_on, ses_camera_on FROM log_settings WHERE guild_id=?", str(guild.id))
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
            await self._apply_voice_role_grants(member, after.channel)
            try:
                from Commands.flows import emit_flow_event

                await emit_flow_event(self.bot, "voice_join", member.guild, member, after.channel)
            except Exception:
                log.exception("flows: voice_join emission failed (voice listener unaffected)")
            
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
            duration_minutes = None
            if join_time:
                diff = int(time.time() - join_time)
                mins, secs = divmod(diff, 60)
                duration_minutes = diff // 60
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
            await self._apply_voice_role_removals(member, before.channel)
            try:
                from Commands.flows import emit_flow_event

                # bot_initiated is resolved from the audit log (E6):
                # a bot-caused disconnect never reads as a voluntary
                # leave, so timeout-on-leave rules stay closed.
                # duration_minutes lifts the session length computed
                # above into a numeric payload field (catalog E3).
                await emit_flow_event(self.bot, "voice_leave", member.guild, member, before.channel,
                                      bot_initiated=await self._voice_leave_bot_initiated(
                                          member, discord.AuditLogAction.member_disconnect),
                                      duration_minutes=duration_minutes)
            except Exception:
                log.exception("flows: voice_leave emission failed (voice listener unaffected)")
                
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
            await self._apply_voice_role_removals(member, before.channel)
            try:
                from Commands.flows import emit_flow_event

                # bot_initiated is resolved from the audit log (E6):
                # a bot-caused move never reads as a voluntary leave.
                await emit_flow_event(self.bot, "voice_leave", member.guild, member, before.channel,
                                      bot_initiated=await self._voice_leave_bot_initiated(
                                          member, discord.AuditLogAction.member_move))
            except Exception:
                log.exception("flows: voice_leave emission failed (voice listener unaffected)")
            await self._apply_voice_role_grants(member, after.channel)
            try:
                from Commands.flows import emit_flow_event

                await emit_flow_event(self.bot, "voice_join", member.guild, member, after.channel)
            except Exception:
                log.exception("flows: voice_join emission failed (voice listener unaffected)")
            # FLOW6 v1: the switch's voice_leave closed any stream
            # segment; reopen it when the member is still streaming
            # in the new channel (no self_stream transition fires).
            try:
                from Commands.flows import note_voice_stream_transition

                note_voice_stream_transition(
                    self.bot, member.guild, member, bool(after.self_stream))
            except Exception:
                log.exception("flows: voice-stream transition note failed (voice listener unaffected)")
            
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

            # FLOW6 v1: feed the Flows cog's in-memory stream-time
            # tracker (stream segments also close on voice_leave).
            try:
                from Commands.flows import note_voice_stream_transition

                note_voice_stream_transition(
                    self.bot, member.guild, member, bool(after.self_stream))
            except Exception:
                log.exception("flows: voice-stream transition note failed (voice listener unaffected)")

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
