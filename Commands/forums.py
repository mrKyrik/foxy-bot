from __future__ import annotations
import logging
import discord
from discord import app_commands
from discord.ext import commands
from core.checks import evaluate_kumiho_permissions, kumiho_check
from core.embed import (
    bot_thumbnail,
    error_embed,
    standard_embed,
    success_embed,
)

log = logging.getLogger(__name__)

# ── Forum silme paneli (UX-K: f.forumpanel, prefix-only) ─────────────────
# Yetki panelin her adımında (açılış/seçim/onay) yeniden değerlendirilir;
# hata durumunda fail-closed davranılır. Silme, onaydan önce gerçekleşmez.


async def _forum_panel_allowed(who) -> bool:
    """Panel adımlarında yetkiyi yeniden değerlendirir (fail-closed)."""
    try:
        return bool(await evaluate_kumiho_permissions(who, "forumpanel", "owner"))
    except Exception:
        return False


def _is_forum_in_guild(channel, guild) -> bool:
    """Seçilen kanal bu sunucudaki bir forum kanalı mı?"""
    if not isinstance(channel, discord.ForumChannel):
        return False
    ch_guild = getattr(channel, "guild", None)
    if guild is not None and ch_guild is not None:
        return getattr(ch_guild, "id", None) == getattr(guild, "id", None)
    return True


def _disable_children(view) -> None:
    for child in view.children:
        child.disabled = True


class _ForumPanelCtx:
    """defer edilmiş bir interaction üzerinde ``_delete_forum``'un beklediği
    ctx yüzeyi: ``defer`` zaten yapıldı (ilk satırda interaction.defer),
    ``send`` ephemeral followup'a gider."""

    def __init__(self, interaction):
        self.interaction = interaction
        self.bot = getattr(interaction, "client", None)
        self.guild = interaction.guild
        self.author = interaction.user

    async def defer(self, *, ephemeral: bool = False) -> None:
        return None

    async def send(self, *, embed=None, view=None, **kwargs):
        return await self.interaction.followup.send(
            embed=embed, view=view, ephemeral=True,
        )


class ForumDeleteConfirmView(discord.ui.View):
    """Kanal adıyla yıkıcı işlem onayı: ✅ sil / ❌ vazgeç."""

    def __init__(self, cog, owner_id: int, forum):
        super().__init__(timeout=180)
        self.cog = cog
        self.owner_id = owner_id
        self.forum = forum

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    async def on_timeout(self) -> None:
        _disable_children(self)

    @discord.ui.button(label="🗑️ Evet, forumu sil", style=discord.ButtonStyle.danger)
    async def confirm_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(
                embed=error_embed(
                    "❌ Yetki Yetersiz",
                    "Bu paneli yalnızca açan kişi kullanabilir.",
                    thumbnail_url=bot_thumbnail(getattr(interaction, "client", None)),
                ),
                ephemeral=True,
            )
        if not await _forum_panel_allowed(interaction):
            return await interaction.followup.send(
                embed=error_embed(
                    "❌ Yetki Yetersiz",
                    "Bu paneli kullanmak için yetkiniz yok veya yetkiniz kaldırıldı.",
                    thumbnail_url=bot_thumbnail(getattr(interaction, "client", None)),
                ),
                ephemeral=True,
            )
        if not _is_forum_in_guild(self.forum, interaction.guild):
            return await interaction.followup.send(
                embed=error_embed(
                    "❌ Geçersiz Kanal",
                    "Silinecek kanal geçerli bir forum kanalı değil.",
                    thumbnail_url=bot_thumbnail(getattr(interaction, "client", None)),
                ),
                ephemeral=True,
            )
        _disable_children(self)
        self.stop()
        ctx = _ForumPanelCtx(interaction)
        await self.cog._delete_forum(ctx, self.forum)

    @discord.ui.button(label="❌ Vazgeç", style=discord.ButtonStyle.secondary)
    async def cancel_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        _disable_children(self)
        self.stop()
        await interaction.followup.send(
            embed=standard_embed(
                title="✅ Vazgeçildi",
                description="Forum silinmedi, hiçbir şey değiştirilmedi.",
                color=discord.Color.green(),
                thumbnail_url=bot_thumbnail(getattr(interaction, "client", None)),
                footer="Kumiho • Yönetim ve Ayarlar",
            ),
            ephemeral=True,
        )


class _ForumDeleteSelect(discord.ui.ChannelSelect):
    def __init__(self, panel: "ForumDeletePanelView"):
        super().__init__(
            channel_types=[discord.ChannelType.forum],
            placeholder="Silinecek forum kanalını seç…",
            min_values=1,
            max_values=1,
            row=0,
        )
        self.panel = panel

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        thumb = bot_thumbnail(getattr(interaction, "client", None))
        if interaction.user.id != self.panel.owner_id or not await _forum_panel_allowed(interaction):
            return await interaction.followup.send(
                embed=error_embed(
                    "❌ Yetki Yetersiz",
                    "Bu paneli kullanmak için yetkiniz yok veya yetkiniz kaldırıldı.",
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )
        channel = self.values[0] if self.values else None
        if channel is None and interaction.guild is not None:
            try:
                raw = (interaction.data or {}).get("values", [])
                if raw:
                    channel = interaction.guild.get_channel(int(raw[0]))
            except Exception:
                channel = None
        if not _is_forum_in_guild(channel, interaction.guild):
            return await interaction.followup.send(
                embed=error_embed(
                    "❌ Geçersiz Kanal",
                    "Lütfen yalnızca **forum** kanallarından birini seçin.",
                    thumbnail_url=thumb,
                ),
                ephemeral=True,
            )
        _disable_children(self.panel)
        self.panel.stop()
        confirm = ForumDeleteConfirmView(self.panel.cog, self.panel.owner_id, channel)
        embed = standard_embed(
            title="⚠️ Forum Silme Onayı",
            description=(
                f"**{channel.name}** (`{channel.id}`) adlı forum kanalı kalıcı olarak "
                "silinecek. Bu işlem geri alınamaz.\n\nOnaylıyor musunuz?"
            ),
            color=discord.Color.red(),
            thumbnail_url=thumb,
            footer="Kumiho • Yönetim ve Ayarlar",
        )
        await interaction.followup.send(embed=embed, view=confirm, ephemeral=True)


class ForumDeletePanelView(discord.ui.View):
    """Tek aksiyonluk forum silme paneli: önce kanal seç, sonra onayla."""

    def __init__(self, cog, owner_id: int):
        super().__init__(timeout=180)
        self.cog = cog
        self.owner_id = owner_id
        self.add_item(_ForumDeleteSelect(self))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    async def on_timeout(self) -> None:
        _disable_children(self)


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

    # ── UX-K: tek aksiyonluk forum silme paneli (prefix-only) ────────────
    # Slash düğümü eklemez (sade commands.command); mention yazma yoktur.

    @commands.command(
        name="forumpanel",
        aliases=["forum_panel", "forumpaneli"],
        description="Forum silme panelini açar (prefix-only, slash düğümü yok)",
    )
    @commands.guild_only()
    @kumiho_check("owner")
    async def forum_panel(self, ctx):
        """Forum silme panelini açar: kanal seç, adıyla onayla, sil.

**Kullanım:** `{prefix}forumpanel`
**Gerekli Yetki:** Sunucu Sahibi veya Yönetici"""
        await ctx.defer(ephemeral=True)
        thumb = bot_thumbnail(ctx.bot)
        if not await _forum_panel_allowed(ctx):
            return await ctx.send(embed=error_embed(
                "❌ Yetki Yetersiz",
                "Bu paneli kullanmak için yetkiniz yok.",
                thumbnail_url=thumb,
            ))
        embed = standard_embed(
            title="🗑️ Forum Silme Paneli",
            description=(
                "Silmek istediğiniz **forum** kanalını aşağıdaki menüden seçin. "
                "Seçiminizden sonra kanal adıyla son bir onay istenecektir; "
                "onaylamadan hiçbir şey silinmez."
            ),
            color=discord.Color.red(),
            thumbnail_url=thumb,
            footer="Kumiho • Yönetim ve Ayarlar",
        )
        await ctx.send(embed=embed, view=ForumDeletePanelView(self, ctx.author.id))


async def setup(bot):
    await bot.add_cog(Forums(bot))
