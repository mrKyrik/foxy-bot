# I18N-1 — Mimari Tasarım Araştırması: Çekirdek + DB + Locale Zinciri

> **Tür:** Araştırma / tasarım belgesi (doc-only). Bu kartta ürün kodu değiştirilmedi.
> **Tasarım başkenti (tüm I18N kartları için):** Tüm komut adları (prefix + slash) **İngilizce** kalacak; açıklamalar ve bot yanıtları kullanıcının dilinde olacak.
> **Dil zinciri:** kullanıcı tercihi (`/language` ile seçer) > sunucu varsayılanı (admin seçer) > İngilizce (EN fallback).
> **Kanıt yöntemi:** Her mevcut-durum iddiası `dosya:satır` ile bu ağaçta (branch `kumiho/t_db760580-…`, baz `ec321a4`) grep/okuma ile doğrulanmıştır. Satır numaraları bu baza göredir.

---

## 1. Özet — Önerilen Kararlar

| # | Karar | Öneri | Gerekçe (kısa) |
|---|-------|-------|----------------|
| K1 | Çekirdek modül | Yeni `core/i18n.py`: saf (DB'siz) çeviri + çözüm katmanı | Test edilebilirlik; cog'lar DB'ye değil bu sözleşmeye bağlanır (§3) |
| K2 | Lang formatı | **JSON** (`locales/en.json`, `locales/tr.json`), gettext değil | `msgfmt` derleme adımı yok, plural TR'de trivial, diff/review kolay (§4) |
| K3 | Kullanıcı dili saklama | Yeni tablo `user_preferences(user_id PK, locale, locale_source, …)` | `user_cache` bir cache tablosudur; tercih kalıcı veridir, cache sync'ine bağımlı olmamalı (§5.1) |
| K4 | Sunucu varsayılanı | Yeni tablo `guild_preferences(guild_id PK, default_locale, …)` | Repoda jenerik `guild_settings` tablosu yok; her alt sistem kendi `*_settings` tablosunu kullanıyor (§5.2) |
| K5 | Sorgu maliyeti | Bellek-içi TTL cache; DB sorgusu yalnızca cache-miss'te ve yalnızca komut anında | Prefix akışı her mesajda zaten bir Oracle sorgusu yapıyor; ikinci sorgu kabul edilemez (§5.4) |
| K6 | Slash auto-kayıt | `interaction.locale` ilk slash'ta `locale_source='auto'` olarak kaydedilir; `explicit` kaydı asla ezmez | TASARIM BAŞKENTİ: "otomatik alınıp kaydedilebilir" + kullanıcı seçimini koruma (§6) |
| K7 | Slash açıklamaları | discord.py yerleşik `Translator` köprüsü (`tree.translator` + `locale_str`) | Discord açıklamaları statik sync payload'ıdır; çalışma anında kullanıcıya göre değişemez — Discord'un kendi lokalizasyon mekanizması gerekir (§7.3) |
| K8 | Enjeksiyon sırası | 1) çekirdek+DB+`/language` 2) hata katmanı + embed çekirdeği 3) cog cog string göçü | Önce altyapı, sonra toplu metin göçü (§8) |

---

## 2. Mevcut Durum (kanıtlı)

### 2.1 Hiç i18n altyapısı yok

- `core/i18n.py` yok. `core/`, `main.py`, `Commands/administration/*.py` içinde `i18n|locale|gettext` araması **0 sonuç**. `language` kelimesi yalnızca ilgisiz bağlamlarda geçiyor.
- Yanıt metinleri her yerde sabit Türkçe string literal: `Commands/`, `core/`, `main.py` içinde Türkçe karakter (çğıöşü…) içeren **~1856 satır** (kaba grep ölçümü; tek tek string envanteri I18N-2+ kartlarının işi).

### 2.2 Hata/yardım katmanındaki sabit metinler

| Nokta | Konum | Durum |
|-------|-------|-------|
| Prefix hata handler'ı | `main.py:745` `_handle_command_error` (~10 dal) | Tamamı sabit TR: `"❌ Komut bulunamadı!"`, `f"❌ Eksik argüman: …"`, embed başlıkları `"❌ Bot Yetkisi Eksik"`, `"⛔ Komut Devre Dışı"`, `"❌ Üye Bulunamadı"` vb. |
| Slash hata handler'ı | `main.py:826` `on_app_command_error` | `"❌ Bu komutu kullanmak için yetkiniz yok."`, genel hata mesajı sabit TR |
| Yetki reddi metinleri | `core/checks.py` (`CommandDisabled`, `CommandNotAllowed`) | `raise …("Bu komut bu sunucuda tamamen devre dışı…")` — metin raise anında sabitleniyor; handler'da yeniden dile çevrilemez, anahtar raise noktasında üretilmeli (§8) |
| `/help` paneli | `main.py:249` `MyHelp` (+ `HelpPagesView:70`) | **Karışık dil:** başlıklar/açıklamalar İngilizce (`"Interactive Help Center"`, `"No description."`), cog açıklamaları Türkçe (cog docstring'lerinden) |
| Kullanım embed'i | `core/embed.py:186` `usage_embed` | `"ℹ️ Kullanım"`, `"Komut şu şekilde kullanılır:"` sabit TR; `fields=[("Komut", …)]` |
| DM fallback hata mesajı | `main.py:810` `on_command_error` (`Forbidden` dalı) | Sabit TR uzun cümle |

### 2.3 Embed ve yanıt sözleşmesi

- `core/embed.py:114` `standard_embed(...)` + `:150 success_embed`, `:169 error_embed`, `:186 usage_embed` — görsel standart burada. Metinler parametre olarak geliyor; çekirdekte dile duyarlı tek nokta `usage_embed` başlığı/gövdesidir.
- `core/embeds.py:25` `_build(...)` — renk/footer/timestamp standardı. Footer: `f"Kumiho • /{command}"` (`:56`). Komut adı zaten EN kalacağı için footer'a dokunmak gerekmez; başlık/açıklama çağırandan çevrilmiş gelir.
- `core/responses.py:19` `respond(ctx, *, embed/content/view/ephemeral)` — prefix/slash tek sözleşme. **Locale parametresi yok**; I18N katmanı buraya değil, çağrının üstüne (metnin üretildiği yere) oturacak (§8).
- `main.py:489` bot: `command_prefix="f."`, hibrit komutlar yaygın (`Commands/economy.py` vb. `@commands.hybrid_command(name="daily", description="Günlük ödülünüzü alır.")`).

### 2.4 Oracle şema gerçekleri (tasarımı kısıtlayanlar)

Kaynak: `core/database.py` (646 satır) + `docs/developer-guide/veri-katmani.md` §3 (bu ağaçta doğrulandı):

1. **Migration sistemi yok.** `core/database.py`'de sıfır `CREATE TABLE` var. Tablolar Oracle'da haricen oluşturulmuş; kolon listeleri `INSERT/MERGE` ifadelerinden çıkarılıyor.
2. **Çalışan tek idempotent DDL deseni:** `_ensure_channel_cache_columns` (`core/database.py:230-240`): `ALTER TABLE … ADD (…)` dener, `ORA-00955` ("already exists") ise sessiz geçer, diğer hatayı loglar ama **raise etmez**. `Database.init(ensure_schema=True)` (`:181,218-219`) bunu çağırır. `web/api/main.py` aynı ALTER'ı lifespan'da tekrarlıyor.
3. **`CREATE TABLE IF NOT EXISTS` Oracle'da çalışmaz** ve `_translate_query` çevirmez (geçmişte `bot_commands_registry` bu yüzden kırılmış; `main.py:670` hâlâ bu sözdizimini taşıyor ve hatası loglanıp yutuluyor).
4. **`TABLE_PRIMARY_KEYS`** (`core/database.py:52-74`, 21 tablo): şema tanımı değildir; yalnızca `INSERT OR REPLACE → MERGE` çevirisinde PK listesi olarak kullanılır. Yeni tablo eklenirse buraya da kaydı gerekir.
5. Havuz: `oracledb.create_pool_async(min=2, max=20, increment=2, …)` (`:205-215`). Her `execute/fetchone` bir bağlantı acquire eder.
6. Kullanıcıya/global veriye örnek tablolar: `user_cache(user_id, username, avatar_url, updated_at)` — `update_user_cache` MERGE'ü (`:508-524`) yalnızca ad/avatar günceller; kullanıcı başına tekil ayarlara örnek: `private_voice_settings(user_id PK)` (`TABLE_PRIMARY_KEYS:59`, CRUD: `Commands/private_voice.py:106,136,256,288,321,647`).
7. Guild başına ayar tablosu deseni: `log_settings`, `db_log_settings`, `level_settings`, `ticket_settings`, `suggestion_config` — hepsi `guild_id` PK'lı, satır yoksa `INSERT OR IGNORE (guild_id)` ile varsayılan satır oluşturma deseni yaygın (örn. `Commands/administration/settings.py:22`, `core/database.py:442`). **Jenerik `guild_settings` tablosu yok.**

### 2.5 Prefix akışının sorgu maliyeti (ölçülmüş desen)

`main.py:857` `on_message`: **her mesajda** (komut olsun olmasın) `bot.db.fetchone("SELECT 1 FROM bot_bans WHERE user_id=?")` çalışıyor (`:863-872`), sonra `bot.process_commands(message)` (`:873`).

Sonuç: Prefix yoluna "her mesajda dil sorgula" eklemek, mevcut Oracle yükünü ikiye katlar ve doğru değildir — dil yalnızca **komut yanıtı üretilirken** gerekir. §5.4'teki cache bu yüzden şart.

### 2.6 discord.py 2.7.1 yetenekleri (kurulu sürümde doğrulandı)

`requirements.txt:2` → `discord.py>=2.3.2`; ortamda kurulu **2.7.1** üzerinde introspection ile doğrulandı:

- `discord.Interaction.locale` ve `.guild_locale` alanları mevcut (her slash etkileşiminde kullanıcının Discord istemci dili + sunucu dili gelir). Prefix mesajlarında `interaction` yoktur → locale bilgisi yalnızca DB/cache'den gelebilir.
- `discord.app_commands.locale_str(str, **extras)` — string'i "çevrilebilir" işaretler; çeviri `CommandTree.sync()` anında yapılır.
- `discord.app_commands.Translator` soyut sınıfı: `translate(string: locale_str, locale: Locale, context) -> str | None` (async), `load()`/`unload()` hook'ları. `Command` işaretçisi `auto_locale_strings` parametresine sahip.
- `discord.Locale` enum'u Discord'un desteklediği ~74 dili listeler (`en-US`, `tr`, …).

> ⚠️ Not: `Translator` köprüsü yalnızca **slash açıklama/isim lokalizasyonunu** (sync payload) kapsar; çalışma anı bot yanıtlarını kapsamaz. İki ayrı mekanizma, aynı JSON dosyalarından beslenir (§7.3).

### 2.7 Onboarding / setup yüzeyleri

- Kurulum sihirbazları `Commands/administration/setup.py` içinde: 16 `View` sınıfı, 61 `ctx.send/send_message/Embed(` çağrısı; `SelectOption(label=…, description=…)` etiketleri (`:103-111`), `Modal(title=…)` (`:569,777`) gibi sabit TR etiketler yoğun.
- `Settings` cog'u (`Commands/administration/settings.py:10`) log ayarları komutlarını barındırır; guild-default dil seçimi buraya veya setup paneline düğme olarak eklenebilir (§7.2).
- GRUP-6G belgesinde anılan `Commands/onboarding.py` / `HelpTourView` **bu ağaçta yok** (grep 0 sonuç) — ilgili dal henüz merge edilmemiş görünüyor. Onboarding enjeksiyon noktası hazır olunca `MyHelp` (`main.py:249`) ile aynı desene bağlanmalı.

---

## 3. Çekirdek Tasarımı: `core/i18n.py` Sözleşmesi

### 3.1 Sorumluluk ayrımı

| Katman | Sorumlu | DB? |
|--------|---------|-----|
| `core/i18n.py` — saf çeviri: dosya yükleme, anahtar çözümleme, parametre doldurma, normalizasyon, fallback | bu kartın önerisi | **Hayır** (saf fonksiyonlar + bellek) |
| `core/i18n_store.py` (veya `core/database.py` metotları) — kullanıcı/guild tercihi okuma/yazma + TTL cache | §5 | Evet |
| Cog çağrıları | `from core.i18n import t` / `ctx.t(...)` — yalnızca anahtar + parametre | — |

DB'i saf katmandan ayırma gerekçesi: (a) birim testler Oracle'sız koşar (repo deseni: `tests/dbtools.py` canlı DB'siz çalışıyor, `ensure_schema=False`); (b) çeviri lookup'ı senkron ve milisaniyenin altında kalmalı — mevcut cog gövdeleri senkron string üretiyor.

### 3.2 Önerilen API

```python
# core/i18n.py (sözleşme taslağı — bu kartta kod yazılmadı)
SUPPORTED_LOCALES = ("en", "tr")          # MVP; yeni dil = yeni json dosyası
DEFAULT_LOCALE = "en"                      # zincirin son halkası
PLACEHOLDER = re.compile(r"\{(\w+)\}")     # parametreli metin (§4.3)

def normalize_locale(raw: str | discord.Locale | None) -> str:
    """'tr-TR'/'tr'->'tr'; 'en-US'/'en-GB'->'en'; desteklenmeyen/None->'en'."""

def t(key: str, locale: str | None = None, **params) -> str:
    """
    Anahtar çözümleme sırası: (locale) -> 'en' -> key'in kendisi.
    Parametre: "{user} {count} puan kazandı" + params={"user":…, "count":…}
    Eksik parametre KeyError fırlatmaz; placeholder olduğu gibi kalır + tek seferlik log.
    Eksik anahtar: EN'e düşer; EN'de de yoksa key döner + tek seferlik warning.
    """

def plural(key: str, count: int, locale: str | None = None, **params) -> str:
    """key + dilin çoğul eki (tr: tek form; en: _one/_other) — §4.4."""

def has_key(key: str, locale: str) -> bool: ...        # test ve coverage aracı
def reload_locales() -> None: ...                       # dev'de sıcak yenileme (env bayrağı)
```

**Çağrı deseni (hedef):**

```python
# cog içinde — locale, çözüm zincirinden (§6) bir kez hesaplanıp taşınır
loc = await resolve_locale(bot.db, user_id=ctx.author.id, guild_id=ctx.guild.id,
                           interaction=ctx.interaction)   # store katmanı (§5.4)
await respond(ctx, embed=success_embed(t("mod.ban.done.title", loc),
                                        t("mod.ban.done.body", loc, user=member)))
```

Dikkat: `resolve_locale` async'tir (DB/cache) ama `t()` senkron ve saf — metin üretimi komut gövdesinde bloklamaz. `ctx` üzerinden kolaylık sarmalayıcısı (`ctx.t`) bot açılışında `commands.Context` sınıfına ince bir property yaması olarak eklenebilir; çekirdek sözleşme buna bağımlı değildir.

### 3.3 Locale dosyası yapısı (JSON)

```jsonc
// locales/tr.json
{
  "errors": {
    "command_not_found": "❌ Komut bulunamadı!",
    "missing_argument": "❌ Eksik argüman: `{param}`",
    "missing_permissions": "❌ Bu komutu kullanabilmek için şu yetkilere sahip olmalısınız: **{perms}**"
  },
  "embed": { "usage_title": "ℹ️ Kullanım", "usage_body": "Komut şu şekilde kullanılır:" },
  "mod": { "ban": { "done": { "title": "✅ Kullanıcı Banlandı", "body": "{user} sunucudan banlandı." } } },
  "economy": { "daily": { "reward": "{amount} coin günlük ödülünü aldın!" } }
}
```

Anahtar kuralı: **nokta-notasyon, alan-hiyerarşik** (`errors.command_not_found`). Kod tarafında string birleştirme yok; `t()` iç içe dict'te gezinir. `en.json` kaynak dildir — yeni anahtar önce EN'e eklenir (bkz. §9 süreç kuralı).

---

## 4. Dil Dosyası Formatı: JSON vs gettext

| Kriter | JSON (önerilen) | gettext (.po/.mo) |
|--------|-----------------|-------------------|
| Derleme adımı | Yok — dosya doğrudan okunur | `msgfmt` ile `.mo` derlemesi gerekir; CI/deploy adımına girer |
| Araç zinciri (repo durumu) | stdlib `json` yeterli | `gettext` stdlib'de var ama `.po` düzenleme/ekstra araçları (xgettext, Weblate vb.) reponun mevcut akışında yok |
| Çoğul kuralları | El ile: `_one/_other` eki; **TR'de tek form** (çoğul eki yok: "5 coin" / "1 coin"), EN'de 2 form yeterli | `ngettext` dilbilgisi doğru (CLDR plural forms); ama MVP dillerinde (en+tr) kazanç sıfır |
| Parametre | `{name}` placeholder — mevcut kod zaten f-string/format yoğun | `%s`/`%(name)s` — mevcut f-string deseninden uzak |
| Diff/review | İnsan/metin diff'i; çevirmen JSON'a doğrudan yazar | `.po` da metin ama msgid telaşları/ bağlam satırları gürültülü |
| Ölü anahtar tespiti | Anahtar kümesi karşılaştırması = basit set farkı (test ile) | `msgattrib` ister |
| Discord slash `Translator` köprüsü | `translate()` JSON'dan okur — köprü biziz, sorun yok | Aynı |

**Karar: JSON.** gettext'in tek ciddi avantajı (karmaşık çoğul kuralları: Rusça 3 form, Arapça 6 form) MVP dil setinde (en+tr) devreye girmiyor; yeni dil eklenirse çoğul seçimi `plural()` içindeki kural tablosuyla genişletilir (§4.4). Gerektiğinde dosya formatı köprü arkasında değişebilir — cog'lar anahtarla konuşur, formatla değil (§3.1 ayrımı bu esnekliği verir).

### 4.3 Parametreli metinler

- Sözleşme: `{param}` yer tutucuları; değerler çağıranda `str()`e çevrilir (sayılar `t()` içinde formatlanmaz — binlik ayracı vb. çağıranın işi, ör. `f"{amount:,}"`).
- Eksik parametre → placeholder metinde kalır + anahtar başına tek seferlik `log.warning`. Bilinmeyen/hatalı format string'i asla exception fırlatmaz (bot yanıtı asla çökmez).
- Discord markdown (`` ` ``, `**`) çeviri dosyasında serbest; anahtar sahibi metni olduğu gibi yazar.

### 4.4 Çoğul (plural)

Kural: çeviri dosyasında baz anahtarın yanına koşullu ekler:

```jsonc
{ "level": { "xp_gain": "{amount} XP kazandın!" } }              // tr: tek form
{ "level": { "xp_gain_one":  "You gained {amount} XP-less point!" ,
             "xp_gain_other": "You gained {amount} XP points!" } }
```

`t_plural(key, count, …)` seçimi `normalize_locale` sonrası dil tablosundan yapar: `tr → form yok`, `en → count==1 ? _one : _other`. Yeni dil eklenirken tabloya kural eklenir; anahtar seti testi (§9) eksik formu yakalar.

---

## 5. DB: Kullanıcı ve Guild Dil Tercihi Saklama

### 5.1 Kullanıcı tercihi — yeni tablo `user_preferences`

```sql
CREATE TABLE user_preferences (
    user_id        VARCHAR2(20)  PRIMARY KEY,     -- Discord snowflake (string, repo deseni)
    locale         VARCHAR2(10)  NOT NULL,        -- 'tr' | 'en' (normalize edilmiş)
    locale_source  VARCHAR2(10)  DEFAULT 'explicit' NOT NULL,  -- 'explicit' | 'auto'
    updated_at     TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL
);
```

> ⚠️ DDL çalıştırma biçimi (§2.4-1/3): Repo'da migration altyapısı olmadığından tablo ya (a) Oracle'da haricen oluşturulur (veri-katmanı belgesinin önerdiği yol), ya da (b) `_ensure_channel_cache_columns` deseninin genişletilmesiyle açılışta denenir: `CREATE TABLE user_preferences (…)` → `ORA-00955` yutulur. **`IF NOT EXISTS` yazılmaz.** Öneri: (b) — `Database.init` içine `_ensure_i18n_tables()`; hata loglanır, bot açılışı engellenmez (§9 fallback).

**Neden `user_cache`'e kolon değil?**

| | `user_cache.locale` kolonu | `user_preferences` tablosu (önerilen) |
|---|---|---|
| Veri ömrü | Cache tablosu: açılış toplu sync'i (`main.py` bg_sync_cache, `role_sync.py:82`) her satırı yeniden yazar; MERGE yalnızca ad/avatar güncelliyor ama tablo semantiği "geçici cache" | Kalıcı tercih verisi; cache silinirse bile yaşar |
| ID eşleşmesi | `user_cache` global (guild'siz) — dil de global, uyumlu | Aynı |
| Maliyet | Satır başına 1 okuma (aynı) | PK lookup (aynı) |
| Risk | Cache satırı olmayan kullanıcıda (henüz sync edilmemiş) tercih kaybolur; `deleted_at` soft-delete deseni (`channel_cache`) bu tabloya yayılırsa yanlışlıkla üzerine yazılabilir | Yok denecek kadar az |

Tercih **kullanıcıya globaldir** (guild'ler arası taşınır) — TASARIM BAŞKENTİ zinciri bunu gerektirir ("kullanıcı tercihi" guild'e bağlı değil). `private_voice_settings` deseni (`user_id` PK'lı tekil ayar tablosu) birebir öncüdür.

**`locale_source` kolonu neden var:** Slash'ta `interaction.locale` otomatik kaydedilirken (K6) kullanıcının `/language` ile yaptığı **explicit** seçimi ezmemek için. Auto-kayıt kuralı: satır yoksa → yaz; satır var ve `source='auto'` ise → güncelle; satır var ve `source='explicit'` ise → **dokunma**. Böylece Discord istemci dili değişse bile kullanıcının bilinçli seçimi korunur; hiç seçim yapmamış kullanıcı her slash'ta güncel istemci dilini alır.

### 5.2 Sunucu varsayılanı — yeni tablo `guild_preferences`

```sql
CREATE TABLE guild_preferences (
    guild_id       VARCHAR2(20) PRIMARY KEY,
    default_locale VARCHAR2(10) DEFAULT 'en',     -- NULL = ayarlanmamış (zincir EN'e düşer)
    updated_at     TIMESTAMP    DEFAULT SYSTIMESTAMP NOT NULL
);
CREATE TABLE user_preferences_key_...  -- (bkz. §5.1)
```

`DATABASE` tarafında ayrıca `TABLE_PRIMARY_KEYS`'e iki kayıt eklenir (`core/database.py:52-74`): `"user_preferences": ["user_id"], "guild_preferences": ["guild_id"]` — yoksa `INSERT OR REPLACE` çevirisi yanlış PK ile MERGE üretir.

Guild tarafında alternatif değerlendirildi: `log_settings`'e `default_locale` kolonu eklemek. **Reddedildi:** log tablosu log alt sisteminin; level/ticket tablolarına da aynı kolon gerekirdi ve her biri ayrı ALTER + ORA-00955 yönetimi demek. Jenerik tek tablo, desen dışı görünse de daha az toplam bakım demek (§2.4-7: jenerik tablo bugün yok ama alt sistem sayısı arttıkça bu desen borcu büyüyor).

### 5.3 Okuma/yazma metotları (sözleşme)

```python
# core/database.py veya core/i18n_store.py içinde
async def get_user_locale(user_id) -> tuple[str, str] | None   # (locale, source)
async def set_user_locale(user_id, locale, source) -> None    # MERGE (INSERT OR REPLACE çevirisi kullanılır)
async def get_guild_locale(guild_id) -> str | None
async def set_guild_locale(guild_id, locale) -> None
```

Yazma yolu mevcut çeviri katmanından geçer: `INSERT OR REPLACE INTO user_preferences (user_id, locale, locale_source) VALUES (?, ?, ?)` — PK `TABLE_PRIMARY_KEYS`'te kayıtlıysa `_translate_query` bunu Oracle MERGE'üne çevirir (`core/database.py:278-307`).

### 5.4 Sorgu maliyeti — TTL cache şartı

**Ölçüm çerçevesi:** Havuz max=20 bağlantı (`:205`). Prefix akışı her mesajda 1 fetchone yapıyor (§2.5). Dil çözümlemesi her mesajda sorgu yaparsa yük 2× olur; her komutta+cache ile pratikte ~0 olur.

Önerilen katman (store içinde, `Database` nesnesinde veya modül seviyesinde):

```python
_user_locale_cache:  dict[str, tuple[str | None, float]]   # user_id -> (locale, expiry)  ; None = negatif cache
_guild_locale_cache: dict[str, tuple[str | None, float]]
USER_TTL = 600        # 10 dk
GUILD_TTL = 1800      # 30 dk (admin nadiren değiştirir)
```

- **Ne zaman okunur:** Yalnızca komut yanıtı üretilirken: (a) slash'ta `bot.tree` interaction check / komut gövdesi `resolve_locale()` çağırdığında; (b) prefix'te `get_context`/`process_commands` öncesi değil — komut gövdesi ihtiyacı olduğunda. `on_message`'a dokunulmaz (§2.5'teki bot_bans sorgusu dil için kullanılmaz).
- **Negatif cache:** Tercihi olmayan kullanıcı da cache'lenir (`None`, TTL'li) — yoksa her komutta miss → sorgu.
- **Yazma anında cache invalidate:** `/language` ve guild-default ayarı yazıldıktan sonra ilgili anahtar anında güncellenir (TTL beklemeden).
- **DB hata durumu:** Sorgu exception fırlatırsa logla, zincirde bir alta düş (`en`), cache'e kısa TTL'li (60s) negatif kayıt — Oracle kesintisinde her komut havuzu yormaz, bot EN ile çalışmaya devam eder.

---

## 6. Locale Çözüm Zinciri

```
1. user_preferences.locale          (explicit ise her zaman; auto ise kayıtlı değer)
        │ yoksa
2. guild_preferences.default_locale (guild varsa; DM'de atlanır)
        │ yoksa
3. interaction.locale               (SADECE slash'ta; ve çözüm yerine KAYIT tetikleyicisi — K6)
        │ yoksa / desteklenmeyen dilse
4. "en"                             (DEFAULT_LOCALE — her zaman desteklenir)
```

Önemli ayrım (3. adım): `interaction.locale` zincire bir çözüm halkası olarak değil, **auto-kayıt tetikleyicisi** olarak girer: ilk slash etkileşiminde normalize edilmiş locale `user_preferences`'a `source='auto'` ile yazılır; o andan itibaren 1. adımda okunur. Böylece zincir TASARIM BAŞKENTİ'ndeki üç halkayla birebir kalır ve prefix/slash davranışı tutarlı olur.

### 6.1 Normalizasyon

`interaction.locale` Discord `Locale` enum değeri gelir (`'tr'`, `'en-US'`, `'de'`…). `normalize_locale`: `-`/`_` öncesi ana dil kodu → `SUPPORTED_LOCALES` içindeyse o, değilse `'en'`. Desteklenmeyen dil (örn. `de`) kaydedilmez; kullanıcı EN görür, auto-kayıt satırı yazılmaz (aksi halde sonra destek açılınca eski `de` normalize'da yine EN'e düşerdi — zararsız ama kirli).

### 6.2 Akışlar

**Slash:** `interaction` → (tree-level check veya `resolve_locale(interaction=…)`) auto-kayıt dene (satır yoksa/'auto' ise yaz; cache/database maliyeti §5.4 cache sayesinde kullanıcı başına TTL'de bir kez) → zincir çöz → `t()` ile yanıt.

**Prefix:** `interaction` yok → cache/DB'den kullanıcı tercihi → guild default → EN. Yardımcı: `Context` üzerinde `ctx.locale` property'si (bot'ta bir kez, `get_context` override ile) hesaplayıp komutlara taşımak önerilir; cog gövdesi her metinde tekrar resolve etmez.

**DM:** Guild halkası atlanır; kullanıcı tercihi → EN.

**Sistem/olay mesajları** (seviye atlama bildirimi, log embed'leri): Hedef kullanıcı bağlamı yoksa guild default → EN. Seviye bildirimi gibi "kullanıcıya atfedilen" mesajlarda hedef üyenin tercihi kullanılabilir (§8 notu).

---

## 7. Komut Yüzeyi: `/language` ve Guild Varsayılanı

### 7.1 Kullanıcı komutu (öneri)

```
f.language                /language                 → mevcut dilinizi gösterir (ephemeral)
f.language tr             /language lang:tr         → tercihi kaydeder, onayı yeni dilde verir
f.language en             /language lang:en
```

- Hibrit komut (`@commands.hybrid_command(name="language", …)`) — komut adı EN kalır (başkent kuralı). Parametre `app_commands.choices` ile `en`/`tr` (etiketler dilin kendi adıyla: "English", "Türkçe" — Discord deseni).
- Yazma `set_user_locale(user_id, locale, 'explicit')` + cache invalidate; onay mesajı **yeni dilde** basılır (kullanıcı seçtiği dili görerek doğrular).
- Parametresiz çağrı: tercihin kaynağını da gösterir ("Türkçe (seçiminiz)" / "Türkçe (Discord istemci dilinizden alındı)" / "Sunucu varsayılanı: …") — bu şeffaflık §6'daki auto/explicit ayrımını kullanıcıya açıklar.

### 7.2 Guild varsayılanı (admin)

İki aday yüzey, **öneri ikisi de** (aynı store metotlarına bağlanır):

1. `f.language guild <tr|en>` alt komutu — `administrator` yetkisi şartı (`core/checks.py` deseni); yanlış yetki `CommandNotAllowed` yolundan geçer.
2. Kurulum paneline düğme/dropdown — `Commands/administration/setup.py` `LogSetupView` deseninde bir "Sunucu Dili" bölümü. Panel kartı I18N-2+ kapsamında; bu kart yalnızca store sözleşmesini sabitler.

### 7.3 Slash açıklamalarının lokalizasyonu (`Translator` köprüsü)

Discord slash açıklamaları komut tanımının parçasıdır ve `tree.sync()` anında sunucuya **statik** yüklenir. Çalışma anında kullanıcıya göre değiştirilemez. discord.py'nin çözümü (§2.6): açıklama `app_commands.locale_str("…")` ile işaretlenirse, sync sırasında `Translator.translate(string, locale, context)` her desteklenen dil için çağrılır ve Discord istemcisi açıklamayı kullanıcının dilinde gösterir.

Öneri:

```python
class KumihoTranslator(app_commands.Translator):
    async def translate(self, string, locale, context):
        # name bağlamında: komut adları EN kalır -> string.message'ı aynen dön
        # description/parameter bağlamında: locales/{locale}.json'dan anahtar -> metin
```

- `bot.tree`'ye `translator` ataması `setup_hook`'ta, mevcut `tree.sync()` çağrısından (`main.py:484-487`) önce yapılır (bot nesnesi `main.py:489`).
- Hibrit komutlarda `description=` hem prefix yardımında hem slash sync'inde kullanılır: slash tarafı `locale_str` işaretini ister; işaretlenmezse Translator çağrılmaz. Göç sırasında her hibrit komutun description'ı `locale_str(t("cmd.<name>.help"))` desenine çekilir — isim hiçbir zaman işaretlenmez (başkent kuralı).
- `bot_commands_registry` tablosu (`main.py:670+`) Web paneli için `cmd.short_doc`'u saklıyor; panelin dili ayrıca ele alınacaksa bu kolon TR/EN anahtarına döner. Bu kartın kapsamı dışı (§10).

---

## 8. Enjeksiyon Noktaları Haritası

Sıralama, her adımın bağımsız merge edilebilirliğine göre: önce altyapı, sonra yüzey yüzey göç.

| # | Nokta | Konum | Dokunuş |
|---|-------|-------|---------|
| 1 | Çekirdek | yeni `core/i18n.py` + `locales/{en,tr}.json` | §3-4 sözleşmesi; saf birim testler |
| 2 | Store + şema | `core/database.py` `_ensure_i18n_tables()` + `TABLE_PRIMARY_KEYS` kayıtları; TTL cache | §5 |
| 3 | `/language` + guild default komutu | yeni cog (veya `Commands/administration/settings.py` eklemesi) | §7.1-7.2 |
| 4 | Prefix hata katmanı | `main.py:745` `_handle_command_error`, `:810` DM fallback | ~10 sabit TR → anahtar; locale = `resolve_locale(ctx.author, ctx.guild)` |
| 5 | Slash hata katmanı | `main.py:826` `on_app_command_error` | Aynı anahtarlar; locale zinciri interaction üzerinden |
| 6 | Yetki reddi metinleri | `core/checks.py` raise noktaları | Metin yerine anahtar taşıyan istisna: `CommandDisabled(key="errors.command_disabled")`; handler `t(key, locale)` basar. Raise anında locale bilinmediğinden bu dönüşüm zorunlu |
| 7 | Embed çekirdeği | `core/embed.py:186` `usage_embed` | Başlık/gövde/alan adı anahtara; `standard_embed/success/error` dokunulmaz (metin çağırandan gelir) |
| 8 | Footer | `core/embeds.py:56` | Dokunma: `"Kumiho • /{command}"` — komut adı EN, marka adı sabit; çevrilecek bir şey yok |
| 9 | `/help` paneli | `main.py:249` `MyHelp`, `:70` `HelpPagesView` | Panel hâlihazırda yarı-EN (§2.2): gövde metinleri anahtara, `command.short_doc` kullanımı `t("cmd.<name>.help", loc)`a |
| 10 | Slash description + Translator | hibrit komut tanımları + `main.py:484` `tree.sync()` öncesi translator ataması | §7.3; isimler işaretlenmez |
| 11 | Setup/onboarding panelleri | `Commands/administration/setup.py` (16 View), `settings.py` log komut metinleri | Son faz; `View`'lar `interaction.locale`/kullanıcı tercihiyle render edilir (§6.2). Panel buton/dropdown etiketleri render anında `t()` ile üretilir |
| 12 | Cog gövdeleri | `Commands/*.py` tamamı | Cog cog göç; her dosyada anahtar çıkarımı + en.json'a kayıt. `Events/*` olay mesajları da dahildir (seviye bildirimi vb.) |

**`core/responses.py` notu:** `respond()` imzasına locale **eklenmez**. Metin üretim noktası her zaman çağıranın elindedir; `respond` yalnızca taşır. Locale'i taşıyan yer komut bağlamıdır (`ctx.locale` / `interaction` üzerinden `resolve_locale` sonucu bir kez hesaplanıp gövde boyunca değişkende tutulur).

---

## 9. Riskler, Fallback ve Test Stratejisi

### 9.1 Fallback kuralları (hiçbiri botu çökertmemeli)

| Durum | Davranış |
|-------|----------|
| Anahtar eksik (hedef dilde) | EN'e düş ✔ |
| Anahtar EN'de de yok | Anahtarın kendisi basılır + tek seferlik warning (spam yok) |
| Parametre eksik | Placeholder kalır + tek seferlik warning |
| JSON dosyası bozuk/yok | Bot açılışı: EN gömülü minimal set ile devam + error log (tercihen açılışta fail-fast yerine degrade; hibrit modül import süresinde dosya okunur) |
| Tablo yok / Oracle hata | `_ensure` loglar, raise etmez (mevcut desen); okuma EN'e düşer, 60s negatif cache |
| Desteklenmeyen locale (`de`) | EN; auto-kayıt yazılmaz (§6.1) |

### 9.2 Süreç kuralı (çeviri bütünlüğü)

- **en.json kaynak dildir.** Yeni anahtar önce EN'e eklenir; TR eksikse §9.1 fallback devreye girer ama test (§9.3) kırmızı verir.
- CI testi: `en` ve `tr` anahtar kümeleri birebir aynı olmalı (plural ekleri hariç — `tr`'de `_one/_other` aranmaz).

### 9.3 Test önerisi (`tests/test_i18n.py`, yeni)

Repo deseni: `tests/` altında düz pytest dosyaları, saf unit testler canlı DB'siz (`tests/dbtools.py`, `test_command_docstrings.py` örnek). Önerilen test grupları:

1. `normalize_locale`: `tr-TR→tr`, `en-GB→en`, `de→en`, `None→en`, `Locale.turkish→tr`.
2. `t()` fallback zinciri: tr'de yoksa en, en'de yoksa key; parametre doldurma; eksik parametrede exception yok.
3. `plural()` seçim kuralları (tr tek form, en one/other).
4. Anahtar kümesi eşitliği (en vs tr) — §9.2 kapısı.
5. Store cache: sahte DB ile TTL/negatif-cache/invalidate davranışları (DB'siz fake pool).
6. Auto-kayıt kuralı: explicit satır varken auto yazmaz.

### 9.4 Açık sorular (bu kartta karara bağlanmadı)

1. **Web panelinin dili** (`web/dashboard`, `bot_commands_registry.description`): Bu kartın kapsamı dışı; panel ayrı i18n kartına ait. Registry kolonuna anahtar yazılması panel kartında kararlaştırılmalı.
2. **Desteklenen ilk dil seti**: `en + tr` önerildi (mevcut içerik TR, başkent kuralı EN fallback). Botun büyüdüğü pazarlara göre genişleme §10.
3. **Kullanıcı tercihi gizliliği**: Global tercih guild'ler arası taşınır; kullanıcıya `/language` detayı bunu şeffafça gösterir (§7.1). KVKK/GDPR açısından dil tercihi hassas veri değildir ancak silme hakkı genel "verilerimi sil" akışına bağlanmalı (ileri tarihli iş).
4. **`HelpTourView`/onboarding**: Bu ağaçta yok (§2.7); ilgili dal merge olunca §8-11 satırına eklenmeli.

---

## 10. Uygulama Sırası Önerisi (sonraki kartlar)

1. **I18N-2 — Çekirdek + store**: `core/i18n.py`, `locales/*.json`, `Database` metotları, `_ensure_i18n_tables`, `TABLE_PRIMARY_KEYS` kayıtları, TTL cache, birim testler. (Ürün davranışı değişmez.)
2. **I18N-3 — `/language` komutu + guild varsayılanı**: §7.1-7.2, auto-kayıt hook'u (tree interaction check).
3. **I18N-4 — Hata + embed çekirdeği göçü**: §8 satır 4-7, `usage_embed`.
4. **I18N-5 — `/help` + Translator köprüsü**: §8 satır 9-10; slash açıklamaları sync ile lokalize olur.
5. **I18N-6+ — Cog cog gövde göçü**: Modül başına bir kart; setup panelleri (§8-11) en son.
6. **Panel i18n** (ayrı seri): `web/dashboard` + registry açıklamaları.

---

## Ek A — Doğrulanan Kanıt Özeti

- `core/i18n.py` yok; `i18n|locale|gettext` araması `core/`, `main.py`, `Commands/administration/` içinde 0 sonuç.
- `core/database.py`: havuz `:205-215`, `_ensure_channel_cache_columns :230-240`, `TABLE_PRIMARY_KEYS :52-74`, `update_user_cache :508-524`; `CREATE TABLE` yok (§2.4, `docs/developer-guide/veri-katmani.md` §3.2 ile tutarlı).
- `main.py:857-873` her mesajda `bot_bans` fetchone; `:745` prefix handler, `:826` slash handler, `:249` `MyHelp`, `:484-487` `tree.sync()`, `:670+` registry.
- `core/embed.py:186` `usage_embed`; `core/embeds.py:56` footer; `core/responses.py:19` `respond`; `core/checks.py` raise metinleri.
- Kurulumda introspection: discord.py 2.7.1, `Interaction.locale/guild_locale`, `app_commands.locale_str`, `Translator.translate(string, locale, context)`, `Locale` enum mevcut.
- `Commands/administration/setup.py`: 16 View, 61 send/Embed çağrısı (grep sayımı).
- `HelpTourView`, `guild_settings`: bu ağaçta 0 sonuç.
