# Bot Çekirdeği — Geliştirici Kılavuzu

**Tarih + Saat:** 2026-12-11 12:12 (Asia/Istanbul)
**Kapsam:** `main.py`, `core/` (6 dosya), `Events/` (8 dosya) — komut kayıt/prefix,
`EmbedBuilder`, loglama akışı dahil.
**Yöntem:** Bu belge kod değiştirilmeden, dosyalar satır satır okunarak yazıldı.
Satır referansları (`dosya:satır`) bu worktree'deki güncel hâle aittir; kod
değiştikçe kayabilirler. `.env` değerleri bu belgede yer almaz.

Kapsanan dosyaların tam listesi (15 dosya):

| Dosya | Satır | Rol |
|---|---|---|
| `main.py` | 838 | Süreç girişi, bot örneği, help, hata hattı, cog yükleyici |
| `core/__init__.py` | 2 | Boş paket işareti |
| `core/checks.py` | 122 | Komut yetki kapısı (prefix + slash) |
| `core/database.py` | 646 | Oracle async havuz + SQLite→Oracle SQL çevirisi |
| `core/embed.py` | 93 | `EmbedBuilder` (fluent embed kurucu) |
| `core/logger.py` | 79 | Uygulama loglaması kurulumu |
| `core/utils.py` | 105 | JSON yardımcıları, süre ayrıştırıcı |
| `Events/applications.py` | 90 | Başvuru thread kabul/red logları |
| `Events/invites.py` | 121 | Davet önbelleği + davet logları |
| `Events/members.py` | 298 | Üye ayrılma/katılma, rol geri yükleme, ban/unban |
| `Events/messages.py` | 189 | Mesaj silme/düzenleme/toplu silme logları |
| `Events/moderation_events.py` | 92 | Audit-log tabanlı moderasyon logları |
| `Events/offline_forms.py` | 102 | Ertelenmiş form yayınlama (30 sn döngü + presence) |
| `Events/server.py` | 252 | Kanal/rol/emoji/sunucu olay logları |
| `Events/voice.py` | 198 | Ses kanalı oturum logları |

---

## 1. Mimari özet

### 1.1 Katmanlar

```
main.py                         süreç, bot örneği, help, hata hattı, cog yükleyici
  ├─ core/checks.py             komut yetki kapısı (decorator'lar framework'e takılır)
  ├─ core/database.py           Database: Oracle havuz, SQL çevirisi, log/cache metotları
  ├─ core/embed.py              EmbedBuilder: discord.Embed için fluent sarmalayıcı
  ├─ core/logger.py             setup_logging(): kök logger → dosya + konsol
  ├─ core/utils.py              json_load/json_save, parse_duration (çekirdek dışı yardımcılar)
Commands/ (bu belgenin kapsamı dışı)  kullanıcı komutları (cog'lar)
Events/                         gateway olay listener cog'ları (komut içermez)
```

### 1.2 Açılış sırası (main)

1. `core/logger` import edilir, `setup_logging()` çağrılır (`main.py:47,50`).
   Aslında sıra tersine yakın: modül import'ları (`main.py:17-27`) ve
   `load_dotenv()` (`main.py:35`) önce çalışır; token env'den okunur
   (`main.py:37-39`, yoksa import anında `RuntimeError`).
2. `intents` kurulur (`main.py:56-62`): `discord.Intents.default()` üzerine
   `message_content`, `members`, `guilds`, `presences`, `voice_states`, `invites`.
3. `bot_owner_ids` env `OWNER_ID`'den ayrıştırılır (`main.py:474`); bot örneği
   sabit `command_prefix="f."`, `help_command=MyHelp()`, `owner_ids` ile kurulur
   (`main.py:476-481`).
4. `main()` (`main.py:818-832`): loop exception handler → `bot.db = Database()`
   (`main.py:823`) → `await bot.db.init()` (`main.py:824`) → `async with bot:`
   içinde `await load_cogs()` (`main.py:828`) → `await bot.start(TOKEN)`
   (`main.py:829`); `finally`'de `bot.db.close()` (`main.py:831-832`).
   **DB, cog'lardan önce hazırdır** — cog'lar `bot.db`'nin var olduğunu varsayar.
5. `setup_hook` (`main.py:446-472`) bot başlamadan önce kalıcı view/dynamic item
   kayıtlarını yapar (ticket, private voice, form view'ları; her blok ayrı
   try/except). **`main.py` içinde `bot.tree.sync` çağrısı yoktur** — slash
   senkronu bu dosyada yapılmaz.

### 1.3 Komut kayıt ve prefix

- Prefix **sabit string** `f.`'dir (`main.py:477`); env veya callable değildir.
- `main.py`'de hiç `@bot.command` tanımı yoktur. Kullanıcı komutlarının tamamı
  `load_cogs()` (`main.py:487-528`) ile `bot.load_extension(...)` üzerinden yüklenen
  cog'lardadır:
  - `Commands/` altındaki `_` ile başlamayan `.py` dosyaları (`main.py:495-505`),
    ancak `_SKIP = {"moderation"}` (`main.py:494`) legacy modülü atlanır.
  - `Commands/administration/` alt paketi ayrıca (`main.py:508-519`).
  - `Events/` dosyaları (`main.py:521-528`).
  Her yükleme ayrı try/except içindedir; biri patlasa diğerleri yüklenir, hata
  `log.error("Cog yüklenemedi: ...")` olur. **Klasör listeleme (`os.listdir`)
  try dışındadır** (`main.py:495,510,522`) — klasör yoksa `main()` çöker.
  Sıralama `os.listdir` sırasına bağlıdır (garanti yok); `_` önekli dosyalar atlanır.
- Tek yerleşik komut help'tir: `MyHelp` (`main.py:247-434`) `f.help` ve alias
  `f.h` sağlar (`main.py:252-255`).
- Mesaj hattı: `on_message` (`main.py:769-785`) bot-ban SQL kontrolü yapar, sonra
  `bot.process_commands(message)` (`main.py:785`) çağırır. Prefix komutlar bu hatta
  ve `message_content` intent'ine (`main.py:57`) bağlıdır. Slash komutlar gateway
  interaction'larıyla gelir, bu hattan geçmez.
- Yetki: komutlar `@kumiho_check` / `@kumiho_app_check` dekoratörleriyle işaretlenir
  (bkz. §3.2). Web API registry'si `__kumiho_default_access__` özniteliğini okur
  (`main.py:615`).

### 1.4 Loglama akışı (özet)

```
modül: logging.getLogger(__name__)          (main.py:51, core/checks.py:10, core/utils.py:18, ...)
  └─ kök logger (seviye DEBUG)              core/logger.py:68-71
       ├─ RotatingFileHandler  Data/discord.log, 5MB × 3, seviye DEBUG   core/logger.py:48-56
       └─ StreamHandler (konsol), seviye INFO                            core/logger.py:61-63
discord / discord.http / discord.gateway logger'ları WARNING'e çekilir  core/logger.py:75-77
```

Ayrıca Discord içi "log kanalı" akışı *ayrı* bir kavramdır: `Events/` cog'ları
`log_settings` / `db_log_settings` tablolarından kanal + şalter okur, Discord'a
embed atar ve `Database.log_admin_event` / `log_db_event` ile DB'ye yazar (§5).

---

## 2. Veri akış şemaları (metin)

### 2.1 Prefix komut akışı

```
Kullanıcı mesajı "f.xxx ..."
  → main.on_message (main.py:769)
      → bot ise: return (main.py:770-771)
      → bot_bans SQL kontrolü (main.py:774)  [hata = fail-open, except: pass main.py:782-783]
  → bot.process_commands (main.py:785)
  → cog komutu + @kumiho_check predikatı (core/checks.py:106-109)
      → evaluate_kumiho_permissions (core/checks.py:20-98)
          DM? → sahip listesi kontrolü (checks.py:36-41)
          bot sahibi? → True (checks.py:44-46)
          sunucu sahibi? → True (checks.py:49-50)
          DB: command_permissions satırı (checks.py:55-84)
             is_enabled=0 → CommandDisabled
             allowed_roles ∩ user.roles = ∅ → CommandNotAllowed
             DB hatası / bozuk JSON → fail-closed CommandNotAllowed
          fallback: admin → True; "owner" default → reddet; "public" → True (checks.py:89-98)
  → komut gövdesi (Commands/ altında)
  → hata olursa: _handle_command_error (main.py:671-733, sıralı isinstance zinciri)
      → on_command_error (main.py:735-748) Forbidden'da DM fallback dener
```

Slash karşılığı aynı `evaluate_kumiho_permissions`'i `kumiho_app_check` ile çağırır
(`core/checks.py:118-121`) ve hatalar `@bot.tree.error` → `on_app_command_error`
(`main.py:751-765`) ile ephemeral yanıtlanır.

**Önemli fark:** Prefix yolu *tam nitelikli* komut adını (`qualified_name`,
örn. grup+alt komut) kullanırken slash yolu yalnızca yaprak adı
(`interaction.command.name`, `core/checks.py:107` vs `:119`) kullanır. Gruplu
komutlarda DB'deki `command_name` anahtarı iki yolda farklı olabilir.

### 2.2 Gateway olay → log akışı (Events deseni)

```
Discord gateway olayı
  → Events/*.py içindeki @commands.Cog.listener()
  → (a) helper: log_settings / db_log_settings satırından kanal + şalter oku
  → (b) bot.db.log_db_event(...)          → DB katmanı şalteri tekrar denetler
                                             (db_log_settings.<setting_key>), fail-open
        veya bot.db.log_admin_event(...)  → admin_events tablosu (şalter yok, her zaman yazar)
  → (c) log kanalına discord.Embed gönder (cog içi şalter kontrolüyle;
        çoğu yerde yalnızca discord.Forbidden yakalanır)
  → (ç) cache güncelleme (channel_cache / user_cache / roles / saved_roles)
```

Şalter denetiminin *nerede* olduğu dosyaya göre değişir (§6.3 risk).

### 2.3 Açılış zinciri

```
python main.py
  → load_dotenv (main.py:35), TOKEN zorunluluğu (main.py:37-39)
  → setup_logging (main.py:50)
  → KumihoBot örneği (main.py:476-481)
  → asyncio.run(main()) (main.py:835-836)
      → loop exception handler (main.py:820)
      → Database().init() → Oracle havuz (min=2,max=20) + channel_cache DDL denemesi
      → setup_hook: kalıcı view kayıtları (main.py:446-472)
      → load_cogs: Commands/ + Commands.administration/ + Events/ (main.py:487-528)
      → bot.start(TOKEN)
  → ilk on_ready: _ready_done guard (main.py:540-543)
      → bg_sync_cache arka plan görevi (main.py:552-566,569)
      → presence (main.py:571-578), sahip DM'leri (main.py:582-591)
      → bot_commands_registry yeniden inşası (main.py:595-622)
```

---

## 3. `core/` — dosya dosya

### 3.1 `core/__init__.py` (2 satır)

- `core/__init__.py:1-2`: yalnızca `from __future__ import annotations` ve yorum.
  Sınıf/fonksiyon/`__all__`/re-export yok. Ortak API yalnızca alt modül
  yollarından erişilir (`core.embed.EmbedBuilder` gibi). Yan etki yok.
- Çağıran: dolaylı — `core.checks`, `core.embed` vb. import'ları paketi başlatır
  (`main.py:47`, `main.py:625`, `main.py:686`).

### 3.2 `core/checks.py` — komut yetki kapısı

Modül düzeyi:

| Öğe | Konum | Not |
|---|---|---|
| `log` | `core/checks.py:10` | `logging.getLogger(__name__)` |
| `CommandDisabled` | `core/checks.py:12-13` | **Çift kalıtım:** `app_commands.CheckFailure` + `commands.CheckFailure` — hem slash hem prefix hata işleyicisinde yakalanır |
| `CommandNotAllowed` | `core/checks.py:15-16` | Aynı çift kalıtım |
| `OWNER_IDS_RAW` | `core/checks.py:18` | `os.getenv("OWNER_ID", "")` — **import anında** okunur |

#### `evaluate_kumiho_permissions(interaction_or_ctx, cmd_name, default_access) -> bool` — `core/checks.py:20-98`

- **Parametreler:** `interaction_or_ctx` (`discord.Interaction` veya prefix
  `Context`), `cmd_name: str`, `default_access: str` (`"public"`/`"owner"`).
- **Dönüş:** her zaman `True` **veya istisna** (`False` dönmez).
- **İşleyiş sırası:**
  1. Tipine göre `user`/`guild`/`bot` çıkarımı (`core/checks.py:26-33`).
  2. **DM** (`core/checks.py:36-41`): `default_access == "owner"` ise env sahip
     listesinde (`core/checks.py:38`) olmayan kullanıcı `CommandNotAllowed` alır.
  3. **Bot sahibi bypass:** env listesindeki kullanıcı `True` (`core/checks.py:44-46`).
     Not: discord.py `bot.owner_ids` bu bypass'a *dâhil değildir*; yalnızca env listesi.
  4. **Sunucu sahibi bypass:** `guild.owner_id` (`core/checks.py:49-50`).
  5. `is_admin` hesaplanır (`core/checks.py:52`), kullanımı 6. adıma ertelenir.
  6. **DB kontrolü** `core/checks.py:55-84`:
     `SELECT is_enabled, allowed_roles FROM command_permissions WHERE guild_id=? AND command_name=?`
     - Satır var ve `is_enabled == 0` → `CommandDisabled` (`core/checks.py:62-63`).
     - `allowed_roles` doluysa JSON parse (`core/checks.py:65-72`); bozuk JSON →
       `log.error` + `CommandNotAllowed` (**fail-closed**).
     - Rol listesi ∩ `user.roles` boşsa → `CommandNotAllowed` (`core/checks.py:77-78`);
       kesişirse `True` (`core/checks.py:79`).
     - Diğer DB hataları → `core/checks.py:83-84` log + fail-closed.
  7. **Fallback** (`core/checks.py:89-98`): admin → `True`; `default_access=="owner"`
     → `CommandNotAllowed`; aksi hâlde (public) → `True`.
- **Çağıranlar:** iki predikat (aşağıda); doğrudan import
  `Commands/administration/moderation.py:17`, `tests/test_checks_fail_closed.py:12`.
  Ayrıca wait_for/React-less cog'lar (`Commands/forms.py:15`) aynı dekoratör ailesini kullanır
  (kapsam dışı; bu belge yalnızca dekoratör kullanım sayısını not eder).
- **Riskler:**
  - Sahip listesi yalnızca env'den gelir; yanlış/eksik env sahibi de kilitler.
  - Env yalnızca import anında okunur (`core/checks.py:18`); değişim restart gerektirir.
    Aynı değişken `main.py:42`'de *ayrıca* okunur — iki bağımsız okuma.
  - Admin bypass'ı, özel rol zorlamasını **aşamaz**: rol listesi dolu ve kullanıcıda
    rol yoksa admin bile `core/checks.py:78`'de reddedilir.
  - DB satırı konumsal indeksle okunur (`row[0]`, `row[1]` — `core/checks.py:59-60`);
    sütun sırası değişirse sessizce yanlış yorumlanır.

#### `kumiho_check(default_access="public")` — `core/checks.py:100-110` (prefix)

- Hedef fonksiyona `__kumiho_default_access__` özniteliği yazar
  (`core/checks.py:105`) — bu, `main.py:615` registry'sinde okunur.
- Predikat `ctx.command.qualified_name` ile `evaluate_kumiho_permissions` çağırır
  (`core/checks.py:106-108`); `commands.check(predicate)(func)` döndürür (`core/checks.py:109`).
- discord.py API: `discord.ext.commands.check`.

#### `kumiho_app_check(default_access="public")` — `core/checks.py:112-122` (slash)

- Öznitelik yazar (`core/checks.py:117`); predikat `interaction.command.name`
  (yoksa `"unknown"`) kullanır (`core/checks.py:118-120`);
  `app_commands.check(predicate)(func)` döndürür (`core/checks.py:121`).
- discord.py API: `discord.app_commands.check`, `discord.Interaction`.

Kullanım: çalışma alanında `@kumiho_check`/`@kumiho_app_check` toplam 142 yerde
(`Commands/fun.py` 35, `economy.py` 28, `moderation.py` 23, `leveling.py` 17 vd.).

### 3.3 `core/embed.py` — `EmbedBuilder`

Sözleşme modül docstring'inde: `core/embed.py:10-18` (kur → `.build()` → `ctx.send(embed=...)`).

| Metot | Konum | Parametreler | Dönüş | Davranış |
|---|---|---|---|---|
| `__init__` | `core/embed.py:28-38` | `title=None`, `description=None`, `color=discord.Color.blurple()` | `None` | İç `discord.Embed` oluşturur, `self.embed`'e saklar |
| `set_author` | `core/embed.py:44-51` | `name`, `icon_url=None`, `url=None` | `self` | `Embed.set_author` sarar |
| `set_thumbnail` | `core/embed.py:53-55` | `url` | `self` | `set_thumbnail(url=url)` |
| `set_image` | `core/embed.py:57-59` | `url` | `self` | `set_image(url=url)` |
| `set_footer` | `core/embed.py:61-65` | `text`, `icon_url=None` | `self` | `set_footer(text=text, icon_url=icon_url)` |
| `add_field` | `core/embed.py:67-71` | `name`, `value`, `inline=False` | `self` | `add_field(...)` sarar |
| `set_timestamp` | `core/embed.py:73-81` | `dt=None` | `self` | Yoksa `datetime.now(timezone.utc)`; `self.embed.timestamp`'e doğrudan atar |
| `set_color` | `core/embed.py:83-85` | `color` | `self` | `self.embed.color = color` |
| `build` | `core/embed.py:91-93` | — | `discord.Embed` | `self.embed`'in **kendisini** döndürür (kopya değil) |

- **Çağıranlar:** `EmbedBuilder(` çalışma alanında 70 satırda:
  `Commands/administration/moderation.py` 57, `Commands/leveling.py` 8,
  `main.py` 4 (`main.py:688,698,708,718`). `Commands/administration/settings.py:6`
  yalnızca import eder.
- **Riskler:** uzunluk/alan doğrulaması yok (Discord embed sınırları aşılırsa gönderim
  anında `discord.HTTPException`); `build()` aynı nesneyi döndürdüğü için build sonrası
  zincirleme, daha önce teslim edilmiş embed'i de değiştirir; `set_timestamp` naive
  `datetime`'ı doğrulamaz.

### 3.4 `core/logger.py` — `setup_logging()` (`core/logger.py:20-79`)

- **Parametreler:** `log_file: str = "Data/discord.log"`, `level: int = logging.INFO`.
  **Dönüş:** `None`.
- **İşleyiş:** `_CONFIGURED` bayrağı handler'lar kurulmadan *önce* `True` yapılır
  (`core/logger.py:32`); zaten `True` ise erken dönüş (`core/logger.py:30-31`).
  Dizin oluşturulur (`core/logger.py:35`); formatter `[%(asctime)s] [%(levelname)-8s]
  [%(name)s] %(message)s`, tarih `%Y-%m-%d %H:%M:%S` (`core/logger.py:40-43`);
  dosya handler'ı `RotatingFileHandler` UTF-8, 5MB×3, `DEBUG`
  (`core/logger.py:48-56`); konsol `INFO` (`core/logger.py:61-63`); kök logger
  `DEBUG` + iki handler (`core/logger.py:68-71`);
  `discord*` logger'ları `WARNING` (`core/logger.py:75-77`); son bilgi mesajı
  (`core/logger.py:79`).
- **Çağıran:** tek çağrı `main.py:50`; import `main.py:47`.
- **Riskler:** `level` parametresi **kullanılmaz** (kök/dosya `DEBUG`, konsol sabit
  `INFO`); varsayılan yol CWD'ye göreli (`core/logger.py:20`), `BASE_DIR` mantığı yok;
  çıplak dosya adı verilirse `os.makedirs("")` hata verir (`core/logger.py:35`);
  bayrak erken setlendiği için yarıda kalan kurulum aynı process'te tekrar denenemez.

### 3.5 `core/utils.py` — yardımcılar

Modül düzeyi: `log` (`core/utils.py:18`). `discord` import'u **yoktur**.

#### `json_load(file) -> dict` — `core/utils.py:24-43`

- Yol `str()`'e çevrilir, yoksa `{}` (`core/utils.py:34-36`); UTF-8 okunur; JSON kökü
  dict değilse `{}`; `JSONDecodeError`/`OSError` → `log.warning` + `{}`
  (`core/utils.py:38-42`).
- **Çağıranlar:** `Commands/automod.py:31`, `Commands/giveaways.py:28`,
  `Commands/administration/setup.py:1157,1173,1250,1280,1304`.
- **Risk:** `UnicodeDecodeError` yakalanmaz — bozuk kodlamalı dosya istisna fırlatır.

#### `json_save(file, data) -> None` — `core/utils.py:46-60`

- Dizin yoksa oluşturur (`core/utils.py:55`); `json.dump(..., indent=4,
  ensure_ascii=False)` (`core/utils.py:57-58`); `OSError` → `log.error`, istisna yutulur
  (`core/utils.py:60`). Dönüş değeri olmadığı için çağıran başarısızlığı göremez.
- **Çağıranlar:** `Commands/automod.py:243,339,362`, `Commands/giveaways.py:72,190,217`,
  `Commands/administration/setup.py:1163,1257,1287,1310`.
- **Risk:** yazma atomik değil; serileştirilemeyen veri `TypeError` fırlatır (yakalanmaz).

#### `parse_duration(duration_str: str) -> int` — `core/utils.py:71-97`

- Regex `core/utils.py:67`: `(?P<value>\d+)\s*(?P<unit>[smhd]?)`, birim haritası
  `core/utils.py:68` `{"s":1,"m":60,"h":3600,"d":86400}`. Boş/`None` → `0`
  (`core/utils.py:88-89`); tüm eşleşmeler toplanır (`core/utils.py:92-95`); birimsiz
  değer dakika sayılır. Örnekler `core/utils.py:83-86`.
- **Tek çağıran:** `Commands/giveaways.py:155`.
- **Riskler:** eşleşmeyen karakter sessizce atlanır (`"10w"` → 600 sn); negatif işaret
  atlanır (`"-5m"` → 300); ondalık parçalanır (`"1.5h"` → 60 + 18000 = 18060);
  `str` olmayan girdi `AttributeError`.

#### `CONFIRM_WORDS` — `core/utils.py:105`

- `{"evet","yes","onayla","confirm","kabul"}` değiştirilebilir global `set`.
  Çalışma alanında çağıranı yoktur — fiilen ölü kod. Büyük/küçük harf duyarsız değildir.

### 3.6 `core/database.py` — Oracle havuz + SQL çevirisi

Lehçe sözleşmesi: çağıranlar **SQLite-görünümlü SQL + `?` bind** yazar; gerçekte
Oracle'a regex ile çevrilir. ID'ler her yerde `str()` ile VARCHAR2 kolonlara gider.

Modül düzeyi: `PROJECT_ROOT` (`core/database.py:44`), `.env` yükleme
(`:45-46` ve tekrar `:196-197` — import anında *ve* `init()` içinde),
`WALLET_DIR` (`:50`, env `KUMIHO_WALLET_DIR` veya `core/wallet/`),
`TABLE_PRIMARY_KEYS` (`:52-74`, 21 tablo — MERGE dönüşümünde kullanılır).

#### `DBRow` (dict alt sınıfı) — `core/database.py:7-40`

| Metot | Satır | Davranış |
|---|---|---|
| `__init__(cols, vals)` | `:8-11` | Sütun adlarını küçük harfe çevirir, dict'e doldurur; ham `vals` ayrıca saklanır |
| `__getitem__(key)` | `:13-20` | `int` → `vals[key]` (negatif indekse izinli); `str` → case-insensitive dict erişimi |
| `get(key, default=None)` | `:22-31` | `int` için aralık dışı/negatifse `default` — `__getitem__` ile **asimetrik** |
| `__contains__(key)` | `:33-36` | `str` ise küçük harfle kontrol |
| `__iter__` | `:38-40` (yorum) | Bilinçli override yok; iterasyon anahtarlar üzerindedir |

Çağıran: yalnızca `fetchone`/`fetchall` içindeki `rowfactory` lambdaları (`:374`, `:386`).

#### SQL segment yardımcıları

| Fonksiyon | Satır | Amaç |
|---|---|---|
| `_split_sql_segments(query)` | `:76-121` | Sorguyu kod / korumalı (tek-tırnak literal, çift-tırnak identifier, `--` ve `/* */` yorum) segmentlerine böler; Oracle `q'[...]'` desteklenmez (`:85`) |
| `_apply_outside_literals(query, func)` | `:124-129` | Dönüşümü yalnızca korumasız segmentlere uygular |
| `_code_only(query)` | `:132-136` | Yalnızca kod segmentlerini birleştirir (tetikleyici kontrolleri) |
| `_split_top_level_commas(text)` | `:139-159` | Parantez derinliği 0 virgüllerden böler (MERGE sütun/değer ayrımı) |

#### `Database` sınıfı — `core/database.py:162-646`

**Yaşam döngüsü:**

| Metot | Satır | Açıklama |
|---|---|---|
| `__init__()` | `:167-171` | `pool=None`, `_pool_open=False` |
| `user_db` / `admin_db` (property) | `:173-179` | Eski uyumluluk stub'ı; her zaman `self` döner (ayrı havuz yok) |
| `async init(ensure_schema=True)` | `:181-224` | İdempotent (açıksa erken döner, `:188`). Env `DB_USER/DB_PASSWORD/DB_DSN` (`:199-201`); `oracledb.create_pool_async(min=2, max=20, increment=2, config_dir=WALLET_DIR, wallet_location=WALLET_DIR, wallet_password=DB_PASSWORD)` (`:205-215`) — wallet parolası DB parolasıyla aynı kabul edilir. Hata: durumu sıfırlar, loglar, **raise eder** (`:220-224`). Başarıda `_ensure_channel_cache_columns()` |
| `is_pool_open()` | `:226-228` | `pool is not None and _pool_open` (kapsam içi çağıranı yok) |
| `async _ensure_channel_cache_columns()` | `:230-240` | `ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)`; hata metninde `00955`/`already exists` varsa sessiz geç, yoksa logla (raise etmez) |
| `async close()` | `:242-257` | Önce `pool=None, _pool_open=False`, sonra `await pool.close()` (DPY-1002 önleme); kapatma hatası warning olarak yutulur |

**SQL çeviri katmanı `_translate_query(query) -> str`** — `core/database.py:259-355`, sıralı, literal korumalı:

1. `LIMIT <sayı>` → `FETCH FIRST <sayı> ROWS ONLY` (`:275-278`); `LIMIT ?` → `FETCH FIRST ? ROWS ONLY` (`:279-282`).
2. `INSERT OR REPLACE INTO t (cols) VALUES (vals)` → `MERGE INTO ... USING (SELECT vals AS cols FROM DUAL) s ON (...) WHEN MATCHED THEN UPDATE SET ... WHEN NOT MATCHED THEN INSERT ...` (`:287-309`). Eşleşme yoksa (sütun listesi yok vb.) sorgu **değişmeden geçer**.
3. `INSERT OR IGNORE INTO ...` → `BEGIN INSERT INTO ...; EXCEPTION WHEN DUP_VAL_ON_INDEX THEN NULL; END;` (`:312-313`).
4. `INSERT ... ON CONFLICT (cols) DO UPDATE SET ...` → `MERGE INTO` (`:316-339`); `excluded.` öneki `s.` yapılır (`:331`).
5. `\blevel\b` → `"LEVEL"` (Oracle reserved word; `levels`/`level_rewards` etkilenmez) (`:344-347`).
6. `?` → `:1, :2, ...` sıralı bind numaraları; literal içindeki `?` sayaç tüketmez (`:349-354`). MERGE dönüşümlerinde üretilen `?`'ler de bu aşamada numaralanır — sıra korunur.

**Temel CRUD:**

| Metot | Satır | Davranış |
|---|---|---|
| `async execute(query, *args)` | `:357-363` | Çeviri + `pool.acquire()` + `cursor.execute` + **`commit()`**; rowcount/lastrowid dönmez |
| `async fetchone(query, *args)` | `:365-376` | `conn.autocommit=False` set eder; `cursor.description`'dan `DBRow`; commit/rollback yapmadan bırakır |
| `async fetchall(query, *args)` | `:378-388` | `fetchone` ile aynı ama `autocommit=False` **set etmez** (tutarsızlık) |
| `async executemany(query, data)` | `:390-396` | Çeviri + `cursor.executemany` + `commit()` |

Üçü de havuz kapalıysa koruma yapmaz — `None.acquire()` → `AttributeError`.

**Spesifik metotlar:**

| Metot | Satır | Tablo / politika |
|---|---|---|
| `async log_admin_event(guild_id, admin_id, action_type, target_id, reason="Belirtilmedi")` | `:402-421` | `INSERT admin_events(..., timestamp=SYSTIMESTAMP)`; hata **yükselir** (yutmaz), önce `log.info` |
| `async log_db_event(guild_id, event_type, setting_key, user_id, details, channel_id=None)` | `:423-472` | `db_log_settings` şalter kontrolü (`row[setting_key]!=1` ise erken döner); satır yoksa `INSERT OR IGNORE db_log_settings` dener; `channel_cache.channel_name` snapshot'ı `details`'e gömülür; `INSERT db_event_logs`. Ayar/INSERT hataları log+**yutulur (fail-open)**. `setting_key` dinamik sütun adıdır — sanitize edilmez. `details` dict ise `json.dumps(ensure_ascii=False)`, değilse `str()` |
| `async log_db_events_bulk(events)` | `:474-506` | Her `ev` 5'li tuple `(guild_id, event_type, user_id, details, channel_id)`; aynı channel_name snapshot'ı; `executemany`. **Şalter kapısı yok**; hatalar yutulur |
| `async update_user_cache(user_id, username, avatar_url)` | `:508-524` | Ham MERGE (`_translate_query` kullanılmaz, `:1,:2,:3` bind); hata yutulur |
| `async update_channel_cache(guild_id, channel_id, channel_name)` | `:526-542` | Ham MERGE; `deleted_at=NULL` (yeniden belirmede soft-delete geri alınır); hata yutulur |
| `async bulk_sync_channel_cache(guild_id, channels)` | `:544-563` | Sıralı `update_channel_cache` döngüsü (her biri ayrı bağlantı+commit) + liste dışı kanallara `UPDATE ... SET deleted_at=SYSTIMESTAMP WHERE ... NOT IN (?,...)`. **Atomik değildir** |
| `async mark_channel_deleted(channel_id)` | `:565-572` | `UPDATE channel_cache SET deleted_at=SYSTIMESTAMP WHERE channel_id=? AND deleted_at IS NULL`; hata yutulur |
| `async update_role_cache(guild_id, role_id, role_name)` | `:574-581` | `INSERT OR IGNORE INTO roles`; hata yutulur |
| `async sync_user_roles_bulk(guild_id, data)` | `:583-595` | `DELETE user_current_roles` sonra `executemany INSERT`; hata yutulur; **DELETE ve INSERT ayrı commit** — ortada hata olursa tablo boş kalır |
| `async add_user_role(...)` | `:597-604` | `INSERT OR IGNORE user_current_roles`; hata yutulur |
| `async remove_user_role(...)` | `:606-613` | `DELETE user_current_roles`; hata yutulur |
| `async clear_user_roles(guild_id, user_id)` | `:615-622` | `DELETE user_current_roles`; hata yutulur |
| `async fetch_admin_events(guild_id, target_id=None, limit=10)` | `:624-645` | `SELECT * FROM admin_events ... FETCH FIRST {limit} ROWS ONLY`; hata yükselir. **`limit` f-string ile gömülür** — tip denetimi yok, enjeksiyon yüzeyi |

**Kapsam içi çağıran özeti:** `bot.db` kurulumu `main.py:823-824,832`;
`fetchone` → `main.py:776`, `core/checks.py:56`, tüm `Events/` dosyaları;
`log_db_event` → `Events/voice.py`, `messages.py`, `invites.py`, `applications.py`,
`server.py`, `members.py` (satır listesi §5 tablosunda); `user_db` →
`main.py:774` (`if bot.db and bot.db.user_db:` — stub her zaman `self` döndürdüğü
için kontrol fiilen anlamsızdır). `sync_user_roles_bulk`, `clear_user_roles`,
`fetch_admin_events`, `is_pool_open`, `admin_db`'nin kapsam içi çağıranı yoktur.

**Riskler:** regex çevirisi desteklenmeyen kalıpta sessizce geçip Oracle'da patlar
(`LIMIT n OFFSET m`, sütun listesiz `INSERT OR REPLACE`, `ON CONFLICT DO NOTHING`);
`fetch_admin_events`'te `limit` ve `log_db_event`'te `setting_key` enjeksiyon yüzeyi;
senkron metotlarda atomiklik yok; `bulk_sync_channel_cache` `NOT IN` listesi 999
kanalı aşarsa ORA-01795; `fetchone`/`fetchall` autocommit tutarsızlığı; wallet
parolası DB parolasıyla aynı varsayımı; `DBRow` negatif indeks asimetrisi.

---

## 4. `main.py` — dosya dosya

### 4.1 Modül düzeyi

| Öğe | Konum | Davranış |
|---|---|---|
| Import'lar | `main.py:17-27` | `asyncio, logging, os, sys, threading, Path`, `discord`, `commands`, `load_dotenv` |
| `BASE_DIR` | `main.py:30` | `Path(__file__).resolve().parent` — cog keşfi CWD'ye değil repo köküne dayanır |
| `load_dotenv()` | `main.py:35` | `.env` yükler |
| `TOKEN` | `main.py:37-39` | `TOKEN` veya `DISCORD_TOKEN`; yoksa import anında `RuntimeError` |
| `STATUS` | `main.py:40` | Presence metni girdisi (varsayılan `f.help`) |
| `MY_TWITCH` | `main.py:41` | Streaming presence URL girdisi |
| `OWNER_IDS_RAW` | `main.py:42` | Sahip listesi; ayrıca `core/checks.py:18`'de bağımsız okunur |
| `setup_logging()` + `log` | `main.py:47-51` | Logger kurulumu ve modül logger'ı |
| `intents` | `main.py:56-62` | §1.2 |

### 4.2 `HelpPagesView(discord.ui.View)` — `main.py:68-244`

| Metot | Konum | Davranış / parametre / dönüş |
|---|---|---|
| `__init__(help_command, mapping)` | `main.py:69-90` | `timeout=120`; Prev/Page/Next butonları (`main.py:77-85`); callback bağlama (`main.py:87-88`); `build_dropdown()` çağırır |
| `build_dropdown()` | `main.py:92-134` | Cog'ları `category`/`category_emoji` özniteliklerine göre gruplar (varsayılan `"General"`/`"📜"`); `SelectOption` + tek değerli `Select`; `clear_items()` sonrası select+3 buton ekler; dönüş `None` |
| `update_buttons()` | `main.py:136-146` | Sayfa sayısına göre buton disabled durumları + `Page X/Y` etiketi |
| `interaction_check(interaction)` | `main.py:148-155` | Yalnızca yardım isteği sahibi; değilse ephemeral uyarı + `False`. Framework çağırır |
| `help_select_callback(interaction)` | `main.py:157-213` | `defer()` → `interaction.data["values"][0]` kategori → `help_command.filter_commands(...)` (hata yutulur, `main.py:168-169`) → 6'şar komutluk embed parçaları (`main.py:185-207`) → `edit_original_response`. Boş kategoride kırmızı embed (`main.py:176-183`) |
| `prev_page` / `next_page` | `main.py:215-237` | İndeks kaydırır, `defer()` + `edit_original_response`; `HTTPException` yutulur |
| `on_timeout()` | `main.py:239-244` | `self.message` varsa siler; `HTTPException` yutulur |

- **Çağıran:** tek üretim çağrısı `main.py:327`.
- **Riskler:** `current_embeds[self.index]` (`main.py:211-212,222,234`) — başlangıçta
  butonlar disabled (`main.py:78,84`) ama kategori seçilmeden aktif hâle gelirse
  `IndexError`; `interaction.data["values"][0]` (`main.py:161`) doğrulanmadan indekslenir;
  `self.help_command.context.author` (`main.py:149`) bayat olabilir (view 120 sn yaşar).

### 4.3 `MyHelp(commands.DefaultHelpCommand)` — `main.py:247-434`

| Metot | Konum | Davranış |
|---|---|---|
| `__init__()` | `main.py:250-256` | `command_attrs={"help": ..., "aliases": ["h"]}` |
| `command_callback(ctx, *, command=None)` | `main.py:258-287` | Argümanı cog adıyla (büyük/küçük duyarsız, `main.py:263-267`) veya `get_command` zinciriyle çözer, `super()`'a devreder |
| `send_bot_help(mapping)` | `main.py:289-329` | Admin/sahip tespiti (`main.py:292-305`); cog'ları toplar ama **`main.py:313`'te filtrelenmiş listeyi değil özgün `cmd_list`'i saklar**; `"Owner"` cog'unu yetkisizden gizler (`main.py:311-312`); açılış embed'i + `HelpPagesView`, `destination.send(...)` (`main.py:327-329`) |
| `send_cog_help(cog)` | `main.py:331-368` | Owner cog için yetki kapısı (`main.py:332-350`); cog embed'i + komut alanları |
| `send_group_help(group)` | `main.py:370-407` | Grup imzası, alt komut listesi, alias alanları; footer sabit `f.help` metni (`main.py:404-406`) |
| `send_command_help(command)` | `main.py:409-434` | Komut imzası + alias alanları; `get_destination().send(embed=...)` |

- **Çağıran:** `main.py:479`; metotlar discord.py help framework'ü tarafından çağrılır.
- **Riskler:** `main.py:313` hatası — gizli/filtreli komutlar dropdown'a sızabilir;
  `main.py:357` `f"**{cog.description}**" or "..."` — açıklama `None` ise f-string
  `"**None**"` (truthy) olur, fallback dalı asla çalışmaz; sahip kontrolü üç yerde
  tekrarlanır (`main.py:292-305`, `332-350`, env taramaları) — tutarsız güncelleme riski.

### 4.4 `KumihoBot(commands.Bot)` ve bot örneği — `main.py:440-481`

| Öğe | Konum | Davranış |
|---|---|---|
| `__init__(*args, **kwargs)` | `main.py:441-444` | `super().__init__` + `self._ready_done = False` |
| `setup_hook()` | `main.py:446-472` | Kalıcı view kaydı: ticket view'ları (`main.py:449-452`), private voice (`main.py:458-460`), form view + dynamic item'lar (`main.py:466-469`); her blok ayrı try/except + `log.error` |
| `bot_owner_ids` | `main.py:474` | `OWNER_ID` env'inden `int` kümesi (`isdigit` olmayanlar elenir) |
| `bot` örneği | `main.py:476-481` | `KumihoBot(command_prefix="f.", intents=intents, help_command=MyHelp(), owner_ids=... or None)` |

- **Risk:** `main.py:474`'te `isdigit()` ile elenen girdiler, help yolunda string
  olarak ayrıca yorumlanır (`main.py:301-303`) — iki sahip tanımı ayrışabilir.

### 4.5 `load_cogs()` — `main.py:487-528`

Parametre/dönüş: yok / `None` (async). `Commands/` (`main.py:495-505`),
`Commands/administration/` (`main.py:508-519`), `Events/` (`main.py:522-528`)
kesfi; dosya başına ayrı try/except + log. Çağıran: `main.py:828`.
API: `bot.load_extension`. Risk: §1.3'teki `os.listdir` try-dışı ve sıralama belirsizliği.

### 4.6 Olaylar (`@bot.event`)

#### `on_ready()` — `main.py:534-622` (+ iç `bg_sync_cache`, `main.py:552-566`)

- Guard: `main.py:540-543` `_ready_done` ise erken dönüş; bayrak await öncesi setlenir.
- `bg_sync_cache`: tüm guild/rol/kanal/üyeler için `update_role_cache` /
  `bulk_sync_channel_cache` / `update_user_cache`; `main.py:569` ile arka plan görevi.
- Presence: `main.py:571-578` streaming activity (`STATUS`, sunucu sayısı, Twitch URL).
- Sahip DM'leri: `main.py:582-591`, hata `log.warning`.
- Web API registry: `main.py:595-622` — `bot_commands_registry` tablosu oluşturulur,
  eski kolon için `ALTER TABLE` (hata yutulur, `main.py:604-607`), tablo **boşaltılır**
  (`main.py:609`), `bot.walk_commands()` ile gizli olmayan her komut satır satır
  eklenir (`main.py:611-619`); `default_access`, callback'teki
  `__kumiho_default_access__`'ten (`main.py:615`).
- **Risk:** tablo boşaltılıp tek tek doldurulur — işlem ortasında çökerse registry
  boş/eksik kalır. Cache senkronu sıralı DB çağrısı yapar (büyük guild'lerde yavaş).

#### Guild/kanal olayları

| Fonksiyon | Konum | Davranış |
|---|---|---|
| `on_guild_join(guild)` | `main.py:628-634` | Log + `bulk_sync_channel_cache` |
| `on_guild_channel_create(channel)` | `main.py:637-640` | `update_channel_cache` |
| `on_guild_channel_delete(channel)` | `main.py:643-659` | `channel_cache`'te soft-delete (`deleted_at=SYSTIMESTAMP`, yalnızca `deleted_at IS NULL` ise); hata uyarı logu |
| `on_guild_channel_update(before, after)` | `main.py:662-666` | İsim değiştiyse cache güncelleme |

#### Hata hattı

- `_handle_command_error(ctx, error)` — `main.py:671-733`: sıralı `isinstance`
  zinciri. `CommandNotFound` → düz metin; `NotOwner` → `str(error)`;
  `MissingRequiredArgument` → parametre adı; `BadArgument` → `f.help`
  yönlendirmesi; `BotMissingPermissions` → `EmbedBuilder` kırmızısı (yerel import
  `main.py:686`); `CommandDisabled` (`main.py:695`) / `CommandNotAllowed`
  (`main.py:705`) → EmbedBuilder; `MemberNotFound` (`main.py:715`);
  `MissingPermissions` → düz metin; genel `CheckFailure` → yalnız `log.warning`,
  kullanıcıya yanıt yok (`main.py:729-731`); eşleşmeyen her şey
  `log.error(..., exc_info=error)` (`main.py:733`), kullanıcı yanıtsız.
  **Sıra kritik:** `CommandDisabled/NotAllowed`, ebeveynleri `CheckFailure`'dan önce yakalanmalı.
- `on_command_error(ctx, error)` — `main.py:735-748`: `_handle_command_error`'ı
  çağırır; `discord.Forbidden`'da DM fallback (hata yutulur). Risk: DM context'inde
  `ctx.guild.name` `None` olabilir → `AttributeError` iç except'e düşer, sessizce vazgeçilir.
- `on_app_command_error(interaction, error)` — `main.py:751-765` (`@bot.tree.error`):
  `CommandDisabled`/`CommandNotAllowed`/`app_commands.CheckFailure` için ephemeral
  yanıt (`response.is_done()` kontrolüyle); diğerleri `log.error`.

#### `on_message(message)` — `main.py:768-785`

Bot yazarları yok sayılır (`main.py:770-771`). `bot_bans` SQL kontrolü her mesajda
(`main.py:774-783`); satır varsa komut işlenmeden dönülür (sessiz ban); sorgu hatası
**fail-open** (`except: pass`). Sonunda `bot.process_commands(message)` (`main.py:785`).
Risk: her mesaj bir DB round-trip'i; `bot.db` özniteliği yoksa `AttributeError`
(guard öznitelik varlığını değil değerini sorgular).

### 4.7 Anti-crash katmanı — `main.py:791-820`

| Fonksiyon | Konum | Davranış |
|---|---|---|
| `handle_crash(loop, context)` | `main.py:791-795` | Loop exception handler; `log.critical("ANTICRASH (ASYNCIO)...")` |
| `handle_sys_crash(exctype, value, tb)` | `main.py:798-800` | `log.critical("ANTICRASH (SYSTEM)", exc_info=...)` |
| `handle_thread_crash(args)` | `main.py:803-808` | `args.exc_type/exc_value/exc_traceback` ile critical log |
| Atamalar | `main.py:811-812` | `sys.excepthook`, `threading.excepthook` — **import anında yan etki**; loop handler `main.py:820`'de `main()` içinde |

### 4.8 Giriş noktası — `main.py:818-836`

`main()`: loop handler (`main.py:820`) → `bot.db = Database()` (`main.py:823`) →
`await bot.db.init()` (`main.py:824`) → `async with bot:` içinde `load_cogs()`
(`main.py:828`) + `bot.start(TOKEN)` (`main.py:829`); `finally`'de `bot.db.close()`
(`main.py:831-832`). `if __name__ == "__main__": asyncio.run(main())` (`main.py:835-836`).

---

## 5. `Events/` — dosya dosya

Ortak desen: her dosya bir `commands.Cog` + modül düzeyi `async def setup(bot)` →
`await bot.add_cog(...)` içerir. Listener'lar `@commands.Cog.listener()` ile
kayıtlıdır; hiçbiri komut değildir. Dönüşler aksi belirtilmedikçe `None`'dır.
DB logları genellikle `bot.db.log_db_event(guild_id, event_type, setting_key,
user_id, details, channel_id=...)` üzerinden atılır; şalter denetimi kısmen cog
içinde, kısmen DB katmanında yapılır (tutarlı değildir, §6.3).

### 5.1 `Events/applications.py` — `ApplicationEvents` (`:8`)

| Fonksiyon | Kayıt / tetik | Parametre → dönüş | Yan etkiler | Riskler |
|---|---|---|---|---|
| `__init__(bot)` | Cog kurulumu (`:11`) | `bot` → — | `self.bot` | — |
| `get_log_channel(guild)` (`:14`) | Yardımcı | `Guild` → `TextChannel\|None` | `log_settings.basvuru_channel` okur; çözülemezse `log.warning` | `fetch_channel` hataları geniş yakalanır, sessiz `None` |
| `on_thread_update(before, after)` (`:22-23`) | `@Cog.listener()` | `Thread, Thread` → `None` | Tag'de "kabul/onay" → `log_db_event(app_accept/app_accept_on)` + yeşil embed; "red/iptal" → `app_reject/app_reject_on` + kırmızı embed | Alt-string eşleşmesi yanlış pozitif; çok tag → çok log/embed; `username` alanına isim yerine `owner_id` yazılır (`:49,73`), avatar `None`; yalnızca `Forbidden` yakalanır, DB hatası listener'ı düşürür |

`setup` (`:89`): `bot.add_cog(ApplicationEvents(bot))`.

### 5.2 `Events/invites.py` — `InviteEvents` (`:8`)

Durum: `self.invites: {guild_id: {code: uses}}` önbelleği (`:13`).

| Fonksiyon | Kayıt / tetik | Parametre → dönüş | Yan etkiler | Riskler |
|---|---|---|---|---|
| `get_log_channel(guild)` (`:15`) | Yardımcı | `Guild` → `TextChannel\|None` | `davet_channel` okur | — |
| `update_invites_cache(guild)` (`:23`) | Yardımcı | `Guild` → `None` | `guild.invites()` ile cache yeniler | Yalnızca `Forbidden` yakalanır; `HTTPException` listener'ı düşürür |
| `on_ready()` (`:30-31`) | Listener | — → `None` | Tüm guild'lerde cache doldurur | Her reconnect'te yeniden çalışır |
| `on_guild_join(guild)` (`:35-36`) | Listener | `Guild` → `None` | Cache doldurur | — |
| `on_invite_create(invite)` (`:39-40`) | Listener | `Invite` → `None` | Cache yeniler; `log_db_event(invite_create/invite_create_on, ...)` (`:44`) | **7 pozisyonel argüman geçilir** (sondaki `invite.inviter`); `log_db_event` imzası 6 parametre kabul eder (`core/database.py:423-430`) → çağrı anında `TypeError` |
| `on_invite_delete(invite)` (`:46-47`) | Listener | `Invite` → `None` | Cache yeniler; **yine `invite_create` olayı loglar** (`:51`) | **Bug:** silme, "Davet Oluşturuldu" olarak loglanır; aynı 7-argüman uyumsuzluğu |
| `on_member_join(member)` (`:53-54`) | Listener | `Member` → `None` | Eski/yeni invite `uses` karşılaştırması; `invite_use/invite_use_on` DB logu; `davet_channel`'a embed (davet eden/kod/kullanım) | Eşzamanlı katılımlarda ilk eşleşmede `break` (`:70`) → yanlış davet atfı; `Forbidden`'da cache boş listeyle üzerine yazılır (`:73`); bulunamazsa yine DB logu atılır |

`setup` (`:120`).

### 5.3 `Events/members.py` — `Members` (`:17`)

| Fonksiyon | Konum | Davranış | Riskler |
|---|---|---|---|
| `__init__(bot)` | `:20` | `self.bot` | — |
| `get_log_channel(guild)` | `:23` | `rol_channel` okur → `TextChannel\|None` | Hata yakalama diğer dosyalardan dar (`:30`) |
| `get_mod_settings(guild)` | `:33` | `(mod_channel, mod_role_on)` okur → `(TextChannel\|None, dict\|None)` | `mod_channel` yoksa ayarlar ne olursa olsun `(None, None)` (`:37`) |
| `on_member_remove(member)` | `:44-45` | Audit log'dan manuel kick tespiti → `log_admin_event(KICK)` (bot yapmadıysa); yönetilmeyen rolleri `saved_roles`'a DELETE+INSERT; `rol_channel`'a embed | Audit yarış durumu (limit=5, ilk eşleşmede `break`); DELETE/INSERT atomik değil; rol yoksa erken döner |
| `on_member_join(member)` | `:102-103` | `saved_roles`'ı okur, `member.add_roles(...)` ile geri yükler, kayıtları siler; embed | Geri yükleme kısmen başarısız olsa bile kayıtlar silinir (`:131`); yalnızca `HTTPException` yakalanır; hiyerarşi/izin ön kontrolü yok |
| `on_member_update(before, after)` | `:147-148` | Rol farkı başına: `log_db_event(role_add/role_remove)`, bot dışı ise `log_admin_event(ROLE_ADD/ROLE_REMOVE)`, `add_user_role/remove_user_role`, `mod_channel`'a embed (şalter `mod_role_on`) | Rol sayısı aynıysa erken dönüş (`:149`) → aynı sayılı değişim (swap) kaçar; audit'ten yetkili tahmini yarışa açık |
| `on_member_ban(guild, user)` | `:260-261` | Audit'ten manuel ban → `log_admin_event(BAN)` | `moderation_events.py` ile çakışma → çift kayıt riski |
| `on_member_unban(guild, user)` | `:278-279` | Audit'ten manuel unban → `log_admin_event(UNBAN)` | Aynı çift kayıt riski |

`setup` (`:297`). Not: `import json` (`:8`) kullanılmıyor. Aynı event'i
`invites.py` de dinler (`on_member_join`) — iki cog bağımsız çalışır, sıra tanımsız.

### 5.4 `Events/messages.py` — `Messages` (`:8`)

Durum: audit cache `{}` + guild bazlı zaman damgası (`:13-14`).

| Fonksiyon | Konum | Davranış | Riskler |
|---|---|---|---|
| `get_log_settings(guild)` | `:16` | `msg_channel, msg_delete_on, msg_edit_on, mod_channel, mod_msg_on` okur → `dict\|None` | — |
| `get_log_channel(guild, channel_id)` | `:24` | `int` → `TextChannel\|None` | — |
| `on_message_delete(message)` | `:30-31` | Audit cache (2 sn TTL, guild bazında) ile silen yetkiliyi tahmin eder; her durumda `log_db_event(msg_delete` veya yetkili varsa `mod_msg_delete`, `setting_key=msg_delete_on)`; embed: yetkili sildiyse `mod_channel/mod_msg_on`, kendisi sildiyse `msg_channel/msg_delete_on` | Boş içerikli (salt ek) mesajlar atlanır (`:36`); `entry.extra.channel` `None` ise döngü exception ile yarıda kesilir (`:56`); tam mesaj içeriği DB'ye yazılır (gizlilik); cache yalnızca guild bazında temizlenir |
| `on_message_edit(before, after)` | `:114-115` | `log_db_event(msg_edit/msg_edit_on)` (eski+yeni içerik, jump_url); `msg_channel`'a embed | İçerik aynıysa atlanır; ek-only düzenlemeler yakalanmaz |
| `on_bulk_message_delete(messages)` | `:165-166` | Yalnızca Discord embed'i (sayı+kanal); **DB logu yok** | Bot mesajları dahil; `messages[0]` varsayımı |

`setup` (`:188`).

### 5.5 `Events/moderation_events.py` — `ModerationEvents` (`:8`)

| Fonksiyon | Konum | Davranış | Riskler |
|---|---|---|---|
| `get_mod_log_channel(guild)` | `:14` | `mod_channel` okur → `TextChannel\|None` | — |
| `on_audit_log_entry_create(entry)` | `:25-26` | Botun kendi işlemlerini atlar (`:28`); kick/ban/unban/member_update (timeout)/member_role_update için `log_admin_event(mod_kick/mod_ban/mod_unban/mod_timeout/mod_role)` + `mod_channel`'a turuncu embed | `member_update` filtresi yalnızca `communication_disabled_until` özniteliğinin varlığına bakar (`:44`) → timeout olmayan güncellemeler de `mod_timeout` loglanabilir; şalter kontrolü yok, her zaman DB logu; `members.py` loglarıyla **mükerrer kayıt** |

`setup` (`:91`).

### 5.6 `Events/offline_forms.py` — `OfflineForms` (`:10`)

Diğerlerinden farklı: listener'a ek olarak `tasks.loop` kullanır; tip anotasyonu yok.

| Fonksiyon | Konum | Davranış | Riskler |
|---|---|---|---|
| `__init__(bot)` | `:11` | `random_publish_loop.start()` | Loop, cog yüklenirken başlar |
| `cog_unload()` | `:15` | Senkron unload kancası; `random_publish_loop.cancel()` | discord.py 2.x'te unload senkron olabilir |
| `random_publish_loop` | `:18-19`, `@tasks.loop(seconds=30.0)`, gövde `:18-32` | `pending_offline_forms`'ta `publish_mode='random' AND publish_at <= now` satırlarını `_publish_form` ile yayınlar; hata `log.error` | Her 30 sn DB sorgusu; `publish_at` tip uyumu varsayımı |
| `before_random_publish_loop` | `:33-34`, `@loop.before_loop` | `bot.wait_until_ready()` bekler | — |
| `on_presence_update(before, after)` | `:37-38` | Kullanıcı `offline` olunca `publish_mode='offline' AND submitter_id=?` satırlarını yayınlar; hata `log.error` (`:53`) | Presence update'leri sık ateşlenir; sıralı yayın |
| `_publish_form(row)` | `:55` | Guild/kanal yoksa satırı siler; `embed_json`'dan `Embed.from_dict`; footer'dan `Form ID: (\S+)` regex'iyle ID çıkarır; **race fix: önce DELETE, sonra `channel.send`**; ID varsa `trigger_btn_{id}` butonlu View ekler; başarı `log.info`, hata `log.error` | Silme gönderimden önce olduğu için gönderim başarısız olursa form kaybolur (bilinçli ödünleşme, `:82`) |

`setup` (`:101`).

### 5.7 `Events/server.py` — `ServerEvents` (`:8`)

| Fonksiyon | Konum | Davranış | Riskler |
|---|---|---|---|
| `get_log_settings(guild)` | `:14` | `(mod_channel, sunucu_channel, dict\|None)` döner; `mod_channel, sunucu_channel` + 5 şalter okur; kanal çözülemezse `log.warning` | Satır yoksa `settings=None` döner (`:20`) |
| `_get_audit_user(guild, action, target_id)` | `:39` | Audit log'dan yetkili mention'ı, yoksa `"Bilinmiyor"` → `str` | Yarış durumu, limit=5 |
| `on_guild_channel_create(channel)` | `:50-51` | Çift şalter: `db_log_settings.mod_channel_on` (DB log) + `log_settings.mod_channel_on` (embed); `mod_channel`'a embed | `settings.get` (`:55`) — satır yoksa `None.get` → `AttributeError` riski |
| `on_guild_channel_delete(channel)` | `:74-75` | Önce `mark_channel_deleted` (soft-delete, isim geçmişi korunur); sonra create ile aynı log akışı | `settings=None` riski aynı (`:84`) |
| `on_guild_channel_update(before, after)` | `:103-104` | İsim değişti → `mod_channel` logu+embed; izinler değişti → `srv_perm/srv_perm_on` logu + `sunucu_channel` embed'i | DB logu şalter kontrolsüz çağrılır (DB katmanına güvenilir); `settings.get(...)` varsayılanı `1` → şalter kolonu yoksa "açık" sayılır |
| `on_guild_role_create(role)` | `:146-147` | `update_role_cache`; `srv_role/srv_role_on` DB logu; `sunucu_channel` embed'i | `settings=None` riski |
| `on_guild_role_delete(role)` | `:164-165` | `srv_role` DB logu + embed | Rol cache'inden **silme yok** (yalnız create günceller) |
| `on_guild_update(before, after)` | `:181-182` | İsim/ikon değişimi ayrı ayrı `srv_update/srv_update_on` logu + embed | Yalnızca isim ve ikon izlenir |
| `on_guild_emojis_update(guild, before, after)` | `:210-211` | Eklenen/silinen her emoji için `srv_emoji/srv_emoji_on` logu + embed | Yetkili yalnızca **ilk** emojinin audit kaydından alınır, tümüne uygulanır (`:218,232`) |
| `_send_log(channel, embed)` | `:245` | `channel.send`; `Forbidden`'da `log.warning` | Yalnızca `Forbidden` yakalanır |

`setup` (`:251`).

### 5.8 `Events/voice.py` — `VoiceEvents` (`:9`)

Durum: `self.sessions: {member_id: join_timestamp}` (`:14`).

| Fonksiyon | Konum | Davranış | Riskler |
|---|---|---|---|
| `on_ready()` | `:16-17`, gövde `:16-55` | `voice_synced` bayrağıyla bir kez: şalter (`db_log_settings.ses_join_on`) açıksa seste olan bot-dışı üyeler için `sessions` doldurur, `update_user_cache/update_channel_cache`, toplu `log_db_events_bulk(ses_join)` | Bayrak yalnızca örnek ömründe korur; restart'ta resync gerekir |
| `get_log_settings(guild)` | `:57` | `(TextChannel\|None, dict\|None)`; `ses_channel, ses_join_on, ses_switch_on, ses_stream_on` okur | **`ses_camera_on` seçilmez** (`:58`) |
| `on_voice_state_update(member, before, after)` | `:68-69` | Bot üyeler atlanır; önce `update_user_cache` (`:73`); join → `ses_join` (+kanal cache); leave → `sessions.pop` ile süre hesabı, `ses_leave` (setting_key yine `ses_join_on`); switch → `ses_switch_leave`+`ses_switch_join` DB, embed `ses_switch_on`; stream aç/kapa → `ses_stream_on/off`; kamera aç/kapa → `ses_camera_on/off` | **Oturum anahtarı yalnızca `member_id`** (`:14,34,83,105`) → aynı kullanıcının birden çok sunucudaki oturumları çakışır; switch'te `sessions` başlangıcı güncellenmez → süre önceki kanalı da içerir; kamera embed'i `settings.get("ses_camera_on")` ile koşullu (`:190`) ancak kolon seçilmediği için pratikte hiç gitmez; aynı `embed` nesnesi stream+kamera'da yeniden kullanılır; `ses_leave`/`ses_switch_*` için setting_key olarak `ses_join_on` kullanılması switch şalterinden bağımsız DB kaydı demek |

`setup` (`:197`).

**Yükleme notu:** Events cog'ları `setup_hook`'ta *değil*, `load_cogs()` içinde
`Events/` dizini taranarak yüklenir (`main.py:521-528`). Dosya eklemek/silmek
otomatik yansır; `_` prefix'li dosyalar atlanır; sabit extension listesi yoktur.
`on_ready` listener'ları (`invites.py`, `voice.py`) merkezi `main.py:535`
handler'ı ile birlikte çalışır, ikisi de kendi guard'larını taşır.

---

## 6. Sık yapılan değişiklikler — adım adım rehber

### 6.1 Yeni bir Events listener eklemek

1. `Events/` altına `_` ile **başlamayan** `.py` dosyası aç (örn. `yeni_olay.py`).
   `_` ile başlarsa `load_cogs` atlar (`main.py:523`).
2. `commands.Cog` sınıfı + her listener için `@commands.Cog.listener()` +
   sonunda `async def setup(bot): await bot.add_cog(...)` kalıbını kopyala
   (§5 deseni). Dönüş `None` varsayılır; hata fırlatma, sessizce düşürme.
3. Log kanalı/şalter gerekiyorsa `log_settings` / `db_log_settings` satırını
   `fetchone("SELECT ... WHERE guild_id=?", str(guild.id))` ile oku; ID'leri
   `str()` ile bind et (VARCHAR2 uyumu, §3.6).
4. DB logu için `bot.db.log_db_event(guild_id, event_type, setting_key, user_id,
   details, channel_id=...)` çağır — **argüman sayısına dikkat** (imza
   `core/database.py:423-430`; `Events/invites.py:44,51`'deki 7-argüman hatası
   bu yüzden `TypeError` verir). `details` dict ise JSON'a çevrilir.
5. Discord embed'i için kanal çözümünde `fetch_channel` hatalarını `log.warning`
   ile yakala; gönderimde en az `discord.Forbidden` yakala.
6. Yeniden başlat — liste taramasıyla otomatik yüklenir, kayıt adımı yok.

### 6.2 Yeni bir komutun yetki varsayılanını değiştirmek

1. Komut gövdesinde `@kumiho_check("public"|"owner")` (prefix) veya
   `@kumiho_app_check(...)` (slash) kullan (`core/checks.py:100-122`).
   İkisini de aynı komuta koyarsan öznitelik (`__kumiho_default_access__`)
   üst üste yazılır — son dekoratör kazanır.
2. Prefix adı `qualified_name`, slash adı yaprak ad kullanır (§2.1 farkı).
   DB'deki `command_permissions.command_name` anahtarını buna göre yaz.
3. Sunucu bazında kısıtlamak için `command_permissions` satırı ekle:
   `is_enabled=0` → kapalı; `allowed_roles` JSON listesi → rol zorlaması
   (admin bile rol yoksa reddedilir, `core/checks.py:77-78`).
4. Owner bypass'ı yalnızca env `OWNER_ID` listesinden gelir
   (`core/checks.py:18,44`) — değiştirmek restart gerektirir; env'i bu belgeye yazma.

### 6.3 Yeni bir log olayı eklemek (DB + Discord)

1. `db_log_settings`'e `<olay>_on` şalter kolonu ve `log_settings`'e kanal kolonu
   gerektiğine karar ver. `log_db_event`, şalteri `setting_key` ile DB katmanında
   denetler (`core/database.py:438` civarı) ve *fail-open*'dır: ayar okunamazsa
   log yine yazılır. Şalteri cog içinde de denetlemek istersen `server.py`
   kanal create/delete yolundaki çift-şalter desenini izle (`Events/server.py:50-72`).
2. `log_db_event` çağrısında `details`'e `channel_name` snapshot'ı otomatik
   gömülür (`core/database.py:453` civarı); elle tekrar ekleme.
3. Kanal isim geçmişini korumak için `channel_cache` satırlarını **silme**:
   soft-delete (`deleted_at`) desenini kullan (`main.py:643-659`,
   `core/database.py:565-572`). Hard-delete, tarihsel log isimlerini bozar.
4. Moderasyon eylemi ise `log_admin_event` kullan (şalter yok, her zaman yazar;
   hata yükselir — çağıranda yakalanmalı, `core/database.py:402-421`).

### 6.4 Yeni bir embed göndermek

1. `from core.embed import EmbedBuilder` (`core/embed.py:25`).
2. Zincirle: `EmbedBuilder(title=..., color=discord.Color.red()).add_field(...).build()`
   — fluent metotlar `self` döndürür (`core/embed.py:44-85`), `build()` aynı
   nesneyi verir (`:91-93`): build sonrası zincirleme yapma.
3. Uzunluk sınırlarını kendin denetle; `EmbedBuilder` doğrulama yapmaz (§3.3).
4. Hata embed'leri için renk deseni: kırmızı (`main.py:686-718`).

### 6.5 Yeni bir tablo/kolon eklemek

1. SQL'i SQLite lehçesinde yaz (`?` bind, `LIMIT n`, `INSERT OR REPLACE` vb.);
   çeviri katmanı Oracle'a çevirir (`core/database.py:259-355`). Desteklenmeyen
   kalıpları (§3.6 riskler) kullanma.
2. `INSERT OR REPLACE` kullanacaksan sütun listesini açık yaz ve tabloyu
   `TABLE_PRIMARY_KEYS`'e (`core/database.py:52-74`) ekle — MERGE dönüşümü PK ister.
3. Kolon eklemede idempotent DDL desenini izle: açılışta `ALTER TABLE ... ADD`
   dene, `00955/already exists` ise geç (`core/database.py:230-240`).
4. Timestamps için SQL'de `SYSTIMESTAMP` kullan (DB tarafı saat).
5. ID kolonlarına her zaman `str()` bind et.

### 6.6 Yeni bir cog eklemek (Commands tarafı, bilgi amaçlı)

`Commands/` altına `_` ile başlamayan dosya koy → otomatik yüklenir
(`main.py:495-505`). `Commands/moderation.py` adı `_SKIP` listesinde (`main.py:494`)
— bu isimde dosya yüklenmez. Administration altına koyarsan ayrıca alt paket
döngüsü yükler (`main.py:508-519`).

---

## 7. Bilinen riskler (doğrulanmış)

| # | Risk | Konum | Etki |
|---|---|---|---|
| 1 | Davet log çağrılarında argüman uyumsuzluğu (7 argüman vs 6 parametrelik imza) + silme olayının "oluşturuldu" loglanması | `Events/invites.py:44,51`; imza `core/database.py:423-430` | `on_invite_create`/`on_invite_delete` çağrı anında `TypeError`; davet logları DB'ye hiç gitmez |
| 2 | Mükerrer moderasyon kaydı: `members.py` (kick/ban/unban/rol) ile `moderation_events.py` aynı manuel işlemi iki kez loglar | `Events/members.py:260,278`; `Events/moderation_events.py:25` | Çift `admin_events` kaydı |
| 3 | Audit yarış durumu: yetkili son 5 audit kaydı + ilk eşleşme ile tahmin edilir | `Events/members.py`, `messages.py`, `server.py:39`, `moderation_events.py` | Eşzamanlı işlemlerde yanlış/eksik atıf |
| 4 | `server.py`'de `settings=None` ise `settings.get(...)` `AttributeError` | `Events/server.py:20,55,84,154` | Log satırı olmayan guild'de listener düşer |
| 5 | Şalter katman tutarsızlığı: bazı yollar DB logunu koşulsuz atıp şalteri DB katmanına bırakır, bazıları cog içinde denetler | `Events/server.py`, `moderation_events.py` vs `invites.py` | Şalter kapalıyken bile DB kaydı oluşabilir (fail-open, `core/database.py:423-472`) |
| 6 | Sessiz yutulan hatalar: embed gönderimlerinde yaygın `except discord.Forbidden: pass`; `HTTPException` çoğu yerde yakalanmaz | Tüm `Events/` | Listener sessizce düşer; hata yalnızca logda |
| 7 | Voice oturum anahtarı yalnızca `member_id` → çoklu sunucu çakışması; kamera şalteri hiç seçilmez | `Events/voice.py:14,34,58,83,105,190` | Yanlış süre hesabı; kamera embed'i hiç gitmez |
| 8 | Registry yeniden inşası atomik değil: tablo boşaltılır, satır satır doldurulur | `main.py:595-622` | Ortada çökerse Web API registry boş/eksik |
| 9 | Help dropdown filtrelenmiş listeyi değil özgün listeyi kullanır | `main.py:313` | Gizli komutlar dropdown'a sızabilir |
| 10 | `cog.description=None` ise help'te `"**None**"` görünür | `main.py:357` | Kozmetik hata; fallback çalışmaz |
| 11 | SQL çeviri katmanı desteklenmeyen kalıbı sessizce geçirir | `core/database.py:259-355` | Oracle hatası çalışma anında patlar |
| 12 | Enjeksiyon yüzeyleri: `fetch_admin_events` `limit` (f-string), `log_db_event` `setting_key` (dinamik sütun) | `core/database.py:633,642,438` | Çağıran girdisi kirliyse SQL enjeksiyonu |
| 13 | Senkron metotlarda atomiklik yok (DELETE+INSERT ayrı commit) | `core/database.py:544-563,583-595` | Yarım senkron tabloları tutarsız bırakır |
| 14 | `main.on_message` her mesajda DB round-trip'i; `bot.db` guard'ı anlamsız (stub) | `main.py:774`; `core/database.py:173-179` | Performans; koruma hissi yanıltıcı |
| 15 | Token yoksa modül import edilemez; `sys/threading.excepthook` import anında atanır | `main.py:37-39,811-812` | Test/import yan etkileri |
| 16 | `load_cogs`'ta `os.listdir` try dışı; yükleme sırası tanımsız | `main.py:495,510,522` | Klasör yoksa açılış çöker; cog sırası OS'e bağlı |
| 17 | `setup_logging`'de `level` parametresi unused; yol CWD-göreli | `core/logger.py:20,56,63,69` | Yanlış beklenti; farklı CWD'de log yeri değişir |
| 18 | Mesaj içeriği DB'ye tam yazılır (silme/düzenleme logları) | `Events/messages.py:30,114` | Gizlilik değerlendirmesi gerekir |
| 19 | Oturum/rol geri yükleme kısmen başarısız olsa bile kayıt silinir | `Events/members.py:102-131` | Kalıcı rol kaybı |
| 20 | `parse_duration` sessiz yanlış ayrıştırma (birimsiz dakikadır, ondalık parçalanır) | `core/utils.py:71-97` | Giveaway süre hataları |

---

## 8. Walkthrough — bir mesajın yolculuğu

1. Kullanıcı `f.yardim` (veya herhangi bir prefix komutu) yazar.
2. `on_message` (`main.py:769`): bot değilse `bot_bans` kontrolü (`main.py:774`);
   banlıysa sessizce dönülür, komut işlenmez. DB hatası olursa fail-open:
   komut yine işlenir (`main.py:782-783`).
3. `bot.process_commands` (`main.py:785`) cog komutunu bulur; komut
   `@kumiho_check` ile işaretliyse predikat (`core/checks.py:106-108`) çalışır:
   DM/sahip/admin bypass'ları, sonra `command_permissions` DB kontrolü
   (`core/checks.py:55-84`). Reddedilirse `CommandDisabled`/`CommandNotAllowed`
   fırlatılır.
4. Komut gövdesi çalışır; hata fırlatırsa `_handle_command_error`
   (`main.py:671-733`) sıralı zincirle kullanıcıya embed/metin döner ya da
   yalnızca loglar (özellikle genel `CheckFailure` ve eşleşmeyen hatalar
   kullanıcıya yanıtsızdır, `main.py:729-733`).
5. Bu sırada gateway, `Events/` listener'larını ayrıca tetikler: mesaj
   silinirse `messages.py` audit cache'inden sileni tahmin edip DB'ye
   `log_db_event` yazar ve log kanalına embed atar; rol değişirse `members.py`
   hem `admin_events` hem `db_event_logs` hem anlık rol tablosunu günceller.
6. Tüm süreç logları kök logger üzerinden dosyaya (`Data/discord.log`, DEBUG)
   ve konsola (INFO) yazılır (`core/logger.py:48-71`); anti-crash hook'ları
   (`main.py:791-812`) yakalanmayan hataları `log.critical` ile işaretler.
