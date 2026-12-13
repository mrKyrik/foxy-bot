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
- Slash entry `/tur` (FINAL5-G6) and prefix `f.tur` both open this
  tour; new-member welcome flows use the same view.
"""

from __future__ import annotations

import math
import os

import logging
import re

import discord

from core.i18n import has_key, normalize_locale
from core.i18n import t as _t

log = logging.getLogger(__name__)


def _loc(locale) -> str:
    # Legacy default: existing callers/tests that pass no locale keep TR.
    return normalize_locale(locale) if locale else "tr"


def _cat_label(cat: dict, loc: str) -> str:
    key = f"tour.category_{cat['key']}_label"
    return _t(key, loc) if (has_key(key, "en") or has_key(key, "tr")) else cat["label"]


def _entry_slug(usage: str) -> str:
    token = usage.strip()
    if token.startswith("f."):
        token = token[2:]
    token = token.lstrip("/")
    return re.sub(r"[^0-9A-Za-z_]+", "_", token).strip("_").lower()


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
            ("/wallet", "Kendi bakiyeni gör (başkasınınkine de bakabilirsin)."),
            ("/work", "Çalışıp sanal para kazan."),
            ("/profile", "Ekonomi profilin ve istatistiklerin."),
        ),
        "demo_usage": "/wallet",
        "demo_kind": "usage",
        "demo_note": "Bakiye sorgusu yalnızca bilgi gösterir; para harcamaz.",
    },
    {
        "key": "seviye",
        "label": "Seviye",
        "emoji": "📈",
        "intro": "Konuşarak XP kazan, liderlik tablosunda yüksel. XP, sohbet ettikçe biriken puandır; seviye atlamak için XP toplarsın.",
        "entries": (
            ("/rank", "Kendi seviye kartın ve XP durumun."),
            ("/leaderboard xp", "Sunucunun XP liderlik tablosu."),
            ("/level", "Butonlu rank paneli; kendi kartını düzenle."),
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
            ("f.modpanel", "Butonlu moderasyon paneli; Geçmiş butonundan son işlemlere bak (yetki gerekir)."),
            ("f.kick", "Üyeyi sunucudan atmak (yetki gerekir)."),
            ("f.ban", "Üyeyi yasaklamak (yetki gerekir)."),
            ("f.purge", "Mesajları toplu silmek (yetki gerekir)."),
            ("f.warn", "Üyeyi uyarır; yanlışsa Geri Al ile geri alınır (yetki gerekir)."),
            ("f.modlogs", "Moderasyon geçmişini gösterir; dönem filtresiyle son 7/30 günü veya tümünü seç (yetki gerekir)."),
        ),
        "demo_usage": "f.modpanel",
        "demo_kind": "usage",
        "demo_note": "Paneli açmak tek başına kimseyi etkilemez; işlemler ayrı onay adımlarından geçer.",
    },
)

_CATEGORY_BY_KEY = {cat["key"]: cat for cat in CATEGORIES}


def get_category(key: str) -> dict | None:
    return _CATEGORY_BY_KEY.get(key)


def next_category(key: str) -> dict | None:
    """Sabit tur sırasındaki sonraki kategori; son kategoride None."""
    for idx, cat in enumerate(CATEGORIES):
        if cat["key"] == key:
            return CATEGORIES[idx + 1] if idx + 1 < len(CATEGORIES) else None
    return None


def is_last_category(key: str) -> bool:
    return bool(CATEGORIES) and CATEGORIES[-1]["key"] == key


def build_landing_embed(title: str, description: str, locale=None) -> discord.Embed:
    embed = discord.Embed(
        title=title,
        description=description,
        color=discord.Color.blurple(),
    )
    embed.set_footer(text=_t("tour.footer_private", _loc(locale)))
    return embed


def build_tour_landing_embed(locale=None) -> discord.Embed:
    loc = _loc(locale)
    return build_landing_embed(
        _t("tour.landing_title", loc),
        _t("tour.landing_body", loc),
        locale=loc,
    )


def _format_welcome_text(text: str, member_name: str, guild_name: str, mention=None) -> str:
    """Guild welcome metnindeki yer tutucuları güvenli replace ile doldurur.

    ``str.format`` kullanılmaz: metindeki rastgele süslü parantezler
    KeyError/IndexError doğurmaz, kullanıcı metni olduğu gibi kalır.
    """
    return (
        text.replace("{mention}", mention or member_name)
        .replace("{member}", member_name)
        .replace("{guild}", guild_name)
    )


def build_welcome_embed(
    member_name: str,
    guild_name: str,
    locale=None,
    custom_message=None,
    mention=None,
) -> discord.Embed:
    """Karşılama embed'i. ``custom_message`` boşsa eski sabit gövde birebir.

    Özel metin (guild ayarı) varsa gövde o olur; ``{member}``/``{guild}``/
    ``{mention}`` yer tutucuları doldurulur. Başlık her durumda yerelleştirilmiş
    varsayılan başlıktır (setup paneli bunu gösterir).
    """
    loc = _loc(locale)
    custom = str(custom_message).strip() if custom_message is not None else ""
    description = (
        _format_welcome_text(custom, member_name, guild_name, mention)[:4000]
        if custom
        else _t("tour.welcome_body", loc)
    )
    embed = build_landing_embed(
        _t("tour.welcome_title", loc, guild=guild_name, member=member_name),
        description,
        locale=loc,
    )
    return embed


async def fetch_welcome_settings(db, guild_id) -> tuple:
    """Guild karşılama ayarı: ``(welcome_channel_id|None, welcome_message|None)``.

    Ayar yoksa, DB yoksa ya da sorgu herhangi bir nedenle başarısızsa
    ``(None, None)`` döner: karşılama akışı eski davranışa (sabit metin +
    otomatik kanal) birebir düşer. ``db.get_welcome_settings`` accessor'ı
    varsa o kullanılır (gerçek ``core.database``); yoksa ham SELECT denenir
    (test fake'leri).
    """
    if db is None:
        return (None, None)
    try:
        getter = getattr(db, "get_welcome_settings", None)
        if callable(getter):
            row = await getter(str(guild_id))
        else:
            row = await db.fetchone(
                "SELECT welcome_channel_id, welcome_message "
                "FROM welcome_settings WHERE guild_id=?",
                str(guild_id),
            )
    except Exception as exc:  # tablo yok / fake DB / await edilemeyen mock
        log.warning("welcome settings lookup failed (guild=%s): %s", guild_id, exc)
        return (None, None)
    if row is None:
        return (None, None)
    if isinstance(row, dict):
        channel_id = row.get("welcome_channel_id")
        message = row.get("welcome_message")
    elif isinstance(row, (tuple, list)):
        channel_id = row[0] if len(row) > 0 else None
        message = row[1] if len(row) > 1 else None
    else:  # accessor (channel, message) tuple'ı zaten normalize eder; tekil nesne
        channel_id = getattr(row, "welcome_channel_id", None)
        message = getattr(row, "welcome_message", None)
    channel_text = str(channel_id).strip() if channel_id is not None else ""
    message_text = str(message).strip() if message is not None else ""
    return (channel_text or None, message_text or None)


def build_tour_done_embed(locale=None) -> discord.Embed:
    loc = _loc(locale)
    return build_landing_embed(
        _t("tour.done_title", loc),
        _t("tour.done_body", loc),
        locale=loc,
    )



def build_language_gate_embed() -> discord.Embed:
    # Bilingual fixed gate: labels are endonyms, body carries both languages.
    embed = discord.Embed(
        title=_t("tour.gate_title", "tr"),
        description=_t("tour.gate_body", "tr"),
        color=discord.Color.blurple(),
    )
    embed.set_footer(text=_t("tour.footer_private", "tr"))
    return embed


def build_category_embed(key: str, locale=None) -> discord.Embed | None:
    loc = _loc(locale)
    cat = get_category(key)
    if cat is None:
        return None
    intro_key = f"tour.category_{key}_intro"
    embed = discord.Embed(
        title=_t("tour.category_title", loc, emoji=cat["emoji"], label=_cat_label(cat, loc)),
        description=_t(intro_key, loc) if has_key(intro_key, loc) else cat["intro"],
        color=discord.Color.blue(),
    )
    for usage, desc in cat["entries"]:
        ekey = f"tour.entry_{_entry_slug(usage)}"
        embed.add_field(
            name=f"`{usage}`",
            value=_t(ekey, loc) if (has_key(ekey, "en") or has_key(ekey, "tr")) else desc,
            inline=False,
        )
    embed.set_footer(text=_t("tour.category_footer", loc))
    return embed


def build_demo_embed(key: str, bot=None, locale=None) -> discord.Embed | None:
    loc = _loc(locale)
    cat = get_category(key)
    if cat is None:
        return None
    note_key = f"tour.demo_note_{key}"
    note = _t(note_key, loc) if has_key(note_key, loc) else cat["demo_note"]
    embed = discord.Embed(
        title=_t("tour.demo_title", loc, emoji=cat["emoji"], label=_cat_label(cat, loc)),
        description=(
            f"{_t('tour.demo_intro', loc)}\n```\n{cat['demo_usage']}\n```\n"
            f"{note}"
        ),
        color=discord.Color.green(),
    )
    if cat.get("demo_kind") == "ping" and bot is not None:
        raw = getattr(bot, "latency", float("nan"))
        try:
            # discord.py heartbeat kurulmadan float('inf') dondurur;
            # round(inf) OverflowError verir -> non-finite 'olculemiyor'.
            latency_text = (
                _t("tour.demo_latency_unmeasured", loc)
                if not math.isfinite(raw)
                else f"{round(raw * 1000)} ms"
            )
        except (TypeError, ValueError, OverflowError):
            latency_text = _t("tour.demo_latency_unmeasured", loc)
        embed.add_field(name=_t("tour.demo_latency_label", loc), value=f"`{latency_text}`", inline=True)
        # R4FIX3 F4: gecikme olculemiyorsa durum satiri da "Cevrimici" demesin
        # (P2-6 V2 celiskisi); olculen yol aynen korundu.
        _unmeasured = latency_text == _t("tour.demo_latency_unmeasured", loc)
        _status_key = "tour.demo_status_unknown" if _unmeasured else "tour.demo_status_online"
        embed.add_field(name=_t("tour.demo_status_label", loc), value=_t(_status_key, loc), inline=True)
        # E5-B8: olculemeyen durumda "ne yapmaliyim / kime soylemeliyim"
        # yonlendirmesi; olculen yolda ipucu gosterilmez.
        if _unmeasured:
            embed.description = f"{embed.description}\n\n{_t('tour.demo_offline_hint', loc)}"
    embed.set_footer(text=_t("tour.demo_footer", loc))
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


def pick_welcome_channel(guild, channel_id=None) -> discord.abc.GuildChannel | None:
    """Karşılamanın gideceği kanal.

    ``channel_id`` (guild ayarı) verilirse önce o kanal denenir: guild'de
    bulunup bot yazabiliyorsa o döner. Ayarlı kanal yoksa/bulunamazsa/yazılamazsa
    eski otomatik seçim birebir sürer (sistem kanalı, yoksa botun yazabildiği
    ilk metin kanalı). Log kanalları otomatik seçimde bilerek seçilmez.
    """
    if channel_id not in (None, ""):
        wanted = str(channel_id).strip()
        pool = [getattr(guild, "system_channel", None)]
        pool.extend(getattr(guild, "text_channels", []) or [])
        for channel in pool:
            if channel is not None and str(getattr(channel, "id", "")) == wanted:
                if _can_post(channel, guild):
                    return channel
                break  # ayarlı kanal yazılamıyor: otomatik seçime düş
        else:
            get_channel = getattr(guild, "get_channel", None)
            if callable(get_channel):
                try:
                    configured = get_channel(int(wanted))
                except (TypeError, ValueError):
                    configured = None
                if configured is not None and _can_post(configured, guild):
                    return configured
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

    def __init__(self, owner_id: int, bot=None, timeout: float = 300, locale=None):
        super().__init__(timeout=timeout)
        self.owner_id = owner_id
        self.tour_bot = bot
        self.locale = _loc(locale)
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                _t("tour.owner_only", self.locale),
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

    def __init__(self, owner_id: int, category_key: str, bot=None, locale=None):
        super().__init__(owner_id, bot=bot, locale=locale)
        self.category_key = category_key

        try_btn = discord.ui.Button(
            label=_t("tour.try_button", self.locale), style=discord.ButtonStyle.success, emoji="▶️"
        )
        try_btn.callback = self._try_demo
        self.add_item(try_btn)
        # Sabit sıra: sonraki kategori / son kategoride turu bitir (E29).
        if get_category(category_key) is not None:
            if is_last_category(category_key):
                advance_btn = discord.ui.Button(
                    label=_t("tour.complete_button", self.locale),
                    style=discord.ButtonStyle.success,
                    emoji="🎉",
                )
            else:
                advance_btn = discord.ui.Button(
                    label=_t("tour.next_button", self.locale),
                    style=discord.ButtonStyle.primary,
                    emoji="➡️",
                )
            advance_btn.callback = self._advance
            self.add_item(advance_btn)
        back_btn = discord.ui.Button(
            label=_t("tour.back_button", self.locale), style=discord.ButtonStyle.secondary, emoji="↩️"
        )
        back_btn.callback = self._back
        self.add_item(back_btn)

    async def _try_demo(self, interaction: discord.Interaction) -> None:
        embed = build_demo_embed(self.category_key, bot=self.tour_bot, locale=self.locale)
        if embed is None:
            await interaction.response.send_message(
                _t("tour.category_not_found_retry", self.locale),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def _advance(self, interaction: discord.Interaction) -> None:
        nxt = next_category(self.category_key)
        if nxt is None:
            # Son kategori: kapanış varyantı ("tur tamam") + kategorilere dönüş.
            await interaction.response.send_message(
                embed=build_tour_done_embed(self.locale),
                view=HelpTourView(self.owner_id, bot=self.tour_bot, locale=self.locale),
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                embed=build_category_embed(nxt["key"], locale=self.locale),
                view=CategoryActionView(
                    self.owner_id, nxt["key"], bot=self.tour_bot, locale=self.locale
                ),
                ephemeral=True,
            )
        await self._retire(interaction)

    async def _retire(self, interaction: discord.Interaction) -> None:
        self.stop()
        for item in self.children:
            item.disabled = True
        try:
            await interaction.message.edit(view=self)
        except Exception:
            pass

    async def _back(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            embed=build_tour_landing_embed(self.locale),
            view=HelpTourView(self.owner_id, bot=self.tour_bot, locale=self.locale),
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

    def __init__(self, owner_id: int, bot=None, locale=None):
        super().__init__(owner_id, bot=bot, locale=locale)
        for idx, cat in enumerate(CATEGORIES):
            btn = discord.ui.Button(
                label=_cat_label(cat, self.locale),
                emoji=cat["emoji"],
                style=discord.ButtonStyle.primary,
                row=idx // 5,
            )
            btn.callback = self._make_category_callback(cat["key"])
            self.add_item(btn)
        self.add_item(
            discord.ui.Button(
                label=_t("tour.invite_button", self.locale),
                emoji="🤖",
                style=discord.ButtonStyle.link,
                url=INVITE_URL,
                row=2,
            )
        )

    def _make_category_callback(self, key: str):
        async def _callback(interaction: discord.Interaction) -> None:
            embed = build_category_embed(key, locale=self.locale)
            if embed is None:
                await interaction.response.send_message(
                    _t("tour.category_not_found", self.locale), ephemeral=True
                )
                return
            await interaction.response.send_message(
                embed=embed,
                view=CategoryActionView(self.owner_id, key, bot=self.tour_bot, locale=self.locale),
                ephemeral=True,
            )

        return _callback


async def needs_language_gate(db, user_id) -> bool:
    """True when the user has no stored locale preference (tour gate condition).

    DB yoksa/erisim basarisizsa False: kapisiz eski akis surer.
    """
    if db is None:
        return False
    try:
        entry = await db.get_user_locale(user_id)
    except Exception as exc:
        log.warning("needs_language_gate: user locale lookup failed: %s", exc)
        return False
    return entry is None


class LanguageGateView(_OwnerOnlyView):
    """Tur kapisi: [Türkçe] [English] [Geç/Skip].

    Secim source='tour' ile kaydedilir ve tur o dilde surer. Gec/skip
    hicbir kayit yapmaz; tur cozumlenmis dilde surer.
    """

    def __init__(self, owner_id: int, bot=None, resolved_locale=None):
        super().__init__(owner_id, bot=bot, locale="tr")
        self.resolved_locale = _loc(resolved_locale)
        for code, label_key, style in (
            ("tr", "tour.gate_turkce", discord.ButtonStyle.primary),
            ("en", "tour.gate_english", discord.ButtonStyle.primary),
        ):
            btn = discord.ui.Button(label=_t(label_key, "tr"), style=style)
            btn.callback = self._make_pick_callback(code)
            self.add_item(btn)
        skip_btn = discord.ui.Button(
            label=_t("tour.gate_skip", "tr"), style=discord.ButtonStyle.secondary
        )
        skip_btn.callback = self._skip
        self.add_item(skip_btn)

    def _make_pick_callback(self, code: str):
        async def _callback(interaction: discord.Interaction) -> None:
            db = getattr(self.tour_bot, "db", None) if self.tour_bot is not None else None
            if db is not None:
                try:
                    from core.i18n_store import set_user_locale as _store_set

                    await _store_set(db, self.owner_id, code, "tour")
                except Exception as exc:
                    log.warning("language gate: locale save failed: %s", exc)
            await interaction.response.send_message(
                embed=build_tour_landing_embed(code),
                view=HelpTourView(self.owner_id, bot=self.tour_bot, locale=code),
                ephemeral=True,
            )
            self.stop()

        return _callback

    async def _skip(self, interaction: discord.Interaction) -> None:
        # Gec kayit yapmaz; tur cozumlenmis dilde surer.
        await interaction.response.send_message(
            embed=build_tour_landing_embed(self.resolved_locale),
            view=HelpTourView(self.owner_id, bot=self.tour_bot, locale=self.resolved_locale),
            ephemeral=True,
        )
        self.stop()
