# Silinmis kanal adi kalici olsun — walkthrough (2026-12-11)

Kullanicinin istegi: panelde silinmis kanal `Silinmis kanal (<kanal adi>)`
olarak gorunsun; kanal silinse bile adi DB'de tutulsun.

## Etki analizi — channel_cache okuyuculari/yazarlari

| Nokta | Durum |
|---|---|
| `main.py` on_guild_channel_delete | ONCE: hard `DELETE`. `night/channel-soft-delete` (4ee705d) cherry-pick ile alindi (6ca5dc5): `deleted_at=SYSTIMESTAMP`, idempotent |
| `Events/server.py:75` listener | `mark_channel_deleted()` — zaten soft-delete |
| `core/database.py` bulk_sync (:395) | Zaten soft-delete; update_channel_cache MERGE `deleted_at=NULL` ile geri getirir (re-add) |
| `core/database.py:309` tekli log insert | details'e `channel_name` snapshot'i gomuyordu |
| `core/database.py` bulk log (voice yolu) | BOSTUK -> ayni snapshot eklendi |
| API log JOIN (:906) | `deleted_at` filtresi yok (dogru), ama isim yoksa bos donuyordu |
| API aktif kanal listesi (:991) | `deleted_at IS NULL` — soft-delete satirlari gizler, korundu |
| API startup + bot init | `deleted_at` kolonu idempotent ekleniyor (sema degisikligi yok) |

## Degisiklikler

1. **Bot** (cherry-pick 6ca5dc5): kanal silmede satir silinmez, `deleted_at`
   isaretlenir; ayni kanal geri gelirse MERGE kolonu NULL'a dondurur.
2. **API** (`web/api/main.py`, logs endpoint):
   - `channel_deleted` bayragi: `c.deleted_at IS NOT NULL` -> 1 (admin_events
     kolunda da `t_c` uzerinden).
   - COALESCE semantiği: cache adi bos ise details snapshot'indaki
     `channel_name` kullanilir; cache satiri gercekten yoksa
     (`channel_cache_missing`) ve snapshot adi varsa kanal silinmis sayilir.
     Satir var ama adi bos ise aktif sayilir (yanlis etiket yok).
   - `deleted_at` kolonu olmayan eski semada her iki sorgu da bayraksiz
     legacy surume duser (mevcut get_channels deseni).
3. **Panel**: paylasilan `web/dashboard/src/utils/channelLabel.js`
   (`channelDisplayLabel`, `resolveChannelName`). Voice ve Message
   sayfalari bayragi propagates eder; adi bilinen silinmis kanal
   `Silinmis kanal (<ad>)`, ad hicbir yerde yoksa `Bilinmeyen Kanal`.
   Message sayfasinda aktif kanallar `# <ad>` on ekini korur.

## Kapsam disi (bilinen, bu isin kapsami degil)

- `LogSystemLayout` filtre etiketleri, `TicketLogPage`/`InviteLogPage`
  gruplama ve `DiscordMention` cozumlemesi silinmis kanal etiketini
  kullanmiyor (bagimsiz inceleme notu).
- `global_stats` guild sayimi `deleted_at` filtresiiz (onceden de oyle).

## Dogrulama

- `pytest tests/test_channel_soft_delete.py tests/test_deleted_channel_name.py` — 11 gecti
- `node --test web/dashboard/src/utils/channelLabel.test.mjs` — 4/4 gecti
- `npm run build` (web/dashboard) — basarili, bundle'da etiketler mevcut
- `python -m py_compile main.py core/database.py web/api/main.py` — temiz
- Tam `pytest tests/` kosumu: `test_api_endpoints.py` koleksiyonu
  `JWT_SECRET` env'i yoklugunda, `test_backend_oracle.py` canli Oracle
  gerektirdiginden kosulamiyor (bu degisiklikten once de boyle).
- Bagimsiz sub-agent incelemesi: 2 bloklayici buldu (admin legacy fallback,
  snapshot çıkarımının satır yokluğuna dayanması) — ikisi de duzeltildi.
