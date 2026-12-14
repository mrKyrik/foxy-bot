from __future__ import annotations
import logging
import time

import discord
from discord.ext import commands

from core.i18n import t
from core.i18n_store import resolve_locale

log = logging.getLogger(__name__)

# GAP-G21R thread log rate limit (Discord sends only, mirroring
# Events/messages.py): at most this many embeds per (guild, owner, kind)
# per fixed window; DB logging is not gated.
THREAD_LOG_RATE_LIMIT = 10
THREAD_LOG_RATE_WINDOW = 60.0  # seconds


def _thread_toggle_on(settings) -> bool:
    """True unless thread_state_on is explicitly 0 (missing/NULL = on)."""
    if not settings:
        return True
    return settings.get("thread_state_on", 1) != 0


async def _resolve_loc(db, guild_id=None) -> str:
    """Resolve the guild-chain locale for a system log message."""
    try:
        return await resolve_locale(db, guild_id=guild_id)
    except Exception:
        log.warning("locale resolution failed (guild=%s); falling back to en", guild_id, exc_info=True)
        return "en"

class ServerEvents(commands.Cog):
    """Captures server and moderator events and forwards them to log channels."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        # (guild_id, owner_id, kind) -> [window_start, sent, suppressed]
        self._log_rate: dict = {}

    def _log_rate_gate(self, guild_id, owner_id, kind: str, now=None):
        """Fixed-window Discord-send gate; returns (allowed, suppressed)."""
        moment = time.time() if now is None else now
        key = (guild_id, owner_id, kind)
        entry = self._log_rate.get(key)
        if entry is None or moment - entry[0] >= THREAD_LOG_RATE_WINDOW:
            suppressed = entry[2] if entry else 0
            self._log_rate[key] = [moment, 1, 0]
            return True, suppressed
        if entry[1] < THREAD_LOG_RATE_LIMIT:
            entry[1] += 1
            return True, 0
        entry[2] += 1
        return False, 0

    async def get_log_settings(self, guild: discord.Guild) -> tuple[discord.TextChannel | None, discord.TextChannel | None, dict | None]:
        row = await self.bot.db.fetchone(
            "SELECT mod_channel, sunucu_channel, mod_channel_on, srv_role_on, srv_update_on, srv_emoji_on, srv_perm_on, thread_state_on FROM log_settings WHERE guild_id=?", 
            str(guild.id)
        )
        if not row:
            return None, None, None
            
        mod_channel = None
        sunucu_channel = None
        
        if row["mod_channel"]:
            try:
                mod_channel = guild.get_channel(int(row["mod_channel"])) or await guild.fetch_channel(int(row["mod_channel"]))
            except (ValueError, TypeError, discord.NotFound, discord.Forbidden, discord.HTTPException, discord.InvalidData) as exc:
                log.warning("could not resolve mod_channel (guild=%s, channel=%s): %s", guild.id, row["mod_channel"], exc)
            
        if row["sunucu_channel"]:
            try:
                sunucu_channel = guild.get_channel(int(row["sunucu_channel"])) or await guild.fetch_channel(int(row["sunucu_channel"]))
            except (ValueError, TypeError, discord.NotFound, discord.Forbidden, discord.HTTPException, discord.InvalidData) as exc:
                log.warning("could not resolve sunucu_channel (guild=%s, channel=%s): %s", guild.id, row["sunucu_channel"], exc)

        return mod_channel, sunucu_channel, dict(row) if row else {}

    async def _get_audit_user(self, guild, action, target_id, loc: str = "en"):
        unknown = t("events.common.unknown_actor", loc)
        if not guild.me.guild_permissions.view_audit_log:
            return unknown
        try:
            async for entry in guild.audit_logs(action=action, limit=5):
                if entry.target.id == target_id:
                    return f"{entry.user.mention} (`{entry.user.id}`)"
        except (discord.Forbidden, discord.HTTPException, AttributeError) as exc:
            log.warning("could not read audit log entry (guild=%s, action=%s, target=%s): %s", guild.id, action, target_id, exc)
        return unknown

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel) -> None:
        mod_channel, _, settings = await self.get_log_settings(channel.guild)
        db_row = await self.bot.db.fetchone("SELECT mod_channel_on FROM db_log_settings WHERE guild_id=?", str(channel.guild.id))
        db_on = bool(db_row and db_row[0] == 1)
        discord_on = bool(mod_channel and settings.get("mod_channel_on", 1))
        
        if not db_on and not discord_on: return
        
        loc = await _resolve_loc(self.bot.db, guild_id=channel.guild.id)
        mod_user = await self._get_audit_user(channel.guild, discord.AuditLogAction.channel_create, channel.id, loc)

        if db_on:
            await self.bot.db.log_db_event(channel.guild.id, "mod_channel", "mod_channel_on", None, t("events.server.channel_created_db_text", loc, channel_id=channel.id, actor=mod_user))

        if discord_on:
            embed = discord.Embed(
                title=t("events.server.channel_created_title", loc),
                description=t("events.server.channel_created_body", loc, channel=channel.mention, type=type(channel).__name__, actor=mod_user),
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_footer(text=t("events.server.channel_id_footer", loc, id=channel.id))
            await self._send_log(mod_channel, embed)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel) -> None:
        # Keep the row (soft-delete) so name history is preserved.
        try:
            await self.bot.db.mark_channel_deleted(str(channel.id))
        except Exception as exc:
            log.warning("could not mark channel as soft-deleted (channel=%s): %s", channel.id, exc)
        mod_channel, _, settings = await self.get_log_settings(channel.guild)
        db_row = await self.bot.db.fetchone("SELECT mod_channel_on FROM db_log_settings WHERE guild_id=?", str(channel.guild.id))
        db_on = bool(db_row and db_row[0] == 1)
        discord_on = bool(mod_channel and settings.get("mod_channel_on", 1))
        
        if not db_on and not discord_on: return
        
        loc = await _resolve_loc(self.bot.db, guild_id=channel.guild.id)
        mod_user = await self._get_audit_user(channel.guild, discord.AuditLogAction.channel_delete, channel.id, loc)

        if db_on:
            await self.bot.db.log_db_event(channel.guild.id, "mod_channel", "mod_channel_on", None, t("events.server.channel_deleted_db_text", loc, name=channel.name, actor=mod_user))

        if discord_on:
            embed = discord.Embed(
                title=t("events.server.channel_deleted_title", loc),
                description=t("events.server.channel_deleted_body", loc, name=channel.name, type=type(channel).__name__, actor=mod_user),
                color=discord.Color.red(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_footer(text=t("events.server.channel_id_footer", loc, id=channel.id))
            await self._send_log(mod_channel, embed)

    @commands.Cog.listener()
    async def on_guild_channel_update(self, before: discord.abc.GuildChannel, after: discord.abc.GuildChannel) -> None:
        mod_channel, sunucu_channel, settings = await self.get_log_settings(before.guild)
        loc = await _resolve_loc(self.bot.db, guild_id=before.guild.id)
        
        # Name changed -> mod_channel
        if before.name != after.name:
            mod_user = await self._get_audit_user(before.guild, discord.AuditLogAction.channel_update, after.id, loc)
            await self.bot.db.log_db_event(before.guild.id, "mod_channel", "mod_channel_on", None, t("events.server.channel_name_updated_db_text", loc, channel_id=after.id, old=before.name, new=after.name, actor=mod_user))
            if mod_channel and settings.get("mod_channel_on", 1):
                embed = discord.Embed(
                    title=t("events.server.channel_name_updated_title", loc),
                    description=t("events.server.channel_name_updated_body", loc, channel=after.mention, old=before.name, new=after.name, actor=mod_user),
                    color=discord.Color.gold(),
                    timestamp=discord.utils.utcnow()
                )
                embed.set_footer(text=t("events.server.channel_id_footer", loc, id=after.id))
                await self._send_log(mod_channel, embed)

        # Permissions changed -> sunucu_channel
        if before.overwrites != after.overwrites:
            mod_user = t("events.common.unknown_actor", loc)
            if before.guild.me.guild_permissions.view_audit_log:
                try:
                    async for entry in before.guild.audit_logs(limit=5):
                        if entry.action in [discord.AuditLogAction.overwrite_create, discord.AuditLogAction.overwrite_update, discord.AuditLogAction.overwrite_delete]:
                            if entry.target.id == after.id:
                                mod_user = f"{entry.user.mention} (`{entry.user.id}`)"
                                break
                except (discord.Forbidden, discord.HTTPException, AttributeError) as exc:
                    log.warning("could not read permission audit log (guild=%s, channel=%s): %s", before.guild.id, after.id, exc)
            
            await self.bot.db.log_db_event(before.guild.id, "srv_perm", "srv_perm_on", None, t("events.server.channel_perms_updated_db_text", loc, channel_id=after.id, actor=mod_user))

            if sunucu_channel and settings.get("srv_perm_on", 1):
                embed = discord.Embed(
                    title=t("events.server.channel_perms_updated_title", loc),
                    description=t("events.server.channel_perms_updated_body", loc, channel=after.mention, actor=mod_user),
                    color=discord.Color.dark_theme(),
                    timestamp=discord.utils.utcnow()
                )
                embed.set_footer(text=t("events.server.channel_id_footer", loc, id=after.id))
                await self._send_log(sunucu_channel, embed)

    @commands.Cog.listener()
    async def on_guild_role_create(self, role: discord.Role) -> None:
        _, sunucu_channel, settings = await self.get_log_settings(role.guild)
        loc = await _resolve_loc(self.bot.db, guild_id=role.guild.id)
        mod_user = await self._get_audit_user(role.guild, discord.AuditLogAction.role_create, role.id, loc)
        
        await self.bot.db.update_role_cache(str(role.guild.id), str(role.id), role.name)
        await self.bot.db.log_db_event(role.guild.id, "srv_role", "srv_role_on", None, t("events.server.role_created_db_text", loc, name=role.name, actor=mod_user))
        
        if sunucu_channel and settings.get("srv_role_on", 1):
            embed = discord.Embed(
                title=t("events.server.role_created_title", loc),
                description=t("events.server.role_created_body", loc, role=role.mention, color=role.color, actor=mod_user),
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_footer(text=t("events.server.role_id_footer", loc, id=role.id))
            await self._send_log(sunucu_channel, embed)

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role: discord.Role) -> None:
        _, sunucu_channel, settings = await self.get_log_settings(role.guild)
        loc = await _resolve_loc(self.bot.db, guild_id=role.guild.id)
        mod_user = await self._get_audit_user(role.guild, discord.AuditLogAction.role_delete, role.id, loc)
        
        await self.bot.db.log_db_event(role.guild.id, "srv_role", "srv_role_on", None, t("events.server.role_deleted_db_text", loc, name=role.name, actor=mod_user))

        if sunucu_channel and settings.get("srv_role_on", 1):
            embed = discord.Embed(
                title=t("events.server.role_deleted_title", loc),
                description=t("events.server.role_deleted_body", loc, name=role.name, actor=mod_user),
                color=discord.Color.red(),
                timestamp=discord.utils.utcnow()
            )
            embed.set_footer(text=t("events.server.role_id_footer", loc, id=role.id))
            await self._send_log(sunucu_channel, embed)

    @commands.Cog.listener()
    async def on_guild_update(self, before: discord.Guild, after: discord.Guild) -> None:
        _, sunucu_channel, settings = await self.get_log_settings(before)
        loc = await _resolve_loc(self.bot.db, guild_id=before.id)

        if before.name != after.name:
            mod_user = await self._get_audit_user(before, discord.AuditLogAction.guild_update, before.id, loc)
            await self.bot.db.log_db_event(before.id, "srv_update", "srv_update_on", None, t("events.server.guild_name_updated_db_text", loc, old=before.name, new=after.name, actor=mod_user))
            if sunucu_channel and settings.get("srv_update_on", 1):
                embed = discord.Embed(
                    title=t("events.server.guild_name_updated_title", loc),
                    description=t("events.server.guild_name_updated_body", loc, old=before.name, new=after.name, actor=mod_user),
                    color=discord.Color.gold(),
                    timestamp=discord.utils.utcnow()
                )
                await self._send_log(sunucu_channel, embed)
            
        if before.icon != after.icon:
            mod_user = await self._get_audit_user(before, discord.AuditLogAction.guild_update, before.id, loc)
            await self.bot.db.log_db_event(before.id, "srv_update", "srv_update_on", None, t("events.server.guild_icon_updated_db_text", loc, actor=mod_user))
            if sunucu_channel and settings.get("srv_update_on", 1):
                embed = discord.Embed(
                    title=t("events.server.guild_icon_updated_title", loc),
                    description=t("events.server.guild_icon_updated_body", loc, actor=mod_user),
                    color=discord.Color.gold(),
                    timestamp=discord.utils.utcnow()
                )
                if after.icon: embed.set_thumbnail(url=after.icon.url)
                await self._send_log(sunucu_channel, embed)

    @commands.Cog.listener()
    async def on_guild_emojis_update(self, guild: discord.Guild, before, after) -> None:
        _, sunucu_channel, settings = await self.get_log_settings(guild)
        loc = await _resolve_loc(self.bot.db, guild_id=guild.id)

        added_emojis = [e for e in after if e not in before]
        removed_emojis = [e for e in before if e not in after]

        if added_emojis:
            mod_user = await self._get_audit_user(guild, discord.AuditLogAction.emoji_create, added_emojis[0].id, loc)
            for emoji in added_emojis:
                await self.bot.db.log_db_event(guild.id, "srv_emoji", "srv_emoji_on", None, t("events.server.emoji_added_db_text", loc, name=emoji.name, actor=mod_user))
                if sunucu_channel and settings.get("srv_emoji_on", 1):
                    embed = discord.Embed(
                        title=t("events.server.emoji_added_title", loc),
                        description=t("events.server.emoji_added_body", loc, emoji=emoji, name=emoji.name, actor=mod_user),
                        color=discord.Color.green(),
                        timestamp=discord.utils.utcnow()
                    )
                    if emoji.url: embed.set_thumbnail(url=emoji.url)
                    await self._send_log(sunucu_channel, embed)

        if removed_emojis:
            mod_user = await self._get_audit_user(guild, discord.AuditLogAction.emoji_delete, removed_emojis[0].id, loc)
            for emoji in removed_emojis:
                await self.bot.db.log_db_event(guild.id, "srv_emoji", "srv_emoji_on", None, t("events.server.emoji_deleted_db_text", loc, name=emoji.name, actor=mod_user))
                if sunucu_channel and settings.get("srv_emoji_on", 1):
                    embed = discord.Embed(
                        title=t("events.server.emoji_deleted_title", loc),
                        description=t("events.server.emoji_deleted_body", loc, name=emoji.name, actor=mod_user),
                        color=discord.Color.red(),
                        timestamp=discord.utils.utcnow()
                    )
                    if emoji.url: embed.set_thumbnail(url=emoji.url)
                    await self._send_log(sunucu_channel, embed)

    async def _log_thread_event(self, thread, kind: str, audit_action) -> None:
        """Log one thread lifecycle event to mod_channel + the DB archive.

        ``kind`` is one of create/delete/archived/unarchived. The Discord
        embed is suppressed when the audit actor is the bot itself (for
        example ticket threads the bot opens) -- a documented exception;
        the DB row still follows the thread_state_on db toggle.
        """
        guild = getattr(thread, "guild", None)
        if guild is None:
            return
        mod_channel, _, settings = await self.get_log_settings(guild)
        loc = await _resolve_loc(self.bot.db, guild_id=guild.id)
        thread_name = getattr(thread, "name", None) or str(getattr(thread, "id", "?"))
        thread_mention = getattr(thread, "mention", None) or f"<#{getattr(thread, 'id', '?')}>"
        parent = getattr(thread, "parent", None)
        parent_text = (
            getattr(parent, "mention", None)
            or (f"<#{parent.id}>" if getattr(parent, "id", None) else getattr(parent, "name", None))
            or "-"
        )
        owner_id = getattr(thread, "owner_id", None)
        owner_text = f"<@{owner_id}>" if owner_id else "-"

        stem = {"create": "created", "delete": "deleted", "archived": "archived", "unarchived": "unarchived"}.get(kind, kind)
        await self.bot.db.log_db_event(
            guild.id, f"thread_{kind}", "thread_state_on", str(owner_id) if owner_id else None,
            {
                "username": str(owner_id) if owner_id else None,
                "avatar_url": None,
                "thread_id": str(getattr(thread, "id", "") or ""),
                "thread_name": thread_name,
                "text": t(f"events.server.thread_{stem}_db_text", loc, name=thread_name, parent=parent_text, owner=owner_text),
            },
            channel_id=str(getattr(thread, "id", "") or "") or None,
        )

        if not mod_channel or not _thread_toggle_on(settings):
            return
        bot_actor = False
        if audit_action is not None and getattr(guild, "me", None) is not None \
                and getattr(guild.me.guild_permissions, "view_audit_log", False):
            try:
                async for entry in guild.audit_logs(action=audit_action, limit=5):
                    if getattr(entry.target, "id", None) == getattr(thread, "id", None):
                        actor_id = getattr(entry.user, "id", None)
                        bot_actor = actor_id is not None and actor_id == getattr(getattr(self.bot, "user", None), "id", None)
                        break
            except Exception as exc:
                log.warning("could not read thread audit log (guild=%s, thread=%s): %s", guild.id, getattr(thread, "id", "?"), exc)
        if bot_actor:
            return
        allowed, suppressed = self._log_rate_gate(guild.id, owner_id or 0, f"thread_{kind}")
        if not allowed:
            return
        color = {
            "create": discord.Color.green(),
            "delete": discord.Color.red(),
            "archived": discord.Color.dark_grey(),
            "unarchived": discord.Color.green(),
        }.get(kind, discord.Color.blurple())
        embed = discord.Embed(
            title=t(f"events.server.thread_{stem}_title", loc),
            description=t(f"events.server.thread_{stem}_body", loc, thread=thread_mention, name=thread_name, parent=parent_text, owner=owner_text),
            color=color,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name=t("events.server.thread_field", loc), value=f"{thread_mention} ({getattr(thread, 'id', '?')})", inline=True)
        embed.add_field(name=t("events.server.thread_parent_field", loc), value=str(parent_text)[:1024], inline=True)
        embed.add_field(name=t("events.server.thread_owner_field", loc), value=owner_text, inline=True)
        if suppressed:
            embed.set_footer(text=t("events.members.rate_suppressed_note", loc, count=suppressed))
        await self._send_log(mod_channel, embed)

    @commands.Cog.listener()
    async def on_thread_create(self, thread: discord.Thread) -> None:
        await self._log_thread_event(thread, "create", discord.AuditLogAction.thread_create)

    @commands.Cog.listener()
    async def on_thread_delete(self, thread: discord.Thread) -> None:
        await self._log_thread_event(thread, "delete", discord.AuditLogAction.thread_delete)

    @commands.Cog.listener()
    async def on_thread_update(self, before: discord.Thread, after: discord.Thread) -> None:
        # Archive transitions only; lock-only flips are not logged
        # (they usually accompany archiving). Forum-tag outcomes stay
        # with ApplicationEvents/on_thread_update on basvuru_channel.
        was_archived = bool(getattr(before, "archived", False))
        is_archived = bool(getattr(after, "archived", False))
        if was_archived == is_archived:
            return
        kind = "archived" if is_archived else "unarchived"
        await self._log_thread_event(after, kind, discord.AuditLogAction.thread_update)

    async def _send_log(self, channel: discord.TextChannel, embed: discord.Embed):
        try:
            await channel.send(embed=embed)
        except discord.Forbidden:
            log.warning("could not send message to server log channel: %s", channel.id)
        except discord.HTTPException as exc:
            log.warning("could not send message to server log channel (channel=%s, status=%s): %s", channel.id, exc.status, exc)

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ServerEvents(bot))
