"""Commands/onboarding.py
------------------------
Butonlu yardım turu giriş komutu: ``f.tur``.

Yeni slash komutu eklenmez (100 global slash limiti, FINAL-3 overflow
mekanizması); panel butonları interaction olduğu için yanıtlar yine
ephemeral (yalnız komutu yazan kişiye görünür) verilir. Ayrıntılı
komut listesi için mevcut ``f.help`` aynen durur; bu komut başlangıç
seviyesindeki üyeye güvenli bir tur sunar.
"""

from __future__ import annotations

import logging

import discord
from discord.ext import commands

from core.onboarding import HelpTourView, build_tour_landing_embed

log = logging.getLogger(__name__)


class Onboarding(commands.Cog):
    """Butonlu yardım turu (f.tur)."""

    category = "Genel Araçlar"
    category_emoji = "🧭"

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(
        name="tur",
        aliases=["yardim-panel", "rehber", "baslangic"],
    )
    @commands.cooldown(1, 10.0, commands.BucketType.user)
    async def tur(self, ctx: commands.Context) -> None:
        """Yeni üyeler için butonlu hızlı tur: kategori seç, örnekle dene.

**Usage:** `{prefix}tur`

Yanıtlar yalnızca sana görünür; yanlış buton hiçbir şeyi bozmaz.
Ayrıntılı liste için `{prefix}help` kullanabilirsin."""
        view = HelpTourView(ctx.author.id, bot=self.bot)
        view.message = await ctx.send(embed=build_tour_landing_embed(), view=view)

    async def cog_command_error(self, ctx, error) -> None:
        if isinstance(error, commands.CommandOnCooldown):
            await ctx.send(
                f"⏳ Biraz bekle, turu **{error.retry_after:.1f} saniye** "
                "sonra tekrar açabilirsin. Panel zaten açık kaldıysa "
                "butonlarından devam edebilirsin."
            )
            return
        log.exception("Onboarding tur komutu hatasi (%s)", ctx.command, exc_info=error)
        await ctx.send("❌ Tur açılırken bir hata oldu, birazdan tekrar dene.")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Onboarding(bot))
