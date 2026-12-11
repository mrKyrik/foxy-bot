from __future__ import annotations
"""
Commands/administration/moderation.py
--------------------------------------
Kapsamlı moderasyon komutları — tüm eylemler hem Python logging'e
hem ADMIN-EVENTS.db'ye kaydedilir.

Komutlar:
    Üye yönetimi: kick, ban, unban, timeout, untimeout
    Mesaj:        purge
    Uyarı:        warn, warns, clearwarn
    Ses:          vmute, vunmute, vdeafen, vundeafen, vdisconnect, vmove
    Kanal:        create_channel, delete_channel, nuke
    Geçmiş:       modlogs (alias: modlog, history)
"""

from core.checks import kumiho_check, kumiho_app_check, evaluate_kumiho_permissions, CommandNotAllowed
import logging
import typing
import re
from datetime import timedelta

import discord
from discord.ext import commands

from core.embed import EmbedBuilder

log = logging.getLogger(__name__)


class Moderation(commands.Cog):
    category = "Moderasyon"
    category_emoji = "🔨"
    """
    Sunucu moderasyon komutları. Tüm eylemler veritabanına loglanır.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Moderasyon"
        self.category_emoji = "🔨"
        self.bot = bot


    # ------------------------------------------------------------------
    # İç yardımcı
    # ------------------------------------------------------------------
    async def _can_use_panel(self, interaction: discord.Interaction) -> bool:
        """Panel adimlarinda her seferinde yetkiyi yeniden degerlendirir.

        Cog metotlari dogrudan cagrildiginda @kumiho_check dekoratoru
        calismadigi icin buton/modal/onay adimlari bu yardimciyi kullanir.
        Hata durumunda fail-closed (izin yok) doner.
        """
        try:
            return bool(await evaluate_kumiho_permissions(interaction, "modpanel", "owner"))
        except Exception:
            return False

    async def _panel_ctx(self, interaction: discord.Interaction):
        """defer SONRASI sahte ctx uretir (get_context defer oncesinde yasak)."""
        ctx = await self.bot.get_context(interaction.message)
        ctx.author = interaction.user
        return ctx

    async def _log(
        self,
        ctx: commands.Context,
        action_type: str,
        target_id: int,
        reason: str,
    ) -> None:
        """Eylemi Python log + ADMIN-EVENTS.db'ye kaydet."""
        # Master Log Architecture tetikleyici
        self.bot.dispatch("mod_action", ctx, action_type.lower(), target_id, reason)
        
        await ctx.bot.db.log_admin_event(
            guild_id=ctx.guild.id,
            admin_id=ctx.author.id,
            action_type=action_type,
            target_id=target_id,
            reason=reason,
        )

    async def can_moderate(self, ctx: commands.Context, user: discord.Member) -> bool:
        """Hiyerarşi ve bot yetkisi kontrolleri"""
        # Sunucu sahibi kontrolleri (Owner Bypass)
        if ctx.author.id == ctx.guild.owner_id:
            pass # Yapan sunucu sahibi ise her zaman geç
        elif user.id == ctx.guild.owner_id:
            await ctx.send(embed=EmbedBuilder(
                title="⚠️ Hiyerarşi Hatası",
                description="Sunucu sahibine işlem yapamazsınız.",
                color=discord.Color.orange(),
            ).build())
            return False
        elif user.top_role.position >= ctx.author.top_role.position:
            await ctx.send(embed=EmbedBuilder(
                title="⚠️ Hiyerarşi Hatası",
                description="Bu kullanıcının rolü sizinkiyle eşit ya da daha yüksek.",
                color=discord.Color.orange(),
            ).build())
            return False

        # Bot hiyerarşisi kontrolü
        if ctx.guild.me.top_role.position <= user.top_role.position and user.id != ctx.guild.owner_id:
            await ctx.send(embed=EmbedBuilder(
                title="❌ Bot Yetkisi Yetersiz",
                description="Benim rolüm bu kullanıcıdan daha düşük veya eşit olduğu için işlem yapamam.",
                color=discord.Color.red(),
            ).build())
            return False
            
        return True

    # ==================================================================
    # Üye komutları
    # ==================================================================

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(kick_members=True)
    async def kick(
        self, ctx: commands.Context, user: typing.Optional[discord.Member] = None, *, reason: str = "Belirtilmedi"
    ) -> None:
        if user is None:
            return await ctx.send("Kimi sunucudan atacaksınız?", view=MemberSelectView("kick", self, owner_id=ctx.author.id), ephemeral=True)
        """
        Kullanıcıyı sunucudan atar.
        Kullanım: `f.kick @kullanıcı [sebep]`
        """
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ İşlem Başarısız",
                description="Kendinizi veya botu atamazsınız.",
                color=discord.Color.red(),
            ).build())

        if not await self.can_moderate(ctx, user):
            return

        await user.kick(reason=reason)
        await self._log(ctx, "KICK", user.id, reason)

        embed = EmbedBuilder(
            title="👢 Kullanıcı Atıldı",
            description=f"{user.mention} sunucudan atıldı.\n**Sebep:** {reason}",
            color=discord.Color.green(),
        ).set_footer(f"İşlemi yapan: {ctx.author}").set_timestamp().build()
        await ctx.send(embed=embed)

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    async def ban(
        self, ctx: commands.Context, user: typing.Optional[discord.Member] = None, *, reason: str = "Belirtilmedi"
    ) -> None:
        if user is None:
            return await ctx.send("Kimi yasaklayacaksınız?", view=MemberSelectView("ban", self, owner_id=ctx.author.id), ephemeral=True)
        """
        Kullanıcıyı sunucudan banlar.
        Kullanım: `f.ban @kullanıcı [sebep]`
        """
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ İşlem Başarısız",
                description="Kendinizi veya botu banlayamazsınız.",
                color=discord.Color.red(),
            ).build())

        if not await self.can_moderate(ctx, user):
            return

        await user.ban(reason=reason)
        await self._log(ctx, "BAN", user.id, reason)

        embed = EmbedBuilder(
            title="🔨 Kullanıcı Banlandı",
            description=f"{user.mention} sunucudan banlandı.\n**Sebep:** {reason}",
            color=discord.Color.red(),
        ).set_footer(f"İşlemi yapan: {ctx.author}").set_timestamp().build()
        await ctx.send(embed=embed)

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    async def unban(
        self, ctx: commands.Context, user_id: int, *, reason: str = "Belirtilmedi"
    ) -> None:
        """
        Kullanıcının banını kaldırır.
        Kullanım: `f.unban <kullanıcı_id> [sebep]`
        """
        try:
            user = await self.bot.fetch_user(user_id)
            await ctx.guild.unban(user, reason=reason)
            await self._log(ctx, "UNBAN", user_id, reason)

            embed = EmbedBuilder(
                title="✅ Ban Kaldırıldı",
                description=f"**{user}** adlı kullanıcının banı kaldırıldı.\n**Sebep:** {reason}",
                color=discord.Color.green(),
            ).set_timestamp().build()
            await ctx.send(embed=embed)
        except discord.NotFound:
            await ctx.send(embed=EmbedBuilder(
                title="❌ Kullanıcı Bulunamadı",
                description=f"`{user_id}` ID'li kullanıcı banlar listesinde yok.",
                color=discord.Color.red(),
            ).build())

    @commands.command(name="softban")
    @kumiho_check("owner")
    @commands.bot_has_permissions(ban_members=True)
    async def softban(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        days: typing.Optional[int] = 7,
        *,
        reason: str = "Softban uygulandı (Mesajlar temizlendi)"
    ) -> None:
        """
        Kullanıcıyı banlar, son X günlük mesajlarını siler ve anında banını kaldırır.
        Kullanım: `f.softban @kullanıcı [gün] [sebep]`
        """
        if user is None:
            return await ctx.send("Kimi softban ile atacaksınız?", view=MemberSelectView("softban", self, owner_id=ctx.author.id), ephemeral=True)

        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ İşlem Başarısız",
                description="Kendinize veya bota softban uygulayamazsınız.",
                color=discord.Color.red(),
            ).build())

        if not await self.can_moderate(ctx, user):
            return

        delete_days = max(1, min(days or 7, 7))
        user_id = user.id
        user_mention = user.mention

        try:
            await ctx.guild.ban(user, reason=f"Softban: {reason}", delete_message_days=delete_days)
            await ctx.guild.unban(discord.Object(id=user_id), reason="Softban: Otomatik ban kaldırma")
            await self._log(ctx, "SOFTBAN", user_id, f"{delete_days} günlük mesaj temizliği | {reason}")

            embed = (
                EmbedBuilder(
                    title="🧹 Softban Uygulandı",
                    description=f"{user_mention} kullanıcısına softban uygulandı (Sunucudan atıldı ve son {delete_days} günlük mesajları silindi).",
                    color=discord.Color.orange(),
                )
                .add_field(name="Hedef Kullanıcı", value=f"{user} (`{user_id}`)", inline=True)
                .add_field(name="Mesaj Temizliği", value=f"Son **{delete_days}** gün", inline=True)
                .add_field(name="Gerekçe", value=f"```{reason}```", inline=False)
                .set_footer(f"İşlemi yapan: {ctx.author}")
                .set_timestamp()
                .build()
            )
            await ctx.send(embed=embed)
        except discord.HTTPException:
            log.exception("Softban failed for user %s", user_id)
            await ctx.send(embed=EmbedBuilder(
                title="❌ Softban Başarısız",
                description="Discord API hatası oluştu.",
                color=discord.Color.red()
            ).build())

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(moderate_members=True)
    async def timeout(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        minutes: typing.Optional[int] = None,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        if user is None:
            return await ctx.send("Kimi susturacaksınız (veya susturmasını kaldıracaksınız)?", view=MemberSelectView("timeout", self, owner_id=ctx.author.id), ephemeral=True)
        if minutes is None:
            minutes = 10
        """
        Kullanıcıyı belirtilen süre boyunca susturur.
        Kullanım: `f.timeout @kullanıcı <dakika> [sebep]`
        """
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(title="❌ İşlem Başarısız", description="Kendinize veya bota işlem yapamazsınız.", color=discord.Color.red()).build())

        if not await self.can_moderate(ctx, user):
            return

        if minutes > 40320:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ Sınır Aşıldı",
                description="Maksimum 28 gün (40320 dakika) susturabilirsiniz.",
                color=discord.Color.red()
            ).build())

        duration = timedelta(minutes=minutes)
        await user.timeout(duration, reason=reason)
        await self._log(ctx, "TIMEOUT", user.id, f"{minutes}dk | {reason}")

        embed = EmbedBuilder(
            title="⏱️ Kullanıcı Susturuldu",
            description=f"{user.mention} **{minutes} dakika** susturuldu.\n**Sebep:** {reason}",
            color=discord.Color.orange(),
        ).set_footer(f"İşlemi yapan: {ctx.author}").set_timestamp().build()
        await ctx.send(embed=embed)

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(moderate_members=True)
    async def untimeout(
        self, ctx: commands.Context, user: typing.Optional[discord.Member] = None, *, reason: str = "Belirtilmedi"
    ) -> None:
        if user is None:
            return await ctx.send("Kimin susturmasını kaldıracaksınız?", view=MemberSelectView("timeout", self, owner_id=ctx.author.id), ephemeral=True)
        """
        Kullanıcının susturmasını kaldırır.
        Kullanım: `f.untimeout @kullanıcı [sebep]`
        """
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(title="❌ İşlem Başarısız", description="Kendinize veya bota işlem yapamazsınız.", color=discord.Color.red()).build())

        if not await self.can_moderate(ctx, user):
            return

        await user.timeout(None, reason=reason)
        await self._log(ctx, "UNTIMEOUT", user.id, reason)

        embed = EmbedBuilder(
            title="✅ Susturma Kaldırıldı",
            description=f"{user.mention} artık konuşabilir.\n**Sebep:** {reason}",
            color=discord.Color.green(),
        ).set_timestamp().build()
        await ctx.send(embed=embed)

    # ==================================================================
    # Mesaj komutları
    # ==================================================================

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_messages=True)
    async def purge(self, ctx: commands.Context, amount: typing.Optional[int] = None) -> None:
        if amount is None:
            return await ctx.send("Lütfen butona tıklayarak silinecek sayıyı girin.", view=ModPanelView(self, owner_id=ctx.author.id), ephemeral=True)
        """purge işlemini güvenli bir şekilde gerçekleştirir. Kullanım: `f.purge [parametreler]`"""
        if amount < 1 or amount > 500:
            return await ctx.send("❌ Miktar 1-500 arasında olmalıdır.")

        try:
            deleted = await ctx.channel.purge(limit=amount + 1)
            await self._log(ctx, "PURGE", ctx.channel.id, f"{len(deleted)-1} mesaj silindi")

            embed = EmbedBuilder(
                title="🗑️ Mesajlar Silindi",
                description=f"`{len(deleted)-1}` mesaj başarıyla silindi.",
                color=discord.Color.green(),
            ).set_timestamp().build()
            msg = await ctx.send(embed=embed)
            await msg.delete(delay=5)
        except discord.HTTPException:
            log.exception("Purge failed in channel %s", ctx.channel.id)
            await ctx.send(embed=EmbedBuilder(
                title="❌ İşlem Başarısız",
                description="Discord API Hatası (Muhtemelen 14 günden eski mesajları silmeye çalıştınız).",
                color=discord.Color.red(),
            ).build())

    @commands.command(name="slowmode", aliases=["yavasmod", "slow"])
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def slowmode(
        self,
        ctx: commands.Context,
        seconds: str = "0",
        channel: typing.Optional[discord.TextChannel] = None
    ) -> None:
        """
        Kanal yavaş mod bekleme süresini ayarlar.
        Kullanım: `f.slowmode <saniye/off> [#kanal]`
        """
        target_channel = channel or ctx.channel
        sec_str = seconds.lower().replace("s", "").replace("sn", "")
        if sec_str in ("off", "kapat", "0", "none"):
            delay = 0
        elif sec_str.isdigit():
            delay = int(sec_str)
        else:
            return await ctx.send("❌ Geçersiz süre! Örnek: `f.slowmode 5` veya `f.slowmode off`")

        if delay < 0 or delay > 21600:
            return await ctx.send("❌ Yavaş mod süresi 0 ile 21600 saniye (6 saat) arasında olmalıdır.")

        try:
            await target_channel.edit(slowmode_delay=delay, reason=f"Yavaş Mod: {ctx.author}")
            await self._log(ctx, "SLOWMODE", target_channel.id, f"{delay} saniye gecikme ayarlandı")

            if delay == 0:
                embed = EmbedBuilder(
                    title="⚡ Yavaş Mod Kapatıldı",
                    description=f"{target_channel.mention} kanalında yavaş mod devre dışı bırakıldı.",
                    color=discord.Color.green()
                ).set_footer(f"İşlemi yapan: {ctx.author}").set_timestamp().build()
            else:
                embed = EmbedBuilder(
                    title="⏳ Yavaş Mod Ayarlandı",
                    description=f"{target_channel.mention} kanalında üyeler her **{delay}** saniyede bir mesaj atabilir.",
                    color=discord.Color.blue()
                ).set_footer(f"İşlemi yapan: {ctx.author}").set_timestamp().build()

            await ctx.send(embed=embed)
        except discord.HTTPException:
            log.exception("Slowmode update failed for channel %s", target_channel.id)
            await ctx.send(embed=EmbedBuilder(
                title="❌ Hata",
                description="Kanal yavaş modu güncellenemedi.",
                color=discord.Color.red()
            ).build())

    # ==================================================================
    # Uyarı sistemi
    # ==================================================================

    @commands.command()
    @kumiho_check("owner")
    async def warn(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """
        Kullanıcıya uyarı verir ve veritabanına kaydeder.
        Kullanım: `f.warn @kullanıcı [sebep]`
        """
        if user == ctx.author:
            return await ctx.send("❌ Kendinizi uyaramazsınız.")

        if not await self.can_moderate(ctx, user):
            return

        db = self.bot.db
        await db.execute(
            """
            INSERT INTO warns (guild_id, user_id, mod_id, reason)
            VALUES (?, ?, ?, ?)
            """,
            str(ctx.guild.id), str(user.id), str(ctx.author.id), reason[:1000],
        )
        await self._log(ctx, "WARN", user.id, reason[:1000])

        # Toplam uyarı sayısını al
        rows = await db.fetchall(
            "SELECT warn_id FROM warns WHERE guild_id=? AND user_id=?",
            str(ctx.guild.id), str(user.id),
        )
        total = len(rows)

        embed = EmbedBuilder(
            title="⚠️ Uyarı Verildi",
            description=f"{user.mention} uyarıldı.\n**Sebep:** {reason}\n**Toplam Uyarı:** {total}",
            color=discord.Color.yellow(),
        ).set_footer(f"İşlemi yapan: {ctx.author}").set_timestamp().build()
        await ctx.send(embed=embed)

    async def _warns_embed(self, guild, user):
        """Bir kullanıcının uyarı listesi embed'ini üretir (komut + panel ortak yolu)."""
        rows = await self.bot.db.fetchall(
            """
            SELECT warn_id, reason, mod_id, timestamp
            FROM warns
            WHERE guild_id=? AND user_id=?
            ORDER BY timestamp DESC
            """,
            str(guild.id), str(user.id),
        )

        if not rows:
            return EmbedBuilder(
                title=f"📋 {user.display_name} — Uyarılar",
                description="Bu kullanıcının uyarısı yok.",
                color=discord.Color.green(),
            ).build()

        description = ""
        for row in rows[:10]:  # En fazla 10 göster
            mod = guild.get_member(int(row["mod_id"])) or f"<@{row['mod_id']}>"
            description += (
                f"**#{row['warn_id']}** — {row['reason']}\n"
                f"› Yetkili: {mod} • {row['timestamp'][:10]}\n\n"
            )

        return EmbedBuilder(
            title=f"📋 {user.display_name} — Uyarılar ({len(rows)} toplam)",
            description=description.strip(),
            color=discord.Color.yellow(),
        ).build()

    @commands.command(aliases=["warnlist"])
    @kumiho_check("owner")
    async def warns(self, ctx: commands.Context, user: typing.Optional[discord.Member] = None) -> None:
        """Bir kullanıcının uyarılarını listeler. Kullanım: `f.warns [@kullanıcı]` — argümansız çağrılırsa üye seçici panel açılır."""
        if user is None:
            await ctx.send("Kimin uyarılarını görmek istiyorsunuz?", view=MemberSelectView("warns", self, owner_id=ctx.author.id), ephemeral=True)
            return
        await ctx.send(embed=await self._warns_embed(ctx.guild, user))

    @commands.command()
    @kumiho_check("owner")
    async def clearwarn(self, ctx: commands.Context, warn_id: int) -> None:
        """Sistemdeki clearwarn kayıtlarını tamamen temizler. Kullanım: `f.clearwarn`"""
        row = await self.bot.db.fetchone(
            "SELECT user_id FROM warns WHERE warn_id=? AND guild_id=?",
            warn_id, str(ctx.guild.id),
        )

        if not row:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ Bulunamadı",
                description=f"`#{warn_id}` numaralı uyarı bu sunucuda yok.",
                color=discord.Color.red(),
            ).build())

        await self.bot.db.execute(
            "DELETE FROM warns WHERE warn_id=?", warn_id
        )
        if hasattr(self.bot, "db"):
            await self.bot.db.log_db_event(ctx.guild.id, "warn_remove", "warn_remove_on", None, f"Uyarı Silindi (ID: {warn_id})\nYetkili: <@{ctx.author.id}>", None, ctx.author)
        await self._log(ctx, "CLEARWARN", int(row["user_id"]), f"warn#{warn_id}")

        embed = EmbedBuilder(
            title="✅ Uyarı Silindi",
            description=f"`#{warn_id}` numaralı uyarı kaldırıldı.",
            color=discord.Color.green(),
        ).set_timestamp().build()
        await ctx.send(embed=embed)

    # ==================================================================
    # Ses komutları
    # ==================================================================

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(mute_members=True)
    async def vmute(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Kullanıcıyı ses kanalında susturur. Kullanım: `f.vmute @kullanıcı [sebep]`"""
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(title="❌ İşlem Başarısız", description="Kendinize veya bota işlem yapamazsınız.", color=discord.Color.red()).build())
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ Ses Kanalında Değil", description="Kullanıcı bir ses kanalında yok.",
                color=discord.Color.red(),
            ).build())
        await user.edit(mute=True, reason=reason)
        await self._log(ctx, "VOICE_MUTE", user.id, reason)
        await ctx.send(embed=EmbedBuilder(
            title="🔇 Ses Susturuldu",
            description=f"{user.mention} ses kanalında susturuldu.\n**Sebep:** {reason}",
            color=discord.Color.orange(),
        ).set_timestamp().build())

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(mute_members=True)
    async def vunmute(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Kullanıcının ses susturmasını kaldırır. Kullanım: `f.vunmute @kullanıcı [sebep]`"""
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(title="❌ İşlem Başarısız", description="Kendinize veya bota işlem yapamazsınız.", color=discord.Color.red()).build())
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ Ses Kanalında Değil", description="Kullanıcı bir ses kanalında yok.",
                color=discord.Color.red(),
            ).build())
        await user.edit(mute=False, reason=reason)
        await self._log(ctx, "VOICE_UNMUTE", user.id, reason)
        await ctx.send(embed=EmbedBuilder(
            title="🔊 Ses Açıldı",
            description=f"{user.mention} ses susturması kaldırıldı.\n**Sebep:** {reason}",
            color=discord.Color.green(),
        ).set_timestamp().build())

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(deafen_members=True)
    async def vdeafen(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Kullanıcıyı ses kanalında sağırlaştırır. Kullanım: `f.vdeafen @kullanıcı [sebep]`"""
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(title="❌ İşlem Başarısız", description="Kendinize veya bota işlem yapamazsınız.", color=discord.Color.red()).build())
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ Ses Kanalında Değil", description="Kullanıcı bir ses kanalında yok.",
                color=discord.Color.red(),
            ).build())
        await user.edit(deafen=True, reason=reason)
        await self._log(ctx, "VOICE_DEAFEN", user.id, reason)
        await ctx.send(embed=EmbedBuilder(
            title="🔕 Sağırlaştırıldı",
            description=f"{user.mention} ses kanalında sağırlaştırıldı.\n**Sebep:** {reason}",
            color=discord.Color.orange(),
        ).set_timestamp().build())

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(deafen_members=True)
    async def vundeafen(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Kullanıcının sağırlaştırmasını kaldırır. Kullanım: `f.vundeafen @kullanıcı [sebep]`"""
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(title="❌ İşlem Başarısız", description="Kendinize veya bota işlem yapamazsınız.", color=discord.Color.red()).build())
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ Ses Kanalında Değil", description="Kullanıcı bir ses kanalında yok.",
                color=discord.Color.red(),
            ).build())
        await user.edit(deafen=False, reason=reason)
        await self._log(ctx, "VOICE_UNDEAFEN", user.id, reason)
        await ctx.send(embed=EmbedBuilder(
            title="🔔 Sağırlaştırma Kaldırıldı",
            description=f"{user.mention} artık sesi duyabilir.\n**Sebep:** {reason}",
            color=discord.Color.green(),
        ).set_timestamp().build())

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(move_members=True)
    async def vdisconnect(
        self, ctx: commands.Context, user: discord.Member, *, reason: str = "Belirtilmedi"
    ) -> None:
        """Kullanıcıyı ses kanalından atar. Kullanım: `f.vdisconnect @kullanıcı [sebep]`"""
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(title="❌ İşlem Başarısız", description="Kendinize veya bota işlem yapamazsınız.", color=discord.Color.red()).build())
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice or not user.voice.channel:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ Ses Kanalında Değil", description="Kullanıcı bir ses kanalında yok.",
                color=discord.Color.red(),
            ).build())
        if not user.voice.channel.permissions_for(ctx.author).move_members:
            return await ctx.send(embed=EmbedBuilder(title="❌ Yetki Hatası", description="Kullanıcının bulunduğu ses kanalında üyeleri taşıma yetkiniz yok.", color=discord.Color.red()).build())
        await user.move_to(None, reason=reason)
        await self._log(ctx, "VOICE_DISCONNECT", user.id, reason)
        await ctx.send(embed=EmbedBuilder(
            title="🚪 Ses Kanalından Atıldı",
            description=f"{user.mention} ses kanalından çıkarıldı.\n**Sebep:** {reason}",
            color=discord.Color.green(),
        ).set_timestamp().build())

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(move_members=True)
    async def vmove(
        self,
        ctx: commands.Context,
        user: discord.Member,
        channel: discord.VoiceChannel,
        *,
        reason: str = "Belirtilmedi",
    ) -> None:
        """Kullanıcıyı başka bir ses kanalına taşır. Kullanım: `f.vmove @kullanıcı #kanal [sebep]`"""
        if user == ctx.author or user == self.bot.user:
            return await ctx.send(embed=EmbedBuilder(title="❌ İşlem Başarısız", description="Kendinize veya bota işlem yapamazsınız.", color=discord.Color.red()).build())
        if not await self.can_moderate(ctx, user):
            return
        if not user.voice or not user.voice.channel:
            return await ctx.send(embed=EmbedBuilder(
                title="❌ Ses Kanalında Değil", description="Kullanıcı bir ses kanalında yok.",
                color=discord.Color.red(),
            ).build())
        if not user.voice.channel.permissions_for(ctx.author).move_members:
            return await ctx.send(embed=EmbedBuilder(title="❌ Yetki Hatası", description="Kullanıcının bulunduğu ses kanalında üyeleri taşıma yetkiniz yok.", color=discord.Color.red()).build())
        if not channel.permissions_for(ctx.author).connect:
            return await ctx.send(embed=EmbedBuilder(title="❌ Yetki Hatası", description="Hedef ses kanalına bağlanma yetkiniz yok.", color=discord.Color.red()).build())
        await user.move_to(channel, reason=reason)
        await self._log(ctx, "VOICE_MOVE", user.id, f"→ #{channel.name} | {reason}")
        await ctx.send(embed=EmbedBuilder(
            title="📢 Kullanıcı Taşındı",
            description=f"{user.mention} → {channel.mention}\n**Sebep:** {reason}",
            color=discord.Color.green(),
        ).set_timestamp().build())

    # ==================================================================
    # Kanal komutları
    # ==================================================================

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def create_channel(self, ctx: commands.Context, *, channel_name: str) -> None:
        """create_channel işlemini güvenli bir şekilde gerçekleştirir. Kullanım: `f.create_channel [parametreler]`"""
        channel = await ctx.guild.create_text_channel(name=channel_name)
        await self._log(ctx, "CREATE_CHANNEL", channel.id, channel_name)
        await ctx.send(embed=EmbedBuilder(
            title="✅ Kanal Oluşturuldu",
            description=f"{channel.mention} başarıyla oluşturuldu.",
            color=discord.Color.green(),
        ).set_timestamp().build())

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def delete_channel(
        self, ctx: commands.Context, channel: discord.TextChannel
    ) -> None:
        """Bir metin kanalını siler. Kullanım: `f.delete_channel #kanal`"""
        if not channel.permissions_for(ctx.author).manage_channels:
            return await ctx.send(embed=EmbedBuilder(title="❌ Yetki Hatası", description="Bu kanalı silme yetkiniz yok.", color=discord.Color.red()).build())
        channel_id = channel.id
        channel_name = channel.name
        await channel.delete()
        await self._log(ctx, "DELETE_CHANNEL", channel_id, channel_name)
        await ctx.send(embed=EmbedBuilder(
            title="🗑️ Kanal Silindi",
            description=f"`#{channel_name}` kanalı silindi.",
            color=discord.Color.green(),
        ).set_timestamp().build())

    @commands.command()
    @kumiho_check("owner")
    @commands.bot_has_permissions(manage_channels=True)
    async def nuke(self, ctx: commands.Context, channel: discord.TextChannel = None):
        """nuke işlemini güvenli bir şekilde gerçekleştirir. Kullanım: `f.nuke [parametreler]`"""
        target_channel = channel or ctx.channel
        if not target_channel.permissions_for(ctx.author).manage_channels:
            return await ctx.send(embed=EmbedBuilder(title="❌ Yetki Hatası", description="Bu kanalı sıfırlama (nuke) yetkiniz yok.", color=discord.Color.red()).build())
        pos = target_channel.position

        new_channel = await target_channel.clone(reason=f"Nuke by {ctx.author}")
        await target_channel.delete(reason=f"Nuke by {ctx.author}")
        await new_channel.edit(position=pos)

        embed = EmbedBuilder(
            title="☢️ Kanal Sıfırlandı",
            description=f"Kanal **{ctx.author}** tarafından nukelendi.",
            color=discord.Color.red(),
        ).set_timestamp().build()
        await new_channel.send(embed=embed)
        await self._log(ctx, "NUKE", new_channel.id, f"Kanal sıfırlandı: {new_channel.name}")

    # ==================================================================
    # Mod log geçmişi
    # ==================================================================

    @commands.command(name="modlogs", aliases=["history", "modlog"])
    @kumiho_check("owner")
    async def modlogs(
        self,
        ctx: commands.Context,
        user: typing.Optional[discord.Member] = None,
        limit: int = 10,
    ) -> None:
        """
        Sunucunun mod eylem geçmişini gösterir.
        Kullanım: `f.modlogs [@kullanıcı] [limit]`
        Aliaslar: `f.modlog`, `f.history`
        """
        rows = await self.bot.db.fetch_admin_events(
            guild_id=ctx.guild.id,
            target_id=user.id if user else None,
            limit=min(limit, 25),
        )

        if not rows:
            return await ctx.send(embed=EmbedBuilder(
                title="📜 Mod Log",
                description="Hiçbir kayıt bulunamadı.",
                color=discord.Color.orange(),
            ).build())

        title = f"📜 Mod Log{f' — {user.display_name}' if user else ''}"
        description = ""
        for row in rows:
            admin = ctx.guild.get_member(int(row["admin_id"])) or f"<@{row['admin_id']}>"
            description += (
                f"**{row['action_type']}** • {row['timestamp'][:16]}\n"
                f"› Yetkili: {admin} • Hedef: <@{row['target_id']}>\n"
                f"› Sebep: {row['reason']}\n\n"
            )

        embed = EmbedBuilder(
            title=title,
            description=description.strip(),
            color=discord.Color.blurple(),
        ).set_footer(f"{len(rows)} kayıt gösteriliyor").build()
        await ctx.send(embed=embed)

    # ==================================================================
    # Son
    # ==================================================================



    @commands.command(aliases=["mod_panel"])
    @kumiho_check("owner")
    async def modpanel(self, ctx: commands.Context) -> None:
        """Moderatör kontrol panelini açar. Kullanım: `f.modpanel`"""
        embed = EmbedBuilder(
            title="🛡️ Moderatör Kontrol Paneli",
            description="Lütfen yapmak istediğiniz işlemi aşağıdaki butonlardan seçin. Yıkıcı işlemler onay aşamasından geçer.",
            color=discord.Color.blurple(),
        ).set_footer(f"Paneli açan: {ctx.author}").set_timestamp().build()
        await ctx.send(embed=embed, view=ModPanelView(self, owner_id=ctx.author.id), ephemeral=True)


def parse_timeout_duration(time_str: str) -> int:
    """Parses w-d-h-m string to total minutes."""
    if not time_str:
        return 0
    time_str = time_str.lower().strip()
    pattern = r'(?:(\d+)w)?\s*(?:(\d+)d)?\s*(?:(\d+)h)?\s*(?:(\d+)m)?'
    match = re.match(pattern, time_str)
    if not match:
        return 0
    w, d, h, m = match.groups()
    total_minutes = 0
    if w: total_minutes += int(w) * 7 * 24 * 60
    if d: total_minutes += int(d) * 24 * 60
    if h: total_minutes += int(h) * 60
    if m: total_minutes += int(m)
    return total_minutes

def parse_purge_amount(value: str) -> typing.Optional[int]:
    """'25' -> 25; gecersiz/aralik disi (1-500) -> None."""
    try:
        amt = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    return amt if 1 <= amt <= 500 else None


async def _show_confirm(interaction, moderation_cog, action, payload, summary):
    """Onay gorunumunu gosterir; cagiran onceden defer() yapmis olmali."""
    embed = EmbedBuilder(
        title="⚠️ İşlem Onayı",
        description=f"**{summary}**\n\nBu işlem geri alınamayabilir. Onaylıyor musunuz?",
        color=discord.Color.orange(),
    ).set_footer(f"İsteyen: {interaction.user}").set_timestamp().build()
    view = ModConfirmView(moderation_cog, owner_id=interaction.user.id,
                          action=action, payload=payload, summary=summary)
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)
    return view


class ModConfirmView(discord.ui.View):
    """Yikici mod islemleri icin tek onay gorunumu (purge/kick/ban/...).

    Onaylanmadan hicbir yikici islem calismaz; sahibi disindaki kullanici
    butonlari kullanamaz ve yetki onay aninda yeniden degerlendirilir.
    """

    def __init__(self, moderation_cog, owner_id=None, action="", payload=None, summary=""):
        super().__init__(timeout=120)
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id
        self.action = action
        self.payload = payload or {}
        self.summary = summary
        self.done = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.owner_id is None:
            return True
        return interaction.user.id == self.owner_id

    async def _execute(self, ctx):
        cog = self.moderation_cog
        a, pl = self.action, self.payload
        if a == "purge":
            await cog.purge(ctx, pl["amount"])
        elif a == "kick":
            await cog.kick(ctx, pl["member"], reason=pl.get("reason", "Belirtilmedi"))
        elif a == "ban":
            await cog.ban(ctx, pl["member"], reason=pl.get("reason", "Belirtilmedi"))
        elif a == "softban":
            await cog.softban(ctx, pl["member"], days=pl.get("days", 7), reason=pl.get("reason", "Belirtilmedi"))
        elif a == "timeout":
            await cog.timeout(ctx, pl["member"], pl["minutes"], reason=pl.get("reason", "Belirtilmedi"))
        elif a == "untimeout":
            await cog.untimeout(ctx, pl["member"], reason=pl.get("reason", "Belirtilmedi"))
        elif a == "unban":
            await cog.unban(ctx, pl["user_id"], reason=pl.get("reason", "Belirtilmedi"))
        elif a == "nuke":
            await cog.nuke(ctx, pl["channel"])
        else:
            raise ValueError(f"Bilinmeyen onay aksiyonu: {a!r}")

    @discord.ui.button(label="✅ Onayla", style=discord.ButtonStyle.success, emoji="✅")
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if self.owner_id is not None and interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu onayı yalnızca işlemi başlatan kişi kullanabilir.", ephemeral=True)
        if self.done:
            return await interaction.followup.send("ℹ️ Bu işlem için onay zaten kullanıldı.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        self.done = True
        for item in self.children:
            item.disabled = True
        ctx = await self.moderation_cog._panel_ctx(interaction)
        try:
            await self._execute(ctx)
        except Exception as e:
            log.exception("ModPanel onayli islem basarisiz: %s", self.action)
            return await interaction.followup.send(f"❌ İşlem uygulanamadı: `{e}`", ephemeral=True)
        await interaction.followup.send(f"✅ İşlem uygulandı: {self.summary}", ephemeral=True)

    @discord.ui.button(label="❌ Vazgeç", style=discord.ButtonStyle.secondary, emoji="❌")
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if self.owner_id is not None and interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu onayı yalnızca işlemi başlatan kişi kullanabilir.", ephemeral=True)
        self.done = True
        for item in self.children:
            item.disabled = True
        await interaction.followup.send(f"↩️ İşlem iptal edildi: {self.summary}", ephemeral=True)


class ReasonModal(discord.ui.Modal, title='İşlem Sebebi'):
    reason = discord.ui.TextInput(
        label='Sebep',
        style=discord.TextStyle.paragraph,
        placeholder='Neden bu işlemi yapıyorsunuz? (İsteğe bağlı)',
        required=False,
        max_length=300
    )

    def __init__(self, action: str, member: discord.Member, moderation_cog):
        super().__init__()
        self.action = action
        self.member = member
        self.moderation_cog = moderation_cog
        self.title = f"{action.capitalize()} - {member.display_name}"

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        reason_val = self.reason.value or "Belirtilmedi"
        if self.action not in ("kick", "ban", "softban"):
            return await interaction.followup.send("❌ Geçersiz işlem.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        summary = f"{self.member.mention} için `{self.action}` işlemi (Sebep: {reason_val})"
        await _show_confirm(interaction, self.moderation_cog, self.action,
                            {"member": self.member, "reason": reason_val}, summary)


class TimeoutModal(discord.ui.Modal, title='Susturma (Mute)'):
    duration = discord.ui.TextInput(
        label='Süre (w-d-h-m)',
        style=discord.TextStyle.short,
        placeholder='Örn: 1d 2h 30m',
        required=True,
        max_length=50
    )
    reason = discord.ui.TextInput(
        label='Sebep',
        style=discord.TextStyle.paragraph,
        placeholder='Neden susturuyorsunuz? (İsteğe bağlı)',
        required=False,
        max_length=300
    )

    def __init__(self, member: discord.Member, moderation_cog):
        super().__init__()
        self.member = member
        self.moderation_cog = moderation_cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        reason_val = self.reason.value or "Belirtilmedi"
        minutes = parse_timeout_duration(self.duration.value)
        if minutes <= 0:
            return await interaction.followup.send("❌ Geçersiz süre formatı! Lütfen '1d 2h' gibi bir format kullanın.", ephemeral=True)
        if minutes > 40320:
            return await interaction.followup.send("❌ Maksimum 28 gün (40320 dakika) susturabilirsiniz.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        summary = f"{self.member.mention} {minutes} dakika susturulacak (Sebep: {reason_val})"
        await _show_confirm(interaction, self.moderation_cog, "timeout",
                            {"member": self.member, "minutes": minutes, "reason": reason_val}, summary)


class PurgeModal(discord.ui.Modal, title='Mesajları Temizle'):
    amount = discord.ui.TextInput(
        label='Silinecek Mesaj Sayısı',
        style=discord.TextStyle.short,
        placeholder='1-500 arası bir sayı',
        required=True,
        max_length=4
    )

    def __init__(self, moderation_cog):
        super().__init__()
        self.moderation_cog = moderation_cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        amt = parse_purge_amount(self.amount.value)
        if amt is None:
            return await interaction.followup.send("❌ Lütfen 1-500 arasında geçerli bir sayı girin.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        channel = interaction.channel
        ch_name = getattr(channel, "mention", None) or getattr(channel, "name", "bu kanal")
        summary = f"{ch_name} kanalından {amt} mesaj toplu silinecek"
        await _show_confirm(interaction, self.moderation_cog, "purge", {"amount": amt}, summary)


class UnbanModal(discord.ui.Modal, title='Ban Kaldır (Unban)'):
    user_id_input = discord.ui.TextInput(
        label='Kullanıcı ID',
        style=discord.TextStyle.short,
        placeholder='Banı kaldırılacak kullanıcının IDsi',
        required=True,
        max_length=20
    )
    reason = discord.ui.TextInput(
        label='Sebep',
        style=discord.TextStyle.paragraph,
        placeholder='Neden banı kaldırıyorsunuz? (İsteğe bağlı)',
        required=False,
        max_length=300
    )

    def __init__(self, moderation_cog):
        super().__init__()
        self.moderation_cog = moderation_cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        raw = (self.user_id_input.value or "").strip()
        if not raw.isdigit():
            return await interaction.followup.send("❌ Geçerli bir kullanıcı ID girin (sadece rakam).", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        reason_val = self.reason.value or "Belirtilmedi"
        user_id = int(raw)
        summary = f"<@{user_id}> kullanıcısının banı kaldırılacak (Sebep: {reason_val})"
        await _show_confirm(interaction, self.moderation_cog, "unban",
                            {"user_id": user_id, "reason": reason_val}, summary)


class SlowmodeModal(discord.ui.Modal, title='Kanal Yavaş Modu'):
    seconds = discord.ui.TextInput(
        label='Bekleme Süresi (Saniye veya "off")',
        style=discord.TextStyle.short,
        placeholder='Örn: 5, 10, 60 veya off',
        required=True,
        max_length=10
    )

    def __init__(self, moderation_cog):
        super().__init__()
        self.moderation_cog = moderation_cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        ctx = await self.moderation_cog._panel_ctx(interaction)
        await self.moderation_cog.slowmode(ctx, seconds=self.seconds.value.strip(), channel=interaction.channel)
        await interaction.followup.send("✅ Yavaş mod güncellendi.", ephemeral=True)


class MemberSelect(discord.ui.UserSelect):
    def __init__(self, action: str, moderation_cog, owner_id=None):
        super().__init__(placeholder=f"İşlem yapılacak üyeyi seçin...", min_values=1, max_values=1)
        self.action_type = action
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id

    async def callback(self, interaction: discord.Interaction):
        member = self.values[0]
        # Modal acma yolu defer edemez (modal ilk yanittir); yetki once kontrol edilir.
        if self.owner_id is not None and interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Bu paneli yalnızca açan kişi kullanabilir.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.response.send_message("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        if not isinstance(member, discord.Member):
            return await interaction.response.send_message("❌ Sadece sunucudaki üyeleri seçebilirsiniz.", ephemeral=True)

        if self.action_type in ["kick", "ban", "softban"]:
            modal = ReasonModal(self.action_type, member, self.moderation_cog)
            await interaction.response.send_modal(modal)
        elif self.action_type == "warns":
            await interaction.response.defer(ephemeral=True)
            embed = await self.moderation_cog._warns_embed(interaction.guild, member)
            await interaction.followup.send(embed=embed, ephemeral=True)
        elif self.action_type == "timeout":
            if member.is_timed_out():
                await interaction.response.defer(ephemeral=True)
                summary = f"{member.mention} kullanıcısının susturması kaldırılacak"
                await _show_confirm(interaction, self.moderation_cog, "untimeout",
                                    {"member": member, "reason": "ModPanel üzerinden kaldırıldı"}, summary)
            else:
                modal = TimeoutModal(member, self.moderation_cog)
                await interaction.response.send_modal(modal)


class MemberSelectView(discord.ui.View):
    def __init__(self, action: str, moderation_cog, owner_id=None):
        super().__init__(timeout=120)
        self.add_item(MemberSelect(action, moderation_cog, owner_id=owner_id))


class ModPanelView(discord.ui.View):
    """Tek giris noktasi `f.modpanel`: buton -> (uye secimi/modal) -> onay -> islem."""

    def __init__(self, moderation_cog, owner_id=None):
        super().__init__(timeout=None)
        self.moderation_cog = moderation_cog
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.owner_id is None:
            return True
        return interaction.user.id == self.owner_id

    async def _open_member_select(self, interaction, action, prompt):
        await interaction.response.defer(ephemeral=True)
        if self.owner_id is not None and interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu paneli yalnızca açan kişi kullanabilir.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        await interaction.followup.send(prompt, view=MemberSelectView(action, self.moderation_cog, owner_id=self.owner_id), ephemeral=True)

    async def _open_modal_checked(self, interaction, modal):
        # Modal ilk yanit olmak zorunda; defer edilemez, yetki modal oncesi kontrol edilir.
        if self.owner_id is not None and interaction.user.id != self.owner_id:
            return await interaction.response.send_message("❌ Bu paneli yalnızca açan kişi kullanabilir.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.response.send_message("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="Kick", style=discord.ButtonStyle.danger, emoji="👢", row=0)
    async def btn_kick(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_member_select(interaction, "kick", "Kimi sunucudan atacaksınız?")

    @discord.ui.button(label="Ban", style=discord.ButtonStyle.danger, emoji="🔨", row=0)
    async def btn_ban(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_member_select(interaction, "ban", "Kimi yasaklayacaksınız?")

    @discord.ui.button(label="Softban", style=discord.ButtonStyle.danger, emoji="🧹", row=0)
    async def btn_softban(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_member_select(interaction, "softban", "Kime softban uygulayacaksınız (Mesajları silinip atılacak)?")

    @discord.ui.button(label="Mute/Unmute", style=discord.ButtonStyle.secondary, emoji="⏱️", row=0)
    async def btn_mute(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_member_select(interaction, "timeout", "Kimi susturacaksınız (veya susturmasını kaldıracaksınız)?")

    @discord.ui.button(label="Unban", style=discord.ButtonStyle.primary, emoji="✅", row=0)
    async def btn_unban(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_modal_checked(interaction, UnbanModal(self.moderation_cog))

    @discord.ui.button(label="Purge", style=discord.ButtonStyle.primary, emoji="🧹", row=1)
    async def btn_purge(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_modal_checked(interaction, PurgeModal(self.moderation_cog))

    @discord.ui.button(label="Nuke", style=discord.ButtonStyle.danger, emoji="☢️", row=1)
    async def btn_nuke(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if self.owner_id is not None and interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu paneli yalnızca açan kişi kullanabilir.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        channel = interaction.channel
        ch_name = getattr(channel, "mention", None) or getattr(channel, "name", "bu kanal")
        await _show_confirm(interaction, self.moderation_cog, "nuke",
                            {"channel": channel}, f"{ch_name} kanalı sıfırlanacak (nuke)")

    @discord.ui.button(label="Lock / Unlock", style=discord.ButtonStyle.secondary, emoji="🔒", row=1)
    async def btn_lock(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        if self.owner_id is not None and interaction.user.id != self.owner_id:
            return await interaction.followup.send("❌ Bu paneli yalnızca açan kişi kullanabilir.", ephemeral=True)
        if not await self.moderation_cog._can_use_panel(interaction):
            return await interaction.followup.send("❌ Bu paneli kullanma yetkiniz yok.", ephemeral=True)
        ctx = await self.moderation_cog._panel_ctx(interaction)
        channel = interaction.channel
        perms = channel.overwrites_for(ctx.guild.default_role)

        if perms.send_messages is False:
            perms.send_messages = None
            await channel.set_permissions(ctx.guild.default_role, overwrite=perms, reason="ModPanel: Unlock")
            await interaction.followup.send("✅ Kanal kilidi açıldı.", ephemeral=True)
        else:
            perms.send_messages = False
            await channel.set_permissions(ctx.guild.default_role, overwrite=perms, reason="ModPanel: Lock")
            await interaction.followup.send("✅ Kanal kilitlendi.", ephemeral=True)

    @discord.ui.button(label="Slowmode", style=discord.ButtonStyle.secondary, emoji="⏳", row=1)
    async def btn_slowmode(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._open_modal_checked(interaction, SlowmodeModal(self.moderation_cog))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Moderation(bot))
