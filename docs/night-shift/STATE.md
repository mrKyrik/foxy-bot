# STATE — night-shift kayitlari

## P1-6: Discord access tokeni refresh JWT payloadindan cikarildi (2026-12-11)

- Dal: `night/p1-discord-token` · Durum: yerel commit, push/deploy yok.
- Yapilan: `web/api/main.py` — Discord tokeni artik refresh JWT payload'inda degil,
  sunucu bellek kasada `sid` ile tutuluyor (`_issue_refresh_token`/`_resolve_discord_token`).
  Eski claim'li tokenlar bir kez okunup kasaya tasinir (legacy gecis, en gec 7 gun kalmali).
- Test: `tests/test_refresh_token_store.py` 6/6 gecti; import/py_compile smoke OK;
  endpoint smoke (kasa bosken refresh → 401) OK. `test_api_endpoints.py` Oracle wallet
  olmadigi icin kosulamiyor (onceden var).
- Detay/etki analizi: docs/night-shift/WALKTHROUGH.md (P1-6 bolumu).
- Acik takip: kalici cozum DB oturum tablosu (`web_sessions`, sifreli token + OAuth
  refresh_token saklama) + HttpOnly cookie — sema karari gerektirdigi icin bu kartta
  uygulanmadi, ayri kart olarak acildi.
