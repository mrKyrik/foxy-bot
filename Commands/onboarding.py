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

import discord
from discord.ext import commands

from core.onboarding import HelpTourView, build_tour_landing_embed

log = logging.getLogger(__name__)


class Onboarding(commands.Cog):
    """Button help tour (f.tur / /tur)."""

    category = "Genel Araçlar"
    category_emoji = "🧭"

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="tur",
        aliases=["yardim-panel", "rehber", "baslangic"],
        description="Yeni üyeler için butonlu hızlı yardım turunu açar.",
    )
    @commands.cooldown(1, 10.0, commands.BucketType.user)
    async def tur(self, ctx: commands.Context) -> None:
        """Button help tour for new members: pick a category, try an example.

**Usage:** `{prefix}tur` • `/tur`

Responses are visible only to you; a wrong button breaks nothing.
For the full list use `{prefix}help` or `/help`."""
        await ctx.defer(ephemeral=True)
        view = HelpTourView(ctx.author.id, bot=self.bot)
        interaction = getattr(ctx, "interaction", None)
        if interaction is not None:
            view.message = await interaction.followup.send(
                embed=build_tour_landing_embed(), view=view, ephemeral=True
            )
        else:
            view.message = await ctx.send(embed=build_tour_landing_embed(), view=view)

    async def cog_command_error(self, ctx, error) -> None:
        if isinstance(error, commands.CommandOnCooldown):
            await ctx.send(
                f"⏳ Biraz bekle, turu **{error.retry_after:.1f} saniye** "
                "sonra tekrar açabilirsin. Panel zaten açık kaldıysa "
                "butonlarından devam edebilirsin."
            )
            return
        log.exception("Onboarding tour command error (%s)", ctx.command, exc_info=error)
        await ctx.send("❌ Tur açılırken bir hata oldu, birazdan tekrar dene.")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Onboarding(bot))
