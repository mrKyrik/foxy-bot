# Walkthrough — P1-6: Discord access tokeni refresh JWT payloadindan cikarildi

Tarih: 2026-12-11 · Kapsam: analysis-2026-12-11.md P1-6 · Dal: night/p1-discord-token
Push/deploy yok (yerel commit).

## Degisiklik oncesi etki analizi

- **JWT uretimi:** `web/api/main.py` callback (`POST /api/auth/discord/callback`, eski :623-631)
  refresh payload'ina `discord_access_token` (Discord OAuth access tokeni) gomuyordu; 7 gunluk
  refresh JWT `localStorage`'da (`CallbackPage.jsx:41-44`, `config.js:42-50`) decode
  edilmeden (opaque) saklaniyordu. Imza var, sifreleme yok: payload istemcide okunabilir.
- **JWT tuketimi:** `/api/auth/refresh` (eski :645) tokeni payload'dan alip
  `users/@me` + `guilds` cekiyor, yeni access JWT'nin `allowed_guilds/owned_guilds/guilds_data`
  alanlarini bundan uretiyordu; token yeni refresh JWT'ye aynen tasiniyordu (eski :684).
- **Frontend:** claim hic okunmuyor/decode edilmiyor (grep: 0 sonuc); Discord'a dogrudan
  cagri yok, bot token'li `/discord-*` endpointleri kullanici tokenina bagimli degil.
- **String-adi dispatch:** token claim'lerine bagli `getattr` dispatch yok
  (`Commands/fun.py:63`, `utils.py:264` JWT disinda). `discord_access_token` tum repoda
  sadece 3 satirda (yazma x2, okuma x1).
- **Test:** refresh/login testi yoktu; mevcut `tests/test_api_endpoints.py` access
  payload'ini elle kuruyor, bu degisiklikten etkilenmiyor (claim rename yok).

## Uygulanan semasiz adim

DB semasi degistirilmedi. Discord tokeni artik sunucu bellekteki kasada `sid`
(refresh JWT'deki rastgele oturum kimligi) anahtariyla tutuluyor
(`web/api/main.py`: `_discord_token_store`, `_issue_refresh_token`, `_resolve_discord_token`).

- Yeni refresh JWT payload'i: `{type, user_id, sid, exp}` — Discord tokeni yok.
- `/auth/refresh`: token kasadan `sid` ile cozulur; rotation'da ayni `sid` kalir, kasa
  kaydi yeni 7 gunluk exp ile guncellenir (davranis eskisiyle ayni).
- **Legacy gecis:** deploy oncesi uretilmis (claim'li) refresh tokenlar ilk refresh'te
  okunur, token kasaya tasinir ve claim bir daha yazilmaz. Bu okuma, son eski tokenin
  exp'i dolana kadar (en gec 7 gun) kalmali, sonra kaldirilmalidir.
- Kisitlar: process restart'ta kasa kaybolur → claim'siz refresh 401 doner, kullanici
  yeniden giris yapar (frontend zaten oturumu dusurup login'e atiyor). Tek-process
  varsayimi; coklu worker'da paylasilan saklama gerekir (asagidaki takip onerisi).

## Degisiklik sonrasi etki / dogrulama

- Yeni testler `tests/test_refresh_token_store.py` (6 test): payload'da claim yok,
  kasadan cozum, rotation'da sid korunmasi, legacy migrasyon, bilinmeyen sid → None,
  suresi dolmus kayit donmez. Hepsi gecti.
- Endpoint smoke: kasasi bosaltip (restart simulasyonu) claim'siz refresh → 401
  "Discord token eksik" (kirginluk yok, temiz dusus); garbage token → 401.
- `py_compile` + `web.api.main` import smoke OK (46 route).
- Mevcut `tests/test_api_endpoints.py` bu ortamda kosulamiyor: Oracle wallet yok
  (`tnsnames.ora` FileNotFoundError) — temiz agacta da ayni 4 hata (onceden var,
  bu degisiklikle ilgisiz).
- Frontend degisikligi gerekmedi: tokenlar opaque tasiniyor.

## Takip tasarim onerisi (ayri kart, sema karari gerekir)

Kisa omurlu dogru cozum semali: sunucu tarafi oturum tablosu.

1. Tablo: `web_sessions(sid PK, user_id, discord_access_token_encrypted, expires_at, created_at)`
   — token sifreli (JWT_SECRET'tan turetilmis anahtar), refresh JWT sadece `sid` tasir.
2. Istek OAuth'ta `refresh_token` da alinip (Discord tokeni her 7 gunde bir yenilenir)
   sunucuda saklanir; refresh'te Discord tokeni yenilenir, users/@me cagrisi onunla yapilir.
3. Refresh token `HttpOnly; Secure; SameSite=Lax` cookie ile tasinir, localStorage'dan
   kaldirilir (XSS ile calinamaz); access token kisa omurlu memory'de kalir.
4. Logout'ta sunucu kaydi silinir; legacy claim okumasi kaldirilir; coklu worker destegi
   DB ile dogal gelir (restart'ta oturum dusmez).
