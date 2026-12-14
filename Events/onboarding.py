"""Events/onboarding.py
-----------------------
New-member welcome (UX-C): DM first, channel embed when DMs are closed.

The existing ``on_member_join`` listeners (role restore, invite
logging) are untouched; this cog runs alongside them as a separate
listener. When the DM cannot be sent (Forbidden/HTTPException), the
welcome lands as a single message in the system/first writable text
channel — log channels are deliberately never chosen. Panel button
responses are always visible only to the new member (ephemeral).

Kill switch: ``ONBOARDING_WELCOME=0`` (on by default).
"""

from __future__ import annotations

import logging
import os

import discord
from discord.ext import commands

from core.i18n import t as _t
from core.onboarding import (
    HelpTourView,
    build_welcome_embed,
    fetch_welcome_settings,
    pick_welcome_channel,
)

log = logging.getLogger(__name__)

WELCOME_ENABLED = os.getenv("ONBOARDING_WELCOME", "1").strip().lower() not in (
    "0",
    "false",
    "no",
    "off",
    "",
)


class OnboardingEvents(commands.Cog):
    """New-member welcome events."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _send_welcome(self, member: discord.Member) -> bool:
        """Go to the configured channel when set; else DM, else the auto channel.

        The guild welcome setting (``welcome_settings``) is read; with no
        setting, or when it cannot be read, the legacy behavior runs
        exactly: fixed text, DM first, channel fallback via auto-selection.
        A configured-but-missing/unwritable channel also falls back to
        the legacy flow (a stale setting never loses the welcome).
        """
        guild = member.guild
        db = getattr(self.bot, "db", None)
        channel_id, custom_message = await fetch_welcome_settings(
            db, guild.id
        )
        # Locale for the ping line + welcome embed: same legacy guard as
        # main._resolve_ctx_locale (no async getter on the DB -> "tr").
        loc = "tr"
        _getter = getattr(db, "get_user_locale", None)
        if _getter is not None and getattr(_getter, "__call__", None) is not None:
            try:
                import inspect as _inspect

                if _inspect.iscoroutinefunction(_getter):
                    from core.i18n_store import resolve_locale as _store_resolve_locale

                    loc = await _store_resolve_locale(
                        db, user_id=member.id, guild_id=guild.id
                    )
            except Exception:
                loc = "tr"
        # GAP G16: load this guild's string overrides into the sync
        # registry so the ping line and welcome embed below can apply
        # them via t(..., guild_id=...). Fail-open: any DB problem
        # leaves the guild on locale defaults.
        try:
            from core.i18n_store import refresh_guild_overrides

            await refresh_guild_overrides(db, guild.id)
        except Exception as exc:
            log.warning("Onboarding: guild override load failed (guild=%s): %s", guild.id, exc)
        ping_text = _t("events.welcome_ping", loc, mention=getattr(member, "mention", "") or member.display_name, guild_id=guild.id)
        embed = build_welcome_embed(
            member.display_name,
            guild.name,
            locale=loc,
            custom_message=custom_message,
            mention=getattr(member, "mention", None),
            guild_id=guild.id,
        )
        # Pass the resolved locale so the buttons match the embed language
        # (CONF-3: previously they always fell back to TR labels).
        view = HelpTourView(member.id, bot=self.bot, locale=loc)

        configured = pick_welcome_channel(guild, channel_id) if channel_id else None
        # The configured channel is used only when genuinely configured; the
        # auto-selection (no channel_id) is the fallback after the DM attempt.
        if configured is not None and channel_id and str(getattr(configured, "id", "")) == str(channel_id):
            try:
                view.message = await configured.send(
                    content=ping_text,
                    embed=embed,
                    view=view,
                )
                return True
            except (discord.Forbidden, discord.HTTPException) as exc:
                log.warning(
                    "Onboarding: could not send to the configured channel (guild=%s member=%s channel=%s): %s — DM/auto fallback",
                    guild.id, member.id, channel_id, exc,
                )
        try:
            # view.message is attached (UX-H): otherwise on_timeout cannot lock the buttons.
            view.message = await member.send(embed=embed, view=view)
            return True
        except (discord.Forbidden, discord.HTTPException) as exc:
            log.info(
                "Onboarding: DM could not be sent (guild=%s member=%s): %s — channel fallback",
                member.guild.id,
                member.id,
                exc,
            )

        channel = pick_welcome_channel(member.guild)
        if channel is None:
            log.warning(
                "Onboarding: no suitable default channel (guild=%s member=%s)",
                member.guild.id,
                member.id,
            )
            return False
        try:
            view.message = await channel.send(
                content=ping_text,
                embed=embed,
                view=view,
            )
            return True
        except (discord.Forbidden, discord.HTTPException) as exc:
            log.warning(
                "Onboarding: channel fallback also failed (guild=%s member=%s channel=%s): %s",
                member.guild.id,
                member.id,
                channel.id,
                exc,
            )
            return False

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        if not WELCOME_ENABLED or getattr(member, "bot", False):
            return
        if member.guild is None:
            return
        # Join gate (GAP-2): a held/kicked member never receives the
        # welcome. The members listener normally acts first and flags
        # the member object; this read-only peek also covers the case
        # where this listener runs before the gate listener, and it
        # fails open (welcome proceeds) on any lookup error.
        if getattr(member, "_kumiho_join_gate_blocked", False):
            return
        try:
            from core.join_gate import fetch_join_gate_settings, peek_member_blocked

            gate_settings = await fetch_join_gate_settings(getattr(self.bot, "db", None), member.guild.id)
            if peek_member_blocked(gate_settings, member):
                return
        except Exception:
            log.warning("Onboarding: join-gate peek failed (guild=%s member=%s); welcome proceeds", member.guild.id, member.id, exc_info=True)
        await self._send_welcome(member)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(OnboardingEvents(bot))
