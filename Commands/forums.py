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
