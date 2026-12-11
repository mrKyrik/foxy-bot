from __future__ import annotations
"""
Commands/nsfw.py
----------------
Premium "yetişkin içerik" modülü — hepsi troll yanıtları verir.
"""

import logging
import random
import discord
from discord import app_commands
from discord.ext import commands

from core.checks import kumiho_app_check
from core.embed import EmbedBuilder

log = logging.getLogger(__name__)


HORNY_DONKEY_QUOTES = [
    "Go to horny jail immediately, you absolute donkey! 🐴",
    "What the hell are you looking for, you horny ass donkey? 🐴",
    "Seriously? Go touch some grass, you horny donkey! 🐴",
    "Get out of here before I kick your horny donkey ass! 🐴",
    "Stop looking for BDSM and get a job, you horny little donkey! 🐴",
    "My database is pure, unlike your horny donkey mind! 🐴",
    "No way, you horny donkey! I am not showing you that. 🐴",
    "Seek help, you absolute horny donkey! 🐴",
]

NSFW_FOOTER = "Kumiho • 18+"


def build_nsfw_embed(
    title: str,
    description: str,
    color: discord.Color,
    user: discord.User | discord.Member | None = None,
) -> discord.Embed:
    """NSFW slash komutları için standart embed üretir."""
    footer = NSFW_FOOTER if user is None else f"{NSFW_FOOTER} • {user.display_name}"
    return (
        EmbedBuilder(title=title, description=description, color=color)
        .set_footer(footer)
        .set_timestamp()
        .build()
    )


class Nsfw(commands.Cog):
    category = "Eğlence ve Araçlar"
    category_emoji = "🔞"
    """
    Access premium uncensored 18+ adult content and mature feeds.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Eğlence ve Araçlar"
        self.category_emoji = "🔞"
        self.bot = bot


    async def cog_command_error(self, ctx: commands.Context, error: Exception) -> None:
        # UX-B: merkezî formatlayıcı (TR embed + ❓ Yardım); ham hata loga gider.
        from core.command_errors import build_error_message

        embed, view, kind = build_error_message(ctx, error)
        if kind in ("unexpected", "db_error"):
            log.error(
                "Nsfw komut hatası [%s]: %s",
                getattr(ctx, "command", None),
                error,
                exc_info=(type(error), error, error.__traceback__),
            )
        await ctx.send(embed=embed, view=view)

    @commands.group(name="nsfw", invoke_without_command=True)
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def nsfw_group(self, ctx: commands.Context) -> None:
        """NSFW commands group.

**Usage:** `{prefix}nsfw`"""
        await ctx.send(random.choice(HORNY_DONKEY_QUOTES))

    @nsfw_group.command(name="bdsm")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def nsfw_bdsm(self, ctx: commands.Context) -> None:
        """Get an NSFW bdsm image.

**Usage:** `{prefix}nsfw bdsm`"""
        await ctx.send(random.choice(HORNY_DONKEY_QUOTES))

    @nsfw_group.command(name="hentai")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def nsfw_hentai(self, ctx: commands.Context) -> None:
        """Get a random hentai image.\n\n**Usage:** `{prefix}nsfw hentai`"""
        await ctx.send(random.choice(HORNY_DONKEY_QUOTES))

    @nsfw_group.command(name="feet")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def nsfw_feet(self, ctx: commands.Context) -> None:
        """Get a random feet image.\n\n**Usage:** `{prefix}nsfw feet`"""
        await ctx.send(random.choice(HORNY_DONKEY_QUOTES))

    @nsfw_group.command(name="rule34")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def nsfw_rule34(self, ctx: commands.Context) -> None:
        """Search for rule34 images.\n\n**Usage:** `{prefix}nsfw rule34`"""
        await ctx.send(random.choice(HORNY_DONKEY_QUOTES))

    # ──────────────────────────────────────────────────────────────────────
    # Slash komutları (/nsfw, /nsfw bdsm|hentai|feet|rule34)
    # Prefix grubu geriye dönük uyumluluk için yukarıda korunur.
    # ──────────────────────────────────────────────────────────────────────

    nsfw_slash = app_commands.Group(
        name="nsfw",
        description="18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir",
        nsfw=True,
    )

    async def _slash_troll(self, interaction: discord.Interaction, kategori: str) -> None:
        """Ortak şaka yanıtı: defer çağrısı çağıran komutta yapılır; burada yalnız embed gönderilir."""
        embed = build_nsfw_embed(
            "🐴 Horny Jail",
            f"{random.choice(HORNY_DONKEY_QUOTES)}\n\n*İstenen kategori: `{kategori}`*",
            discord.Color.dark_red(),
            interaction.user,
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

    @nsfw_slash.command(name="bdsm", description="BDSM kategorisini ister (şaka yanıtı döner)", nsfw=True)
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_nsfw_bdsm(self, interaction: discord.Interaction) -> None:
        """NSFW bdsm slash komutu."""
        await interaction.response.defer(ephemeral=True)
        await self._slash_troll(interaction, "bdsm")

    @nsfw_slash.command(name="hentai", description="Hentai kategorisini ister (şaka yanıtı döner)", nsfw=True)
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_nsfw_hentai(self, interaction: discord.Interaction) -> None:
        """NSFW hentai slash komutu."""
        await interaction.response.defer(ephemeral=True)
        await self._slash_troll(interaction, "hentai")

    @nsfw_slash.command(name="feet", description="Ayak kategorisini ister (şaka yanıtı döner)", nsfw=True)
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_nsfw_feet(self, interaction: discord.Interaction) -> None:
        """NSFW feet slash komutu."""
        await interaction.response.defer(ephemeral=True)
        await self._slash_troll(interaction, "feet")

    @nsfw_slash.command(name="rule34", description="Rule34 araması yapar (şaka yanıtı döner)", nsfw=True)
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_nsfw_rule34(self, interaction: discord.Interaction) -> None:
        """NSFW rule34 slash komutu."""
        await interaction.response.defer(ephemeral=True)
        await self._slash_troll(interaction, "rule34")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Nsfw(bot))
