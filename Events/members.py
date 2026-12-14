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
from core.join_gate import (
    ACTION_KICK,
    TRACKER as JOIN_SPIKE_TRACKER,
    evaluate_join_gate,
    fetch_join_gate_settings,
    member_facts,
)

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


    async def _join_gate_log_embed(self, member, loc, title_key, reasons_text, action_text=None) -> None:
        """Send one join-gate embed to the mod-log channel when configured."""
        try:
            channel, _settings = await self.get_mod_settings(member.guild)
        except Exception:
            log.warning("join gate: mod-log channel lookup failed guild_id=%s", member.guild.id, exc_info=True)
            return
        if channel is None:
            return
        embed = discord.Embed(
            title=t(title_key, loc),
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name=t("events.members.role_member_field", loc), value=f"{member.mention} ({member.id})", inline=True)
        embed.add_field(name=t("joingate.log_reasons_field", loc), value=reasons_text[:1000], inline=False)
        if action_text:
            embed.add_field(name=t("joingate.log_action_field", loc), value=action_text, inline=True)
        try:
            await channel.send(embed=embed)
        except Exception:
            log.warning(
                "join gate: could not send mod-log embed (guild=%s, channel=%s, member=%s)",
                member.guild.id, channel.id, member.id, exc_info=True,
            )

    async def _apply_join_gate_hold(self, member, settings, reasons_text, loc) -> None:
        """Hold a blocked member: record the hold, quarantine role when set."""
        db = self.bot.db
        try:
            await db.record_join_gate_hold(
                str(member.guild.id), str(member.id),
                getattr(member, "name", None), reasons_text, int(discord.utils.utcnow().timestamp()),
            )
        except Exception:
            log.warning("join gate: hold record failed (guild=%s, member=%s)", member.guild.id, member.id, exc_info=True)
        if not settings.hold_role_id:
            return
        try:
            hold_role = member.guild.get_role(int(settings.hold_role_id))
        except Exception:
            hold_role = None
        if hold_role is None:
            return
        try:
            removable = [
                role for role in (getattr(member, "roles", None) or [])
                if getattr(role, "id", None) not in (member.guild.id, hold_role.id)
            ]
            if removable:
                await member.remove_roles(*removable, reason=t("joingate.hold_reason", loc, reasons=reasons_text))
            await member.add_roles(hold_role, reason=t("joingate.hold_reason", loc, reasons=reasons_text))
        except Exception:
            log.warning("join gate: hold-role apply failed (guild=%s, member=%s)", member.guild.id, member.id, exc_info=True)

    async def _apply_join_gate(self, member: discord.Member) -> bool:
        """Run the join gate for one new member. True means the join is blocked.

        Fail-open contract: bots, a disabled/unconfigured gate, and any
        unexpected error all allow the join and preserve the legacy
        saved-roles/welcome flow exactly. A blocked join applies the
        guild-configured action (hold by default, or kick), records a
        mod-log entry for every rejection, and suppresses role restore
        (the caller returns early).
        """
        try:
            if getattr(member, "bot", False) or getattr(member, "guild", None) is None:
                return False
            settings = await fetch_join_gate_settings(getattr(self.bot, "db", None), member.guild.id)
            if settings is None or not settings.enabled:
                return False

            import time as _time

            now = _time.time()
            recent = JOIN_SPIKE_TRACKER.record(member.guild.id, now, settings.spike_window_seconds)
            age_days, has_default_avatar, name_texts = member_facts(member)
            decision = evaluate_join_gate(
                settings,
                account_age_days=age_days,
                has_default_avatar=has_default_avatar,
                name_texts=name_texts,
                recent_joins=recent,
                now=now,
            )
            if not decision.blocked:
                return False

            loc = await _resolve_loc(self.bot.db, user_id=member.id, guild_id=member.guild.id)
            reasons_text = ", ".join(
                t(f"joingate.reason_{reason}", loc, days=settings.min_account_age_days)
                for reason in decision.reasons
            )
            bot_user_id = str(getattr(getattr(self.bot, "user", None), "id", "") or "0")

            if decision.spike_triggered:
                paused_until = now + max(0, int(settings.spike_pause_seconds))
                try:
                    await self.bot.db.set_join_gate_paused_until(str(member.guild.id), paused_until)
                except Exception:
                    log.warning("join gate: spike pause persist failed (guild=%s)", member.guild.id, exc_info=True)
                try:
                    await self.bot.db.log_admin_event(
                        str(member.guild.id), bot_user_id, "JOIN_GATE_SPIKE", str(member.id),
                        t("joingate.spike_admin_reason", loc, seconds=int(settings.spike_pause_seconds)),
                    )
                except Exception:
                    log.warning("join gate: spike admin log failed (guild=%s, member=%s)", member.guild.id, member.id, exc_info=True)
                await self._join_gate_log_embed(
                    member, loc, "joingate.spike_log_title",
                    t("joingate.spike_log_body", loc, seconds=int(settings.spike_pause_seconds)),
                )

            action = settings.action
            kicked = False
            if action == ACTION_KICK:
                try:
                    await member.kick(reason=t("joingate.kick_reason", loc, reasons=reasons_text))
                    kicked = True
                except Exception:
                    # A failed kick must not admit the member silently:
                    # fall back to hold + log so moderators still see it.
                    log.warning("join gate: kick failed, falling back to hold (guild=%s, member=%s)", member.guild.id, member.id, exc_info=True)
                    action = "hold"
            if not kicked:
                await self._apply_join_gate_hold(member, settings, reasons_text, loc)

            admin_action = "JOIN_GATE_KICK" if kicked else "JOIN_GATE_HOLD"
            try:
                await self.bot.db.log_admin_event(
                    str(member.guild.id), bot_user_id, admin_action, str(member.id), reasons_text,
                )
            except Exception:
                log.warning("join gate: admin log failed (guild=%s, member=%s)", member.guild.id, member.id, exc_info=True)
            await self._join_gate_log_embed(
                member, loc,
                "joingate.kick_log_title" if kicked else "joingate.hold_log_title",
                reasons_text,
                action_text=t("joingate.action_kick" if kicked else "joingate.action_hold", loc),
            )
            try:
                member._kumiho_join_gate_blocked = True
            except Exception:
                pass
            log.info(
                "join gate: %s guild_id=%s member_id=%s reasons=%s",
                admin_action, member.guild.id, member.id, ",".join(decision.reasons),
            )
            return True
        except Exception:
            log.warning(
                "join gate: unexpected failure, allowing join (guild=%s, member=%s)",
                getattr(getattr(member, "guild", None), "id", "?"), getattr(member, "id", "?"),
                exc_info=True,
            )
            return False

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        # Join gate first (GAP-2): a blocked join is held/kicked + logged
        # here and never reaches saved-role restore or the welcome flow.
        if await self._apply_join_gate(member):
            return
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
