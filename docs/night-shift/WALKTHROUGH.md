# Night shift walkthrough — t_fc1c882e web/api ham hata sizintisi

Branch: `night/webapi-error-leak` (push yok)

## On etki analizi (degisiklik oncesi)

- `web/api/main.py` tarandi: sizintilar callback :578 (`err_text` Discord hata
  govdesi) + :581 (`str(e)` baglanti hatasi), refresh :693 (`str(e)` —
  jwt/aiohttp detaylari), upload-banner :2009 (`str(e)` — Pillow/OS mesajlari,
  yol sizabilir), voice kick :1228 (`kick_res.text`). Diger sabit detail'lere
  dokunulmadi (orn. :1933 kullanici renk kodu echosu exception sizintisi degil).
- Tuketici taramasi (ana tarama + bagimsiz read-only sub-agent, cift dogrulama):
  - CallbackPage.jsx:50 `err.response?.data?.detail`'i basar; metin eslemesi yok.
  - BannerUpload.jsx:278-279 `res.ok`'a bakar, hata halinde `data.detail` basar.
  - config.js:46 refresh interceptor yalniz `status === 401`'e bakar, detail okumaz.
  - RoomAdminPanel.jsx:57-67 kick'te `data.success` truthiness + `data.error` basar.
  - Handler isimleri (`discord_callback`, `refresh_token_endpoint`,
    `upload_banner`, `kick_voice_room_user`) repo'da baska yerde gecmiyor;
    getattr/dispatch/kayit tablosu yok (tek getattr :735 baglantisiz).
- Sonuc: status kodlari (400/401) ve `{detail}`/`{error}` sekli korunursa
  kirilma yok; tek fark kullaniciya giden metnin jeneriklesmesi.

## Degisiklik (web/api/main.py yalniz)

- `import logging` + `logger = logging.getLogger(__name__)` eklendi.
- Callback: Discord hata govdesi ve baglanti exception'i `logger.error`/
  `logger.exception` ile yalniz sunucu loguna; detail sabit
  "Discord yetkilendirme hatası. Lütfen tekrar deneyin." (400).
  `except HTTPException: raise` onceligi eklendi (ic HTTPException artik
  dis except tarafindan cevrilmiyor).
- Refresh: disa `except HTTPException: raise` eklendi — ic 401'ler
  ("Geçersiz token tipi.", "Discord token eksik.", "Discord oturumu düşmüş.",
  "Discord sunucuları alınamadı.") detayiyla korunur. Diger exception'lar
  `logger.exception` + sabit detail (401, str(e) yok).
- Upload-banner: Pillow/OS exception'i `logger.exception` (user_id ile);
  detail sabit jenerik metin (400). Mevcut `except HTTPException: raise`
  korundu.
- Voice kick (istege bagli komsu): `kick_res.text`/status artik yalniz
  `logger.error`; response `{error}` sabit jenerik metin (HTTP 200 dict
  sekli ayni).

## Sonrasi etki analizi + dogrulama

- `git diff` gozden gecirildi: yalniz yukaridaki 4 bolge + logging; baska
  detail/status degismedi. Post-scan: degisen bolgelerde `str(e)`/`err_text`/
  `res.text` detail sizintisi kalmadi (kalan tek f-string detail :1933 renk
  kodu echosu, kapsam disi).
- Yeni test `tests/test_webapi_error_leak.py` (7 test, mock aiohttp/PIL/JWT/DB):
  callback hata govdesi + baglanti hatasi detail'de yok; refresh ic
  HTTPException'lar korunur, gecersiz JWT'de jenerik 401; banner bozuk PNG'de
  PIL metni/yol yok; voice kick'te Discord govdesi yok.
  Sonuc: `Ran 7 tests ... OK` (JWT_SECRET test env ile).
- Smoke: `python -m py_compile web/api/main.py` OK; app import + route listesi
  4 endpoint'i de dogruluyor.
- Mevcut `tests/test_api_endpoints.py` calistirilamadi: setUpClass Oracle
  wallet (`core/wallet/tnsnames.ora` worktree'de yok) nedeniyle baslamadan
  dusuyor — degisiklikle ilgisiz, onceden var olan ortam sorunu (DB init asamasinda).

## Kalan risk

- Callback icindeki user/guilds fetch'lerinin `except Exception` bloklari
  (:598/:607) kendi HTTPException'larini yutuyor ama sabit 400 detail
  donuyorlar (sizinti yok); kart kapsami disi oldugu icin dokunulmadi.
- Jenerik metinler daha az tanilayici; hata detayi sunucu logunda
  (`logger.exception`) izlenebilir.
