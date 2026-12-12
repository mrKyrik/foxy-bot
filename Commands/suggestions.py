from __future__ import annotations
"""
Commands/suggestions.py
------------------------
Sunucu bazlı öneri kartı, oylama ve inceleme sistemi.

Veri depolama: SQLite USER-DB.db (suggestions, suggestion_config)

Komutlar hem slash (`/suggest ...`) hem prefix (`f.suggest ...`) olarak çalışır;
prefix biçimi geriye dönük uyumluluk için korunmuştur.
"""

from core.checks import kumiho_check
from core.embed import (
    bot_thumbnail,
    error_embed,
    standard_embed,
    success_embed,
    usage_embed,
)
import asyncio
import logging

import discord
from discord import app_commands
from discord.ext import commands

log = logging.getLogger(__name__)


def _suggestion_embed(
    suggestion_id: int,
    text: str,
    author: discord.abc.User | None,
    *,
    status_text: str = "🕐 İnceleme Bekliyor",
    reason: str = "",
    color: discord.Color | None = None,
    footer: str = "Kumiho • Öneri Sistemi",
) -> discord.Embed:
    """Öneri kartı embed'i (pano ve durum güncellemeleri için ortak)."""
    fields = [("Durum", status_text, False)]
    if reason:
        fields.append(("Yetkili Notu", reason, False))
    fields.append(("Oylama", "👍 destekliyorum • 👎 desteklemiyorum", False))

    embed = standard_embed(
        title=f"💡 Öneri #{suggestion_id}",
        description=text,
        color=color or discord.Color.yellow(),
        thumbnail_url=author.display_avatar.url if author and author.display_avatar else None,
        footer=footer,
        fields=fields,
    )
    if author is not None:
        embed.set_author(name=author.name, icon_url=author.display_avatar.url if author.display_avatar else None)
    return embed


class Suggestions(commands.Cog):
    category = "Genel Araçlar"
    category_emoji = "💡"
    """
    State-of-the-art server-scoped suggestion cards voting and reviewing system.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Genel Araçlar"
        self.category_emoji = "💡"
        self.bot = bot


    @commands.hybrid_group(
        name="suggest",
        aliases=["oneri"],
        invoke_without_command=True,
        description="Öneri sistemi: panel, kanal ayarı ve öneri inceleme komutları",
    )
    @commands.cooldown(1, 5.0, commands.BucketType.user)
    async def suggest(self, ctx: commands.Context, *, text: str = None) -> None:
        """Sunucuya öneri gönderir (prefix) veya kurulum panelini açar.

**Kullanım:** `{prefix}suggest <öneri metni>` • `/suggest gonder metin:<öneri metni>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)

        if not text:
            if ctx.author.guild_permissions.manage_guild:
                from Commands.administration.setup import SuggestionSetupView
                embed = standard_embed(
                    title="💡 Öneri Sistemi Kurulumu",
                    description=(
                        "Öneri kanalını tek bir tıkla aşağıdan hızlıca ayarlayabilirsiniz.\n\n"
                        "Öneri göndermek için: `/suggest gonder metin:<öneriniz>`"
                    ),
                    color=discord.Color.blurple(),
                    thumbnail_url=thumb,
                    footer="Kumiho • Öneri Sistemi",
                )
                return await ctx.send(embed=embed, view=SuggestionSetupView(self.bot))
            await ctx.defer(ephemeral=True)
            return await ctx.send(
                embed=usage_embed(
                    f"{ctx.prefix}suggest <öneriniz>",
                    description="Öneri göndermek için metni komutla birlikte yazın.",
                    thumbnail_url=thumb,
                )
            )

        await self._submit_suggestion(ctx, text)

    @suggest.command(name="gonder", description="Sunucuya yeni bir öneri gönderir")
    @app_commands.describe(metin="Öneri metni")
    async def suggest_gonder(self, ctx: commands.Context, *, metin: str) -> None:
        """Sunucuya yeni bir öneri gönderir.

**Kullanım:** `/suggest gonder metin:<öneriniz>` • `{prefix}suggest <öneriniz>`"""
        await ctx.defer(ephemeral=True)
        await self._submit_suggestion(ctx, metin)

    async def _submit_suggestion(self, ctx: commands.Context, text: str) -> None:
        """Öneri kaydını oluşturur, panoya gönderir ve kullanıcıyı bilgilendirir (çağıran defer eder).

**Kullanım:** `/suggest gonder metin:<öneri>` • `{prefix}suggest <öneri>`"""
        thumb = bot_thumbnail(ctx.bot)
        g_id = str(ctx.guild.id)

        row = await self.bot.db.fetchone("SELECT channel_id FROM suggestion_config WHERE guild_id=?", g_id)
        if not row or not row["channel_id"]:
            return await ctx.send(
                embed=error_embed(
                    "❌ Öneri Kanalı Ayarlanmamış",
                    "Bu sunucuda öneri kanalı tanımlı değil. Bir yönetici "
                    f"`{ctx.prefix}suggest channel #kanal` komutunu kullanmalı.",
                    thumbnail_url=thumb,
                )
            )

        chan_id = int(row["channel_id"])
        chan = ctx.guild.get_channel(chan_id)
        if not chan:
            return await ctx.send(
                embed=error_embed(
                    "❌ Kanal Bulunamadı",
                    "Ayarlı öneri kanalı sunucuda bulunamadı. Lütfen yeniden ayarlayın.",
                    thumbnail_url=thumb,
                )
            )

        await self.bot.db.execute(
            "INSERT INTO suggestions (guild_id, author_id, text, status, reason) VALUES (?, ?, ?, ?, ?)",
            g_id, str(ctx.author.id), text, "pending", ""
        )

        s_id_row = await self.bot.db.fetchone(
            "SELECT suggestion_id FROM suggestions WHERE guild_id=? AND author_id=? ORDER BY suggestion_id DESC LIMIT 1",
            g_id, str(ctx.author.id)
        )
        s_id = s_id_row["suggestion_id"]

        embed = _suggestion_embed(s_id, text, ctx.author)
        embed.set_footer(text="Kumiho • Öneri Sistemi | 👍 / 👎 ile oylayın")

        try:
            msg = await chan.send(embed=embed)
            await msg.add_reaction("👍")
            await msg.add_reaction("👎")
        except Exception as e:
            log.error("Öneri gönderilemedi: %s", e)
            return await ctx.send(
                embed=error_embed(
                    "❌ Öneri Gönderilemedi",
                    "Öneri kanala yazılamadı. Lütfen daha sonra tekrar deneyin.",
                    thumbnail_url=thumb,
                )
            )

        await self.bot.db.execute("UPDATE suggestions SET message_id=? WHERE suggestion_id=?", str(msg.id), s_id)

        # Prefix yolunda orijinal mesajı temizle (slash'te etkisiz).
        if ctx.interaction is None:
            try:
                await ctx.message.delete()
            except Exception:
                pass

        await ctx.send(
            embed=success_embed(
                "✅ Öneriniz Gönderildi",
                f"Öneri #{s_id} {chan.mention} kanalında yayınlandı. 👍 / 👎 ile oylayabilirsiniz.",
                thumbnail_url=thumb,
                footer="Kumiho • Öneri Sistemi",
                fields=[
                    ("Öneri No", f"#{s_id}", True),
                    ("Kanal", chan.mention, True),
                    ("Durum", "🕐 İnceleme Bekliyor", True),
                ],
            )
        )

    @suggest.command(name="channel", description="Önerilerin gönderileceği kanalı ayarlar")
    @kumiho_check("owner")
    @app_commands.describe(channel="Öneri panosu olarak kullanılacak metin kanalı")
    async def suggest_channel(
        self, ctx: commands.Context, channel: discord.TextChannel = None
    ) -> None:
        """Sunucunun öneri kanalını ayarlar.

**Kullanım:** `{prefix}suggest channel <#kanal>` • `/suggest channel channel:#kanal`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if not channel:
            return await ctx.send(
                embed=usage_embed(
                    f"{ctx.prefix}suggest channel <#kanal>", thumbnail_url=thumb
                )
            )

        await self.bot.db.execute(
            "INSERT OR REPLACE INTO suggestion_config (guild_id, channel_id) VALUES (?, ?)",
            str(ctx.guild.id), str(channel.id)
        )
        await ctx.send(
            embed=success_embed(
                "✅ Öneri Kanalı Ayarlandı",
                f"Öneri panosu artık {channel.mention} kanalı.",
                thumbnail_url=thumb,
                footer="Kumiho • Öneri Sistemi",
                fields=[("Kanal", channel.mention, True), ("Sunucu", ctx.guild.name, True)],
            )
        )

    async def _update_status(
        self,
        ctx: commands.Context,
        suggestion_id: int,
        status: str,
        color: discord.Color,
        status_text: str,
        reason: str,
    ) -> None:
        """Öneri durumunu günceller, panodaki kartı yeniden yazar ve bilgilendirir.

**Kullanım:** `/suggest approve|deny|consider suggestion_id:<id>` • `{prefix}suggest approve <id>`"""
        thumb = bot_thumbnail(ctx.bot)
        g_id = str(ctx.guild.id)

        sg = await self.bot.db.fetchone("SELECT * FROM suggestions WHERE guild_id=? AND suggestion_id=?", g_id, suggestion_id)
        if not sg:
            return await ctx.send(
                embed=error_embed(
                    "❌ Öneri Bulunamadı",
                    f"#{suggestion_id} numaralı öneri veritabanında yok.",
                    thumbnail_url=thumb,
                )
            )

        conf = await self.bot.db.fetchone("SELECT channel_id FROM suggestion_config WHERE guild_id=?", g_id)
        chan_id = conf["channel_id"] if conf else None
        chan = ctx.guild.get_channel(int(chan_id)) if chan_id else None
        if not chan:
            return await ctx.send(
                embed=error_embed(
                    "❌ Öneri Kanalı Bulunamadı",
                    "Öneri panosu kanalı bulunamadı. Lütfen yeniden ayarlayın.",
                    thumbnail_url=thumb,
                )
            )

        try:
            msg = await chan.fetch_message(int(sg["message_id"]))
        except Exception:
            log.exception("Öneri mesajı çekilemedi (suggestion_id=%s)", suggestion_id)
            return await ctx.send(
                embed=error_embed(
                    "❌ Öneri Mesajına Ulaşılamadı",
                    "Önerinin mesajına ulaşılamadı. Lütfen daha sonra tekrar deneyin.",
                    thumbnail_url=thumb,
                )
            )

        await self.bot.db.execute("UPDATE suggestions SET status=?, reason=? WHERE suggestion_id=?", status, reason, suggestion_id)

        author_id = int(sg["author_id"])
        author = ctx.guild.get_member(author_id)

        embed = _suggestion_embed(
            suggestion_id,
            sg["text"],
            author,
            status_text=status_text,
            reason=reason,
            color=color,
        )
        embed.set_footer(text="Kumiho • Öneri Sistemi | 👍 / 👎 ile oylayın")
        await msg.edit(embed=embed)

        await ctx.send(
            embed=success_embed(
                "✅ Öneri Durumu Güncellendi",
                f"Öneri #{suggestion_id} artık **{status_text}** olarak işaretli.",
                thumbnail_url=thumb,
                footer="Kumiho • Öneri Sistemi",
                fields=[
                    ("Öneri No", f"#{suggestion_id}", True),
                    ("Kanal", chan.mention, True),
                    ("Yetkili", ctx.author.mention, True),
                    ("Not", reason or "—", False),
                ],
            )
        )

    @suggest.command(name="approve", description="Bir öneriyi onaylar")
    @kumiho_check("owner")
    @app_commands.describe(
        suggestion_id="Onaylanacak önerinin numarası (yazarken öneriler gelir)",
        reason="Öneri sahibine gösterilecek yetkili notu (opsiyonel)",
    )
    async def suggest_approve(
        self, ctx: commands.Context, suggestion_id: int = None, *, reason: str = ""
    ) -> None:
        """Bir öneriyi onaylar.

**Kullanım:** `{prefix}suggest approve <id> [sebep]` • `/suggest approve suggestion_id:<id> reason:<not>`"""
        await ctx.defer(ephemeral=True)
        if suggestion_id is None:
            return await ctx.send(
                embed=usage_embed(
                    f"{ctx.prefix}suggest approve <id> [sebep]",
                    thumbnail_url=bot_thumbnail(ctx.bot),
                )
            )
        await self._update_status(
            ctx, suggestion_id, "approved", discord.Color.green(), "✅ Onaylandı", reason
        )

    @suggest.command(name="deny", description="Bir öneriyi reddeder")
    @kumiho_check("owner")
    @app_commands.describe(
        suggestion_id="Reddedilecek önerinin numarası (yazarken öneriler gelir)",
        reason="Öneri sahibine gösterilecek ret sebebi (opsiyonel)",
    )
    async def suggest_deny(
        self, ctx: commands.Context, suggestion_id: int = None, *, reason: str = ""
    ) -> None:
        """Bir öneriyi reddeder.

**Kullanım:** `{prefix}suggest deny <id> [sebep]` • `/suggest deny suggestion_id:<id> reason:<not>`"""
        await ctx.defer(ephemeral=True)
        if suggestion_id is None:
            return await ctx.send(
                embed=usage_embed(
                    f"{ctx.prefix}suggest deny <id> [sebep]",
                    thumbnail_url=bot_thumbnail(ctx.bot),
                )
            )
        await self._update_status(
            ctx, suggestion_id, "denied", discord.Color.red(), "❌ Reddedildi", reason
        )

    @suggest.command(name="consider", description="Bir öneriyi değerlendirmeye alır")
    @kumiho_check("owner")
    @app_commands.describe(
        suggestion_id="Değerlendirmeye alınacak önerinin numarası",
        reason="Öneri sahibine gösterilecek not (opsiyonel)",
    )
    async def suggest_consider(
        self, ctx: commands.Context, suggestion_id: int = None, *, reason: str = ""
    ) -> None:
        """Öneriyi değerlendirme altına alır.

**Kullanım:** `{prefix}suggest consider <id> [sebep]` • `/suggest consider suggestion_id:<id> reason:<not>`"""
        await ctx.defer(ephemeral=True)
        if suggestion_id is None:
            return await ctx.send(
                embed=usage_embed(
                    f"{ctx.prefix}suggest consider <id> [sebep]",
                    thumbnail_url=bot_thumbnail(ctx.bot),
                )
            )
        await self._update_status(
            ctx,
            suggestion_id,
            "considered",
            discord.Color.blue(),
            "🔵 Değerlendiriliyor",
            reason,
        )


async def _suggestion_id_autocomplete(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[int]]:
    """Öneri numarası parametresi için sunucudaki önerileri öner."""
    if not interaction.guild_id:
        return []
    rows = await interaction.client.db.fetchall(
        "SELECT suggestion_id, text, status FROM suggestions WHERE guild_id=? ORDER BY suggestion_id DESC LIMIT 50",
        str(interaction.guild_id),
    )
    choices: list[app_commands.Choice[int]] = []
    for row in rows:
        s_id = int(row["suggestion_id"])
        metin = str(row["text"]).replace("\n", " ")
        label = f"#{s_id} • {row['status']} • {metin[:60]}"
        if current.lower() in label.lower():
            choices.append(app_commands.Choice(name=label[:100], value=s_id))
    return choices[:25]


for _cmd_name in ("suggest_approve", "suggest_deny", "suggest_consider"):
    getattr(Suggestions, _cmd_name).autocomplete("suggestion_id")(_suggestion_id_autocomplete)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Suggestions(bot))
