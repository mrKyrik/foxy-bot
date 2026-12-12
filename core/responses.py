from __future__ import annotations
"""
core/responses.py
-----------------
Slash (etkileşim) ve prefix (mesaj) yanıtlarını tek sözleşmede birleştirir.

Kural (docs/slash-migration/PLAN.md §3.6):
  • ``defer()`` uzun süren işlemlerde ilk satırdır.
  • Defer sonrası ``ctx.send`` kullanılmaz; ``respond()`` veya followup kullanılır.
  • ``ephemeral`` yalnızca etkileşim yanıtında anlamlıdır; prefix'te yok sayılır.

Kullanım:
    await defer(ctx, ephemeral=True)
    await respond(ctx, embed=success("İşlem Tamamlandı", "..."))
"""

import discord
from discord.ext import commands


async def respond(
    ctx: commands.Context,
    *,
    embed: discord.Embed | None = None,
    content: str | None = None,
    view: discord.ui.View | None = None,
    ephemeral: bool = False,
):
    """Etkileşimde ilk yanıt/followup, prefix'te normal mesaj gönderir.

    Dönen nesne düzenlenebilir bir mesajdır (``Message`` / ``WebhookMessage`` /
    ``InteractionMessage``); oyun komutları bu nesneyi sonradan düzenler.
    """
    if ctx.interaction is not None:
        interaction = ctx.interaction
        if interaction.response.is_done():
            return await interaction.followup.send(
                embed=embed, content=content, view=view, ephemeral=ephemeral, wait=True
            )
        await interaction.response.send_message(
            embed=embed, content=content, view=view, ephemeral=ephemeral
        )
        return await interaction.original_response()

    return await ctx.send(embed=embed, content=content, view=view)


async def defer(ctx: commands.Context, *, ephemeral: bool = False) -> bool:
    """Slash'te "düşünüyor…" gösterir; prefix'te sessizce geçer.

    Zaten yanıtlanmış/ertelenmiş etkileşimde ikinci kez çağrılmaz
    (``InteractionResponded`` hatasını önler).
    """
    if ctx.interaction is None:
        return False
    if ctx.interaction.response.is_done():
        return False
    await ctx.interaction.response.defer(ephemeral=ephemeral, thinking=True)
    return True
