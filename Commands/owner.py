from __future__ import annotations
"""
Commands/owner.py
-----------------
Premium developer / sunucu sahibi komut paketi.

Ban sistemi artık JSON dosyaları yerine SQL tablosu kullanıyor:
  • bot_bans   → global bot yasakları
  • eco_bans   → ekonomi yasakları

Economy coin işlemleri Economy cog'u üzerinden yapılıyor.

Slash göçü: tüm komutlar `hybrid_command` olarak kayıtlıdır; aynı gövde hem
`f.<komut>` hem `/<komut>` yolundan çalışır. Prefix adları ve alias'lar
değiştirilmedi (geriye dönük uyumluluk).
"""

import logging
import os

import discord
from discord import app_commands
from discord.ext import commands

from core.embed import error_embed, standard_embed, success_embed, usage_embed

log = logging.getLogger(__name__)

_EXTRA_ADMINS = os.getenv("EXTRA_ADMIN_IDS", "")
_ALLOWED_IDS: frozenset[int] = frozenset(int(i.strip()) for i in _EXTRA_ADMINS.split(",") if i.strip().isdigit())


async def _send(ctx: commands.Context, ephemeral: bool = True, **kwargs):
    """Defer sonrası yanıt: slash'te followup (görünürlük korunur), prefix'te ctx.send."""
    interaction = getattr(ctx, "interaction", None)
    if interaction is not None:
        return await interaction.followup.send(ephemeral=ephemeral, **kwargs)
    return await ctx.send(**kwargs)


class Owner(commands.Cog):
    category = "Yönetim ve Ayarlar"
    category_emoji = "⚙️"
    """
    Premium developer and server owner command suite.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Yönetim ve Ayarlar"
        self.category_emoji = "⚙️"
        self.bot = bot


    @property
    def db(self):
        return self.bot.db

    # ── Auth check ────────────────────────────────────────────────────────────

    async def cog_check(self, ctx: commands.Context) -> bool:
        if ctx.author.id in _ALLOWED_IDS:
            return True

        owner_env = [o.strip() for o in (os.getenv("OWNER_ID") or "").split(",") if o.strip()]
        if str(ctx.author.id) in owner_env:
            return True

        try:
            if await self.bot.is_owner(ctx.author):
                return True
        except Exception:
            log.exception("Owner cog_check: is_owner() kontrolu basarisiz, yetki reddedildi")

        # Slash yolunda yetki reddi ephemeral embed olarak döner (kanal kirlenmez).
        if getattr(ctx, "interaction", None) is not None:
            await ctx.interaction.response.send_message(
                embed=error_embed(
                    "Yetki Yok",
                    "Bu komutlar yalnızca bot sahipleri tarafından kullanılabilir.",
                    footer="Kumiho • Sahip",
                ),
                ephemeral=True,
            )
            return False

        raise commands.NotOwner("❌ Bu komutlar yalnızca bot sahipleri tarafından kullanılabilir.")

    # ── User resolver ─────────────────────────────────────────────────────────

    async def _resolve_user(self, ctx: commands.Context, target: str) -> tuple[str | None, str]:
        """Resolves mention, ID or username to (user_id_str, display_str)."""
        if not target:
            return None, ""
        cleaned = target.replace("<@", "").replace(">", "").replace("!", "").strip()
        if cleaned.isdigit():
            try:
                u = await self.bot.fetch_user(int(cleaned))
                return cleaned, u.mention
            except Exception:
                return cleaned, f"User (ID: {cleaned})"
        if ctx.guild:
            t_lower = target.lower()
            for m in ctx.guild.members:
                if t_lower in (m.name.lower(), m.display_name.lower()):
                    return str(m.id), m.mention
        return None, ""

    async def _eco_upsert(self, user_id: str, guild_id: str) -> None:
        await self.db.execute(
            "INSERT OR IGNORE INTO economy (user_id, guild_id) VALUES (?, ?)",
            user_id, guild_id,
        )

    # ── Economy Admin Commands ────────────────────────────────────────────────

    @commands.hybrid_command(name="givemoney", aliases=["ecogive", "mint"], description="Bir kullanıcıya ekonomi bakiyesi ekler.")
    @commands.guild_only()
    @app_commands.describe(
        target="Hedef kullanıcı: etiket, ID veya kullanıcı adı",
        amount="Eklenecek miktar (0'dan büyük tam sayı)",
    )
    async def givemoney(self, ctx: commands.Context, target: str = None, amount: int = None) -> None:
        """Bir kullanıcıya ekonomi bakiyesi ekler.

**Kullanım:** `{prefix}givemoney <@user/ID/username> <amount>` • `/givemoney target:<kullanıcı> amount:<miktar>`"""
        await ctx.defer(ephemeral=True)
        if not target or amount is None or amount <= 0:
            return await _send(ctx, embed=usage_embed(
                "/givemoney target:<kullanıcı> amount:<miktar>",
                description="Geçerli bir hedef kullanıcı ve **0'dan büyük** bir miktar girin.",
            ))

        user_id, mention = await self._resolve_user(ctx, target)
        if not user_id:
            return await _send(ctx, embed=error_embed(
                "Kullanıcı Bulunamadı",
                "Belirtilen hedef kullanıcı çözümlenemedi. Etiket, ID veya sunucudaki kullanıcı adını deneyin.",
                footer="Kumiho • /givemoney",
            ))

        eco_cog = self.bot.get_cog("Economy")
        if eco_cog:
            await eco_cog.add_wallet(ctx.guild.id, int(user_id), amount)
        else:
            await self._eco_upsert(user_id, str(ctx.guild.id))
            await self.db.execute(
                "UPDATE economy SET wallet=wallet+? WHERE user_id=? AND guild_id=?",
                amount, user_id, str(ctx.guild.id),
            )

        log.info("givemoney: %s coins → user %s by %s", amount, user_id, ctx.author.id)
        await _send(ctx, embed=standard_embed(
            "💰 Bakiye Eklendi",
            f"{mention} kullanıcısının cüzdanına **{amount:,} coin** eklendi.",
            discord.Color.green(),
            footer="Kumiho • /givemoney",
            fields=[
                ("Kullanıcı", mention, True),
                ("Miktar", f"`+{amount:,}`", True),
                ("Yetkili", ctx.author.mention, True),
            ],
        ))

    @commands.hybrid_command(name="takemoney", aliases=["ecotake"], description="Bir kullanıcıdan ekonomi bakiyesi düşer.")
    @commands.guild_only()
    @app_commands.describe(
        target="Hedef kullanıcı: etiket, ID veya kullanıcı adı",
        amount="Düşülecek miktar (0'dan büyük tam sayı)",
    )
    async def takemoney(self, ctx: commands.Context, target: str = None, amount: int = None) -> None:
        """Bir kullanıcıdan ekonomi bakiyesi düşer.

**Kullanım:** `{prefix}takemoney <@user/ID/username> <amount>` • `/takemoney target:<kullanıcı> amount:<miktar>`"""
        await ctx.defer(ephemeral=True)
        if not target or amount is None or amount <= 0:
            return await _send(ctx, embed=usage_embed(
                "/takemoney target:<kullanıcı> amount:<miktar>",
                description="Geçerli bir hedef kullanıcı ve **0'dan büyük** bir miktar girin.",
            ))

        user_id, mention = await self._resolve_user(ctx, target)
        if not user_id:
            return await _send(ctx, embed=error_embed(
                "Kullanıcı Bulunamadı",
                "Belirtilen hedef kullanıcı çözümlenemedi. Etiket, ID veya sunucudaki kullanıcı adını deneyin.",
                footer="Kumiho • /takemoney",
            ))

        await self._eco_upsert(user_id, str(ctx.guild.id))
        await self.db.execute(
            "UPDATE economy SET wallet=MAX(0, wallet-?) WHERE user_id=? AND guild_id=?",
            amount, user_id, str(ctx.guild.id),
        )
        log.info("takemoney: %s coins ← user %s by %s", amount, user_id, ctx.author.id)
        await _send(ctx, embed=standard_embed(
            "💸 Bakiye Düşüldü",
            f"{mention} kullanıcısından en fazla **{amount:,} coin** düşüldü.",
            discord.Color.orange(),
            footer="Kumiho • /takemoney",
            fields=[
                ("Kullanıcı", mention, True),
                ("Miktar", f"`-{amount:,}` (en fazla)", True),
                ("Yetkili", ctx.author.mention, True),
            ],
        ))

    # ── Bot-wide Ban Commands (SQL) ───────────────────────────────────────────

    @commands.hybrid_command(name="ecoban", aliases=["economyban"], description="Kullanıcıyı ekonomi sisteminden yasaklar.")
    @commands.guild_only()
    @app_commands.describe(target="Yasaklanacak kullanıcı: etiket, ID veya kullanıcı adı")
    async def ecoban(self, ctx: commands.Context, target: str = None) -> None:
        """Kullanıcıyı ekonomi sisteminden yasaklar.

**Kullanım:** `{prefix}ecoban <@user/ID/username>` • `/ecoban target:<kullanıcı>`"""
        await ctx.defer(ephemeral=True)
        if not target:
            return await _send(ctx, embed=usage_embed(
                "/ecoban target:<kullanıcı>",
                description="Yasaklanacak kullanıcıyı etiket, ID veya kullanıcı adıyla belirtin.",
            ))
        user_id, mention = await self._resolve_user(ctx, target)
        if not user_id:
            return await _send(ctx, embed=error_embed(
                "Kullanıcı Bulunamadı",
                "Belirtilen hedef kullanıcı çözümlenemedi.",
                footer="Kumiho • /ecoban",
            ))

        await self._ensure_ban_tables()
        await self.db.execute(
            "INSERT OR IGNORE INTO eco_bans (user_id) VALUES (?)", user_id
        )
        log.info("ecoban: user %s banned by %s", user_id, ctx.author.id)
        await _send(ctx, embed=standard_embed(
            "⛔ Ekonomi Yasağı",
            f"{mention} kullanıcısı ekonomi sisteminden yasaklandı.",
            discord.Color.red(),
            footer="Kumiho • /ecoban",
            fields=[
                ("Kullanıcı", mention, True),
                ("Yetkili", ctx.author.mention, True),
            ],
        ))

    @commands.hybrid_command(name="ecounban", aliases=["economyunban"], description="Kullanıcının ekonomi yasağını kaldırır.")
    @commands.guild_only()
    @app_commands.describe(target="Yasağı kaldırılacak kullanıcı: etiket, ID veya kullanıcı adı")
    async def ecounban(self, ctx: commands.Context, target: str = None) -> None:
        """Kullanıcının ekonomi yasağını kaldırır.

**Kullanım:** `{prefix}ecounban <@user/ID/username>` • `/ecounban target:<kullanıcı>`"""
        await ctx.defer(ephemeral=True)
        if not target:
            return await _send(ctx, embed=usage_embed(
                "/ecounban target:<kullanıcı>",
                description="Yasağı kaldırılacak kullanıcıyı etiket, ID veya kullanıcı adıyla belirtin.",
            ))
        user_id, mention = await self._resolve_user(ctx, target)
        if not user_id:
            return await _send(ctx, embed=error_embed(
                "Kullanıcı Bulunamadı",
                "Belirtilen hedef kullanıcı çözümlenemedi.",
                footer="Kumiho • /ecounban",
            ))

        await self._ensure_ban_tables()
        await self.db.execute("DELETE FROM eco_bans WHERE user_id=?", user_id)
        log.info("ecounban: user %s unbanned by %s", user_id, ctx.author.id)
        await _send(ctx, embed=standard_embed(
            "✅ Ekonomi Yasağı Kaldırıldı",
            f"{mention} kullanıcısının ekonomi yasağı kaldırıldı.",
            discord.Color.green(),
            footer="Kumiho • /ecounban",
            fields=[
                ("Kullanıcı", mention, True),
                ("Yetkili", ctx.author.mention, True),
            ],
        ))

    @commands.hybrid_command(name="botban", aliases=["banbot"], description="Kullanıcıyı botu kullanmaktan yasaklar.")
    @commands.guild_only()
    @app_commands.describe(target="Yasaklanacak kullanıcı: etiket, ID veya kullanıcı adı")
    async def botban(self, ctx: commands.Context, target: str = None) -> None:
        """Kullanıcıyı botu kullanmaktan yasaklar.

**Kullanım:** `{prefix}botban <@user/ID/username>` • `/botban target:<kullanıcı>`"""
        await ctx.defer(ephemeral=True)
        if not target:
            return await _send(ctx, embed=usage_embed(
                "/botban target:<kullanıcı>",
                description="Yasaklanacak kullanıcıyı etiket, ID veya kullanıcı adıyla belirtin.",
            ))
        user_id, mention = await self._resolve_user(ctx, target)
        if not user_id:
            return await _send(ctx, embed=error_embed(
                "Kullanıcı Bulunamadı",
                "Belirtilen hedef kullanıcı çözümlenemedi.",
                footer="Kumiho • /botban",
            ))

        await self._ensure_ban_tables()
        await self.db.execute(
            "INSERT OR IGNORE INTO bot_bans (user_id) VALUES (?)", user_id
        )
        log.info("botban: user %s banned by %s", user_id, ctx.author.id)
        await _send(ctx, embed=standard_embed(
            "⛔ Bot Yasağı",
            f"{mention} kullanıcısı botu kullanamaz duruma getirildi.",
            discord.Color.red(),
            footer="Kumiho • /botban",
            fields=[
                ("Kullanıcı", mention, True),
                ("Yetkili", ctx.author.mention, True),
            ],
        ))

    @commands.hybrid_command(name="botunban", aliases=["unbanbot"], description="Kullanıcının bot yasağını kaldırır.")
    @commands.guild_only()
    @app_commands.describe(target="Yasağı kaldırılacak kullanıcı: etiket, ID veya kullanıcı adı")
    async def botunban(self, ctx: commands.Context, target: str = None) -> None:
        """Kullanıcının bot yasağını kaldırır.

**Kullanım:** `{prefix}botunban <@user/ID/username>` • `/botunban target:<kullanıcı>`"""
        await ctx.defer(ephemeral=True)
        if not target:
            return await _send(ctx, embed=usage_embed(
                "/botunban target:<kullanıcı>",
                description="Yasağı kaldırılacak kullanıcıyı etiket, ID veya kullanıcı adıyla belirtin.",
            ))
        user_id, mention = await self._resolve_user(ctx, target)
        if not user_id:
            return await _send(ctx, embed=error_embed(
                "Kullanıcı Bulunamadı",
                "Belirtilen hedef kullanıcı çözümlenemedi.",
                footer="Kumiho • /botunban",
            ))

        await self._ensure_ban_tables()
        await self.db.execute("DELETE FROM bot_bans WHERE user_id=?", user_id)
        log.info("botunban: user %s unbanned by %s", user_id, ctx.author.id)
        await _send(ctx, embed=standard_embed(
            "✅ Bot Yasağı Kaldırıldı",
            f"{mention} kullanıcısının bot yasağı kaldırıldı.",
            discord.Color.green(),
            footer="Kumiho • /botunban",
            fields=[
                ("Kullanıcı", mention, True),
                ("Yetkili", ctx.author.mention, True),
            ],
        ))

    # ── Slash sync ────────────────────────────────────────────────────────────

    @commands.hybrid_command(name="sync", description="Slash komutlarını bu sunucuya senkronize eder.")
    @commands.is_owner()
    @commands.guild_only()
    async def sync_tree(self, ctx: commands.Context) -> None:
        """Slash komutlarını bu sunucuya senkronize eder.

**Kullanım:** `{prefix}sync` • `/sync`"""
        await ctx.defer(ephemeral=True)
        try:
            # Sadece bu sunucuya anında senkronize et (hemen çalışması için)
            before = len(ctx.bot.tree.get_commands())
            # FINAL-3: global 100 limiti nedeniyle guild kapsamındaki taşma
            # komutları copy_global_to öncesi kaldırılır, sonrası geri eklenir.
            _overflow = list(getattr(ctx.bot, "_slash_overflow", []) or [])
            for _cmd in _overflow:
                try:
                    ctx.bot.tree.remove_command(_cmd.name, guild=ctx.guild)
                except Exception:
                    pass
            ctx.bot.tree.copy_global_to(guild=ctx.guild)
            for _cmd in _overflow:
                try:
                    ctx.bot.tree.add_command(_cmd, guilds=[discord.Object(id=ctx.guild.id)], override=True)
                except Exception:
                    log.exception("Guild taşma komutu geri eklenemedi: /%s", _cmd.name)
            synced = await ctx.bot.tree.sync(guild=ctx.guild)
        except Exception:
            log.exception("Sync failed")
            return await _send(ctx, embed=error_embed(
                "Senkronizasyon Hatası",
                "Slash komutları senkronize edilemedi. Ayrıntılar loglara yazıldı.",
                footer="Kumiho • /sync",
            ))

        await _send(ctx, embed=success_embed(
            "Slash Komutları Senkronize Edildi",
            f"**{len(synced)}** komut bu sunucuda anında geçerli.",
            footer="Kumiho • /sync",
            fields=[
                ("Sunucu", f"`{ctx.guild.name}`", True),
                ("Küresel Komut", f"`{before}`", True),
                ("Senkronize", f"`{len(synced)}`", True),
            ],
        ))

    async def _ensure_ban_tables(self) -> None:
        await self.db.user_db.executescript("""
        CREATE TABLE IF NOT EXISTS bot_bans (
            user_id TEXT PRIMARY KEY
        );
        CREATE TABLE IF NOT EXISTS eco_bans (
            user_id TEXT PRIMARY KEY
        );
        """)
        await self.db.user_db.commit()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Owner(bot))
