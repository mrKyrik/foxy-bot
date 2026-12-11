from __future__ import annotations
import logging
import discord
from discord import app_commands
from discord.ext import commands
from core.checks import kumiho_check
from core.embed import (
    bot_thumbnail,
    error_embed,
    standard_embed,
    success_embed,
)

log = logging.getLogger(__name__)


class Forums(commands.Cog):
    category = "Yönetim ve Ayarlar"
    category_emoji = "⚙️"
    """
    Forum yönetimi komutları.

    Her komut hem slash (`/forum olustur`, ...) hem de eski prefix biçimiyle
    (`f.forum_olustur`, ...) çalışır; prefix komutları geriye dönük uyumluluk
    için aynen korunmuştur.
    """

    def __init__(self, bot):
        self.category = "Yönetim ve Ayarlar"
        self.category_emoji = "⚙️"
        self.bot = bot

    # ── Ortak uygulama katmanı ───────────────────────────────────────────

    async def _create_forum(self, ctx: commands.Context, isim: str) -> None:
        """Forum kanalı oluşturur ve sonucu embed ile bildirir.

**Kullanım:** `/forum olustur isim:<ad>` • `{prefix}forum olustur <ad>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        try:
            forum_channel = await ctx.guild.create_forum_channel(name=isim)
        except discord.Forbidden:
            return await ctx.send(embed=error_embed(
                "❌ Yetki Yetersiz",
                "Forum kanalı oluşturmak için yetkim yok. Lütfen **Kanalları Yönet** iznini verin.",
                thumbnail_url=thumb,
            ))
        except Exception as e:
            log.error("Forum oluşturma hatası: %s", e)
            return await ctx.send(embed=error_embed(
                "❌ Forum Oluşturulamadı",
                "Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin.",
                thumbnail_url=thumb,
            ))

        await ctx.send(embed=success_embed(
            "✅ Forum Oluşturuldu",
            f"{forum_channel.mention} adlı forum kanalı başarıyla oluşturuldu.",
            thumbnail_url=thumb,
            footer="Kumiho • Yönetim ve Ayarlar",
            fields=[
                ("Kanal", forum_channel.mention, True),
                ("Kanal ID", f"`{forum_channel.id}`", True),
            ],
        ))

    async def _post_forum(
        self,
        ctx: commands.Context,
        forum: discord.ForumChannel,
        baslik: str,
        icerik: str,
    ) -> None:
        """Forum kanalında yeni gönderi açar.

**Kullanım:** `/forum mesaj forum:#kanal baslik:<başlık> icerik:<içerik>` • `{prefix}forum mesaj <#kanal> "Başlık" <içerik>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        try:
            thread_with_message = await forum.create_thread(name=baslik, content=icerik)
        except discord.Forbidden:
            return await ctx.send(embed=error_embed(
                "❌ Yetki Yetersiz",
                "Bu foruma gönderi açmak için yetkim yok.",
                thumbnail_url=thumb,
            ))
        except Exception as e:
            log.error("Forum mesaj gönderme hatası: %s", e)
            return await ctx.send(embed=error_embed(
                "❌ Gönderi Açılamadı",
                "Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin.",
                thumbnail_url=thumb,
            ))

        await ctx.send(embed=success_embed(
            "✅ Gönderi Oluşturuldu",
            f"{thread_with_message.thread.mention} adlı gönderi başarıyla açıldı.",
            thumbnail_url=thumb,
            footer="Kumiho • Yönetim ve Ayarlar",
            fields=[
                ("Forum", forum.mention, True),
                ("Başlık", baslik, True),
            ],
        ))

    async def _delete_forum(self, ctx: commands.Context, forum: discord.ForumChannel) -> None:
        """Forum kanalını siler.

**Kullanım:** `/forum sil forum:#kanal` • `{prefix}forum sil <#kanal>`"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        kanal_adi = forum.name
        kanal_id = forum.id
        try:
            await forum.delete()
        except discord.Forbidden:
            return await ctx.send(embed=error_embed(
                "❌ Yetki Yetersiz",
                "Bu forumu silmek için yetkim yok.",
                thumbnail_url=thumb,
            ))
        except Exception as e:
            log.error("Forum silme hatası: %s", e)
            return await ctx.send(embed=error_embed(
                "❌ Forum Silinemedi",
                "Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin.",
                thumbnail_url=thumb,
            ))

        await ctx.send(embed=success_embed(
            "✅ Forum Silindi",
            f"`{kanal_adi}` adlı forum kanalı silindi.",
            thumbnail_url=thumb,
            footer="Kumiho • Yönetim ve Ayarlar",
            fields=[("Kanal ID", f"`{kanal_id}`", True)],
        ))

    # ── Slash + prefix komutlar ──────────────────────────────────────────

    @commands.hybrid_group(
        name="forum",
        invoke_without_command=True,
        description="Forum kanallarını oluşturur ve yönetir",
    )
    @kumiho_check("owner")
    async def forum_group(self, ctx: commands.Context):
        """Forum sistemi kurulum menüsünü açar.

**Kullanım:** `{prefix}forum` • `/forum`"""
        await ctx.defer(ephemeral=True)
        from Commands.administration.setup import ForumSetupView
        embed = standard_embed(
            title="💬 Forum Sistemi Kurulumu",
            description=(
                "Sunucunuz için forum kanalları oluşturabilir, otomatik onay veya "
                "oto-mesaj sistemlerini aktif edebilirsiniz."
            ),
            color=discord.Color.blurple(),
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • Yönetim ve Ayarlar",
            fields=[
                ("Forum Aç", "`/forum olustur` • `f.forum olustur`", True),
                ("Foruma Post At", "`/forum mesaj` • `f.forum mesaj`", True),
                ("Forum Sil", "`/forum sil` • `f.forum sil`", True),
            ],
        )
        await ctx.send(embed=embed, view=ForumSetupView(self.bot))

    @forum_group.command(name="olustur", description="Yeni bir forum kanalı oluşturur")
    @kumiho_check("owner")
    @app_commands.describe(isim="Oluşturulacak forum kanalının adı")
    async def forum_olustur_sub(self, ctx: commands.Context, *, isim: str):
        """Yeni bir forum kanalı oluşturur.

**Kullanım:** `{prefix}forum olustur <isim>` • `/forum olustur isim:<ad>`
**Gerekli Yetki:** Sunucu Sahibi veya Yönetici"""
        await self._create_forum(ctx, isim)

    @forum_group.command(name="mesaj", description="Forum kanalında yeni bir gönderi (post) açar")
    @kumiho_check("owner")
    @app_commands.describe(
        forum="Gönderinin açılacağı forum kanalı",
        baslik="Gönderinin başlığı",
        icerik="Gönderinin ilk mesaj içeriği",
    )
    async def forum_mesaj_sub(
        self,
        ctx: commands.Context,
        forum: discord.ForumChannel,
        baslik: str,
        *,
        icerik: str,
    ):
        """Forum kanalında yeni bir gönderi açar.

**Kullanım:** `{prefix}forum mesaj <#forum> "Başlık" <içerik>` • `/forum mesaj forum:#forum baslik:<başlık> icerik:<içerik>`
**Gerekli Yetki:** Sunucu Sahibi veya Yönetici"""
        await self._post_forum(ctx, forum, baslik, icerik)

    @forum_group.command(name="sil", description="Bir forum kanalını siler")
    @kumiho_check("owner")
    @app_commands.describe(forum="Silinecek forum kanalı")
    async def forum_sil_sub(self, ctx: commands.Context, forum: discord.ForumChannel):
        """Bir forum kanalını siler.

**Kullanım:** `{prefix}forum sil <#forum>` • `/forum sil forum:#forum`
**Gerekli Yetki:** Sunucu Sahibi veya Yönetici"""
        await self._delete_forum(ctx, forum)

    # ── Geriye dönük uyumlu prefix komutları (slash'e eklenmez) ─────────

    @commands.hybrid_command(
        name="forum_olustur",
        aliases=["forumkur", "createforum"],
        with_app_command=False,
        description="Yeni bir forum kanalı oluşturur (prefix kısayolu)",
    )
    @kumiho_check("owner")
    async def forum_olustur(self, ctx, *, isim: str):
        """Yeni bir forum kanalı oluşturur.

**Kullanım:** `{prefix}forum_olustur <isim>` • `/forum olustur isim:<ad>`
**Gerekli Yetki:** Sunucu Sahibi veya Yönetici"""
        await self._create_forum(ctx, isim)

    @commands.hybrid_command(
        name="forum_mesaj",
        aliases=["forum_post", "forumpost"],
        with_app_command=False,
        description="Forum kanalında yeni bir gönderi açar (prefix kısayolu)",
    )
    @kumiho_check("owner")
    async def forum_mesaj(self, ctx, forum: discord.ForumChannel, baslik: str, *, icerik: str):
        """Forum kanalında yeni bir gönderi açar.

**Kullanım:** `{prefix}forum_mesaj <#forum> "Başlık" <içerik>` • `/forum mesaj forum:#forum baslik:<başlık> icerik:<içerik>`
**Gerekli Yetki:** Sunucu Sahibi veya Yönetici"""
        await self._post_forum(ctx, forum, baslik, icerik)

    @commands.hybrid_command(
        name="forum_sil",
        aliases=["forumkapat", "deleteforum"],
        with_app_command=False,
        description="Bir forum kanalını siler (prefix kısayolu)",
    )
    @kumiho_check("owner")
    async def forum_sil(self, ctx, forum: discord.ForumChannel):
        """Bir forum kanalını siler.

**Kullanım:** `{prefix}forum_sil <#forum>` • `/forum sil forum:#forum`
**Gerekli Yetki:** Sunucu Sahibi veya Yönetici"""
        await self._delete_forum(ctx, forum)


async def setup(bot):
    await bot.add_cog(Forums(bot))
