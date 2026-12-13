# P1-6 takip tasarımı — kalıcı `web_sessions` tablosu + HttpOnly refresh cookie

Durum: **UYGULANDI (2026-12-12, şema onayı sonrası)** — bkz. WALKTHROUGH kaydı.
Bu belgede önerilen hiçbir DDL bu kartta çalıştırılmadı; migration scriptini
insan/DBA koşar (`web/api/migrations/001_web_sessions.sql`).
Temel: P1-6 commit `fcd866a` (`night/p1-discord-token` dalı) — uygulama bu dalın
üzerine (merged hâliyle) yapılacak; bu worktree'nin tabanı `d101629` olup P1-6'yı içermez.

## Mevcut durum (fcd866a sonrası)

- Discord access token refresh JWT payload'ında yok; sunucu bellek kasada
  `_discord_token_store[sid]` tutuluyor (`web/api/main.py`, P1-6). Kısıtlar:
  restart'ta kayıp (401 → yeniden giriş), tek-process.
- Legacy claim okuması (`_resolve_discord_token` içindeki `discord_access_token`
  fallback'i) en geç P1-6 deploy'undan **7 gün sonra kaldırılmak zorunda**
  (son eski tokenin exp'i). Bu tasarımın uygulama zamanlaması bunu da kapatır.
- Callback (`POST /api/auth/discord/callback`) Discord cevabındaki
  `refresh_token` ve `expires_in` alanlarını **atıyor** — Discord authorization_code
  grant'i bunları her zaman döner (docs.discord.com/developers/topics/oauth2,
  Access Token Response: `expires_in: 604800`, `refresh_token` mevcut; offline
  scope gerekmez, mevcut `identify guilds` scope'u yeterli).
- Refresh token frontend'de `localStorage['kumiho_refresh_token']`
  (`web/dashboard/src/config.js:42-70`, `pages/CallbackPage.jsx:42-43`) — XSS ile çalınabilir.
- CORS: `allow_credentials=True`, explicit origin listesi var (`web/api/main.py:38-52`) — cookie için uygun.
- DB: Oracle Autonomous (`get_db_connection()` pool, `AsyncOracleConnection`).
  Repo'da migration framework'ü yok; tablolar mevcut şemada dışarıdan oluşturuluyor
  (örn. `panel_access_controls`). `cryptography` requirements.txt'de **yok**
  (yerel kurulu olabilir, beyanlı değil).

## Önerilen şema (Oracle) — ONAY BEKLİYOR

```sql
CREATE TABLE web_sessions (
    sid               VARCHAR2(64)  NOT NULL,           -- uuid4 hex (32); JWT'deki sid ile aynı değer
    user_id           VARCHAR2(32)  NOT NULL,           -- Discord snowflake (mevcut JWT user_id tipi)
    access_token_enc  VARCHAR2(1024) NOT NULL,          -- AES-256-GCM, base64(nonce||ct||tag), sürüm prefix'li
    refresh_token_enc VARCHAR2(1024),                    -- aynı biçimde; Discord refresh tokeni
    access_expires_at TIMESTAMP     NOT NULL,           -- callback/refresh cevabındaki expires_in'den
    expires_at        TIMESTAMP     NOT NULL,           -- refresh JWT exp'i ile aynı (7 gün)
    created_at        TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
    last_refreshed_at TIMESTAMP,
    CONSTRAINT pk_web_sessions PRIMARY KEY (sid)
);
CREATE INDEX ix_web_sessions_user ON web_sessions (user_id);
CREATE INDEX ix_web_sessions_exp  ON web_sessions (expires_at);
```

Notlar / insan kararına açık noktalar:

1. **Tip teyidi:** `user_id` mevcut tablolardaki tipiyle (`panel_access_controls.target_id`
   vb.) uyumlu olmalı — onay veren kişi mevcut şemadan teyit etmeli.
2. **Boyut:** Discord tokenları ~65-500 karakter; GCM+base64 şişmesiyle 1024 rahat.
   Uygulamada gerçek uzunluk loglanmadan (değer loglanmadan) doğrulanacak.
3. **FK yok:** kanonik users tablosuna bağımlılık yaratma; `user_id` index'i
   "tüm oturumları kapat" için yeterli.
4. **Migration şekli:** idempotent script (`web/api/migrations/001_web_sessions.sql`),
   `CREATE TABLE` hatası ORA-00955 (zaten var) yakalanarak ikinci kez koşulabilir yapılır.
   Script wallet/yetki gerektirdiği için **insan/DBA koşar**; uygulama kodu tabloyu
   kendiliğinden oluşturmaz (mevcut desenle tutarlı).
5. **Rollback:** `DROP TABLE web_sessions` — uygulama eski bellek-kasa yoluna döner,
   veri kaybı etkisi yalnızca aktif oturumların düşmesi.

## Şifreleme

- AES-256-GCM (`cryptography` paketi requirements'a eklenir), her kayıtta rastgele 96-bit nonce.
- Anahtar kararı (insan): **(a)** yeni env `TOKEN_ENCRYPTION_KEY` (base64 32 bayt) —
  önerilen; JWT_SECRET rotasyonundan bağımsız. **(b)** HKDF ile JWT_SECRET'tan türetme —
  env eklemez ama JWT_SECRET değişirse tüm oturumlar düşer ve iki güvenlik alanı coupled olur.
- Saklama biçimi: `v1:` prefix + base64 — ileride anahtar rotasyonu için sürüm alanı.
- DB sızarsa tokenlar anahtarsız çözülemez; JWT_SECRET/anahtar DB dışında (env'de).

## Akış tasarımı

1. **Callback:** Discord cevabından `access_token`, `refresh_token`, `expires_in` alınır →
   `web_sessions`'a MERGE (upsert; Oracle'da `ON CONFLICT` yok, kod zaten _translate_query ile
   çeviriyor ama yeni kodda MERGE kullanmak daha güvenli) → refresh JWT (`{type,user_id,sid,exp}`)
   **HttpOnly cookie** ile döner, response body'de `refresh_token` **kalmaz**
   (geçiş sürümünde bir süre body'de de dönebilir → bkz. geçiş planı).
2. **Cookie:** `kumiho_refresh=…; HttpOnly; Secure; SameSite=Lax; Path=/api/auth; Max-Age=604800`.
   Dev'de `http://localhost:5173 → :3001` same-site (port farkı site'ı değiştirmez);
   `Secure` localhost'ta modern tarayıcılarda kabul edilir. Prod aynı origin'de `/api`.
3. **Refresh (`POST /api/auth/refresh`):** token cookie'den (geçişte body'den de) okunur →
   JWT doğrulanır → satır `sid` ile çekilir, `expires_at` kontrol → Discord access token
   süresi dolduysa/yaklaşıyorsa `grant_type=refresh_token` ile yeni token çifti alınır →
   satır güncellenir (Discord yeni refresh_token döndürür, eskisi geçersizleşir;
   **aynı satırda atomik update**). Sonra mevcut users/@me + guilds akışı aynen.
   İki sekme yarışı: aynı sid'li eşzamanlı iki refresh'te ikincisi eski refresh_token
   kullanırsa Discord 401 dönebilir → satır `last_refreshed_at`/değer karşılaştırmalı
   koşullu UPDATE ile korunur; yarışta kaybeden taraf güncel satırı yeniden okuyup
   access tokeni oradan alır (detay uygulama testinde).
4. **Logout:** şu an endpoint yok (frontend sadece localStorage siliyor).
   Yeni `POST /api/auth/logout`: satır silinir + cookie `Max-Age=0` ile temizlenir.
5. **CSRF:** cookie'li POST, SameSite=Lax cross-site POST'u engeller ama subdomain
   senaryosu için savunma derinliği önerisi: /auth/refresh ve /logout'ta custom header
   şartı (örn. `X-Kumiho-Refresh: 1`) — preflight'sız cross-origin isteğe eklenemez.
   Karar insanda (bkz. açık sorular).
6. **Cleanup:** süresi dolmuş satırlar refresh yolunda fırsatçı silinir; ayrıca
   expires_at index'iyle tek satırlık periyodik temizlik scripti opsiyonel.

## Frontend etki

- `config.js`: `localStorage` refresh okuma/yazma kalkar; axios'a `withCredentials: true`
  (en az refresh/callback isteklerinde); 401 interceptor'ı cookie'li refresh'i dener,
  body'deki `refresh_token` artık beklenmez.
- `CallbackPage.jsx`: refresh_token localStorage yazımı kalkar.
- Access token akışı değişmez (kısa ömürlü, localStorage'da — kapsam dışı, ayrı iş).
- Geçiş: eski istemci (localStorage'dan body'li refresh gönderen) bir sürüm daha
  kabul edilirse kesinti yaşanmaz; öneri: **bir release boyunca** body yolu da açık,
  sonra kaldır. Legacy **claim** okuması bu tablonun devreye girdiği deploy'da kaldırılır
  (7 gün üst bound'undan erken — claim'li tokenlar zaten cookie/body yolundan bir kez
  geçip DB'ye taşınmış olur; taşınamayanlar yeniden giriş yapar, kabul edilebilir).

## Etki analizi özeti

- `web/api/main.py`: callback (OAuth cevabından 2 yeni alan), `/auth/refresh`
  (kasa → DB lookup + gerekirse Discord refresh grant'i), yeni `/auth/logout`,
  `_discord_token_store` ve legacy fallback kaldırılır. Diğer endpointler etkilenmez
  (access JWT biçimi aynı; verify_token/guild akışı dokunulmaz).
- `requirements.txt`: `cryptography` eklenir. `.env`: (onaylanırsa) `TOKEN_ENCRYPTION_KEY`
  — **bu kartta .env'e dokunulmadı**, insan ekler.
- Dashboard: `config.js`, `CallbackPage.jsx` (LoginPage scope değişikliği **gerekmez**).
- Testler: bkz. plan. Mevcut `test_api_endpoints.py` Oracle wallet yokluğunda zaten koşulamıyor (önceden var).

## Uygulama test planı (onay sonrası)

1. Şifreleme roundtrip + yanlış anahtar/sürüm prefix reddi (birim test).
2. `_resolve_discord_token` yerine DB repository fonksiyonları — sahte (mock) connection
   ile: upsert, expiry, koşullu update yarışı, bilinmeyen sid → None.
3. Endpoint smoke (TestClient, DB katmanı monkeypatch): callback Set-Cookie
   `HttpOnly; Secure; SameSite=Lax` ve body'de refresh_token yok; refresh cookie-only
   çalışır; logout satırı siler; süresi dolmuş satır 401.
4. Wallet'lı ortamda gerçek Oracle entegrasyon testi (CI'da yoksa manuel koşu notu).
5. py_compile + import smoke; P1-6'nın 6 testi yeni arayüze uyarlanır.

## Açık kararlar (insan onayı gerekenler)

1. Şema yukarıdaki gibi mi? (özellikle `user_id` tipi, kolon adları, index'ler)
2. Şifreleme anahtarı: (a) yeni `TOKEN_ENCRYPTION_KEY` env'i mi, (b) JWT_SECRET'tan HKDF türetme mi?
3. Migration scriptini kim, hangi ortamda koşacak? (insan/DBA; bu kart SSH/deploy yapmaz)
4. CSRF için custom header şartı isteniyor mu, yoksa SameSite=Lax yeterli mi?
5. Body'deki `refresh_token` bir release boyunca geriye-uyumlu bırakılsın mı, yoksa
   cookie-only keskin geçiş mi? (keskin geçiş = eski istemciler bir kez yeniden giriş yapar)
6. Logout endpoint'i bu kartın kapsamında mı? (öneri: evet, aynı PR)
