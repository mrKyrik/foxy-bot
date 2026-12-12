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
    Forum channel management commands.

    Every command works as both slash (`/forum create`, ...) and the legacy
    prefix form (`f.forum_create`, ...); prefix commands are kept verbatim
    for backward compatibility.
    """

    def __init__(self, bot):
        self.category = "Yönetim ve Ayarlar"
        self.category_emoji = "⚙️"
        self.bot = bot

    # ── Shared implementation layer ───────────────────────────────────────────

    async def _create_forum(self, ctx: commands.Context, isim: str) -> None:
        """Creates a forum channel and reports the result with an embed.

**Usage:** `/forum create isim:<name>` • `{prefix}forum create <name>`"""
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
            log.error("Forum creation failed: %s", e)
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
        """Opens a new post in a forum channel.

**Usage:** `/forum post forum:#channel baslik:<title> icerik:<content>` • `{prefix}forum post <#channel> "Title" <content>`"""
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
            log.error("Forum post failed: %s", e)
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
        """Deletes a forum channel.

**Usage:** `/forum delete forum:#channel` • `{prefix}forum delete <#channel>`"""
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
            log.error("Forum deletion failed: %s", e)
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

    # ── Slash + prefix commands ──────────────────────────────────────────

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
                ("Forum Aç", "`/forum create` • `f.forum create`", True),
                ("Foruma Post At", "`/forum post` • `f.forum post`", True),
                ("Forum Sil", "`/forum delete` • `f.forum delete`", True),
            ],
        )
        await ctx.send(embed=embed, view=ForumSetupView(self.bot))

    @forum_group.command(name="create", aliases=["olustur"], description="Creates a new forum channel")
    @kumiho_check("owner")
    @app_commands.describe(isim="Oluşturulacak forum kanalının adı")
    async def forum_olustur_sub(self, ctx: commands.Context, *, isim: str):
        """Creates a new forum channel.

**Usage:** `{prefix}forum create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator"""
        await self._create_forum(ctx, isim)

    @forum_group.command(name="post", aliases=["mesaj"], description="Opens a new post in a forum channel")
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
        """Opens a new post in a forum channel.

**Usage:** `{prefix}forum post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator"""
        await self._post_forum(ctx, forum, baslik, icerik)

    @forum_group.command(name="delete", aliases=["sil"], description="Deletes a forum channel")
    @kumiho_check("owner")
    @app_commands.describe(forum="Silinecek forum kanalı")
    async def forum_sil_sub(self, ctx: commands.Context, forum: discord.ForumChannel):
        """Deletes a forum channel.

**Usage:** `{prefix}forum delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator"""
        await self._delete_forum(ctx, forum)

    # ── Backward-compatible prefix commands (never added to slash) ─────────

    @commands.hybrid_command(
        name="forum_create",
        aliases=["forum_olustur", "forumkur", "createforum"],
        with_app_command=False,
        description="Creates a new forum channel (prefix shortcut)",
    )
    @kumiho_check("owner")
    async def forum_olustur(self, ctx, *, isim: str):
        """Creates a new forum channel (prefix shortcut).

**Usage:** `{prefix}forum_create <isim>` • `/forum create isim:<name>`
**Required permission:** Server owner or administrator"""
        await self._create_forum(ctx, isim)

    @commands.hybrid_command(
        name="forum_post",
        aliases=["forum_mesaj", "forumpost"],
        with_app_command=False,
        description="Opens a new post in a forum channel (prefix shortcut)",
    )
    @kumiho_check("owner")
    async def forum_mesaj(self, ctx, forum: discord.ForumChannel, baslik: str, *, icerik: str):
        """Opens a new post in a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_post <#forum> "Title" <content>` • `/forum post forum:#forum baslik:<title> icerik:<content>`
**Required permission:** Server owner or administrator"""
        await self._post_forum(ctx, forum, baslik, icerik)

    @commands.hybrid_command(
        name="forum_delete",
        aliases=["forum_sil", "forumkapat", "deleteforum"],
        with_app_command=False,
        description="Deletes a forum channel (prefix shortcut)",
    )
    @kumiho_check("owner")
    async def forum_sil(self, ctx, forum: discord.ForumChannel):
        """Deletes a forum channel (prefix shortcut).

**Usage:** `{prefix}forum_delete <#forum>` • `/forum delete forum:#forum`
**Required permission:** Server owner or administrator"""
        await self._delete_forum(ctx, forum)


async def setup(bot):
    await bot.add_cog(Forums(bot))
