from __future__ import annotations
"""
Commands/automod.py
-------------------
Sunucu bazlı otomatik moderasyon: antilink, antispam, antiprofanity, antizalgo.

Veri depolama: Data/automod.json (sunucu ayarları JSON'da kalır —
 bu bir yapılandırma dosyasıdır, SQL'e taşınmaz.)
Spam geçmişi bellekte tutulur (self.spam_history), bot restart'ta sıfırlanır.

Slash göçü: yönetim komutları `hybrid_group`/`hybrid_command` olarak kayıtlıdır;
aynı gövdeler `f.automod ...` ve `/automod ...` yollarından çalışır. Prefix
adları ve alias'lar korunmuştur.
"""

from core.checks import evaluate_kumiho_permissions, kumiho_check
from core.embed import EmbedBuilder, bot_thumbnail, standard_embed, usage_embed
import datetime
import logging
import re
import time
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands, tasks

from core.utils import json_load, json_save

log = logging.getLogger(__name__)

DB_FILE = Path("Data/automod.json")
_DEFAULT = lambda: {"antilink": {}, "antispam": {}, "antiprofanity": {}, "whitelist": {}, "log_channels": {}, "ignored_roles": {}}

_AUTOMOD_COLOR = discord.Color.orange()
_TOGGLE_CHOICES = [
    app_commands.Choice(name="Aç", value="enable"),
    app_commands.Choice(name="Kapat", value="disable"),
]


def _load() -> dict:
    data = json_load(DB_FILE)
    for key in ("antilink", "antispam", "antiprofanity", "antizalgo", "whitelist", "log_channels", "ignored_roles"):
        data.setdefault(key, {})
    return data


async def _send(ctx: commands.Context, ephemeral: bool = True, **kwargs):
    """Defer sonrası yanıt: slash'te followup (görünürlük korunur), prefix'te ctx.send."""
    interaction = getattr(ctx, "interaction", None)
    if interaction is not None:
        return await interaction.followup.send(ephemeral=ephemeral, **kwargs)
    return await ctx.send(**kwargs)


class AutoMod(commands.Cog):
    category = "Moderasyon"
    category_emoji = "🛡️"
    """
    State-of-the-art server-scoped auto-moderation spam, link, and profanity filtering.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Moderasyon"
        self.category_emoji = "🛡️"
        self.bot = bot
        self.spam_history: dict[str, dict[str, list[float]]] = {}

        self.invite_regex = re.compile(
            r"(discord\.gg|discord\.com/invite|discordapp\.com/invite)/[a-zA-Z0-9\-]+",
            re.IGNORECASE,
        )
        self.link_regex = re.compile(
            r"https?://[a-zA-Z0-9\-\.]+\.[a-zA-Z]{2,}", re.IGNORECASE
        )
        self.bad_words = [
            "fuck", "shit", "bitch", "bastard", "asshole", "cunt", "dick",
        ]

    async def cog_load(self):
        self.cleanup_spam_history.start()

    async def cog_unload(self):
        self.cleanup_spam_history.cancel()

    @tasks.loop(minutes=5)
    async def cleanup_spam_history(self):
        now = time.time()
        for g_id, users in list(self.spam_history.items()):
            for u_id, times in list(users.items()):
                self.spam_history[g_id][u_id] = [t for t in times if now - t <= 4.0]
                if not self.spam_history[g_id][u_id]:
                    del self.spam_history[g_id][u_id]
            if not self.spam_history[g_id]:
                del self.spam_history[g_id]

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if before.content == after.content:
            return
        await self.on_message(after)

    async def _send_log(self, guild: discord.Guild, data: dict, embed: discord.Embed):
        g_id = str(guild.id)
        if g_id in data.get("log_channels", {}):
            channel_id = data["log_channels"][g_id]
            channel = guild.get_channel(int(channel_id))
            if channel:
                try:
                    await channel.send(embed=embed)
                except Exception:
                    log.exception(
                        "AutoMod log kanalına gönderilemedi (guild=%s channel=%s)",
                        guild.id, channel_id,
                    )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return
        # Staff is exempt
        if message.author.guild_permissions.manage_messages:
            return

        data = _load()
        g_id = str(message.guild.id)
        u_id = str(message.author.id)
        
        # Check ignored roles
        if g_id in data.get("ignored_roles", {}):
            ignored_role_id = data["ignored_roles"][g_id]
            if any(str(r.id) == str(ignored_role_id) for r in message.author.roles):
                return

        # ── 1. ANTISPAM ──────────────────────────────────────────────
        if data["antispam"].get(g_id, False):
            now = time.time()
            self.spam_history.setdefault(g_id, {}).setdefault(u_id, [])
            self.spam_history[g_id][u_id].append(now)
            self.spam_history[g_id][u_id] = [
                t for t in self.spam_history[g_id][u_id] if now - t <= 4.0
            ]
            if len(self.spam_history[g_id][u_id]) >= 5:
                try:
                    await message.delete()
                except Exception:
                    log.exception(
                        "AutoMod spam mesajı silinemedi (guild=%s user=%s message=%s)",
                        g_id, u_id, message.id,
                    )
                try:
                    await message.author.timeout(
                        datetime.timedelta(minutes=10), reason="AutoMod: Spam"
                    )
                    await message.channel.send(
                        f"❌ {message.author.mention} has been muted for 10 minutes due to spamming."
                    )
                    embed = discord.Embed(
                        title="🛡️ AutoMod: Spam Algılandı",
                        description=f"**Kullanıcı:** {message.author.mention}\n**Eylem:** 10 Dakika Susturma",
                        color=discord.Color.red()
                    )
                    await self._send_log(message.guild, data, embed)
                except Exception:
                    await message.channel.send(
                        f"❌ {message.author.mention}, please stop spamming!"
                    )
                return

        # ── 2. ANTILINK ──────────────────────────────────────────────
        if data["antilink"].get(g_id, False):
            content = message.content
            has_link = self.link_regex.search(content) or self.invite_regex.search(content)
            if has_link:
                whitelisted = False
                if not self.invite_regex.search(content):
                    m = self.link_regex.search(content)
                    if m:
                        domain = (
                            m.group(0)
                            .replace("http://", "")
                            .replace("https://", "")
                            .split("/")[0]
                            .lower()
                        )
                        for wd in data["whitelist"].get(g_id, []):
                            if wd in domain:
                                whitelisted = True
                                break
                if not whitelisted:
                    try:
                        await message.delete()
                        await message.channel.send(
                            f"❌ {message.author.mention}, links/invites are not allowed!",
                            delete_after=5,
                        )
                        embed = discord.Embed(
                            title="🔗 AutoMod: Link/Reklam Algılandı",
                            description=f"**Kullanıcı:** {message.author.mention}\n**Kanal:** {message.channel.mention}\n**İçerik:** `{content}`",
                            color=discord.Color.red()
                        )
                        await self._send_log(message.guild, data, embed)
                    except Exception:
                        log.exception("AutoMod antilink işlemi başarısız (guild=%s user=%s message=%s)",
                            g_id, u_id, message.id,
                        )
                    return

        # ── 3. ANTIPROFANITY ─────────────────────────────────────────
        if data["antiprofanity"].get(g_id, False):
            content_lower = message.content.lower()
            clean_content = re.sub(r'[\W_]+', '', content_lower)
            word = next((w for w in self.bad_words if w in clean_content), None)
            if word:
                try:
                    await message.delete()
                    await message.channel.send(
                        f"❌ {message.author.mention}, please watch your language!",
                        delete_after=5,
                    )
                    embed = discord.Embed(
                        title="🤬 AutoMod: Küfür/Kötü Söz Algılandı",
                        description=f"**Kullanıcı:** {message.author.mention}\n**Kanal:** {message.channel.mention}\n**Kelime:** `{word}`",
                        color=discord.Color.red()
                    )
                    await self._send_log(message.guild, data, embed)
                except Exception:
                    log.exception("AutoMod antiprofantity işlemi başarısız (guild=%s user=%s message=%s)",
                        g_id, u_id, message.id,
                    )
                return

        # ── 4. ANTIZALGO ─────────────────────────────────────────────
        if data.get("antizalgo", {}).get(g_id, False):
            if re.search(r'[\u0300-\u036f]{4,}', message.content):
                try:
                    await message.delete()
                    await message.channel.send(
                        f"❌ {message.author.mention}, zalgo text is not allowed!",
                        delete_after=5,
                    )
                    embed = discord.Embed(
                        title="⚠️ AutoMod: Zalgo Algılandı",
                        description=f"**Kullanıcı:** {message.author.mention}\n**Kanal:** {message.channel.mention}",
                        color=discord.Color.red()
                    )
                    await self._send_log(message.guild, data, embed)
                except Exception:
                    log.exception("AutoMod antizalgo işlemi başarısız (guild=%s user=%s message=%s)",
                        g_id, u_id, message.id,
                    )
                return

    # ── Admin commands ────────────────────────────────────────────────

    @commands.hybrid_group(name="automod", invoke_without_command=True, description="Otomatik moderasyon filtrelerini yönetir.")
    @commands.guild_only()
    @kumiho_check("owner")
    async def automod_group(self, ctx: commands.Context) -> None:
        """Oto-moderasyon kurulum panelini açar.

**Kullanım:** `{prefix}automod` • `/automod <alt komut>`"""
        await ctx.defer(ephemeral=True)
        from Commands.administration.setup import AutoModSetupView
        embed = standard_embed(
            "🤖 Oto-Moderasyon Kurulumu",
            "**Oto-Moderasyon Sistemleri Ayarları**\n"
            "Antispam, antilink, küfür ve zalgo korumasını buradan tek panelden açıp kapatabilirsiniz.",
            _AUTOMOD_COLOR,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • /automod",
            fields=[
                ("Alt Komutlar",
                 "`/automod antilink` · `/automod antispam` · `/automod antiprofanity` · "
                 "`/automod antizalgo` · `/automod whitelist`", False),
            ],
        )
        await _send(ctx, embed=embed, view=AutoModSetupView(self.bot))

    async def _toggle(self, ctx: commands.Context, key: str, action: str, label: str) -> None:
        if not action or action.lower() not in ("enable", "disable"):
            return await _send(ctx, embed=usage_embed(
                f"/automod {key} action:<aç|kapat>",
                description=f"**{label}** için `action` değeri `enable` (aç) veya `disable` (kapat) olmalıdır.",
            ))
        data = _load()
        state = action.lower() == "enable"
        data[key][str(ctx.guild.id)] = state
        json_save(DB_FILE, data)
        await _send(ctx, embed=standard_embed(
            "🛡️ AutoMod Güncellendi",
            f"**{label}** filtresi **{'aktif' if state else 'devre dışı'}** bırakıldı.",
            discord.Color.green() if state else discord.Color.red(),
            footer=f"Kumiho • /automod {key}",
            fields=[
                ("Filtre", key, True),
                ("Durum", "`Aktif`" if state else "`Devre Dışı`", True),
                ("Sunucu", f"`{ctx.guild.name}`", True),
            ],
        ))

    @automod_group.command(name="antilink", description="Anti-link filtresini açar veya kapatır.")
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action="Filtre durumu: Aç veya Kapat")
    async def automod_antilink(self, ctx: commands.Context, action: str = None) -> None:
        """Anti-link filtresini açar veya kapatır.

URL ve Discord davetlerini engeller; izin verilen alan adlarını `{prefix}automod whitelist add` ile ekleyin.

**Kullanım:** `{prefix}automod antilink <enable|disable>` • `/automod antilink action:<Aç|Kapat>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle(ctx, "antilink", action, "Anti-Link")

    @automod_group.command(name="antispam", description="Anti-spam filtresini açar veya kapatır.")
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action="Filtre durumu: Aç veya Kapat")
    async def automod_antispam(self, ctx: commands.Context, action: str = None) -> None:
        """Anti-spam filtresini açar veya kapatır.

Hızlı ardışık mesajları siler ve spam yapan kullanıcıyı geçici olarak susturur.

**Kullanım:** `{prefix}automod antispam <enable|disable>` • `/automod antispam action:<Aç|Kapat>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle(ctx, "antispam", action, "Anti-Spam")

    @automod_group.command(name="antiprofanity", description="Küfür filtresini açar veya kapatır.")
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action="Filtre durumu: Aç veya Kapat")
    async def automod_antiprofanity(self, ctx: commands.Context, action: str = None) -> None:
        """Küfür filtresini açar veya kapatır.

Uygunsuz sözcük içeren mesajları siler ve loglar.

**Kullanım:** `{prefix}automod antiprofanity <enable|disable>` • `/automod antiprofanity action:<Aç|Kapat>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle(ctx, "antiprofanity", action, "Küfür")

    @automod_group.command(name="antizalgo", description="Zalgo (bozuk karakter) filtresini açar veya kapatır.")
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action="Filtre durumu: Aç veya Kapat")
    async def automod_antizalgo(self, ctx: commands.Context, action: str = None) -> None:
        """Zalgo (bozuk karakter) filtresini açar veya kapatır.

Aşırı birleşik karakter içeren (bozuk görünen) mesajları engeller.

**Kullanım:** `{prefix}automod antizalgo <enable|disable>` • `/automod antizalgo action:<Aç|Kapat>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle(ctx, "antizalgo", action, "Zalgo")

    @automod_group.group(name="whitelist", invoke_without_command=True, description="Bağlantı beyaz listesini yönetir.")
    @kumiho_check("owner")
    async def whitelist_group(self, ctx: commands.Context) -> None:
        """Bağlantı beyaz listesini yönetir.

**Kullanım:** `{prefix}automod whitelist <add|remove> <domain>` • `/automod whitelist add|remove domain:<alan>`"""
        await ctx.defer(ephemeral=True)
        await _send(ctx, embed=standard_embed(
            "ℹ️ Bağlantı Beyaz Listesi",
            "Anti-link filtresinden muaf tutulacak alan adlarını yönetin.",
            _AUTOMOD_COLOR,
            footer="Kumiho • /automod whitelist",
            fields=[
                ("Ekle", "`/automod whitelist add domain:<alan>`", False),
                ("Kaldır", "`/automod whitelist remove domain:<alan>`", False),
                ("Örnek", "`google.com`", False),
            ],
        ))

    @whitelist_group.command(name="add", description="Beyaz listeye bir alan adı ekler.")
    @kumiho_check("owner")
    @app_commands.describe(domain="İzin verilecek alan adı (örn. google.com)")
    async def whitelist_add(self, ctx: commands.Context, domain: str = None) -> None:
        """Beyaz listeye bir alan adı ekler.

Bu alan adını içeren bağlantılar anti-link filtresi tarafından silinmez.

**Kullanım:** `{prefix}automod whitelist add <domain>` • `/automod whitelist add domain:<alan>`"""
        await ctx.defer(ephemeral=True)
        if not domain:
            return await _send(ctx, embed=usage_embed(
                "/automod whitelist add domain:<alan>",
                description="Beyaz listeye eklenecek alan adını girin. Örnek: `google.com`",
            ))
        data = _load()
        g_id = str(ctx.guild.id)
        domain = domain.lower().strip()
        data["whitelist"].setdefault(g_id, [])
        if domain not in data["whitelist"][g_id]:
            data["whitelist"][g_id].append(domain)
            json_save(DB_FILE, data)
            await _send(ctx, embed=standard_embed(
                "✅ Beyaz Listeye Eklendi",
                f"`{domain}` adresi beyaz listeye eklendi; anti-link filtresi bu alan adını engellemeyecek.",
                discord.Color.green(),
                footer="Kumiho • /automod whitelist add",
                fields=[("Alan Adı", f"`{domain}`", True), ("Sunucu", f"`{ctx.guild.name}`", True)],
            ))
        else:
            await _send(ctx, embed=standard_embed(
                "❌ Zaten Mevcut",
                f"`{domain}` adresi zaten beyaz listede bulunuyor.",
                discord.Color.red(),
                footer="Kumiho • /automod whitelist add",
            ))

    @whitelist_group.command(name="remove", description="Beyaz listeden bir alan adı kaldırır.")
    @kumiho_check("owner")
    @app_commands.describe(domain="Kaldırılacak alan adı (örn. google.com)")
    async def whitelist_remove(self, ctx: commands.Context, domain: str = None) -> None:
        """Beyaz listeden bir alan adı kaldırır.

Kaldırılan alan adı anti-link filtresi tarafından yeniden engellenir.

**Kullanım:** `{prefix}automod whitelist remove <domain>` • `/automod whitelist remove domain:<alan>`"""
        await ctx.defer(ephemeral=True)
        if not domain:
            return await _send(ctx, embed=usage_embed(
                "/automod whitelist remove domain:<alan>",
                description="Beyaz listeden kaldırılacak alan adını girin. Örnek: `google.com`",
            ))
        data = _load()
        g_id = str(ctx.guild.id)
        domain = domain.lower().strip()
        if g_id in data["whitelist"] and domain in data["whitelist"][g_id]:
            data["whitelist"][g_id].remove(domain)
            json_save(DB_FILE, data)
            await _send(ctx, embed=standard_embed(
                "✅ Beyaz Listeden Kaldırıldı",
                f"`{domain}` adresi beyaz listeden çıkarıldı; anti-link filtresi bu alan adını yeniden engelleyecek.",
                discord.Color.green(),
                footer="Kumiho • /automod whitelist remove",
                fields=[("Alan Adı", f"`{domain}`", True), ("Sunucu", f"`{ctx.guild.name}`", True)],
            ))
        else:
            await _send(ctx, embed=standard_embed(
                "❌ Bulunamadı",
                f"`{domain}` adresi beyaz listede bulunmuyor.",
                discord.Color.red(),
                footer="Kumiho • /automod whitelist remove",
            ))

    @commands.command(name="whitelistpanel")
    @commands.guild_only()
    @kumiho_check("owner")
    async def whitelist_panel(self, ctx: commands.Context) -> None:
        """Beyaz liste alan adlarını panelden (buton/modal/seçim) yönetir.

        Alan adını yazmak yerine Ekle butonuyla modal açılır, Kaldır butonuyla
        listeden seçim yapılır. Yalnız prefix komutudur; slash düğümü eklemez.

**Kullanım:** `{prefix}whitelistpanel`"""
        await ctx.defer(ephemeral=True)
        data = _load()
        domains = list(data.get("whitelist", {}).get(str(ctx.guild.id), []) or [])
        liste = "\n".join(f"`{d}`" for d in domains[:25]) or "_(liste boş)_"
        embed = _whitelist_panel_embed(
            "🛡️ AutoMod Beyaz Liste Paneli",
            "Anti-link filtresinden muaf tutulacak alan adlarını buradan yönetin: "
            "**Ekle** ile modal açılır, **Kaldır** ile listeden seçip onaylarsınız.\n"
            f"Alan adı yazmanız gerekmez; seçim listeden yapılır.",
            _AUTOMOD_COLOR,
            fields=[("Mevcut Alan Adları", liste, False)],
        )
        await _send(
            ctx,
            embed=embed,
            view=AutoModWhitelistPanelView(self.bot, ctx.author.id, ctx.guild.id),
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AutoMod(bot))


# ── UX-N: AutoMod whitelist domain paneli (prefix-only, dosya sonu) ─────────
# Slash düğümü eklemez (+0): giriş düz `@commands.command`'dir (hybrid değil);
# buton/modal/seçim görünümleri bu bloktadır. AutoModSetupView rol
# whitelist'ine dokunulmaz; yazma yolu `whitelist_add`/`whitelist_remove`
# ile aynı `_load()`/`json_save(DB_FILE, data)` yolunu kullanır.

_DOMAIN_RE = re.compile(
    r"^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$"
)
_PANEL_TIMEOUT = 180


def _whitelist_panel_embed(title, description, color, bot=None, fields=None):
    builder = EmbedBuilder(title=title, description=description, color=color)
    for name, value, inline in fields or []:
        builder.add_field(name, value, inline=inline)
    thumb = bot_thumbnail(bot) if bot is not None else None
    if isinstance(thumb, str) and thumb:
        builder.set_thumbnail(thumb)
    return builder.set_footer("Kumiho • AutoMod Beyaz Liste").set_timestamp().build()


def _normalize_whitelist_domain(raw) -> str | None:
    """Modal girdisini doğrulayıp normalize eder; geçersizse None döner.

    `https://www.google.com/sayfa` gibi girdilerde şema/yol atılır,
    alan adı küçük harfe çevrilip sonda kalan nokta temizlenir. Boşluk,
    yıldız veya etiketsiz biçimler reddedilir.
    """
    if raw is None:
        return None
    value = str(raw).strip().lower()
    if not value or any(ch.isspace() for ch in value):
        return None
    for scheme in ("https://", "http://"):
        if value.startswith(scheme):
            value = value[len(scheme):]
            break
    value = value.split("/")[0].split("?")[0].split("#")[0].split(":")[0].rstrip(".")
    if not value or ".." in value or "*" in value:
        return None
    if not _DOMAIN_RE.match(value):
        return None
    return value


async def _panel_can_manage(interaction, owner_id: int) -> bool:
    """Panel kapısı: önce paneli açan kullanıcı, sonra kumiho owner kapısı."""
    if getattr(getattr(interaction, "user", None), "id", None) != owner_id:
        return False
    try:
        return bool(await evaluate_kumiho_permissions(interaction, "automod", "owner"))
    except Exception:
        return False


def _whitelist_domains(guild_id) -> list:
    data = _load()
    return list(data.get("whitelist", {}).get(str(guild_id), []) or [])


class _WhitelistDomainModal(discord.ui.Modal, title="Beyaz Listeye Alan Adı Ekle"):
    domain_input = discord.ui.TextInput(
        label="Alan adı",
        placeholder="örn. google.com",
        required=True,
        max_length=253,
    )

    def __init__(self, bot, owner_id: int, guild_id) -> None:
        super().__init__(timeout=_PANEL_TIMEOUT)
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = guild_id

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if not await _panel_can_manage(interaction, self.owner_id):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    "❌ Yetkisiz",
                    "Bu paneli yalnızca komutu çalıştıran yetkili kullanıcı kullanabilir.",
                    discord.Color.red(), bot=self.bot),
                ephemeral=True)
        domain = _normalize_whitelist_domain(self.domain_input.value)
        if domain is None:
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    "❌ Geçersiz Alan Adı",
                    "Geçerli bir alan adı girin; örnek: `google.com`. "
                    "Boşluk, yıldız veya eksik uzantı kabul edilmez.",
                    discord.Color.red(), bot=self.bot),
                ephemeral=True)
        data = _load()
        g_id = str(self.guild_id)
        data["whitelist"].setdefault(g_id, [])
        if domain in data["whitelist"][g_id]:
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    "❌ Zaten Mevcut",
                    f"`{domain}` adresi zaten beyaz listede bulunuyor.",
                    discord.Color.red(), bot=self.bot),
                ephemeral=True)
        data["whitelist"][g_id].append(domain)
        json_save(DB_FILE, data)
        await interaction.followup.send(
            embed=_whitelist_panel_embed(
                "✅ Beyaz Listeye Eklendi",
                f"`{domain}` adresi beyaz listeye eklendi; anti-link filtresi "
                "bu alan adını engellemeyecek.",
                discord.Color.green(), bot=self.bot,
                fields=[("Alan Adı", f"`{domain}`", True)]),
            ephemeral=True)


class _WhitelistRemoveSelect(discord.ui.Select):
    def __init__(self, bot, owner_id: int, guild_id, domains: list) -> None:
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = guild_id
        options = [
            discord.SelectOption(label=str(d)[:100], value=str(d)[:100])
            for d in domains[:25]
        ]
        super().__init__(
            placeholder="Kaldırılacak alan adını seçin",
            min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if not await _panel_can_manage(interaction, self.owner_id):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    "❌ Yetkisiz",
                    "Bu paneli yalnızca komutu çalıştıran yetkili kullanıcı kullanabilir.",
                    discord.Color.red(), bot=self.bot),
                ephemeral=True)
        domain = self.values[0] if self.values else None
        if domain is None or domain not in _whitelist_domains(self.guild_id):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    "❌ Bulunamadı",
                    "Seçilen alan adı beyaz listede bulunamadı; liste güncellenmiş olabilir.",
                    discord.Color.red(), bot=self.bot),
                ephemeral=True)
        await interaction.followup.send(
            embed=_whitelist_panel_embed(
                "⚠️ Kaldırma Onayı",
                f"`{domain}` adresi beyaz listeden kaldırılacak; anti-link "
                "filtresi bu alan adını yeniden engelleyecek. Onaylıyor musunuz?",
                discord.Color.orange(), bot=self.bot),
            view=_WhitelistRemoveConfirmView(self.bot, self.owner_id, self.guild_id, domain),
            ephemeral=True)
        if self.view is not None:
            self.view.stop()


class _WhitelistRemoveConfirmView(discord.ui.View):
    def __init__(self, bot, owner_id: int, guild_id, domain: str) -> None:
        super().__init__(timeout=_PANEL_TIMEOUT)
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = guild_id
        self.domain = domain
        self._finished = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    def _finish(self) -> None:
        self._finished = True
        for child in self.children:
            child.disabled = True
        self.stop()

    @discord.ui.button(label="Onayla", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._finished:
            return
        if not await _panel_can_manage(interaction, self.owner_id):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    "❌ Yetkisiz",
                    "Bu paneli yalnızca komutu çalıştıran yetkili kullanıcı kullanabilir.",
                    discord.Color.red(), bot=self.bot),
                ephemeral=True)
        data = _load()
        g_id = str(self.guild_id)
        if self.domain not in data.get("whitelist", {}).get(g_id, []):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    "❌ Bulunamadı",
                    f"`{self.domain}` adresi beyaz listede bulunmuyor.",
                    discord.Color.red(), bot=self.bot),
                ephemeral=True)
        data["whitelist"][g_id].remove(self.domain)
        json_save(DB_FILE, data)
        self._finish()
        await interaction.followup.send(
            embed=_whitelist_panel_embed(
                "✅ Beyaz Listeden Kaldırıldı",
                f"`{self.domain}` adresi beyaz listeden çıkarıldı; anti-link "
                "filtresi bu alan adını yeniden engelleyecek.",
                discord.Color.green(), bot=self.bot,
                fields=[("Alan Adı", f"`{self.domain}`", True)]),
            ephemeral=True)

    @discord.ui.button(label="Vazgeç", style=discord.ButtonStyle.secondary, emoji="↩️")
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._finished:
            return
        self._finish()
        await interaction.followup.send(
            embed=_whitelist_panel_embed(
                "↩️ İptal Edildi",
                f"`{self.domain}` beyaz listede kalmaya devam ediyor.",
                discord.Color.orange(), bot=self.bot),
            ephemeral=True)


class AutoModWhitelistPanelView(discord.ui.View):
    """Ekle (modal) / Kaldır (seçim + onay) butonlarını taşıyan giriş paneli."""

    def __init__(self, bot, owner_id: int, guild_id) -> None:
        super().__init__(timeout=_PANEL_TIMEOUT)
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = guild_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="Ekle", style=discord.ButtonStyle.green, emoji="➕")
    async def btn_add(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        # Modal açan butonda ilk yanıt send_modal olmalıdır (defer edilemez).
        if not await _panel_can_manage(interaction, self.owner_id):
            return await interaction.response.send_message(
                embed=_whitelist_panel_embed(
                    "❌ Yetkisiz",
                    "Bu paneli yalnızca komutu çalıştıran yetkili kullanıcı kullanabilir.",
                    discord.Color.red(), bot=self.bot),
                ephemeral=True)
        await interaction.response.send_modal(
            _WhitelistDomainModal(self.bot, self.owner_id, self.guild_id))

    @discord.ui.button(label="Kaldır", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def btn_remove(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(ephemeral=True)
        if not await _panel_can_manage(interaction, self.owner_id):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    "❌ Yetkisiz",
                    "Bu paneli yalnızca komutu çalıştıran yetkili kullanıcı kullanabilir.",
                    discord.Color.red(), bot=self.bot),
                ephemeral=True)
        domains = _whitelist_domains(self.guild_id)
        if not domains:
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    "ℹ️ Liste Boş",
                    "Beyaz listede kaldırılacak alan adı bulunmuyor. Önce **Ekle** ile alan adı ekleyin.",
                    discord.Color.orange(), bot=self.bot),
                ephemeral=True)
        select_view = discord.ui.View(timeout=_PANEL_TIMEOUT)
        select_view.add_item(_WhitelistRemoveSelect(self.bot, self.owner_id, self.guild_id, domains))
        await interaction.followup.send(
            embed=_whitelist_panel_embed(
                "🗑️ Alan Adı Kaldır",
                "Kaldırılacak alan adını listeden seçin; ardından onay istenecektir.",
                discord.Color.orange(), bot=self.bot),
            view=select_view,
            ephemeral=True)
