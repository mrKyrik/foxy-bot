# Web API Geliştirici Rehberi — `web/api/main.py`

**Tarih ve Saat:** 2026-12-11 12:12 (Asia/Istanbul, TSS)
**Kapsam:** `web/api/main.py` (2245 satır) içindeki tüm route'lar, kimlik doğrulama
(JWT / Discord OAuth callback / refresh), CORS, rate-limit, hata yönetimi ve
React dashboard'un (`web/dashboard/src/`) API ile sözleşmesi.
**Yöntem notu:** Bu doküman yalnızca bu çalışma ağacındaki kodun doğrudan
okunmasıyla yazılmıştır. Her bölümde `dosya:satır` referansları vardır; satır
sayıları bu sürüme aittir, kod değiştikçe kayabilir. Çalıştırma girişi ve
bağlantı ayrıntıları için ayrıca `main.py:2243-2245` (`uvicorn.run("main:app",
host="0.0.0.0", port=3001)`).

> Bu doküman üretilirken hiçbir kod dosyası değiştirilmedi; yalnızca bu `.md`
> eklendi. Push / deploy / SSH / `.env` okuma yapılmadı.

---

## 1. Mimari özet

Tek dosyalık bir FastAPI uygulamasıdır: `app = FastAPI(title="Kumiho Log
Dashboard API", lifespan=lifespan)` (`web/api/main.py:75`). Tüm API
`/api/...` önekiyle aynı modülde tanımlıdır; ayrı router modülleri yoktur.

Bileşenler ve sorumlulukları:

| Katman | Konum | Rolü |
| --- | --- | --- |
| Uygulama nesnesi + lifespan | `web/api/main.py:42-75` | Başlangıçta Oracle havuzunu açar (`shared_db.init()`, `:48`), `channel_cache.deleted_at` kolonunu idempotent eklemeye çalışır (`:50-62`), kapanışta havuzu kapatır (`:68-72`). Başlangıç hataları yalnızca `print` edilir, süreç durdurulmaz (`:63-64`). |
| CORS | `web/api/main.py:82-123` | `parse_cors_origins()` ve `CORSMiddleware` kaydı. |
| Rate-limit middleware | `web/api/main.py:127-213` | IP başına bellek içi sayaç; `@app.middleware("http")` (`:196`). |
| Kimlik doğrulama | `web/api/main.py:222-361` | Ortam değişkenleri, sunucu tarafı Discord token kasası, refresh token üretimi/çözümü, `verify_token` → `verify_guild_access` → `verify_write_access` / `verify_owner_access` bağımlılık zinciri. |
| DB erişim katmanı | `web/api/main.py:363-553` | `CHANNEL_COLUMNS` / `TOGGLE_COLUMNS` whitelist'leri (`:364-376`), `Database` içe aktarımı (`core/database.py`, `:391`), `AsyncOracleCursor` / `AsyncOracleConnection` sarmalayıcıları ve `get_db_connection()`. |
| OAuth akışı | `web/api/main.py:638-868` | `fetch_kumiho_db_data`, `resolve_allowed_guilds`, `POST /api/auth/discord/callback`, `POST /api/auth/refresh`. |
| İş route'ları | `web/api/main.py:555-630`, `:871-2240` | İstatistik, loglar, kanallar, özel ses odaları, ayarlar, notlar, komut izinleri, formlar, roller, eylemler (actions), panel RBAC ve banner yükleme. |

Dış bağımlılıklar: Oracle veritabanı (`oracledb`, bot ile paylaşılan
`core/database.Database` üzerinden), Discord REST API (bot tokenı ve kullanıcı
OAuth tokenıyla), Pillow (banner yüklemede; yoksa `:26-30` ile `None`'a düşer
ve upload endpoint'i 500 döner).

### 1.1 Ortam değişkenleri (modül yüklenirken okunur)

| Değişken | Konum | Açıklama |
| --- | --- | --- |
| `CORS_ORIGINS` | `web/api/main.py:98-99` (`.env` önce yüklenir: `:110-113`) | Virgülle ayrık origin listesi; boş/yoksa varsayılan liste (`:82-88`). |
| `TRUST_PROXY_HEADERS` | `web/api/main.py:146-154` | `1/true/yes/on` ise proxy başlıklarına (`x-forwarded-for`, `x-real-ip`) güvenilir; varsayılan kapalı. |
| `DISCORD_TOKEN` | `web/api/main.py:222` | Bot tokenı; Discord REST çağrılarının çoğunda kullanılır. |
| `DISCORD_CLIENT_ID` / `DISCORD_CLIENT_SECRET` / `DISCORD_REDIRECT_URI` | `web/api/main.py:223-225` | OAuth token değişiminde kullanılır. |
| `JWT_SECRET` | `web/api/main.py:226` | Tanımsızsa modül yüklenirken `RuntimeError` fırlatılır (`:228-229`). |
| `REFRESH_TOKEN_TTL` | `web/api/main.py:231` | Sabit: `timedelta(days=7)`. |
| `DB_USER` / `DB_PASSWORD` / `DB_DSN` | `web/api/main.py:380-382` | Oracle bağlantı bilgileri (değerler bu dokümanda yer almaz). |
| `OWNER_ID` | `web/api/main.py:674-676` (çağrı anında) | Bot sahibi kontrolü için `resolve_allowed_guilds` içinde okunur. |

---

## 2. Kimlik doğrulama ve yetki zinciri

Sıralama katı bir bağımlılık zinciridir; her katman bir üsttekini çağırır:

```
HTTPBearer (web/api/main.py:288)
  └─ verify_token          (:290-298)  access JWT doğrular, payload döner
       └─ verify_guild_access  (:300-351)  guild üyeliği + guild_permission belirler
            ├─ verify_write_access (:353-356)  write/owner ister
            └─ verify_owner_access (:358-361)  yalnızca owner ister
```

### 2.1 `verify_token` (`web/api/main.py:290-298`)

- **Ne yapar:** `Authorization: Bearer <access JWT>` başlığını `Depends(security)`
  ile alır, `JWT_SECRET` + HS256 ile decode eder (`:293`).
- **Parametre / dönüş:** `creds` (framework doldurur) → decode edilmiş payload `dict`.
- **Hatalar:** Decode başarısızsa `401` "Giriş oturumu geçersiz veya süresi
  dolmuş." (`:292-295`); payload `type != "access"` ise `401` "Geçersiz token
  tipi." (`:296-297`).
- **Kim çağırır:** Tüm korumalı route'ların bağımlılık zinciri; doğrudan kullanan
  route'lar: `GET /api/guilds`, ses odası/ayar route'ları.

### 2.2 `verify_guild_access` (`web/api/main.py:300-351`)

- **Ne yapar:** Path parametresi `guild_id`'nin payload'daki `allowed_guilds`
  içinde olduğunu doğrular; değilse `403` ve konsola log (`:301-304`).
  - Guild `owned_guilds` içindeyse `guild_permission="owner"` atar ve DB'ye
    bakmadan döner (`:306-310`).
  - Değilse `panel_access_controls` tablosunda önce kullanıcı bazlı izin arar
    (`:318-320`), bulamazsa `user_current_roles` üzerinden rol bazlı izne bakar
    (`:322-324`); rol izinlerinde `write`, `read`'den önceliklidir (`:332-335`).
  - Hiçbiri yoksa varsayılan `"read"` (`:337-344`).
- **Hata davranışı (dikkat):** DB sorgusu exception verirse veya bağlantı yoksa
  fonksiyon çökmez; `"read"` atar ve devam eder (`:345-349`). Yani DB sorununda
  yetki *okuma* seviyesine düşer (fail-open read), yazma kapıları kapalı kalır.
- **Yan etki:** Payload sözlüğünü yerinde değiştirir (`guild_permission` alanı
  ekler/günceller: `:310,344,347,349`). Route handler'ları bu alanı okur
  (ör. `get_guild_stats` yanıtına echo eder, `:902-903`).

### 2.3 Yazma ve owner kapıları

- `verify_write_access` (`web/api/main.py:353-356`): `guild_permission`
  `"write"` veya `"owner"` değilse `403`.
- `verify_owner_access` (`web/api/main.py:358-361`): yalnızca `"owner"` kabul
  eder; aksi halde `403`. Yalnızca panel RBAC route'ları kullanır
  (`:2080,2090,2109`).

### 2.4 Sunucu tarafı Discord token kasası (`web/api/main.py:233-285`)

Tasarım kararı (kod yorumu, `:233-236`): Discord access token, refresh JWT'nin
payload'ına **gömülmez**; süreç belleğindeki `_discord_token_store` sözlüğünde
`sid → (discord_token, expires_at)` olarak tutulur. Restart'ta kaybolur ve
tek-process varsayımı vardır.

| Fonksiyon | Konum | Davranış |
| --- | --- | --- |
| `_prune_discord_token_store(now=None)` | `:243-247` | Süresi dolan `sid` kayıtlarını siler. |
| `_store_discord_token(sid, discord_token, expires_at)` | `:250-252` | Yazmadan önce budama yapar, sonra kaydı yazar. |
| `_get_discord_token(sid)` | `:255-263` | Kayıt yoksa veya süresi dolmuşsa `None` (dolmuşsa kaydı da siler); aksi hâlde token. |
| `_issue_refresh_token(user_id, discord_token, sid=None)` | `:266-272` | `sid` yoksa `uuid4().hex` üretir; Discord tokenını kasaya yeni `exp` ile yazar; payload yalnızca `{type:"refresh", user_id, sid, exp}` içerir (`:271-272`). Çağıranlar: callback (`:809`), refresh endpoint'i aynı `sid` ile (`:861`). |
| `_resolve_discord_token(payload)` | `:275-285` | Önce `sid` ile kasaya bakar; yoksa legacy `discord_access_token` claim'ini okur (`:282-284`); ikisi de yoksa `(None, sid)`. Çağıran: refresh endpoint'i (`:823`). |

### 2.5 Discord OAuth callback — `POST /api/auth/discord/callback` (`web/api/main.py:729-811`)

- **Girdi:** JSON gövde: `code` (zorunlu), `redirect_uri` (yoksa modül düzeyi
  `DISCORD_REDIRECT_URI`, `:733`), `code_verifier` (`:731-734`).
- **Akış:**
  1. `code` yoksa `400` "Code eksik" (`:736-737`).
  2. `POST https://discord.com/api/oauth2/token` (timeout 10, `:739-757`);
     200 dışı yanıt veya exception → `400` (`:757-767`); yanıtta `access_token`
     yoksa `400` (`:769-771`).
  3. `GET /users/@me` (timeout 10, `:780`); başarısızsa `400` (`:780-785`).
  4. `GET /users/@me/guilds` (timeout 10, `:789`); başarısızsa `400`
     (`:789-794`).
  5. `resolve_allowed_guilds(session, user_info, guilds_data)` (`:796`).
  6. 15 dakikalık access JWT üretir (`:799-808`); `_issue_refresh_token` ile
     refresh JWT + kasa kaydı (`:809`).
- **Dönüş:** `{"status":"success","token":...,"refresh_token":...,"user":user_info}`
  (`:811`).
- **Kim çağırır:** Dashboard `CallbackPage` (`web/dashboard/src/pages/CallbackPage.jsx:34-38`)
  — bkz. Bölüm 7.

### 2.6 `resolve_allowed_guilds(session, user_info, user_guilds)` (`web/api/main.py:666-726`)

- **Dönüş:** `(allowed_guilds, owned_guilds, formatted_guilds)`.
- **Mantık:** Bot sahibi (`OWNER_ID`, `:674-676`) / guild sahibi / `MANAGE_GUILD`
  biti (`0x20`) / `ADMINISTRATOR` biti (`0x8`) varsa erişim (`:703-707`); aksi
  hâlde guild için tanımlı mod rolleriyle (`role_permissions`) kesişim arar:
  bot tokenıyla kullanıcının Discord rollerini çeker
  (`GET /guilds/{guild_id}/members/{user_id}`, `:710-712`), kesişim varsa erişim
  verir (`:708-717`).
- **Aday kümesi (`eligible`):** Bot guild listesi alınabildiyse odur; alınamadıysa
  DB'deki `kumiho_guilds`; ikisi de yoksa `None` ve filtre uygulanmaz
  (`:690,701-702`). Bot sahibi, üyesi olmadığı bot guild'lerini de adaylara ekler
  (`:693-695`).
- **Çıktılar:** `allowed_guilds` (erişim listesi), `owned_guilds` (sahip olunan),
  `formatted_guilds` (`{id, name, icon}` CDN URL'li sözlükler) — `:720-725`.
  Bu üçlü access JWT payload'ına gömülür; `GET /api/guilds` bu yüzden DB'ye
  gitmeden payload'dan okur (`:896-899`).
- **Çağıranlar:** callback (`:796`) ve refresh (`:845`).

### 2.7 Refresh — `POST /api/auth/refresh` (`web/api/main.py:813-868`)

- **Girdi modeli:** `RefreshRequest { refresh_token: str }` (`:813-814`).
- **Akış:** JWT'yi HS256 ile decode eder (`:819`); `type != "refresh"` ise `401`
  (`:820-821`); Discord tokenını `_resolve_discord_token` ile çözer (`:823`),
  yoksa `401` "Discord token eksik." (`:824-825`). Discord `/users/@me` ve
  `/users/@me/guilds`'i (timeout 10) yeniden çeker (`:834-843`); 200 dışı ise
  sırasıyla `401` "Discord oturumu düşmüş." / `401` "Discord sunucuları
  alınamadı." (`:835-842`).
- **Dönüş:** Yeni 15 dk access JWT + aynı `sid` ile yenilenmiş refresh JWT:
  `{"status":"success","token":...,"refresh_token":...,"user":user_info}`
  (`:848-863`). Diğer decode/bağlantı exception'ları `401` "Refresh token
  geçersiz veya süresi dolmuş." (`:866-868`); açık `HTTPException` olduğu gibi
  yeniden fırlatılır (`:864-865`).
- **Not:** Refresh her seferinde guild listesini Discord'dan yeniden çeker ve
  `resolve_allowed_guilds`'ı çalıştırır; yani izin değişiklikleri en geç refresh
  anında (7 gün ya da ilk 401'de) yansır, arada eski payload geçerlidir.

### 2.8 Token tipleri (özet)

| Tip | `type` alanı | Ömür | Payload kritik alanları | Üreten |
| --- | --- | --- | --- | --- |
| Access | `"access"` | 15 dk | `user_id`, `username`, `allowed_guilds`, `owned_guilds`, `guilds_data` | callback `:799-808`, refresh `:848-860` |
| Refresh | `"refresh"` | 7 gün (`:231`) | `user_id`, `sid`, `exp` (Discord tokenı yok) | `_issue_refresh_token` `:266-272` |

---

## 3. CORS ve rate-limit

### 3.1 CORS (`web/api/main.py:77-123`)

- `parse_cors_origins(raw=None)` (`:91-107`): `raw=None` ise `CORS_ORIGINS`
  ortam değişkenini okur; değer yok/boş/yalnızca virgül+boşluk ise varsayılan
  listenin kopyasını döner; virgülle ayırır, kırpar, boşları atar, tekrarları
  ilk sırayı koruyarak tekilleştirir (`:98-107`).
- Varsayılan originler (`:82-88`): prod `https://kyrik.duckdns.org` + localhost
  dev originleri (`:5173`, `:3000`).
- `.env`, origin çözümlenmeden önce yüklenir (`:110-113`, `override=False`:
  gerçek ortam değişkenleri öncelikli).
- Middleware: `allow_origins=origins, allow_credentials=True,
  allow_methods=["*"], allow_headers=["*"]` (`:117-123`).

### 3.2 Rate-limit (`web/api/main.py:127-213`)

- Sabitler: `RATE_LIMIT = 10`, `RATE_LIMIT_PERIOD = 2` (2 saniyede 10 istek,
  `:127-128`). Sayaç süreç belleğindeki `ip_request_counts` sözlüğündedir;
  `_evict_expired(now)` süresi dolan damgaları ve boşalan IP anahtarlarını
  süpürür (`:176-193`).
- Muaf yollar (`:134-141`): `/`, `/health`, `/docs`, `/redoc`, `/openapi.json`,
  `/api/global_stats`; ayrıca tüm `OPTIONS` istekleri (`:170-173`).
  **Dikkat:** Muaf listede `/` ve `/health` geçse de bu modülde bunlara ait bir
  route tanımlı değildir; liste yalnızca savunmacı bir whitelist'tir.
- IP belirleme (`_client_ip`, `:157-167`): `_trust_proxy_headers()` açıksa önce
  `x-forwarded-for`'un ilk değeri, yoksa `x-real-ip`; kapalıysa
  `request.client.host`, yoksa `"unknown"`.
- Limit dolarsa `429` + Türkçe `detail` (`:207-208`); dolmamışsa istek
  uygulanır ve damga sayaca eklenir (`:210-213`). Muaf istekler sayaçtan
  geçmeden iletilir (`:198-199`).

---

## 4. Veritabanı erişim katmanı (`web/api/main.py:363-553`, `core/database.py`)

Bot ile paylaşılan `core.database.Database` nesnesi modül düzeyinde tekil
(`shared_db`, `:391-392`); lifespan bu havuzu açar/kapar (`:48,69`).
`Database._translate_query` (`core/database.py:259`) SQLite lehçesindeki
sorguları (`?` placeholder, `INSERT OR IGNORE`, `LIMIT ?` vb.) Oracle
lehçesine çevirir; web tarafındaki regex'ler `:385-388`'dedir.

### 4.1 `AsyncOracleCursor` (`web/api/main.py:395-464`)

- `description` / `rowcount`: alttaki cursor'dan proxy (`:400-406`).
- `execute(query, params=None)` (`:408-420`): cursor yoksa
  `RuntimeError("Oracle cursor is not available.")`; `list` params tuple'a
  çevrilir; sorgu `shared_db._translate_query` ile çevrilir (`:414`); hata
  loglanıp **yeniden fırlatılır**.
- `fetchone()` / `fetchall()` (`:422-444`): kolon adları `lower()` yapılır,
  satırlar `DBRow` döner; cursor yok/hata durumunda **yutarak** `None` / `[]`
  döner. (Bu asimetri önemlidir: `execute` hatası yükselirken fetch hatası
  sessiz boş döner.)
- `close()` (`:446-458`): kendini sahibi connection'ın `_open_cursors`
  listesinden çıkarır. Async context manager destekler (`:460-464`).

### 4.2 `AsyncOracleConnection` (`web/api/main.py:466-541`)

- `cursor()` (`:472-478`): bağlantı yoksa `None`; varsa cursor'ı
  `_open_cursors`'a kaydeder.
- `execute()` (`:484-493`): cursor yoksa `RuntimeError`; hatada cursor kapatıp
  fırlatır. `fetchone/fetchall(query, params)` (`:495-513`): her çağrıda kendi
  cursor'ını açar, `finally` ile kapatır; bağlantı yoksa `None` / `[]`.
- `close()` (`:515-535`): önce açık cursor'ları kapatır, sonra **rollback**
  yapar (kirli iş havuza dönmesin diye, `:524-530`), `pool.release(conn)`
  (`:531-534`) ve `conn=None`.

### 4.3 `get_db_connection()` (`web/api/main.py:543-553`)

- Havuz kapalıysa `shared_db.init(ensure_schema=False)` çağırır (`:547-548`;
  yorum: şema DDL'i yalnızca startup'ta, istek yolunda denenmez, `:545-546`),
  sonra `pool.acquire()` → `AsyncOracleConnection(conn, pool)` döner.
- **Hata durumunda exception fırlatmaz:** `print` edip
  `AsyncOracleConnection(None, None)` döner (`:551-553`). Sonuç: çağıranların
  `if conn:` kontrolü pratikte devreye girmez (nesne her zaman truthy);
  anlamlı kontrol `conn.conn` üzerinden yapılanlardır (stats/logs/global_stats
  bunu kullanır).

### 4.4 Paylaşılan yardımcılar

- `fetch_kumiho_db_data()` (`web/api/main.py:640-663`): parametresiz,
  `(set[str] guild_id, dict[str,set[str]] guild→role_id)` döner;
  `log_settings.guild_id` (`:646`) ve `role_permissions` (`:649`) tablolarından
  beslenir. Bağlantı yok/hata → boş koleksiyonlar (`:643-644,658-660`).
  Çağıran: `resolve_allowed_guilds` (`:678`).
- Sütun whitelist'leri (güvenlik için sabit listeler, `:363-376`):
  `CHANNEL_COLUMNS` (10 kanal kolonu) ve `TOGGLE_COLUMNS` (27 `*_on` kolonu).
  Ayar yazma route'ları bu listeler dışındaki sütun adlarını reddeder
  (`:1629-1630`, `:1669-1670`).

---

## 5. Route referansı (tam liste)

Yöntem sütunu: **Auth** kısaltmaları — `T` = `verify_token` (yalnız geçerli
access JWT), `G` = `verify_guild_access`, `W` = `verify_write_access`,
`O` = `verify_owner_access`, `—` = kimlik doğrulama yok (bkz. Bölüm 5.4 notu).
Satır referansları route dekoratörünün satırıdır.

| # | Route | Auth | Handler (satır) | Özet |
| --- | --- | --- | --- | --- |
| 1 | `POST /api/settings/oda-kurulum/{guild_id}` | W | `setup_private_voice` `:555` | Discord'da kategori+hub kanalı oluşturur, `private_voice_hubs` upsert. |
| 2 | `DELETE /api/settings/oda-kurulum/{guild_id}` | W | `delete_private_voice` `:602` | DB kaydını siler, Discord kanallarını silmeye çalışır. |
| 3 | `POST /api/auth/discord/callback` | — | `discord_callback` `:729` | OAuth code → token çifti (Bölüm 2.5). |
| 4 | `POST /api/auth/refresh` | — | `refresh_token_endpoint` `:816` | Refresh → yeni token çifti (Bölüm 2.7). |
| 5 | `GET /api/global_stats` | — | `get_global_stats` `:871` | Toplam guild/kullanıcı sayıları; rate-limit muaf. |
| 6 | `GET /api/guilds` | T | `get_guilds` `:896` | JWT payload'ındaki `guilds_data`'yı döner. |
| 7 | `GET /api/stats/{guild_id}` | G | `get_guild_stats` `:901` | Sayaçlar + son 6 olay. |
| 8 | `GET /api/users/{guild_id}/{user_id}/roles` | G | `get_user_current_roles` `:1013` | Kullanıcının güncel rollerini DB'den döner. |
| 9 | `GET /api/logs/{guild_id}` | G | `get_guild_logs` `:1026` | Genel + admin olayları, birleşik liste. |
| 10 | `GET /api/channels/{guild_id}` | G | `get_channels` `:1182` | `channel_cache` listesinden kanallar. |
| 11 | `GET /api/discord-channels/{guild_id}` | G | `get_discord_channels_live` `:1213` | Discord REST'ten canlı kanal ağacı (senkron `def`). |
| 12 | `GET /api/voice_rooms/{channel_id}` | T | `get_voice_room_live` `:1242` | Odanın `live_data` JSON'unu parse edip döner. |
| 13 | `GET /api/voice_settings/{user_id}` | T + self | `get_user_voice_settings` `:1260` | Kendi özel oda ayarlarını okur. |
| 14 | `PATCH /api/voice_settings/{user_id}` | T + self | `update_user_voice_settings` `:1287` | Ayar upsert + çift log kaydı. |
| 15 | `DELETE /api/voice_rooms/{channel_id}` | T + owner | `delete_voice_room_force` `:1341` | Oda sahibiyse Discord kanalını + DB satırını siler. |
| 16 | `POST /api/voice_rooms/{channel_id}/kick/{user_id}` | T + owner | `kick_voice_room_user` `:1387` | Kullanıcıyı ses kanalından çıkarır (member PATCH). |
| 17 | `POST /api/settings/oda-kurulum/manual/{guild_id}` | W | `setup_manual_private_voice` `:1443` | Verilen kategori/hub ID'lerini doğrulamadan kaydeder. |
| 18 | `GET /api/settings/{guild_id}` | G | `get_log_settings` `:1479` | Toggle'lar + kanallar + özel ses + ticket ayarları. |
| 19 | `POST /api/settings/tickets/{guild_id}` | W | `update_ticket_settings` `:1546` | Ticket ayarlarını kısmi günceller. |
| 20 | `GET /api/discord-roles/{guild_id}` | G | `get_discord_roles` `:1589` | Discord rollerini listeler (senkron `def`). |
| 21 | `GET /api/discord-members/{guild_id}` | G | `get_discord_members` `:1604` | İlk 1000 üyeyi listeler (senkron `def`). |
| 22 | `POST /api/settings/{guild_id}` | W | `update_log_setting` `:1626` | Tek toggle'ı on/off yapar. |
| 23 | `POST /api/channel-setting/{guild_id}` | W | `update_channel_setting` `:1663` | Tek kanal kolonunu atar/temizler. |
| 24 | `GET /api/notes/{guild_id}/{user_id}` | G | `get_user_notes` `:1701` | Yönetici notları (guild + GLOBAL). |
| 25 | `POST /api/notes/{guild_id}` | W | `add_admin_note` `:1712` | Not ekler (gövde ham `dict`). |
| 26 | `DELETE /api/notes/{guild_id}/{note_id}` | W | `delete_admin_note` `:1726` | Notu sahibi/guild owner silebilir. |
| 27 | `GET /api/commands/{guild_id}` | G | `get_commands` `:1755` | Komut izinleri + registry kategorileri. |
| 28 | `POST /api/commands/{guild_id}` | W | `update_command` `:1783` | Tek komut izni upsert. |
| 29 | `GET /api/forms/{guild_id}` | G | `get_forms` `:1819` | Form listesi + sorular (+ tip 2'de roller). |
| 30 | `POST /api/forms/{guild_id}` | W | `create_form` `:1838` | Form oluşturur. |
| 31 | `PUT /api/forms/{guild_id}/{form_id}` | W | `update_form` `:1863` | Formu günceller (sorular/roller baştan yazılır). |
| 32 | `DELETE /api/forms/{guild_id}/{form_id}` | W | `delete_form` `:1891` | Yalnızca `custom_forms` satırını siler. |
| 33 | `POST /api/forms/{guild_id}/{form_id}/summon` | W | `summon_form` `:1901` | `web_actions`'a `summon_form` eylemi yazar. |
| 34 | `GET /api/roles/{guild_id}?q=` | G | `search_roles` `:1916` | Rol arama (önce Discord, fallback DB). |
| 35 | `POST /api/commands/category/{guild_id}` | W | `update_category_commands` `:1974` | Kategori komutlarının `is_enabled` toplu upsert. |
| 36 | `POST /api/commands/category/{guild_id}/roles` | W | `add_role_to_category` `:1993` | Kategori komutlarına rol ekler. |
| 37 | `POST /api/commands/category/{guild_id}/roles/remove` | W | `remove_role_from_category` `:2023` | Kategori komutlarından rol çıkarır. |
| 38 | `POST /api/actions/{guild_id}` | W | `create_action` `:2060` | `pending_actions`'a eylem yazar (bot işler). |
| 39 | `GET /api/panel_auth/{guild_id}` | O | `get_panel_auth` `:2079` | Panel RBAC izin listesi. |
| 40 | `POST /api/panel_auth/{guild_id}` | O | `update_panel_auth` `:2089` | RBAC izni upsert (doğrulamalı). |
| 41 | `DELETE /api/panel_auth/{guild_id}/{target_id}` | O | `delete_panel_auth` `:2108` | RBAC iznini siler. |
| 42 | `POST /api/upload-banner` | yetenek tokenı | `upload_banner` `:2118` | Rank kartı görseli işler + `global_profiles` upsert. |

### 5.1 Pydantic modelleri

| Model | Satır | Alanlar | Kullanım / not |
| --- | --- | --- | --- |
| `PrivateVoiceSettingsUpdate` | `:35-40` | `room_name, user_limit, bitrate, is_locked, is_hidden` (hepsi `Optional=None`) | `PATCH /api/voice_settings` gövdesi. |
| `RefreshRequest` | `:813-814` | `refresh_token: str` | `POST /api/auth/refresh` gövdesi. |
| `ManualVoiceSetup` | `:1439-1441` | `category_id: str, hub_id: str` (zorunlu) | Manuel kurulum gövdesi. |
| `LogSettingsUpdate` | `:1469-1471` | `setting_name: str, state: str` | Toggle POST gövdesi. |
| `ChannelSettingUpdate` | `:1474-1476` | `column: str, channel_id: Optional[str]=None` | Kanal atama gövdesi (`None` = temizle). |
| `TicketSettingsUpdate` | `:1536-1544` | 8 alanın hepsi `Optional[str]=None`: `category_id, support_role_id, support_user_ids, admin_role_id, log_channel_id, panel_title, panel_desc, panel_channel_id` | Ticket ayarları; yalnız `None` olmayanlar yazılır. |
| `NoteCreate` | `:1696-1699` | `user_id, note, added_by` | **Tanımlı ama kullanılmıyor**; not POST'u ham `dict` alır (`:1712-1721`). |
| `CommandPermUpdate` | `:1750-1753` | `command_name: str, is_enabled: int, allowed_roles: Union[str, List[str]]` | Liste gelirse JSON'a çevrilir (`:1785`). |
| `FormQuestion` | `:1803-1804` | `question_text` | **Kullanılmıyor**; sorular `List[str]` olarak taşınır. |
| `CustomFormCreate` | `:1806-1814` | `form_id, title, channel_id, form_type:int, action_target=None, auto_approve=1, questions=[], roles=[]` | Form oluştur/güncelle gövdesi. |
| `SummonFormReq` | `:1816-1817` | `target_channel_id: str` | Summon gövdesi. |
| `CategoryPermUpdate` | `:1970-1972` | `commands: List[str], is_enabled: int` | Kategori toplu izin gövdesi. |
| `CategoryRoleUpdate` | `:1989-1991` | `commands: List[str], role_id: str` | Rol ekle/çıkar gövdesi. |
| `ActionCreate` | `:2055-2058` | `target_user_id, action_type, reason` (yorumda `'mute','ban','kick' vb.`) | `pending_actions` gövdesi. |
| `PanelAuthUpdate` | `:2074-2077` | `target_id, target_type ('user'|'role'), permission_level ('read'|'write')` | RBAC gövdesi; değerler `:2091-2094`'te doğrulanır. |

### 5.2 Route gruplarının ayrıntısı

#### Kurulum (otomatik / manuel özel ses)

- **`setup_private_voice`** (`POST /api/settings/oda-kurulum/{guild_id}`, `:555-600`):
  Sıralama önemlidir: (1) senkron `requests.post` ile Discord'da kategori
  (`🎙️ Özel Odalar`, type 4) oluşturur (`:563-568`); `!=201` → `400` "Kategori
  oluşturulamadı..." (`:569-570`). (2) Hub ses kanalı (type 2) oluşturur
  (`:575-580`); hata → `400` (`:581-582`). (3) `private_voice_hubs` upsert +
  commit (`:587-598`). Dönüş `{"status":"success","hub_id":...,"category_id":...}`
  (`:600`). DB bloğunda `except` yoktur (`finally` close, `:597-598`); DB hatası
  route'tan yukarı fırlar.
- **`delete_private_voice`** (`DELETE .../oda-kurulum/{guild_id}`, `:602-630`):
  Önce DB'den okur+siler+commit (`:611-616`), sonra Discord kanallarını siler;
  Discord tarafında status kontrol edilmez, hatalar yutulup `print` edilir
  (`:622-628`). Dönüş her durumda `{"status":"success"}` (`:630`).
- **`setup_manual_private_voice`** (`POST .../oda-kurulum/manual/{guild_id}`,
  `:1443-1463`): Verilen `category_id`/`hub_id`'yi **Discord'da doğrulamadan**
  `private_voice_hubs`'a upsert eder (`:1452-1457`); hata kalıbı
  `{"error": str(e)}` / `"DB_CONNECTION_FAILED"` (HTTP 200 ile).

#### İstatistik, loglar, kanallar

- **`get_global_stats`** (`GET /api/global_stats`, `:871-894`): Kimlik doğrulama
  ve rate-limit muafiyeti olan tek veri route'u. `channel_cache`'te
  `COUNT(DISTINCT guild_id)` (`:879`) ve `user_cache`'te `COUNT(*)`
  (`:887`); her sorgu ayrı try/except'li, hata olursa ilgili değer `0` kalır.
  Bağlantı yoksa iki değer de `0` (`:873-875`).
- **`get_guilds`** (`GET /api/guilds`, `:896-899`): `{"guilds": payload.get("guilds_data", [])}`.
  DB/Discord çağrısı yoktur; değer token üretildiği andaki payload'dan gelir
  (refresh'te yenilenir).
- **`get_guild_stats`** (`GET /api/stats/{guild_id}`, `:901-1006`):
  `db_event_logs` + `admin_events` (toplam, `:932`) ve `warns` sayaçları
  (`:924,928,934`); son 6 kayıt iki SELECT'in `UNION ALL` + `FETCH FIRST 6`
  ile birleşimi (`:938-972`); `details` JSON'ından eksik `username/avatar_url`
  tamamlanır, `text` varsa `details_text` eklenir, `raw_ts` silinir
  (`:975-990`). Dönüş: `{total_logs, total_warns, total_admin_actions,
  recent_logs, guild_permission}` (`:1000-1006`). Bağlantı yoksa sıfır/boşla
  erken dönüş (`:910-918`); genel exception yutulur, kısmi veri döner
  (`:992-993`); HTTP hatası üretmez.
- **`get_user_current_roles`** (`GET /api/users/{guild_id}/{user_id}/roles`,
  `:1013-1024`): `user_current_roles` → `{roles:[{role_id, role_name},...]}`;
  bağlantı yoksa `{roles:[]}`. `except` yoktur; DB hatası fırlar.
- **`get_guild_logs`** (`GET /api/logs/{guild_id}`, `:1026-1174`):
  Sorgu parametreleri `limit=2000, start_time=None, end_time=None` (ms epoch,
  `:1027`). İki tarih de varsa `TO_TIMESTAMP(:2/:3)` filtresi, `limit` üst
  sınırı 10000; yoksa 5000 (`:1040-1056`). İki ayrı sorgu (genel olaylar
  `db_event_logs` LEFT JOIN `user_cache/channel_cache/roles`, `:1066-1087`;
  admin olayları `admin_events` LEFT JOIN ..., `:1128-1151`) — **UNION yoktur**;
  sonuçlar Python'da timestamp desc sıralanıp `[:limit]` dilimlenir
  (`:1173-1174`). Legacy fallback: `deleted_at` kolonu yoksa sorgu
  `0 as channel_deleted` ile tekrar denenir (`:1088-1096`, `:1152-1160`).
  Genel kayıtlarda `details` JSON ise `details_obj` eklenir, `text` `details`'in
  yerine geçer, `channel_name` snapshot'tan tamamlanır; admin kayıtlarında
  `details`, `"Hedef: {target} | Sebep: {reason}"` biçimine çevrilir ve
  `details_obj=None` olur (`:1161-1169`). Her sorgunun hatası ayrı `print` ile
  yutulur; diğer kaynak yine de döner (`:1123-1124,1170-1171`). Dönüş:
  `{"guild_id":..., "logs":[...]}`.
- **`get_channels`** (`GET /api/channels/{guild_id}`, `:1182-1210`): DB'den
  `channel_cache` (`deleted_at IS NULL`, kolon yoksa filtresiz legacy sorgu,
  `:1195-1204`). Dönüş `{"guild_id":..., "channels":[...]}`; hata `print` +
  boş liste (`:1206-1207`).
- **`get_discord_channels_live`** (`GET /api/discord-channels/{guild_id}`,
  `:1213-1240`): **`async def` değildir (senkron `def`, `:1214`)** — FastAPI
  bunu threadpool'da çalıştırır. DB yok; Discord `GET /guilds/{id}/channels`
  (Bot token, timeout 5, `:1221-1223`). Dikkat: token yoksa/parametre hatasında
  HTTP hatası yerine HTTP 200 + `{"error": ...}` döner (`:1218-1219,1225-1226`).
  Dönüş: `guild_id, categories` (tip 4), `voice_channels` (tip 2),
  `text_channels` (tip 0|5) ve geriye uyumluluk alias'ı `channels`
  (= `text_channels`, `:1234-1240`).

#### Özel ses odaları ve ayarları (kullanıcı bazlı, guild bağımlılığı yok)

Bu grup `verify_token` kullanır; yetki fonksiyona özgü self/owner kontrolleriyle
sağlanır ve hatalar çoğunlukla **HTTP 200 + `{"error": ...}`** kalıbındadır.

- **`get_voice_room_live`** (`GET /api/voice_rooms/{channel_id}`, `:1242-1258`):
  `private_voice_rooms.live_data` JSON'unu parse edip **doğrudan** döner
  (`:1248-1251`); şema bu fonksiyonda tanımlı değildir (bot yazar). Kayıt yok →
  `{"error":"Oda aktif değil veya silinmiş."}`; exception → `{"error": str(e)}`;
  bağlantı yoksa `"DB_CONNECTION_FAILED"` (`:1253-1258`).
- **`get_user_voice_settings`** (`GET /api/voice_settings/{user_id}`,
  `:1260-1285`): `payload.user_id != user_id` ise `{"error":"Yetkisiz işlem."}`
  (`:1262-1263`). `private_voice_settings`'ten 5 kolon okur, bool cast'ler
  (`:1272-1278`); kayıt yok → `{"error":"Ayarlar bulunamadı."}` (`:1280`).
- **`update_user_voice_settings`** (`PATCH /api/voice_settings/{user_id}`,
  `:1287-1339`): `None` alanlar mevcut kayıtla, o da yoksa varsayılanlarla
  dolar (`user_limit→0, bitrate→64000, is_locked/is_hidden→False`, `:1300-1304`).
  `private_voice_settings` upsert (bool→`1/0`, `:1306-1315`). `guild_id` query
  parametresi varsa **çift log** yazar: `admin_events` (`UPDATE_VOICE_SETTINGS`)
  + `db_event_logs` (`oda_update`), aynı `details` metni (`:1318-1331`).
  Commit sonrası `{"success":True}` (`:1333-1334`). **Discord'a çağrı yapılmaz** —
  değişiklik yalnızca DB+logdur; bot ayrıca işlemezse oda adına yansımaz.
- **`delete_voice_room_force`** (`DELETE /api/voice_rooms/{channel_id}`,
  `:1341-1385`): Payload'da `user_id` yoksa yetkisiz error (`:1343-1345`);
  sahiplik `private_voice_rooms.owner_id == req_user_id` (`:1352-1355`). DB
  exception yutulur → `is_owner=False` → "silme yetkiniz yok" error
  (`:1356-1362`). Discord `DELETE /channels/{id}` (timeout 5, `:1369`);
  `200|204` ise DB satırını siler ve `{"success":True,...}` döner
  (`:1371-1383`); aksi error (`:1385`).
- **`kick_voice_room_user`** (`POST /api/voice_rooms/{channel_id}/kick/{user_id}`,
  `:1387-1437`): Aynı sahiplik kontrolü (`:1398-1408`). Önce kanalın `guild_id`'sini
  çeker (`GET /channels/{id}`, `:1419-1425`), sonra üyenin `channel_id`'sini
  `None` yapar (`PATCH /guilds/{gid}/members/{uid}`, `:1427-1428`). **DB'ye
  yazılmaz** (live_data güncellenmez).

#### Ayarlar (log / ticket / kanal)

- **`get_log_settings`** (`GET /api/settings/{guild_id}`, `:1479-1534`):
  Dönüş `{guild_id, settings, channels, private_voice, ticket_settings}`.
  `settings[TOGGLE_COLUMNS]`: satır yoksa `"on"`, değer `0` ise `"off"`
  (`:1496-1502`); `channels[CHANNEL_COLUMNS]`: değer yoksa `None`
  (`:1507-1508`); `private_voice`: `{hub_id, category_id}` veya `{}`
  (`:1511-1515`); `ticket_settings`: satır dict'i veya `{}` (`:1522-1526`).
  DB okuma hataları yutulur (`:1517-1518,1527-1529`). **Risk:** bağlantı
  yokken `private_voice`/`ticket_settings` tanımsız kalıp `:1534`'te dönüşte
  kullanılıyor — bkz. Bölüm 8.
- **`update_ticket_settings`** (`POST /api/settings/tickets/{guild_id}`,
  `:1546-1587`): Yalnız `None` olmayan alanlar tek tek `UPDATE` edilir
  (`:1564-1579`); satır yoksa yalnız `guild_id` ile insert (`:1560-1562`);
  `support_user_ids` kolonu yoksa `ALTER TABLE` denenir, hata yutulur
  (`:1554-1558`). DB yok → `500`; exception → `500` (`:1549-1550,1582-1584`).
  Dönüş `{"status":"ok"}` (`:1587`) — diğer yazma route'larındaki `"success"`den
  farklıdır.
- **`get_discord_roles`** (`GET /api/discord-roles/{guild_id}`, `:1589-1590`,
  senkron `def`): Discord `GET /guilds/{id}/roles`; `@everyone` elenir; dönüş
  `{roles:[{id:str, name, color}]}` (`:1599`). Token yok / non-200 / exception →
  HTTP 200 `{roles:[]}` (`:1592-1602`).
- **`get_discord_members`** (`GET /api/discord-members/{guild_id}`, `:1604-1623`,
  senkron): Discord `GET /guilds/{id}/members?limit=1000`; dönüş çıplak liste
  `[{id:str, username, avatar}]`. Hata → HTTP 200 `[]`.
- **`update_log_setting`** (`POST /api/settings/{guild_id}`, `:1626-1658`):
  `setting_name ∉ TOGGLE_COLUMNS` → `400` (`:1629-1630`). `state` doğrulanmaz:
  `state.lower()=="on"` değilse `0/off` yazılır (`:1638`). Hem
  `db_log_settings` hem `log_settings`'e `INSERT OR IGNORE` + `UPDATE` yazılır
  (`:1641-1652`), commit (`:1654`). Dönüş `{status:"success", setting, state}`
  (giriş değeri aynen echo, `:1655`).
- **`update_channel_setting`** (`POST /api/channel-setting/{guild_id}`,
  `:1663-1688`): `column ∉ CHANNEL_COLUMNS` → `400` (`:1669-1670`);
  `channel_id=None` temizleme demektir. `log_settings` UPDATE + commit
  (`:1679-1684`); dönüş `{status:"success", column, channel_id}` (`:1685`).

#### Notlar (Admin Notes V2)

- **`get_user_notes`** (`GET /api/notes/{guild_id}/{user_id}`, `:1701-1710`):
  `admin_notes WHERE user_id=? AND guild_id IN (?, 'GLOBAL') ORDER BY
  created_at DESC` (`:1706`). Dönüş `{notes, current_admin_id, is_owner}`
  (`:1708-1709`). DB yoksa HTTP hatası değil `200 {error:"DB_CONNECTION_FAILED"}`.
- **`add_admin_note`** (`POST /api/notes/{guild_id}`, `:1712-1724`): Gövde ham
  `dict`'tir; zorunlu anahtarlar `user_id, note` (`:1720-1721`) — eksik anahtar
  `KeyError` → 500 (doğrulama yok). `added_by` modeli kullanılmaz; `admin_name`
  ve `admin_id` payload'dan yazılır (`:1717-1718`). Dönüş `{"success":true}`.
- **`delete_admin_note`** (`DELETE /api/notes/{guild_id}/{note_id}`, `:1726-1745`):
  Satır yok → `{error:"Not bulunamadı."}`; sahibi değil ve guild owner değil →
  `{error:"Bu notu sadece ekleyen veya sunucu sahibi silebilir."}` (`:1735-1740`).
  Hepsi HTTP 200 gövde-dict hatasıdır.

#### Komut izinleri

- **`get_commands`** (`GET /api/commands/{guild_id}`, `:1755-1781`):
  `{permissions:[...], categories:{cat:[{name, desc, default_access}]}}` —
  izinler `command_permissions` (`:1761`), kategoriler
  `bot_commands_registry` (`:1767`; hata → boş). DB yok → boş ikili.
- **`update_command`** (`POST /api/commands/{guild_id}`, `:1783-1796`):
  `command_permissions` upsert `ON CONFLICT(guild_id, command_name)`; DB yok
  `500` (`:1787-1788`). Dönüş `{"status":"success"}`.
- **`update_category_commands`** (`POST /api/commands/category/{guild_id}`,
  `:1974-1987`): Her komut için upsert; yeni satırda `allowed_roles='[]'`,
  conflict'te yalnız `is_enabled` güncellenir (`:1980-1985`).
- **`add_role_to_category`** (`POST /api/commands/category/{guild_id}/roles`,
  `:1993-2021`): Mevcut `allowed_roles` JSON parse edilir, rol yoksa eklenir;
  upsert yalnız `allowed_roles`'u günceller, yeni satırda `is_enabled=1`
  default (`:2001-2019`).
- **`remove_role_from_category`** (`POST .../category/{guild_id}/roles/remove`,
  `:2023-2050`): Satır yoksa komut atlanır (`:2034-2035`); rol varsa çıkarılır.

#### Formlar

- **`get_forms`** (`GET /api/forms/{guild_id}`, `:1819-1836`): `custom_forms`
  satırları + her forma `form_questions.question_text` listesi (`:1829-1830`);
  `form_type==2` ise `form_roles.role_id` listesi eklenir (`:1832-1834`).
  Dönüş çıplak liste; DB yoksa `[]`.
- **`create_form`** (`POST`, `:1838-1861`): Aynı `form_id` varsa `400` "Bu Form
  ID zaten kullanımda." (`:1845-1847`). `custom_forms` + sorular (+ tip 2'de
  roller) insert, commit (`:1849-1860`).
- **`update_form`** (`PUT /api/forms/{guild_id}/{form_id}`, `:1863-1889`):
  Gövdedeki `form_id` yerine **path** `form_id` kullanılır (`:1874`).
  Form yoksa `404` (`:1870-1872`). Sorular/roller silinip yeniden insert edilir
  (`:1878-1886`).
- **`delete_form`** (`DELETE`, `:1891-1899`): Yalnızca `custom_forms` satırı
  silinir (`:1897`); soru/rol satırları **orphan kalır**.
- **`summon_form`** (`POST .../{form_id}/summon`, `:1901-1914`): Doğrudan form
  göndermez; `web_actions(guild_id, "summon_form", json{form_id,
  target_channel_id})` insert eder (`:1908-1911`) — bot bu kuyruğu işler.
  Dönüş `{status:"success", message:"Form tetiklendi"}`.

#### Roller, eylemeler, panel RBAC, banner

- **`search_roles`** (`GET /api/roles/{guild_id}?q=`, `:1916-1968`): Öncelik
  Discord REST (modül-global `DISCORD_TOKEN`, `:1919-1922`); `@everyone` atlanır,
  isimde case-insensitive `q` filtresi (`:1927-1930`). Dönüş max 50 öğe; her
  öğede hem `role_id/role_name/role_color` hem alias `id/name/color`
  (`:1931-1939`). Discord yolu token yoksa/non-200'de DB fallback'ine düşer
  (`roles` tablosu, `LOWER(role_name) LIKE`, `LIMIT 50`, `:1944-1968`);
  DB de yoksa `{roles:[]}` HTTP 200.
- **`create_action`** (`POST /api/actions/{guild_id}`, `:2060-2070`):
  `pending_actions` insert (`target_user_id, action_type, reason`) + commit;
  bot kuyruğu işler. Dönüş `{"status":"success"}`; DB yok `500`.
- **Panel RBAC (`verify_owner_access`, `:2079-2116`)**:
  `GET` yalnızca `target_id,target_type,permission_level` kolonlarını döner
  (`:2085`); `POST` `permission_level ∉ [read,write]` veya `target_type ∉
  [user,role]` ise `400` (`:2091-2094`), `panel_access_controls` upsert
  `ON CONFLICT(guild_id,target_id)` (`:2100-2104`); `DELETE` satırı siler
  (`:2114`). DB yok → `500` (GET'te `{permissions:[]}`).
- **`upload_banner`** (`POST /api/upload-banner`, `:2118-2240`): **JWT bağımlılığı
  yoktur**; yetenek token'ı form alanıdır.
  - Form: `token:str` (zorunlu), `file:UploadFile` (zorunlu), renk/ölçü
    alanları (`bar_color="#10B981"`, `border_color="#00C8FF"`, `border_width=6`,
    `overlay_opacity=60`, `name_color="#FFFFFF"`, `blur_amount=0`,
    `:2118-2128`).
  - Pillow yoksa `500` (`:2129-2130`). Clamp: `border_width 2..16`,
    `overlay_opacity 0..85`, `blur_amount 0..20` (`:2133-2135`); renklerde hex
    regex, uymazsa `422` (`:2138-2142`).
  - `upload_tokens` tablosundan token doğrulanır; yok/süresi dolmuş → `401`
    (`:2156-2168`). Token, dosya doğrulanmadan **önce** atomik silinerek
    tüketilir (`:2170-2174`) — yani reddedilen yüklemede token yine de harcanır.
  - Dosya: >5MB → `413` (`:2177-2179`); magic-byte PNG/JPEG/WEBP/GIF değilse
    `400` (`:2181-2193`); >4000px → `400` (`:2200-2201`);
    `Image.MAX_IMAGE_PIXELS=10_000_000` (`:2197`); `900x250` RGBA fit + blur
    (`:2203-2209`); kayıt `foxy-bg/{user_id}.png` (`:2211-2214`). Görsel
    işleme hatası → `400` (`:2215-2219`).
  - `global_profiles` MERGE upsert (renk/ölçü alanları), commit (`:2221-2239`).
    Dönüş `{status:"success", message:"Rank kartı başarıyla güncellendi."}` (`:2240`).

### 5.3 Dosya sonu

`upload_banner`, dosyadaki son route'tur (`:2240`). Dosya,
`if __name__ == "__main__": uvicorn.run("main:app", host="0.0.0.0", port=3001)`
(`:2243-2245`) ile biter. Ayrıca `import requests`, bölüm başlığıyla birlikte
dosyanın ortasında import edilir (`:638`) — işlevsel sorun değil, stil notu.

### 5.4 Hata yönetimi kalıpları (tutarsızlık buradadır)

Üç farklı hata sözleşmesi aynı dosyada yaşar; yeni kod yazarken route'un
mevcut kalıbını izleyin:

1. **`HTTPException(detail=...)`** — FastAPI standart `{"detail": ...}` gövdesi.
   Auth (`401/403`), callback/refresh (`400/401`), ayar yazmaları (`400/500`),
   komut/form/RBAC yazmaları (`400/404/500`) bu kalıptadır.
2. **HTTP 200 + `{"error": ...}`** — ses odası/ayar/not route'ları ve Discord
   canlı liste route'ları (`discord-channels`, `discord-roles`,
   `discord-members`); burada HTTP statüsü her zaman 200'dür, hata gövdeden
   okunur. Bazılarında `{"error": str(e)}` ile ham exception metni istemciye
   döner (ör. `:1255`, `:1460`) — bilgi sızıntısı riski, Bölüm 8.
3. **Sessiz boş/kısmi veri** — okuma route'larının çoğu (`stats`, `logs`,
   `channels`, `commands` GET, `forms` GET): hata yutulur, boş liste/sıfır
   sayaç döner. İstemci "kayıt yok" ile "veritabanı hatası"nı ayırt edemez.

Dashboard tarafı bu üç kalıbı da işlemek zorundadır; bkz. Bölüm 7.

---

## 6. Veri akış şemaları (metin)

### 6.1 Başlangıç (lifespan)

```
uvicorn main:app yüklenir
  → modül düzeyi: JWT_SECRET kontrolü (:226-229), .env yükleme (:113,
    :215-221), CORS origin çözümü (:115), shared_db = Database() (:392)
  → lifespan: shared_db.init() (:48)  [core/database.py:181]
       └─ channel_cache ADD deleted_at dene (:52-62, hata yutulur)
  → yield: istek kabulü
kapanış → shared_db.close() (:69)
```

### 6.2 Discord OAuth girişi (callback → refresh döngüsü)

```
Tarayıcı (CallbackPage)                         web/api/main.py
  code + redirect_uri + code_verifier
    ──POST /api/auth/discord/callback────────▶ discord_callback (:729)
                                                  │
            Discord token endpoint ◀── code ────  │
            /users/@me, /users/@me/guilds ◀────── │
            resolve_allowed_guilds (:666)         │
              ├─ fetch_kumiho_db_data (:640) ──DB (log_settings, role_permissions)
              ├─ GET bot guild listesi (DISCORD_TOKEN)
              └─ gerekirse GET üye rolleri (bot tokenı)
                                                  │
            access JWT (15dk) + refresh JWT (7g, sid) üret (:799-809)
            Discord token → _discord_token_store[sid] (:270)
  ◀── {token, refresh_token, user} ───────────────┘
  localStorage: kumiho_token, kumiho_refresh_token (CallbackPage.jsx:42-45)

Sonraki 401'lerde (config.js response interceptor):
  POST /api/auth/refresh {refresh_token} ──────▶ refresh_token_endpoint (:816)
                                                  ├─ _resolve_discord_token → kasa (:823)
                                                  ├─ Discord /users/@me + guilds (yeniden)
                                                  ├─ resolve_allowed_guilds (yeniden)
                                                  └─ yeni access + aynı sid'li refresh (:861)
  ◀── {token, refresh_token, user} ───────────────┘
```

### 6.3 Korumalı istek (guild kapsamlı)

```
İstek (Bearer) → rate_limit_middleware (:196)
                   [muaf yol/OPTIONS ise atla; değilse IP sayacı, 429 olabilir]
                → CORSMiddleware (preflight + origin kontrolü)
                → route handler
                    Depends(verify_guild_access)
                      ├─ verify_token: HS256 decode, type=="access"
                      ├─ allowed_guilds içinde mi? değilse 403
                      └─ guild_permission belirle:
                           owner → owned_guilds ise "owner"
                           yoksa panel_access_controls → user_current_roles → "read"
                → yazma route'unda ayrıca verify_write_access/owner_access kapısı
                → get_db_connection() → AsyncOracleCursor.execute
                    └─ _translate_query (core/database.py:259): ? → :1, :2 ...
```

### 6.4 Yazma kuyruğu (actions / summon)

```
Panel (W yetkisi) ──POST /api/actions/{gid}──▶ pending_actions insert (:2066)
                  ──POST /api/forms/.../summon▶ web_actions insert (:1908)
                                                    │
Bot (ayrı süreç) ── kuyruğu okur, Discord işlemi yapar ──┘
```
Bu route'lar Discord'u **doğrudan çağırmaz**; etki, bot kuyruğu işlediğinde olur.

### 6.5 Banner yükleme

```
Rank komutu (bot) upload_tokens'a süresi sınırlı token yazar (bu modül dışı)
Kullanıcı /upload/:token sayfasından dosya yükler
  POST /api/upload-banner (JWT yok, form tokenı)
    → token doğrula + tüket (:2156-2174) → dosya/magic-boyut kontrolleri
    → Pillow ile 900x250 işle → foxy-bg/{user_id}.png kaydet (:2211-2214)
    → global_profiles MERGE upsert (:2221-2239)
```

---

## 7. Dashboard sözleşmesi (`web/dashboard/src/`)

Kaynak: `web/dashboard/src/config.js` (79 satır) ve sayfa bileşenleri.

- **Base URL:** `API_BASE_URL` (`config.js:19-22`): `VITE_API_BASE_URL` env'i
  yoksa localhost/127.0.0.1'de `http://{hostname}:3001/api`, aksi hâlde
  `{protocol}//{host}/api`. Sayfalar template string ile ekler; ör.
  `` `${API_BASE_URL}/settings/${id}` `` (`SettingsPage.jsx:193,309,325`),
  `` `${API_BASE_URL}/notes/...` `` (`UserLookPanel.jsx:66,100,114`),
  `` `${API_BASE_URL}/forms/...` `` (`FormManagementPage.jsx:37-39,72,74,102,122`),
  `` `${API_BASE_URL}/commands/...` `` (`CommandManagementPage.jsx:140-142,211,254,319`),
  `` `${API_BASE_URL}/panel_auth/...` `` (`PanelAuthPage.jsx:155-157,187,204,215`),
  `` `${API_BASE_URL}/actions/...` `` (`UserLookPanel.jsx:128`),
  `` `${API_BASE_URL}/roles/...` `` (`GuildContext.jsx:64`).
- **Timeout:** `axios.defaults.timeout = 10000` (`config.js:14`).
- **Request interceptor** (`config.js:25-34`): `localStorage.kumiho_token`
  varsa her isteğe `Authorization: Bearer ...` ekler. İstisnalar manuel
  header kullanır: `RoomAdminPanel.jsx:18,25,52,72` (fetch + elle Bearer),
  `UserLookPanel.jsx:50-52`.
- **Response interceptor / refresh** (`config.js:43-76`): Yalnızca `401` ve
  `_retry` yoksa bir kez dener: `POST {API_BASE_URL}/auth/refresh` gövde
  `{refresh_token}` (`:49`); yanıttaki `token`/`refresh_token` localStorage'a
  yazılır (`:50-54`), orijinal istek yeni header ile tekrarlanır (`:56-57`).
  Refresh patlarsa veya refresh token yoksa / `401`/`403` ise üç anahtar
  (`kumiho_token`, `kumiho_refresh_token`, `kumiho_active_guild`) silinir ve
  `/`'e yönlendirilir (`:59-76`).
- **Token yazımı:** Yalnızca OAuth callback — `CallbackPage.jsx:34-38` POST'u
  sonrası `kumiho_token` (`:42`) ve varsa refresh token (`:43-45`), sonra
  `/`'e reload (`:47`).
- **Açılış durumu:** `App.jsx:22` `kumiho_token`'ı state'e alır; yoksa login
  rotaları (`/upload/:token`, `/auth/callback`) dışında `LoginPage` gösterilir
  (`App.jsx:24-31`).
- **Banner istisnası:** `pages/BannerUpload.jsx:277` `/upload-banner`'a fetch ile
  giderken Authorization göndermez; kimlik, FormData içindeki token'dır
  (`pages/BannerUpload.jsx:268`).
- **Çıkış tutarsızlığı:** `MainSidebar.jsx:23-26` logout'ta yalnız
  `kumiho_token` silinir; `kumiho_refresh_token` ve `kumiho_active_guild`
  kalır. Interceptor bir sonraki 401'de eski refresh token'la sessizce
  yeniden giriş yapabilir.
- Hata gövdesi okuma (`error` vs `detail`) bileşen bazındadır; merkezi bir
  hata yardımcısı yoktur. Örnek: `RoomAdminPanel.jsx:8`'de yerel bir
  `getApiError(data, fallback)` yardımcısı hem `error` hem `detail`
  gövdelerini okur (`:29,60,80`). API tarafında üç hata kalıbı da yaşadığı
  için (Bölüm 5.4) istemcinin ikisini de işlemesi gerekir.

---

## 8. Bilinen riskler ve zayıf noktalar

Kodda doğrulanan, değiştirme önerisi değil tespit listesidir:

1. **Bellek içi token kasası (tek süreç varsayımı).** `_discord_token_store`
   (`:240`) süreç restart'ında uçar; çok worker'lı dağıtımda refresh, tokenı
   yazan süreçten başka süreçte kasayı boş bulur ve legacy claim de olmadığından
   `401` döner (`:275-285`). Kod yorumu bunu açıkça kabul eder (`:233-236`).
2. **Guild listesi tazeliği.** `GET /api/guilds` ve erişim kararları JWT
   payload'ındaki `allowed_guilds`'a dayanır (`:301-304,898-899`); Discord
   tarafında yetki değişse bile access token yenilenene (15 dk) veya refresh'e
   (7 gün) kadar eski liste geçerlidir.
3. **`verify_guild_access` fail-open (read).** DB hatasında `"read"` verilir
   (`:345-349`): DB kesintisinde herkes yetkili olduğu guild'leri okuyabilir,
   yazma kapalı kalır. Bilinçli bir kullanılabilirlik tercihi olduğu anlaşılıyor
   ama izinsiz okuma penceresi açar.
4. **Hata kalıbı tutarsızlığı.** Aynı dosyada `{"detail":...}`, HTTP 200 +
   `{"error":...}` ve sessiz boş veri üçü birden kullanılır (Bölüm 5.4).
   İstemci bir kalıbı atlarsa hatayı başarı sanır. Ayrıca bazı route'lar
   `{"error": str(e)}` ile ham exception metni döner (`:1255`, `:1281`, `:1460`
   civarı) — iç yapı/SQL detayı sızabilir.
5. **`GET /api/settings` NameError riski.** Bağlantı yokken
   `private_voice`/`ticket_settings` değişkenleri tanımsız kalabilir ve dönüş
   (`:1534`) bunlara başvurur (`:1511-1529`). DB kesintisinde 500 beklenir.
6. **`get_db_connection` her zaman truthy.** Hata durumunda bile
   `AsyncOracleConnection(None, None)` döner (`:551-553`); `if conn:` kontrolleri
   yanıltıcıdır, anlamlı kontrol `conn.conn`'dir. Yeni route yazan
   `if conn:` yazarsa hatayı kaçırır.
7. **Event loop üzerinde senkron istekler.** `async def` handler'lar içinde
   `requests.post/get` (ör. `setup_private_voice` `:563`, kick `:1419`) event
   loop'u bloklar; senkron `def` route'lar (`discord-channels` `:1214`,
   `discord-roles` `:1590`, `discord-members` `:1605`) ise FastAPI tarafından
   threadpool'da koşulur. Timeout hepsinde 5 sn'dir ama senkron async yol,
   eşzamanlı istekleri geciktirir.
8. **CORS genişliği.** `allow_methods=["*"]`, `allow_headers=["*"]` +
   `allow_credentials=True` (`:117-123`); `CORS_ORIGINS` set değilse localhost
   originleri varsayılanla aktif kalır (`:82-88`). Prod'da env'in set edilmesi
   kod yorumunda da önerilir (`:78-80`).
9. **Rate-limit bellek içi ve IP tabanlı.** Sayaç süreç belleğindedir; çok
   süreçte her süreç ayrı sayar. `TRUST_PROXY_HEADERS` kapalıysa tüm kullanıcılar
   proxy IP'sini paylaşır ve birbirinin limitini doldurabilir (`:146-167`).
10. **Upload token erken tüketimi.** Token, dosya doğrulanmadan silinir
    (`:2170-2174`); bozuk/büyük dosyada kullanıcı tokenı kaybeder ve bot'tan
    yeni token istemesi gerekir.
11. **Form silme orphan'ları.** `delete_form` soru/rol satırlarını silmez
    (`:1897`); `form_id` yeniden kullanıldığında eski sorular yeni formda
    görünebilir.
12. **Not POST doğrulamasızlığı.** Ham `dict` gövde + doğrulanmamış zorunlu
    anahtarlar (`:1712-1721`): eksik alanda `KeyError` → ham 500. `NoteCreate`
    modeli tanımlı ama ölü koddur (`:1696-1699`); aynı şekilde `FormQuestion`
    kullanılmaz (`:1803-1804`).
13. **Manuel kurulum doğrulamasızlığı.** `ManualVoiceSetup` ID'lerinin
    varlığını/tipini kontrol etmez (`:1452-1457`); yanlış ID kaydedilirse bot
    sessizce çalışmaz.
14. **Dashboard logout eksikliği.** Yalnızca access token silinir
    (`MainSidebar.jsx:23-26`); refresh token kalır, interceptor sessizce
    oturumu geri açabilir.
15. **Muaf yol listesinde olmayan route'lar.** `/` ve `/health` muaf listede
    ama route tanımlı değil (`:134-141`); health-check beklentisi olan bir
    deploy bu yollarda 404 alır (yalnızca rate-limit'ten muaf demek).

---

## 9. Sık değişiklikler için adım adım rehber

### 9.1 Yeni bir okuma route'u ekleme (guild kapsamlı)

1. Handler'ı ilgili bölümün altına yazın; imzaya
   `_: dict = Depends(verify_guild_access)` ekleyin (`guild_id: str` path
   parametresini handler parametrelerine ilk sıraya koyun — FastAPI bunu
   path'ten çözer, ör. `:902`).
2. DB için `conn = await get_db_connection()` alın; kontrolü
   **`if conn and conn.conn:`** ile yapın (Bölüm 8.6'ya dikkat), `finally`'de
   `await conn.close()` çağırın.
3. Sorguda `?` placeholder kullanın; çeviri (`core/database.py:259`) Oracle
   bind'ine (`:1`) çevirir. Yeni kolon tablosu botla paylaşılıyorsa şema
   değişikliğini de `core/` tarafında yapın.
4. Dönüş anahtarlarını mevcut route'larla aynı kalıpta tutun:
   `{"guild_id":..., "<veri>":[...]}` (logs/channels kalıbı, `:1174,1210`).
   Hata durumunda kalıbı bilinçli seçin: sessiz boş veri mi (okuma kalıbı),
   HTTP hatası mı? (Bölüm 5.4)
5. Dashboard'da çağırın: `axios.get(\`${API_BASE_URL}/...\`)` — interceptor
   tokenı otomatik ekler (`config.js:25-34`). `401`'de refresh zinciri
   çalışır; handler tarafında ek iş gerekmez.

### 9.2 Yeni bir yazma route'u ekleme

1. Bölüm 9.1'deki 1-3 adımlarını `verify_write_access` ile tekrarlayın.
2. Gövde için Pydantic modeli tanımlayın (`BaseModel`, ör. `:1469-1471`); alan
   adlarını DB kolonlarıyla hizalayın. Kolon adı kullanıcı girdisinden
   geliyorsa mutlaka whitelist'e alın (`TOGGLE_COLUMNS`/`CHANNEL_COLUMNS`
   kalıbı, `:364-376,1629-1630`).
3. Upsert'te `ON CONFLICT(...) DO UPDATE SET ...` kalıbını kullanın
   (`:1790-1794`, `:2100-2104`); her yazmadan sonra `commit` unutmayın.
4. DB yoksa `500` + genel mesajla `HTTPException` fırlatın (ör. `:1787-1788`);
   `{"error": str(e)}` kalıbını yeni kodda kullanmayın (kalan örnekler
   Bölüm 8.4'tedir).
5. Botun işlemesi gereken bir eylemse route Discord'u doğrudan çağırmak yerine
   kuyruğa yazsın (`pending_actions` `:2066-2068`, `web_actions` `:1908-1911`
   kalıpları); bot tarafındaki işleyiciyi ayrıca ekleyin.

### 9.3 Yeni bir toggle/ayar kolonu ekleme

1. Kolon adını `TOGGLE_COLUMNS` (`:369-376`) veya `CHANNEL_COLUMNS`
   (`:364-376`) listesine ekleyin — bu listeler hem GET'in okuduğu alanları
   hem POST'un kabul ettiği değerleri belirler.
2. Bot tarafında aynı kolonun tablo tanımını (`db_log_settings` /
   `log_settings`) güncellediğinizi doğrulayın; API tarafında DDL yoktur
   (şema `shared_db.init` / bot'a aittir, `:545-546`).
3. Dashboard `SettingsPage` bu listeleri API yanıtından dinamik okuduğu için
   istemci değişikliği gerekmez; sabit liste varsa güncelleyin.

### 9.4 Yeni bir panel yetkisi / RBAC değişikliği

1. Okuma/yazma ayrımı `panel_access_controls` tablosundadır; kullanıcı bazlı
   kayıt rol bazlıdan önce gelir (`:318-335`). Yeni seviye eklemek
   `verify_write_access`/`verify_owner_access` kapılarını ve
   `PanelAuthUpdate` doğrulamasını (`:2091-2094`) birlikte değiştirir.
2. Owner-only route eklerken `verify_owner_access` kullanın
   (`:358-361`); `verify_guild_access` tek başına yetmez — permission alanı
   payload'a `verify_guild_access` içinde yazılır.

### 9.5 CORS origin ekleme / prod sıkılaştırma

1. Prod'da `CORS_ORIGINS` ortam değişkenini virgülle ayrık origin listesiyle
   set edin; boş bırakırsanız varsayılan liste (localhost dahil) aktif kalır
   (`:82-107`). Origin çözümlemesi modül yüklenişinde bir kez olur (`:115`) —
   değişikliğin etkisi için süreç restart gerekir.
2. Reverse proxy arkasında `TRUST_PROXY_HEADERS=1` set edin; aksi hâlde
   rate-limit ve istemci IP'si proxy IP'sini görür (`:146-167`). Başlığı
   yalnızca istemci→proxy arası güvenilirse açın.

### 9.6 Discord OAuth yapılandırması değişikliği

1. `DISCORD_CLIENT_ID/SECRET/REDIRECT_URI` değerlerini güncelleyin
   (`:223-225`). Callback gövdedeki `redirect_uri` yoksa modül değeri
   kullanılır (`:733`); dashboard `CallbackPage`'in gönderdiği değerle
   Discord uygulamasındaki kayıt birebir aynı olmalıdır.
2. Yeni scope gerekirse Discord tarafında izin verilip verilmediğini
   callback'in `/users/@me` ve `/users/@me/guilds` çağrılarında doğrulayın —
   ikisi de başarısızsa callback `400` döner ve sayfa hata gösterir
   (`:780-794`).

### 9.7 Token ömrü / refresh davranışı değiştirme

1. Access ömrü: callback `expires_delta` (`:799-808`) ve refresh
   (`:848-860`) — ikisini aynı anda değiştirin.
2. Refresh ömrü: `REFRESH_TOKEN_TTL` tek yerdir (`:231`); kasa kaydı da bu
   süreyle budanır (`:250-252`). Süreyi uzatırsanız Discord tokenının kendi
   ömrünün de yetmesi gerekir; refresh endpoint'i her seferinde Discord'u
   yeniden sorgular ve `401`'e düşürür (`:834-842`).
3. Dashboard tarafı tek retry yapar (`config.js:43-44`); eşzamanlı 401'lerde
   ikinci refresh çağrısı ayrıca yarışabilir — kilit eklemek isterseniz
   orasıdır.

---

## 10. Hızlı referans: hangi dosyaya bakmalı?

| Konu | Dosya |
| --- | --- |
| Route'lar, auth, CORS, rate-limit | `web/api/main.py` (bu dokümanın tamamı) |
| SQL lehçe çevirisi, havuz, şema | `core/database.py` (`Database:162`, `init:181`, `_translate_query:259`) |
| Dashboard base URL + token interceptor'ları | `web/dashboard/src/config.js:14-79` |
| OAuth callback sayfası | `web/dashboard/src/pages/CallbackPage.jsx:34-47` |
| Banner yükleme sayfası | `web/dashboard/src/pages/BannerUpload.jsx:268-277` |
| Bot token üretimi (upload token) | Bot tarafı `core/` (bu doküman kapsamı dışı) |
