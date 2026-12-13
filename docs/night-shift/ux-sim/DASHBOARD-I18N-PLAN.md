# DASHBOARD-I18N-PLAN — Web dashboard i18n kapsamı + dikey dil akışı

Kart: DASH-SCOPE `t_95d962b4` (araştırma+plan; ürün kodu yok).
Ölçüm tarihi: 2026-12-13 (yerel `main` merge sonrası, commit `749ca06` üstü çalışma ağacı).
Kaynaklar: bu kartın envanter ölçümü (§1), `docs/night-shift/i18n-research/`
(özellikle `04-admin-sunucu-dili.md` §4/§9, `ROADMAP.md` Faz 3),
`docs/night-shift/ux-sim/EVALUATION-R5.md` (bot yüzeyleri kapandı; dashboard
onun kapsamı değildi — §4 backlog'unda dashboard maddesi yok), ürün kodu
(kanıtlar satır numaralarıyla §2–§4'te).

## 0. Özet kararlar (önce sonuç)

| # | Karar | Öneri | Gerekçe (kısa) |
|---|---|---|---|
| K1 | Dashboard dil kaynağı | **Kullanıcı/tarayıcı tercihi** (`localStorage`, anahtar önerisi `kumiho_ui_lang`) > `navigator.language` > `en`. Guild dili zincire **girmez**. | Panel çok sunuculu bir araçtır; guild değişince panel dili fliplememeli; Login'de guild henüz yok (§3). |
| K2 | i18n yaklaşımı | **Hafif context sözlük** (bot `core/i18n.py` sözleşmesinin JS karşılığı) + i18next-uyumlu API yüzeyi; i18next'e göç kapısı W2 sonrası ölçülür. | Sıfır yeni bağımlılık, Vite/React 19 build'ine dokunmaz, `{param}` interpolasyonu botla birebir, namespace dosyaları kart-paralelliğini korur (§4). |
| K3 | İlk dikey dilim | **SettingsPage "Sunucu Dili" bloğu** + web API `GET` (additive) / `POST /api/settings/language/{guild_id}`. | Bot tarafı (`/language`, setup paneli, `guild_preferences`) canlı; eksik halka yalnız web (§2, §5). |
| K4 | POST whitelist | İlk dilimde **`en` \| `tr`** (Discord seçicileriyle parity); GET depodaki kodu olduğu gibi döner (`de` gelirse UI "mevcut ama seçilemez" gösterir). | Çekirdek `de` destekler ama `/language` + setup seçicileri yalnız tr/en sunar; web tek başına `de` yazarsa Discord UI gösteremez (§5.4/D1). |
| K5 | Yetki | POST = `verify_write_access` (read → 403). Owner-only **değil**. | I18N-4 §3.2 kararı; şalter/kanal yazanla aynı kapı (§5.2). |
| K6 | Panel dili ≠ sunucu dili | Aynı sayfada iki ayrı kontrol, ayrı etiketler ("Panel dili" / "Sunucu dili"); sunucu dili kaydedilince panel dili **değişmez**. | İki kavramın tek kontrolde karışması en büyük UX riski (§3.3, §5.5). |

Kapsam dışı (bu planın uygulama kartlarına bırakılmadı, ayrıca işaretlendi):
charts altındaki `Intl` sabitleri (`en-US`), web API hata `detail` metinlerinin
tümü, bot tarafı seçici listelerinin çekirdek listesiyle
birleştirilmesi (§7 D1).

---

## 1. Envanter (ölçüldü)

### 1.1 Yöntem ve sınırları

- Evren: `web/dashboard/src` altında `.js/.jsx/.ts/.tsx` — **121 dosya**.
  Bunun **74'ü `components/charts/`** (visx/d3 grafikleri; TR karakteri **0**).
  Ürün kodu sayılan kalanı: **47 dosya** (pages 18, components-non-chart 17,
  layouts 2, root 4, hooks 1, lib 1, utils 4). Kart metnindeki "46 dosyanın
  38'i" ifadesi bu sayımla uyumlu (fark: sayım birimine göre 1 dosya).
- İki ölçüm aynı koşuda üretildi:
  1. **TR-karakter satırı**: `[çÇğĞıİöÖşŞüÜ]` içeren satır sayısı (yorumlar dahil).
  2. **Görünür-proxy satır**: TR karakteri tırnak içi string'de veya JSX metninde
     (`>…<`) olan satır sayısı. Bu bir **alt sınırdır**: TR karakteri içermeyen
     Türkçe string'ler ("Kaydet", "Geri Al", "Ara", "Tümü" gibi — `ü` hariç
     çoğu) ve çok satırlı JSX metinleri yakalanmaz; yorum içindeki tırnaklı
     ifade bir yanlış pozitif üretebilir (aşağıda elle düzeltildi).
- Elle düzeltme: TR satırı yalnız **yorum** olan 4 dosya görünür kümeden
  çıkarıldı: `config.js` (12 satırın tamamı yorum), `components/DitherFox.jsx`
  (6), `components/TailMark.jsx` (2), `App.jsx` (1).
- Sonuç: TR karakteri içeren **38 dosya**; bunların **34'ü** kullanıcıya
  görünür TR string taşıyor (proxy ile). Toplamlar: 625 TR-karakter satırı,
  467 görünür-proxy satır (elle düzeltme sonrası yaklaşık; config.js'in 1
  yanlış-pozitif satırı düşüldü). Uygulama kartları kendi dosyasında
  string-literal bazlı kesin sayımı ayrıca çıkarmalı (§6 kabul ölçütü).

Kategori özeti:

| Kategori | Dosya | TR-karakterli dosya | Görünür dosya | Görünür satır | Toplam satır |
|---|---|---|---|---|---|
| pages | 18 | 18 | 18 | 349 | 4.879 |
| components (charts hariç) | 17 | 14 | 12 | 107 | 2.608 |
| layouts | 2 | 1 | 1 | 4 | 261 |
| root | 4 | 3 | 2 | 4 | 263 |
| utils | 4 | 2 | 2 | 4 | 101 |
| hooks + lib | 2 | 0 | 0 | 0 | 80 |
| **Ürün kodu ara toplamı** | **47** | **38** | **34** | **~467** | **8.192** |
| components/charts | 74 | 0 | 0 | 0 | 15.734 |

Kök neden: dashboard'da i18n kütüphanesi ve sözlük **yok** (`package.json`
bağımlılıklarında çeviri paketi yok; §4). String'ler JSX metni, `label/desc`
sabit dizileri, `alert(...)` ve hata fallback'leri olarak gömülü.

### 1.2 Dosya bazında envanter (görünür-proxy satır ↓)

| # | Dosya | Görünür | TR-satır | Satır | Not |
|---|---|---|---|---|---|
| 1 | `pages/SettingsPage.jsx` | 80 | 108 | 786 | Kategori şalterleri (`CATEGORIES:77-87`, `SETTINGS_MAP:91-139`), ticket/özel-oda blokları, `alert` başarı/hata metinleri. **İlk dikey dilim hedefi.** |
| 2 | `pages/OverviewPage.jsx` | 48 | 49 | 246 | Giriş ekranı istatistik etiketleri. |
| 3 | `pages/FormManagementPage.jsx` | 32 | 42 | 420 | Form listesi/sihirbaz metinleri. |
| 4 | `components/SettingsModal.jsx` | 30 | 30 | 233 | ⚠️ **İmport eden yok** (src genelinde arama: yalnızca kendi tanımı). Ölü kod adayı — çevirmeden önce kullanım kararı gerekir (D5). |
| 5 | `pages/PanelAuthPage.jsx` | 25 | 28 | 484 | Yetki yönetimi; `confirm/alert` metinleri dahil. |
| 6 | `pages/OdaLogPage.jsx` | 23 | 31 | 341 | `RoomAdminPanel` + `RoomSettingsModal` gömülü. |
| 7 | `pages/BannerUpload.jsx` | 23 | 26 | 474 | Herkese açık token sayfası (provider dışı dal, §3.4). |
| 8 | `pages/CommandManagementPage.jsx` | 20 | 32 | 645 | Satır sayısı küçük ama admin-kritik; hata metinleri (`setSaveError` zinciri) yoğun. |
| 9 | `components/UserLookPanel.jsx` | 18 | 31 | 361 | `LogSystemLayout` içinde render (`LogSystemLayout.jsx:222`). |
| 10 | `components/RoomSettingsModal.jsx` | 15 | 22 | 251 | Yalnız `OdaLogPage:331`. |
| 11 | `pages/ServerLogPage.jsx` | 13 | 13 | 118 | Log sayfaları (12–19) ortak desende. |
| 12 | `components/LogSidebar.jsx` | 12 | 13 | 65 | Tüm log sayfalarının ortak kenar çubuğu. |
| 13 | `pages/RoleLogPage.jsx` | 11 | 15 | 236 | |
| 14 | `components/RoomAdminPanel.jsx` | 10 | 14 | 184 | Yalnız `OdaLogPage:321`. Başarı mesajı ayrı `success` state deseniyle (önceki kart). |
| 15 | `pages/ModLogPage.jsx` | 10 | 12 | 121 | |
| 16 | `pages/WarnLogPage.jsx` | 10 | 12 | 138 | |
| 17 | `pages/AppLogPage.jsx` | 10 | 10 | 96 | |
| 18 | `pages/VoiceLogPage.jsx` | 9 | 13 | 243 | |
| 19 | `pages/TicketLogPage.jsx` | 9 | 9 | 97 | |
| 20 | `components/GlobalTimePicker.jsx` | 8 | 9 | 148 | Ortak bileşen. |
| 21 | `pages/LoginPage.jsx` | 7 | 12 | 130 | Az satır ama **ilk ekran** + unauthed dal. |
| 22 | `pages/CallbackPage.jsx` | 7 | 7 | 79 | Unauthed dal. |
| 23 | `components/MainSidebar.jsx` | 6 | 9 | 115 | Az satır ama **her sayfada**; nav etiketleri + marka alt yazısı. |
| 24 | `pages/MessageLogPage.jsx` | 6 | 6 | 146 | |
| 25 | `pages/InviteLogPage.jsx` | 6 | 6 | 79 | |
| 26 | `layouts/LogSystemLayout.jsx` | 4 | 6 | 232 | Log kabuğu. |
| 27 | `utils/channelLabel.js` | 3 | 8 | 24 | "`Silinmiş kanal (…)`" kullanıcı etiketi — küçük ama ortak. |
| 28 | `components/DiscordMention.jsx` | 3 | 3 | 79 | |
| 29 | `GuildContext.jsx` | 3 | 3 | 113 | Hata fallback'leri (`'Sunucu listesi yüklenemedi…'`). |
| 30 | `components/LogGanttChart.jsx` | 2 | 2 | 457 | Charts dışı tek Gantt bileşeni. |
| 31 | `utils/apiError.js` | 1 (+12 yorum) | 12 | 26 | `GENERIC_API_ERROR` tek sabiti tüm panelde — ortak anahtar adayı. |
| 32 | `components/TimelineMinimap.jsx` | 1 | 6 | 189 | |
| 33 | `components/GlobalTagSelector.jsx` | 1 | 2 | 130 | |
| 34 | `components/LogPageLayout.jsx` | 1 | 1 | 78 | |

Yorum-only (görünür değil, çeviri gerektirmez; kod-İngilizcesi standardı
ayrı iş): `config.js` (12), `components/DitherFox.jsx` (6), `components/TailMark.jsx` (2), `App.jsx` (1).

TR string içermeyen ürün dosyaları: `hooks/useLogFilter.js`, `lib/utils.ts`,
`utils/discord.js`, `utils/time.js`, `components/EventCheckboxFilter.jsx` vb. —
kesin liste koşu çıktısında sıfır-satırlı olarak doğrulandı (charts 74 dosya
hariç tutuldu çünkü hepsi TR-suz).

### 1.3 Öncelik sırası (sayı × yüzey önemi)

Sayı tek başına sıralamaz; ilk ekran / her-ekran / admin-kritik yüzeyler öne çekildi:

1. **P0 — SettingsPage** (80): en büyük küme + dikey dilimin kendisi.
2. **P0 — MainSidebar + LoginPage** (6+7): her ekranda / ilk ekranda; küçük, erken zafer.
3. **P0 — ortak utils** (`apiError`, `channelLabel`, `GuildContext` fallback'leri):
   küçük ama tüm sayfaların hata/etiketi buradan geçer; foundation kartında `common` namespace'i.
4. **P1 — OverviewPage** (48): giriş ekranı.
5. **P1 — CommandManagementPage** (20): sayı küçük, risk yüksek (yanlış çevrilmiş
   kaydet/hata metni admini yanlış yönlendirir); hata zinciriyle birlikte ele alınmalı.
6. **P1 — PanelAuthPage** (25): yetki yüzeyi; `confirm` metinleri kritik.
7. **P1 — FormManagementPage** (32).
8. **P2 — log kümesi**: önce ortaklar (`LogSystemLayout`, `LogSidebar`, `LogPageLayout`,
   `UserLookPanel`), sonra 10 log sayfası tek dalga paralel (§6 DASH-I18N-9/10).
9. **P2 — Oda kümesi** (`OdaLogPage` + `RoomAdminPanel` + `RoomSettingsModal`): üçü
   birbirine gömülü, aynı dalgada ama dosya-disjoint kartlarla.
10. **P2 — BannerUpload + CallbackPage**: unauthed dal; provider hoisting sonrası (§3.4).
11. **P3 — SettingsModal**: önce canlı mı kararı (D5); ölü ise çevirme, silme kartı.
12. **P3 — charts `Intl('en-US')` sabitleri** (`chart-formatters.ts:1-21`,
    `gantt/gantt-axis.tsx:15-21` vb.): TR string değil, biçimlendirme dili;
    ayrı backlog (§7).

---

## 2. Bot tarafı teşhisi (guild dili bugün ne?)

Bot i18n'i **canlı ve sözleşmesi net**; dashboard bu sözleşmeye bağlanmalı,
yeni icat etmemeli:

- **Çekirdek** (`core/i18n.py`): `SUPPORTED_LOCALES = ("en","tr","de")`,
  `DEFAULT_LOCALE = "en"` (satır 29-30). `t(key, locale, **params)`:
  locale → `en` → anahtarın kendisi fallback'i; `{param}` interpolasyonu;
  eksik parametre metinde kalır + bir kez uyarı (129-184). Sözlükler:
  `locales/tr.json` 2911, `en.json` 2922, `de.json` 2922 anahtar (flatten;
  EVALUATION-R5 §Sayısal Özet ile aynı).
- **Depo/çözüm zinciri** (`core/i18n_store.py:3-17,155-173`):
  otomatik kayıt (slash `interaction.locale`, yalnız korumasız satırda) →
  `user_preferences.locale` → `guild_preferences.default_locale` → `en`.
  TTL: kullanıcı 600 sn, guild 1800 sn, DB hatası negatif-önbellek 60 sn.
  DB hatası asla yükselmez, zincir alta düşer.
- **Şema** (`core/database.py:302-308`): `guild_preferences(guild_id PK,
  default_locale VARCHAR2(10) DEFAULT 'en', updated_at)`; `_ensure_i18n_tables`
  açılışta idempotent yaratır (00955 yutulur). `set_guild_locale` SQL'i:
  `INSERT OR REPLACE … (guild_id, default_locale, updated_at) VALUES (?,…,SYSTIMESTAMP)` (440-446).
- **`/language`** (`Commands/administration/language.py`): ephemeral panel,
  kişisel seçim (`explicit`) + Geri Al + Sıfırla; `manage_guild`i olana
  **sunucu varsayılanı** butonları + onay adımı + mod-log audit embed'i
  (`send_guild_locale_audit:82`). Açılışta bir kez mevcut guild'lere
  `default_locale='tr'` backfill (satırı olan ezilmez; 458-475).
- **Setup paneli** (`Commands/administration/setup.py:2221-2327`):
  `LanguageSetupView` + `LanguageSelect` (seçenekler `en`,`tr`), callback'te
  ikinci yetki denetimi (`_setup_interaction_allowed`), onay yeni dilde,
  audit best-effort. Fabrika reset'i dili silmez (ayrı tablo; `locales/*/setup.*.reset_note`).
- ⚠️ **Seçici/çekirdek uyumsuzluğu**: çekirdek `de` destekler ve `de.json`
  tamdır ama **kullanıcıya dönük iki seçici de yalnız `tr`/`en` sunar**:
  `/language` `SUPPORTED=("tr","en")` + `ENDONYMS` (language.py:33-34);
  setup `LANGUAGE_ENDONYMS={"tr","en"}` + seçenekler `en,tr` (setup.py:2218,2226-27).
  Web dilimi bu uyumsuzluğu büyütmemeli; bkz. K4/D1.

**Web tarafı bugün (ölçüldü):** `web/api/main.py`'de `language|default_locale|guild_preferences`
arama sonucu **0**. `GET /api/settings/{guild_id}` (1838-1893) yalnız
`settings/channels/private_voice/ticket_settings` döner; dil alanı yok.
SettingsPage'de dil bloğu yok. Yani I18N-4 §4'teki web önerisi **henüz
uygulanmadı**; ROADMAP Faz 3'teki "Web panelden dil ayarı Faz 3 sonrası
opsiyonel" (ROADMAP.md:36) maddesi açık backlog olarak duruyor. Bu planın
ilk dilimi o maddedir.

---

## 3. Dashboard dil tercihi teşhisi + öneri

### 3.1 İki farklı "dil" var, karıştırma

| | Panel dili (dashboard chrome) | Sunucu dili (guild default) |
|---|---|---|
| Kimi etkiler | Paneli kullanan adminin ekranı | Tercihi olmayan üyelerin bot yanıtları + paylaşılan yüzeyler |
| Nerede saklanır (öneri) | Tarayıcı `localStorage` | `guild_preferences.default_locale` (var) |
| Nerede değişir | Paneldeki dil değiştirici | `/language` (yönetici butonları), `f.setup` > Dil, **web SettingsPage (yeni)** |
| Bot zincirindeki yeri | **Yok** (bot bu tercihi okumaz) | 2. halka: kullanıcı > **guild** > en |

### 3.2 Önerilen çözüm zinciri (panel)

```
localStorage[kumiho_ui_lang]  (açık kullanıcı tercihi)
  > navigator.language        (normalize: tr-TR→tr, en-US→en, de-DE→de; desteklenmeyen→alt halka)
  > "en"                      (bot DEFAULT_LOCALE ile aynı son halka)
```

- **Guild varsayılanı zincire bilinçli olarak alınmadı.** Gerekçeler:
  1. Panel tek tarayıcıda birden çok guild yönetir (`GuildContext.activeGuildId`
     + sunucu değiştirici, MainSidebar "Seçili Sunucu"); guild halka olsaydı
     sunucu değiştirmek panel dilini sessizce flip'lerdi.
  2. Login/Banner/Callback yüzeylerinde guild bağlamı yok; zincir orada da çalışmalı.
  3. Panel bir **kullanıcı aracı**, guild içeriği değil. Bot tarafındaki guild
     halkası "henüz seçim yapmamış üye" içindir; panel kullanıcısı seçim yapabilecek kişidir.
- **`/language` ile parity**: ilk halka semantiği aynı (açık tercih her şeyi ezer,
  sıfırla = kaldır → sonraki halkaya düş, dil adları endonym görünür). Fark:
  botta 2. halka guild, panelde `navigator` — çünkü panelde "ekranda bakan tek
  kişi" Discord'daki gibi guild üyesi değil, oturum sahibi admin.
- **Sunucu tarafı kullanıcı tercihi (`user_preferences`) panel için kullanılmaz**
  (ilk dilimde): aynı satır bot auto-record ile yazılıyor (`interaction.locale`);
  bağlanırsa Discord istemci dili panel dilini flip'ler ve panel tercihi bot
  DM dilini değiştirir — iki yönlü sürpriz. İleride "cihazlar arası senkron"
  istenirse ayrı karar (§7 D6).
- Depo deseni hazır: `localStorage` bugün `kumiho_token` ve
  `kumiho_active_guild` için kullanılıyor (`App.jsx:22`, `GuildContext.jsx:11,39,100`;
  logout'ta guild anahtarı temizleniyor `config.js:66,75`). Dil anahtarı
  logout'ta **temizlenmez** (tarayıcı tercihi oturumdan bağımsız; token deseni kopyalanmaz).
- İlk çalıştırma: anahtar yoksa `navigator` konuşur. Mevcut TR kullanıcıların
  tarayıcı dili çoğunlukla `tr-*` olduğu için geçiş görünmez olur. Sessiz
  `'tr'` seed'i **önerilmez** (EN tarayıcılı kullanıcıyı ezerdi). D4'te karar kaleminde.

### 3.3 Değiştirici yerleşimi

- Oturum içi: `MainSidebar` alt bilgi alanı (Çıkış Yap yanı) — yeni
  `LanguageSwitcher` bileşeni, endonym seçenekler (Türkçe/English/Deutsch),
  aktif işaretli. Sidebar zaten her sayfada.
- Oturum dışı: `LoginPage` köşesi (aynı bileşen). Login'de guild yok; bu,
  guild'in zincire alınmamasının pratik kanıtı.
- SettingsPage'deki "Sunucu Dili" bloğu **ayrı kontrol** ve ayrı etiketle (§5.5);
  değiştiricinin yerine geçmez.

### 3.4 Provider yerleşimi tuzağı (ölçüldü, önemli)

`GuildProvider` yalnız **oturumlu dalda** var: `App.jsx:24-31` (unauth:
Login/Banner/Callback, providersız) vs `App.jsx:35` (`<GuildProvider>`).
Dil provider'ı GuildProvider'ın **içine** konursa Login/Banner/Callback
dilsiz kalır. Foundation kartı provider'ı `main.jsx`'te `<BrowserRouter>`
içine (iki dalın üstüne) taşımalı ya da App'te her iki dalı saracak şekilde
yerleştirmeli. Bu, foundation kartının kabul ölçütlerinden biridir (§6).

---

## 4. Yaklaşım önerisi: hafif context vs i18next

Ölçülen zemin: Vite 5 + React 19.2 + Tailwind 4 (`web/dashboard/package.json`,
`vite.config.js` — i18n eklentisi yok), TypeScript derleyicisi yok
(yalnız `@types/*`; `.ts/.tsx` charts için), test = `node --test` ile yalnız
iki utils testi. `npm view` ölçümü (2026-12-13): `i18next@27.2.12`
unpacked 634.410 bayt, `react-i18next@18.0.3` unpacked 496.030 bayt
(peer: react ≥18 ✓, i18next ≥27 ✓, typescript **optional** ✓ — derleyici
yokluğu engel değil). Paketli (min+gzip) boyutu bu kartta **ölçülmedi**;
hangi yaklaşım seçilirse seçilsin foundation kartı önce/sonra `npm run build`
çıktı boyutu farkını kaydetmeli (charts zaten ağır; admin paneli herkese
açık landing değil).

| Ölçüt | A) Hafif context sözlük (önerilen) | B) i18next + react-i18next |
|---|---|---|
| Yeni bağımlılık | **0** (lockfile/CI dokunmaz) | 2 paket + lockfile yenileme; tarball unpacked ~1,13 MB (paketli boyut ölçülmeli) |
| Bot sözleşmesiyle uyum | `t(key,{param})`, `{param}`, locale→en→key fallback birebir aynı mental model (`core/i18n.py`) | `{{param}}` interpolasyonu, `Trans` bileşeni, çoğul kuralları — güçlü ama bot ile çift sözleşme |
| Tespit zinciri (K1) | ~20 satır saf fonksiyon, `node --test` ile birim test edilebilir | `i18next-browser-languagedetector` ek paketi ya da elle aynı iş |
| Dosya-paralelliği | Aynı: `locales/{tr,en,de}/<namespace>.json` | Aynı: namespace dosyaları |
| React dışı kullanım (`apiError.js`, `channelLabel.js`) | Singleton `t()` zaten var (tasarım gereği) | `i18n.t` singleton da var; kazanç yok |
| Çoğul/format ihtiyacı | Bugün yok: string'ler etiket/açıklama; tarih/sayı zaten `Intl.*` ile (charts'ta sabit `en-US`, §7) | Çoğul kuralları/endonym biçim hazır — ihtiyaç doğarsa B'ye geçmek ucuz |
| Uzun vadeli risk | Ev yapımı çoğul gerekirse yeniden yazma baskısı (K2 kapısı bunu yakalar) | Sürüm çalkantısı (i18next 27/react-i18next 18), öğrenme yüzeyi yeni kartlara |
| Test | Saf fonksiyonlar node testine girer (mevcut desen) | Component testi altyapısı yok; mock yükü |

**Karar (K2): A.** Gerekçe: işin %90'ı string çıkarma + çeviri; kütüphane
seçimi o işi ucuzlatmıyor. A, botun kanıtlanmış sözleşmesini aynalar, sıfır
bağımlılıkla CI/deploy'a dokunmaz ve API yüzeyi (`t(key, params)`,
namespace'ler, `useTranslation`-benzeri hook) i18next'e birebir taşınabilir
şekillidir. **Göç kapısı:** W2 kartları biterken çoğul/fallback-lazy ihtiyacı
çıkarsa (bkz. D2) B'ye geçiş tek foundation kartıyla yapılır; namespace
JSON'ları aynen taşınır.

Tasarım iskeleti (foundation kartı bunu uygular; bu kart kod yazmaz):

```
web/dashboard/src/i18n/
  i18n.js          # singleton: getLocale/setLocale/t(key,params)/subscribe + detector (saf, testli)
  LocaleContext.jsx# LocaleProvider (main.jsx seviyesinde) + useLocale() hook
  locales/tr/{common,settings,commands,login,overview,forms,panel-auth,logs-*}.json
  locales/en/…  locales/de/…
```

- Anahtarlar bot deseniyle noktalı ve alan bazlı: `settings.language.title`,
  `common.error_generic`, `commands.roles_load_failed`… Namespace dosyası =
  sayfa/bileşen; **tek dev JSON yok** (paralel kartlar aynı dosyaya yazmaz).
- Interpolasyon `{param}` (çift süslü değil) — bot parity; JSX template
  literal dönüşümünde kaçış tuzağına lint/grep kabul ölçütü konur (§6).
- Eksik anahtar: aktif → `en` → anahtarın kendisi (botla aynı), dev'de `console.warn` bir kez.

---

## 5. İlk dikey dilim spec'i — SettingsPage "Sunucu Dili"

Hedef: admin, webden guild varsayılan dilini görür ve değiştirir; panel dili
değişmez; bot tarafındaki `/language` + setup paneliyle aynı tablo, aynı
değerler, aynı yetki ruhu. (I18N-4 §4/§9.3'ün web maddesinin somut hali.)

### 5.1 GET — mevcut settings yanıtına additive alan (birincil)

`GET /api/settings/{guild_id}` (mevcut, `verify_guild_access`) yanıtına:

```jsonc
{ "guild_id": "…", "settings": {}, "channels": {}, "private_voice": {},
  "ticket_settings": {}, "language": "tr" }   // "tr"|"en"|"de"|null
```

- `language`: `guild_preferences.default_locale`, normalize edilmiş ham kod
  (çekirdek listesine indirgeme GET'te **yapılmaz**; depoda `de` varsa `de`
  döner — K4). Satır yoksa `null` (zincir EN'e düşer; UI bunu "varsayılan (EN)" diye gösterir).
- DB bağlantısı yoksa mevcut davranış korunur: alanlar boş/`null` (endpoint
  500'e dönmez; 1839-1893 mevcut graceful deseni). Dil okuması **kendi
  try bloğunda** olmalı: `guild_preferences` tablosu yoksa settings'in geri
  kalanı ölmemeli, `language: null` + `logger.warning(exc_info=True)`.
- Eski istemciler alanı yok sayar (additive, kırılma yok).

### 5.2 POST — yazma (dedicated)

`POST /api/settings/language/{guild_id}` — mevcut toggle/channel/ticket
POST'larının yanına (`web/api/main.py` 1985+, 1905+ desenleri):

| Öğe | Sözleşme |
|---|---|
| Yetki | `verify_write_access` (591-593): `guild_permission ∈ {write, owner}`; `read` → **403**. Owner-only değil (K5). |
| Gövde | `{"language": "tr"}` — yeni `class LanguageUpdate(BaseModel): language: str` (TicketSettingsUpdate deseni, 1895). |
| Normalize | `str.strip().lower()`, `-`/`_` öncesi parça (`tr-TR`→`tr`, `EN`→`en`) — `core/i18n.py:78-91` aynısı. |
| Whitelist | Normalize sonrası `{"en","tr"}` dışında → **400** `detail` (aşağıda). `de` ilk dilimde 400 (K4/D1). |
| Yazma | `INSERT OR REPLACE INTO guild_preferences (guild_id, default_locale, updated_at) VALUES (?, ?, SYSTIMESTAMP)` — `core/database.py:444-445` SQL'i birebir. Tek tablo; `log_settings` senkronu **yok**. |
| Başarı | `200 {"status":"ok","guild_id":"…","language":"tr"}` (ticket POST'unun `{"status":"ok"}` desenine echo ekli). Aynı değer POST = idempotent 200. |
| DB yok | **500** (mevcut POST'ların deseni: `get_db_connection()` falsy → 500 "Veritabanına bağlanılamadı" 1991-1993). |
| DB hata | **500** + `logger.error(..., exc_info=True)` (1941-1943 deseni). |
| Geçersiz | **400**. Yeni endpoint'te `detail` **sabit kod** önerilir: `"invalid_language"` — gerekçe: `apiError.js` backend `detail`'ini ham basıyor; panel EN iken TR detay sızmasın diye frontend kodu `t()` ile çevirir. (Eski endpoint'lerin TR detayları backlog, §7.) |
| Audit | İlk dilimde **DB-only + `logger.info`** (actor `payload.user_id`, eski→yeni). Discord mod-log embed'i bu dilimde yok (web süreci bot nesnesine sahip değil; REST mesajı ayrı kart — D3). I18N-4 §7.4 açık sorusuyla aynı çizgi. |
| Tablo yoksa | API açılışta DDL yapmaz (şema kapısı insan/DBA'da — `database.py` `_ensure` deseni botta). INSERT hata verirse 500 + log; deploy notunda "bot bir kez çalışmış olmalı / tablo hazır" şartı yazılır (D3'te lehte/aleyhte tartışma). |

Opsiyonel simetri: `GET /api/settings/language/{guild_id}` →
`{"guild_id","language","supported":["tr","en"]}`, `verify_guild_access`,
aynı okuma yardımcısıyla. **Öneri: yap** — ucuzdur, tek okuma yardımcısı
(`_read_guild_language(cursor, guild_id)`) iki GET'i besler ve SettingsPage
dışı tüketiciler (gelecekte mobil/başka panel) tek sözleşmeyle okur.
Additive alan yine de eklenir (SettingsPage tek fetch ile yaşar).

### 5.3 Bot önbellek gerçeği (kabul edilmeli)

Web yazması bot sürecinin `i18n_store` guild cache'ini (TTL **1800 sn**,
`i18n_store.py:34`) düşürmez — süreçler arası geçersiz kılma yok. Sonuç:
webden dil değiştiren admin, bot yanıtlarında eski dili **en fazla ~30 dk**
görebilir; web GET'i DB'den taze okuduğu için web her zaman doğru gösterir.
Bu, ilk dilimde **kabul edilen** sınırlamadır ve planda gizlenmez; takip
seçenekleri: (a) TTL düşürme, (b) web yazmasında bot API'sine invalidate
çağrısı (yeni yüzey), (c) olduğu gibi bırak. Karar D3/D6 kümesinde; UI
metni bu gecikmeyi vaat etmemeli ("kaydedildi" = DB yazıldı, o kadar).

### 5.4 `de` değeri gelirse UI davranışı

GET `de` (veya whitelist dışı herhangi bir kod) dönerse: blok geçerli değeri
endonym olmayan ham kod + "bu dil panelden seçilemez" notuyla gösterir,
seçenekler yine `tr/en` sunar, Kaydet yalnız kullanıcı yeni seçim yaparsa
aktif. Kırpma/coerce yok (sessiz `en`'e düşürme kanıtı bozar).

### 5.5 UI akışı (SettingsPage.jsx)

Sayfadaki mevcut yapıyı bozmadan (`fetchSettings:196` zaten tek GET atıyor;
h1:349, kategori şalterleri, ticket/özel-oda blokları) **yeni bağımsız blok** —
şalter kategorisine bağlı değil, sayfada her zaman görünür:

1. **Başlık** `settings.language.title` ("Sunucu Dili") + tek cümle açıklama:
   botun, kendi dilini seçmemiş üyeler için hangi dili konuşacağı
   (bot `lang.guild_confirm_body` metninin panel karşılığı). İkinci cümle
   sınır: "Bu, panelin dilini değiştirmez; kendi diliniz için aşağıdaki/kenardaki panel dili değiştiricisini kullanın."
2. **Seçim**: iki radyo satırı, endonym etiketler (`Türkçe`/`English`),
   `aria-checked`, mevcut değer ✅ ile işaretli (setup paneli deseni).
   `null` ise hiçbiri işaretli değil + "Varsayılan: English" ipucu.
3. **Kaydet**: düzenleme yokken **disabled** + aktifleşme koşulu metni
   (EVALUATION-R5 E5-A2 dersi: disabled'ın nedenini yaz). Tıklama →
   POST; başarıda **inline yeşil onay** satırı (`RoomAdminPanel` success
   deseni; sayfanın eski `alert` deseni yeni blokta kullanılmaz) ve blok
   "mevcut değer"i günceller. Hata → inline kırmızı banner
   (`getRequestError` + `t('settings.language.save_failed')` fallback;
   400 kodu `invalid_language` ise çevrilmiş metin).
4. **Yetki**: `GuildContext.guildPermission` zaten context'te (GuildContext.jsx:54,104).
   `read` ise blok görünür ama kontroller **disabled** + tek satır
   "Bu ayarı değiştirmek için yazma yetkiniz olmalı" — yine de POST'a
   gidilmez; sunucu 403'ü (defense in depth) hata yolu olarak kalır.
   (Permission henüz yüklenirken varsayılan `read` — engelleme tarafında
   güvenli yön.)
5. **Yükleme**: `loadError` banner deseni (t_fa220482) — dil bloğu settings
   fetch'inden beslenir; fetch başarısızsa blok `language: null`'ı gerçek
   sanmamalı, genel "yüklenemedi" durumunu gösterir (§5.1 graceful deseni
   ile çelişki: API `null` dönerse blok boş state; fetch hatasıysa sayfa
   zaten banner'lı — uygulama kartı bu sınırı netleştirir, sessiz `null` yasak).

**Panel dili değiştiricisi** bu bloktan sonra da sayfada aynı anda
görünebilir (Sidebar + Login); SettingsPage'e ikinci bir panel-dili
kontrolü konmaz — karışıklığı büyütür.

### 5.6 Test sözleşmesi (uygulama kartı yazar, bu plan şartı koyar)

`tests/test_settings_language_api.py` (settings-write test desenleriyle):
401 token'sız · 403 `read` yazma · GET additive alan (satır var/yok/no-DB) ·
POST normalize (`tr-TR`,`EN` kabul) · whitelist dışı 400 kodlu ·
`de` 400 · başarılı yazma DB satırı + `updated_at` · idempotent aynı değer ·
tablo-yok hatasında 500 pin'i. Dashboard tarafı: `demo` build + lint +
i18n birim testleri (§6).

---

## 6. Faz planı (dosya-disjoint uygulama dalgaları)

Kart numaraları bu planın önerisidir; kanban `t_` kimliklerini yönetici
açar. Her kart: etki analizi (önce/sonra) + ilgili ölçüt (§1 yöntemi kendi
dosyasında) + `WALKTHROUGH.md` kaydı + `night(<alan>): …` commit, push yok.

| Kart | İş | Dosyalar (disjoint alanı) | Kapı |
|---|---|---|---|
| **DASH-I18N-0** Foundation: singleton `t()` + detector + `LocaleProvider` (`main.jsx` seviyesi, §3.4) + `common` namespace + `LanguageSwitcher` bileşeni + node birim testleri. Provider'ın unauth dalı da sardığı kanıtı. | `src/i18n/*`, `src/main.jsx`, `src/components/LanguageSwitcher.jsx`, `package.json` (yalnız test scripti) | — (ilk) |
| **DASH-I18N-1** API: §5.1+§5.2 (+opsiyonel GET dedicated) + `tests/test_settings_language_api.py` | `web/api/main.py` (yalnız dil uçları), yeni test | 0'a paralel (sözleşme §5) |
| **DASH-I18N-2** Dikey dilim UI: SettingsPage "Sunucu Dili" bloğu + `settings` namespace (yalnız dil bloğu anahtarları bu kartta; SettingsPage'in geri kalanı DASH-I18N-7'de) | `pages/SettingsPage.jsx`, `locales/*/settings.json` | 0, 1 (sözleşme) |
| **DASH-I18N-3** Ortak yüzeyler: `MainSidebar` (nav+marka), `LoginPage`, `CallbackPage` | 3 sayfa/bileşen + `login.json`/`common.json` | 0 |
| **DASH-I18N-4** Banner (public token sayfası) | `pages/BannerUpload.jsx`, `banner.json` | 0, 3 |
| **DASH-I18N-5** Overview | `pages/OverviewPage.jsx`, `overview.json` | 0 |
| **DASH-I18N-6** Komut yönetimi (+hata zinciri) | `pages/CommandManagementPage.jsx`, `commands.json` | 0 |
| **DASH-I18N-7** SettingsPage kalanı (şalterler/ticket/oda blokları/`alert`→inline dönüşümü) | `pages/SettingsPage.jsx` (DASH-I18N-2'den sonra), `settings.json` | 2 |
| **DASH-I18N-8** Form yönetimi + PanelAuth (iki kart, paralel) | `FormManagementPage.jsx`/`forms.json`; `PanelAuthPage.jsx`/`panel-auth.json` | 0 |
| **DASH-I18N-9** Log ortakları: `LogSystemLayout`, `LogSidebar`, `LogPageLayout`, `UserLookPanel`, `GlobalTagSelector`, `GlobalTimePicker`, `DiscordMention`, `TimelineMinimap`, `LogGanttChart` | layout+bileşen dosyaları, `logs-common.json` | 0 |
| **DASH-I18N-10** Log sayfaları (10 dosya; tek kartta grup ya da dosya başına paralel kartlar — yönetici böler) | `pages/{App,Invite,Message,Mod,Role,Server,Ticket,Voice,Warn}LogPage.jsx` + `OdaLogPage.jsx` hariç `logs-<sayfa>.json` | 9 |
| **DASH-I18N-11** Oda kümesi | `OdaLogPage.jsx`, `RoomAdminPanel.jsx`, `RoomSettingsModal.jsx`, `rooms.json` | 9 |
| **DASH-I18N-12** Utils + context fallback'leri | `utils/apiError.js`, `utils/channelLabel.js`, `GuildContext.jsx` | 0 (erken de olabilir) |
| **DASH-I18N-13** SettingsModal kararı: kullanıldığını kanıtla ya da ölü kod olarak silme kartına havale | `components/SettingsModal.jsx` | — (DASH-I18N-7 öncesi netleşmeli) |
| **DASH-I18N-14** Kapanış: DE tam çeviri paritesi (üç dilde anahtar eşitliği testi), charts `Intl` backlog kararı (§7), build boyutu raporu, docs güncellemesi | locale dosyaları + test | 3–12 |

Her çıkarma kartının kabul ölçütü:
1. Dosyada görünür TR string kalmadı (yöntem §1.1, kendi dosyası için yeniden koşulur; yorumlar hariç).
2. Üç dilde anahtar paritesi o namespace için tam (eksik EN/DE yok; test).
3. `npm run build` + `npm run lint` + `npm test` yeşil; build boyutu foundation'a göre farkı not edilir.
4. TR karakterli JSX template-literal kalıntısı grep'i temiz (interpolasyon dönüşümü gözden kaçmasın).
5. Anahtarlar namespace dosyasında alfabetik; entegrasyonda `common` çakışması key-merge ile çözülür (yeni anahtar ilgili bölüm altına).

**Hotspot notu:** `locales/*/common.json` ve `web/api/main.py` çok kartın
dokunacağı iki dosyadır. Çözüm: namespace dosyaları sayfa başına (yukarıda);
`common` yalnız DASH-I18N-0/12; `main.py` yalnız DASH-I18N-1. Entegrasyonda
çakışma çıkarsa bu kartlar hotspot olarak işaretlenmeli, aynı dosyaya
paralel ikinci kart açılmamalı.

---

## 7. Açık kararlar (uygulamadan önce yönetici/kullanıcı)

| # | Soru | Öneri | Alternatif + bedeli |
|---|---|---|---|
| D1 | `de` whitelist ve seçiciler | Web POST ilk dilim `en\|tr`; bot tarafında `/language`+setup seçicilerini çekirdek listeye (`en,tr,de`) çekme kartı ayrıca açılır. | `de`yi webde hemen aç → Discord paneli açıldığında mevcut `de` gösterilemez/geri seçilemez tutarsızlığı. |
| D2 | i18next göç kapısı | W2 sonunda çoğul/zengin metin ihtiyacı ölçümü; yoksa hafif sözlük kalır. | Baştan i18next (K2 matrisi). |
| D3 | Web yazmasında audit + tablo `_ensure` | İlk dilim logger-only audit, DDL yok; mod-log embed'i ayrı kart (REST ile). | `_ensure`i API açılışına koymak şema kapısını bypass eder. |
| D4 | İlk çalıştırma varsayılanı | `navigator` > `en` (seed yok). | Sessiz `tr` seed (mevcut kullanıcılara görünmez geçiş, EN kullanıcıya sürpriz). |
| D5 | `SettingsModal.jsx` (30 görünür satır, import eden yok) | Kullanım kanıtı yoksa silme kartı; çeviri kartı açma. | Çevirmek ölü koda yatırım. |
| D6 | Bot cache 30 dk gecikmesi (§5.3) + panel dilinin cihazlar arası senkronu | Önce kabul + izle; senkron Faz 3 opsiyonu. | Webden invalidate ucu (yeni yüzey/güvenlik kararı). |
| D7 | Charts `Intl('en-US')` sabitleri (TR string değil) | DASH-I18N-14'te ayrı backlog: `chart-formatters` + gantt eksenleri aktif dile bağlanır. | Olduğu gibi: EN panelde bile grafikler en-US — kabul edilebilir ama belgeli. |
| D8 | API hata `detail` dili | Yeni uçta kod (`invalid_language`); eskiler olduğu gibi, sweep ayrı iş. | TR detayı koruyup frontend'e ham bastırmak EN panelde TR sızdırır. |

---

## 8. Ölçüm tekrarı (bu kartın kanıtı)

- Dosya evreni ve sayımlar: `execute_code` ile `web/dashboard/src` taraması
  (yöntem §1.1; çalışma ağacı merge `749ca06` sonrası). Toplam 121 kod
  dosyası, charts 74/TR-suz, ürün 47, TR-karakterli 38, görünür (elle
  düzeltmeli) 34. Kategori ve dosya tabloları §1.2.
- Bot/web kanıtları: `core/i18n.py:29-30,78-91,129+`, `core/i18n_store.py:3-17,34,155-173`,
  `core/database.py:302-308,426-446`, `Commands/administration/language.py:33-34,82,458-475`,
  `Commands/administration/setup.py:2218,2221-2327`,
  `web/api/main.py:536-593,1838-1893,1905-1946,1985+` (dil arama 0),
  `web/dashboard/src/{App.jsx:21-53,main.jsx,GuildContext.jsx:11,54,100-104,config.js:66,75}`,
  `package.json` (i18n paketi yok), `npm view i18next/react-i18next` (boyut+peer, §4).
- Bu kartta ürün kodu/test/locale değişmedi; tek ürün `DASHBOARD-I18N-PLAN.md`
  + WALKTHROUGH/STATE kayıtları. Push/deploy yok.
