"""Kullanici yuzeyi snapshot ureteci (UX-SIM1).

Botun gercek render yollarini (yardim menusu, tur adimlari, panel giris
embed'leri, hata mesajlari, dil paneli) sahte Discord fixture'lariyla
surup kullanicinin gorecegi metinleri SURFACE-<locale>.md dosyalarina
doker. Ciktiya kaynak kodu ASLA sizmaz: yalniz render edilmis stringler
(embed baslik/aciklama/alan/altbilgi + buton/etiket metinleri) yazilir.

Kullanim:
    python docs/night-shift/ux-sim/snapshot.py
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parents[2]

for _p in (str(_REPO_ROOT), str(_HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# main.py importu TOKEN ister; sahte deger (canli baglanti yok).
os.environ.setdefault("TOKEN", "ux-sim-snapshot-dummy-token")
os.environ.setdefault(
    "JWT_SECRET", "ux-sim-snapshot-jwt-secret-not-for-production-0123456789"
)

LOCALES = ("tr", "en", "de")

# ---------------------------------------------------------------------------
# Snapshot iskelet metinleri (bolum basliklari; render icerigi degil).
# ---------------------------------------------------------------------------

STRINGS = {
    "tr": {
        "title": "Kullanıcı yüzey anlık görüntüsü",
        "intro": (
            "Bu dosya, botu ilk kez gören bir kullanıcının karşılaşacağı "
            "metinlerin tamamını içerir: yardım menüsü, adım adım tur, "
            "tüm komutlar, panel girişleri, örnek hata mesajları ve dil "
            "seçimi akışı. Örnek sunucu: kanallar #genel, #duyurular, "
            "#mod-log; roller Kurucu, Moderatör, Üye. Bot kullanıcı adı "
            "örneği: Kumiho. Aşağıdaki sayfalar sunucu kurucusu gözünden "
            "render edildi; komut listesinde herkesin görebileceği tüm "
            "komutlar yer alır."
        ),
        "help": "1. Yardım menüsü",
        "help_landing": "Açılış paneli ve menü kontrolleri",
        "help_categories": "Kategori sayfaları",
        "help_cogs": "Kategori detay sayfaları",
        "help_groups": "Grup sayfaları",
        "tour": "2. Tur: adım adım",
        "tour_welcome": "Yeni üyeye karşılama mesajı",
        "tour_landing": "Tur açılış paneli",
        "tour_category": "Kategori adımı",
        "tour_demo": "Örnekle dene adımı",
        "tour_done": "Tur kapanışı",
        "tour_latency_unmeasured": "Ölçülemeyen gecikme dalı (çevrimdışı örnek)",
        "commands": "3. Tüm komutlar (önek + eğik çizgi)",
        "commands_note": (
            "Her komut için yardım sayfasında gösterilen metnin aynısı "
            "verilmiştir: ad, açıklama, sözdizimi ve varsa kısayollar. "
            "Eğik çizgili kullanım satırı, komutun eğik çizgili hâli "
            "varsa eklenir."
        ),
        "slash_only": "Eğik çizgi grupları (önek karşılığı başka adla olabilir)",
        "panels": "4. Panel girişleri",
        "panel_giveaway": "Çekiliş paneli girişi",
        "panel_giveaway_sub": "Çekiliş paneli iç akışları (başlatma formu, onay)",
        "panel_mod": "Moderasyon paneli girişi",
        "panel_saved_example": "Kayıt sonrası örnek",
        "panel_setup": "Sunucu kurulum ana menüsü",
        "panel_econ": "Ekonomi paneli girişi",
        "panel_econ_sub": "Ekonomi paneli iç akışları (Satın Al ürün listesi, onay)",
        "panel_status_after": "Durum özeti — kayıt sonrası hâli",
        "panel_ticket": "Destek bileti paneli girişi",
        "panel_ticket_info": "Destek bileti bilgi paneli",
        "panel_form": "Başvuru formu girişleri",
        "errors": "5. Örnek hata mesajları",
        "err_unknown": "Bilinmeyen komut yazıldığında",
        "err_no_perm": "Yetki yetersizken",
        "err_not_allowed": "Özel rol gerekirken",
        "err_cooldown": "Çok sık kullanıldığında (bekleme süresi)",
        "language": "6. Dil seçimi akışı",
        "lang_gate": "Tur öncesi dil kapısı",
        "lang_panel_member": "Kişisel dil paneli (üye gözünden)",
        "lang_panel_admin": "Kişisel dil paneli (yönetici gözünden)",
        "lang_after": "Seçimden sonra tur, seçilen dilde açılır (bkz. bölüm 2).",
        "page": "Sayfa",
        "controls": "Kontroller:",
        "slash_empty_note": "(boş → panel/kullanım açılır)",
        "slash_usage": "Eğik çizgili kullanım",
        "unavailable": "(Bu bölüm bu çalıştırmada render edilemedi.)",
        "result_example": "Örnek sonuç (statik fixture)",
        "panel_mod_sub": "Moderasyon paneli iç akışları (üye seçimi, formlar, onay)",
        "panel_setup_sub": "Kurulum alt görünümleri",
        "panel_sub_note": "(Alt görünümler bu çalıştırmada render edilemedi; bu bölüm yalnız panel girişini gösterir.)",
        "err_missing_arg": "Gerekli argüman eksikken",
        "err_role_hierarchy": "Rol botun üstündeyken (ödül kaydedilemezken)",
    },
    "en": {
        "title": "User surface snapshot",
        "intro": (
            "This file contains everything a first-time user of the bot "
            "would see: the help menu, the step-by-step tour, every "
            "command, panel entries, sample error messages, and the "
            "language selection flow. Example server: channels #genel, "
            "#duyurular, #mod-log; roles Kurucu, Moderatör, Üye. Example "
            "bot user name: Kumiho. The pages below were rendered from "
            "the server founder's point of view; the command list "
            "includes every command a user can see."
        ),
        "help": "1. Help menu",
        "help_landing": "Landing panel and menu controls",
        "help_categories": "Category pages",
        "help_cogs": "Category detail pages",
        "help_groups": "Group pages",
        "tour": "2. Tour: step by step",
        "tour_welcome": "Welcome message for a new member",
        "tour_landing": "Tour landing panel",
        "tour_category": "Category step",
        "tour_demo": "Try-it demo step",
        "tour_done": "Tour completion",
        "tour_latency_unmeasured": "Unmeasured-latency branch (offline example)",
        "commands": "3. All commands (prefix + slash)",
        "commands_note": (
            "Each command is shown exactly as on its help page: name, "
            "description, syntax, and shortcuts when present. A slash "
            "usage line is added when the command also exists as a "
            "slash command."
        ),
        "slash_only": "Slash groups (prefix counterpart may use another name)",
        "panels": "4. Panel entries",
        "panel_giveaway": "Giveaway panel entry",
        "panel_giveaway_sub": "Giveaway panel inner flow (start form, confirmation)",
        "panel_mod": "Moderation panel entry",
        "panel_saved_example": "After-save example",
        "panel_setup": "Server setup main menu",
        "panel_econ": "Economy panel entry",
        "panel_econ_sub": "Economy panel inner flow (Buy item list, confirmation)",
        "panel_status_after": "Status summary — after saving",
        "panel_ticket": "Support ticket panel entry",
        "panel_ticket_info": "Support ticket info panel",
        "panel_form": "Application form entries",
        "errors": "5. Sample error messages",
        "err_unknown": "When an unknown command is typed",
        "err_no_perm": "When permission is missing",
        "err_not_allowed": "When a special role is required",
        "err_cooldown": "When used too often (cooldown)",
        "language": "6. Language selection flow",
        "lang_gate": "Language gate before the tour",
        "lang_panel_member": "Personal language panel (member view)",
        "lang_panel_admin": "Personal language panel (admin view)",
        "lang_after": "After the choice, the tour opens in the selected language (see section 2).",
        "page": "Page",
        "controls": "Controls:",
        "slash_empty_note": "(empty → panel/usage opens)",
        "slash_usage": "Slash usage",
        "unavailable": "(This section could not be rendered in this run.)",
        "result_example": "Example result (static fixture)",
        "panel_mod_sub": "Moderation panel inner flows (member select, forms, confirmation)",
        "panel_setup_sub": "Setup sub-views",
        "panel_sub_note": "(Sub-views could not be rendered in this run; this section shows only the panel entry.)",
        "err_missing_arg": "When a required argument is missing",
        "err_role_hierarchy": "When the role is at or above the bot (reward cannot be saved)",
    },
    "de": {
        "title": "Momentaufnahme der Benutzeroberfläche",
        "intro": (
            "Diese Datei enthält alles, was ein Erstnutzer des Bots "
            "sieht: das Hilfemenü, die Tour Schritt für Schritt, jeden "
            "Befehl, die Panel-Einstiege, Beispiel-Fehlermeldungen und "
            "den Ablauf der Sprachauswahl. Beispielserver: Kanäle "
            "#genel, #duyurular, #mod-log; Rollen Kurucu, Moderatör, "
            "Üye. Beispielname des Bot-Benutzers: Kumiho. Die folgenden "
            "Seiten wurden aus der Sicht des Servergründers gerendert; "
            "die Befehlsliste enthält jeden Befehl, den ein Nutzer "
            "sehen kann."
        ),
        "help": "1. Hilfemenü",
        "help_landing": "Startpanel und Menüsteuerung",
        "help_categories": "Kategorieseiten",
        "help_cogs": "Detailseiten der Kategorien",
        "help_groups": "Gruppenseiten",
        "tour": "2. Tour: Schritt für Schritt",
        "tour_welcome": "Willkommensnachricht für ein neues Mitglied",
        "tour_landing": "Startpanel der Tour",
        "tour_category": "Kategorieschritt",
        "tour_demo": "Demo-Schritt zum Ausprobieren",
        "tour_done": "Tour-Abschluss",
        "tour_latency_unmeasured": "Zweig mit nicht gemessener Latenz (Offline-Beispiel)",
        "commands": "3. Alle Befehle (Präfix + Slash)",
        "commands_note": (
            "Jeder Befehl wird genau so gezeigt wie auf seiner "
            "Hilfeseite: Name, Beschreibung, Syntax und ggf. "
            "Tastenkürzel. Eine Slash-Verwendungszeile wird ergänzt, "
            "wenn der Befehl auch als Slash-Befehl existiert."
        ),
        "slash_only": "Slash-Gruppen (Präfix-Gegenstück kann anders heißen)",
        "panels": "4. Panel-Einstiege",
        "panel_giveaway": "Einstieg zum Verlosungspanel",
        "panel_giveaway_sub": "Innere Abläufe des Verlosungspanels (Startformular, Bestätigung)",
        "panel_mod": "Einstieg zum Moderationspanel",
        "panel_saved_example": "Beispiel nach dem Speichern",
        "panel_setup": "Hauptmenü der Server-Einrichtung",
        "panel_econ": "Einstieg zum Wirtschaftspanel",
        "panel_econ_sub": "Innere Abläufe des Wirtschaftspanels (Kaufliste, Bestätigung)",
        "panel_status_after": "Statusübersicht — nach dem Speichern",
        "panel_ticket": "Einstieg zum Support-Ticket-Panel",
        "panel_ticket_info": "Info-Panel zu Support-Tickets",
        "panel_form": "Einstiege zu Bewerbungsformularen",
        "errors": "5. Beispiel-Fehlermeldungen",
        "err_unknown": "Wenn ein unbekannter Befehl getippt wird",
        "err_no_perm": "Wenn die Berechtigung fehlt",
        "err_not_allowed": "Wenn eine besondere Rolle nötig ist",
        "err_cooldown": "Wenn zu oft verwendet (Wartezeit)",
        "language": "6. Ablauf der Sprachauswahl",
        "lang_gate": "Sprachschranke vor der Tour",
        "lang_panel_member": "Persönliches Sprachpanel (Mitgliedssicht)",
        "lang_panel_admin": "Persönliches Sprachpanel (Adminsicht)",
        "lang_after": "Nach der Auswahl öffnet sich die Tour in der gewählten Sprache (siehe Abschnitt 2).",
        "page": "Seite",
        "controls": "Steuerung:",
        "slash_empty_note": "(leer → Panel/Verwendung öffnet sich)",
        "slash_usage": "Slash-Verwendung",
        "unavailable": "(Dieser Abschnitt konnte in diesem Lauf nicht gerendert werden.)",
        "result_example": "Beispielergebnis (statische Fixture)",
        "panel_mod_sub": "Innere Abläufe des Moderationspanels (Mitgliederauswahl, Formulare, Bestätigung)",
        "panel_setup_sub": "Unteransichten der Einrichtung",
        "panel_sub_note": "(Unteransichten konnten in diesem Lauf nicht gerendert werden; dieser Abschnitt zeigt nur den Panel-Einstieg.)",
        "err_missing_arg": "Wenn ein erforderliches Argument fehlt",
        "err_role_hierarchy": "Wenn die Rolle auf oder über dem Bot liegt (Belohnung kann nicht gespeichert werden)",
    },
}


# ---------------------------------------------------------------------------
# Turkce kacagi taramasi (test de bunu kullanir)
# ---------------------------------------------------------------------------

TR_CHARS = "çÇşŞğĞıİöÖüÜ"
TR_WORDS = (
    "komut", "yetki", "sunucu", "üye", "kullanıcı", "kullanan", "yasak",
    "lütfen", "gerekli", "bulunamadı", "hata", "mesaj", "kanal", "rolü",
    "seviye", "bakiye", "seçim", "seçin", "dil ", "oturum", "bekleme",
    "süresi", "kategor", "görev", "silindi", "günlük", "ödül",
)

# Bilinen, kasten cift dilli / ozel ad iceren satirlar (rapor disi).
KNOWN_OK_SUBSTRINGS = (
    "#genel", "#duyurular", "#mod-log",  # fixture kanal adlari
    "Kurucu", "Moderatör", "Üye'",  # fixture rol adlari (intro satiri)
    "Dilin / Your language",
    "tercihin / your preference",
    "varsayılan / default",
    "Sunucu varsayılanı / Server default",
    "Bir dil seç veya kendi tercihini sıfırla",
)


def find_turkish_lines(text: str, known_ok=KNOWN_OK_SUBSTRINGS):
    """SURFACE-en.md icinde Turkce cumle/kelime iceren satirlari listeler.

    Donus: [(satir_no, satir)] — bilinen ozel adlar/cift dilli panel
    satirlari haric. Bu bir uyaridir, hata degil (gercek yuzey kacagi
    olarak walkthrough'a raporlanir).
    """
    hits = []
    word_re = re.compile(
        r"\b(?:" + "|".join(re.escape(w) for w in TR_WORDS) + r")", re.IGNORECASE
    )
    for lineno, line in enumerate(text.splitlines(), start=1):
        if any(s in line for s in known_ok):
            continue
        if any(ch in line for ch in TR_CHARS) or word_re.search(line):
            hits.append((lineno, line.strip()))
    return hits


# ---------------------------------------------------------------------------
# Render yardimcilari
# ---------------------------------------------------------------------------


def fmt_embed(embed) -> list[str]:
    """discord.Embed -> kullanicinin gorecegi metin satirlari."""
    if embed is None:
        return []
    data = embed.to_dict()
    out: list[str] = []
    if data.get("title"):
        out.append(f"**{data['title']}**")
    if data.get("description"):
        out.append(str(data["description"]))
    for field in data.get("fields", []):
        out.append(f"- {field.get('name', '')}: {field.get('value', '')}")
    footer = (data.get("footer") or {}).get("text")
    if footer:
        out.append(f"*{footer}*")
    return out


def fmt_view(view) -> list[str]:
    """Bir View'in kullaniciya gorunen kontrolleri (buton/select)."""
    if view is None:
        return []
    out: list[str] = []
    for child in getattr(view, "children", []):
        item = getattr(child, "item", child)  # DynamicItem sarmalini ac
        if getattr(item, "options", None):
            placeholder = getattr(item, "placeholder", None)
            if placeholder:
                out.append(f"- {placeholder}")
            for opt in item.options:
                line = f"  - {opt.label}"
                if getattr(opt, "description", None):
                    line += f" — {opt.description}"
                if getattr(opt, "emoji", None):
                    line = f"  - {opt.emoji} {opt.label}"
                    if getattr(opt, "description", None):
                        line += f" — {opt.description}"
                out.append(line)
        elif getattr(item, "placeholder", None):
            # UserSelect/ChannelSelect/RoleSelect: secenek listesi yok,
            # yalniz yer tutucu metni gorunur.
            out.append(f"- {item.placeholder}")
        elif hasattr(item, "label"):
            emoji = getattr(item, "emoji", None)
            label = item.label or ""
            if emoji:
                estr = str(emoji)
                text = label if label.startswith(estr) else f"{estr} {label}"
            else:
                text = label
            suffix = ""
            url = getattr(item, "url", None)
            if url:
                suffix = f" ({url})"
            if getattr(item, "disabled", False):
                suffix += " [disabled]"
            out.append(f"- {text}{suffix}")
    return out


def fmt_modal(modal) -> list[str]:
    """Bir Modal'in kullaniciya gorunen basligi + alan etiketleri."""
    if modal is None:
        return []
    out: list[str] = []
    title = getattr(modal, "title", None)
    if title:
        out.append(f"**{title}**")
    for child in getattr(modal, "children", []):
        # discord.py 2.7: TextInput dogrudan, bazi surumlerde Label sarmali.
        item = getattr(child, "component", child)
        label = getattr(item, "label", None) or getattr(child, "label", None)
        placeholder = getattr(item, "placeholder", None)
        if label:
            line = f"- {label}"
            if placeholder:
                line += f" — {placeholder}"
            out.append(line)
    return out


def _sent_embeds(store):
    """Capture'a dusmus gonderimlerden (embed, view) ciftlerini cikarir."""
    pairs = []
    for kw in store:
        if isinstance(kw, dict):
            pairs.append((kw.get("embed"), kw.get("view"), kw.get("content")))
    return pairs


class _CaptureDest:
    def __init__(self, store):
        self.store = store

    async def send(self, content=None, **kwargs):
        if content is not None:
            kwargs["content"] = content
        self.store.append(kwargs)
        return SimpleNamespace(id=4242)


# ---------------------------------------------------------------------------
# Kaynak sizinti temizligi: bazi urun stringleri ic adi (sinif adi / dosya
# yolu) kullaniciya sizdiriyor (ornegin cog detay sayfasi basligi cog'un
# sinif adini, bir komut aciklamasi *.py yolunu basabiliyor). Snapshot'a
# kaynak hicbir sekilde sizmayacagi icin bu adlar yer tutucuyla degistirilir;
# kac adet oldugu stderr'e yazilir (walkthrough'a gercek bulgu olarak islenir).
# ---------------------------------------------------------------------------

SCRUB_TOKEN = {
    "tr": "[iç ayrıntı gizlendi]",
    "en": "[internal detail hidden]",
    "de": "[internes Detail ausgeblendet]",
}

_EXTRA_INTERNAL_NAMES = {"MyHelp", "HelpPagesView", "HelpTourView", "KumihoBot"}
_PY_PATH_RE = re.compile(r"\b[\w./-]+\.py\b")


def scrub_lines(lines, locale, internal_names):
    """Iç adları YALNIZ kod bağlamında gizle (Harness v2 / E6).

    Backtick-içi parçalar ve ``` çitli kod bloklarındaki satırlar kod
    bağlamı sayılır; düz metindeki başlık/etiketler (örn. setup seçeneği
    "AutoMod", cog başlıkları) olduğu gibi kalır — kullanıcı Discord'da
    aynısını görür. Kaç adet gizlendiği sayılır (stderr'e raporlanır).
    """
    token = SCRUB_TOKEN[locale]
    patterns = [re.compile(r"\b" + re.escape(name) + r"\b") for name in internal_names]

    def scrub_text(text):
        count = len(_PY_PATH_RE.findall(text))
        new = _PY_PATH_RE.sub(token, text)
        for pat in patterns:
            count += len(pat.findall(new))
            new = pat.sub(token, new)
        return new, count

    out = []
    total = 0
    in_fence = False
    for line in lines:
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            new, n = scrub_text(line)
            total += n
            out.append(new)
            continue
        parts = re.split(r"(`+[^`]*`+)", line)
        rebuilt = []
        for idx, part in enumerate(parts):
            if idx % 2 == 1 and part.startswith("`"):
                new, n = scrub_text(part)
                total += n
                rebuilt.append(new)
            else:
                rebuilt.append(part)
        out.append("".join(rebuilt))
    return out, total


# ---------------------------------------------------------------------------
# Ana uretim
# ---------------------------------------------------------------------------


async def _build_bot():
    import fixtures as fx
    import main as main_module

    bot = main_module.bot
    bot.db = fx.FakeDB(locale="tr")
    # Sahte bot latency'si sonlu baslasin (Harness v2 notu 5): tur demo
    # embed'i ve ping sonuclari nan/inf yerine olculmus deger gosterir.
    fx.pin_fake_latency(bot)
    # Fixture: ornek kurucu ayni zamanda bot sahibi sayilir (Owner
    # kategorisi yardimda gorunsun diye). Canli sorgu yok.
    bot.is_owner = AsyncMock(return_value=True)
    await main_module.load_cogs()
    return main_module, bot


def _set_locale(locale: str) -> None:
    import fixtures as fx  # noqa: F401  (modulu sicak tut)
    import core.i18n_store as store

    for cache_name in ("_user_locale_cache", "_guild_locale_cache"):
        cache = getattr(store, cache_name, None)
        if isinstance(cache, dict):
            cache.clear()


class _Snapshot:
    def __init__(self, main_module, bot, server):
        self.main = main_module
        self.bot = bot
        self.server = server
        self._fake_db = bot.db

    # -- ctx kurulumu ------------------------------------------------------
    def make_ctx(self, member, store=None):
        import discord
        from unittest.mock import AsyncMock as _AM

        if store is None:
            store = []
        import fixtures as fx

        ctx = SimpleNamespace(
            bot=self.bot,
            guild=self.server.guild,
            author=member,
            channel=self.server.kanal_genel,
            clean_prefix="f.",
            prefix="f.",
            interaction=None,
            command=None,
            send=fx.capture_send(store),
            defer=_AM(return_value=None),
            bot_permissions=discord.Permissions.all(),
            permissions=member.guild_permissions,
            guild_permissions=member.guild_permissions,
        )
        ctx._store = store
        return ctx

    async def run_help_callback(self, ctx, store, command=None):
        help_cmd = self.main.MyHelp()
        help_cmd.context = ctx
        help_cmd.get_destination = lambda: _CaptureDest(store)
        await help_cmd.command_callback(ctx, command=command)
        return help_cmd

    # -- bolumler ----------------------------------------------------------
    async def help_section(self, loc, S):
        lines: list[str] = []
        ctx = self.make_ctx(self.server.kurucu)
        store: list = []
        help_cmd = await self.run_help_callback(ctx, store)
        pairs = _sent_embeds(store)
        if pairs:
            lines.append(f"### {S['help_landing']}")
            embed, view, _content = pairs[0]
            lines += fmt_embed(embed)
            controls = fmt_view(view)
            if controls:
                lines.append(f"**{S['controls']}**")
                lines += controls
            # Kategori sayfalari: dropdown secimi gercek callback ile.
            # Baslikta ham kategori anahtari yerine secim menusunde gorunen
            # yerellestirilmis etiket kullanilir (kullanicinin gordugu metin).
            lines.append(f"### {S['help_categories']}")
            label_map = {}
            if view is not None:
                for child in getattr(view, "children", []):
                    for opt in getattr(child, "options", []) or []:
                        label_map[getattr(opt, "value", None)] = opt.label
            if view is not None and hasattr(view, "category_mapping"):
                for cat_name in view.category_mapping:
                    cat_label = label_map.get(cat_name, cat_name)
                    inter = SimpleNamespace(
                        data={"values": [cat_name]},
                        response=SimpleNamespace(defer=AsyncMock()),
                        edit_original_response=AsyncMock(),
                    )
                    await view.help_select_callback(inter)
                    for idx, page_embed in enumerate(view.current_embeds, 1):
                        lines.append(f"#### {cat_label} — {S['page']} {idx}")
                        lines += fmt_embed(page_embed)
        # Cog detay sayfalari
        cog_lines: list[str] = []
        for cog_name in sorted(self.bot.cogs):
            cstore: list = []
            try:
                await self.run_help_callback(ctx, cstore, command=cog_name)
            except Exception as exc:  # pragma: no cover - savunma
                print(f"[snapshot] cog help failed {cog_name}: {exc}", file=sys.stderr)
                continue
            for embed, _view, _c in _sent_embeds(cstore):
                cog_lines += fmt_embed(embed)
                cog_lines.append("")
        if cog_lines:
            lines.append(f"### {S['help_cogs']}")
            lines += cog_lines
        # Grup sayfalari
        from discord.ext import commands as _commands

        group_lines: list[str] = []
        for cmd in sorted(self.bot.commands, key=lambda c: c.qualified_name):
            if not isinstance(cmd, _commands.Group) or cmd.hidden:
                continue
            gstore: list = []
            try:
                await self.run_help_callback(ctx, gstore, command=cmd.qualified_name)
            except Exception as exc:  # pragma: no cover - savunma
                print(f"[snapshot] group help failed {cmd.qualified_name}: {exc}", file=sys.stderr)
                continue
            for embed, _view, _c in _sent_embeds(gstore):
                # Parent yoluyla ayirt et (Harness v2 notu 1): `log warn`
                # gibi alt-komut sayfalari ust-duzey `warn` ile karismasin.
                group_lines.append(f"#### `f.{cmd.qualified_name}`")
                group_lines += fmt_embed(embed)
                group_lines.append("")
        if group_lines:
            lines.append(f"### {S['help_groups']}")
            lines += group_lines
        return lines

    def tour_section(self, loc, S):
        import core.onboarding as ob

        lines: list[str] = []
        uye = self.server.uye
        lines.append(f"### {S['tour_welcome']}")
        lines += fmt_embed(
            ob.build_welcome_embed(uye.display_name, self.server.guild.name, locale=loc)
        )
        lines.append(f"### {S['tour_landing']}")
        lines += fmt_embed(ob.build_tour_landing_embed(locale=loc))
        view = ob.HelpTourView(uye.id, bot=self.bot, locale=loc)
        controls = fmt_view(view)
        if controls:
            lines.append(f"**{S['controls']}**")
            lines += controls
        for cat in ob.CATEGORIES:
            lines.append(f"### {S['tour_category']}: {cat['emoji']}")
            lines += fmt_embed(ob.build_category_embed(cat["key"], locale=loc))
            cat_view = ob.CategoryActionView(uye.id, cat["key"], bot=self.bot, locale=loc)
            controls = fmt_view(cat_view)
            if controls:
                lines.append(f"**{S['controls']}**")
                lines += controls
            lines.append(f"### {S['tour_demo']}: {cat['emoji']}")
            lines += fmt_embed(ob.build_demo_embed(cat["key"], bot=self.bot, locale=loc))
        # Harness v3 (E2-9): tur kapanis embed'i statik ornek olarak.
        lines.append(f"### {S['tour_done']}")
        lines += fmt_embed(ob.build_tour_done_embed(locale=loc))
        # Harness v4 (E3-16): olculelemeyen gecikme dali ayrica render
        # edilir. Pin gecici kaldirilir (sonlu olmayan gercek bot
        # latency'si), ping demo embed'i uretilir, pin geri takilir.
        lines.append(f"### {S['tour_latency_unmeasured']}")
        try:
            import fixtures as _fx

            _fx.unpin_fake_latency(self.bot)
            try:
                for _cat in ob.CATEGORIES:
                    if _cat.get("demo_kind") == "ping":
                        lines += fmt_embed(
                            ob.build_demo_embed(_cat["key"], bot=self.bot, locale=loc)
                        )
                        break
            finally:
                _fx.pin_fake_latency(self.bot)
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] latency-unmeasured render failed: {exc!r}", file=sys.stderr)
            lines.append(S["unavailable"])
        return lines

    def _slash_map(self):
        """qualified_name -> app_commands komutu (agac uzerinden)."""
        mapping = {}

        def walk(cmd, prefix=""):
            qname = f"{prefix} {cmd.name}".strip()
            mapping[qname] = cmd
            for sub in getattr(cmd, "commands", []) or []:
                walk(sub, qname)

        for top in self.bot.tree.get_commands():
            walk(top)
        return mapping

    @staticmethod
    def _param_text(value, loc):
        """Slash parametre describe/Choice adini locale'e coz (E2-18)."""
        if value is None:
            return ""
        msg = getattr(value, "message", value)
        if isinstance(msg, dict):
            return str(msg.get(loc) or msg.get("en") or next(iter(msg.values()), ""))
        if not isinstance(msg, str):
            msg = str(msg)
        try:
            from core.i18n import has_key, t as _t

            if loc and (has_key(msg, loc) or has_key(msg, "en")):
                return _t(msg, loc)
        except Exception:  # pragma: no cover - savunma
            pass
        return msg

    @classmethod
    def _prefix_fallback_params(cls, prefix_cmd):
        """Grup slash komutunun dusen parametreleri icin prefix imzasi fallback'i.

        Harness v6 (E5-C7): hybrid grup komutlarinda (orn. wallet) app_commands
        Group nesnesi callback parametrelerini tasimaz (`parameters` bos);
        `/wallet` satirindaki `[kullanici]` yalniz prefix HybridGroup
        imzasinda (`cmd.params`) durur. Parametre yoksa bos liste doner.
        """
        out = []
        params = getattr(prefix_cmd, "params", None) or {}
        for pname in params:
            pobj = params[pname]
            out.append(
                SimpleNamespace(
                    name=str(pname),
                    required=bool(getattr(pobj, "required", True)),
                    description="",
                    choices=[],
                )
            )
        return out

    @classmethod
    def _slash_usage(cls, app_cmd, loc=None, fallback_params=None) -> str:
        parts = []
        has_optional = False
        _params = list(getattr(app_cmd, "parameters", []) or [])
        if not _params and fallback_params:
            _params = list(fallback_params)
        for param in _params:
            pname = getattr(param, "name", "arg")
            required = bool(getattr(param, "required", True))
            if not required:
                has_optional = True
            choices = getattr(param, "choices", None) or []
            if choices:
                names = []
                for ch in choices:
                    cname = cls._param_text(getattr(ch, "name", None), loc) or str(
                        getattr(ch, "value", "")
                    )
                    names.append(cname)
                inner = f"{pname}: {'|'.join(names)}"
            else:
                inner = pname
            parts.append(f"<{inner}>" if required else f"[{inner}]")
        suffix = (" " + " ".join(parts)) if parts else ""
        qname = (
            app_cmd.qualified_name
            if hasattr(app_cmd, "qualified_name")
            else app_cmd.name
        )
        note = ""
        if has_optional and loc in STRINGS:
            note = f" {STRINGS[loc]['slash_empty_note']}"
        return f"`/{qname}{suffix}`{note}"

    @classmethod
    def _slash_param_details(cls, app_cmd, loc, fallback_params=None) -> list[str]:
        """Parametre describe metinleri (E2-18): form_id bicimi vb."""
        out: list[str] = []
        _params = list(getattr(app_cmd, "parameters", []) or [])
        if not _params and fallback_params:
            _params = list(fallback_params)
        for param in _params:
            desc = cls._param_text(getattr(param, "description", None), loc)
            if desc:
                pname = getattr(param, "name", "arg")
                out.append(f"  - `{pname}`: {desc}")
        return out

    async def commands_section(self, loc, S):
        lines: list[str] = [S["commands_note"], ""]
        ctx = self.make_ctx(self.server.kurucu)
        slash = self._slash_map()
        seen_slash_qnames = set()
        visible = [
            c for c in self.bot.walk_commands() if not c.hidden
        ]
        visible.sort(key=lambda c: c.qualified_name)
        for cmd in visible:
            store: list = []
            try:
                await self.run_help_callback(ctx, store, command=cmd.qualified_name)
            except Exception as exc:  # pragma: no cover - savunma
                print(f"[snapshot] cmd help failed {cmd.qualified_name}: {exc}", file=sys.stderr)
                continue
            # Parent yoluyla ayirt et (Harness v2 notu 1): her detay
            # sayfasinin basi tam nitelikli adla isaretlenir; boylece
            # `f.log warn` ile `f.warn` ayni gorunmez.
            lines.append(f"#### `f.{cmd.qualified_name}`")
            for embed, _view, _c in _sent_embeds(store):
                lines += fmt_embed(embed)
            app_cmd = slash.get(cmd.qualified_name)
            if app_cmd is not None:
                seen_slash_qnames.add(cmd.qualified_name)
                _fb = (
                    self._prefix_fallback_params(cmd)
                    if not (getattr(app_cmd, "parameters", None) or [])
                    else None
                )
                lines.append(
                    f"- {S['slash_usage']}: {self._slash_usage(app_cmd, loc, fallback_params=_fb)}"
                )
                lines += self._slash_param_details(app_cmd, loc, fallback_params=_fb)
            # Harness v2 notu 3: her komut icin 1 statik sonuc embed
            # fixture'i (fixtures.result_example) sayfaya eklenir.
            import fixtures as fx

            cog_name = type(cmd.cog).__name__ if getattr(cmd, "cog", None) else None
            result_lines = fx.result_example(loc, cmd.qualified_name, cog_name)
            if result_lines:
                lines.append(f"- **{S['result_example']}:**")
                for row in result_lines:
                    lines.append(f"  - {row}")
            lines.append("")
        # Yalnizca egik cizgili komutlar (prefix karsiligi yoksa)
        from core.i18n import has_key, t as _t

        extra = [
            c for q, c in sorted(slash.items()) if q not in seen_slash_qnames
        ]
        if extra:
            lines.append(f"### {S['slash_only']}")
            for app_cmd in extra:
                desc = getattr(app_cmd, "description", "") or ""
                msg = getattr(desc, "message", desc)
                if isinstance(msg, str) and (has_key(msg, loc) or has_key(msg, "en")):
                    desc_text = _t(msg, loc)
                else:
                    desc_text = str(msg)
                _pfx = self.bot.get_command(getattr(app_cmd, "qualified_name", app_cmd.name))
                _fb2 = (
                    self._prefix_fallback_params(_pfx)
                    if _pfx is not None and not (getattr(app_cmd, "parameters", None) or [])
                    else None
                )
                lines.append(f"- {self._slash_usage(app_cmd, loc, fallback_params=_fb2)} — {desc_text}")
                lines += self._slash_param_details(app_cmd, loc, fallback_params=_fb2)
                # Slash-only komutlar da ayni sonuc fixture'ini alir.
                import fixtures as fx

                qname = getattr(app_cmd, "qualified_name", app_cmd.name)
                for row in fx.result_example(loc, qname):
                    lines.append(f"  - **{S['result_example']}:** {row}")
            lines.append("")
        return lines

    async def _modpanel_subviews(self, loc, S, cog):
        """Modpanel ic akislari: uye secimi + modallar + onay (not 4).

        Gercek view/modal siniflari yerellestirilmis loc ile kurulur;
        yalniz kullaniciya gorunen etiketler render edilir. Hicbiri
        kurulamazsa bolum "yalniz giris" oldugunu soyler.
        """
        lines: list[str] = [f"#### {S['panel_mod_sub']}"]
        rendered = 0
        owner_id = self.server.moderator.id
        uye = self.server.uye
        try:
            from Commands.administration.moderation import (
                MemberSelectView,
                ModConfirmView,
                ModUndoView,
                PurgeModal,
                ReasonModal,
                SlowmodeModal,
                TimeoutModal,
                UnbanModal,
            )
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] modpanel subviews unavailable: {exc!r}", file=sys.stderr)
            lines.append(S["panel_sub_note"])
            lines.append("")
            return lines
        # Harness v3 (E2-8): warn akisi da (uye secimi -> ReasonModal).
        for action in ("kick", "ban", "softban", "timeout", "untimeout", "warn"):
            try:
                rows = fmt_view(
                    MemberSelectView(action, cog, owner_id=owner_id, loc=loc)
                )
            except Exception as exc:  # pragma: no cover - savunma
                print(f"[snapshot] member select {action} failed: {exc!r}", file=sys.stderr)
                continue
            if rows:
                lines.append(f"**{action}**")
                lines += rows
                rendered += 1
        modal_factories = [
            lambda: ReasonModal("kick", uye, cog, loc=loc),
            lambda: ReasonModal("ban", uye, cog, loc=loc),
            lambda: ReasonModal("softban", uye, cog, loc=loc),
            lambda: ReasonModal("warn", uye, cog, loc=loc),
            lambda: TimeoutModal(uye, cog, loc=loc),
            lambda: UnbanModal(cog, loc=loc),
            lambda: PurgeModal(cog, loc=loc),
            lambda: SlowmodeModal(cog, loc=loc),
        ]
        for factory in modal_factories:
            try:
                rows = fmt_modal(factory())
            except Exception as exc:  # pragma: no cover - savunma
                print(f"[snapshot] modpanel modal failed: {exc!r}", file=sys.stderr)
                continue
            if rows:
                lines += rows
                rendered += 1
        # Harness v3 (E2-8): ModConfirmView her akis icin kendi summary
        # metniyle render edilir (purge ozeti gorunur), baglamsiz tek
        # genel onay yerine. Metinler urun anahtarlarindan uretilir.
        try:
            import discord as _discord

            from Commands.administration.moderation import _confirm_embed_text
            from core.i18n import t as _loc_t

            _reason_ex = {"tr": "örnek sebep", "en": "example reason", "de": "Beispielgrund"}.get(
                loc, "örnek sebep"
            )
            _mention = uye.mention
            _chan = self.server.kanal_genel.mention
            # Harness v5 (E4-21/C): irreversible bayraklari URUN gercegiyle
            # ayni olmali. Panel yolu: ReasonModal
            # `irreversible=(action != "ban")` (moderation.py:2269) ->
            # kick/softban/warn True, ban False (ban sonrasi ModUndoView
            # unban sunar); komut yollari da ayni (kick :332 True,
            # ban :424 False, softban :557 True). TimeoutModal :2312
            # False, PurgeModal :2344 True, nuke :2540 True; unban
            # (:2383) ve untimeout (:2443) bayrak gecmez -> None (jenerik
            # onay metni). Eskiden kick/softban/warn False ve ban True
            # basilyordu (urunle ters).
            _flows = [
                ("kick", _loc_t("mod.kick_confirm_summary", loc, mention=_mention, reason=_reason_ex), True),
                ("ban", _loc_t("mod.ban_confirm_summary", loc, mention=_mention, reason=_reason_ex), False),
                ("softban", _loc_t("mod.softban_confirm_summary", loc, mention=_mention, reason=_reason_ex), True),
                ("warn", _loc_t("mod.summary_action_reason", loc, mention=_mention, action="warn", reason=_reason_ex), True),
                ("timeout", _loc_t("mod.summary_timeout", loc, mention=_mention, minutes=10, reason=_reason_ex), False),
                ("untimeout", _loc_t("mod.summary_untimeout_panel", loc, mention=_mention), None),
                ("purge", _loc_t("mod.summary_purge", loc, channel=_chan, amount=25), True),
                ("unban", _loc_t("mod.summary_unban", loc, user_id=uye.id, reason=_reason_ex), None),
                ("nuke", _loc_t("mod.summary_nuke_panel", loc, channel=_chan), True),
            ]
            for _action, _summary, _irrev in _flows:
                try:
                    _emb = _discord.Embed(
                        title=_loc_t("mod.confirm_title", loc),
                        description=_confirm_embed_text(_summary, None, _irrev, loc),
                    )
                    _rows = fmt_embed(_emb)
                    _rows += fmt_view(
                        ModConfirmView(cog, owner_id=owner_id, action=_action, summary=_summary, loc=loc)
                    )
                except Exception as exc:  # pragma: no cover - savunma
                    print(f"[snapshot] modpanel confirm {_action} failed: {exc!r}", file=sys.stderr)
                    continue
                if _rows:
                    lines.append(f"**{_action}**")
                    lines += _rows
                    rendered += 1
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] modpanel confirm flows failed: {exc!r}", file=sys.stderr)
        # Harness v4 (E3-14): islem-sonrasi "Geri Al" ekrani (ModUndoView).
        # Onay ozetleri geri-alma butonunu vadeder; ban kapanis embed'i +
        # undo butonu gercek sinifla render edilir.
        try:
            import discord as _discord2

            from core.i18n import t as _loc_t2

            _undo_emb = _discord2.Embed(
                title=_loc_t2("mod.ban_done_title", loc),
                description=_loc_t2(
                    "mod.ban_done_body", loc, mention=uye.mention, reason=_reason_ex
                ),
            )
            _undo_rows = fmt_embed(_undo_emb)
            _undo_rows += fmt_view(
                ModUndoView(
                    cog,
                    owner_id=owner_id,
                    on_undo=None,
                    summary=_loc_t2("mod.ban_undo_summary", loc, mention=uye.mention),
                    cmd_name="unban",
                    loc=loc,
                )
            )
            if _undo_rows:
                lines.append("**undo**")
                lines += _undo_rows
                rendered += 1
            # Harness v6 (E5-C3): timeout undo kapanisi da render edilir.
            # Urunde timeout undo var (`_undo_timeout` + ModUndoView
            # cmd_name="untimeout", moderation.py:703-728); onay metni
            # "Geri Al"i vadeder ama ekran yalniz ban icin basiliyordu.
            _tundo_emb = _discord2.Embed(
                title=_loc_t2("mod.timeout_done_title", loc),
                description=_loc_t2(
                    "mod.timeout_done_body", loc, mention=uye.mention, minutes=10, reason=_reason_ex
                ),
            )
            _tundo_rows = fmt_embed(_tundo_emb)
            _tundo_rows += fmt_view(
                ModUndoView(
                    cog,
                    owner_id=owner_id,
                    on_undo=None,
                    summary=_loc_t2("mod.timeout_undo_summary", loc, mention=uye.mention),
                    cmd_name="untimeout",
                    loc=loc,
                )
            )
            if _tundo_rows:
                lines.append("**timeout undo**")
                lines += _tundo_rows
                rendered += 1
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] modpanel undo view failed: {exc!r}", file=sys.stderr)
        if not rendered:
            lines.append(S["panel_sub_note"])
        lines.append("")
        return lines

    def _setup_saved_example_rows(self, sys_type, loc):
        """Setup sistemi icin saved/quick_done kapanis embed ornegi (§4-5).

        Anahtar yoksa (language gibi) bos doner. Parametreli metinler
        fixture kanal/rol id'leriyle doldurulur.
        """
        try:
            import discord as _discord

            from core.i18n import has_key, t as _loc_t

            _dummy = {
                "channel": 2001,
                "category": 2002,
                "log_channel": 2003,
                "role": 4002,
                "hub": 2001,
                "mention": "<#2001>",
                "count": 0,
            }
            for kind in ("saved", "quick_done"):
                title_key = f"setup.{sys_type}.{kind}_title"
                body_key = f"setup.{sys_type}.{kind}_body"
                if has_key(title_key, loc) and has_key(body_key, loc):
                    try:
                        emb = _discord.Embed(
                            title=_loc_t(title_key, loc),
                            description=_loc_t(body_key, loc, **_dummy),
                        )
                    except Exception:  # pragma: no cover - parametre uyumsuzlugu
                        continue
                    return fmt_embed(emb)
            # Harness v4 (E3-15): saved_body_base bilesik dali (AutoMod).
            # Urun kapanisi base metin + kosullu log/whitelist satirlaridir
            # (setup.py); dummy id'lerle ayni bilezik kurulur.
            _base_key = f"setup.{sys_type}.saved_body_base"
            _title_key = f"setup.{sys_type}.saved_title"
            if has_key(_title_key, loc) and has_key(_base_key, loc):
                _fill = {**_dummy, "channel": 2003, "role": 4002}
                _desc = _loc_t(_base_key, loc)
                for _suffix in ("saved_log_line", "saved_whitelist_line"):
                    _line_key = f"setup.{sys_type}.{_suffix}"
                    if has_key(_line_key, loc):
                        try:
                            _desc += "\n" + _loc_t(_line_key, loc, **_fill)
                        except Exception:  # pragma: no cover - parametre
                            continue
                emb = _discord.Embed(title=_loc_t(_title_key, loc), description=_desc)
                return fmt_embed(emb)
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] setup saved example {sys_type} failed: {exc!r}", file=sys.stderr)
        return []

    async def _setup_subviews(self, loc, S):
        """Setup alt gorunumleri gercek dropdown callback'iyle (not 4)."""
        lines: list[str] = [f"#### {S['panel_setup_sub']}"]
        rendered = 0
        try:
            from Commands.administration.setup import SetupMainView
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] setup subviews unavailable: {exc!r}", file=sys.stderr)
            lines.append(S["panel_sub_note"])
            lines.append("")
            return lines
        probe_view = SetupMainView(self.bot, loc=loc)
        dropdown = next(
            (c for c in probe_view.children if getattr(c, "options", None)), None
        )
        if dropdown is None:
            lines.append(S["panel_sub_note"])
            lines.append("")
            return lines
        for opt in list(dropdown.options):
            view = SetupMainView(self.bot, loc=loc)
            sel = next(
                (c for c in view.children if getattr(c, "options", None)), None
            )
            if sel is None:
                continue
            sel._values = [opt.value]
            captured: dict = {}

            async def fake_edit(**kw):
                captured.update(kw)

            inter = SimpleNamespace(
                guild=self.server.guild,
                user=self.server.kurucu,
                channel=self.server.kanal_genel,
                response=SimpleNamespace(
                    edit_message=AsyncMock(side_effect=fake_edit),
                    defer=AsyncMock(),
                    send_message=AsyncMock(),
                ),
            )
            try:
                await sel.callback(inter)
            except Exception as exc:  # pragma: no cover - savunma
                print(f"[snapshot] setup subview {opt.value} failed: {exc!r}", file=sys.stderr)
                continue
            emb = captured.get("embed")
            vw = captured.get("view")
            rows = fmt_embed(emb)
            controls = fmt_view(vw)
            if not rows and not controls:
                continue
            label = f"{opt.emoji} {opt.label}" if getattr(opt, "emoji", None) else opt.label
            lines.append(f"**{label}**")
            lines += rows
            if controls:
                lines.append(f"**{S['controls']}**")
                lines += controls
            # Harness v3 (E2-8): Welcome modalı (yalnız dropdown view değil).
            if getattr(opt, "value", None) == "welcome":
                try:
                    from Commands.administration.setup import (
                        WelcomeMessageModal,
                        WelcomeSetupView,
                    )

                    _parent = WelcomeSetupView(self.bot, loc=loc)
                    lines += fmt_modal(WelcomeMessageModal(_parent, loc=loc))
                except Exception as exc:  # pragma: no cover - savunma
                    print(f"[snapshot] welcome modal failed: {exc!r}", file=sys.stderr)
            # Harness v3 (§4-5): kayit sonrasi kapanis ornegi.
            _saved_rows = self._setup_saved_example_rows(getattr(opt, "value", ""), loc)
            if _saved_rows:
                lines.append(f"**{S['panel_saved_example']}**")
                lines += _saved_rows
            rendered += 1
        # Harness v6 (E5-C8): durum ozetinin "sonrasi" hali de basilir.
        # Alt gorunumler baslangic (sahte guild) durumuyla render edilir;
        # urun ozeti kayit sonrasi flip'ler (SetupMenuView durum satirlari).
        # Ikinci hal, urunun kendi formatter'i (_format_system_status)
        # tumu kurulu durumla calistirilerek basilir ve etiketlenir.
        try:
            import discord as _discord4

            from Commands.administration.setup import (
                _SYSTEM_STATUS_ORDER,
                _format_system_status,
            )
            from core.i18n import t as _loc_t5

            _after_status = {key: True for key in _SYSTEM_STATUS_ORDER}
            _after_emb = _discord4.Embed(
                title=_loc_t5("setup.common.main_title", loc),
                description=(
                    _loc_t5("setup.common.main_desc", loc)
                    + "\n\n"
                    + _format_system_status(_after_status, loc)
                ),
            )
            _after_rows = fmt_embed(_after_emb)
            if _after_rows:
                lines.append(f"**{S['panel_status_after']}**")
                lines += _after_rows
                rendered += 1
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] setup status-after failed: {exc!r}", file=sys.stderr)
        if not rendered:
            lines.append(S["panel_sub_note"])
        lines.append("")
        return lines

    async def _giveawaypanel_subviews(self, loc, S):
        """Giveaway paneli ic akisi: buton -> baslatma formu -> onay (E2-8).

        Gercek view/modal siniflari loc ile kurulur; yalniz gorunen
        etiketler basilir. Hicbiri kurulamazsa bolum notu dusulur.
        """
        lines: list[str] = [f"#### {S['panel_giveaway_sub']}"]
        rendered = 0
        try:
            from Commands.giveaways import (
                GiveawayConfirmView,
                GiveawayStartModal,
                GiveawayStartPanelView,
            )
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] giveawaypanel subviews unavailable: {exc!r}", file=sys.stderr)
            lines.append(S["panel_sub_note"])
            lines.append("")
            return lines
        owner_id = self.server.kurucu.id
        channel = self.server.kanal_duyurular
        try:
            rows = fmt_view(
                GiveawayStartPanelView(self.bot, owner_id=owner_id, channel=channel, locale=loc)
            )
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] giveawaypanel view failed: {exc!r}", file=sys.stderr)
            rows = []
        if rows:
            lines += rows
            rendered += 1
        try:
            rows = fmt_modal(
                GiveawayStartModal(self.bot, owner_id=owner_id, channel=channel, locale=loc)
            )
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] giveaway modal failed: {exc!r}", file=sys.stderr)
            rows = []
        if rows:
            lines += rows
            rendered += 1
        try:
            rows = fmt_view(
                GiveawayConfirmView(
                    self.bot, owner_id, channel, secs=600, prize="Nitro",
                    winners_count=1, locale=loc,
                )
            )
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] giveaway confirm failed: {exc!r}", file=sys.stderr)
            rows = []
        if rows:
            lines += rows
            rendered += 1
        if not rendered:
            lines.append(S["panel_sub_note"])
        lines.append("")
        return lines


    async def _econpanel_subviews(self, loc, S, cog):
        """Ekonomi paneli ic akisi: Satin Al -> urun listesi -> onay (E5-C6).

        Gercek view siniflari (EconItemSelectView/EconConfirmView) loc ile
        kurulur; metinler urun anahtarlarindan uretilir. Urun akisi:
        btn_buy panel_shop_choose metni + SHOP_ITEMS secim menusunu acar,
        secim panel_buy_confirm kapanis/onayini gosterir.
        """
        lines: list[str] = [f"#### {S['panel_econ_sub']}"]
        rendered = 0
        try:
            import discord as _discord3

            from Commands.economy import (
                SHOP_ITEMS,
                EconConfirmView,
                EconItemSelectView,
                _fmt_num,
            )
            from core.i18n import t as _loc_t4

            owner_id = self.server.uye.id
            guild_id = self.server.guild.id
            options = [
                _discord3.SelectOption(
                    label=f"{it['name'][:100]}",
                    description=_loc_t4(
                        "economy.shop_price_only", loc, price=_fmt_num(it["price"], loc)
                    ),
                    value=k,
                )
                for k, it in SHOP_ITEMS.items()
            ][:25]
            lines.append(_loc_t4("economy.panel_shop_choose", loc))
            rows = fmt_view(
                EconItemSelectView(cog, owner_id, guild_id, "buy", options, loc=loc)
            )
            if rows:
                lines += rows
                rendered += 1
            _first_key = next(iter(SHOP_ITEMS))
            _first = SHOP_ITEMS[_first_key]
            _cemb = _discord3.Embed(
                title=_loc_t4("economy.panel_buy_confirm_title", loc),
                description=_loc_t4(
                    "economy.panel_buy_confirm_body",
                    loc,
                    item=_first["name"],
                    price=_fmt_num(_first["price"], loc),
                ),
            )
            rows = fmt_embed(_cemb)
            rows += fmt_view(
                EconConfirmView(cog, owner_id, "buy", _first_key, loc=loc)
            )
            if rows:
                lines += rows
                rendered += 1
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] econpanel subviews failed: {exc!r}", file=sys.stderr)
        if not rendered:
            lines.append(S["panel_sub_note"])
        lines.append("")
        return lines

    async def panels_section(self, loc, S):
        lines: list[str] = []

        async def render_callback(label, coro_factory, member, channel_store=None):
            lines.append(f"### {label}")
            store: list = []
            ctx = self.make_ctx(member, store)
            if channel_store is not None:
                ctx.channel = channel_store
                # Harness v4 (E3-17): her render basinda kanal gonderim
                # kaydi temizlensin; aksi halde onceki panelin (orn. TR
                # ticket paneli) gonderimi sonraki baslik altinda basilir.
                channel_store.sent.clear()
            try:
                await coro_factory(ctx)
            except Exception as exc:
                print(f"[snapshot] panel failed {label}: {exc!r}", file=sys.stderr)
                lines.append(S["unavailable"])
                lines.append("")
                return
            # Kanala gonderilen panel once, onay/cevap sonra render edilir
            # (gercek akis sirasi: once kanal paneli, sonra onay mesaji).
            if channel_store is not None:
                for _args, kw in channel_store.sent:
                    lines.extend(fmt_embed(kw.get("embed")))
                    controls = fmt_view(kw.get("view"))
                    if controls:
                        lines.append(f"**{S['controls']}**")
                        lines.extend(controls)
            for embed, view, content in _sent_embeds(store):
                if content:
                    lines.append(str(content))
                lines.extend(fmt_embed(embed))
                controls = fmt_view(view)
                if controls:
                    lines.append(f"**{S['controls']}**")
                    lines.extend(controls)
            lines.append("")

        # Moderasyon paneli
        mod_cmd = self.bot.get_command("modpanel")
        if mod_cmd is not None and mod_cmd.cog is not None:
            cog = mod_cmd.cog
            await render_callback(
                S["panel_mod"],
                lambda ctx, cog=cog: cog.modpanel.callback(cog, ctx),
                self.server.moderator,
            )
            # Harness v2 notu 4: panel ic akislari (uye secimi/modal/onay).
            lines += await self._modpanel_subviews(loc, S, cog)
        # Kurulum ana menusu
        setup_cmd = self.bot.get_command("setup")
        if setup_cmd is not None and setup_cmd.cog is not None:
            cog = setup_cmd.cog
            await render_callback(
                S["panel_setup"],
                lambda ctx, cog=cog: cog.setup_cmd.callback(cog, ctx),
                self.server.kurucu,
            )
            # Harness v2 notu 4: setup alt gorunumleri gercek callback ile.
            lines += await self._setup_subviews(loc, S)
        # Ekonomi paneli
        econ_cmd = self.bot.get_command("econpanel")
        if econ_cmd is not None and econ_cmd.cog is not None:
            cog = econ_cmd.cog
            await render_callback(
                S["panel_econ"],
                lambda ctx, cog=cog: cog.econpanel.callback(cog, ctx),
                self.server.uye,
            )
            # Harness v6 (E5-C6): econpanel ic akisi (Satın Al -> urun listesi).
            lines += await self._econpanel_subviews(loc, S, cog)
        # Çekiliş paneli: giriş + iç akış (buton -> form -> onay)
        give_cmd = self.bot.get_command("giveawaypanel")
        if give_cmd is not None and give_cmd.cog is not None:
            cog = give_cmd.cog
            await render_callback(
                S["panel_giveaway"],
                lambda ctx, cog=cog: cog.giveaway_panel.callback(cog, ctx),
                self.server.kurucu,
                channel_store=self.server.kanal_duyurular,
            )
            lines += await self._giveawaypanel_subviews(loc, S)
        # Bilet: bilgi paneli + kanala gonderilen destep paneli
        ticket_cmd = self.bot.get_command("ticket")
        if ticket_cmd is not None and ticket_cmd.cog is not None:
            cog = ticket_cmd.cog
            await render_callback(
                S["panel_ticket_info"],
                lambda ctx, cog=cog: cog.ticket_group.callback(cog, ctx),
                self.server.kurucu,
            )
            kanal = self.server.kanal_duyurular
            await render_callback(
                S["panel_ticket"],
                lambda ctx, cog=cog: cog.ticket_setup.callback(cog, ctx),
                self.server.kurucu,
                channel_store=kanal,
            )
        # Form girisleri
        lines.append(f"### {S['panel_form']}")
        try:
            import Commands.forms as forms_mod

            trigger_view = forms_mod.FormTriggerViewButton(
                {"form_id": "ornek-form", "form_type": 1}, [], self.bot, locale=loc
            )
            lines += fmt_view(trigger_view)
            review_view = forms_mod.AdminReviewView(self.bot, locale=loc)
            lines += fmt_view(review_view)
        except Exception as exc:
            print(f"[snapshot] form panels failed: {exc!r}", file=sys.stderr)
            lines.append(S["unavailable"])
        lines.append("")
        return lines

    def errors_section(self, loc, S):
        from discord.ext import commands as _commands
        from discord.ext.commands import BucketType

        from core.command_errors import build_error_message
        from core.checks import CommandNotAllowed

        lines: list[str] = []
        # Harness v2 notu 6: hata ornekleri tek fixture komutuna baglanmaz;
        # her hata turu farkli bir komutla orneklenir (kullanim satiri da
        # o komuta ait cikar).
        ban = self.bot.get_command("ban")
        timeout_cmd = self.bot.get_command("timeout")
        daily = self.bot.get_command("daily")
        warn_cmd = self.bot.get_command("warn")

        def render(label, error, command=None):
            lines.append(f"### {label}")
            ctx = self.make_ctx(self.server.uye)
            ctx.command = command
            embed, view, _kind = build_error_message(ctx, error, locale=loc)
            lines.extend(fmt_embed(embed))
            controls = fmt_view(view)
            if controls:
                lines.append(f"**{S['controls']}**")
                lines.extend(controls)
            lines.append("")

        render(S["err_unknown"], _commands.CommandNotFound("bilinmeyenkomutxyz"))
        render(
            S["err_no_perm"],
            _commands.MissingPermissions(["ban_members"]),
            command=ban,
        )
        render(
            S["err_not_allowed"],
            CommandNotAllowed(key="errors.special_role_required"),
            command=timeout_cmd,
        )
        # Gerekli arguman eksik: warn'un gercek parametresiyle ornekle.
        try:
            warn_param = next(iter(warn_cmd.params.values())) if warn_cmd else None
        except Exception:  # pragma: no cover - savunma
            warn_param = None
        if warn_param is not None:
            render(
                S["err_missing_arg"],
                _commands.MissingRequiredArgument(warn_param),
                command=warn_cmd,
            )
        # Harness v6 (E5-C1b): cooldown ornegi gunluk olcekli sureyle
        # basilir (urun daily cooldown'i 86400 sn; 37 sn ornegi
        # "yarin tekrar" kapanisi ile celisir gorunuyordu).
        cooldown_obj = _commands.Cooldown(1, 86400)
        render(
            S["err_cooldown"],
            _commands.CommandOnCooldown(
                cooldown_obj, retry_after=12 * 3600, type=BucketType.user
            ),
            command=daily,
        )
        # Harness v5 (E4-19/C): leveling rol-hiyerarsi hata dali. Urun,
        # botun ustundeki rol reward_add ile kaydedilmek istenirse
        # `leveling.reward.above_bot_*` hata embed'i basiyor
        # (Commands/leveling.py:956-967); bu yol onceden snapshot'ta
        # hic render edilmedigi icin P5 "uyari yok" bulgusu cikiyordu.
        # Metin gercek urun yardimcilariyla uretilir (leveling._err +
        # core.i18n.t), ornek rol fixture sunucusunun Uye roludur.
        try:
            from Commands.leveling import _err as _level_err
            from core.i18n import t as _loc_t3

            # Harness v6 (E5-C2): hata dali ikinci ornek rolu kullanir
            # (basari orneklerindeki 4003 ile ayni ID cakismasin).
            _role = getattr(self.server, "rol_uye2", self.server.rol_uye)
            _hier_embed = _level_err(
                _loc_t3("leveling.reward.above_bot_title", loc),
                _loc_t3(
                    "leveling.reward.above_bot_body", loc, role=_role.mention
                ),
                "/level reward_add",
            )
        except Exception as exc:  # pragma: no cover - savunma
            print(f"[snapshot] role hierarchy error failed: {exc!r}", file=sys.stderr)
            _hier_embed = None
        if _hier_embed is not None:
            lines.append(f"### {S['err_role_hierarchy']}")
            lines.extend(fmt_embed(_hier_embed))
            lines.append("")
        return lines

    def language_section(self, loc, S):
        import core.onboarding as ob
        from Commands.administration.language import LanguagePanelView

        lines: list[str] = []
        uye = self.server.uye
        lines.append(f"### {S['lang_gate']}")
        lines += fmt_embed(ob.build_language_gate_embed())
        gate_view = ob.LanguageGateView(uye.id, bot=self.bot, resolved_locale=loc)
        controls = fmt_view(gate_view)
        if controls:
            lines.append(f"**{S['controls']}**")
            lines += controls
        lines.append("")

        for label, member, can_manage in (
            (S["lang_panel_member"], uye, False),
            (S["lang_panel_admin"], self.server.kurucu, True),
        ):
            lines.append(f"### {label}")
            panel = LanguagePanelView(
                self.bot,
                member.id,
                active_locale=loc,
                user_locale=loc,
                guild_locale="en",
                guild_id=self.server.guild.id,
                can_manage=can_manage,
            )
            lines += fmt_embed(panel.build_embed())
            controls = fmt_view(panel)
            if controls:
                lines.append(f"**{S['controls']}**")
                lines += controls
            lines.append("")
        lines.append(S["lang_after"])
        return lines

    async def render_locale(self, loc) -> str:
        S = STRINGS[loc]
        self._fake_db.locale = loc
        _set_locale(loc)
        out: list[str] = [
            f"# {S['title']}",
            "",
            S["intro"],
            "",
        ]
        sections = []
        try:
            sections.append((S["help"], await self.help_section(loc, S)))
        except Exception as exc:
            print(f"[snapshot] help section failed ({loc}): {exc!r}", file=sys.stderr)
            sections.append((S["help"], [S["unavailable"]]))
        try:
            sections.append((S["tour"], self.tour_section(loc, S)))
        except Exception as exc:
            print(f"[snapshot] tour section failed ({loc}): {exc!r}", file=sys.stderr)
            sections.append((S["tour"], [S["unavailable"]]))
        try:
            sections.append((S["commands"], await self.commands_section(loc, S)))
        except Exception as exc:
            print(f"[snapshot] commands section failed ({loc}): {exc!r}", file=sys.stderr)
            sections.append((S["commands"], [S["unavailable"]]))
        try:
            sections.append((S["panels"], await self.panels_section(loc, S)))
        except Exception as exc:
            print(f"[snapshot] panels section failed ({loc}): {exc!r}", file=sys.stderr)
            sections.append((S["panels"], [S["unavailable"]]))
        try:
            sections.append((S["errors"], self.errors_section(loc, S)))
        except Exception as exc:
            print(f"[snapshot] errors section failed ({loc}): {exc!r}", file=sys.stderr)
            sections.append((S["errors"], [S["unavailable"]]))
        try:
            sections.append((S["language"], self.language_section(loc, S)))
        except Exception as exc:
            print(f"[snapshot] language section failed ({loc}): {exc!r}", file=sys.stderr)
            sections.append((S["language"], [S["unavailable"]]))

        # Yalnizca CamelCase cog sinif adlari (kategori etiketi olmayan cog'larda
        # baslik olarak siziyor) + bilinen ic adlar temizlenir; tek kelimelik
        # cog adlari mesru kullanici metninde de gecer, dokunulmaz.
        internal_names = sorted(
            {
                name
                for name in self.bot.cogs
                if re.match(r"[A-Z][a-z]+[A-Z]", name)
            }
            | _EXTRA_INTERNAL_NAMES
        )
        scrubbed = 0
        for title, body in sections:
            body, n = scrub_lines(body, loc, internal_names)
            scrubbed += n
            out.append(f"## {title}")
            out.append("")
            out += body
            out.append("")
        if scrubbed:
            print(
                f"[snapshot] scrubbed {scrubbed} internal name(s) for locale {loc}",
                file=sys.stderr,
            )
        return "\n".join(out).rstrip() + "\n"


async def _amain() -> dict[str, Path]:
    import fixtures as fx

    main_module, bot = await _build_bot()
    server = fx.make_example_server()
    snap = _Snapshot(main_module, bot, server)
    written: dict[str, Path] = {}
    try:
        for loc in LOCALES:
            text = await snap.render_locale(loc)
            path = _HERE / f"SURFACE-{loc}.md"
            path.write_text(text, encoding="utf-8")
            written[loc] = path
            print(f"[snapshot] wrote {path} ({len(text)} chars)")
    finally:
        await bot.close()
    return written


def main() -> dict[str, Path]:
    import asyncio

    return asyncio.run(_amain())


if __name__ == "__main__":
    main()
