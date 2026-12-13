from __future__ import annotations
"""
Events/members.py
-----------------
Handles member leave/join events and keeps role logs (rol_channel).
"""

import logging

import discord
from discord.ext import commands

from core.i18n import t
from core.i18n_store import resolve_locale

log = logging.getLogger(__name__)


async def _resolve_loc(db, user_id=None, guild_id=None) -> str:
    """Resolve the target-user locale for a system log message."""
    try:
        return await resolve_locale(db, user_id=user_id, guild_id=guild_id)
    except Exception:
        log.warning("locale resolution failed (user=%s, guild=%s); falling back to en", user_id, guild_id, exc_info=True)
        return "en"


class Members(commands.Cog):
    """Member leave/join events and role management."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def get_log_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        row = await self.bot.db.fetchone(
            "SELECT rol_channel FROM log_settings WHERE guild_id=?", str(guild.id)
        )
        if not row or not row["rol_channel"]: return None
        try:
            return guild.get_channel(int(row["rol_channel"])) or await guild.fetch_channel(int(row["rol_channel"]))
        except (ValueError, discord.NotFound, discord.Forbidden):
            return None

    async def get_mod_settings(self, guild: discord.Guild) -> tuple[discord.TextChannel | None, dict | None]:
        row = await self.bot.db.fetchone(
            "SELECT mod_channel, mod_role_on FROM log_settings WHERE guild_id=?", str(guild.id)
        )
        if not row or not row["mod_channel"]: return None, None
        try:
            channel = guild.get_channel(int(row["mod_channel"])) or await guild.fetch_channel(int(row["mod_channel"]))
            return channel, dict(row)
        except (ValueError, discord.NotFound, discord.Forbidden):
            return None, None

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        # Check the audit log (manual kick detection)
        if member.guild.me.guild_permissions.view_audit_log:
            try:
                async for entry in member.guild.audit_logs(action=discord.AuditLogAction.kick, limit=5):
                    if entry.target.id == member.id:
                        # If our bot did not do it (done manually)
                        if entry.user.id != self.bot.user.id:
                            reason = entry.reason
                            if not reason:
                                _loc = await _resolve_loc(self.bot.db, user_id=member.id, guild_id=member.guild.id)
                                reason = t("events.members.manual_action_reason", _loc)
                            await self.bot.db.log_admin_event(
                                str(member.guild.id),
                                str(entry.user.id),
                                "KICK",
                                str(member.id),
                                reason
                            )
                        break
            except Exception:
                log.warning(
                    "Kick audit-log lookup failed guild_id=%s member_id=%s",
                    member.guild.id, member.id, exc_info=True,
                )
                

        roles = [
            role.id
            for role in member.roles
            if role.name != "@everyone" and not role.managed
        ]

        if not roles:
            return

        db = self.bot.db
        guild_id = str(member.guild.id)
        user_id = str(member.id)

        await db.execute("DELETE FROM saved_roles WHERE user_id=? AND guild_id=?", user_id, guild_id)
        
        insert_data = [(user_id, guild_id, str(r)) for r in roles]
        await db.executemany(
            "INSERT INTO saved_roles (user_id, guild_id, role_id) VALUES (?, ?, ?)",
            insert_data
        )
        
        log_channel = await self.get_log_channel(member.guild)
        if log_channel:
            role_mentions = ", ".join([f"<@&{r_id}>" for r_id in roles])
            loc = await _resolve_loc(self.bot.db, user_id=member.id, guild_id=member.guild.id)
            embed = discord.Embed(
                title=t("events.members.roles_saved_title", loc),
                color=discord.Color.dark_grey(),
                timestamp=discord.utils.utcnow()
            )
            embed.description = t("events.members.roles_saved_body", loc, user=member.mention, user_id=member.id)
            embed.add_field(name=t("events.members.roles_saved_field", loc), value=role_mentions[:1024], inline=False)
            embed.add_field(name=t("events.members.roles_saved_count_field", loc), value=str(len(roles)), inline=True)
            try:
                await log_channel.send(embed=embed)
            except discord.Forbidden as exc:
                log.warning(
                    "could not send departed-member role log (guild=%s, channel=%s, member=%s): %s",
                    member.guild.id, log_channel.id, member.id, exc, exc_info=True,
                )

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        db = self.bot.db
        guild_id = str(member.guild.id)
        user_id = str(member.id)

        rows = await db.fetchall(
            "SELECT role_id FROM saved_roles WHERE user_id=? AND guild_id=?",
            user_id, guild_id,
        )

        if not rows:
            return

        role_ids = []
        for row in rows:
            if str(row["role_id"]).isdigit():
                role_ids.append(int(row["role_id"]))

        loc = await _resolve_loc(self.bot.db, user_id=member.id, guild_id=member.guild.id)
        restored_mentions = []
        for role_id in role_ids:
            role = member.guild.get_role(role_id)
            if role:
                try:
                    await member.add_roles(role, reason=t("events.members.restore_reason", loc))
                    restored_mentions.append(role.mention)
                except discord.HTTPException:
                    log.warning(
                        "Saved role restore failed guild_id=%s member_id=%s role_id=%s; saved_roles row will still be deleted",
                        member.guild.id, member.id, role_id, exc_info=True,
                    )

        await db.execute("DELETE FROM saved_roles WHERE user_id=? AND guild_id=?", user_id, guild_id)

        log_channel = await self.get_log_channel(member.guild)
        if log_channel and restored_mentions:
            mentions_str = ", ".join(restored_mentions)
            embed = discord.Embed(
                title=t("events.members.roles_restored_title", loc),
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            embed.description = t("events.members.roles_restored_body", loc, user=member.mention, user_id=member.id, roles=mentions_str[:1000])
            try:
                await log_channel.send(embed=embed)
            except discord.Forbidden as exc:
                log.warning(
                    "could not send restored-roles log (guild=%s, channel=%s, member=%s): %s",
                    member.guild.id, log_channel.id, member.id, exc, exc_info=True,
                )

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member) -> None:
        if len(before.roles) == len(after.roles):
            return

        log_channel, settings = await self.get_mod_settings(before.guild)
        discord_on = bool(settings and settings.get("mod_role_on") == 1 and log_channel)

        added_roles = [r for r in after.roles if r not in before.roles]
        removed_roles = [r for r in before.roles if r not in after.roles]

        if not added_roles and not removed_roles:
            return

        # Check the audit log
        loc = await _resolve_loc(self.bot.db, user_id=after.id, guild_id=before.guild.id)
        mod_user_str = t("events.members.unknown_or_self_actor", loc)
        mod_user_obj = None
        if before.guild.me.guild_permissions.view_audit_log:
            try:
                async for entry in before.guild.audit_logs(action=discord.AuditLogAction.member_role_update, limit=5):
                    if entry.target.id == after.id:
                        mod_user_obj = entry.user
                        mod_user_str = f"{entry.user.mention} (`{entry.user.id}`)"
                        break
            except Exception:
                log.warning(
                    "Role-update audit-log lookup failed guild_id=%s member_id=%s",
                    before.guild.id, after.id, exc_info=True,
                )

        for role in added_roles:
            # DB log (log_db_event handles the switch check)
            await self.bot.db.log_db_event(
                guild_id=before.guild.id,
                event_type="role_add",
                setting_key="role_add_on",
                user_id=str(after.id),
                details={
                    "username": after.name,
                    "avatar_url": after.display_avatar.url if after.display_avatar else None,
                    "role_id": str(role.id),
                    "role_name": role.name,
                    "text": t("events.members.role_added_db_text", loc, role=role.name)
                },
            )
            
            # Also record to the mod log (ADMIN-EVENTS) when a non-bot actor did it
            if mod_user_obj and mod_user_obj.id != self.bot.user.id:
                await self.bot.db.log_admin_event(
                    str(before.guild.id),
                    str(mod_user_obj.id),
                    "ROLE_ADD",
                    str(after.id),
                    t("events.members.role_added_admin_text", loc, role=role.name)
                )
            
            # Update the live role table
            if hasattr(self.bot, "db"):
                await self.bot.db.add_user_role(str(before.guild.id), str(after.id), str(role.id), role.name)

            # Discord embed log
            if discord_on:
                embed = discord.Embed(
                    title=t("events.members.role_added_title", loc),
                    color=discord.Color.blue(),
                    timestamp=discord.utils.utcnow()
                )
                embed.add_field(name=t("events.members.role_member_field", loc), value=f"{after.mention} ({after.id})", inline=True)
                embed.add_field(name=t("events.members.role_actor_field", loc), value=mod_user_str, inline=True)
                embed.add_field(name=t("events.members.role_added_field", loc), value=role.mention, inline=False)
                try: await log_channel.send(embed=embed)
                except discord.Forbidden as exc:
                    log.warning(
                        "could not send role-added log (guild=%s, channel=%s, member=%s, role=%s): %s",
                        before.guild.id, log_channel.id, after.id, role.id, exc, exc_info=True,
                    )

        for role in removed_roles:
            # DB log
            await self.bot.db.log_db_event(
                guild_id=before.guild.id,
                event_type="role_remove",
                setting_key="role_remove_on",
                user_id=str(after.id),
                details={
                    "username": after.name,
                    "avatar_url": after.display_avatar.url if after.display_avatar else None,
                    "role_id": str(role.id),
                    "role_name": role.name,
                    "text": t("events.members.role_removed_db_text", loc, role=role.name)
                },
            )
            
            # Also record to the mod log (ADMIN-EVENTS) when a non-bot actor did it
            if mod_user_obj and mod_user_obj.id != self.bot.user.id:
                await self.bot.db.log_admin_event(
                    str(before.guild.id),
                    str(mod_user_obj.id),
                    "ROLE_REMOVE",
                    str(after.id),
                    t("events.members.role_removed_admin_text", loc, role=role.name)
                )
            
            # Update the live role table
            if hasattr(self.bot, "db"):
                await self.bot.db.remove_user_role(str(before.guild.id), str(after.id), str(role.id))

            # Discord embed log
            if discord_on:
                embed = discord.Embed(
                    title=t("events.members.role_removed_title", loc),
                    color=discord.Color.red(),
                    timestamp=discord.utils.utcnow()
                )
                embed.add_field(name=t("events.members.role_member_field", loc), value=f"{after.mention} ({after.id})", inline=True)
                embed.add_field(name=t("events.members.role_actor_field", loc), value=mod_user_str, inline=True)
                embed.add_field(name=t("events.members.role_removed_field", loc), value=role.mention, inline=False)
                try: await log_channel.send(embed=embed)
                except discord.Forbidden as exc:
                    log.warning(
                        "could not send role-removed log (guild=%s, channel=%s, member=%s, role=%s): %s",
                        before.guild.id, log_channel.id, after.id, role.id, exc, exc_info=True,
                    )

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.abc.User) -> None:
        if guild.me.guild_permissions.view_audit_log:
            try:
                async for entry in guild.audit_logs(action=discord.AuditLogAction.ban, limit=5):
                    if entry.target.id == user.id:
                        if entry.user.id != self.bot.user.id:
                            reason = entry.reason
                            if not reason:
                                _loc = await _resolve_loc(self.bot.db, user_id=user.id, guild_id=guild.id)
                                reason = t("events.members.manual_action_reason", _loc)
                            await self.bot.db.log_admin_event(
                                str(guild.id),
                                str(entry.user.id),
                                "BAN",
                                str(user.id),
                                reason
                            )
                        break
            except Exception:
                log.warning(
                    "Ban audit-log lookup failed guild_id=%s member_id=%s",
                    guild.id, user.id, exc_info=True,
                )

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.abc.User) -> None:
        if guild.me.guild_permissions.view_audit_log:
            try:
                async for entry in guild.audit_logs(action=discord.AuditLogAction.unban, limit=5):
                    if entry.target.id == user.id:
                        if entry.user.id != self.bot.user.id:
                            reason = entry.reason
                            if not reason:
                                _loc = await _resolve_loc(self.bot.db, user_id=user.id, guild_id=guild.id)
                                reason = t("events.members.manual_action_reason", _loc)
                            await self.bot.db.log_admin_event(
                                str(guild.id),
                                str(entry.user.id),
                                "UNBAN",
                                str(user.id),
                                reason
                            )
                        break
            except Exception:
                log.warning(
                    "Unban audit-log lookup failed guild_id=%s member_id=%s",
                    guild.id, user.id, exc_info=True,
                )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Members(bot))
