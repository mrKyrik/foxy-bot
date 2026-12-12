# Web Panel Geliştirici Rehberi — `web/dashboard`

**Tarih ve saat: 2026-12-11 12:10 (Asia/Istanbul)**

> Bu doküman `web/dashboard` altındaki kodun tamamı okunarak yazılmıştır. Her iddia
> `dosya:satır` referansıyla verilmiştir. Kod değiştirilmemiştir; "çalışıyor / eksik"
> hükümleri statik kanıta dayanır (route/import varlığı, backend karşılığı, test dosyası),
> canlı istek/build kanıtı değildir — ilgili yerlerde ayrıca belirtilmiştir.
> Yollar `web/dashboard/` altını gösterir; kısaltmalar: `P:` = `src/pages/`,
> `C:` = `src/components/`, `L:` = `src/layouts/`, `U:` = `src/utils/`.

---

## 1. Mimari özet

- **Yığın:** React 19.2 + Vite 5.4, React Router v7 (`react-router-dom`), axios 1.18,
  framer-motion, lucide-react, react-cropper/cropperjs (`package.json:22-36`).
  Build/dev/lint komutları: `dev`, `build`, `lint`, `preview` (`package.json:9-14`).
- **Giriş zinciri:** `index.html:18-19` (`#root` + module script) → `src/main.jsx:6,8-11`
  (`StrictMode > BrowserRouter > App`, `index.css` + `bklit.css` importları `:4-5`) →
  `src/App.jsx:21-54`.
- **Kök konfigürasyon:** `vite.config.js` — `@vitejs/plugin-react` + `@tailwindcss/vite`,
  `@` → `./src` alias'ı, dev server `allowedHosts: true`. `eslint.config.js` — js recommended +
  react-hooks + react-refresh, `dist` ve `.oil-ui` ignore.
- **Routing:** Token varlığına göre iki ağaç (`App.jsx:24-53`). Token yoksa yalnızca
  `/upload/:token`, `/auth/callback` ve yıldız (Login) render edilir (`:27-29`); varsa
  `GuildProvider` sarmalı (`:35`) içinde `/` (MainLayout), `/commands`, `/forms`, `/auth`,
  `/logs/*` (LogSystemLayout) açılır (`:40-50`). Route-guard yoktur; koruma token varlığı +
  `config.js` interceptor'ının 401/403'teki hard redirect'idir (`config.js:61-76`).
- **Durum:** Redux/Zustand yok. Global durum tek Context: `GuildContext`
  (`guilds`, `activeGuildId`, `guildPermission`, `channelMap`, `roleMap`).
  Log sayfalarının verisi ve zaman/tag durumu `LogSystemLayout`'da yaşar, sayfalara prop geçer;
  sayfaların hiçbiri kendi log isteğini yapmaz.
- **HTTP:** Tek axios singleton'ı `src/config.js`'te kurulur: 10 sn timeout (`:14`),
  request interceptor her isteğe `Bearer kumiho_token` ekler (`:25-34`), response interceptor
  401'de `POST /auth/refresh` ile tek seferlik retry yapar (`:37-79`). İstisnalar:
  `RoomAdminPanel.jsx` ham `fetch` kullanır (Bearer'ı elle ekler, `:24-78`),
  `BannerUpload.jsx:277` token'sız public `fetch` kullanır.
- **Veri katman ayrımı kuralı:** Backend karşılığı `web/api/main.py` içindedir; bu rehberde
  frontend çağrıları listelenirken gerekli görülen yerlerde backend satırı da verilmiştir.

## 2. Veri akış şeması (metin)

```
Kimlik doğrulama:
LoginPage.handleLogin (P/LoginPage.jsx:43-66)
  -> PKCE verifier/challenge + randomUUID state -> sessionStorage (pkce_verifier, oauth_state)
  -> discord.com/api/oauth2/authorize (scope=identify guilds, S256) -> tarayıcı yönlendirmesi
CallbackPage effect (P/CallbackPage.jsx:13-56)
  -> POST {API_BASE_URL}/auth/discord/callback {code, redirect_uri, code_verifier}
  -> localStorage: kumiho_token (+ kumiho_refresh_token) -> window.location.href='/'
App.jsx:22 ilk render'da kumiho_token'ı okur -> token varsa GuildProvider + ana route'lar

Guild bağlamı (GuildContext.jsx):
  GET /guilds (:18) -> guilds[]; kayıtsızsa ilk guild aktif + localStorage kumiho_active_guild (:21-24)
  GET /stats/{activeGuildId} (:35) -> guildPermission ('read' varsayılanı, :37, hata da :41)
  GET /channels/{id} (:52) -> channelMap {id->name}; GET /roles/{id} (:64) -> roleMap {id->name}
  changeGuild(id) (:79-82) -> state + storage; tüketiciler effect'leri yeniden çalıştırır

Log akışı (asıl iş):
LogSystemLayout.fetchData (L/LogSystemLayout.jsx:49-118)
  GET /logs/{activeGuildId}?start_time=&end_time= (:61-62)
  -> imza dedupe (uzunluk+ilk/son id, :65-70) -> setLogs + l.ts mutasyonu (:86)
  -> availableTags türetimi :85-112 (kullanıcı/admin/rol/kanal/kategori map'leri)
  -> aynı prop paketi her log sayfasına: {logs, viewWindow, setViewWindow, globalRange,
     selectedTags, onUserClick} (:188-197)
Her log sayfası:
  useLogFilter(logs, {typeFilter, eventMatcher, selectedEvents, selectedTags, reducer}) (U/useLogFilter.js:4-10)
  -> reducer ile rows/segments -> LogGanttChart {rows, config, viewWindow, links?}
  -> satır label tıklaması -> onLabelClick -> LogSystemLayout.onUserClick
  -> UserLookPanel modalı (L/LogSystemLayout.jsx:211-217)

Yazma akışları (hepsi axios, header'ı config.js interceptor'ı ekler):
  CommandManagementPage -> POST /commands/{guild}, /commands/category/{guild}, .../roles
  FormManagementPage    -> POST/PUT/DELETE /forms/{guild}[/{id}], POST .../summon
  SettingsPage          -> POST /settings/{guild}, /channel-setting/{guild},
                           /settings/oda-kurulum..., /settings/tickets/{guild}
  PanelAuthPage         -> POST/DELETE /panel_auth/{guild}[/{targetId}]
  UserLookPanel         -> POST /notes/{guild}, DELETE /notes/{guild}/{noteId},
                           POST /actions/{guild}
  RoomAdminPanel (fetch)-> GET/DELETE /voice_rooms/{channelId}, POST .../kick/{userId}
  RoomSettingsModal     -> GET/PATCH /voice_settings/{userId}
  BannerUpload (fetch)  -> POST /upload-banner (FormData, token'lı, public)
```

## 3. Çekirdek dosyalar

### `src/main.jsx` (14 satır)
Fonksiyon sınıfı yoktur. `#root`'a render eder (`:8`), `index.css` + `bklit.css` import eder
(`:4-5`), `App`'i `StrictMode > BrowserRouter` ile sarar (`:9-13`). Çağıran: `index.html:19`.
Ağ çağrısı yok. Not: `StrictMode` dev'de effect'leri çift çalıştırır — CallbackPage'de çift POST
riski olarak döner (`P/CallbackPage.jsx:13-56`, guard yok).

### `src/App.jsx` (56 satır) — `App()` `:21-54`, propsuz, JSX döner
- Kim çağırır: sadece `main.jsx:6`.
- `authToken` ilk render'da `localStorage.kumiho_token`'dan okunur (`:22`); tek yazan
  `MainSidebar.handleLogout`'tır (`C/MainSidebar.jsx:23-25`, zincir: `App.jsx:39` →
  `L/MainLayout.jsx:10`). Süresinin dolup dolmadığı burada denetlenmez.
- Token'sız dal (`:24-32`): `/upload/:token` → BannerUpload (`:27`), `/auth/callback` →
  CallbackPage (`:28`), `*` → LoginPage (`:29`).
- Token'lı dal (`:34-53`): `GuildProvider` sarmalı (`:35`); `/upload/:token` yine açık (`:37`);
  `/` altında MainLayout + index OverviewPage (`:40`), `commands` (`:41`), `forms` (`:42`),
  `auth` (`:43`); `/logs/*` → LogSystemLayout (`:47`); `*` → `Navigate /` (`:50`).
- Ağ çağrısı yok. Durum: çalışıyor (statik).

### `src/config.js` (79 satır) — yan etkili modül, fonksiyon export etmez
- `API_BASE_URL` (`:19-22`): `VITE_API_BASE_URL` > localhost ise `http://<host>:3001/api` >
  üretimde same-origin `/api`. Eski sabit `GUILD_ID` comment-out (`:9`).
- `axios.defaults.timeout = 10000` (`:14`).
- Request interceptor (`:25-34`): her isteğe `Authorization: Bearer <kumiho_token>` (`:27-29`).
- Response interceptor (`:37-79`): 401 ve `_retry` yoksa `POST /auth/refresh {refresh_token}`
  (`:49`); yeni tokenları yazar (`:51-54`), orijinal isteği yeni header'la tekrarlar (`:56-57`);
  refresh fail → 3 key sil + `/`'a hard redirect (`:61-65`); refresh token yoksa veya 403 →
  aynı temizlik+redirect (`:71-76`).
- Bu dosyayı side-effect için import edenler: `GuildContext.jsx:3`,
  `L/LogSystemLayout.jsx:23`, `P/{LoginPage:3, CallbackPage:4, OverviewPage:7,
  PanelAuthPage:6, BannerUpload:7, CommandManagementPage:5, FormManagementPage:6,
  SettingsPage:6}`, `C/{RoomAdminPanel:4, RoomSettingsModal:6, SettingsModal:4,
  UserLookPanel:7}`.
- **Risk:** relative path'li axios çağrıları bu base'i kullanmaz; bu paneldeki tüm çağrılar
  `${API_BASE_URL}/...` biçimindedir (aşağıdaki API tablosu). Refresh isteği de aynı
  interceptor'lardan geçtiği için `_retry` bayrağı yalnız orijinal istekte (`:44`) — refresh'in
  401'i ikinci bir denemeyi tetikleyebilir, `catch` (`:59`) keser ama çift temizlik/redirect
  yan etkisi olabilir (`:61-65` + `:71-76`). `error.config` yoksa `originalRequest._retry`
  (`:43`) throw edebilir.

### `src/GuildContext.jsx` (89 satır)
- Export: `GuildContext = createContext()` (`:6`, **default value yok** — Provider dışında
  `useContext` destructure eden çöker), `GuildProvider({children})` (`:8-89`) →
  value `{guilds, activeGuildId, changeGuild, guildPermission, channelMap, roleMap}` (`:85`).
- State: `guilds[]`, `activeGuildId` (localStorage `kumiho_active_guild`, `:10`),
  `guildPermission='read'` (`:11`), `channelMap/roleMap` (`:12-13`).
- `fetchGuilds` (effect, `:16-29`): `GET /guilds` (`:18`); liste boş değilse set et, kayıtlı
  guild yoksa ilkini aktif yap+storage'a yaz (`:21-24`). Effect deps `[activeGuildId]` (`:31`)
  → aktif guild değişince guild listesi de tekrar çekilir (gereksiz refetch).
- Permission effect (`:33-44`): `GET /stats/{activeGuildId}` (`:35`) →
  `guild_permission || 'read'` (`:37`); hata → `'read'` (`:41`).
- İsim map'leri (`:47-77`): `GET /channels/{id}` (`:52`, `channel_id||id → channel_name||name`)
  ve `GET /roles/{id}` (`:64`); `cancelled` flag (`:49,76`); hatalar sessiz yutulur (`:62,74`).
- `changeGuild(id)` (`:79-82`): state+storage günceller, dönüş yok.
- Çağıran: `App.jsx:18,35`. Tüketiciler: `C/DiscordMention:5, C/MainSidebar:9,
  C/RoomSettingsModal:10, C/UserLookPanel:11, L/LogSystemLayout:27,
  P/CommandManagementPage:123, P/FormManagementPage:9, P/OverviewPage:45,
  P/PanelAuthPage:140, P/SettingsPage:167`.

### `src/layouts/MainLayout.jsx` (29 satır) — `MainLayout({setAuthToken})` `:5`
`MainSidebar` (`:10`, prop forward) + `motion.div` sarmalı içinde `Outlet` (`:13-22`,
key=`location.pathname`). Çağıran: `App.jsx:39`. Ağ yok.

### `src/layouts/LogSystemLayout.jsx` (222 satır) — `LogSystemLayout()` `:26`, propsuz
- Context: `activeGuildId` (`:27`). State: `logs[]` (`:30`), `fetchRange` (son 7 gün,
  `isLive:true, hours:168`, `:36-40`), `globalRange`/`viewWindow` (`:41-42`),
  `selectedTags` (`:44-45`), `selectedUserForLook` (`:33`).
- `fetchData()` (`:49-118`, parametresiz, state closure okur): canlı modda pencereyi
  `Date.now()-hours`'a kaydırır (`:54-57`); guild yoksa return (`:59`);
  **`GET /logs/{activeGuildId}?start_time=&end_time=`** (`:61-62`). İmza dedupe: aynı uzunluk +
  ilk/son id ise yalnız `setGlobalRange` güncelleyip çık (`:65-70`). Logları mutate eder
  `l.ts = l.timestamp` (`:86`); user/admin/role/channel/category map'lerinden `availableTags`
  üretir (`:85-112`, rol olayı `event_type.includes('role'|'rol')`, `:95`).
- Polling effect (`:120-159`): deps `[fetchRange, activeGuildId]`; canlı+sekme görünürse 10 sn
  `setInterval(fetchData)` (`:127-134`), `visibilitychange` ile dur/başla (`:143-158`).
- Render: `LogSidebar` (`:164`), header + `GlobalTimePicker` (`:180`, `/settings` ise gizli
  `:29,174`), iç `Routes` (`:185-199`): index+`*` → `ses` (`:186-187`),
  `ses/mesaj/mod/sunucu/uyari/ticket/basvuru/davet/rol/oda` sayfalarının hepsine aynı prop
  paketi (`:188-197`), `settings` → SettingsPage propsuz (`:198`); altta `TimelineMinimap`
  (`:204`); `UserLookPanel` modalı (`:211-217`).
- Çağıran: `App.jsx:47` (`/logs/*`).
- Not: `*` route'u spesifik rotalardan önce tanımlı (`:187`) ama React Router'da statik route
  splat'tan önceliklidir, çalışır. `fetchData` interval'a closure olarak girer.

## 4. Sayfalar

Ortak kural: Aksi belirtilmedikçe log sayfaları kendi axios/fetch'ini **yapmaz**; veri
`LogSystemLayout`'tan prop gelir. `CommandManagementPage`, `FormManagementPage`,
`SettingsPage`, `OverviewPage`, `PanelAuthPage` kendi isteklerini yapar; `BannerUpload`
ham `fetch` kullanır.

### `P/OverviewPage.jsx` (237 satır) — `OverviewPage()` `:44`, propsuz; route `/`
- `EVENT_TYPE_MAP` (`:10-42`): ~30 event_type → `{label, color, icon}`.
- Yardımcılar: `formatEventInfo(eventType)` (`:73-75`, bilinmeyen → `{label: eventType ||
  'Bilinmeyen İşlem'}`); `relativeTime(ts)` (`:78-90`, yoksa `'Bilinmiyor'`);
  `logRouteFor(eventType='')` (`:93-106`, prefix → `/logs/...`; `mod_msg` mesaj'a gider `:95`,
  `:104`'teki `BAN/mod_ban` kontrolü aynı hedefe gittiği için zararsız ölü dal).
- `fetchStats()` (`:49-59`): **`GET /stats/{activeGuildId}`** (`:52`) → `setStats(res.data)`;
  guild yoksa loading'i kapat (`:50`). Effect (`:61-69`): mount + guild değişimi + 10 sn interval.
  Buton manuel yenileme (`:124-129`).
- Render: 3 sayaç `total_warns/total_admin_actions/total_logs` (`:143-154`,
  `Number(...||0).toLocaleString('tr-TR')`); `recent_logs` (`:158-216`) `<a href={logRouteFor}>`
  (`:178-184`), `UserAvatar` (`:188`), ADMIN chip (`:198`), `relativeTime` (`:211`);
  boşsa DitherFox "Henüz kayıt yok" (`:218-224`).
- **Eksik kanıtı:** fetch hatasında `stats` null kalır ve UI her durumda "Defter açılıyor…"
  gösterir (`:226-232`) — hata durumu gösterilmez, sonsuz loading.
- Çağıran: `App.jsx:40`.

### `P/LoginPage.jsx` (123 satır) — `LoginPage()` `:8`, propsuz; token'sız `*`
- `generateCodeVerifier()` (`:12-19`): 32 byte `crypto.getRandomValues` → base64url döner.
- `generateCodeChallenge(verifier)` (`:21-29`, async): SHA-256 digest → base64url döner.
- Mount effect (`:31-41`): **`GET /global_stats`** (`:34`) → `stats{total_guilds,total_users}`
  (`:9,104-109`); hata yalnız console (`:37`).
- `handleLogin()` (`:43-66`, async): PKCE çifti + `crypto.randomUUID()` state üretir,
  `sessionStorage.pkce_verifier/oauth_state` yazar (`:53-54`); Discord authorize URL'i kurar
  (`:59`, scope=`identify guilds`, `code_challenge_method=S256`; yalnız `redirect_uri`
  encode'lu) ve `window.location.href` ile yönlendirir (`:61`). `clientId`: env yoksa hardcode
  `'1514724443824328744'` (`:56`); `redirectUri`: env yoksa origin+`/auth/callback` (`:57`).
- "Ana Sayfaya Dön" hardcode `https://foxy-bot.duckdns.org` (`:70`).
- Çağıran: `App.jsx:29`.

### `P/CallbackPage.jsx` (78 satır) — `CallbackPage()` `:8`, propsuz; `/auth/callback`
- Effect (`:13-56`): `code/state` query'den (`:14-15`); code yoksa hata (`:17-21`); kayıtlı state
  varsa eşleşme şartı (`:26-29`) — **kayıtlı state yoksa kontrol atlanır** (güvenlik yarımı).
- `exchangeCode()` (`:31-53`): **`POST /auth/discord/callback {code, redirect_uri,
  code_verifier}`** (`:34-38`); başarıda session key'lerini sil, `kumiho_token` (+varsa
  `kumiho_refresh_token`) yaz, `window.location.href='/'` (`:39-48`). Hata →
  `err.response.data.detail || message` (`:51`).
- **Yarımlar:** (a) `res.data.token` falsy ise ne hata ne yönlendirme — sonsuz spinner
  (`:68-75`); (b) `redirect_uri` burada hardcode origin+`/auth/callback` (`:33`), LoginPage env
  `VITE_DISCORD_REDIRECT_URI` kullanır (`LoginPage.jsx:57`) — özel redirect tanımlanırsa iki
  taraf uyumsuz olur; (c) `navigate` yalnız hata butonunda (`:63`); StrictMode dev çift-effect →
  çift POST riski (guard yok, `:13-56`).
- Çağıran: `App.jsx:28`.

### `P/PanelAuthPage.jsx` (463 satır) — `/auth`; iki bileşen
#### `SearchableSelect({items, type, value, onChange, placeholder})` `:10-137`
Dış tıklamayla kapatma (`:15-23`); `filteredItems` = `type==='role' ? item.name :
item.username` üzerinde `toLowerCase().includes` (`:25-28`) — **name/username undefined ise
crash**. Seçimde `onChange(item.id)` + kapat+sıfırla (`:94-98`); rol rengi
`#${color.toString(16)}` (`:117-119`); kullanıcı avatarı CDN URL (`:106`).
#### `PanelAuthPage()` `:139-461`, propsuz
- Context `activeGuildId, guildPermission` (`:140`). State: permissions/roles/members
  (`:141-143`), `newTargetId/Type('role')/Permission('read')` (`:147-149`).
- `fetchData()` (`:151-169`): `Promise.all` ile **`GET /panel_auth/{guild}`** (`:155`),
  **`GET /discord-roles/{guild}`** (`:156`), **`GET /discord-members/{guild}`** (`:157`);
  biri failse toplu hata ("Veriler yüklenirken bir hata oluştu.", `:165`).
- Kapı effect (`:171-179`): yalnız `guildPermission==='owner'` ise fetch; değilse owner-hata
  ekranı (`:243-258`). **Kenar:** owner + guild henüz yoksa `loading=true` sonsuz (`:237-241`).
- `handleAddPermission(e)` (`:182-198`): `preventDefault`, `!newTargetId` guard (`:184`),
  **`POST /panel_auth/{guild} {target_id, target_type, permission_level}`** (`:187-191`);
  sonra `fetchData()`.
- `handleDelete(targetId)` (`:200-211`): `confirm` sonrası
  **`DELETE /panel_auth/{guild}/{targetId}`** (`:203-205`) — path'te type yok.
- `handlePermissionChange(targetId, targetType, newLevel)` (`:213-225`): ekleme ile **aynı POST**
  (`:215-219`) — upsert varsayımı frontend'den kanıtlanamaz, backend belirli.
- `getEntityName(id, type)` (`:227-235`): `find(r.id===id)` strict eşitlik; tip uyumsuzsa sessizce
  id fallback (%{id}).
- Form/tablo UI: yetki seçenekleri yalnız `read/write` (`:321-322,432-433`); satır key
  `${type}-${id}` (`:389`).
- Çağıran: `App.jsx:43`.

### `P/BannerUpload.jsx` (473 satır) — `/upload/:token` public sayfa
- Sabitler `CARD_W=900, CARD_H=250` (`:9-10`).
- `drawRoundRect(ctx,x,y,w,h,r)` (`:13-26`): rounded-rect path çizer, dönüş yok.
  `hexToRgbStr(hex, fallback='16,185,129')` (`:28-37`): `#RGB/#RRGGBB` → `"r,g,b"`;
  hex-olmayan girdide `parseInt(...16)=NaN` → `"NaN,NaN,NaN"` döner (catch'e düşmez).
- `renderCard(canvas,bgImage,opts)` (`:39-135`): 900×250 canvas'a bg (+`ctx.filter blur`
  clamp 0-20 `:49-59`) / mor gradient fallback (`:60-66`), siyah overlay (clamp 0-85 `:69`),
  generic siluet avatar (`:83-92`, gerçek Discord avatarı çizilmez), border halkası (`:94-98`),
  isim (`:105`), `Lvl {level} | #{rank}` (`:111`), XP barı+metni (`:114-134`).
- `ColorPicker({label,value,onChange,icon})` (`:148-169`): native color input + regex'li
  (`/^#[0-9a-fA-F]{0,6}$/`, `:160`) text input.
  `SliderPicker({label,value,onChange,min,max,unit,icon,accentColor='var(--accent-purple)'})`
  (`:171-189`). `Divider()` (`:191-193`), parametresiz.
- `BannerUpload()` (`:196-471`), propsuz; `token=useParams()` (`:197`).
  `optsRef.current` render sırasında atanır (`:217-220`) ve **preview verisi sabit mock**:
  `username:'Kyrik', level:16, rank:2, xp:1414, needed:3700` (`:219`).
  `redraw` (`:222-225`, useCallback), `refreshBg` (`:229-240`, cropper'dan 80ms debounce'lu
  cropped canvas). `onFileChange(e)` (`:242-252`): drag-drop/input ortak, `image/*` + ≤5MB
  kontrolü (`:247-248`), FileReader → `image` state.
- `handleSave()` (`:254-287`): cropper yoksa hata (`:255-258`); `getCroppedCanvas(900×250)`
  (`:260`) → `toBlob('image/png')` → FormData: `token, file=banner.png, bar_color,
  border_color, border_width, overlay_opacity, name_color, blur_amount` (`:268-275`) →
  **`fetch POST /upload-banner`** (`:277`, `AbortSignal.timeout(30000)`), yanıt `res.json()`
  (`:278`), `ok` → success ekranı (`:290-306`), hata → `data.detail` (`:280`).
  **fetch, axios değil** — interceptor/auth header yok (public token tasarımı); JSON-olmayan
  yanıtta `res.json()` throw eder, genel "Sunucuya bağlanılamadı" (`:281-282`).
- **Kanıtlı bug adayı:** `barColor` başlangıç değeri CSS değişkeni `'var(--accent-purple)'`
  (`:203`, sıfırlama da aynı `:438`) — `hexToRgbStr` bunu NaN'a çevirir (önizleme XP barı/level
  rengi geçersiz) ve kullanıcı dokunmazsa backend'e de bu string gönderilir (`:270`);
  `ColorPicker`'ın color input'una da bu değer verilir (`:156`). `borderColor/nameColor` düzgün hex.
- Mount'ta token doğrulama GET'i **yok** — geçersiz token hatası yalnız Kaydet'te döner.
- Çağıran: `App.jsx:27,37` (her iki dalda da açık).

### Log sayfaları — ortak çerçeve
Kim çağırır: `L/LogSystemLayout.jsx:11-21` import eder; route'lar `:188-198`.
Hepsine aynı prop paketi: `{logs, viewWindow, setViewWindow, globalRange, selectedTags,
onUserClick}`. Ortak bileşenler: `LogPageLayout` (başlık/ikon/filtre şeridi/boş-durum),
`LogGanttChart` (`configFromOptions`, `pointSegment`), `TooltipHeader`
(`charts/tooltip/tooltip-content`). Hepsi `useLogFilter` kullanır (bkz. §6).
`span = viewWindow[1]-viewWindow[0]` nokta segment genişliği için (örn.
`P/AppLogPage.jsx:42`).

#### `P/AppLogPage.jsx` (96) — Başvuru
`kindOf(ev)` (`:15-20`): accept/approve → `basvuru_accept`, reject/deny → `basvuru_reject`,
else create. Filtre: `type.includes('app'||'basvuru')` (`:26`); matcher
`selected.some(se=>type.includes(se.replace('basvuru_','')))` (`:27`, kısmi eşleşme).
Reducer (`:30-38`): `category_name` (yoksa "Genel Başvuru") gruplama → rows (`:44-49`)
`pointSegment`. Tooltip: saat+kullanıcı+`details_obj.text||details` (`:70-90`).
⚠️ `onUserClick` prop'unu almıyor/kullanmıyor (destucture yok, `:22`) — kullanıcı tıklaması ölü.

#### `P/InviteLogPage.jsx` (79) — Davet
Filtre `invite|davet` (`:18`); matcher **birebir** `selected.includes(type)` (`:19`) → backend
tipi `invite_create/invite_use` dışında ise olay düşer. Reducer yok; satırlar
`channel_name||username||'Genel'` (`:27-32`), kullanıcı-bazlı satırda
`onLabelClick→onUserClick({id,name,avatar_url})` (`:52`). ⚠️ Tooltip'teki `isLeave =
leave|quit` kontrolü (`:58`) var ama EVENT_OPTIONS'da leave olayı **yok** (`:9-12`) — ölü dal.

#### `P/MessageLogPage.jsx` (146) — Mesaj
Filtre `type.startsWith('msg_')` (`:20`); tipler `msg_delete/msg_edit` (`:10-13`).
Reducer (`:24-38`): kategori → kanal hiyerarşisi; kanal adı `resolveChannelName` (`:28`),
`channel_deleted` bayrağı (`:32-34`). `useEffect` (`:42-55`): ilk kategori otomatik açılır.
`toggleCategory` (`:57-59`). Tooltip (`:104-136`): silinende `details_obj.content` +
`mod_username` (`:119-121`); düzenlemede eski (üst-çizili)/yeni içerik (`:125-126`); satır adı
`channelDisplayLabel(channel,{hashPrefix:true})` (`:98`). ⚠️ `onUserClick` almıyor.

#### `P/ModLogPage.jsx` (121) — Moderatör
`kindOf` (`:18-27`): softban > ban > kick > timeout > slowmode > role; **bilinmeyen tip
`mod_slowmode`'a düşer** (`:26`, yanlış sınıflandırma riski). Filtre (`:34-37`): `mod_*` **veya**
`log.source==='admin'`. Matcher (`:38-46`): `se.replace('mod_','')` substring.
Reducer (`:48-58`): `user_id` (yetkili) bazlı; her satır `onLabelClick` (`:69`). Tooltip
hedef+saat+sebep (`:92-115`).

#### `P/OdaLogPage.jsx` (341) — Özel oda (en karmaşık log sayfası)
Tipler keskin eşleşme (`:26-32`, `oda_create/delete/update/participant`). Reducer iki aşamalı
(`:35-132`): (1) `channel_id→owner` haritası (`:37-48`); (2) participant olayları sahip grubuna
yazılır (`:58-63`). Katılımcı **metin-içeriğine** göre session'a çevrilir:
`katıldı/ayrıldı/Kamerasını açtı/…` substring (`:99-123`) — backend metni değişirse sessizce
kırılır. Yardımcılar: `toggleRoom` (`:139-141`), `settingsTooltip` (`:143-169`),
`sessionTooltip` (`:171-194`), `participantRows` (`:196-214`, kamera/stream segmentleri
`oda_camera/oda_stream` kind'larıyla; EVENT_OPTIONS'da yoklar, `ganttConfig` `:216-220`'de elle
eklenir). Bileşenler: `RoomAdminPanel` (satır içi yönetim, `:321`, yalnız
`lastChannelId && !isDeleted`), `RoomSettingsModal` (`:331-336`), `UserAvatar` (`:259`).
Dolaylı HTTP (sayfa değil bileşenler — bkz. §5).

#### `P/RoleLogPage.jsx` (236) — Rol
`sessionSegments(sessions, meta)` (`:17-24`), `sessionTooltip` (`:26-47`). Filtre:
`type.includes('role') && source!=='admin'` (`:53`). **eventMatcher/selectedEvents yok**;
`LogPageLayout`'a `eventOptions={null}` (`:138-140`) — olay-tipi filtresi UI'da yok (sekmeli
tasarım). Reducer (`:55-100`): aynı anda user/role/global üç görünüm; `roleId` çözümü
(`:62-66`, role_name > sayısal → `Rol <@&id>` > details kırpma). add/give → oturum aç,
remove/take → oturumu kapat (`:78-95`). 3 sekme (`:105-123`); `UserAvatar` (`:156`),
`DiscordMention` (`:179`).

#### `P/ServerLogPage.jsx` (118) — Sunucu yapılandırma
`kindOf/actionOf` (`:16-22`): create/add/oluşturuldu|eklendi → create; delete/remove/silindi →
delete; else update. Filtre `srv_*|channel|emoji` (`:28`); matcher hem tip hem details metnine
bakar, `srv_perm` → update (`:29-41`). Reducer 3 sabit kategori (`:44-62`). Tooltip
`DiscordMention` ile `<@&>/<@>` çözer (`:107`). ⚠️ `onUserClick` almıyor.

#### `P/TicketLogPage.jsx` (97) — Ticket
`kindOf` (`:15-20`, close/claim/else-create), `actionOf` (`:21-27`, msg → "Mesaj" etiketi var
ama matcher `:34` birebir olduğu için `ticket_msg` filtrede **elenecek** — etiket ölü dal).
Satırlar kanal → kullanıcı fallback (`:43-47`); `onUserClick` (`:67`).

#### `P/VoiceLogPage.jsx` (243) — Ses
`channelLabel` wrapper (`:18`, U/channelLabel kullanır). Filtre `ses_*|voice*` (`:24`);
matcher (`:25-32`): switch_join/leave → `ses_move`, camera_on/off → `ses_camera`,
stream_on/off → `ses_stream` eşlemesi. Reducer (`:35-90`): kanal → kullanıcı → session;
join/leave + camera/stream alt-aralıkları (`:69-87`); `portalList` switch olaylarını ayrıca
saklar (`:62,67`). Birleşik grafik (`:96-145`): satır `(kanal,kullanıcı)`,
`group=channelLabel` (`:105`). Switch okları `links` (`:147-178`): arka arkaya kapanıp açılan
oturumlar, gap `-5000..30000ms` (`:168`) ise link çizilir (`LogGanttChart links=` prop `:199`).
Portal tooltip (`:227-233`). Kamera/stream ucu açık segmentler `nowTS` ile kapanır (`:94,127,136`).

#### `P/WarnLogPage.jsx` (138) — Uyarı
`kindOf` (`:14`, remove → `warn_remove` else add). Filtre `uyari|warn` (`:21`); matcher substring
(`:22`). Reducer (`:25-38`): `{parsedGlobal, parsedAdmin}` çift görünüm; 2 sekme (Global/Admin)
`headerRight`'ta (`:60-73,111`); satırlar `onUserClick` bağlar (`:56,118`).

### `P/CommandManagementPage.jsx` (575) — `/commands`
Alt bileşen: `RoleSearch` (`:10-120`, props `{roles, onSelect, placeholder, disabled,
currentRoles}`; query+seçili-hariç filtre `:26-32`, dış-tıkla kapatma `:15-23`, renk noktası
`:102-106`). State: `categories, activeCategory, globalSearch, savingId, guildRoles,
roleCache, roleColorCache` (`:124-131`). Context: `activeGuildId, guildPermission` (`:123`).

HTTP çağrıları:

| Satır | Çağrı | Görev |
|---|---|---|
| `:140` | `GET /commands/{guild}` | kategoriler + permissions |
| `:141` | `GET /discord-roles/{guild}` → hata olursa `:142` `GET /roles/{guild}` → o da hata olursa `{roles:[]}` | fallback zinciri |
| `:211` | `POST /commands/{guild} {command_name, is_enabled(0/1), allowed_roles:JSON.stringify}` | tekil komut güncelle |
| `:254` | `POST /commands/category/{guild} {commands[], is_enabled}` | kategori master toggle |
| `:319` | `POST /commands/category/{guild}/roles {commands[], role_id}` | kategoriye toplu rol |

Fonksiyonlar: `fetchCommandPerms` (`:133-201`, Promise.all, allowed_roles JSON-parse
`:173-182`, DB'de yoksa `is_enabled:true` varsayımı `:185`, ilk kategoriyi seç `:193-195`) ·
`updateCommandAPI` (`:208-221`) · `toggleCommand` (`:223-236`) · `toggleMasterCategory`
(`:238-263`) · `addRoleToCommand` (`:265-283`) · `removeRoleFromCommand` (`:285-298`) ·
`addRoleToCategory` (`:300-328`) · `getFilteredCommands` (`:333-341`) · `categoryRoles`
useMemo (`:343-350`). Dönüşler: handler'lar void; hata yalnız console.

Durum/eksikler: Backend'de `POST /commands/category/{guild}/roles/remove` (`web/api/main.py:2023`)
var ama frontend **hiç çağırmıyor** — kategoriden rol kaldırma UI'ı yok. ⚠️ **Rollback yok:**
optimistic state sonrası hata sadece `console.error` (`:216-220,258-259,323-324`); sunucu
reddetse bile UI açık görünebilir. ⚠️ `addRoleToCategory` (`:300`)'de `guildPermission==='read'`
guard'ı **yok** (diğer 4 mutator'da var `:224,239,266,286`); UI'da RoleSearch `disabled`
(`:437`) olduğu için pratik etki sınırlı. İzin: `read` ise toggle'lar kapalı (`:452-457,493-498`),
rol chip X gizli (`:525`), RoleSearch disabled (`:554`).

### `P/FormManagementPage.jsx` (411) — `/forms`
Tip eşlemesi: 1 Normal, 2 Rol Seçimli, 4 Otomatik Yayın (`:148-153,271-275`).
State `:10-31`: `forms, channels, roles, isModalOpen, isEditing, formError,
isSummonModalOpen, activeForm, formData{form_id,title,channel_id,form_type:1,action_target,
auto_approve:1,questions:[''],roles:[]}, summonChannel`.

HTTP çağrıları:

| Satır | Çağrı | Görev |
|---|---|---|
| `:37` | `GET /forms/{guild}` | liste |
| `:38` | `GET /discord-channels/{guild}` | hedef/summon kanal seçenekleri |
| `:39` | `GET /discord-roles/{guild}` | tip-2 rol seçimi |
| `:72` | `PUT /forms/{guild}/{form_id}` cleanedData | düzenleme |
| `:74` | `POST /forms/{guild}` cleanedData | oluşturma |
| `:102` | `DELETE /forms/{guild}/{form_id}` | silme, confirm'li |
| `:122` | `POST /forms/{guild}/{form_id}/summon {target_channel_id}` | Discord'a gönder |

Fonksiyonlar: `fetchData` (`:33-48`, Promise.all; `setForms(formsRes.data)` `:41` — yanıtın dizi
olduğu varsayılır) · `handleCreateForm` (`:58-81`, zorunlu alan `:61-64`, boş soruları ele
`:67-70`, hata `error.response?.data?.detail` `:79`) · `openEditModal` (`:83-97`) ·
`handleDelete` (`:99-108`) · `openSummon/handleSummon` (`:110-128`) ·
`handleQuestionChange/addQuestion/removeQuestion` (`:130-139`, UI'da max 5 soru `:337`) ·
`handleRoleToggle` (`:141-146`, max 25 rol `:144`) · `getFormTypeName` (`:148-153`).
⚠️ **Summon butonu izin-guard'sız** (`:216-223`) — oluştur/düzenle/sil `owner|write` şartına
bağlıyken (`:164,194,224`) "Gönder (Summon)" herkese görünür. UI: kart grid (`:188-239`),
create/edit modal (`:242-375`, ID düzenlerken disabled `:261`, tip-4 yayın kanalı+auto_approve
`:289-307`, tip-2 rol chip'leri+auto_approve `:309-332`), summon modal (`:378-406`).

### `P/SettingsPage.jsx` (773) — `/logs/settings` (LogSystemLayout `:198`)
Sabitler: `CATEGORIES` (`:76-87`, 10 kategori, her biri `channelKey` = DB kolonu),
`SETTINGS_MAP` (`:90-138`, kategori başına on/off şalter listesi). Alt bileşenler:
`MultiSelectDropdown` (`:9-73`, props `{options[{value,label,color}], selected, onChange}`;
dış-tık kapatma `:13-21`, toggle `:23-29`), `MotionToggle` (`:140-164`, framer-motion switch,
klavye destekli `:147`). State `:167-186`.

HTTP çağrıları:

| Satır | Çağrı | Görev |
|---|---|---|
| `:193` | `GET /settings/{guild}` | settings+channels+private_voice+ticket_settings |
| `:205` | `GET /channels/{guild}` | log kanalı seçenekleri |
| `:208` | `GET /discord-channels/{guild}` | categories+voice_channels |
| `:215` | `GET /discord-roles/{guild}` | ticket rol seçenekleri |
| `:219` | `GET /discord-members/{guild}` | ticket kullanıcı seçenekleri |
| `:232` | `POST /settings/oda-kurulum/{guild}` (body yok) | otomatik oda kurulumu |
| `:249` | `POST /settings/oda-kurulum/manual/{guild} {category_id, hub_id}` | manuel kurulum |
| `:266` | `DELETE /settings/oda-kurulum/{guild}` | oda sistemi sökümü |
| `:294` | `POST /settings/tickets/{guild}` ticketSettings | ticket ayarları |
| `:309` | `POST /settings/{guild} {setting_name, state:'on'/'off'}` | şalter |
| `:325` | `POST /channel-setting/{guild} {column, channel_id}` | log kanalı atama |

Fonksiyonlar: yükleme effect'i (`:188-226`, 5 GET Promise.all `:223`; yalnız discord-*
çağrıları kendi catch'ine sahip `:213,217,221`, settings/channels catch'siz → toplu catch
`:224`) · `handleSetupPrivateVoice` (`:229-240`) · `handleManualSetupPrivateVoice`
(`:242-261`) · `handleDeletePrivateVoice` (`:263-274`) · `handleTicketSettingChange`
(`:276-278`) · `getParsedArray` (`:280-288`, JSON string → dizi, bozuksa tek-eleman) ·
`handleTicketSave` (`:291-302`) · `toggleSetting` (`:304-317`) · `handleChannelChange`
(`:319-335`).
UI: oda kurulum paneli (`:382-~560`, otomatik kurulum `:396`, manuel seçim `:452-478`, söküm
`:429`, oda log kanalı `:505-506`), genel kategori görünümü (`:561-645`, kanal select
`:580-581`, şalterler `:626-639`), ticket kurulumu (`:646-743`, category_id `:654`,
support/admin rol+user MultiSelect+JSON.stringify `:665-691`, log kanalı `:696`,
panel_title/desc `:709-724`, kaydet `:731`), başvuru bölümü yalnız `/forms`'a yönlendirir
(`:745-763`, `navigate` `:754`).
⚠️ **İzin kontrolü hiç yok:** `guildPermission` bile okunmuyor (`:167` yalnız `activeGuildId` okur).
Mutasyonlar UI seviyesinde herkese açık; koruma tamamen backend'e kalmış.
✅ `toggleSetting` (`:315`) ve `handleChannelChange` (`:331`) hatada **rollback yapar**
(Command sayfasından farkı budur).

## 5. Bileşenler (`src/components/*.jsx`)

### `C/LogGanttChart.jsx:99-455` (varsayılan export) + yardımcı exportlar
- **Rol:** Bklit-Gantt görsel dilinde log zaman çizelgesi; ms-domain, tek paylaşılan eksen
  (`:82-98` yorumu). Veri yoksa `null` (`:246`).
- **Props:** `rows=[]` (`{id, name, description?, avatarUrl?, group?, onLabelClick?,
  dependencies?, segments:[{start, end|null, kind, progress, event}]}`), `config`,
  `title='Etkinlik'`, `labelWidth=200`, `viewWindow`, `deadline`, `links=[]`
  (`[{sourceRowId, sourceStart, targetRowId, targetStart}]`), `renderTooltip`,
  `bodyHeight=null` (`:99-109`).
- **İç akış:** `ResizeObserver` ile genişlik (`:114-121`); dar ekranda label daraltma (min
  108px, `<640px`) (`:125-129`); `prepared` memo: viewWindow'a kırpma, segment sıralama,
  açık-uçluyu domain sonuna cap'leme, %4/5dk padding (`:131-169`); grup başlıkları (`:173-187`);
  tick seçimi 5-14 tick hedefi, 1dk→30 gün (`:40-46,191-197`); hafta sonu taraması (`:199-208`);
  `links` → elbow SVG ok yolları (`:210-244,411-423`); hover: pointer → zaman/satır/segment
  eşleme (`:266-291`); tooltip konum clamp (`:293-299`).
- **Render:** üst eksen + "Today" rozeti (`:342-352`), gövde (grup `:358-365`, satır label
  tıklanabilir `:373`, track/bar, `progress<1` beyaz overlay `:400-402`, kamera/akış `kind`'de
  ince bar `h=8` `:396-397`), alt eksen (`:428-431`), deadline kırmızı hatch (`:328-330`),
  hafta sonu hatch (`:319-321`).
- **Tooltip:** `renderTooltip({event, row, segment:{...Date}, date})` (`:438`); yoksa varsayılan
  `TooltipHeader` + `fmtDay` aralığı (`:442-452`).
- **Yardımcı exportlar:** `configFromOptions(options=[])` → `[{value,label,color}] →
  {value:{label,color||var(--chart-1..5)}}` (`:8-14`); `pointSegment(ts,kind,event,spanMs) →
  {start, end, kind, progress:1, event}` süre `max(span/120,60sn)` (`:18-22`).
- **Çağıranlar:** 10 log sayfası, hepsi `LogPageLayout` içinde: `P/VoiceLogPage.jsx:4` (yalnız
  `configFromOptions`), diğer 9'u ikisini de import eder.
- **Doğrudan charts bağımlılığı tek:** `TooltipHeader` ← `charts/tooltip/tooltip-content`
  (`:2`). `charts/gantt/**` alt bileşenlerini import **etmez**; kendi render'ını elle yapar
  (`:334-454`).
- Axios yok. Yardımcılar: `UserAvatar`, `parseTimestamp` (U/time), `TooltipHeader`.

### `C/UserLookPanel.jsx:10-348` — kullanıcı detay drawer'ı
- **Rol:** Portal, sağdan kayan panel (`data-panel="user-look"`, `:164-174`). `!user → null` (`:142`).
- **Props/context:** `{user, allLogs, onClose}`; `GuildContext.activeGuildId` (`:11`);
  ESC ile kapatma (`:86-90`).
- **Hesaplar:** `userLogs` = allLogs içinden `user_id|admin_id===user.id`, yeni→eski (`:22-28`);
  `stats` = msg/voice/mod+warn+ban+kick sayımı (`:31-44`); `getEventMeta(type) → {icon,color,bg}`
  (`:145-152`); `parseDetails(log) → content|"Mesajı Düzenledi:"+new_content|channel_name|
  role_name|details` (`:154-162`).
- **HTTP (5, axios):** `GET /users/{guild}/{user}/roles` (Bearer header elle, `:51-54`);
  `GET /notes/{guild}/{user}` → `notes, current_admin_id, is_owner` (`:66-69`);
  `POST /notes/{guild} {user_id, note}` (`:100-103`); `DELETE /notes/{guild}/{noteId}` (`:114`);
  `POST /actions/{guild} {target_user_id, action_type, reason}` (`:128-132`, mute/kick/ban
  butonları `:225-233`). Not silme yetkisi: `n.admin_id===currentAdminId || isOwner` (`:270`).
  Not: notes/actions çağrıları header göndermez (config.js interceptor'ı yine de Bearer ekler;
  roles çağrısındaki elle header gereksiz tekrar niteliğinde — kanıt: `:51-54` vs `:66+`).
- **UI:** profil+roller (`:186-221`), istatistik kartları (`:237-250`), notlar (`:254-296`),
  son 100 log timeline (`:299-342`, `formatTime` `:326`).
- **Çağıran:** `L/LogSystemLayout.jsx:8` (import); tetikleme `LogGanttChart` satır label
  tıklamalarından (`C/LogGanttChart.jsx:373`) gelir.

### `C/SettingsModal.jsx:64-213` — ⚠️ ÖLÜ BİLEŞEN
- **Rol:** Sunucu log toggle modalı. **Props:** `{isOpen, onClose, guildId}`; `!isOpen → null` (`:100`).
- **Sabit:** `SETTINGS_MAP:6-62` — 6 kategori, 19 toggle id (`msg_delete_on`…`role_remove_on`).
- **HTTP:** `GET /settings/{guildId}` → `res.data.settings` (`:72-74`);
  `POST /settings/{guildId} {setting_name, state:"on"|"off"}` (`:89-92`), optimistic update +
  hata'da revert (`:81-98`).
- **Çağıran: yok** — tüm `src` taramasında yalnızca kendi tanımı. SettingsPage aynı işi kendi
  içinde yapar. Silinmeden önce canlı referans tekrar kontrol edilmeli.

### `C/RoomSettingsModal.jsx:9-216` — kullanıcı özel ses-odası ayar modalı
- **Rol:** Portal + AnimatePresence (`:80-215`). **Props:** `{isOpen, onClose, userId, userName}`;
  ESC kapatma (`:57-62`); `GuildContext` (`:10`).
- **State/varsayılan:** `{room_name, user_limit:0, bitrate:64000, is_locked, is_hidden}` (`:11-17`).
- **HTTP:** `GET /voice_settings/{userId}` (`:24`, hata/boşsa `"{userName}'in Odası"`
  varsayılanı `:35-41`); `PATCH /voice_settings/{userId}[?guild_id=...] settings` (`:67-71`).
- **UI:** oda adı (`:124-130`), limit slider 0-99 (`:139-145`), bitrate 8-96kbps (`:154-160`),
  kilit/gizli toggle (`:165-191`).
- **Çağıran:** `P/OdaLogPage.jsx:7,331`.

### `C/RoomAdminPanel.jsx:14-178` — canlı oda durumu + admin işlemleri
- **Props:** `{channelId}` (çağıran ayrıca `guildId` geçirir ama kullanılmaz:
  `P/OdaLogPage.jsx:321`). Yardımcı: `getApiError(data, fallback)` — FastAPI `{error}`/`{detail}`
  birleştirme (`:8-12`, dosya-içi lokal fonksiyon; `U/apiError.js` bu dalda **yoktur**).
- **HTTP:** `fetch` (axios değil), hepsi `Bearer kumiho_token` + 10 sn timeout:
  `GET /voice_rooms/{channelId} → liveData` (`:24-33`); `DELETE /voice_rooms/{channelId}`
  (confirm) (`:50-58`); `POST /voice_rooms/{channelId}/kick/{userId}` (`:70-78`, başarıda
  `fetchLiveData()` yeniler).
- **UI:** loading (`:87-93`), error (`:95-101`), kapasite (`user_limit===0 ? "Sınırsız"`) +
  bitrate (`:125-138`), üye listesi (video/stream/mute/deaf emoji `:157-162`), kick butonu
  (`:163-169`). `UserAvatar` (`:152`).
- **Çağıran:** `P/OdaLogPage.jsx:6,321`.

### `C/MainSidebar.jsx:8-101` — ana panel sidebar
**Props:** `{setAuthToken}`. Context: `{guilds, activeGuildId, changeGuild, guildPermission}`
(`:9`). Nav sabit 4 öğe (`:12-17`); `owner` ise 3. sıraya "Yetkilendirme `/auth`" splice
(`:19-21`); sunucu `<select> → changeGuild` (`:43-54`); logout: token sil + `setAuthToken(null)`
(`:23-26`). Çağıran: `L/MainLayout.jsx:3`.

### `C/LogSidebar.jsx:7-63` — log sidebar + genel etiket seçici
**Props:** `{availableTags, selectedTags, setSelectedTags}` → `GlobalTagSelector`'a paslar
(`:60`). Nav 11 öğe `/logs/ses|mesaj|mod|sunucu|rol|oda|uyari|ticket|basvuru|davet|settings`
(`:10-22`); "Ana Panele Dön" tam sayfa `<a href="/">` (`:53-55`). Çağıran:
`L/LogSystemLayout.jsx:5`.

### `C/LogPageLayout.jsx:7-76` — tüm log sayfalarının ortak iskeleti
**Props:** `{title, icon, iconColor, eventOptions, selectedEvents, setSelectedEvents,
viewWindow, setViewWindow, globalRange, hasAnyData, emptyMessage, children, headerRight}`
(`:7-21`). Kompozisyon: başlık (`React.cloneElement(icon,{size:24,color})` `:32`) → varsa
`EventCheckboxFilter` (`:38-42`) → `TimelineZoomArea` (`:45`) → boşsa `DitherFox(190)` +
emptyMessage (`:47-56`), doluysa stagger `children` (`:57-71`). Çağıranlar: 10 log sayfası.

### `C/GlobalTagSelector.jsx:5-128` — sidebar etiket seçici
**Props:** `{availableTags, selectedTags, setSelectedTags}` (tag: `{id, type, name?,
avatar_url?}`). `filteredTags`: seçililer hariç, isim/id arama, tip sırası
`user>role>category>channel`, ilk 15 (`:12-16`); `handleSelect/handleRemove` id+type ile
(`:18-26`); dışarı tıklama kapatma (`:28-36`); tip renkleri (`:38-44`), ikonlar (user →
`UserAvatar`) (`:46-52`). Seçili kapsüller (`:58-73`), açılır liste yukarı doğru (`:92-124`).
Axios yok. Çağıran: `C/LogSidebar.jsx:4,60`.

### `C/GlobalTimePicker.jsx:11-146` — zaman aralığı seçici
**Props:** `{setFetchRange}` — tek çıkış. Preset `applyPreset(hours) → setFetchRange({start,
end, isLive:true, hours})` (`:28-35`; presetler 1sa/24sa/7g/30g `:4-9`); özel
`applyCustom → {start, end, isLive:false}`, `start>=end` ise `alert` (`:37-48`).
Çağıran: `L/LogSystemLayout.jsx:7`.

### `C/TimelineMinimap.jsx:3-187` — alt minimap
**Props:** `{globalRange, viewWindow, setViewWindow}`; ikisi de yoksa `null` (`:11`); süre 0 ise
86400000ms güvenlik (`:18`). Pointer: pan (`:24-29`), sol (`:31-37`) / sağ (`:39-45`) handle
(min pencere 1000ms `:74,80`), move'da sınır clamp + `setViewWindow` (`:47-83`), up'ta capture
bırakma (`:85-90`). Lokal `formatTime → "GG/AA SS:dd"` (`:93-96`) — U/time'dakini kullanmaz.
Çağıran: `L/LogSystemLayout.jsx:6`.

### `C/TimelineZoomArea.jsx:3-94` — grafikte sağ-tık sürükleyerek yakınlaştırma
**Props:** `{children, viewWindow, setViewWindow, globalRange}`. Yalnız `button===2` başlatır
(`:14`), context-menu engellenir (`:9-11`); `<10px` sürükleme yoksayılır (`:35`); bırakınca
yüzdeden yeni `[z0,z1]` (`:41-48`); çift tık `setViewWindow(globalRange)` sıfırlar (`:51-55`);
sürükleme overlay'i (`:78-91`). Çağıran: `C/LogPageLayout.jsx:3,45`.

### `C/DiscordMention.jsx:4-77` — mention metnini çipe çevirir
**Props:** `{text}`; `!text → null` (`:9`). Regex `<(@!|@&|@|#)(\d+)>` (`:11`); `#` →
`channelMap`'ten `#ad` / "silinmiş kanal" (`:30-34`); `@&` → `roleMap` (`:35-39`); `@` →
`@kullanıcı-{id[0:4]}` (`:40-42`). Context: `GuildContext.channelMap/roleMap` (`:5-7`).
Çağıranlar: `P/ServerLogPage.jsx:6`, `P/RoleLogPage.jsx:9`.

### `C/UserAvatar.jsx:7-58` — fallback'li avatar
**Props:** `{src, userId, alt='', size=40, style, className, onClick, title, ...props}`.
`getDefaultDiscordAvatar(userId)` (U/discord `:18`); `src/userId` değişince reset (`:22-26`);
`onError`'da bir kez default'a düşer (`:28-33`); hata durumunda `alt=''` (`:40`).
Çağıranlar (en yaygın): `C/LogGanttChart:381, C/UserLookPanel:187, C/RoomAdminPanel:152,
C/GlobalTagSelector:47, P/OdaLogPage:8, P/RoleLogPage:6, P/OverviewPage:6, P/PanelAuthPage:5`.

### `C/EventCheckboxFilter.jsx:3-68` — olay-tipi filtre çipleri
**Props:** `{options:[{value,label,color?}], selectedEvents, setSelectedEvents}`.
`toggleOption` ekle/çıkar (`:4-10`); klavye Enter/Space erişilebilirliği (`:32`).
Çağıran: yalnız `C/LogPageLayout.jsx:4,38`.

### `C/DitherFox.jsx:20-48` / `C/TailMark.jsx:18-40` — dekoratif SVG markalar
`DitherFox({width=240, className, style})` — 9 noktalı kuyruk yayı, lime `#65A30D`
(`:8-18,32-46`). `TailMark({size=40, className})` — fırça yayı, `var(--color-cyan)`
(`:6-16,28-38`). Çağıranlar: DitherFox → `LogPageLayout:53`, `LoginPage`, `OverviewPage`;
TailMark → `MainSidebar:31`, `LogSidebar:27`.

## 6. Hook ve yardımcılar

### `src/hooks/useLogFilter.js` (74 satır) — tüm log sayfalarının kalbi
- **İmza:** `useLogFilter(logs, { typeFilter, eventMatcher, selectedEvents, selectedTags,
  reducer })` (`:4-10`) → `{ parsed, earliest, latest, filteredLogs }` (`:72`).
- **Akış:** (1) typeFilter (`:41`) → (2) eventMatcher (yalnız selectedEvents doluysa,
  `:44-46`) → (3) tag filtresi (`:49-58`: user → `user_id/admin_id/inviter_id`; channel →
  `channel_id`; role → `role_id || channel_id || details.includes(tag.name)`; category →
  `category_id`) → sıralama (`:32`) → her loga `log.ts = parseTimestamp(...)` **mutasyonu**
  (`:60-61`) → `reducer(filteredLogs)` yoksa düz liste (`:70`).
- **Kritik desen:** `typeFilter/eventMatcher/reducer` "latest-ref" ile ref'te tutulur
  (`:12-22`, bilinçli eslint-disable yorumları `:13,17,21`) ama `useMemo` deps yalnızca
  `[logs, eventsKey, tagsKey]` (`:73`); eventsKey/tagsKey virgüllü string (`:24-25`). Yani
  reducer kimliği değişirse memo **yenilenmez** — sayfalar reducer'ı inline closure yapıp
  logs/events değişimine yaslanır.
- **Çağıranlar:** 10 log sayfasının tamamı (her birinde tek çağrı). Boş sonuçta
  `earliest = Number.MAX_SAFE_INTEGER` kalır (`:28`) — çağıranlar kullanmaz, yalnız `parsed` alır.

### `U/time.js`
| Fonksiyon | Davranış / çağıran |
|---|---|
| `parseTimestamp(tsString)` (`:1-11`) | null/'Z'/'null' → 0; sayı → sayı; "space→T" + sonuna `Z` (`:4-7`); geçersiz → 0 |
| `formatTime(ts)` (`:13-19`) | `tr-TR` HH:mm:ss; falsy → `""` |
| `getPercent(ts, timeMin, timeMax)` (`:21-28`) | Aralık dışı −10/110, sıfır-aralık 0. **Hiçbir yerde çağrılmıyor** (yalnız tanım) — ölü kod |

Çağıranlar: `parseTimestamp` → `useLogFilter:60`, `LogGanttChart:19`. `formatTime` → 10 log
sayfasının tooltip'leri + `UserLookPanel:326`.

### `U/discord.js`
`getDefaultDiscordAvatar(userId)` (`:11-23`): `(BigInt(id)>>22n)%6` →
`cdn.discordapp.com/embed/avatars/N.png`; hata/boş → `0.png`. Tek çağıran: `C/UserAvatar.jsx:18`.

### `U/channelLabel.js`
| Öğe | Davranış |
|---|---|
| `UNKNOWN_CHANNEL_LABEL='Bilinmeyen Kanal'` (`:4`) | sabit |
| `resolveChannelName(log)` (`:7-8`) | `channel_name \|\| details_obj.channel_name \|\| null` |
| `isChannelDeleted(channel)` (`:10-11`) | `deleted \|\| channel_deleted` |
| `channelDisplayLabel(channel, {hashPrefix})` (`:19-24`) | ad yoksa (veya ad==id) → "Bilinmeyen Kanal"; silinmiş+adlı → `Silinmiş kanal (<ad>)`; aktif → ad veya `# ad` |

`U/channelLabel.test.mjs` — 4 node:test ile channelLabel'ın 3 davranışı + resolve sırası test
edilir (çalışan kanıtı). Çağıranlar: `MessageLogPage`, `VoiceLogPage` (wrapper `:18`).

### `src/lib/utils.ts`
`cn(...inputs: ClassValue[]): string` (`:4-6`) — `clsx` + `tailwind-merge` birleşimi, tek export.
Kullanan: `charts/tooltip/tooltip-content.tsx:4`. Uygulamanın `.jsx`'leri kullanmaz.

## 7. `src/components/charts/**` — gömülü Bklit kütüphanesi (75 dosya)

**Kritik bulgu:** Uygulamanın `.jsx`'lerinden bu ağaca tek doğrudan import
`TooltipHeader` ← `charts/tooltip/tooltip-content.tsx`'dir: `LogGanttChart.jsx:2` ve 10 log
sayfasının her biri (örn. `VoiceLogPage.jsx:5`). Dolaylı zincir:
`tooltip-content.tsx:4` → `@/lib/utils.cn`, `:5` → `../chart-formatters.intFmt`.
Kalan 72 dosya uygulama kodundan **kullanılmaz**; kendi aralarında importlaşan gömülü @bklit
kütüphanesidir. `gantt/index.ts:1-129` hepsini re-export eder. `bklit.css:7`'deki `@source`
taraması Tailwind sınıf üretimi içindir, JS bağımlılığı değildir.

Dosya dosya sorumluluk (tek satır):

- `chart-context.tsx` — genel chart context/store/hook'lar (`ChartProvider`, `useChart`, `useYScale`…)
- `chart-config-context.tsx` — spring/config context, varsayılanlar, `resolveTooltipBoxMotion`
- `chart-formatters.ts` — tarih/sayı formatlayıcıları (`intFmt` — LogGantt dolaylı bağımlısı)
- `chart-phase.ts` — loading/ready faz sabitleri ve resolver'lar
- `background.tsx` — pattern'li arka plan katmanı bileşenleri
- `date-ranges.ts` — hafta sonu aralık/hesap yardımcıları (`computeWeekendRanges`…)
- `date-pill-store.ts` — tarih hapı kayıt/dinleme store'u
- `deadline.tsx` — deadline çizgisi bileşeni (gantt-deadline bunu kullanır)
- `decimate-time-series.ts` — seri seyrekleştirme, genişliğe göre nokta sınırı
- `fast-path.ts` — hızlı SVG path üretici (`fastShapePath`)
- `filter-data-by-x-domain.ts` — x-domain'e göre veri kırpma/extent çözümü
- `generate-chart-skeleton-data.ts` — yükleme iskeleti için sahte veri üretimi
- `indicator-fade.ts` — dikey fade gradient stop/kenar çözümü
- `line-loading-timing.ts` — çizgi yükleme animasyon sabitleri
- `line-path.tsx` — `LinePath` / `areaClosedD` SVG çizgi/alan path'leri
- `local-point.ts` — pointer olayı → koordinat dönüşümü
- `pattern-preset.tsx` — preset kataloğu + `renderPatternPreset` seçici
- `pattern-tile.tsx` — tek pattern tile bileşeni
- `reference-area-config.ts` — referans alan config çıkarma/hook
- `responsive-chart-label-count.ts` — genişliğe responsive etiket sayısı
- `use-animated-y-domains.ts` — animasyonlu Y domain hook'u
- `use-category-slots.ts` — kategori slot hesap hook'u
- `use-chart-interaction.ts` — hover/tooltip etkileşim hook'u
- `use-chart-phase-orchestrator.ts` — faz geçiş orkestrasyonu hook'u
- `use-scheduled-tooltip.ts` — zamanlanmış tooltip hook'u
- `visx-pattern.tsx` — VisX pattern sarmalayıcı
- `weekends.tsx` — hafta sonu gölgeleme bileşeni
- `x-axis.tsx` — X ekseni (en büyük kök dosya)
- `x-axis-hover.ts` — eksen hover yardımcıları
- `y-axis-scales.ts` — Y eksen ölçekleri
- `y-axis-ticks.ts` — Y tick hesapları
- `y-domain-utils.ts` — Y domain yardımcıları
- `legend/legend-context.tsx` — legend context/provider/hook'lar
- `gantt/index.ts` — tüm gantt alt bileşenlerinin barrel re-export'u
- `gantt/gantt-chart.tsx` — ana `GanttChart` bileşeni, slot tipleri, `layoutRow`
- `gantt/gantt-context.tsx` — gantt context + `useGantt`/`useGanttHover`
- `gantt/gantt-fill.tsx` — kind renk/gradient/pattern fill yardımcıları, `GanttLegend*`
- `gantt/gantt-rows.ts` — satır normalize/tip tanımları
- `gantt/gantt-scales.ts` — zaman ölçekleri (`GANTT_SCALES`, tick hesabı)
- `gantt/gantt-css.ts` — CSS var tabanlı konum yardımcıları (`ganttX`/`ganttWidth`)
- `gantt/gantt-pan.ts` — pan/zoom viewport mantığı
- `gantt/gantt-viewport.ts` — viewport durum yardımcıları
- `gantt/gantt-axis.tsx` — gantt üst/alt eksenleri
- `gantt/gantt-bars.tsx` — segment barları + `ganttSegmentProgress`
- `gantt/gantt-grid.tsx` — grid çizgileri
- `gantt/gantt-header.tsx` — başlık satırı
- `gantt/gantt-labels.tsx` — satır etiketleri
- `gantt/gantt-today.tsx` — "today" işareti
- `gantt/gantt-weekends.tsx` — hafta sonu katmanı
- `gantt/gantt-deadline.tsx` — deadline'ın gantt uyarlaması
- `gantt/gantt-dependencies.tsx` — bağımlılık okları
- `gantt/gantt-links.ts` — link/ilişki tip yardımcıları
- `gantt/gantt-connect.tsx` — bağlantı tutamaçları + `ganttNearStart`
- `gantt/gantt-tooltip.tsx` — gantt tooltip kutusu
- `gantt/gantt-scale-toggle.tsx` — ölçek değiştirme düğmesi
- `tooltip/index.ts` — tooltip barrel export
- `tooltip/tooltip-content.tsx` — `TooltipHeader` + `TooltipContent` (**LogGanttChart'ın tek
  doğrudan charts bağımlılığı**)
- `tooltip/chart-tooltip.tsx` — ana `ChartTooltip` bileşeni
- `tooltip/tooltip-box.tsx` — tooltip kutu sarmalayıcı
- `tooltip/cursor-tooltip-box.tsx` — imleç takipli tooltip kutusu
- `tooltip/tooltip-dot.tsx` — tooltip nokta işareti
- `tooltip/tooltip-indicator.tsx` — seri gösterge çipi
- `tooltip/date-ticker.tsx` — kayan tarih hapı (`DateTicker`)
- `tooltip/liquid-glass.tsx` — liquid-glass tooltip yüzeyi
- `tooltip/use-delayed-tooltip-data.ts` — gecikmeli tooltip veri hook'u (120ms)
- `tooltip/use-velocity-stretch.ts` — hızdan esneme animasyon hook'u
- `patterns/index.ts` — pattern barrel export
- `patterns/pattern.tsx` — temel `<Pattern>` SVG def bileşeni
- `patterns/constants.ts` — `PatternOrientation` sabitleri
- `patterns/lines.tsx` — çizgi pattern + `pathForOrientation`
- `patterns/circles.tsx` — daire pattern
- `patterns/hexagons.tsx` — altıgen pattern
- `patterns/waves.tsx` — dalga pattern
- `patterns/path.tsx` — özel path pattern
- `patterns/LICENSE-visx-pattern` — VisX pattern lisansı (kod değil)

## 8. Stiller, varlıklar ve kök dosyalar

- `src/index.css` — panelin tasarım sistemi (CSS değişkenleri, `--bg-color` vb.); bkz.
  `web/dashboard/DESIGN.md`. `src/bklit.css` — Bklit chart utility'leri; `tailwindcss/theme.css`
  + `utilities.css` import eder, `@source "./components/charts"` ile yalnızca charts ağacını
  tarar, preflight içermez (panelin kendi CSS'ine dokunmaz — başlık yorumu `bklit.css:1-4`).
- `P/Login.css`, `P/CommandManagement.css` — sayfa-özel stiller.
- `src/assets/{hero.png, react.svg, vite.svg}` — Vite şablonu artığı varlıklar; sayfa kodu
  bunları import etmez (grep ile doğrulandı, yalnızca dosya varlığı). `public/favicon.svg`,
  `public/foxy-bot-pp.webp`, `public/icons.svg` — `index.html:5` favicon olarak webp kullanır.
- `index.html` — `lang="tr"`, başlık "Kumiho Panel", Google Fonts (Fraunces, Manrope,
  Barlow Condensed, JetBrains Mono).
- `.env.example` — `VITE_API_BASE_URL` (/api eki dahil), `VITE_DISCORD_REDIRECT_URI`;
  boşsa `config.js` dev'de :3001/api, prod'da aynı-origin /api kullanır.
- `README.md` (dashboard kökü) — kullanıcıya dönük özet; sayfa listesi bir kısmı güncel
  değildir (örn. `Navbar.jsx`/`Sidebar.jsx` artık yok, yerlerine MainSidebar/LogSidebar var) —
  bu rehber esas alınmalıdır.
- `skills-lock.json` — araç kilidi dosyası, uygulama koduna etkisi yok.

## 9. API çağrı envanteri (konsolide)

Temel: `API_BASE_URL` (`config.js:19-22`), BannerUpload hariç hepsi axios global
timeout + Bearer interceptor'lı. `fetch` satırları ayrıca işaretli.

| Method | Path | Dosya:satır |
|---|---|---|
| POST | `/auth/refresh` `{refresh_token}` (interceptor) | `config.js:49` |
| GET | `/guilds` | `GuildContext.jsx:18` |
| GET | `/stats/{guildId}` (permission için) | `GuildContext.jsx:35` |
| GET | `/channels/{guildId}` | `GuildContext.jsx:52` |
| GET | `/roles/{guildId}` | `GuildContext.jsx:64` |
| GET | `/logs/{guildId}?start_time=&end_time=` | `L/LogSystemLayout.jsx:61-62` |
| GET | `/stats/{guildId}` | `P/OverviewPage.jsx:52` |
| GET | `/global_stats` | `P/LoginPage.jsx:34` |
| — | `discord.com/api/oauth2/authorize` (yönlendirme, PKCE) | `P/LoginPage.jsx:59,61` |
| POST | `/auth/discord/callback` `{code, redirect_uri, code_verifier}` | `P/CallbackPage.jsx:34` |
| GET | `/panel_auth/{guildId}` | `P/PanelAuthPage.jsx:155` |
| GET | `/discord-roles/{guildId}` | `P/PanelAuthPage.jsx:156` |
| GET | `/discord-members/{guildId}` | `P/PanelAuthPage.jsx:157` |
| POST | `/panel_auth/{guildId}` `{target_id, target_type, permission_level}` (ekle+güncelle) | `P/PanelAuthPage.jsx:187,215` |
| DELETE | `/panel_auth/{guildId}/{targetId}` | `P/PanelAuthPage.jsx:203` |
| POST (fetch) | `/upload-banner` FormData (token+file+6 ayar) | `P/BannerUpload.jsx:277` |
| GET | `/commands/{guildId}` | `P/CommandManagementPage.jsx:140` |
| GET | `/discord-roles/{guildId}` → fallback `/roles/{guildId}` → `{roles:[]}` | `P/CommandManagementPage.jsx:141-142` |
| POST | `/commands/{guildId}` | `P/CommandManagementPage.jsx:211` |
| POST | `/commands/category/{guildId}` | `P/CommandManagementPage.jsx:254` |
| POST | `/commands/category/{guildId}/roles` | `P/CommandManagementPage.jsx:319` |
| GET | `/forms/{guildId}` | `P/FormManagementPage.jsx:37` |
| GET | `/discord-channels/{guildId}` | `P/FormManagementPage.jsx:38` |
| GET | `/discord-roles/{guildId}` | `P/FormManagementPage.jsx:39` |
| PUT | `/forms/{guildId}/{form_id}` | `P/FormManagementPage.jsx:72` |
| POST | `/forms/{guildId}` | `P/FormManagementPage.jsx:74` |
| DELETE | `/forms/{guildId}/{form_id}` | `P/FormManagementPage.jsx:102` |
| POST | `/forms/{guildId}/{form_id}/summon` `{target_channel_id}` | `P/FormManagementPage.jsx:122` |
| GET | `/settings/{guildId}` | `P/SettingsPage.jsx:193` (+ ölü `C/SettingsModal.jsx:72`) |
| GET | `/channels/{guildId}` | `P/SettingsPage.jsx:205` |
| GET | `/discord-channels/{guildId}` | `P/SettingsPage.jsx:208` |
| GET | `/discord-roles/{guildId}` | `P/SettingsPage.jsx:215` |
| GET | `/discord-members/{guildId}` | `P/SettingsPage.jsx:219` |
| POST | `/settings/oda-kurulum/{guildId}` | `P/SettingsPage.jsx:232` |
| POST | `/settings/oda-kurulum/manual/{guildId}` | `P/SettingsPage.jsx:249` |
| DELETE | `/settings/oda-kurulum/{guildId}` | `P/SettingsPage.jsx:266` |
| POST | `/settings/tickets/{guildId}` | `P/SettingsPage.jsx:294` |
| POST | `/settings/{guildId}` `{setting_name, state}` | `P/SettingsPage.jsx:309` (+ ölü modal `:89`) |
| POST | `/channel-setting/{guildId}` `{column, channel_id}` | `P/SettingsPage.jsx:325` |
| GET | `/users/{guildId}/{userId}/roles` | `C/UserLookPanel.jsx:51` |
| GET | `/notes/{guildId}/{userId}` | `C/UserLookPanel.jsx:66` |
| POST | `/notes/{guildId}` `{user_id, note}` | `C/UserLookPanel.jsx:100` |
| DELETE | `/notes/{guildId}/{noteId}` | `C/UserLookPanel.jsx:114` |
| POST | `/actions/{guildId}` `{target_user_id, action_type, reason}` | `C/UserLookPanel.jsx:128` |
| GET (fetch) | `/voice_rooms/{channelId}` | `C/RoomAdminPanel.jsx:24` |
| DELETE (fetch) | `/voice_rooms/{channelId}` | `C/RoomAdminPanel.jsx:50` |
| POST (fetch) | `/voice_rooms/{channelId}/kick/{userId}` | `C/RoomAdminPanel.jsx:70` |
| GET | `/voice_settings/{userId}` | `C/RoomSettingsModal.jsx:24` |
| PATCH | `/voice_settings/{userId}[?guild_id=]` | `C/RoomSettingsModal.jsx:70` |

Backend karşılığı kontrolü: yukarıdaki çağrıların frontend kapsamındaki karşılıklarının
`web/api/main.py`'de tanımlı olduğu ayrıca doğrulandı (ör. `/logs` `:1026`, `/commands*`
`:1755,1783,1974,1993`, `/forms*` `:1819,1838,1863,1891,1901`, `/settings*`
`:555,602,1443,1479,1546,1626`, `/channel-setting` `:1663`, `/channels` `:1182`,
`/discord-channels` `:1213`, `/discord-roles` `:1589`, `/discord-members` `:1604`,
`/voice_rooms` `:1242,1341`, `/voice_settings` `:1260,1287`).

## 10. Durumu çalışan / eksik sayfalar tablosu

"Çalışan (statik)" = route'a bağlı, import hedefleri mevcut, bağımlılık `package.json`'da;
canlı build/istek kanıtı değildir. "Yarım/eksik" kanıtı satır referanslıdır.

| Sayfa | Route | Durum | Kanıt / not |
|---|---|---|---|
| OverviewPage | `/` | Çalışıyor; hata UX'i yarım | `P/OverviewPage.jsx:226-232` sonsuz loading |
| LoginPage | token'sız `*` | Çalışıyor | hardcode client-id (`:56`), home URL'i (`:70`) |
| CallbackPage | `/auth/callback` | Ana akış çalışıyor; kenarlar yarım | state-bypass `:26-29`, falsy-token spinner `:68-75`, redirect env uyumsuzluğu `:33` |
| PanelAuthPage | `/auth` | Çalışıyor (statik) | POST=upsert varsayımı `:215`; owner+guild yoksa sonsuz loading `:237-241` |
| BannerUpload | `/upload/:token` | Çalışıyor; yarım noktalar var | mock preview `:219`; CSS-var barColor `:203,270,438` |
| CommandManagementPage | `/commands` | Çalışıyor; 1 eksik, 2 zayıf | backend `roles/remove` kullanılmıyor (`main.py:2023`); rollback yok `:216-220`; `addRoleToCategory` guard'sız `:300` |
| FormManagementPage | `/forms` | Çalışıyor; guard eksik | Summon guard'sız `:216-223` |
| SettingsPage | `/logs/settings` | Çalışıyor; izin kontrolü yok | `guildPermission` okunmuyor `:167` |
| AppLogPage | `/logs/basvuru` | Çalışıyor (statik) | `onUserClick` ölü (`:22` destructure yok) |
| InviteLogPage | `/logs/davet` | Çalışıyor (statik) | leave dalı ölü `:58`; birebir matcher `:19` |
| MessageLogPage | `/logs/mesaj` | Çalışıyor (statik) | `onUserClick` almıyor |
| ModLogPage | `/logs/mod` | Çalışıyor (statik) | bilinmeyen tip `mod_slowmode`'a düşer `:26` |
| OdaLogPage | `/logs/oda` | Çalışıyor (statik) | katılımcı ayrıştırması metin-substring `:99-123` |
| RoleLogPage | `/logs/rol` | Çalışıyor (statik) | event filtresi yok (bilinçli, `:138-140`) |
| ServerLogPage | `/logs/sunucu` | Çalışıyor (statik) | `onUserClick` almıyor |
| TicketLogPage | `/logs/ticket` | Çalışıyor (statik) | `ticket_msg` etiketi ölü dal `:21-27,34` |
| VoiceLogPage | `/logs/ses` | Çalışıyor (statik) | ucu açık segmentler `nowTS` (`:94,127,136`) |
| WarnLogPage | `/logs/uyari` | Çalışıyor (statik) | — |
| SettingsModal (bileşen) | — | **Ölü kod** | çağıranı yok (`C/SettingsModal.jsx` tümü) |
| `U/time.js getPercent` | — | **Ölü kod** | yalnız tanım (`:21-28`) |

Ortak: 10 log sayfasının tamamı `LogPageLayout.hasAnyData` boş-durum mesajına bağlıdır;
`logs` prop'u boşsa Gantt hiç çizilmez. Olay-tipi string'leri backend üretimiyle birebir
uyuşmak zorundadır: Invite (`:19`), Ticket (`:34`), Message (`:20-21`) birebir eşleşme =
kırılgan; App (`:27`), Mod (`:44`), Warn (`:22`) substring = toleranslı.

## 11. Sık yapılan değişiklikler için adım adım rehber

### 11.1 Yeni bir log sayfası ekleme
1. `P/YeniLogPage.jsx` oluştur; `useLogFilter(logs,{typeFilter,eventMatcher,selectedEvents,
   selectedTags,reducer})` imzasını kopyala (örn. `P/WarnLogPage.jsx:14-38` izle).
2. Reducer'da satırları `LogGanttChart` formatına çevir: `{id,name,group?,onLabelClick?,
   segments:[{start,end,kind,progress,event}]}`; nokta olaylarda `pointSegment` kullan
   (`C/LogGanttChart.jsx:18-22`).
3. `EVENT_OPTIONS` (`{value,label,color}`) tanımla; `configFromOptions` (`:8-14`) ile grafiğe ver.
4. `LogPageLayout` ile sar (§5); `hasAnyData` hesabını reducer sonucundan türet.
5. `L/LogSystemLayout.jsx:11-21` importlarına ekle, `:188-197`'deki route listesine aynı prop
   paketiyle bağla.
6. `C/LogSidebar.jsx:10-22` nav listesine öğe ekle.
7. Tooltip fonksiyonunu kendi içinde yaz; ortak başlık için `TooltipHeader` import et
   (`charts/tooltip/tooltip-content`).
8. Kullanıcı tıklaması isteniyorsa satıra `onLabelClick` bağla → `onUserClick` prop'unu
   destructure et (App/Message/Server sayfalarındaki eksiklik bu yüzden var).

### 11.2 Yeni bir API çağrısı ekleme
1. Yolu mutlak yaz: `` `${API_BASE_URL}/...` `` (`config.js:19-22`); `/api` ekini ekleme,
   base zaten içerir.
2. Çağrıyı axios ile yap; `Authorization` header'ı yazma — request interceptor ekler
   (`config.js:25-34`). Ham `fetch` kullanacaksan Authorization'ı elle ekle veya doğrudan
   axios'a geç (RoomAdminPanel `:24-33` deseni örnektir).
3. 401/refresh akışına dokunma; hata durumunda `err.response?.data?.detail` desenini kullan
   (örn. `P/FormManagementPage.jsx:79`) ve mümkünse Optimistic state'i geri al
   (`P/SettingsPage.jsx:315` deseni).
4. `read` yetkisini UI'da kontrol et: handler başında `if (guildPermission==='read') return`
   (`P/CommandManagementPage.jsx:224` deseni) ve kontrolleri `disabled` yap (`:437`).
   Not: buna uymayan mevcut örnekler görev listesindedir (Form summon, SettingsPage).

### 11.3 Yeni bir ayar şalteri ekleme
1. `P/SettingsPage.jsx` içinde ilgili kategorinin `SETTINGS_MAP` girişine (`:90-138`)
   `{id, label}` ekle; id backend'in `setting_name` değeriyle aynı olmalı (`:309`).
2. State varsayılanı `settings` nesnesinden gelir (`:193` GET yanıtı); yeni alan backend
   yanıtında yoksa toggle her zaman kapalı görünür — backend tarafıyla birlikte değişmeli.
3. Kanal ataması gerekiyorsa kategorinin `CATEGORIES` (`:76-87`) `channelKey`'sını ve
   `channelSettings` alanını ekle; yazma `POST /channel-setting/{guild} {column, channel_id}`
   (`:325`) ile yapılır.

### 11.4 Yeni bir komut kategorisi/izin akışı
1. `POST /commands/{guild}` gövdesi `{command_name, is_enabled: 0|1,
   allowed_roles: JSON.stringify(roles)}` (`P/CommandManagementPage.jsx:211`); rol listesini
   JSON.stringify etmeden gönderme (backend parse'ı `:173-182`'deki karşılığı bekler).
2. Kategori toggle'ı `POST /commands/category/{guild} {commands[], is_enabled}` (`:254`).
3. Hata durumunda manuel rollback ekle — mevcut kod rollback yapmaz (`:216-220`); yeni kodda
   `SettingsPage` desenini (`:315`) kullan.

### 11.5 Log grafik davranışı (zoom/minimap/tag) değiştirme
1. Zaman penceresi tek kaynaktan gelir: `viewWindow` (LogSystemLayout `:41`) ← minimap
   (`C/TimelineMinimap.jsx:47-83`), zoom alanı (`C/TimelineZoomArea.jsx:41-55`),
   sayfa başlığındaki GlobalTimePicker → `fetchRange` (`C/GlobalTimePicker.jsx:28-48`).
   Değişiklik yaparken üçünü birlikte düşün; sayfa bileşenine yeni pencere state'i ekleme.
2. Etiket filtresi `selectedTags` (LogSystemLayout `:44-45`) → GlobalTagSelector (`:12-16`,
   ilk 15, tip sırası user>role>category>channel) → `useLogFilter` tag katmanı (`:49-58`).
   Yeni tag tipi eklenecekse üç yeri de güncelle.
3. Gantt tick/format değişikliği `C/LogGanttChart.jsx:40-46,191-197` (tick seçimi) ve
   `:131-169` (prepared memo) içindedir; `charts/gantt/**`'ye dokunma (kullanılmıyor).

### 11.6 Yeni bir sayfa/route ekleme
1. Token'lı ağaç (`App.jsx:34-53`): bileşeni import et, route'u doğru layout altına ekle
   (ana sayfalar MainLayout `:40-44`, log sayfaları LogSystemLayout `:185-199`).
2. Sayfaya guild gerekiyorsa `GuildContext`'ten `activeGuildId` al
   (`P/SettingsPage.jsx:167` deseni); provider dışı render'da context default'u olmadığı için
   çöker (`GuildContext.jsx:6`) — token'sız dalda context kullanma.
3. Nav öğesi: ana sayfalar `C/MainSidebar.jsx:12-17`, log sayfaları `C/LogSidebar.jsx:10-22`.

### 11.7 Kullanıcı detay paneline (UserLookPanel) alan ekleme
1. Panel `L/LogSystemLayout.jsx:211-217`'de modal olarak render edilir; tıklama zinciri
   `LogGanttChart:373` (label onClick) → sayfanın `onLabelClick`'i → `onUserClick`.
2. Yeni veri: `UserLookPanel` effect'lerine axios çağrısı ekle (`:51-69` deseni); tüm loglar
   `allLogs` prop'u ile gelir, istatistik hesabı `:31-44` içindedir.
3. Backend `{error}`/`{detail}` ayrımı için `C/RoomAdminPanel.jsx:8-12`'deki `getApiError`
   desenini kopyala (bu dalda paylaşılan `U/apiError.js` **yoktur**).

## 12. Bilinen riskler

1. **Auth guard token varlığıyla sınırlı** (`App.jsx:22,34`): süresi dolmuş token ilk render'da
   geçerli sayılır; kurtarma `config.js:64,75` hard redirect'ine bağlıdır.
2. **Refresh recursion / çift temizlik riski** (`config.js:37-79`): `_retry` yalnız orijinal
   istekte; `error.config` yoksa `:43` throw edebilir.
3. **CallbackPage state kontrolü koşullu** (`P/CallbackPage.jsx:26-29`): kayıtlı state yoksa
   eşleşme denetlenmez; falsy token'da sonsuz spinner (`:68-75`); Login ile redirect_uri env
   uyumsuzluğu (`:33` vs `LoginPage.jsx:57`).
4. **BannerUpload barColor varsayılanı bozuk** (`P/BannerUpload.jsx:203,270,438`): CSS değişkeni
   hex parse'ında NaN üretir; önizleme ve kaydedilen değer etkilenir.
5. **İzin kontrolleri sayfadan sayfaya tutarsız:** SettingsPage'te hiç yok (`:167`);
   Form summon guard'sız (`:216-223`); Command `addRoleToCategory` guard'sız (`:300`).
   Koruma backend'de uygulanmıyorsa yetkisiz yazma mümkündür (backend bu rehberin kapsamı dışı;
   frontend'den kanıtlanamaz).
6. **Komut sayfasında rollback yok** (`P/CommandManagementPage.jsx:216-220,258-259,323-324`):
   sunucu reddetse bile UI güncel görünür.
7. **Log olay tipi eşleşme kırılganlığı:** Invite/Ticket/Message birebir eşleşmelidir
   (`P/InviteLogPage.jsx:19`, `P/TicketLogPage.jsx:34`); Oda sayfası Türkçe metin substring'ine
   bağımlıdır (`P/OdaLogPage.jsx:99-123`); backend metin/tip değişimi sessizce veri kaybına yol açar.
8. **`useLogFilter` memo deseni** (`U/useLogFilter.js:12-22,73`): reducer kimliği değişimi tek
   başına yeniden hesaplama tetiklemez; closure'lar logs/events değişimine yaslanmalıdır.
9. **Overview/PanelAuth sonsuz loading kenarları:** stats hatasında
   (`P/OverviewPage.jsx:226-232`) ve owner+guild-yok durumunda (`P/PanelAuthPage.jsx:237-241`)
   hata/boş durumu gösterilmez.
10. **Ölü kod:** `C/SettingsModal.jsx` (çağıranı yok), `U/time.js:getPercent` (çağıranı yok),
    `charts/**` ağacının 72 dosyası (yalnız `tooltip-content.tsx` + dolaylıları kullanılır) ve
    `src/assets/{hero.png,react.svg,vite.svg}`. Silmeden önce grep ile tekrar doğrulanmalı.
11. **`PanelAuthPage` POST upsert varsayımı** (`P/PanelAuthPage.jsx:215-219`): ekle ve güncelle
    aynı endpoint; backend davranışı frontend'den kanıtlanamaz.
12. **SearchableSelect crash riski** (`P/PanelAuthPage.jsx:25-28`): name/username undefined ise
    `toLowerCase` patlar.
13. **README eskimesi:** dashboard `README.md`'deki `Navbar.jsx`/`Sidebar.jsx` listesi güncel
    değildir; bu rehber esas alınmalıdır.
14. **BannerUpload'da mount token doğrulaması yok** (`P/BannerUpload.jsx:196-252`): geçersiz
    token hatası yalnız Kaydet anında görünür.

## 13. Doğrulama notu (walkthrough)

Bu doküman yazılırken: (1) `web/dashboard/src` altındaki tüm `.jsx`/`.js` dosyaları sayıldı ve
her biri bölüm bölüm tarandı; (2) tüm axios/`fetch` çağrıları grep ile envantere çıkarıldı ve
§9 tablosuyla karşılaştırıldı; (3) `charts` importları grep ile doğrulandı — uygulama kodundan
yalnız `tooltip-content.tsx`'in kullanıldığı kanıtlandı; (4) alt taramalar üç paralel
incelemeye bölünerek (çekirdek/ana sayfalar, log+komut/form/ayar sayfaları, bileşenler+charts)
yapıldı ve bulguları bu dokümanda birleştirildi; (5) `U/apiError.js`'in bu çalıştırma dalında
bulunmadığı ayrıca doğrulandı (_room admin panelindeki lokal `getApiError` fonksiyonu ile
karıştırılmamalı). Kod dosyası değiştirilmemiş, yalnızca bu `.md` eklenmiştir; push/deploy
yapılmamıştır. Canlı build veya istek kanıtı üretilmemiştir — "çalışıyor" hükümleri statik
kanıta dayalıdır ve yukarıda açıkça bu şekilde işaretlenmiştir.
