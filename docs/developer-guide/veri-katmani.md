# Veri Katmanı — Geliştirici Kılavuzu

**Tarih + Saat:** 2026-12-11 12:12 (Asia/Istanbul)
**Kapsam:** `core/database.py`, Oracle Autonomous Database bağlantı havuzu, `channel_cache` / `user_cache` / `roles` / `user_current_roles` önbellekleri, soft-delete (`deleted_at`), log isim snapshot'ı, repo'da sorgulanan tüm tablolar ve gözlenen kolonları.
**Yöntem:** Bu belge yalnızca kod okunarak yazılmıştır; her iddia `dosya:satır` referansıyla doğrulanmıştır. Kod değiştirilmemiştir (yalnızca bu `.md` eklenmiştir). Kolon listeleri `CREATE TABLE` tanımlarından **değil**, `INSERT` / `UPDATE` / `MERGE` ifadelerinden çıkarılmıştır — çünkü repo'da şema kuran bir `CREATE TABLE` / migration altyapısı yoktur (bkz. §3 ve §9). `SELECT *` ile okunan tabloların DB'deki tam kolon kümesi bu repodan bilinemez.

---

## 1. Mimari özet

Tek gerçek veritabanı **Oracle Autonomous Database**'dir; sürücü `oracledb` (thin mode) (`core/database.py:5`, `requirements.txt:8`). SQLite aktif olarak kullanılmaz: hiçbir `.py` dosyasında `import sqlite3` / `aiosqlite` yoktur (tek eşleşme bir docstring'dir, `core/database.py:366`). Buna rağmen tüm sorgu katmanı **SQLite lehçesinde yazılır** (`?` bind parametresi, `LIMIT n`, `INSERT OR REPLACE`, `ON CONFLICT ... DO UPDATE`) ve `Database._translate_query` (`core/database.py:259-355`) bunları çalışma anında Oracle sözdizimine çevirir (§5).

İki süreç aynı Oracle havuzunu paylaşır ama farklı nesneler üzerinden:

1. **Discord botu** — `bot.db = Database()` (`main.py:823`), `await bot.db.init()` (`main.py:824`). Komutlar (`Commands/`) ve olay dinleyicileri (`Events/`) `bot.db.execute/fetchone/fetchall/executemany` ve özgül önbellek/log metotlarını çağırır.
2. **Web API** — `shared_db = Database()` (`web/api/main.py:391-392`). API, `Database.execute/fetchone/...` metotlarını **doğrudan kullanmaz**; havuzu (`shared_db.pool.acquire()`, `web/api/main.py:549`) ve çeviriciyi (`shared_db._translate_query(...)`, `web/api/main.py:414`) ödünç alıp kendi `AsyncOracleCursor` / `AsyncOracleConnection` sarmalayıcılarıyla çalışır (§4.2).

Şema evrimi migration çerçevesi değildir: üç dağınık, idempotent DDL noktası vardır (`channel_cache.deleted_at` ALTER'ı bot ve API açılışında, `bot_commands_registry` CREATE/ALTER'ı `on_ready` akışında, `ticket_settings.support_user_ids` ALTER denemesi API'de) (§3.2).

Temel tasarım kararları:

- **Hatalar yutulur ya da fırlar — tutarsız biçimde.** Jenerik `execute/fetchone/fetchall/executemany` hata fırlatır (try/except yok, `core/database.py:357-396`); özgül önbellek/rol metotları hatayı loglayıp yutar (`core/database.py:508-622`); `log_db_event` insert hatasını yutar ama ayar kontrolü hatasını da loglar (`core/database.py:445-446,471-472`). Yeni kod yazarken bu ayrımı bilerek seçin (§9).
- **Soft-delete yalnızca `channel_cache`'tedir.** Satır silinmez, `deleted_at` işaretlenir; böylece geçmiş log satırları kanal adını JOIN ile çözmeye devam eder (`core/database.py:544-546` yorumu, `main.py:644-659`).
- **Log snapshot'ı çift katmanlıdır:** log yazılırken kanal adı `details` JSON'ına gömülür (`core/database.py:449-456`); okurken web API önce canlı JOIN'e, bulamazsa snapshot'a bakar (`web/api/main.py:1110-1117`).

---

## 2. Veri akış şeması (metin)

```
ACILIS
  bot:  main.py:823-824  Database() -> init(ensure_schema=True)
                            -> create_pool_async(min=2,max=20,increment=2, ...)   core/database.py:205-215
                            -> _ensure_channel_cache_columns()  (deleted_at ALTER, idempotent)  :218-219,230-240
  api:  web/api/main.py:48 (lifespan) shared_db.init()  -> ayni ALTER ikinci kez denenir  :52-56
  kapanis: bot main.py:832 / api web/api/main.py:69  -> Database.close()  core/database.py:242-257

BOT YAZMA YOLU (komutlar + olaylar)
  Commands/*, Events/*, main.py
    -> bot.db.execute/fetchone/fetchall/executemany(query, *args)     core/database.py:357-396
         -> _translate_query(query)                                  :259-355  (?->:n, LIMIT->FETCH FIRST, MERGE/PLSQL)
         -> pool.acquire() -> cursor.execute -> conn.commit()        (execute/executemany'de commit var)
    -> bot.db.update_*_cache(...) / log_*_event(...)                  :402-622  (ozgul SQL, cogunlukla hata yutulur)

ONBELLEK SENKRONU
  on_ready -> bg_sync_cache()  main.py:554-569
      her guild: update_role_cache (roller) -> bulk_sync_channel_cache (kanallar)
                 -> update_user_cache (uyeler: ad+avatar)
  olay aninda: kanal olustur/sil/yeniden-adlandir  main.py:640,655,666 ; Events/server.py:78,151
               uye katil/ayril/rol degis           Events/members.py:202,245 ; Events/voice.py:37-38,73,86,132-133
               rol senkron komutu                   Commands/role_sync.py:50,54,65

SOFT-DELETE YASAM DONGUSU
  kanal silinir -> mark_channel_deleted() veya main.py:655 dogrudan UPDATE
                   SET deleted_at=SYSTIMESTAMP ... AND deleted_at IS NULL   (idempotent)
  toplu sync   -> bulk_sync_channel_cache: listede olmayan kanallara ayni UPDATE  core/database.py:550-561
  kanal geri gelir (ayni ID) -> update_channel_cache MERGE'i deleted_at=NULL yapar  :533  (diriltme/resurrection)
  satir hic hard-delete edilmez

LOG AKISI (db_event_logs)
  olay -> log_db_event(guild, event, setting_key, user, details, channel_id=None)  :423-472
            1) db_log_settings sateri yoksa INSERT OR IGNORE ile olustur; varsa setting_key!=1 ise ERKEN DON
            2) channel_id + dict details + channel_name yoksa: channel_cache'ten adi cek, details'e gom (snapshot)  :450-454
            3) details dict ise json.dumps, degilse str()  :457
            4) INSERT INTO db_event_logs ... SYSTIMESTAMP  (hata loglanir, yutulur)  :460-472
  toplu yol: log_db_events_bulk(events)  :474-506  (ayni snapshot, executemany ile tek INSERT)
  okuma: web/api/main.py:1077-1117  LEFT JOIN channel_cache/user_cache/roles
            JOIN bos ise details["channel_name"] snapshot'i; ikisi de yoksa channel_deleted=1

WEB API OKUMA YOLU
  endpoint -> get_db_connection()  web/api/main.py:543-553
                havuz kapaliysa shared_db.init(ensure_schema=False) (DDL yok), sonra pool.acquire()
                hata -> AsyncOracleConnection(None, None) doner (cagiran None kontrolu yapmali)
            -> AsyncOracleCursor.execute: shared_db._translate_query + cursor.execute  :408-420
            -> fetchone/fetchall -> DBRow(cols, row)  :422-444 (hata -> None/[] + print)
```

---

## 3. Bağlantı havuzu, yapılandırma ve şema evrimi

### 3.1 Havuz (`core/database.py:167-257`)

| Öğe | Satır | Davranış |
|---|---|---|
| `Database.__init__` | 167-171 | `self.pool=None`, `self._pool_open=False`. `pool.opened` oracledb'de "açık bağlantı sayısı" olduğu için durum elle tutulur (169-170 yorumu). |
| `user_db` / `admin_db` (property) | 173-179 | İkisi de `self` döner (eski SQLite API'sine uyumluluk için legacy alias). ⚠️ `user_db.executescript(...)` / `.commit()` çağıran yerler vardır ama bu metotlar sınıfta **yoktur** (§9.1). |
| `init(ensure_schema=True)` | 181-224 | İdempotent: `_pool_open and pool is not None` ise erken dönüş (188-189). `.env` iki kez yüklenir (44-46 modül yüklenirken, 196-197 burada). `DB_USER`, `DB_PASSWORD`, `DB_DSN` env'den okunur (199-201). `oracledb.create_pool_async(min=2, max=20, increment=2, config_dir=WALLET_DIR, wallet_location=WALLET_DIR, wallet_password=DB_PASSWORD)` (205-215). Başarıda `_pool_open=True`; `ensure_schema` ise `_ensure_channel_cache_columns()` await edilir (218-219). Hata: havuz sıfırlanır, loglanır, **raise** edilir (220-224). Çağıranlar: `main.py:823-824`, `web/api/main.py:48` (lifespan), `:548` (tembel, `ensure_schema=False`), `tests/dbtools.py:37` (`ensure_schema=False`). |
| `is_pool_open()` | 226-228 | `pool is not None and _pool_open`. Tek çağıran: `web/api/main.py:547`. |
| `_ensure_channel_cache_columns()` | 230-240 | Tek "migration". `ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)` (233). Hatada mesajda `00955` (ORA-00955) veya `already exists` varsa sessiz; diğer hatalar loglanır ama **raise edilmez**. |
| `close()` | 242-257 | Önce `self.pool=None`, `_pool_open=False` (kapalı havuzun tekrar "açık" sanılıp DPY-1002 vermesini önler), sonra eski havuza `await pool.close()`; hata yalnızca warning. Çağıranlar: `main.py:832`, `web/api/main.py:69`, `tests/dbtools.py:58`. |

Yapılandırma notları:

- `WALLET_DIR`, `KUMIHO_WALLET_DIR` env'i yoksa `core/wallet/` (`core/database.py:50`). Web API kendi `WALLET_DIR`'ını `core/wallet` olarak sabitler ve bu env'i yok sayar (`web/api/main.py:383`) — ama bağlantı zaten `core/database.py` üzerinden kurulduğu için ölü bir sabittir.
- Havuz boyutları (2/20/2) koda gömülüdür; env ile ayarlanamaz.
- `DATABASE_URL` repo genelinde kullanılmaz (0 eşleşme). `.example-env` içinde DB değişkenlerinin hiçbiri yoktur; `README.md`'deki `WALLET_LOCATION`/`WALLET_PASSWORD` adları kodda hiç okunmaz. ⚠️ Ayrıca `docs/Project_Report.md:21-23` içinde literal DB kimlik bilgileri bulunduğu tespit edilmiştir — bu belgeye değer yazılmamıştır; rotasyon ve temizlik gerekir (§9.9).

### 3.2 Şema: CREATE TABLE yoktur

`core/database.py`'de **sıfır** `CREATE TABLE` vardır. Repo genelinde bulunan DDL'ler:

| DDL | Yer | Oracle'da durumu |
|---|---|---|
| `CREATE TABLE IF NOT EXISTS bot_commands_registry (command_name VARCHAR2(255) PK, category, description VARCHAR2(4000), default_access)` | `main.py:596-601` | `IF NOT EXISTS` Oracle sözdizimi değildir; `_translate_query` bunu çevirmez → hata verir, `main.py:621-622`'de loglanır/yutulur. |
| `ALTER TABLE bot_commands_registry ADD default_access VARCHAR2(50) DEFAULT 'public'` | `main.py:605` | Kolon CREATE'te zaten var; ayrı ALTER gereksiz, hata yutuluyor. |
| `CREATE TABLE IF NOT EXISTS bot_bans / eco_bans (user_id TEXT PRIMARY KEY)` | `Commands/owner.py:208-213` | `TEXT` tipi + `IF NOT EXISTS` SQLite sözdizimi; üstelik `executescript` metodu olmadığı için çağrı `AttributeError` ile patlar (§9.1). |
| `ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)` | `core/database.py:233`, `web/api/main.py:56` | **Çalışan tek kalıcı DDL.** İki açılışta da denenir, ORA-00955 yutulur. |
| `ALTER TABLE ticket_settings ADD COLUMN support_user_ids TEXT DEFAULT '[]'` | `web/api/main.py:1556` | `ADD COLUMN` + `TEXT` SQLite sözdizimi; Oracle'da hata verir ve sessizce yutulur. |

Sonuç: tabloların geri kalanı Oracle'da **elle/haricen kurulmuş** varsayılır; sürüm tablosu, sıralı migration script'i veya `.sql` dosyası yoktur. Yeni kolon ekleme kalıbı için §8.2'ye bakın.

---

## 4. Dosya dosya açıklama

### 4.1 `core/database.py` (646 satır)

**Modül düzeyi (1-74)**

| Öğe | Satır | Açıklama |
|---|---|---|
| importlar | 1-5, 42 | `logging, os, re, itertools, oracledb`. `from dotenv import load_dotenv` sınıf tanımından **sonra** gelir (42) — tuhaf ama çalışır; import anında iki kez `load_dotenv` yan etkisi yapar (44-46). |
| `log` | 48 | `logging.getLogger(__name__)`. |
| `WALLET_DIR` | 50 | Bkz. §3.1. |
| `TABLE_PRIMARY_KEYS` | 52-74 | 21 tablo → PK sütun listesi (tam liste §6.1). **Şema tanımı değildir**; yalnızca `_translate_query`'nin `INSERT OR REPLACE → MERGE` üretiminde kullanılır (`core/database.py:294`). |

**`DBRow(dict)` (7-36)** — oracledb satırlarını `aiosqlite.Row` benzeri dict'e çevirir.

- `__init__(cols, vals)` (8-11): sütun adlarını lowercase yapıp `zip`'ler; ham `vals` ayrıca `self.vals`'ta saklanır.
- `__getitem__(key)` (13-20): `int` → `vals[key]`; `str` → lowercase lookup; yoksa orijinal key ile `KeyError`.
- `get(key, default=None)` (22-31): aynı esneklik; yoksa `default`.
- `__contains__` (33-36): `str` key için lowercase kontrolü.
- `__iter__` bilinçli override edilmez (38-40 yorumu): iterasyon dict anahtarları üzerindedir; değerlere `row.values()` / indeks / anahtar ile ulaşılır.
- Çağıranlar: `core/database.py:374,386` (rowfactory), `web/api/main.py:429,441`, test `tests/test_backend_oracle.py:15,37,57,82`.

**SQL segment yardımcıları (76-159)** — literal içindeki metni dönüşümden korur.

- `_split_sql_segments(query: str) -> list[(metin, korumali_mi)]` (76-121): tek/çift tırnaklı literal ve identifier'ları (`''`/`""` kaçışıyla), `--` ve `/* */` yorumlarını korumalı işaretler. **Desteklenmez:** Oracle q-escape `q'[...]'` (85; repo'da kullanımı yok).
- `_apply_outside_literals(query, func)` (124-129): `func`'ı yalnız korumasız segmentlere uygular.
- `_code_only(query)` (132-136): yalnız kod segmentlerinin birleşimi; MERGE dal tetikleyicilerinde kullanılır.
- `_split_top_level_commas(text)` (139-159): parantez/literal dışı virgüllerden böler (MERGE sütun/değer listelerini ayırmak için).
- Yan etki: yok (saf Python). Dış çağıran yok; yalnız bu dosya içinde.

**`Database._translate_query(query: str) -> str` (259-355)** — bkz. §5.

**Jenerik CRUD (357-396)** — hepsi önce `_translate_query` uygular:

| Metot | Satır | Parametre / Dönüş | Yan etki |
|---|---|---|---|
| `execute(query, *args)` | 357-363 | `query: str, *args` → `None` | `pool.acquire()` → `cursor.execute` → **`conn.commit()`**. try/except yok; hata çağırana fırlar. |
| `fetchone(query, *args)` | 365-376 | → `DBRow \| None` | Commit **yok**. `conn.autocommit=False` atanır (369) — havuz bağlantısında kalıcı yan etki riski (§9.4). `rowfactory` execute **sonrasında** atanır (374). |
| `fetchall(query, *args)` | 378-388 | → `list[DBRow]` | Commit yok; `autocommit` ayarı **yok** (fetchone ile tutarsız, §9.4). rowfactory yine execute sonrası (386). |
| `executemany(query, data: list)` | 390-396 | `data` = parametre demetleri → `None` | `cursor.executemany` → **commit**. |

**Özgül metotlar (402-646):**

| Metot | Satır | Ne yapar / SQL | Kim çağırır |
|---|---|---|---|
| `log_admin_event(guild_id, admin_id, action_type, target_id, reason="Belirtilmedi")` | 402-421 | Önce `log.info`, sonra `INSERT INTO admin_events (...) VALUES (..., SYSTIMESTAMP)`; id'ler `str()`'e çevrilir. try/except **yok** → hata fırlar. | `Events/members.py:53,192,235,267,285`; `Events/moderation_events.py:66`; `Commands/administration/moderation.py:76` |
| `log_db_event(guild_id, event_type, setting_key, user_id, details, channel_id=None)` | 423-472 | (a) `setting_key` varsa `db_log_settings`'ten satır çeker; satır var ve `row[setting_key] != 1` ise **erken return (insert yok)** (438-439); satır yoksa `INSERT OR IGNORE` dener, hatası yutulur (442-444). (b) Snapshot: `channel_id` + dict `details` + `channel_name` yoksa `channel_cache`'ten adı çekip JSON'a gömer (450-454). (c) dict ise `json.dumps(ensure_ascii=False)`, değilse `str()` (457). (d) `INSERT INTO db_event_logs ... SYSTIMESTAMP`; hata loglanır/yutulur (471-472). | 34 çağrı: `Events/messages.py:69,136`, `Events/server.py:62-234` (çoklu), `Events/voice.py:94-188`, `Commands/tickets.py:150,263,376`, `Commands/private_voice.py:368,529,576`, `Events/applications.py:43,67`, `Events/invites.py:44,51,90,104`, `Events/members.py:176,219` vb. |
| `log_db_events_bulk(events: list)` | 474-506 | Her elemanı 5'li tuple açar `(guild_id, event_type, user_id, details, channel_id)` (478); tekli yoldaki snapshot'ın aynısı (482-484); `executemany` ile toplu INSERT (498-504); hata loglanır/yutulur. Boş listede `executemany` boş data ile çağrılır (oracledb davranışı belirsiz). | `Events/voice.py:53-54` (`hasattr` kontrolüyle) |
| `update_user_cache(user_id: str, username: str, avatar_url: str\|None)` | 508-524 | Hazır Oracle `MERGE INTO user_cache` (`:1..:3` bind, çeviriciye girmez); matched'de `username/avatar_url/updated_at` güncellenir; commit (522). Tüm hata yutulur/loglanır. | `main.py:563` (açılış toplu sync); `Commands/role_sync.py:50`; `Events/voice.py:37,73` |
| `update_channel_cache(guild_id: str, channel_id: str, channel_name: str)` | 526-542 | Hazır `MERGE INTO channel_cache`; matched'de `guild_id/channel_name/updated_at` + **`deleted_at=NULL`** (533 — diriltme); commit; hata yutulur. | `main.py:640` (oluşturma), `:666` (yeniden adlandırma); `Events/voice.py:38,86,132-133`; iç çağrı `core/database.py:548` |
| `bulk_sync_channel_cache(guild_id: str, channels: list[tuple[str,str]])` | 544-563 | Önce her kanal için `update_channel_cache` (548); sonra **soft-delete**: listede olmayan kanallara `deleted_at=SYSTIMESTAMP` (554); boş listede guild'in **tüm** kanalları işaretlenir (559). Hata loglanır/yutulur. ⚠️ Her kanal ayrı acquire+commit → N+1 yazım (§9.6). | `main.py:560` (açılış arka plan sync), `:633` (`on_guild_join`) |
| `mark_channel_deleted(channel_id: str)` | 565-572 | `UPDATE channel_cache SET deleted_at=SYSTIMESTAMP WHERE channel_id=? AND deleted_at IS NULL`; idempotent; hata yutulur. | `Events/server.py:78` (ayrıca `main.py:655` aynı UPDATE'i doğrudan yapar) |
| `update_role_cache(guild_id, role_id, role_name)` | 574-581 | `INSERT OR IGNORE INTO roles` (çevirici → PL/SQL blok); hata yutulur. ⚠️ **Rol adı hiç güncellenmez** (`INSERT OR IGNORE` semantiği): rol yeniden adlandırılırsa eski isim kalır (§9.5). | `main.py:557`; `Commands/role_sync.py:54`; `Events/server.py:151` |
| `sync_user_roles_bulk(guild_id: str, data: list)` | 583-595 | `DELETE FROM user_current_roles WHERE guild_id=?` (589) + `executemany INSERT` (590-593). `data` formatı docstring'de: `(guild_id, user_id, role_id, role_name)`. ⚠️ İki ayrı commit → **atomik değil**; arada hata olursa roller silinmiş kalır. Hata yutulur. | `Commands/role_sync.py:64-65` |
| `add_user_role(guild_id, user_id, role_id, role_name)` | 597-604 | `INSERT OR IGNORE INTO user_current_roles`; hata yutulur. | `Events/members.py:202` |
| `remove_user_role(guild_id, user_id, role_id)` | 606-613 | `DELETE FROM user_current_roles WHERE guild_id=? AND user_id=? AND role_id=?`; hata yutulur. | `Events/members.py:245` |
| `clear_user_roles(guild_id, user_id)` | 615-622 | `DELETE ... WHERE guild_id=? AND user_id=?`; hata yutulur. ⚠️ **Dış çağıranı yok** — ölü kod adayı. | — |
| `fetch_admin_events(guild_id: int, target_id: int\|None=None, limit: int=10) -> list[dict]` | 624-646 | `fetchall` ile `admin_events` okur; `ORDER BY timestamp DESC FETCH FIRST {limit} ROWS ONLY`. ⚠️ `limit` f-string ile SQL'e gömülür, bind değildir (633, 642). `target_id` truthy kontrolü: `0` geçilirse filtre uygulanmaz (628). | `Commands/administration/moderation.py:767` |

Bu dosyanın doğrudan dokunduğu tablolar: `channel_cache, user_cache, roles, user_current_roles, admin_events, db_log_settings, db_event_logs`.

### 4.2 `web/api/main.py` — API tarafı sarmalayıcı (395-553)

`AsyncOracleCursor` / `AsyncOracleConnection` `core/database.py`'de **değil**, burada tanımlıdır. API katmanı `Database`'den yalnızca havuzu ve çeviriciyi ödünç alır.

| Öğe | Satır | Açıklama |
|---|---|---|
| `shared_db = Database()` | 391-392 | API'nin paylaştığı tek havuz nesnesi. |
| `AsyncOracleCursor.__init__(cursor)` | 396-398 | `_owner` başlangıçta `None`. |
| `description` / `rowcount` (property) | 400-406 | Cursor yoksa `None` / `0`. |
| `execute(query, params=())` | 408-420 | `params` list ise tuple'a çevirir; **`shared_db._translate_query` uygular (414)** — API de SQLite sözdizimiyle yazabilir. Cursor yoksa `RuntimeError`. Hata loglanır ve **raise** edilir. Dönüş: `self`. |
| `fetchone()` / `fetchall()` | 422-444 | `DBRow(cols, row)` üretir (429, 441). Hata durumunda `None` / `[]` döner, raise **etmez** (`print` ile bildirir). |
| `close()` | 446-458 | Cursor'ı `None`'lar, sahibinin `_open_cursors` listesinden kendini çıkarır. |
| `__aenter__` / `__aexit__` | 460-464 | `async with` desteği. |
| `AsyncOracleConnection` | 466-541 | `cursor()` (472-478, `_owner` atar + listeye kaydeder), `commit` (480-482), kısayol `execute/fetchone/fetchall` (484-514). |
| `get_db_connection()` | 543-553 | `is_pool_open()` değilse `shared_db.init(ensure_schema=False)` (547-548; istek yolunda DDL yok); `pool.acquire()` (549). Hata durumunda `AsyncOracleConnection(None, None)` döner — çağıranlar None kontrolü yapmak zorunda. |

API'nin cache tablolarına doğrudan SQL'i (yazma yolları bot tarafındadır; bunlar okumadır):

- `channel_cache`: lifespan ALTER (`:56`), guild sayımı (`:879`), log JOIN'i (`:1083`), `admin_events` hedef adı JOIN'i (`:1147`), aktif kanal listesi (`:1196,1202`).
- `user_cache`: kullanıcı sayımı (`:887`), log JOIN'leri (`:951,967,1082,1145,1146`). Doğrudan INSERT/UPDATE **yok**.
- `roles`: log JOIN'leri (`:1084,1148`); `search_roles` fallback'i (`:1948`, Discord API yoksa DB'den rol arama).
- `user_current_roles`: panel erişim kontrolü (`:323`); `/api/users/{guild}/{user}/roles` endpoint'i (`:1019-1023`).
- Log okuma + snapshot tüketimi: `:1077-1117` (detay §7 işli walkthrough'da).

### 4.3 `main.py` — bot yaşam döngüsü ve kanal olayları

- `bot.db = Database(); await bot.db.init()` (`main.py:823-824`), kapanışta `await bot.db.close()` (`main.py:830-832`, `finally` içinde).
- `bg_sync_cache()` (554-569): açılışta arka planda her guild için `update_role_cache` (tüm roller), `bulk_sync_channel_cache` (tüm kanallar), `update_user_cache` (tüm üyeler: isim+avatar) çalıştırır.
- `on_guild_join` (633): `bulk_sync_channel_cache` ile yeni sunucunun kanallarını hemen önbelleğe alır.
- `on_guild_channel_create` (640): `update_channel_cache`. `on_guild_channel_update` (666): isim değiştiyse `update_channel_cache`.
- `on_guild_channel_delete` (644-659): doğrudan `execute` ile soft-delete UPDATE'i (`:655`). `Events/server.py:78`'deki listener aynı işi `mark_channel_deleted` ile yapar; ikisi de `deleted_at IS NULL` şartlı, idempotent kopyalardır (650-651 yorumu).
- `bot_commands_registry` tablosu: CREATE denemesi (`:596-601`), `default_access` ALTER'ı (`:605`), her açılışta silinip yeniden doldurma (`:609-619`) — bkz. §3.2 uyarıları. `user_db` truthiness kontrolü ile registry sorgusu `:774-776`.

### 4.4 `Commands/` ve `Events/` — tüketiciler

Jenerik `execute/fetchone/fetchall` bot tarafında yoğun kullanılır; `executemany` yalnızca 3 yerde (`Commands/forms.py:714` form soruları, `:719` form rolleri; `Events/members.py:81` ayrılan üyenin rollerini `saved_roles`'a toplu kaydetme). Dosya bazında amaçlar:

| Dosya | DB kullanımı (temsilî) |
|---|---|
| `Commands/economy.py` | Bakiye/transfer/ban, `economy`/`economy_extras`/`eco_bans` CRUD (execute yaygın; örn. 139-1446 arası) |
| `Commands/leveling.py` | XP/seviye/ödül/ayar; `levels, level_rewards, level_settings, level_ignores, level_multipliers` |
| `Commands/forms.py`, `Events/offline_forms.py`, `Events/applications.py` | `custom_forms, form_questions, form_roles, form_admin_roles, pending_offline_forms` |
| `Commands/tickets.py` | `ticket_settings, active_tickets`; `log_db_event` çağrıları (150, 263, 376 — `channel_id` geçer, snapshot oluşur) |
| `Commands/private_voice.py` | `private_voice_hubs, private_voice_rooms, private_voice_settings`; snapshot'lı loglar (368, 529, 576) |
| `Commands/suggestions.py` | `suggestion_config, suggestions` |
| `Commands/administration/setup.py` | Sunucu kurulum sihirbazı; 42 `execute` çağrısı (58-1133) |
| `Commands/administration/settings.py`, `db_settings.py` | `log_settings` / `db_log_settings` toggle'ları; `db_settings.py:300` fetchall |
| `Commands/administration/permissions.py` | `command_permissions` CRUD |
| `Commands/administration/moderation.py` | `log_admin_event` (76), `fetch_admin_events` (767), `warns` |
| `Commands/role_sync.py` | `update_user_cache` (50), `update_role_cache` (54), `sync_user_roles_bulk` (65) |
| `Commands/owner.py` | Ban komutları; ⚠️ `_ensure_ban_tables` (207-215) olmayan `executescript/commit` çağırır (§9.1) |
| `Events/members.py` | Katılım/ayrılma/rol olayları: `log_admin_event` ×5, `add_user_role` (202), `remove_user_role` (245), `saved_roles` executemany (81) |
| `Events/moderation_events.py` | `log_admin_event` (66) |
| `Events/messages.py` | `log_db_event` (69, 136 — ikisi de `channel_id` geçer, snapshot oluşur) |
| `Events/voice.py` | `update_user_cache` (37, 73), `update_channel_cache` (38, 86, 132-133), snapshot'lı loglar (94-188), `log_db_events_bulk` (53-54) |
| `Events/server.py` | Kanal/rol olayları: `mark_channel_deleted` (78), `update_role_cache` (151), kanalsız `log_db_event` çağrıları (62-234 — snapshot **oluşmaz**, isim çözümü JOIN'e kalır) |
| `Events/invites.py` | `log_db_event` (44, 51, 90, 104 — kanalsız); ⚠️ 44'teki 7. pozisyonel argüman imzada `channel_id`'ye düşer, semantik belirsiz (§9.7) |
| `core/checks.py` | `fetchone` (56) — komut izin kontrolü; `core/` içindeki tek DB tüketicisi. `core/logger.py`, `core/embed.py`, `core/utils.py` DB'ye dokunmaz. |

### 4.5 Testler

- `tests/dbtools.py:28-52` — sahte DB **değil**, canlı Oracle: `shared_db.init(ensure_schema=False)` (`:37`), `SELECT 1 FROM DUAL` doğrulaması. `ensure_pool(require=True)` erişilemezse `SkipTest`, `False` ise sessizce devam. `close_pool()` `:55-60`. Kullananlar: `tests/test_backend_oracle.py:26,31`, `tests/test_api_endpoints.py:29,37`. Politika: `STATE.md:15` — testler canlı Oracle'a karşı salt-okunur; bağlantı yoksa Oracle testleri skip.
- `tests/test_backend_oracle.py` — `_translate_query` ve `DBRow` sözleşme testleri (92-250 arası çeviri tablosu).
- `tests/test_channel_soft_delete.py:18-19,49-60,64-74` — hard-delete yokluğu + diriltme (resurrection).
- `tests/test_deleted_channel_name.py:25,37-40` — snapshot yazımı + bulk yolu.
- `tests/test_api_db_wrapper.py:25,48,64,82` — `FakeCursor/FakeConn/FakePool` ve sahte `get_db_connection`.
- `tests/test_rank_panel.py:94` `FakeDB`; `tests/test_webapi_error_leak.py:262-269` sahte bağlantı patch'i; `tests/test_voice_owner_fail_closed.py:43` `AsyncMock`; `tests/test_cors_origins.py:25-27` `oracledb` yoksa sahte modül enjeksiyonu.

---

## 5. `_translate_query` sözleşmesi (`core/database.py:259-355`)

Sorgular SQLite lehçesinde yazılır; çevirici yalnızca **kod segmentlerine** dokunur (literal/identifier/yorum korunur, §4.1 segment yardımcıları). Sıra:

1. **LIMIT → FETCH FIRST** (275-282): `LIMIT <sayı>` → `FETCH FIRST <sayı> ROWS ONLY`; `LIMIT ?` → `FETCH FIRST ? ROWS ONLY`.
2. **`elif` zinciri** (287, 312, 316) — üç daldan yalnız birine girilir:
   - `INSERT OR REPLACE INTO t (cols) VALUES (vals)` → `MERGE INTO` (288-309). PK, `TABLE_PRIMARY_KEYS`'te yoksa **ilk sütun** varsayılır (294). WHEN MATCHED'de PK dışı sütunlar güncellenir; güncellenecek sütun yoksa matched_clause boş kalır.
   - `INSERT OR IGNORE INTO ...` → `BEGIN INSERT ...; EXCEPTION WHEN DUP_VAL_ON_INDEX THEN NULL; END;` (313).
   - `INSERT ... ON CONFLICT(cols) DO UPDATE SET ...` → `MERGE INTO` (317-339); `excluded.` → `s.` dönüşümü literal korumalıdır (331).
3. **`level` → `"LEVEL"`** (344-347): Oracle'da `LEVEL` reserved word olduğu için. `\blevel\b` sınırı sayesinde `levels`, `level_rewards`, `permission_level` etkilenmez.
4. **`?` → `:1, :2, ...`** (350-354): sayaçla; literal içindeki `?` sayaç tüketmez.

Sınırlamalar (koddan): dal tetikleyicileri `_code_only` ile bakılır ama regex'ler tüm `query` üzerinde çalışır (288, 313, 317); `ON CONFLICT` dalında `updates`, sorgunun geri kalanının tamamıdır (323) — ardıl `;` veya ikinci ifade kapsama riski. Çağıranlar: `execute/fetchone/fetchall/executemany` (359, 367, 380, 392) ve web tarafında tek tüketici `web/api/main.py:414`. Yeni sorgu yazarken bkz. §8.3.

---

## 6. Tablolar ve kolonlar

⚠️ **Uyarı:** Aşağıdaki kolon listeleri `CREATE TABLE`'dan değil, repo'daki `INSERT` / `UPDATE` / `MERGE` ifadelerinden çıkarılmıştır (şema tanımı repoda yoktur, §3.2). `SELECT *` ile okunan kolonlar ve DB'de olup kodda geçmeyen kolonlar bu listede görünmez. Tip bilgisi (VARCHAR2/number/timestamp) bu repodan bilinemez; PK bileşimi `TABLE_PRIMARY_KEYS`'ten (`core/database.py:52-74`), geri kalanı gözlemdir.

### 6.1 PK haritası (`TABLE_PRIMARY_KEYS`, `core/database.py:52-74`) — 21 tablo

| Tablo | PK sütunları |
|---|---|
| `private_voice_hubs` | guild_id |
| `custom_forms` | guild_id, form_id |
| `form_admin_roles` | guild_id |
| `ragepoints` | guild_id, user_id |
| `level_rewards` | guild_id, level |
| `suggestion_config` | guild_id |
| `private_voice_settings` | user_id |
| `command_permissions` | guild_id, command_name |
| `roles` | guild_id, role_id |
| `user_cache` | user_id |
| `channel_cache` | channel_id |
| `ticket_settings` | guild_id |
| `log_settings` | guild_id |
| `db_log_settings` | guild_id |
| `level_settings` | guild_id |
| `levels` | user_id, guild_id |
| `saved_roles` | user_id, guild_id, role_id |
| `temp_bans` | guild_id, user_id |
| `eco_bans` | user_id, guild_id |
| `level_ignores` | guild_id, channel_id |
| `user_current_roles` | guild_id, user_id, role_id |

Dikkat: `conflict` hedefi sütunları `TABLE_PRIMARY_KEYS`'ten **tahmin edilir**; DB'deki gerçek PK ile uyuşmazsa MERGE yanlış satırı günceller (özellikle `eco_bans`: PK haritası `(user_id, guild_id)` derken `Commands/owner.py:212` tanımı yalnız `user_id` diyor — §9.3).

### 6.2 Gözlenen kolonlar (INSERT/UPDATE/MERGE'den)

| Tablo | Gözlenen kolonlar | Not |
|---|---|---|
| `active_tickets` | ticket_id, guild_id, channel_id, owner_id, claimed_by, status, reason | |
| `admin_events` | guild_id, admin_id, action_type, target_id, reason, timestamp | `core/database.py:417-418` |
| `admin_notes` | guild_id, user_id, admin_id, added_by, note | |
| `bot_bans` | user_id | Tanım `Commands/owner.py:208-210` (SQLite sözdizimi, çalışmaz) |
| `bot_commands_registry` | command_name, category, description, default_access | `main.py:596-601,605` |
| `channel_cache` | channel_id, guild_id, channel_name, updated_at, deleted_at | MERGE `core/database.py:528-535`; `deleted_at` sonra ALTER ile (§3.2) |
| `command_permissions` | guild_id, command_name, is_enabled, allowed_roles | Web belgelerinde ayrıca `allowed_channels` geçer — kodda doğrulanmadı |
| `custom_forms` | guild_id, form_id, title, form_type, channel_id, action_target, auto_approve | |
| `db_event_logs` | guild_id, event_type, user_id, details, channel_id, timestamp | `core/database.py:462-463`; `details` JSON veya düz metin |
| `db_log_settings` | guild_id + olay başına ayar kolonları (`row[setting_key]`) | Ayar kolon adları kodda dinamik; tam küme DB'den bilinir |
| `eco_bans` | user_id (+ PK haritasına göre guild_id) | Bkz. §6.1 uyarısı |
| `economy` | guild_id, user_id, wallet, bank, daily_cooldown, work_cooldown, hunt_cooldown, fish_cooldown, mine_cooldown, rob_cooldown, padlock_active | |
| `economy_extras` | guild_id, user_id, married_to, farm_crop, farm_time, farm_watered, custom_title_text, last_message_time | |
| `form_admin_roles` | guild_id, role_id | |
| `form_questions` | guild_id, form_id, question_text | |
| `form_roles` | guild_id, form_id, role_id | |
| `global_profiles` | user_id, color_hex | |
| `inventory` | guild_id, user_id, item_id, quantity | |
| `level_ignores` | guild_id, channel_id | |
| `level_multipliers` | guild_id, role_id, multiplier | |
| `level_rewards` | guild_id, level, role_id | `level` çeviricide `"LEVEL"` olur (§5) |
| `level_settings` | guild_id, min_xp, max_xp, level_channel_id | |
| `levels` | user_id, guild_id, xp, level, message_count, voice_time | |
| `log_settings` | guild_id (+ dinamik ayar kolonları) | `db_log_settings` ile karıştırmayın |
| `panel_access_controls` | guild_id, target_type, target_id, permission_level | Yalnızca web belgelerinde + API sorgularında geçer |
| `pending_actions` | guild_id, action_type, target_user_id, reason | |
| `pending_offline_forms` | guild_id, submitter_id, channel_id, embed_json, publish_at, publish_mode | |
| `private_voice_hubs` | guild_id, hub_id, category_id | |
| `private_voice_rooms` | channel_id, owner_id, live_data, log_message_id | |
| `private_voice_settings` | user_id, room_name, user_limit, bitrate, is_hidden, is_locked | |
| `ragepoints` | guild_id, user_id, points | |
| `roles` | guild_id, role_id, role_name | `core/database.py:577`; isim hiç güncellenmez (§9.5) |
| `saved_roles` | user_id, guild_id, role_id | `Events/members.py:81` |
| `suggestion_config` | guild_id, channel_id | |
| `suggestions` | guild_id, author_id, message_id, text, status, reason | |
| `ticket_settings` | guild_id, admin_role_id, support_role_id, category_id, log_channel_id, panel_channel_id, panel_title, panel_desc, ticket_counter, support_user_ids | `support_user_ids` ALTER'ı çalışmaz (§3.2) — kolon DB'de yoksa kod yolu hata verir |
| `upload_tokens` | token, user_id, expires_at | |
| `user_cache` | user_id, username, avatar_url, updated_at | `core/database.py:510-517` |
| `user_current_roles` | guild_id, user_id, role_id, role_name | `core/database.py:591` |
| `warns` | guild_id, user_id, mod_id, reason | |
| `web_actions` | action_id, guild_id, action_type, payload, status | |

PK haritasında olmayan ama sorgularda geçen tablolar: `admin_events`, `db_event_logs`, `active_tickets`, `admin_notes`, `economy`, `economy_extras`, `inventory`, `form_questions`, `form_roles`, `global_profiles`, `level_multipliers`, `panel_access_controls`, `pending_actions`, `pending_offline_forms`, `private_voice_rooms`, `suggestions`, `upload_tokens`, `warns`, `web_actions`, `bot_bans`, `bot_commands_registry`.

---

## 7. Worked walkthrough (işli örnekler)

### 7.1 Kanal silinmesi → logda isim çözümü

1. Discord'da kanal silinir. İki listener aynı anda tetiklenir:
   - `main.py:644-659` `on_guild_channel_delete` → `bot.db.execute("UPDATE channel_cache SET deleted_at = SYSTIMESTAMP WHERE channel_id = ? AND deleted_at IS NULL", ...)` (`:655`). Çevirici `?`'yi `:1` yapar; `execute` commit eder.
   - `Events/server.py:76-78` → `bot.db.mark_channel_deleted(channel_id)` (`core/database.py:565-572`) — aynı UPDATE, idempotent kopya.
2. Satır **silinmez**; `deleted_at` işaretlenir. Log satırları `channel_id` ile JOIN etmeye devam edebilir.
3. Sonra aynı ID ile kanal yeniden oluşturulursa: kanal oluşturma olayı `update_channel_cache` çağırır (`main.py:640`); MERGE matched dalı `deleted_at = NULL` yapar (`core/database.py:533`) → satır dirilir. Test: `tests/test_channel_soft_delete.py:64-74`.
4. Toplu senkron aynı semantiği uygular: `bulk_sync_channel_cache` (`core/database.py:544-563`), listede olmayan kanalların `deleted_at`'ini işaretler; boş liste = guild'in tüm kanallarını işaretle (dikkat, §9.6).

### 7.2 Bir olayın loga yazılması (snapshot dahil)

1. `Events/messages.py:69` `log_db_event(guild_id, ..., setting_key, user_id, details_dict, channel_id)` çağırır.
2. `core/database.py:432-447`: `db_log_settings`'te guild satırı yoksa `INSERT OR IGNORE` ile oluşturur; satır varsa ve `row[setting_key] != 1` ise erken döner — **hiçbir şey yazılmaz**.
3. `core/database.py:450-456`: `details` dict ve içinde `channel_name` yoksa `SELECT channel_name FROM channel_cache WHERE channel_id = ?` ile adı çeker ve `details = {**details, "channel_name": _row[0]}` yapar. Bu snapshot, kanal sonradan silinse bile logda ismin kalmasını sağlar.
4. `details` JSON'a çevrilir (457) ve `INSERT INTO db_event_logs ... SYSTIMESTAMP` çalışır (460-470). Hata olursa yalnız loglanır (471-472) — olayın kendisi etkilenmez.

### 7.3 Dashboard'da log okuma

1. API endpoint'i `get_db_connection()` ile havuzu alır (`web/api/main.py:543-553`).
2. Sorgu `db_event_logs`'u `channel_cache`, `user_cache`, `roles` ile LEFT JOIN'ler (`:1077-1084`).
3. `web/api/main.py:1110-1117`: JOIN'den `channel_name` geldiyse onu; gelmediyse `details` JSON içindeki snapshot `channel_name`'i kullanır; ikisi de yoksa `channel_deleted=1` işaretler.
4. Dashboard tarafı `web/dashboard/src/utils/channelLabel.js:8` ve çağıranları (`layouts/LogSystemLayout.jsx:103`, `components/UserLookPanel.jsx:158`, `pages/InviteLogPage.jsx:29`, `pages/TicketLogPage.jsx:44`) bu etiketi gösterir.

Kanalsız `log_db_event` çağrıları (örn. `Events/server.py:62-234`, `Events/invites.py:44-104`) snapshot üretmez; bu olaylarda isim çözümü yalnızca JOIN'e kalır, kanal satırı silinmişse (soft-delete bile olsa JOIN satırı bulur; satır hiç yoksa bulunmaz) isim kaybolur.

---

## 8. Sık değişiklikler için adım adım rehber

### 8.1 Yeni tablo ekleme

1. Tabloyu Oracle'da haricen oluşturun (repo'da migration yok, §3.2). `CREATE TABLE IF NOT EXISTS` yazmayın — Oracle'da çalışmaz ve çevirici de çevirmez.
2. `INSERT OR REPLACE` kullanacaksanız tabloyu `TABLE_PRIMARY_KEYS`'e (`core/database.py:52-74`) **gerçek PK ile** ekleyin; eklemezseniz PK ilk sütun varsayılır (294) ve MERGE yanlış eşleşebilir.
3. `ON CONFLICT(cols)` kalıbını tercih ediyorsanız conflict hedefinin gerçek benzersiz kısıt/PK olduğunu doğrulayın (çevirici bunu DB kısıtıyla karşılaştırmaz).
4. Test: `tests/test_backend_oracle.py` kalıbına uygun çeviri testi + `tests/dbtools.py` ile canlı, salt-okunur doğrulama.

### 8.2 Yeni kolon ekleme (idempotent ALTER kalıbı)

Tek çalışan örnek `core/database.py:230-240`'dır; kalıbı kopyalayın:

1. Açılışta bir kez denenecek şekilde `Database.init(ensure_schema=True)` yoluna ekleyin (veya web tarafında lifespan, `web/api/main.py:48-56`).
2. SQL: `ALTER TABLE <tablo> ADD (<kolon> <tip>)` — Oracle parantezli biçim; `ADD COLUMN` / `TEXT` SQLite biçimlerini kullanmayın (`web/api/main.py:1556`'daki hatalı örnek).
3. Hatayı yutun ama yalnız ORA-00955 / `already exists` durumunda; diğer hataları loglayın, raise etmeyin (init'in geri kalanı sürsün). Testlerde `ensure_schema=False` kullandığınızı unutmayın — kolon testi canlı DB gerektirir.
4. Kolon okuyan varken önce yazmayan yolu (fallback) düşünün: web API'deki legacy fallback'ler (`web/api/main.py:1091-1096`, `:1155-1160`, `:1199-1204`) bu kalıbın örneğidir.

### 8.3 Yeni SQL sorgusu yazma

1. SQLite lehçesinde yazın: `?` bind, `LIMIT n`, gerekiyorsa `INSERT OR REPLACE/IGNORE` veya `ON CONFLICT`. Çevirici (§5) halleder.
2. Literal içinde `?`, `LIMIT 10`, `level` geçirebilirsiniz — segment koruması dokunmaz. Ama q-escape (`q'[...]'`) kullanmayın, desteklenmez (85).
3. `elif` zinciri yüzünden tek sorguda birden çok dal (örn. hem `INSERT OR REPLACE` hem `ON CONFLICT`) kullanmayın; `ON CONFLICT`'in `SET` kısmından sonra `;` / ikinci ifade yazmayın (323).
4. `level` adında bir sütun kullanacaksanız çeviricinin `"LEVEL"` yapacağını bilin; başka tablo/kolon adlarında `\blevel\b` sınırı korur.
5. Değerleri asla f-string ile gömmeyin (bkz. `fetch_admin_events`'teki `limit` kusuru, §9.2); bind kullanın.
6. Bot tarafında `await bot.db.execute/fetchone/...`; web tarafında yeni metot icat etmeyin — `AsyncOracleCursor.execute` üzerinden `get_db_connection()` kalıbına uyun (`web/api/main.py:543-553`).

### 8.4 Yeni log olayı ekleme

1. `log_db_event(guild_id, event_type, setting_key, user_id, details, channel_id=...)` çağırın (`core/database.py:423-472`).
2. `@setting_key`'in `db_log_settings`'te karşılık gelen 1/0 kolonunu kullandığınızdan emin olun; satır yoksa anahtar sessizce açık sayılır (`:440-444` — ilk çağrıda insert denenir, sonra varsayılan açık).
3. Kanal adı gerekiyorsa `channel_id` geçin ve `details`'i dict yapın; snapshot otomatik gömülür (450-456). `channel_id` geçmezseniz snapshot **oluşmaz**.
4. Toplu yazıyorsanız `log_db_events_bulk` (`:474-506`): elemanlar 5'li tuple; aynı snapshot bulk yolunda da var (§7.2).
5. Admin/moderasyon eylemi ise `log_admin_event` (`:402-421`) — bunun hata yutmadığını bilin; çağıran tarafında gerekirse yakalayın.

### 8.5 Önbellek alanlarına veri ekleme/değiştirme

- `user_cache` / `channel_cache` yazımları MERGE kalıbındadır (`core/database.py:510-535`, bind `:1..:n`). Yeni alan için MERGE'in `USING`/`WHEN MATCHED`/`WHEN NOT MATCHED` üç dalını da güncelleyin.
- `channel_cache`'te yeni alan eklerken soft-delete diriltme semantiğini (`deleted_at=NULL`, 533) bozmayın.
- `roles`'ta isim güncelleme **yoktur** (`INSERT OR IGNORE`, 577): rol adı değişimini yansıtmak isterseniz bu semantiği bilinçli değiştirmeniz + test etmeniz gerekir (§9.5).
- `user_current_roles` toplu senkronu atomik değildir (589-593): güvenlik kritik kullanımda önce DELETE+INSERT'in ayrı commit'lerini hesaba katın (§9.6). Anlık güncellemede `add_user_role`/`remove_user_role` (597-613) kullanın.
- Çağıransız `clear_user_roles` (615-622) ve `admin_db` (178-179) ölü API'dir; yeni kodu bunlara yaslamayın.

### 8.6 Soft-delete semantiğini değiştirme

1. Yazma yolları üç tanedir, üçünü de güncelleyin: `mark_channel_deleted` (`core/database.py:565-572`), `main.py:655` doğrudan UPDATE, `bulk_sync_channel_cache` (544-563).
2. Okuma tarafları: aktif kanal listesi `web/api/main.py:1196` (`deleted_at IS NULL`), silinmiş bayrağı `:1079,1142`, diriltme `core/database.py:533`.
3. Satırı hard-delete etmeyin: tarihsel log isimleri JOIN/snapshot'a dayanır ve memory'deki kural da budur (satırlar `hard-delete` edilmemeli, `deleted_at` soft-delete).
4. Testler: `tests/test_channel_soft_delete.py`, `tests/test_deleted_channel_name.py`.

---

## 9. Bilinen riskler (koddan doğrulandı)

1. **`Commands/owner.py:207,215` kırık çağrı:** `_ensure_ban_tables`, `self.db.user_db.executescript(...)` ve `.commit()` çağırır; `user_db` `self` döner ama `Database`'de bu metotlar yoktur → çağrı anında `AttributeError`. Ban tabloları (`bot_bans`, `eco_bans`) ayrıca SQLite `TEXT` + `CREATE TABLE IF NOT EXISTS` sözdizimiyle tanımlıdır; Oracle'da çalışmaz. `_ensure_ban_tables` ban komutlarından önce çağrılır (`owner.py:141,157,171,187`).
2. **`fetch_admin_events`'te `limit` f-string gömme** (`core/database.py:633,642`): çağıran int geçerse güvenli; tip zorlaması yoktur. Aynı dosyada `target_id=0` truthy kontrolüne takılır (628).
3. **PK haritası varsayımı:** `TABLE_PRIMARY_KEYS`'te olmayan tabloda `INSERT OR REPLACE` → PK = ilk sütun (294). `eco_bans` PK çelişkisi §6.1'de.
4. **`fetchone`'daki `conn.autocommit=False`** (`core/database.py:369`): havuzdan acquire edilen bağlantıda kalıcı yan etki olabilir; `fetchall`'da yoktur — tutarsızlık. Ayrıca `rowfactory`'nin execute sonrası atanması (374, 386) fetch öncesi olduğu için pratikte çalışır ama kırılgan bir sıradır.
5. **`update_role_cache` rol adını güncellemez** (`core/database.py:577`, `INSERT OR IGNORE`): rol yeniden adlandırılırsa `roles.role_name` eski kalır; log JOIN'leri eski adı gösterir.
6. **Atomik olmayan toplu işlemler:** `sync_user_roles_bulk` DELETE+INSERT iki commit (589-593) — arada hata olursa guild'in rolleri kısmen/ tamamen silinmiş kalır. `bulk_sync_channel_cache` kanal başına ayrı acquire+commit yapar (N+1); boş liste tüm guild kanallarını soft-delete'ler (559) — çağıran `main.py:560,633`'te liste gerçekten dolu olduğundan emin olunmalıdır.
7. **`log_db_event` imza kayması:** bazı çağıranlar 7. pozisyonel argüman geçer (örn. `Events/invites.py:44` `invite.inviter`); imzaya göre bu `channel_id`'ye düşer — semantik belirsizliği çağıran tarafta doğrulanmalıdır.
8. **Yutulan hatalar / sessiz başarısızlıklar:** özgül önbellek metotları hatayı yutar (508-622); `log_db_event` ayar kontrolü ve insert hatasını yutar (445-446, 471-472). Önbellek sessizce boşalırsa belirtiler (loglarda isimsiz kanallar) geç fark edilir. `web/api/main.py:1556` ALTER'ı ve `main.py:596` CREATE'i de sessizce başarısız olur.
9. **Şema sürümlemesi yok + sır riski:** §3.2'deki dağınık DDL'ler dışında şema DB'de elle tutulur; kod ile DB arasında sürüklenme riski vardır (örn. `ticket_settings.support_user_ids`). Ayrıca `docs/Project_Report.md:21-23` ve web belgelerinde (`web/docs/docs/1-baslangic/kurulum.mdx:38-40`, `hakkinda.mdx:166-168`) literal DB kimlik bilgileri tespit edilmiştir — rotasyon/temizlik önerilir (bu belgeye değer yazılmamıştır).
10. **`init`'in `create_pool_async` dönüşü:** dönüş beklemeden `self.pool`'a atanır (205-215). oracledb sürüm davranışına bağlıdır; bu dosyadan doğrulanamaz — sürüm yükseltirken ilk kontrol edilecek yer burasıdır.
11. **Çevirici regex sınırları:** dal regex'leri tüm sorguda çalışır, `ON CONFLICT`'in `updates` kısmı sorgu sonuna kadar sürer (323). Çok ifadeli / ardıl sözdizimli sorgularda yanlış çeviri riski (§5).
12. **Web tarafı hata eşitsizliği:** `AsyncOracleCursor.execute` hata fırlatırken `fetchone/fetchall` `None`/`[]` döner (`web/api/main.py:408-444`); `get_db_connection` hata anında `AsyncOracleConnection(None, None)` döner (553) — çağıran None kontrolü yapmazsa ikincil hatalar oluşur.

---

## 10. Doğrulama notu

Bu belge yazılırken `core/database.py` (646 satır) bütünüyle okunmuş; §4.2-4.5 ve §6 iddiaları repo genelinde `CREATE TABLE` / `ALTER TABLE` taraması, `TABLE_PRIMARY_KEYS` kullanımı ve özgül metot çağıranlarının grep envanteri ile doğrulanmıştır. Hiçbir kod dosyası değiştirilmemiştir; `.env` içeriği okunmamış, hiçbir secret değer bu belgeye yazılmamıştır. Belirsiz noktalar (§3.1 havuz dönüşü, §9.7 imza kayması) tahmin yerine açıkça işaretlenmiştir.
