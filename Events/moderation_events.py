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
        log.warning("moderation_events: locale resolution failed (guild=%s): %s", guild_id, exc)
        return "tr"


class ModerationEvents(commands.Cog):
    """Captures manual (right-click) moderation actions from the audit log and logs them."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def get_mod_log_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        row = await self.bot.db.fetchone(
            "SELECT mod_channel FROM log_settings WHERE guild_id=?", 
            str(guild.id)
        )
        if not row or not row["mod_channel"]: return None
        try:
            return guild.get_channel(int(row["mod_channel"])) or await guild.fetch_channel(int(row["mod_channel"]))
        except (ValueError, discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
            log.warning(
                "could not resolve mod_channel (guild_id=%s, channel_id=%s): %s (status=%s)",
                guild.id, row["mod_channel"], type(exc).__name__, getattr(exc, "status", "-"),
            )
            return None

    async def _track_anti_nuke(self, entry: discord.AuditLogEntry, kind: str, loc: str) -> None:
        """Feed one dangerous audit action into the panic-lock tracker.

        Skips the guild owner's own actions (the owner is the recovery
        path) and stays inert when the DB accessor is unavailable.
        Tripping the threshold applies the panic lock immediately.
        """
        try:
            from core.anti_nuke import (
                TRACKER,
                apply_panic_lock,
                fetch_anti_nuke_settings,
                should_lock,
            )
            from Commands.antinuke import lock_dm_text, lock_embed

            guild = entry.guild
            actor = entry.user
            if actor is None or guild is None:
                return
            if actor.id == getattr(guild, "owner_id", None):
                return
            settings = await fetch_anti_nuke_settings(getattr(self.bot, "db", None), guild.id)
            if settings is None or not settings.enabled or settings.locked:
                return
            import time as _time

            moment = _time.time()
            count = TRACKER.record(guild.id, actor.id, kind, moment, settings.window_seconds)
            if not should_lock(settings, kind, count):
                return
            action_label = t(f"antinuke.action_{kind}", loc)
            actor_mention = actor.mention

            def _factory():
                return lock_embed(
                    loc, actor_mention=actor_mention, action_label=action_label,
                    count=count, window=settings.window_seconds,
                    mode=settings.mode, settings=settings,
                )

            await apply_panic_lock(
                self.bot.db, guild, settings,
                actor_id=str(actor.id),
                embed_factory=_factory,
                dm_text=lock_dm_text(loc, action_label=action_label, count=count, window=settings.window_seconds),
                now=moment,
            )
        except Exception:
            log.warning("anti-nuke: audit tracking failed (guild=%s)", getattr(getattr(entry, "guild", None), "id", "?"), exc_info=True)

    @commands.Cog.listener()
    async def on_audit_log_entry_create(self, entry: discord.AuditLogEntry) -> None:
        # Only log actions the bot itself did not perform (the bot already logs via its own _log helpers)
        if entry.user and entry.user.id == self.bot.user.id:
            return

        loc = await _resolve_loc(self.bot, user_id=entry.user.id if entry.user else None, guild_id=entry.guild.id)

        # Anti-nuke tracking (GAP-B2): dangerous actions feed the panic
        # lock before the legacy logging below decides what to log.
        _anti_kinds = {
            discord.AuditLogAction.ban: "ban",
            discord.AuditLogAction.kick: "kick",
            discord.AuditLogAction.member_role_update: "role",
            discord.AuditLogAction.channel_delete: "channel_delete",
        }
        _kind = _anti_kinds.get(entry.action)
        if _kind is not None:
            await self._track_anti_nuke(entry, _kind, loc)
        actions = {
            discord.AuditLogAction.kick: t("events.moderation.action_kick", loc),
            discord.AuditLogAction.ban: t("events.moderation.action_ban", loc),
            discord.AuditLogAction.unban: t("events.moderation.action_unban", loc),
            discord.AuditLogAction.member_update: t("events.moderation.action_timeout", loc),
            discord.AuditLogAction.member_role_update: t("events.moderation.action_role", loc)
        }

        if entry.action not in actions:
            return
            
        # Isolate the timeout case inside member_update
        if entry.action == discord.AuditLogAction.member_update:
            if not hasattr(entry.after, 'communication_disabled_until'):
                return

        target = entry.target
        target_str = getattr(target, 'mention', str(target))
        target_id = getattr(target, 'id', None)
        if target_id:
            target_str += f" ({target_id})"
            
        admin_id = entry.user.id if entry.user else 0
        user_str = f"{entry.user.mention} ({admin_id})" if entry.user else t("events.moderation.unknown_user", loc)
        reason = entry.reason or t("events.moderation.no_reason", loc)

        # DB log (recorded as an admin/mod event for the web UI)
        db_action_map = {
            discord.AuditLogAction.kick: "mod_kick",
            discord.AuditLogAction.ban: "mod_ban",
            discord.AuditLogAction.unban: "mod_unban",
            discord.AuditLogAction.member_update: "mod_timeout",
            discord.AuditLogAction.member_role_update: "mod_role"
        }
        
        await self.bot.db.log_admin_event(
            guild_id=entry.guild.id,
            admin_id=admin_id,
            action_type=db_action_map[entry.action],
            target_id=target_id or 0,
            reason=t("events.moderation.manual_reason", loc, action=actions[entry.action], reason=reason)
        )

        log_channel = await self.get_mod_log_channel(entry.guild)
        if log_channel:
            embed = discord.Embed(
                title=t("events.moderation.title", loc),
                color=discord.Color.orange(),
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name=t("events.moderation.field_action", loc), value=actions[entry.action], inline=False)
            embed.add_field(name=t("events.moderation.field_user", loc), value=target_str, inline=True)
            embed.add_field(name=t("events.moderation.field_admin", loc), value=user_str, inline=True)
            embed.add_field(name=t("events.moderation.field_reason", loc), value=reason, inline=False)

            try:
                await log_channel.send(embed=embed)
            except discord.Forbidden as exc:
                log.warning(
                    "could not send mod_channel notification (guild_id=%s, channel_id=%s): %s (status=%s)",
                    entry.guild.id, log_channel.id, type(exc).__name__, getattr(exc, "status", "-"),
                )

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ModerationEvents(bot))
