"""Commands/onboarding.py
------------------------
Entry command for the button help tour: `f.tur` and `/tur`.

FINAL5-G6 adds the `/tur` slash counterpart (one deliberate slot) on
top of the existing HelpTourView panel; the `f.tur` prefix path and
its 1/10s user cooldown stay. Panel responses are ephemeral (visible
only to the caller) either way. For the full command list use
`f.help` / `/help`.
"""

from __future__ import annotations

import logging
import math

import discord
from discord import app_commands
from discord.ext import commands

from core.i18n import t as _t

from core.onboarding import (
    PANEL_URL,
    HelpTourView,
    LanguageGateView,
    build_language_gate_embed,
    build_tour_landing_embed,
    needs_language_gate,
)

log = logging.getLogger(__name__)


class Onboarding(commands.Cog):
    """Button help tour (f.tur / /tur)."""

    category = "Genel Araçlar"
    category_emoji = "🧭"

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _resolve_tour_locale(self, ctx: commands.Context) -> str:
        """Same resolution tur() has always used: user > guild, no
        interaction auto-record (it must not pre-empt the language
        gate), falling back to tr when there is no DB."""
        db = getattr(self.bot, "db", None)
        if db is None:
            return "tr"
        try:
            from core.i18n_store import resolve_locale as _resolve_locale

            return await _resolve_locale(
                db,
                user_id=getattr(ctx.author, "id", None),
                guild_id=getattr(ctx.guild, "id", None) if getattr(ctx, "guild", None) else None,
            )
        except Exception:
            log.exception("tur: locale resolution failed; continuing in tr")
            return "tr"

    @commands.hybrid_command(
        name="tur",
        aliases=["yardim-panel", "rehber", "baslangic"],
        description=app_commands.locale_str("cmd.tur.help"),
    )
    @commands.cooldown(1, 10.0, commands.BucketType.user)
    async def tur(self, ctx: commands.Context) -> None:
        """Button help tour for new members: pick a category, try an example.

**Usage:** `{prefix}tur` • `/tur`

Responses are visible only to you; a wrong button breaks nothing.
For the full list use `{prefix}help` or `/help`."""
        await ctx.defer(ephemeral=True)
        interaction = getattr(ctx, "interaction", None)
        db = getattr(self.bot, "db", None)
        # Resolve WITHOUT interaction: auto-record must not pre-empt the gate.
        loc = await self._resolve_tour_locale(ctx)
        if await needs_language_gate(db, getattr(ctx.author, "id", None)):
            view = LanguageGateView(ctx.author.id, bot=self.bot, resolved_locale=loc)
            embed = build_language_gate_embed()
        else:
            view = HelpTourView(ctx.author.id, bot=self.bot, locale=loc)
            embed = build_tour_landing_embed(loc)
        if interaction is not None:
            view.message = await interaction.followup.send(
                embed=embed, view=view, ephemeral=True
            )
        else:
            view.message = await ctx.send(embed=embed, view=view)

    @commands.hybrid_command(
        name="panel",
        description=app_commands.locale_str("cmd.panel.help"),
    )
    async def panel(self, ctx: commands.Context) -> None:
        """Show the web panel (dashboard) address.

**Usage:** `{prefix}panel` • `/panel`
Link-only info card: the web panel where server settings can be
managed from the browser. This is not the in-Discord `modpanel`."""
        loc = await self._resolve_tour_locale(ctx)
        embed = discord.Embed(
            title=_t("panel.title", loc),
            description=_t("panel.body", loc, url=PANEL_URL),
            color=discord.Color.blurple(),
        )
        view = discord.ui.View()
        view.add_item(
            discord.ui.Button(
                label=_t("panel.button", loc),
                emoji="🌐",
                style=discord.ButtonStyle.link,
                url=PANEL_URL,
            )
        )
        await ctx.send(embed=embed, view=view)

    async def cog_command_error(self, ctx, error) -> None:
        if isinstance(error, commands.CommandOnCooldown):
            loc = await self._resolve_tour_locale(ctx)
            seconds = math.ceil(error.retry_after)
            text = _t("tour.cooldown_body", loc, seconds=seconds)
            # In DM there is no guild panel to point at; only guild
            # contexts get the "panel already open" advice.
            if getattr(ctx, "guild", None) is not None:
                text = f"{text} {_t('tour.cooldown_panel_hint', loc)}"
            await ctx.send(text)
            # Cog-specific guidance already rendered; central handler stands down.
            ctx.error_already_rendered = True
            return
        log.exception("Onboarding tour command error (%s)", ctx.command, exc_info=error)
        # Other errors render centrally (main.on_command_error).


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Onboarding(bot))
