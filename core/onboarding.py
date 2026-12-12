"""core/onboarding.py
--------------------
Yeni üyeyi karşılama + butonlu yardım turu (UX-C).

Tasarım sınırları:
- Saf veri/embed kurulumu buradadır; komut ve event kancaları
  ``Commands/onboarding.py`` ile ``Events/onboarding.py``'dedir.
- Panel yanıtları tek kullanıcıya görünürdür: kategori/demo yanıtları
  ephemeral gönderilir, view yalnızca sahibi kullanabilir.
- "Örnekle Dene" yalnızca güvenli (okuma amaçlı) örneği gösterir;
  hiçbir komutu kullanıcının yerine çalıştırmaz.
- Yeni slash komutu eklenmez (100 global slash limiti); giriş prefix
  komutu ``f.tur`` ve yeni üye karşılamasındandır.
"""

from __future__ import annotations

import math
import os

import discord

INVITE_URL = (
    "https://discord.com/oauth2/authorize"
    f"?client_id={os.getenv('DISCORD_CLIENT_ID', '1514724443824328744')}"
    "&permissions=8&scope=bot%20applications.commands"
)

# Kategori verisi: her girdi repodaki gerçek komut adlarından doğrulandı.
# usage: kullanıcıya gösterilen örnek yazım (slash veya prefix).
CATEGORIES: tuple[dict, ...] = (
    {
        "key": "genel",
        "label": "Genel",
        "emoji": "🔧",
        "intro": "Botun durumu ve kendi profilin hakkında güvenli bilgiler.",
        "entries": (
            ("/ping", "Botun yanıt gecikmesi — zararsız, hemen dene."),
            ("/about", "Botun sürümü ve çalışma durumu."),
            ("/avatar", "Kendi avatarını büyütülmüş gör."),
            ("/userinfo", "Kendi katılım tarihin ve rollerın."),
            ("/owners", "Bot sahipleri kimler?"),
        ),
        "demo_usage": "/ping",
        "demo_kind": "ping",
        "demo_note": "Bu örnek yalnızca sana botun gecikmesini gösterir; kimseye bir şey göndermez.",
    },
    {
        "key": "eglence",
        "label": "Eğlence",
        "emoji": "🎮",
        "intro": "Soru sor, fal baktır, meme gör — hepsi eğlencelik.",
        "entries": (
            ("/8ball", "Evet/hayır sorularına fal yanıtı."),
            ("/trivia", "Bilgi yarışması sorusu."),
            ("/joke", "Rastgele bir şaka."),
            ("/meme", "Rastgele meme görseli."),
            ("/dog", "Rastgele köpek fotoğrafı."),
            ("/cat", "Rastgele kedi fotoğrafı."),
        ),
        "demo_usage": "/8ball yarın hava güzel mi?",
        "demo_kind": "usage",
        "demo_note": "Kendi sorunu yazarak dene; yanıt botun fal listesinden gelir, sana zararı yok.",
    },
    {
        "key": "ekonomi",
        "label": "Ekonomi",
        "emoji": "💰",
        "intro": "Sanal para kazan, bakiyeni gör. Gerçek para değil.",
        "entries": (
            ("/daily", "Günlük ödülünü al."),
            ("/balance", "Kendi bakiyeni gör (başkasınınkine de bakabilirsin)."),
            ("/work", "Çalışıp sanal para kazan."),
            ("/profile", "Ekonomi profilin ve istatistiklerin."),
        ),
        "demo_usage": "/balance",
        "demo_kind": "usage",
        "demo_note": "Bakiye sorgusu yalnızca bilgi gösterir; para harcamaz.",
    },
    {
        "key": "seviye",
        "label": "Seviye",
        "emoji": "📈",
        "intro": "Konuşarak XP kazan, liderlik tablosunda yüksel.",
        "entries": (
            ("/rank", "Kendi seviye kartın ve XP durumun."),
            ("/leaderboard_xp", "Sunucunun XP liderlik tablosu."),
            ("/rankpanel", "Butonlu rank paneli; kendi kartını düzenle."),
        ),
        "demo_usage": "/rank",
        "demo_kind": "usage",
        "demo_note": "Rank sorgusu yalnızca bilgi gösterir; XP'n değişmez.",
    },
    {
        "key": "bilet",
        "label": "Bilet",
        "emoji": "🎫",
        "intro": "Yardım almak için destek bileti açabilirsin.",
        "entries": (
            ("/ticket", "Bilet sistemi bilgisi: nasıl bilet açılır, kimler yardımcı olur."),
            ("/ticket setup", "Yöneticiler için bilet panelini kanala gönderir (yetki gerekir)."),
        ),
        "demo_usage": "/ticket",
        "demo_kind": "usage",
        "demo_note": "Bu komut yalnızca bilgi gösterir. Bilet paneldeki butona basılarak açılır.",
    },
    {
        "key": "moderasyon",
        "label": "Moderasyon",
        "emoji": "🛡️",
        "intro": "Yalnızca yetkili üyeler kullanır; yetkin yoksa bot sana 'yetkin yok' der, korkma.",
        "entries": (
            ("f.modpanel", "Butonlu moderasyon paneli (yetki gerekir)."),
            ("/kick", "Üyeyi sunucudan atmak (yetki gerekir)."),
            ("/ban", "Üyeyi yasaklamak (yetki gerekir)."),
            ("/purge", "Mesajları toplu silmek (yetki gerekir)."),
        ),
        "demo_usage": "f.modpanel",
        "demo_kind": "usage",
        "demo_note": "Paneli açmak tek başına kimseyi etkilemez; işlemler ayrı onay adımlarından geçer.",
    },
)

_CATEGORY_BY_KEY = {cat["key"]: cat for cat in CATEGORIES}


def get_category(key: str) -> dict | None:
    return _CATEGORY_BY_KEY.get(key)


def build_landing_embed(title: str, description: str) -> discord.Embed:
    embed = discord.Embed(
        title=title,
        description=description,
        color=discord.Color.blurple(),
    )
    embed.set_footer(text="Yanıtlar yalnızca sana görünür • Kumiho Turu")
    return embed


def build_tour_landing_embed() -> discord.Embed:
    return build_landing_embed(
        "🧭 Kumiho'ya Hoş Geldin — Hızlı Tur",
        "Korkmana gerek yok: aşağıdaki butonlardan bir kategori seç, "
        "komutların ne işe yaradığını gör, sonra **Örnekle Dene** ile "
        "güvenli bir örneğe bak.\n\n"
        "🔒 Bu paneldeki tüm yanıtlar **yalnızca sana** görünür (ephemeral). "
        "Yanlış butona bassan bile bir şey bozulmaz; istediğin an "
        "**↩️ Kategoriler** ile geri dönebilirsin.\n\n"
        "Daha ayrıntılı liste istersen `f.help` komutu da duruyor.",
    )


def build_welcome_embed(member_name: str, guild_name: str) -> discord.Embed:
    embed = build_landing_embed(
        f"🎉 {guild_name} sunucusuna hoş geldin, {member_name}!",
        "Ben **Kumiho** 🤖 Topluluğu yönetmek, eğlenmek ve seviye atlamak "
        "için buradayım.\n\n"
        "👇 **Bir kategori seç** — sana uygun komutları göstereyim. "
        "Sonra **Örnekle Dene** butonuyla güvenli bir örneğe bakabilirsin.\n\n"
        "🔒 Merak etme: butonlara bastığında verdiğim yanıtları "
        "**yalnızca sen** görürsün, kanala bir şey yazılmaz.\n\n"
        "İpucu: `/` yazıp komut adını seçmen yeterli; uzun yazı yazmana gerek yok.",
    )
    return embed


def build_category_embed(key: str) -> discord.Embed | None:
    cat = get_category(key)
    if cat is None:
        return None
    embed = discord.Embed(
        title=f"{cat['emoji']} {cat['label']} Komutları",
        description=cat["intro"],
        color=discord.Color.blue(),
    )
    for usage, desc in cat["entries"]:
        embed.add_field(name=f"`{usage}`", value=desc, inline=False)
    embed.set_footer(text="Örnekle Dene ile güvenli örneğe bakabilirsin • Kumiho Turu")
    return embed


def build_demo_embed(key: str, bot=None) -> discord.Embed | None:
    cat = get_category(key)
    if cat is None:
        return None
    embed = discord.Embed(
        title=f"▶️ Örnekle Dene: {cat['emoji']} {cat['label']}",
        description=(
            f"Şöyle yazabilirsin:\n```\n{cat['demo_usage']}\n```\n"
            f"{cat['demo_note']}"
        ),
        color=discord.Color.green(),
    )
    if cat.get("demo_kind") == "ping" and bot is not None:
        raw = getattr(bot, "latency", float("nan"))
        try:
            # discord.py heartbeat kurulmadan float('inf') dondurur;
            # round(inf) OverflowError verir -> non-finite 'olculemiyor'.
            latency_text = (
                "ölçülemiyor"
                if not math.isfinite(raw)
                else f"{round(raw * 1000)} ms"
            )
        except (TypeError, ValueError, OverflowError):
            latency_text = "ölçülemiyor"
        embed.add_field(name="🏓 Bot gecikmesi (canlı)", value=f"`{latency_text}`", inline=True)
        embed.add_field(name="Durum", value="🟢 Çevrimiçi", inline=True)
    embed.set_footer(text="Bu önizleme yalnızca sana görünür • Kumiho Turu")
    return embed


def _can_post(channel, guild) -> bool:
    me = getattr(guild, "me", None)
    if me is None or channel is None:
        return channel is not None
    try:
        perms = channel.permissions_for(me)
    except Exception:
        # Fail-closed (UX-H): izin sorgulanamayan kanal atlanir, sonraki
        # uygun kanal denenir; eskiden True donup yazilamayan kanal seciliyordu.
        return False
    return bool(
        getattr(perms, "send_messages", True) and getattr(perms, "embed_links", True)
    )


def pick_welcome_channel(guild) -> discord.abc.GuildChannel | None:
    """DM açılamazsa karşılamanın gideceği kanal: sistem kanalı, yoksa
    botun yazabildiği ilk metin kanalı. Log kanalları bilerek seçilmez."""
    seen: set = set()
    candidates = [getattr(guild, "system_channel", None)]
    candidates.extend(getattr(guild, "text_channels", []) or [])
    for channel in candidates:
        if channel is None or getattr(channel, "id", None) in seen:
            continue
        seen.add(channel.id)
        if _can_post(channel, guild):
            return channel
    return None


class _OwnerOnlyView(discord.ui.View):
    """Yalnızca paneli açan üye etkileşebilir; diğerleri ephemeral ret alır."""

    def __init__(self, owner_id: int, bot=None, timeout: float = 300):
        super().__init__(timeout=timeout)
        self.owner_id = owner_id
        self.tour_bot = bot
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "🔒 Bu tur yalnızca paneli açan kişiye özeldir. "
                "Kendi turunu açmak için `f.tur` yazabilirsin.",
                ephemeral=True,
            )
            return False
        return True

    async def on_timeout(self) -> None:
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass


class CategoryActionView(_OwnerOnlyView):
    """Kategori seçildikten sonra: Örnekle Dene / Kategorilere Dön."""

    def __init__(self, owner_id: int, category_key: str, bot=None):
        super().__init__(owner_id, bot=bot)
        self.category_key = category_key

        try_btn = discord.ui.Button(
            label="Örnekle Dene", style=discord.ButtonStyle.success, emoji="▶️"
        )
        try_btn.callback = self._try_demo
        back_btn = discord.ui.Button(
            label="Kategorilere Dön", style=discord.ButtonStyle.secondary, emoji="↩️"
        )
        back_btn.callback = self._back
        self.add_item(try_btn)
        self.add_item(back_btn)

    async def _try_demo(self, interaction: discord.Interaction) -> None:
        embed = build_demo_embed(self.category_key, bot=self.tour_bot)
        if embed is None:
            await interaction.response.send_message(
                "Bu kategori bulunamadı, `↩️ Kategorilere Dön` ile tekrar seç.",
                ephemeral=True,
            )
            return
        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def _back(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            embed=build_tour_landing_embed(),
            view=HelpTourView(self.owner_id, bot=self.tour_bot),
            ephemeral=True,
        )
        # Yeni landing acildi: eski kategori paneli oldurulur (UX-H),
        # yoksa iki panel ayni anda canli kalip ust uste biner.
        self.stop()
        for item in self.children:
            item.disabled = True
        try:
            await interaction.message.edit(view=self)
        except Exception:
            pass


class HelpTourView(_OwnerOnlyView):
    """Kategori butonları içeren tur giriş paneli."""

    def __init__(self, owner_id: int, bot=None):
        super().__init__(owner_id, bot=bot)
        for idx, cat in enumerate(CATEGORIES):
            btn = discord.ui.Button(
                label=cat["label"],
                emoji=cat["emoji"],
                style=discord.ButtonStyle.primary,
                row=idx // 5,
            )
            btn.callback = self._make_category_callback(cat["key"])
            self.add_item(btn)
        self.add_item(
            discord.ui.Button(
                label="Sunucuna Ekle",
                emoji="🤖",
                style=discord.ButtonStyle.link,
                url=INVITE_URL,
                row=2,
            )
        )

    def _make_category_callback(self, key: str):
        async def _callback(interaction: discord.Interaction) -> None:
            embed = build_category_embed(key)
            if embed is None:
                await interaction.response.send_message(
                    "Bu kategori bulunamadı.", ephemeral=True
                )
                return
            await interaction.response.send_message(
                embed=embed,
                view=CategoryActionView(self.owner_id, key, bot=self.tour_bot),
                ephemeral=True,
            )

        return _callback
