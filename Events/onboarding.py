"""Events/onboarding.py
-----------------------
Yeni üye karşılaması (UX-C): önce DM, DM kapalıysa kanal embed'i.

Mevcut ``on_member_join`` listener'larına (rol geri yükleme, davet
logu) dokunulmaz; bu cog ayrı bir listener olarak yanlarında çalışır.
DM gönderilemezse (Forbidden/HTTPException) karşılama, botun
yazabildiği sistem/ilk metin kanalına tek mesaj olarak düşer —
log kanalları bilerek seçilmez. Panel butonlarının yanıtları her
durumda yalnızca yeni üyeye görünür (ephemeral).

Kapatma anahtarı: ``ONBOARDING_WELCOME=0`` (varsayılan açık).
"""

from __future__ import annotations

import logging
import os

import discord
from discord.ext import commands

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
    """Yeni üye karşılama olayları."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _send_welcome(self, member: discord.Member) -> bool:
        """Ayarlı kanal varsa oraya; yoksa DM, olmazsa otomatik kanala düş.

        Guild karşılama ayarı (``welcome_settings``) okunur; ayar yoksa ya da
        okunamazsa eski davranış birebir sürer: sabit metin, DM önce, kanal
        fallback'i otomatik seçim. Ayarlı kanal var ama bulunamaz/yazılamazsa
        da eski akışa düşülür (bayat ayar karşılamayı kaybettirmez).
        """
        guild = member.guild
        channel_id, custom_message = await fetch_welcome_settings(
            getattr(self.bot, "db", None), guild.id
        )
        embed = build_welcome_embed(
            member.display_name,
            guild.name,
            custom_message=custom_message,
            mention=getattr(member, "mention", None),
        )
        view = HelpTourView(member.id, bot=self.bot)

        configured = pick_welcome_channel(guild, channel_id) if channel_id else None
        # Ayarlı kanal yalnızca gerçekten ayarlanmışsa kullanılır; otomatik
        # seçim (channel_id yokken) DM deneyinden sonra fallback'tir.
        if configured is not None and channel_id and str(getattr(configured, "id", "")) == str(channel_id):
            try:
                view.message = await configured.send(
                    content=f"Hoş geldin {member.mention}! Sana küçük bir tur hazırladım 🧭",
                    embed=embed,
                    view=view,
                )
                return True
            except (discord.Forbidden, discord.HTTPException) as exc:
                log.warning(
                    "Onboarding ayarlı kanala gonderilemedi (guild=%s uye=%s kanal=%s): %s — DM/otomatik fallback",
                    guild.id, member.id, channel_id, exc,
                )
        try:
            # view.message baglanir (UX-H): yoksa on_timeout butonlari kilitleyemez.
            view.message = await member.send(embed=embed, view=view)
            return True
        except (discord.Forbidden, discord.HTTPException) as exc:
            log.info(
                "Onboarding DM gonderilemedi (guild=%s uye=%s): %s — kanal fallback",
                member.guild.id,
                member.id,
                exc,
            )

        channel = pick_welcome_channel(member.guild)
        if channel is None:
            log.warning(
                "Onboarding: uygun varsayilan kanal yok (guild=%s uye=%s)",
                member.guild.id,
                member.id,
            )
            return False
        try:
            view.message = await channel.send(
                content=f"Hoş geldin {member.mention}! Sana küçük bir tur hazırladım 🧭",
                embed=embed,
                view=view,
            )
            return True
        except (discord.Forbidden, discord.HTTPException) as exc:
            log.warning(
                "Onboarding kanal fallback de basarisiz (guild=%s uye=%s kanal=%s): %s",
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
        await self._send_welcome(member)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(OnboardingEvents(bot))
