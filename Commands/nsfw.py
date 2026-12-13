from __future__ import annotations
"""
Commands/nsfw.py
----------------
Premium "adult content" module — every route returns a troll response.
"""

import inspect
import logging
import random
import discord
from discord import app_commands
from discord.ext import commands

from core.checks import kumiho_app_check
from core.embed import EmbedBuilder
from core.i18n import t

log = logging.getLogger(__name__)


# Locale keys for the troll quotes (moved out of the module; the texts
# themselves live in locales/en.json + locales/tr.json under nsfw.quote_*).
QUOTE_KEYS = [f"nsfw.quote_{i}" for i in range(1, 9)]


async def _resolve_loc(ctx=None, *, db=None, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the display locale (legacy ``"tr"`` without a real DB)."""
    if db is None and ctx is not None:
        db = getattr(getattr(ctx, "bot", None), "db", None)
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db,
            user_id=user_id if user_id is not None else getattr(getattr(ctx, "author", None), "id", None),
            guild_id=guild_id if guild_id is not None else (getattr(getattr(ctx, "guild", None), "id", None) if ctx is not None and getattr(ctx, "guild", None) else None),
            interaction=interaction,
        )
    except Exception:
        log.exception("nsfw: locale resolution failed; continuing in tr")
        return "tr"


def build_nsfw_embed(
    title: str,
    description: str,
    color: discord.Color,
    user: discord.User | discord.Member | None = None,
    loc: str = "tr",
) -> discord.Embed:
    """Build the standard embed for the NSFW slash commands."""
    base_footer = t("nsfw.footer", loc)
    footer = base_footer if user is None else f"{base_footer} • {user.display_name}"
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
        # UX-B: central formatter (localized embed + ❓ Help); raw error goes to the log only.
        from core.command_errors import build_error_message

        embed, view, kind = build_error_message(ctx, error)
        if kind in ("unexpected", "db_error"):
            log.error(
                "Nsfw command error [%s]: %s",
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
        await ctx.send(t(random.choice(QUOTE_KEYS), await _resolve_loc(ctx)))

    @nsfw_group.command(name="bdsm")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def nsfw_bdsm(self, ctx: commands.Context) -> None:
        """Get an NSFW bdsm image.

**Usage:** `{prefix}nsfw bdsm`"""
        await ctx.send(t(random.choice(QUOTE_KEYS), await _resolve_loc(ctx)))

    @nsfw_group.command(name="hentai")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def nsfw_hentai(self, ctx: commands.Context) -> None:
        """Get a random hentai image.\n\n**Usage:** `{prefix}nsfw hentai`"""
        await ctx.send(t(random.choice(QUOTE_KEYS), await _resolve_loc(ctx)))

    @nsfw_group.command(name="feet")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def nsfw_feet(self, ctx: commands.Context) -> None:
        """Get a random feet image.\n\n**Usage:** `{prefix}nsfw feet`"""
        await ctx.send(t(random.choice(QUOTE_KEYS), await _resolve_loc(ctx)))

    @nsfw_group.command(name="rule34")
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def nsfw_rule34(self, ctx: commands.Context) -> None:
        """Search for rule34 images.\n\n**Usage:** `{prefix}nsfw rule34`"""
        await ctx.send(t(random.choice(QUOTE_KEYS), await _resolve_loc(ctx)))

    # ──────────────────────────────────────────────────────────────────────
    # Slash commands (/nsfw, /nsfw bdsm|hentai|feet|rule34)
    # The prefix group above is kept for backward compatibility.
    # ──────────────────────────────────────────────────────────────────────

    nsfw_slash = app_commands.Group(
        name="nsfw",
        description="18+ içerik komutlarını gruplar; hepsi şaka yanıtı verir",
        nsfw=True,
    )

    async def _slash_troll(self, interaction: discord.Interaction, category: str) -> None:
        """Shared troll response: the caller defers; only the embed is sent here."""
        loc = await _resolve_loc(
            db=getattr(getattr(interaction, "client", None), "db", None),
            user_id=getattr(getattr(interaction, "user", None), "id", None),
            guild_id=getattr(interaction, "guild_id", None),
            interaction=interaction,
        )
        embed = build_nsfw_embed(
            t("nsfw.title", loc),
            f"{t(random.choice(QUOTE_KEYS), loc)}\n\n{t('nsfw.category_requested', loc, category=category)}",
            discord.Color.dark_red(),
            interaction.user,
            loc,
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

    @nsfw_slash.command(name="bdsm", description="BDSM kategorisini ister (şaka yanıtı döner)", nsfw=True)
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_nsfw_bdsm(self, interaction: discord.Interaction) -> None:
        """NSFW bdsm slash command."""
        await interaction.response.defer(ephemeral=True)
        await self._slash_troll(interaction, "bdsm")

    @nsfw_slash.command(name="hentai", description="Hentai kategorisini ister (şaka yanıtı döner)", nsfw=True)
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_nsfw_hentai(self, interaction: discord.Interaction) -> None:
        """NSFW hentai slash command."""
        await interaction.response.defer(ephemeral=True)
        await self._slash_troll(interaction, "hentai")

    @nsfw_slash.command(name="feet", description="Ayak kategorisini ister (şaka yanıtı döner)", nsfw=True)
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_nsfw_feet(self, interaction: discord.Interaction) -> None:
        """NSFW feet slash command."""
        await interaction.response.defer(ephemeral=True)
        await self._slash_troll(interaction, "feet")

    @nsfw_slash.command(name="rule34", description="Rule34 araması yapar (şaka yanıtı döner)", nsfw=True)
    @app_commands.guild_only()
    @kumiho_app_check("public")
    async def slash_nsfw_rule34(self, interaction: discord.Interaction) -> None:
        """NSFW rule34 slash command."""
        await interaction.response.defer(ephemeral=True)
        await self._slash_troll(interaction, "rule34")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Nsfw(bot))
