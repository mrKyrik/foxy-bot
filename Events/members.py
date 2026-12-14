from __future__ import annotations
"""
Events/members.py
-----------------
Handles member leave/join events and keeps role logs (rol_channel).
"""

import inspect
import logging
import re
import time

import discord
from discord.ext import commands, tasks

from core.i18n import t
from core.i18n_store import resolve_locale
from core.join_gate import (
    ACTION_KICK,
    TRACKER as JOIN_SPIKE_TRACKER,
    evaluate_join_gate,
    fetch_join_gate_settings,
    member_facts,
    pending_action_due,
    verification_active,
    verify_deadline_epoch,
)

log = logging.getLogger(__name__)

# GAP-G21R member-update log rate limit (Discord sends only, mirroring
# Events/messages.py): at most this many embeds per (guild, member, kind)
# per fixed window; excess events are coalesced into a suppressed-count
# note on the next allowed send. DB logging is not gated.
MEMBER_LOG_RATE_LIMIT = 10
MEMBER_LOG_RATE_WINDOW = 60.0  # seconds
_MEMBER_ROLE_MENTION_CAP = 1024


def _toggle_on(settings, column: str) -> bool:
    """True unless the guild toggle column is explicitly 0.

    A missing settings row/column or a NULL (pre-migration) value counts
    as on, matching the default-on behaviour of the other log toggles.
    """
    if not settings:
        return True
    value = settings.get(column, 1) if hasattr(settings, "get") else 1
    return value != 0


def _member_nick_value(member):
    """Guild nickname for display, falling back to the account name."""
    nick = getattr(member, "nick", None)
    if isinstance(nick, str) and nick.strip():
        return nick
    return getattr(member, "name", None)


def _member_avatar_url(member):
    """Effective avatar URL (guild avatar when set, else global), or None."""
    avatar = getattr(member, "display_avatar", None)
    url = getattr(avatar, "url", None) if avatar is not None else None
    return url if isinstance(url, str) and url else None


def _role_mentions(roles) -> str:
    """Comma-joined role mentions capped to one embed field (1024)."""
    text = ", ".join(
        getattr(role, "mention", None) or f"<@&{getattr(role, 'id', '?')}>"
        for role in roles or []
    )
    if len(text) > _MEMBER_ROLE_MENTION_CAP:
        text = text[: _MEMBER_ROLE_MENTION_CAP - 3].rstrip() + "..."
    return text


async def _resolve_loc(db, user_id=None, guild_id=None) -> str:
    """Resolve the target-user locale for a system log message."""
    try:
        return await resolve_locale(db, user_id=user_id, guild_id=guild_id)
    except Exception:
        log.warning("locale resolution failed (user=%s, guild=%s); falling back to en", user_id, guild_id, exc_info=True)
        return "en"


def _coro(db, name):
    """Return the named DB coroutine accessor, or None for legacy fakes."""
    getter = getattr(db, name, None) if db is not None else None
    return getter if getter is not None and inspect.iscoroutinefunction(getter) else None


def build_verify_view(user_id, loc="en", disabled=False) -> discord.ui.View:
    """One-button persistent view for a member's verification message."""
    view = discord.ui.View(timeout=None)
    view.add_item(discord.ui.Button(
        label=t("joingate.verify_button_label", loc),
        style=discord.ButtonStyle.success,
        emoji="✅",
        custom_id=f"join_verify_{int(user_id)}",
        disabled=disabled,
    ))
    return view


async def handle_verify_click(bot, interaction, expected_user_id) -> None:
    """Complete one member's verification (button pressed in gate channel).

    Only the pending member named in the custom_id may complete.
    Success: verified role granted (when configured), quarantine role
    removed, pending + hold rows deleted, ``JOIN_GATE_VERIFY`` admin
    log written. Role failures are logged but never strand the member
    in pending state.
    """
    guild = getattr(interaction, "guild", None)
    user = getattr(interaction, "user", None)
    loc = await _resolve_loc(getattr(bot, "db", None), user_id=getattr(user, "id", None), guild_id=getattr(guild, "id", None))
    try:
        if guild is None or user is None or str(getattr(user, "id", "")) != str(expected_user_id):
            await interaction.response.send_message(t("joingate.verify_not_yours", loc), ephemeral=True)
            return
        db = getattr(bot, "db", None)
        fetch_pending = _coro(db, "fetch_join_verify_pending")
        if fetch_pending is None:
            await interaction.response.send_message(t("joingate.verify_unavailable", loc), ephemeral=True)
            return
        pending = await fetch_pending(str(guild.id), str(user.id))
        if not pending:
            await interaction.response.send_message(t("joingate.verify_already_done", loc), ephemeral=True)
            return

        settings = await fetch_join_gate_settings(db, guild.id)
        member = user if hasattr(user, "add_roles") else guild.get_member(int(user.id))
        reason = t("joingate.verify_verified_reason", loc)
        if member is not None and settings is not None:
            if settings.verified_role_id:
                try:
                    role = guild.get_role(int(settings.verified_role_id))
                except Exception:
                    role = None
                if role is not None and role not in (getattr(member, "roles", None) or []):
                    try:
                        await member.add_roles(role, reason=reason)
                    except Exception:
                        log.warning("join verify: verified role grant failed (guild=%s, member=%s)", guild.id, member.id, exc_info=True)
            if settings.hold_role_id:
                try:
                    hold_role = guild.get_role(int(settings.hold_role_id))
                except Exception:
                    hold_role = None
                if hold_role is not None and hold_role in (getattr(member, "roles", None) or []):
                    try:
                        await member.remove_roles(hold_role, reason=reason)
                    except Exception:
                        log.warning("join verify: hold role removal failed (guild=%s, member=%s)", guild.id, member.id, exc_info=True)
        for name in ("delete_join_verify_pending", "delete_join_gate_hold"):
            deleter = _coro(db, name)
            if deleter is not None:
                try:
                    await deleter(str(guild.id), str(user.id))
                except Exception:
                    log.warning("join verify: %s failed (guild=%s, member=%s)", name, guild.id, user.id, exc_info=True)
        bot_user_id = str(getattr(getattr(bot, "user", None), "id", "") or "0")
        logger_meth = _coro(db, "log_admin_event")
        if logger_meth is not None:
            try:
                await logger_meth(str(guild.id), bot_user_id, "JOIN_GATE_VERIFY", str(user.id), reason)
            except Exception:
                log.warning("join verify: admin log failed (guild=%s, member=%s)", guild.id, user.id, exc_info=True)
        cog = bot.get_cog("Members") if hasattr(bot, "get_cog") else None
        if cog is not None and member is not None and hasattr(cog, "_join_gate_log_embed"):
            try:
                await cog._join_gate_log_embed(member, loc, "joingate.verify_done_log_title", reason)
            except Exception:
                log.warning("join verify: mod-log embed failed (guild=%s, member=%s)", guild.id, user.id, exc_info=True)
        disabled_view = build_verify_view(user.id, loc=loc, disabled=True)
        try:
            await interaction.response.edit_message(
                embed=discord.Embed(
                    description=t("joingate.verify_done_body", loc, user=user.mention),
                    color=discord.Color.green(),
                ), view=disabled_view,
            )
        except Exception:
            await interaction.response.send_message(t("joingate.verify_done_body", loc, user=user.mention), ephemeral=True)
        log.info("join verify: completed guild_id=%s member_id=%s", guild.id, user.id)
    except Exception:
        log.warning("join verify: click handling failed guild_id=%s user_id=%s", getattr(guild, "id", "?"), getattr(user, "id", "?"), exc_info=True)
        try:
            await interaction.response.send_message(t("joingate.verify_unavailable", loc), ephemeral=True)
        except Exception:
            pass


class JoinVerifyButtonItem(discord.ui.DynamicItem[discord.ui.Button], template=r"join_verify_(?P<user>[0-9]+)"):
    """Persistent verify button; the custom_id names the pending member."""

    def __init__(self, user_id, loc="en"):
        self.user_id = str(user_id)
        self.loc = loc
        super().__init__(discord.ui.Button(
            label=t("joingate.verify_button_label", loc),
            style=discord.ButtonStyle.success,
            emoji="✅",
            custom_id=f"join_verify_{int(user_id)}",
        ))

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Item, match: re.Match[str], /):
        bot = getattr(interaction, "client", None)
        loc = await _resolve_loc(getattr(bot, "db", None), user_id=match["user"], guild_id=getattr(getattr(interaction, "guild", None), "id", None))
        return cls(match["user"], loc=loc)

    async def callback(self, interaction: discord.Interaction):
        await handle_verify_click(getattr(interaction, "client", None), interaction, self.user_id)


class Members(commands.Cog):
    """Member leave/join events and role management."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        # (guild_id, member_id, kind) -> [window_start, sent, suppressed]
        self._log_rate: dict = {}
        # Verification expiry/reminder sweep (real bots only; lightweight
        # test doubles without wait_until_ready never start the loop).
        if callable(getattr(bot, "wait_until_ready", None)):
            try:
                self._verify_sweep_loop.start()
            except Exception:
                log.warning("join verify: sweep loop could not be started", exc_info=True)

    def cog_unload(self) -> None:
        try:
            self._verify_sweep_loop.cancel()
        except Exception:
            pass

    @tasks.loop(seconds=60.0)
    async def _verify_sweep_loop(self) -> None:
        """Periodically expire/remind pending verifications."""
        try:
            await self._sweep_pending_verifications()
        except Exception:
            log.warning("join verify: sweep failed", exc_info=True)

    @_verify_sweep_loop.before_loop
    async def _before_verify_sweep(self) -> None:
        await self.bot.wait_until_ready()

    async def get_log_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        row = await self.bot.db.fetchone(
            "SELECT rol_channel FROM log_settings WHERE guild_id=?", str(guild.id)
        )
        if not row or not row["rol_channel"]: return None
        try:
            return guild.get_channel(int(row["rol_channel"])) or await guild.fetch_channel(int(row["rol_channel"]))
        except (ValueError, discord.NotFound, discord.Forbidden):
            return None

    def _log_rate_gate(self, guild_id, member_id, kind: str, now=None):
        """Fixed-window Discord-send gate; returns (allowed, suppressed).

        ``suppressed`` is the coalesced count of events dropped since the
        last allowed send (non-zero only on the first send after a window
        rollover that had suppressions), for a footer note. Mirrors
        ``Messages._log_rate_gate``.
        """
        moment = time.time() if now is None else now
        key = (guild_id, member_id, kind)
        entry = self._log_rate.get(key)
        if entry is None or moment - entry[0] >= MEMBER_LOG_RATE_WINDOW:
            suppressed = entry[2] if entry else 0
            self._log_rate[key] = [moment, 1, 0]
            return True, suppressed
        if entry[1] < MEMBER_LOG_RATE_LIMIT:
            entry[1] += 1
            return True, 0
        entry[2] += 1
        return False, 0

    async def get_mod_settings(self, guild: discord.Guild) -> tuple[discord.TextChannel | None, dict | None]:
        row = await self.bot.db.fetchone(
            "SELECT mod_channel, mod_role_on, member_nick_on, member_avatar_on FROM log_settings WHERE guild_id=?", str(guild.id)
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

    async def _start_verification(self, member, settings, now: float) -> bool:
        """Park a filter-passing member as pending verification.

        Returns True when the member is pending (the caller suppresses
        role restore + welcome). Fail-open: an unreachable gate channel
        or a DB without the pending accessors lets the join proceed
        exactly as if verification were off.
        """
        db = getattr(self.bot, "db", None)
        recorder = _coro(db, "record_join_verify_pending")
        if recorder is None:
            log.warning("join verify: pending recorder unavailable (guild=%s, member=%s); allowing join", member.guild.id, member.id)
            return False
        try:
            channel_id = int(settings.verify_channel_id)
        except (TypeError, ValueError):
            return False
        channel = member.guild.get_channel(channel_id) if hasattr(member.guild, "get_channel") else None
        if channel is None:
            try:
                channel = await member.guild.fetch_channel(channel_id)
            except Exception:
                log.warning("join verify: gate channel unreachable (guild=%s, member=%s); allowing join", member.guild.id, member.id, exc_info=True)
                return False
        loc = await _resolve_loc(db, user_id=member.id, guild_id=member.guild.id)
        deadline = verify_deadline_epoch(settings, now)
        created = int(now)
        try:
            await recorder(str(member.guild.id), str(member.id), getattr(member, "name", None), str(channel_id), None, created, deadline)
        except Exception:
            log.warning("join verify: pending record failed (guild=%s, member=%s); allowing join", member.guild.id, member.id, exc_info=True)
            return False
        deadline_text = f"<t:{deadline}:R>" if deadline else t("joingate.verify_never_expires", loc)
        embed = discord.Embed(
            title=t("joingate.verify_title", loc),
            description=t("joingate.verify_body", loc, user=member.mention, deadline=deadline_text),
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow(),
        )
        try:
            message = await channel.send(content=member.mention, embed=embed, view=build_verify_view(member.id, loc=loc))
        except Exception:
            log.warning("join verify: gate message send failed (guild=%s, member=%s); allowing join", member.guild.id, member.id, exc_info=True)
            deleter = _coro(db, "delete_join_verify_pending")
            if deleter is not None:
                try:
                    await deleter(str(member.guild.id), str(member.id))
                except Exception:
                    pass
            return False
        try:
            await recorder(str(member.guild.id), str(member.id), getattr(member, "name", None), str(channel_id), str(getattr(message, "id", "") or "") or None, created, deadline)
        except Exception:
            log.warning("join verify: pending message id not stored (guild=%s, member=%s)", member.guild.id, member.id, exc_info=True)
        # Quarantine role while pending (same swap as filter holds, but
        # no hold row: pending verifications are tracked separately).
        if settings.hold_role_id:
            try:
                hold_role = member.guild.get_role(int(settings.hold_role_id))
            except Exception:
                hold_role = None
            if hold_role is not None:
                try:
                    removable = [
                        role for role in (getattr(member, "roles", None) or [])
                        if getattr(role, "id", None) not in (member.guild.id, hold_role.id)
                    ]
                    if removable:
                        await member.remove_roles(*removable, reason=t("joingate.verify_pending_reason", loc))
                    await member.add_roles(hold_role, reason=t("joingate.verify_pending_reason", loc))
                except Exception:
                    log.warning("join verify: hold-role apply failed (guild=%s, member=%s)", member.guild.id, member.id, exc_info=True)
        bot_user_id = str(getattr(getattr(self.bot, "user", None), "id", "") or "0")
        logger_meth = _coro(db, "log_admin_event")
        if logger_meth is not None:
            try:
                await logger_meth(str(member.guild.id), bot_user_id, "JOIN_GATE_VERIFY_START", str(member.id), t("joingate.verify_pending_reason", loc))
            except Exception:
                log.warning("join verify: admin log failed (guild=%s, member=%s)", member.guild.id, member.id, exc_info=True)
        await self._join_gate_log_embed(member, loc, "joingate.verify_log_title", t("joingate.verify_pending_reason", loc))
        try:
            member._kumiho_join_gate_blocked = True
        except Exception:
            pass
        log.info("join verify: pending guild_id=%s member_id=%s deadline=%s", member.guild.id, member.id, deadline)
        return True

    async def _sweep_pending_verifications(self, now: float | None = None) -> None:
        """Expire overdue pendings (kick) and send due one-time reminders."""
        db = getattr(self.bot, "db", None)
        fetcher = _coro(db, "fetch_all_join_verify_pending")
        if fetcher is None:
            return
        moment = time.time() if now is None else float(now)
        try:
            rows = await fetcher() or []
        except Exception:
            log.warning("join verify: pending sweep read failed", exc_info=True)
            return
        settings_cache: dict = {}
        for row in rows:
            try:
                await self._sweep_one_pending(row, moment, settings_cache)
            except Exception:
                log.warning("join verify: sweep row failed row=%s", row, exc_info=True)

    async def _sweep_one_pending(self, row, now: float, settings_cache: dict) -> None:
        """Process one pending row: expire, remind, or leave it alone."""
        guild_id = str(row.get("guild_id"))
        user_id = str(row.get("user_id"))
        if guild_id not in settings_cache:
            settings_cache[guild_id] = await fetch_join_gate_settings(getattr(self.bot, "db", None), guild_id)
        settings = settings_cache[guild_id]
        if settings is None:
            return
        probe = dict(row)
        remind = int(getattr(settings, "verify_remind_seconds", 0) or 0)
        probe["remind_at_epoch"] = (int(row.get("created_at_epoch") or 0) + remind) if remind > 0 else None
        action = pending_action_due(probe, now)
        if action is None:
            return
        db = getattr(self.bot, "db", None)
        guild = self.bot.get_guild(int(guild_id)) if hasattr(self.bot, "get_guild") else None
        member = None
        if guild is not None:
            member = guild.get_member(int(user_id)) if hasattr(guild, "get_member") else None
            if member is None and hasattr(guild, "fetch_member"):
                try:
                    member = await guild.fetch_member(int(user_id))
                except Exception:
                    member = None
        loc = await _resolve_loc(db, user_id=user_id, guild_id=guild_id)
        bot_user_id = str(getattr(getattr(self.bot, "user", None), "id", "") or "0")
        if action == "remind":
            marker = _coro(db, "mark_join_verify_reminded")
            if marker is not None:
                # Mark first: exactly one DM attempt per pending member,
                # even when DMs are closed.
                await marker(guild_id, user_id, int(now))
            if member is not None:
                channel_text = f"<#{settings.verify_channel_id}>" if settings.verify_channel_id else ""
                try:
                    await member.send(embed=discord.Embed(
                        description=t("joingate.verify_reminder_body", loc, channel=channel_text),
                        color=discord.Color.orange(),
                    ))
                except Exception:
                    log.warning("join verify: reminder DM failed (guild=%s, member=%s)", guild_id, user_id, exc_info=True)
            log.info("join verify: reminded guild_id=%s member_id=%s", guild_id, user_id)
            return
        # expire
        for name in ("delete_join_verify_pending", "delete_join_gate_hold"):
            deleter = _coro(db, name)
            if deleter is not None:
                try:
                    await deleter(guild_id, user_id)
                except Exception:
                    log.warning("join verify: %s failed on expiry (guild=%s, member=%s)", name, guild_id, user_id, exc_info=True)
        if member is not None:
            try:
                await member.kick(reason=t("joingate.verify_expire_reason", loc))
            except Exception:
                log.warning("join verify: expiry kick failed (guild=%s, member=%s)", guild_id, user_id, exc_info=True)
        logger_meth = _coro(db, "log_admin_event")
        if logger_meth is not None:
            try:
                await logger_meth(guild_id, bot_user_id, "JOIN_GATE_VERIFY_EXPIRE", user_id, t("joingate.verify_expire_reason", loc))
            except Exception:
                log.warning("join verify: expiry admin log failed (guild=%s, member=%s)", guild_id, user_id, exc_info=True)
        if member is not None:
            await self._join_gate_log_embed(member, loc, "joingate.verify_expire_log_title", t("joingate.verify_expire_reason", loc))
        log.info("join verify: expired guild_id=%s member_id=%s", guild_id, user_id)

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
                # Filter-passing join: when verification is configured
                # the member still becomes pending until they press the
                # gate-channel button (G2 second slice).
                if verification_active(settings):
                    return await self._start_verification(member, settings, now)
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
        try:
            from Commands.flows import emit_flow_event

            await emit_flow_event(self.bot, "member_join", member.guild, member)
        except Exception:
            log.exception("flows: member_join emission failed (member listener unaffected)")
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
        """Log nickname/avatar changes and a coalesced role-change summary.

        Documented exceptions (no Discord embed; DB rows still follow
        their own db_log_settings toggles where applicable):
        - timeout-only updates (no nick/avatar/role diff) stay silent;
        - role changes whose audit actor is the bot itself (join-gate
          swaps, voice roles, saved-role restore) produce no embed;
        - the bot's own nickname/avatar/role changes are not logged.
        """
        before_roles = list(getattr(before, "roles", None) or [])
        after_roles = list(getattr(after, "roles", None) or [])
        added_roles = [r for r in after_roles if r not in before_roles]
        removed_roles = [r for r in before_roles if r not in after_roles]

        nick_before = _member_nick_value(before)
        nick_after = _member_nick_value(after)
        avatar_before = _member_avatar_url(before)
        avatar_after = _member_avatar_url(after)
        nick_changed = nick_before != nick_after
        avatar_changed = avatar_before != avatar_after

        if not (added_roles or removed_roles or nick_changed or avatar_changed):
            return

        log_channel, settings = await self.get_mod_settings(before.guild)
        loc = await _resolve_loc(self.bot.db, user_id=after.id, guild_id=before.guild.id)
        bot_user_id = getattr(getattr(self.bot, "user", None), "id", None)
        is_bot_self = bot_user_id is not None and getattr(after, "id", None) == bot_user_id
        member_mention = getattr(after, "mention", None) or f"<@{after.id}>"

        if nick_changed:
            await self.bot.db.log_db_event(
                guild_id=before.guild.id,
                event_type="member_nick",
                setting_key="member_nick_on",
                user_id=str(after.id),
                details={
                    "username": after.name,
                    "avatar_url": avatar_after,
                    "old_nick": nick_before,
                    "new_nick": nick_after,
                    "text": t("events.members.nick_changed_db_text", loc, old=nick_before or "-", new=nick_after or "-"),
                },
            )
            if not is_bot_self and log_channel and _toggle_on(settings, "member_nick_on"):
                allowed, suppressed = self._log_rate_gate(before.guild.id, after.id, "member_nick")
                if allowed:
                    embed = discord.Embed(
                        title=t("events.members.nick_changed_title", loc),
                        color=discord.Color.gold(),
                        timestamp=discord.utils.utcnow(),
                    )
                    embed.add_field(name=t("events.members.role_member_field", loc), value=f"{member_mention} ({after.id})", inline=True)
                    embed.add_field(name=t("events.members.nick_old_field", loc), value=str(nick_before or "-")[:1024], inline=True)
                    embed.add_field(name=t("events.members.nick_new_field", loc), value=str(nick_after or "-")[:1024], inline=True)
                    if suppressed:
                        embed.set_footer(text=t("events.members.rate_suppressed_note", loc, count=suppressed))
                    try: await log_channel.send(embed=embed)
                    except discord.Forbidden as exc:
                        log.warning(
                            "could not send nickname-change log (guild=%s, channel=%s, member=%s): %s",
                            before.guild.id, log_channel.id, after.id, exc, exc_info=True,
                        )

        if avatar_changed:
            await self.bot.db.log_db_event(
                guild_id=before.guild.id,
                event_type="member_avatar",
                setting_key="member_avatar_on",
                user_id=str(after.id),
                details={
                    "username": after.name,
                    "avatar_url": avatar_after,
                    "old_avatar_url": avatar_before,
                    "new_avatar_url": avatar_after,
                    "text": t("events.members.avatar_changed_db_text", loc),
                },
            )
            # Links only by design: no image/thumbnail is embedded.
            if not is_bot_self and log_channel and _toggle_on(settings, "member_avatar_on"):
                allowed, suppressed = self._log_rate_gate(before.guild.id, after.id, "member_avatar")
                if allowed:
                    def _avatar_link(url):
                        if url:
                            return url[:1024]
                        return t("events.members.avatar_none_text", loc)

                    embed = discord.Embed(
                        title=t("events.members.avatar_changed_title", loc),
                        color=discord.Color.gold(),
                        timestamp=discord.utils.utcnow(),
                    )
                    embed.add_field(name=t("events.members.role_member_field", loc), value=f"{member_mention} ({after.id})", inline=True)
                    embed.add_field(name=t("events.members.avatar_old_field", loc), value=_avatar_link(avatar_before), inline=False)
                    embed.add_field(name=t("events.members.avatar_new_field", loc), value=_avatar_link(avatar_after), inline=False)
                    if suppressed:
                        embed.set_footer(text=t("events.members.rate_suppressed_note", loc, count=suppressed))
                    try: await log_channel.send(embed=embed)
                    except discord.Forbidden as exc:
                        log.warning(
                            "could not send avatar-change log (guild=%s, channel=%s, member=%s): %s",
                            before.guild.id, log_channel.id, after.id, exc, exc_info=True,
                        )

        if not added_roles and not removed_roles:
            return

        discord_on = bool(settings and settings.get("mod_role_on") == 1 and log_channel) and not is_bot_self

        # Check the audit log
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

        # One coalesced Discord summary embed per member update (instead
        # of one embed per role). Suppressed when the audit actor is the
        # bot itself: join-gate/voice-role/saved-role churn is not log
        # noise the staff channel needs (documented exception above).
        bot_actor = bool(
            mod_user_obj is not None
            and bot_user_id is not None
            and getattr(mod_user_obj, "id", None) == bot_user_id
        )
        if discord_on and not bot_actor:
            allowed, suppressed = self._log_rate_gate(before.guild.id, after.id, "member_roles")
            if allowed:
                embed = discord.Embed(
                    title=t("events.members.roles_summary_title", loc),
                    color=discord.Color.blue() if added_roles else discord.Color.red(),
                    timestamp=discord.utils.utcnow()
                )
                embed.add_field(name=t("events.members.role_member_field", loc), value=f"{member_mention} ({after.id})", inline=True)
                embed.add_field(name=t("events.members.role_actor_field", loc), value=mod_user_str, inline=True)
                if added_roles:
                    embed.add_field(name=t("events.members.roles_added_field", loc), value=_role_mentions(added_roles), inline=False)
                if removed_roles:
                    embed.add_field(name=t("events.members.roles_removed_field", loc), value=_role_mentions(removed_roles), inline=False)
                if suppressed:
                    embed.set_footer(text=t("events.members.rate_suppressed_note", loc, count=suppressed))
                try: await log_channel.send(embed=embed)
                except discord.Forbidden as exc:
                    log.warning(
                        "could not send role-change summary log (guild=%s, channel=%s, member=%s): %s",
                        before.guild.id, log_channel.id, after.id, exc, exc_info=True,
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
