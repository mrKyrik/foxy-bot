# Web Panel Developer Guide — `web/dashboard`

**Date and time: 2026-12-11 12:10 (Asia/Istanbul)**

> This document was written by reading all of the code under `web/dashboard`. Every claim
> is given with a `file:line` reference. The code was not changed; the "working / missing"
> judgments are based on static evidence (route/import presence, backend counterpart, test file),
> not live request/build evidence — this is stated separately where relevant.
> Paths refer to under `web/dashboard/`; abbreviations: `P:` = `src/pages/`,
> `C:` = `src/components/`, `L:` = `src/layouts/`, `U:` = `src/utils/`.

---

## 1. Architecture summary

- **Stack:** React 19.2 + Vite 5.4, React Router v7 (`react-router-dom`), axios 1.18,
  framer-motion, lucide-react, react-cropper/cropperjs (`package.json:22-36`).
  Build/dev/lint commands: `dev`, `build`, `lint`, `preview` (`package.json:9-14`).
- **Entry chain:** `index.html:18-19` (`#root` + module script) → `src/main.jsx:6,8-11`
  (`StrictMode > BrowserRouter > App`, `index.css` + `bklit.css` imports `:4-5`) →
  `src/App.jsx:21-54`.
- **Root configuration:** `vite.config.js` — `@vitejs/plugin-react` + `@tailwindcss/vite`,
  `@` → `./src` alias, dev server `allowedHosts: true`. `eslint.config.js` — js recommended +
  react-hooks + react-refresh, `dist` and `.oil-ui` ignore.
- **Routing:** Two trees based on token presence (`App.jsx:24-53`). Without a token only
  `/upload/:token`, `/auth/callback` and the wildcard (Login) are rendered (`:27-29`); with one,
  inside the `GuildProvider` wrapper (`:35`), `/` (MainLayout), `/commands`, `/forms`, `/auth`,
  `/logs/*` (LogSystemLayout) are opened (`:40-50`). There is no route guard; protection is token presence +
  the `config.js` interceptor's hard redirect on 401/403 (`config.js:61-76`).
- **State:** No Redux/Zustand. Global state is a single Context: `GuildContext`
  (`guilds`, `activeGuildId`, `guildPermission`, `channelMap`, `roleMap`).
  The data of the log pages and their time/tag state live in `LogSystemLayout` and are passed to the pages as props;
  none of the pages makes its own log request.
- **HTTP:** A single axios singleton is set up in `src/config.js`: 10s timeout (`:14`),
  the request interceptor adds `Bearer kumiho_token` to every request (`:25-34`), the response interceptor
  retries once on 401 via `POST /auth/refresh` (`:37-79`). Exceptions:
  `RoomAdminPanel.jsx` uses raw `fetch` (adds the Bearer manually, `:24-78`),
  `BannerUpload.jsx:277` uses tokenless public `fetch`.
- **Data-layer separation rule:** The backend counterpart is in `web/api/main.py`; in this guide,
  where deemed necessary, the backend line is also given while listing frontend calls.

## 2. Data flow diagram (text)

```
Authentication:
LoginPage.handleLogin (P/LoginPage.jsx:43-66)
  -> PKCE verifier/challenge + randomUUID state -> sessionStorage (pkce_verifier, oauth_state)
  -> discord.com/api/oauth2/authorize (scope=identify guilds, S256) -> browser redirect
CallbackPage effect (P/CallbackPage.jsx:13-56)
  -> POST {API_BASE_URL}/auth/discord/callback {code, redirect_uri, code_verifier}
  -> localStorage: kumiho_token (+ kumiho_refresh_token) -> window.location.href='/'
App.jsx:22 reads kumiho_token on first render -> if a token exists, GuildProvider + the main routes

Guild context (GuildContext.jsx):
  GET /guilds (:18) -> guilds[]; if none registered, the first guild is active + localStorage kumiho_active_guild (:21-24)
  GET /stats/{activeGuildId} (:35) -> guildPermission ('read' default, :37, also the error at :41)
  GET /channels/{id} (:52) -> channelMap {id->name}; GET /roles/{id} (:64) -> roleMap {id->name}
  changeGuild(id) (:79-82) -> state + storage; consumers re-run their effects

Log flow (the main job):
LogSystemLayout.fetchData (L/LogSystemLayout.jsx:49-118)
  GET /logs/{activeGuildId}?start_time=&end_time= (:61-62)
  -> signature dedupe (length+first/last id, :65-70) -> setLogs + l.ts mutation (:86)
  -> availableTags derivation :85-112 (user/admin/role/channel/category maps)
  -> the same prop package to every log page: {logs, viewWindow, setViewWindow, globalRange,
     selectedTags, onUserClick} (:188-197)
Every log page:
  useLogFilter(logs, {typeFilter, eventMatcher, selectedEvents, selectedTags, reducer}) (U/useLogFilter.js:4-10)
  -> rows/segments with the reducer -> LogGanttChart {rows, config, viewWindow, links?}
  -> row label click -> onLabelClick -> LogSystemLayout.onUserClick
  -> UserLookPanel modal (L/LogSystemLayout.jsx:211-217)

Write flows (all via axios; the config.js interceptor adds the header):
  CommandManagementPage -> POST /commands/{guild}, /commands/category/{guild}, .../roles
  FormManagementPage    -> POST/PUT/DELETE /forms/{guild}[/{id}], POST .../summon
  SettingsPage          -> POST /settings/{guild}, /channel-setting/{guild},
                           /settings/oda-kurulum..., /settings/tickets/{guild}
  PanelAuthPage         -> POST/DELETE /panel_auth/{guild}[/{targetId}]
  UserLookPanel         -> POST /notes/{guild}, DELETE /notes/{guild}/{noteId},
                           POST /actions/{guild}
  RoomAdminPanel (fetch)-> GET/DELETE /voice_rooms/{channelId}, POST .../kick/{userId}
  RoomSettingsModal     -> GET/PATCH /voice_settings/{userId}
  BannerUpload (fetch)  -> POST /upload-banner (FormData, with token, public)
```

## 3. Core files

### `src/main.jsx` (14 lines)
There are no function components. Renders into `#root` (`:8`), imports `index.css` + `bklit.css`
(`:4-5`), wraps `App` with `StrictMode > BrowserRouter` (`:9-13`). Caller: `index.html:19`.
No network call. Note: `StrictMode` double-runs effects in dev — this comes back as a double-POST
risk in CallbackPage (`P/CallbackPage.jsx:13-56`, no guard).

### `src/App.jsx` (56 lines) — `App()` `:21-54`, no props, returns JSX
- Who calls it: only `main.jsx:6`.
- `authToken` is read from `localStorage.kumiho_token` on first render (`:22`); the only writer
  is `MainSidebar.handleLogout` (`C/MainSidebar.jsx:23-25`, chain: `App.jsx:39` →
  `L/MainLayout.jsx:10`). Whether it has expired is not checked here.
- Tokenless branch (`:24-32`): `/upload/:token` → BannerUpload (`:27`), `/auth/callback` →
  CallbackPage (`:28`), `*` → LoginPage (`:29`).
- Token branch (`:34-53`): `GuildProvider` wrapper (`:35`); `/upload/:token` still open (`:37`);
  under `/`, MainLayout + index OverviewPage (`:40`), `commands` (`:41`), `forms` (`:42`),
  `auth` (`:43`); `/logs/*` → LogSystemLayout (`:47`); `*` → `Navigate /` (`:50`).
- No network call. Status: works (static).

### `src/config.js` (79 lines) — side-effect module, exports no function
- `API_BASE_URL` (`:19-22`): `VITE_API_BASE_URL` > if localhost `http://<host>:3001/api` >
  in production same-origin `/api`. Old constant `GUILD_ID` commented out (`:9`).
- `axios.defaults.timeout = 10000` (`:14`).
- Request interceptor (`:25-34`): adds `Authorization: Bearer <kumiho_token>` to every request (`:27-29`).
- Response interceptor (`:37-79`): on 401 with no `_retry`, `POST /auth/refresh {refresh_token}`
  (`:49`); writes the new tokens (`:51-54`), repeats the original request with the new header (`:56-57`);
  refresh fail → delete 3 keys + hard redirect to `/` (`:61-65`); if no refresh token or 403 →
  same cleanup+redirect (`:71-76`).
- Those importing this file for its side effect: `GuildContext.jsx:3`,
  `L/LogSystemLayout.jsx:23`, `P/{LoginPage:3, CallbackPage:4, OverviewPage:7,
  PanelAuthPage:6, BannerUpload:7, CommandManagementPage:5, FormManagementPage:6,
  SettingsPage:6}`, `C/{RoomAdminPanel:4, RoomSettingsModal:6, SettingsModal:4,
  UserLookPanel:7}`.
- **Risk:** axios calls with a relative path do not use this base; all calls in this panel are in
  `${API_BASE_URL}/...` form (API table below). Since the refresh request also goes through the same
  interceptors, the `_retry` flag is only on the original request (`:44`) — the refresh's
  401 can trigger a second attempt; `catch` (`:59`) stops it but a double cleanup/redirect
  side effect is possible (`:61-65` + `:71-76`). If there is no `error.config`, `originalRequest._retry`
  (`:43`) can throw.

### `src/GuildContext.jsx` (89 lines)
- Export: `GuildContext = createContext()` (`:6`, **no default value** — destructuring `useContext`
  outside the Provider crashes), `GuildProvider({children})` (`:8-89`) →
  value `{guilds, activeGuildId, changeGuild, guildPermission, channelMap, roleMap}` (`:85`).
- State: `guilds[]`, `activeGuildId` (localStorage `kumiho_active_guild`, `:10`),
  `guildPermission='read'` (`:11`), `channelMap/roleMap` (`:12-13`).
- `fetchGuilds` (effect, `:16-29`): `GET /guilds` (`:18`); if the list is non-empty, set it; if there is no registered
  guild, make the first one active + write it to storage (`:21-24`). Effect deps `[activeGuildId]` (`:31`)
  → when the active guild changes, the guild list is also fetched again (unnecessary refetch).
- Permission effect (`:33-44`): `GET /stats/{activeGuildId}` (`:35`) →
  `guild_permission || 'read'` (`:37`); on error → `'read'` (`:41`).
- Name maps (`:47-77`): `GET /channels/{id}` (`:52`, `channel_id||id → channel_name||name`)
  and `GET /roles/{id}` (`:64`); `cancelled` flag (`:49,76`); errors are silently swallowed (`:62,74`).
- `changeGuild(id)` (`:79-82`): updates state+storage, no return value.
- Caller: `App.jsx:18,35`. Consumers: `C/DiscordMention:5, C/MainSidebar:9,
  C/RoomSettingsModal:10, C/UserLookPanel:11, L/LogSystemLayout:27,
  P/CommandManagementPage:123, P/FormManagementPage:9, P/OverviewPage:45,
  P/PanelAuthPage:140, P/SettingsPage:167`.

### `src/layouts/MainLayout.jsx` (29 lines) — `MainLayout({setAuthToken})` `:5`
`MainSidebar` (`:10`, prop forward) + `Outlet` (`:13-22`,
key=`location.pathname`) inside a `motion.div` wrapper. Caller: `App.jsx:39`. No network.

### `src/layouts/LogSystemLayout.jsx` (222 lines) — `LogSystemLayout()` `:26`, no props
- Context: `activeGuildId` (`:27`). State: `logs[]` (`:30`), `fetchRange` (last 7 days,
  `isLive:true, hours:168`, `:36-40`), `globalRange`/`viewWindow` (`:41-42`),
  `selectedTags` (`:44-45`), `selectedUserForLook` (`:33`).
- `fetchData()` (`:49-118`, no parameters, reads state closure): in live mode shifts the window
  to `Date.now()-hours` (`:54-57`); if no guild, return (`:59`);
  **`GET /logs/{activeGuildId}?start_time=&end_time=`** (`:61-62`). Signature dedupe: if length and
  first/last id are the same, only update `setGlobalRange` and exit (`:65-70`). Mutates logs
  `l.ts = l.timestamp` (`:86`); produces `availableTags` from the user/admin/role/channel/category maps
  (`:85-112`, role event `event_type.includes('role'|'rol')`, `:95`).
- Polling effect (`:120-159`): deps `[fetchRange, activeGuildId]`; if live+tab visible, every 10s
  `setInterval(fetchData)` (`:127-134`), stop/start with `visibilitychange` (`:143-158`).
- Render: `LogSidebar` (`:164`), header + `GlobalTimePicker` (`:180`, hidden if `/settings`
  `:29,174`), internal `Routes` (`:185-199`): index+`*` → `ses` (`:186-187`),
  the same prop package to all of the `ses/mesaj/mod/sunucu/uyari/ticket/basvuru/davet/rol/oda` pages
  (`:188-197`), `settings` → SettingsPage with no props (`:198`); below, `TimelineMinimap`
  (`:204`); `UserLookPanel` modal (`:211-217`).
- Caller: `App.jsx:47` (`/logs/*`).
- Note: the `*` route is defined before the specific routes (`:187`) but in React Router a static route
  takes precedence over the splat, so it works. `fetchData` enters the interval as a closure.

## 4. Pages

Common rule: Unless otherwise stated, log pages do **not** make their own axios/fetch; data
comes as a prop from `LogSystemLayout`. `CommandManagementPage`, `FormManagementPage`,
`SettingsPage`, `OverviewPage`, `PanelAuthPage` make their own requests; `BannerUpload`
uses raw `fetch`.

### `P/OverviewPage.jsx` (237 lines) — `OverviewPage()` `:44`, no props; route `/`
- `EVENT_TYPE_MAP` (`:10-42`): ~30 event_type → `{label, color, icon}`.
- Helpers: `formatEventInfo(eventType)` (`:73-75`, unknown → `{label: eventType ||
  'Bilinmeyen İşlem'}`); `relativeTime(ts)` (`:78-90`, if none `'Bilinmiyor'`);
  `logRouteFor(eventType='')` (`:93-106`, prefix → `/logs/...`; `mod_msg` goes to message `:95`,
  `:104`'s `BAN/mod_ban` check is a harmless dead branch since it goes to the same destination).
- `fetchStats()` (`:49-59`): **`GET /stats/{activeGuildId}`** (`:52`) → `setStats(res.data)`;
  if no guild, close loading (`:50`). Effect (`:61-69`): mount + guild change + 10s interval.
  Button is manual refresh (`:124-129`).
- Render: 3 counters `total_warns/total_admin_actions/total_logs` (`:143-154`,
  `Number(...||0).toLocaleString('tr-TR')`); `recent_logs` (`:158-216`) `<a href={logRouteFor}>`
  (`:178-184`), `UserAvatar` (`:188`), ADMIN chip (`:198`), `relativeTime` (`:211`);
  if empty, DitherFox "Henüz kayıt yok" (`:218-224`).
- **Missing evidence:** on fetch error `stats` stays null and the UI in every case shows "Defter açılıyor…"
  (`:226-232`) — the error state is not shown, infinite loading.
- Caller: `App.jsx:40`.

### `P/LoginPage.jsx` (123 lines) — `LoginPage()` `:8`, no props; tokenless `*`
- `generateCodeVerifier()` (`:12-19`): 32 bytes `crypto.getRandomValues` → returns base64url.
- `generateCodeChallenge(verifier)` (`:21-29`, async): SHA-256 digest → returns base64url.
- Mount effect (`:31-41`): **`GET /global_stats`** (`:34`) → `stats{total_guilds,total_users}`
  (`:9,104-109`); error only to console (`:37`).
- `handleLogin()` (`:43-66`, async): produces a PKCE pair + `crypto.randomUUID()` state,
  writes `sessionStorage.pkce_verifier/oauth_state` (`:53-54`); builds the Discord authorize URL
  (`:59`, scope=`identify guilds`, `code_challenge_method=S256`; only `redirect_uri`
  encoded) and redirects via `window.location.href` (`:61`). `clientId`: if no env, hardcode
  `'1514724443824328744'` (`:56`); `redirectUri`: if no env, origin+`/auth/callback` (`:57`).
- "Ana Sayfaya Dön" hardcode `https://foxy-bot.duckdns.org` (`:70`).
- Caller: `App.jsx:29`.

### `P/CallbackPage.jsx` (78 lines) — `CallbackPage()` `:8`, no props; `/auth/callback`
- Effect (`:13-56`): `code/state` from query (`:14-15`); if no code, error (`:17-21`); if a registered state
  exists, matching is required (`:26-29`) — **if there is no registered state the check is skipped** (security half-measure).
- `exchangeCode()` (`:31-53`): **`POST /auth/discord/callback {code, redirect_uri,
  code_verifier}`** (`:34-38`); on success delete session keys, write `kumiho_token` (+ if present
  `kumiho_refresh_token`), `window.location.href='/'` (`:39-48`). Error →
  `err.response.data.detail || message` (`:51`).
- **Half-measures:** (a) if `res.data.token` is falsy, neither error nor redirect — infinite spinner
  (`:68-75`); (b) `redirect_uri` here is hardcode origin+`/auth/callback` (`:33`), LoginPage uses env
  `VITE_DISCORD_REDIRECT_URI` (`LoginPage.jsx:57`) — if a custom redirect is defined, the two
  sides become incompatible; (c) `navigate` only on the error button (`:63`); StrictMode dev double-effect →
  double-POST risk (no guard, `:13-56`).
- Caller: `App.jsx:28`.

### `P/PanelAuthPage.jsx` (463 lines) — `/auth`; two components
#### `SearchableSelect({items, type, value, onChange, placeholder})` `:10-137`
Closing on outside click (`:15-23`); `filteredItems` = `toLowerCase().includes` over
`type==='role' ? item.name : item.username` (`:25-28`) — **crashes if name/username undefined**.
On selection `onChange(item.id)` + close+reset (`:94-98`); role color
`#${color.toString(16)}` (`:117-119`); user avatar CDN URL (`:106`).
#### `PanelAuthPage()` `:139-461`, no props
- Context `activeGuildId, guildPermission` (`:140`). State: permissions/roles/members
  (`:141-143`), `newTargetId/Type('role')/Permission('read')` (`:147-149`).
- `fetchData()` (`:151-169`): with `Promise.all`, **`GET /panel_auth/{guild}`** (`:155`),
  **`GET /discord-roles/{guild}`** (`:156`), **`GET /discord-members/{guild}`** (`:157`);
  if one fails, collective error ("Veriler yüklenirken bir hata oluştu.", `:165`).
- Gate effect (`:171-179`): fetch only if `guildPermission==='owner'`; otherwise owner-error
  screen (`:243-258`). **Edge:** owner + no guild yet → `loading=true` infinite (`:237-241`).
- `handleAddPermission(e)` (`:182-198`): `preventDefault`, `!newTargetId` guard (`:184`),
  **`POST /panel_auth/{guild} {target_id, target_type, permission_level}`** (`:187-191`);
  then `fetchData()`.
- `handleDelete(targetId)` (`:200-211`): after `confirm`,
  **`DELETE /panel_auth/{guild}/{targetId}`** (`:203-205`) — no type in the path.
- `handlePermissionChange(targetId, targetType, newLevel)` (`:213-225`): **same POST** as addition
  (`:215-219`) — the upsert assumption cannot be proven from the frontend; the backend decides.
- `getEntityName(id, type)` (`:227-235`): `find(r.id===id)` strict equality; if the type does not match, silently
  id fallback (%{id}).
- Form/table UI: permission options only `read/write` (`:321-322,432-433`); row key
  `${type}-${id}` (`:389`).
- Caller: `App.jsx:43`.

### `P/BannerUpload.jsx` (473 lines) — `/upload/:token` public page
- Constants `CARD_W=900, CARD_H=250` (`:9-10`).
- `drawRoundRect(ctx,x,y,w,h,r)` (`:13-26`): draws a rounded-rect path, no return value.
  `hexToRgbStr(hex, fallback='16,185,129')` (`:28-37`): `#RGB/#RRGGBB` → `"r,g,b"`;
  on non-hex input `parseInt(...16)=NaN` → returns `"NaN,NaN,NaN"` (does not fall into catch).
- `renderCard(canvas,bgImage,opts)` (`:39-135`): to a 900×250 canvas, bg (+`ctx.filter blur`
  clamp 0-20 `:49-59`) / purple gradient fallback (`:60-66`), black overlay (clamp 0-85 `:69`),
  generic silhouette avatar (`:83-92`, real Discord avatar is not drawn), border ring (`:94-98`),
  name (`:105`), `Lvl {level} | #{rank}` (`:111`), XP bar+text (`:114-134`).
- `ColorPicker({label,value,onChange,icon})` (`:148-169`): native color input + regex
  (`/^#[0-9a-fA-F]{0,6}$/`, `:160`) text input.
  `SliderPicker({label,value,onChange,min,max,unit,icon,accentColor='var(--accent-purple)'})`
  (`:171-189`). `Divider()` (`:191-193`), no parameters.
- `BannerUpload()` (`:196-471`), no props; `token=useParams()` (`:197`).
  `optsRef.current` is assigned during render (`:217-220`) and **preview data is a fixed mock**:
  `username:'Kyrik', level:16, rank:2, xp:1414, needed:3700` (`:219`).
  cropped canvas). `onFileChange(e)` (`:242-252`): shared drag-drop/input, `image/*` + ≤5MB
  check (`:247-248`), FileReader → `image` state.
- `handleSave()` (`:254-287`): if no cropper, error (`:255-258`); `getCroppedCanvas(900×250)`
  (`:260`) → `toBlob('image/png')` → FormData: `token, file=banner.png, bar_color,
  (`:260`) → `toBlob('image/png')` → FormData: `token, file=banner.png, bar_color,
  border_color, border_width, overlay_opacity, name_color, blur_amount` (`:268-275`) →
  **`fetch POST /upload-banner`** (`:277`, `AbortSignal.timeout(30000)`), response `res.json()`
  (`:278`), `ok` → success screen (`:290-306`), error → `data.detail` (`:280`).
  **fetch, not axios** — no interceptor/auth header (public token design); on a non-JSON
  response `res.json()` throws, generic "Sunucuya bağlanılamadı" (`:281-282`).
- **Proven bug candidate:** `barColor` initial value is the CSS variable `'var(--accent-purple)'`
  (`:203`, reset is the same `:438`) — `hexToRgbStr` converts this to NaN (preview XP bar/level
  color is invalid) and if the user does not touch it, this string is also sent to the backend (`:270`);
  it is also given to `ColorPicker`'s color input (`:156`). `borderColor/nameColor` are proper hex.
- No token-verification GET on mount — the invalid-token error only returns on Save.
- Caller: `App.jsx:27,37` (open in both branches).

### Log pages — common framework
Who calls it: `L/LogSystemLayout.jsx:11-21` imports them; routes are `:188-198`.
Same prop package to all: `{logs, viewWindow, setViewWindow, globalRange, selectedTags,
onUserClick}`. Common components: `LogPageLayout` (title/icon/filter strip/empty-state),
`LogGanttChart` (`configFromOptions`, `pointSegment`), `TooltipHeader`
(`charts/tooltip/tooltip-content`). All use `useLogFilter` (see §6).
`span = viewWindow[1]-viewWindow[0]` for point-segment width (e.g.
`P/AppLogPage.jsx:42`).

#### `P/AppLogPage.jsx` (96) — Application
`kindOf(ev)` (`:15-20`): accept/approve → `basvuru_accept`, reject/deny → `basvuru_reject`,
else create. Filter: `type.includes('app'||'basvuru')` (`:26`); matcher
`selected.some(se=>type.includes(se.replace('basvuru_','')))` (`:27`, partial match).
Reducer (`:30-38`): grouping by `category_name` (if none "Genel Başvuru") → rows (`:44-49`)
`pointSegment`. Tooltip: time+user+`details_obj.text||details` (`:70-90`).
⚠️ Does not take/use the `onUserClick` prop (no destructure, `:22`) — user click is dead.

#### `P/InviteLogPage.jsx` (79) — Invite
Filter `invite|davet` (`:18`); matcher **exact** `selected.includes(type)` (`:19`) → if the backend
type is outside `invite_create/invite_use`, the event drops. No reducer; rows are
`channel_name||username||'Genel'` (`:27-32`), on user-based rows
`onLabelClick→onUserClick({id,name,avatar_url})` (`:52`). ⚠️ The `isLeave =
leave|quit` check in the Tooltip (`:58`) exists but there is **no** leave event in EVENT_OPTIONS (`:9-12`) — dead branch.

#### `P/MessageLogPage.jsx` (146) — Message
Filter `type.startsWith('msg_')` (`:20`); types `msg_delete/msg_edit` (`:10-13`).
Reducer (`:24-38`): category → channel hierarchy; channel name `resolveChannelName` (`:28`),
`channel_deleted` flag (`:32-34`). `useEffect` (`:42-55`): first category auto-opens.
`toggleCategory` (`:57-59`). Tooltip (`:104-136`): on delete `details_obj.content` +
`mod_username` (`:119-121`); on edit old (strikethrough)/new content (`:125-126`); row name
`channelDisplayLabel(channel,{hashPrefix:true})` (`:98`). ⚠️ Does not take `onUserClick`.

#### `P/ModLogPage.jsx` (121) — Moderator
`kindOf` (`:18-27`): softban > ban > kick > timeout > slowmode > role; **unknown type
falls to `mod_slowmode`** (`:26`, misclassification risk). Filter (`:34-37`): `mod_*` **or**
`log.source==='admin'`. Matcher (`:38-46`): `se.replace('mod_','')` substring.
Reducer (`:48-58`): based on `user_id` (authorized user); every row `onLabelClick` (`:69`). Tooltip
target+time+reason (`:92-115`).

#### `P/OdaLogPage.jsx` (341) — Private room (most complex log page)
Types are exact matches (`:26-32`, `oda_create/delete/update/participant`). Two-stage reducer
(`:35-132`): (1) `channel_id→owner` map (`:37-48`); (2) participant events are written to the owner group
(`:58-63`). Participant is converted to a session by **text content**:
`katıldı/ayrıldı/Kamerasını açtı/…` substring (`:99-123`) — if the backend text changes it silently
breaks. Helpers: `toggleRoom` (`:139-141`), `settingsTooltip` (`:143-169`),
`sessionTooltip` (`:171-194`), `participantRows` (`:196-214`, camera/stream segments
`oda_camera/oda_stream` kinds; not in EVENT_OPTIONS, manually added in `ganttConfig` `:216-220`).
Components: `RoomAdminPanel` (inline row management, `:321`, only
`lastChannelId && !isDeleted`), `RoomSettingsModal` (`:331-336`), `UserAvatar` (`:259`).
Indirect HTTP (components, not the page — see §5).

#### `P/RoleLogPage.jsx` (236) — Role
`sessionSegments(sessions, meta)` (`:17-24`), `sessionTooltip` (`:26-47`). Filter:
`type.includes('role') && source!=='admin'` (`:53`). **No eventMatcher/selectedEvents**;
`LogPageLayout` gets `eventOptions={null}` (`:138-140`) — no event-type filter in the UI (tabbed
design). Reducer (`:55-100`): user/role/global three views at the same time; `roleId` resolution
(`:62-66`, role_name > numeric → `Rol <@&id>` > details trimming). add/give → open session,
remove/take → close session (`:78-95`). 3 tabs (`:105-123`); `UserAvatar` (`:156`),
`DiscordMention` (`:179`).

#### `P/ServerLogPage.jsx` (118) — Server configuration
`kindOf/actionOf` (`:16-22`): create/add/oluşturuldu|eklendi → create; delete/remove/silindi →
delete; else update. Filter `srv_*|channel|emoji` (`:28`); matcher looks at both the type and the details text,
`srv_perm` → update (`:29-41`). Reducer has 3 fixed categories (`:44-62`). Tooltip
resolves `<@&>/<@>` with `DiscordMention` (`:107`). ⚠️ Does not take `onUserClick`.

#### `P/TicketLogPage.jsx` (97) — Ticket
`kindOf` (`:15-20`, close/claim/else-create), `actionOf` (`:21-27`, msg → "Mesaj" label exists
but since matcher `:34` is exact-match, `ticket_msg` will be **filtered out** — label is a dead branch).
Rows channel → user fallback (`:43-47`); `onUserClick` (`:67`).

#### `P/VoiceLogPage.jsx` (243) — Voice
`channelLabel` wrapper (`:18`, uses U/channelLabel). Filter `ses_*|voice*` (`:24`);
matcher (`:25-32`): switch_join/leave → `ses_move`, camera_on/off → `ses_camera`,
stream_on/off → `ses_stream` mapping. Reducer (`:35-90`): channel → user → session;
join/leave + camera/stream sub-ranges (`:69-87`); `portalList` separately stores switch events
(`:62,67`). Combined chart (`:96-145`): row `(channel,user)`,
`group=channelLabel` (`:105`). Switch arrows are `links` (`:147-178`): sessions that close and open back-to-back,
if the gap is `-5000..30000ms` (`:168`) a link is drawn (`LogGanttChart links=` prop `:199`).
Portal tooltip (`:227-233`). Open-ended camera/stream segments are closed with `nowTS` (`:94,127,136`).

#### `P/WarnLogPage.jsx` (138) — Warning
`kindOf` (`:14`, remove → `warn_remove` else add). Filter `uyari|warn` (`:21`); matcher substring
(`:22`). Reducer (`:25-38`): `{parsedGlobal, parsedAdmin}` dual view; 2 tabs (Global/Admin)
`headerRight` (`:60-73,111`); rows bind `onUserClick` (`:56,118`).

### `P/CommandManagementPage.jsx` (575) — `/commands`
Subcomponent: `RoleSearch` (`:10-120`, props `{roles, onSelect, placeholder, disabled,
currentRoles}`; query+excluding-selected filter `:26-32`, close-on-outside-click `:15-23`, color dot
`:102-106`). State: `categories, activeCategory, globalSearch, savingId, guildRoles,
roleCache, roleColorCache` (`:124-131`). Context: `activeGuildId, guildPermission` (`:123`).

HTTP calls:

| Line | Call | Purpose |
|---|---|---|
| `:140` | `GET /commands/{guild}` | categories + permissions |
| `:141` | `GET /discord-roles/{guild}` → if error `:142` `GET /roles/{guild}` → if that also errors `{roles:[]}` | fallback chain |
| `:211` | `POST /commands/{guild} {command_name, is_enabled(0/1), allowed_roles:JSON.stringify}` | update single command |
| `:254` | `POST /commands/category/{guild} {commands[], is_enabled}` | category master toggle |
| `:319` | `POST /commands/category/{guild}/roles {commands[], role_id}` | bulk roles for category |

Functions: `fetchCommandPerms` (`:133-201`, Promise.all, allowed_roles JSON-parse
`:173-182`, if not in DB `is_enabled:true` assumption `:185`, select first category `:193-195`) ·
`updateCommandAPI` (`:208-221`) · `toggleCommand` (`:223-236`) · `toggleMasterCategory`
(`:238-263`) · `addRoleToCommand` (`:265-283`) · `removeRoleFromCommand` (`:285-298`) ·
`addRoleToCategory` (`:300-328`) · `getFilteredCommands` (`:333-341`) · `categoryRoles`
useMemo (`:343-350`). Returns: handlers are void; error only to console.

Status/gaps: Backend has `POST /commands/category/{guild}/roles/remove` (`web/api/main.py:2023`)
but the frontend **never calls it** — there is no UI to remove a role from a category. ⚠️ **No rollback:**
after optimistic state, error is only `console.error` (`:216-220,258-259,323-324`); even if the server
rejects it, the UI may look open. ⚠️ `addRoleToCategory` (`:300`) has **no** `guildPermission==='read'`
guard (the other 4 mutators do `:224,239,266,286`); since RoleSearch is `disabled` in the UI
(`:437`) the practical effect is limited. Permission: if `read`, toggles are closed (`:452-457,493-498`),
role chip X hidden (`:525`), RoleSearch disabled (`:554`).

### `P/FormManagementPage.jsx` (411) — `/forms`
Type mapping: 1 Normal, 2 Role Selection, 4 Automatic Publishing (`:148-153,271-275`).
State `:10-31`: `forms, channels, roles, isModalOpen, isEditing, formError,
isSummonModalOpen, activeForm, formData{form_id,title,channel_id,form_type:1,action_target,
auto_approve:1,questions:[''],roles:[]}, summonChannel`.

HTTP calls:

| Line | Call | Purpose |
|---|---|---|
| `:37` | `GET /forms/{guild}` | list |
| `:38` | `GET /discord-channels/{guild}` | target/summon channel options |
| `:39` | `GET /discord-roles/{guild}` | type-2 role selection |
| `:72` | `PUT /forms/{guild}/{form_id}` cleanedData | editing |
| `:74` | `POST /forms/{guild}` cleanedData | creation |
| `:102` | `DELETE /forms/{guild}/{form_id}` | deletion, with confirm |
| `:122` | `POST /forms/{guild}/{form_id}/summon {target_channel_id}` | send to Discord |

Functions: `fetchData` (`:33-48`, Promise.all; `setForms(formsRes.data)` `:41` — response
assumed to be an array) · `handleCreateForm` (`:58-81`, required fields `:61-64`, filter empty questions
`:67-70`, error `error.response?.data?.detail` `:79`) · `openEditModal` (`:83-97`) ·
`handleDelete` (`:99-108`) · `openSummon/handleSummon` (`:110-128`) ·
`handleQuestionChange/addQuestion/removeQuestion` (`:130-139`, max 5 questions in UI `:337`) ·
`handleRoleToggle` (`:141-146`, max 25 roles `:144`) · `getFormTypeName` (`:148-153`).
⚠️ **Summon button has no permission guard** (`:216-223`) — while create/edit/delete are bound to the `owner|write` condition
(`:164,194,224`), "Gönder (Summon)" is visible to everyone. UI: card grid (`:188-239`),
create/edit modal (`:242-375`, ID disabled while editing `:261`, type-4 publish channel+auto_approve
`:289-307`, type-2 role chips+auto_approve `:309-332`), summon modal (`:378-406`).

### `P/SettingsPage.jsx` (773) — `/logs/settings` (LogSystemLayout `:198`)
Constants: `CATEGORIES` (`:76-87`, 10 categories, each one's `channelKey` = DB column),
`SETTINGS_MAP` (`:90-138`, per-category on/off toggle list). Subcomponents:
`MultiSelectDropdown` (`:9-73`, props `{options[{value,label,color}], selected, onChange}`;
outside-click close `:13-21`, toggle `:23-29`), `MotionToggle` (`:140-164`, framer-motion switch,
keyboard-supported `:147`). State `:167-186`.

HTTP calls:

| Line | Call | Purpose |
|---|---|---|
| `:193` | `GET /settings/{guild}` | settings+channels+private_voice+ticket_settings |
| `:205` | `GET /channels/{guild}` | log channel options |
| `:208` | `GET /discord-channels/{guild}` | categories+voice_channels |
| `:215` | `GET /discord-roles/{guild}` | ticket role options |
| `:219` | `GET /discord-members/{guild}` | ticket user options |
| `:232` | `POST /settings/oda-kurulum/{guild}` (no body) | automatic room setup |
| `:249` | `POST /settings/oda-kurulum/manual/{guild} {category_id, hub_id}` | manual setup |
| `:266` | `DELETE /settings/oda-kurulum/{guild}` | room system teardown |
| `:294` | `POST /settings/tickets/{guild}` ticketSettings | ticket settings |
| `:309` | `POST /settings/{guild} {setting_name, state:'on'/'off'}` | toggle |
| `:325` | `POST /channel-setting/{guild} {column, channel_id}` | log channel assignment |

Functions: loading effect (`:188-226`, 5 GET Promise.all `:223`; only the discord-*
calls have their own catch `:213,217,221`, settings/channels have no catch → collective catch
`:224`) · `handleSetupPrivateVoice` (`:229-240`) · `handleManualSetupPrivateVoice`
(`:242-261`) · `handleDeletePrivateVoice` (`:263-274`) · `handleTicketSettingChange`
(`:276-278`) · `getParsedArray` (`:280-288`, JSON string → array, if broken single-element) ·
`handleTicketSave` (`:291-302`) · `toggleSetting` (`:304-317`) · `handleChannelChange`
(`:319-335`).
UI: room-setup panel (`:382-~560`, automatic setup `:396`, manual selection `:452-478`, teardown
`:429`, room log channel `:505-506`), general category view (`:561-645`, channel select
`:580-581`, toggles `:626-639`), ticket setup (`:646-743`, category_id `:654`,
support/admin role+user MultiSelect+JSON.stringify `:665-691`, log channel `:696`,
panel_title/desc `:709-724`, save `:731`), applications section only redirects to `/forms`
(`:745-763`, `navigate` `:754`).
⚠️ **No permission check at all:** `guildPermission` is not even read (`:167` reads only `activeGuildId`).
Mutations are open to everyone at the UI level; protection is entirely left to the backend.
✅ `toggleSetting` (`:315`) and `handleChannelChange` (`:331`) **roll back** on error
(this is the difference from the Command page).

## 5. Components (`src/components/*.jsx`)

### `C/LogGanttChart.jsx:99-455` (default export) + helper exports
- **Role:** log timeline in Bklit-Gantt visual language; ms-domain, single shared axis
  (`:82-98` comment). If no data, `null` (`:246`).
- **Props:** `rows=[]` (`{id, name, description?, avatarUrl?, group?, onLabelClick?,
  dependencies?, segments:[{start, end|null, kind, progress, event}]}`), `config`,
  `title='Etkinlik'`, `labelWidth=200`, `viewWindow`, `deadline`, `links=[]`
  (`[{sourceRowId, sourceStart, targetRowId, targetStart}]`), `renderTooltip`,
  `bodyHeight=null` (`:99-109`).
- **Internal flow:** width with `ResizeObserver` (`:114-121`); label narrowing on narrow screens (min
  108px, `<640px`) (`:125-129`); `prepared` memo: clipping to viewWindow, segment sorting,
  capping the open-ended one at the domain end, %4/5min padding (`:131-169`); group headers (`:173-187`);
  tick selection 5-14 tick target, 1min→30 days (`:40-46,191-197`); weekend shading (`:199-208`);
  `links` → elbow SVG arrow paths (`:210-244,411-423`); hover: pointer → time/row/segment
  mapping (`:266-291`); tooltip position clamp (`:293-299`).
- **Render:** top axis + "Today" badge (`:342-352`), body (group `:358-365`, clickable row label
  `:373`, track/bar, `progress<1` white overlay `:400-402`, thin bar `h=8` for camera/stream `kind` `:396-397`),
  bottom axis (`:428-431`), deadline red hatch (`:328-330`), weekend hatch (`:319-321`).
  weekend hatch (`:319-321`).
- **Tooltip:** `renderTooltip({event, row, segment:{...Date}, date})` (`:438`); otherwise default
  `TooltipHeader` + `fmtDay` range (`:442-452`).
- **Helper exports:** `configFromOptions(options=[])` → `[{value,label,color}] →
  {value:{label,color||var(--chart-1..5)}}` (`:8-14`); `pointSegment(ts,kind,event,spanMs) →
  {start, end, kind, progress:1, event}` duration `max(span/120,60s)` (`:18-22`).
- **Callers:** 10 log pages, all inside `LogPageLayout`: `P/VoiceLogPage.jsx:4` (only
  `configFromOptions`), the other 9 import both.
- **Only direct charts dependency:** `TooltipHeader` ← `charts/tooltip/tooltip-content`
  (`:2`). Does **not** import `charts/gantt/**` subcomponents; does its own render manually
  (`:334-454`).
- No axios. Helpers: `UserAvatar`, `parseTimestamp` (U/time), `TooltipHeader`.

### `C/UserLookPanel.jsx:10-348` — user detail drawer
- **Role:** Portal, panel sliding in from the right (`data-panel="user-look"`, `:164-174`). `!user → null` (`:142`).
- **Props/context:** `{user, allLogs, onClose}`; `GuildContext.activeGuildId` (`:11`);
  close with ESC (`:86-90`).
- **Computations:** `userLogs` = from allLogs where `user_id|admin_id===user.id`, new→old (`:22-28`);
  `stats` = msg/voice/mod+warn+ban+kick counting (`:31-44`); `getEventMeta(type) → {icon,color,bg}`
  (`:145-152`); `parseDetails(log) → content|"Mesajı Düzenledi:"+new_content|channel_name|
  role_name|details` (`:154-162`).
- **HTTP (5, axios):** `GET /users/{guild}/{user}/roles` (Bearer header manually, `:51-54`);
  `GET /notes/{guild}/{user}` → `notes, current_admin_id, is_owner` (`:66-69`);
  `POST /notes/{guild} {user_id, note}` (`:100-103`); `DELETE /notes/{guild}/{noteId}` (`:114`);
  `POST /actions/{guild} {target_user_id, action_type, reason}` (`:128-132`, mute/kick/ban
  buttons `:225-233`). Note-deletion permission: `n.admin_id===currentAdminId || isOwner` (`:270`).
  Note: notes/actions calls send no header (the config.js interceptor still adds the Bearer;
  the manual header in the roles call is a redundant repetition — evidence: `:51-54` vs `:66+`).
- **UI:** profile+roles (`:186-221`), stat cards (`:237-250`), notes (`:254-296`),
  last 100 log timeline (`:299-342`, `formatTime` `:326`).
- **Caller:** `L/LogSystemLayout.jsx:8` (import); triggered by `LogGanttChart` row-label
  clicks (`C/LogGanttChart.jsx:373`).

### `C/SettingsModal.jsx:64-213` — ⚠️ DEAD COMPONENT
- **Role:** Server log toggle modal. **Props:** `{isOpen, onClose, guildId}`; `!isOpen → null` (`:100`).
- **Constant:** `SETTINGS_MAP:6-62` — 6 categories, 19 toggle ids (`msg_delete_on`…`role_remove_on`).
- **HTTP:** `GET /settings/{guildId}` → `res.data.settings` (`:72-74`);
  `POST /settings/{guildId} {setting_name, state:"on"|"off"}` (`:89-92`), optimistic update +
  revert on error (`:81-98`).
- **Caller: none** — in a scan of all of `src`, only its own definition. SettingsPage does the same job
  by itself. A live reference must be re-checked before deletion.

### `C/RoomSettingsModal.jsx:9-216` — user private voice-room settings modal
- **Role:** Portal + AnimatePresence (`:80-215`). **Props:** `{isOpen, onClose, userId, userName}`;
  ESC close (`:57-62`); `GuildContext` (`:10`).
- **State/defaults:** `{room_name, user_limit:0, bitrate:64000, is_locked, is_hidden}` (`:11-17`).
- **HTTP:** `GET /voice_settings/{userId}` (`:24`, on error/empty `"{userName}'in Odası"`
  default `:35-41`); `PATCH /voice_settings/{userId}[?guild_id=...] settings` (`:67-71`).
- **UI:** room name (`:124-130`), limit slider 0-99 (`:139-145`), bitrate 8-96kbps (`:154-160`),
  lock/hidden toggle (`:165-191`).
- **Caller:** `P/OdaLogPage.jsx:7,331`.

### `C/RoomAdminPanel.jsx:14-178` — live room status + admin operations
- **Props:** `{channelId}` (the caller also passes `guildId` but it is unused:
  `P/OdaLogPage.jsx:321`). Helper: `getApiError(data, fallback)` — FastAPI `{error}`/`{detail}`
  merging (`:8-12`, in-file local function; `U/apiError.js` does **not** exist in this branch).
- **HTTP:** `fetch` (not axios), all with `Bearer kumiho_token` + 10s timeout:
  `GET /voice_rooms/{channelId} → liveData` (`:24-33`); `DELETE /voice_rooms/{channelId}`
  (confirm) (`:50-58`); `POST /voice_rooms/{channelId}/kick/{userId}` (`:70-78`, on success
  `fetchLiveData()` refreshes).
- **UI:** loading (`:87-93`), error (`:95-101`), capacity (`user_limit===0 ? "Sınırsız"`) +
  bitrate (`:125-138`), member list (video/stream/mute/deaf emoji `:157-162`), kick button
  (`:163-169`). `UserAvatar` (`:152`).
- **Caller:** `P/OdaLogPage.jsx:6,321`.

### `C/MainSidebar.jsx:8-101` — main panel sidebar
**Props:** `{setAuthToken}`. Context: `{guilds, activeGuildId, changeGuild, guildPermission}`
(`:9`). Nav fixed 4 items (`:12-17`); if `owner`, splice "Yetkilendirme `/auth`" into 3rd place
(`:19-21`); server `<select> → changeGuild` (`:43-54`); logout: delete token + `setAuthToken(null)`
(`:23-26`). Caller: `L/MainLayout.jsx:3`.

### `C/LogSidebar.jsx:7-63` — log sidebar + global tag selector
**Props:** `{availableTags, selectedTags, setSelectedTags}` → passes to `GlobalTagSelector`
(`:60`). Nav 11 items `/logs/ses|mesaj|mod|sunucu|rol|oda|uyari|ticket|basvuru|davet|settings`
(`:10-22`); "Ana Panele Dön" full-page `<a href="/">` (`:53-55`). Caller:
`L/LogSystemLayout.jsx:5`.

### `C/LogPageLayout.jsx:7-76` — common skeleton of all log pages
**Props:** `{title, icon, iconColor, eventOptions, selectedEvents, setSelectedEvents,
viewWindow, setViewWindow, globalRange, hasAnyData, emptyMessage, children, headerRight}`
(`:7-21`). Composition: title (`React.cloneElement(icon,{size:24,color})` `:32`) → if any
`EventCheckboxFilter` (`:38-42`) → `TimelineZoomArea` (`:45`) → if empty `DitherFox(190)` +
emptyMessage (`:47-56`), if full stagger `children` (`:57-71`). Callers: 10 log pages.

### `C/GlobalTagSelector.jsx:5-128` — sidebar tag selector
**Props:** `{availableTags, selectedTags, setSelectedTags}` (tag: `{id, type, name?,
avatar_url?}`). `filteredTags`: excluding selected ones, name/id search, type order
`user>role>category>channel`, first 15 (`:12-16`); `handleSelect/handleRemove` with id+type
(`:18-26`); close on outside click (`:28-36`); type colors (`:38-44`), icons (user →
`UserAvatar`) (`:46-52`). Selected capsules (`:58-73`), dropdown opening upward (`:92-124`).
No axios. Caller: `C/LogSidebar.jsx:4,60`.

### `C/GlobalTimePicker.jsx:11-146` — time-range picker
**Props:** `{setFetchRange}` — single output. Preset `applyPreset(hours) → setFetchRange({start,
end, isLive:true, hours})` (`:28-35`; presets 1h/24h/7d/30d `:4-9`); custom
`applyCustom → {start, end, isLive:false}`, if `start>=end` then `alert` (`:37-48`).
Caller: `L/LogSystemLayout.jsx:7`.

### `C/TimelineMinimap.jsx:3-187` — bottom minimap
**Props:** `{globalRange, viewWindow, setViewWindow}`; if neither, `null` (`:11`); if duration 0,
86400000ms safety (`:18`). Pointer: pan (`:24-29`), left (`:31-37`) / right (`:39-45`) handle
(min window 1000ms `:74,80`), on move boundary clamp + `setViewWindow` (`:47-83`), on up release capture
(`:85-90`). Local `formatTime → "GG/AA SS:dd"` (`:93-96`) — does not use the one in U/time.
Caller: `L/LogSystemLayout.jsx:6`.

### `C/TimelineZoomArea.jsx:3-94` — zoom by right-click dragging on the chart
**Props:** `{children, viewWindow, setViewWindow, globalRange}`. Only `button===2` starts it
(`:14`), context menu is prevented (`:9-11`); drags under `<10px` are ignored (`:35`); on release,
new `[z0,z1]` from percentage (`:41-48`); double-click resets with `setViewWindow(globalRange)` (`:51-55`);
drag overlay (`:78-91`). Caller: `C/LogPageLayout.jsx:3,45`.

### `C/DiscordMention.jsx:4-77` — converts mention text to a chip
**Props:** `{text}`; `!text → null` (`:9`). Regex `<(@!|@&|@|#)(\d+)>` (`:11`); `#` →
from `channelMap` `#name` / "silinmiş kanal" (`:30-34`); `@&` → `roleMap` (`:35-39`); `@` →
`@kullanıcı-{id[0:4]}` (`:40-42`). Context: `GuildContext.channelMap/roleMap` (`:5-7`).
Callers: `P/ServerLogPage.jsx:6`, `P/RoleLogPage.jsx:9`.

### `C/UserAvatar.jsx:7-58` — avatar with fallback
**Props:** `{src, userId, alt='', size=40, style, className, onClick, title, ...props}`.
`getDefaultDiscordAvatar(userId)` (U/discord `:18`); reset when `src/userId` changes (`:22-26`);
on `onError` falls back to the default once (`:28-33`); in case of error `alt=''` (`:40`).
Callers (most common): `C/LogGanttChart:381, C/UserLookPanel:187, C/RoomAdminPanel:152,
C/GlobalTagSelector:47, P/OdaLogPage:8, P/RoleLogPage:6, P/OverviewPage:6, P/PanelAuthPage:5`.

### `C/EventCheckboxFilter.jsx:3-68` — event-type filter chips
**Props:** `{options:[{value,label,color?}], selectedEvents, setSelectedEvents}`.
`toggleOption` add/remove (`:4-10`); keyboard Enter/Space accessibility (`:32`).
Caller: only `C/LogPageLayout.jsx:4,38`.

### `C/DitherFox.jsx:20-48` / `C/TailMark.jsx:18-40` — decorative SVG marks
`DitherFox({width=240, className, style})` — 9-dot tail arc, lime `#65A30D`
(`:8-18,32-46`). `TailMark({size=40, className})` — brush arc, `var(--color-cyan)`
(`:6-16,28-38`). Callers: DitherFox → `LogPageLayout:53`, `LoginPage`, `OverviewPage`;
TailMark → `MainSidebar:31`, `LogSidebar:27`.

## 6. Hooks and helpers

### `src/hooks/useLogFilter.js` (74 lines) — heart of all log pages
- **Signature:** `useLogFilter(logs, { typeFilter, eventMatcher, selectedEvents, selectedTags,
  reducer })` (`:4-10`) → `{ parsed, earliest, latest, filteredLogs }` (`:72`).
- **Flow:** (1) typeFilter (`:41`) → (2) eventMatcher (only if selectedEvents is filled,
  `:44-46`) → (3) tag filter (`:49-58`: user → `user_id/admin_id/inviter_id`; channel →
  `channel_id`; role → `role_id || channel_id || details.includes(tag.name)`; category →
  `category_id`) → sorting (`:32`) → **mutation** of each log `log.ts = parseTimestamp(...)`
  (`:60-61`) → `reducer(filteredLogs)` if present, otherwise plain list (`:70`).
- **Critical pattern:** `typeFilter/eventMatcher/reducer` are kept in a ref with "latest-ref"
  (`:12-22`, deliberate eslint-disable comments `:13,17,21`) but `useMemo` deps are only
  `[logs, eventsKey, tagsKey]` (`:73`); eventsKey/tagsKey are comma-separated strings (`:24-25`). That is,
  if the reducer identity changes, the memo does **not** refresh — pages rely on logs/events changing
  by making the reducer an inline closure.
- **Callers:** all 10 log pages (one call in each). On an empty result
  `earliest = Number.MAX_SAFE_INTEGER` remains (`:28`) — callers do not use it, they only take `parsed`.

### `U/time.js`
| Function | Behavior / caller |
|---|---|
| `parseTimestamp(tsString)` (`:1-11`) | null/'Z'/'null' → 0; number → number; "space→T" + append `Z` (`:4-7`); invalid → 0 |
| `formatTime(ts)` (`:13-19`) | `tr-TR` HH:mm:ss; falsy → `""` |
| `getPercent(ts, timeMin, timeMax)` (`:21-28`) | Out of range −10/110, zero-range 0. **Called nowhere** (definition only) — dead code |

Callers: `parseTimestamp` → `useLogFilter:60`, `LogGanttChart:19`. `formatTime` → tooltips of the 10 log
pages + `UserLookPanel:326`.

### `U/discord.js`
`getDefaultDiscordAvatar(userId)` (`:11-23`): `(BigInt(id)>>22n)%6` →
`cdn.discordapp.com/embed/avatars/N.png`; on error/empty → `0.png`. Single caller: `C/UserAvatar.jsx:18`.

### `U/channelLabel.js`
| Item | Behavior |
|---|---|
| `UNKNOWN_CHANNEL_LABEL='Bilinmeyen Kanal'` (`:4`) | constant |
| `resolveChannelName(log)` (`:7-8`) | `channel_name \|\| details_obj.channel_name \|\| null` |
| `isChannelDeleted(channel)` (`:10-11`) | `deleted \|\| channel_deleted` |
| `channelDisplayLabel(channel, {hashPrefix})` (`:19-24`) | if no name (or name==id) → "Bilinmeyen Kanal"; deleted+named → `Silinmiş kanal (<ad>)`; active → name or `# ad` |

`U/channelLabel.test.mjs` — channelLabel's 3 behaviors + resolve order are tested with 4 node:test cases
(working evidence). Callers: `MessageLogPage`, `VoiceLogPage` (wrapper `:18`).

### `src/lib/utils.ts`
`cn(...inputs: ClassValue[]): string` (`:4-6`) — `clsx` + `tailwind-merge` combination, single export.
Used by: `charts/tooltip/tooltip-content.tsx:4`. The app's `.jsx` files do not use it.

## 7. `src/components/charts/**` — embedded Bklit library (75 files)

**Critical finding:** The only direct import from the app's `.jsx` files into this tree is
`TooltipHeader` ← `charts/tooltip/tooltip-content.tsx`: `LogGanttChart.jsx:2` and each of the 10 log
pages (e.g. `VoiceLogPage.jsx:5`). Indirect chain:
`tooltip-content.tsx:4` → `@/lib/utils.cn`, `:5` → `../chart-formatters.intFmt`.
The remaining 72 files are **not used** from app code; they are the embedded @bklit
library importing among themselves. `gantt/index.ts:1-129` re-exports all of them. The `@source`
scan in `bklit.css:7` is for Tailwind class generation, not a JS dependency.

File-by-file responsibility (one line each):

- `chart-context.tsx` — general chart context/store/hooks (`ChartProvider`, `useChart`, `useYScale`…)
- `chart-config-context.tsx` — spring/config context, defaults, `resolveTooltipBoxMotion`
- `chart-formatters.ts` — date/number formatters (`intFmt` — indirect LogGantt dependency)
- `chart-phase.ts` — loading/ready phase constants and resolvers
- `background.tsx` — patterned background layer components
- `date-ranges.ts` — weekend range/computation helpers (`computeWeekendRanges`…)
- `date-pill-store.ts` — date-pill registration/listening store
- `deadline.tsx` — deadline line component (gantt-deadline uses this)
- `decimate-time-series.ts` — series decimation, point limit based on width
- `fast-path.ts` — fast SVG path generator (`fastShapePath`)
- `filter-data-by-x-domain.ts` — data clipping/extent resolution by x-domain
- `generate-chart-skeleton-data.ts` — fake data generation for the loading skeleton
- `indicator-fade.ts` — vertical fade gradient stop/edge resolution
- `line-loading-timing.ts` — line loading animation constants
- `line-path.tsx` — `LinePath` / `areaClosedD` SVG line/area paths
- `local-point.ts` — pointer event → coordinate conversion
- `pattern-preset.tsx` — preset catalog + `renderPatternPreset` selector
- `pattern-tile.tsx` — single pattern tile component
- `reference-area-config.ts` — reference area config extraction/hook
- `responsive-chart-label-count.ts` — label count responsive to width
- `use-animated-y-domains.ts` — animated Y domain hook
- `use-category-slots.ts` — category slot computation hook
- `use-chart-interaction.ts` — hover/tooltip interaction hook
- `use-chart-phase-orchestrator.ts` — phase transition orchestration hook
- `use-scheduled-tooltip.ts` — scheduled tooltip hook
- `visx-pattern.tsx` — VisX pattern wrapper
- `weekends.tsx` — weekend shading component
- `x-axis.tsx` — X axis (largest root file)
- `x-axis-hover.ts` — axis hover helpers
- `y-axis-scales.ts` — Y axis scales
- `y-axis-ticks.ts` — Y tick computations
- `y-domain-utils.ts` — Y domain helpers
- `legend/legend-context.tsx` — legend context/provider/hooks
- `gantt/index.ts` — barrel re-export of all gantt subcomponents
- `gantt/gantt-chart.tsx` — main `GanttChart` component, slot types, `layoutRow`
- `gantt/gantt-context.tsx` — gantt context + `useGantt`/`useGanttHover`
- `gantt/gantt-fill.tsx` — kind color/gradient/pattern fill helpers, `GanttLegend*`
- `gantt/gantt-rows.ts` — row normalization/type definitions
- `gantt/gantt-scales.ts` — time scales (`GANTT_SCALES`, tick computation)
- `gantt/gantt-css.ts` — CSS-var-based position helpers (`ganttX`/`ganttWidth`)
- `gantt/gantt-pan.ts` — pan/zoom viewport logic
- `gantt/gantt-viewport.ts` — viewport state helpers
- `gantt/gantt-axis.tsx` — gantt top/bottom axes
- `gantt/gantt-bars.tsx` — segment bars + `ganttSegmentProgress`
- `gantt/gantt-grid.tsx` — grid lines
- `gantt/gantt-header.tsx` — header row
- `gantt/gantt-labels.tsx` — row labels
- `gantt/gantt-today.tsx` — "today" marker
- `gantt/gantt-weekends.tsx` — weekend layer
- `gantt/gantt-deadline.tsx` — gantt adaptation of deadline
- `gantt/gantt-dependencies.tsx` — dependency arrows
- `gantt/gantt-links.ts` — link/relationship type helpers
- `gantt/gantt-connect.tsx` — connection handles + `ganttNearStart`
- `gantt/gantt-tooltip.tsx` — gantt tooltip box
- `gantt/gantt-scale-toggle.tsx` — scale change button
- `tooltip/index.ts` — tooltip barrel export
- `tooltip/tooltip-content.tsx` — `TooltipHeader` + `TooltipContent` (**LogGanttChart's only
  direct charts dependency**)
- `tooltip/chart-tooltip.tsx` — main `ChartTooltip` component
- `tooltip/tooltip-box.tsx` — tooltip box wrapper
- `tooltip/cursor-tooltip-box.tsx` — cursor-following tooltip box
- `tooltip/tooltip-dot.tsx` — tooltip dot marker
- `tooltip/tooltip-indicator.tsx` — series indicator chip
- `tooltip/date-ticker.tsx` — sliding date pill (`DateTicker`)
- `tooltip/liquid-glass.tsx` — liquid-glass tooltip surface
- `tooltip/use-delayed-tooltip-data.ts` — delayed tooltip data hook (120ms)
- `tooltip/use-velocity-stretch.ts` — stretch-from-velocity animation hook
- `patterns/index.ts` — pattern barrel export
- `patterns/pattern.tsx` — base `<Pattern>` SVG def component
- `patterns/constants.ts` — `PatternOrientation` constants
- `patterns/lines.tsx` — line pattern + `pathForOrientation`
- `patterns/circles.tsx` — circle pattern
- `patterns/hexagons.tsx` — hexagon pattern
- `patterns/waves.tsx` — wave pattern
- `patterns/path.tsx` — custom path pattern
- `patterns/LICENSE-visx-pattern` — VisX pattern license (not code)

## 8. Styles, assets and root files

- `src/index.css` — the panel's design system (CSS variables, `--bg-color` etc.); see
  `web/dashboard/DESIGN.md`. `src/bklit.css` — Bklit chart utilities; imports `tailwindcss/theme.css`
  + `utilities.css`, scans only the charts tree with `@source "./components/charts"`, contains no preflight
  (does not touch the panel's own CSS — header comment `bklit.css:1-4`).
- `P/Login.css`, `P/CommandManagement.css` — page-specific styles.
- `src/assets/{hero.png, react.svg, vite.svg}` — leftover assets from the Vite template;
  page code does not import these (verified by grep, file existence only). `public/favicon.svg`,
  `public/foxy-bot-pp.webp`, `public/icons.svg` — `index.html:5` uses webp as favicon.
- `index.html` — `lang="tr"`, title "Kumiho Panel", Google Fonts (Fraunces, Manrope,
  Barlow Condensed, JetBrains Mono).
- `.env.example` — `VITE_API_BASE_URL` (including the /api suffix), `VITE_DISCORD_REDIRECT_URI`;
  if empty, `config.js` uses :3001/api in dev, same-origin /api in prod.
- `README.md` (dashboard root) — user-facing summary; part of the page list is outdated
  (e.g. `Navbar.jsx`/`Sidebar.jsx` no longer exist, MainSidebar/LogSidebar are in their place) —
  this guide should be taken as the basis.
- `skills-lock.json` — tool lock file, no effect on app code.

## 9. API call inventory (consolidated)

Base: `API_BASE_URL` (`config.js:19-22`), except BannerUpload all with axios global
timeout + Bearer interceptor. `fetch` lines are marked separately.

| Method | Path | File:line |
|---|---|---|
| POST | `/auth/refresh` `{refresh_token}` (interceptor) | `config.js:49` |
| GET | `/guilds` | `GuildContext.jsx:18` |
| GET | `/stats/{guildId}` (for permission) | `GuildContext.jsx:35` |
| GET | `/channels/{guildId}` | `GuildContext.jsx:52` |
| GET | `/roles/{guildId}` | `GuildContext.jsx:64` |
| GET | `/logs/{guildId}?start_time=&end_time=` | `L/LogSystemLayout.jsx:61-62` |
| GET | `/stats/{guildId}` | `P/OverviewPage.jsx:52` |
| GET | `/global_stats` | `P/LoginPage.jsx:34` |
| — | `discord.com/api/oauth2/authorize` (redirect, PKCE) | `P/LoginPage.jsx:59,61` |
| POST | `/auth/discord/callback` `{code, redirect_uri, code_verifier}` | `P/CallbackPage.jsx:34` |
| GET | `/panel_auth/{guildId}` | `P/PanelAuthPage.jsx:155` |
| GET | `/discord-roles/{guildId}` | `P/PanelAuthPage.jsx:156` |
| GET | `/discord-members/{guildId}` | `P/PanelAuthPage.jsx:157` |
| POST | `/panel_auth/{guildId}` `{target_id, target_type, permission_level}` (add+update) | `P/PanelAuthPage.jsx:187,215` |
| DELETE | `/panel_auth/{guildId}/{targetId}` | `P/PanelAuthPage.jsx:203` |
| POST (fetch) | `/upload-banner` FormData (token+file+6 settings) | `P/BannerUpload.jsx:277` |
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
| GET | `/settings/{guildId}` | `P/SettingsPage.jsx:193` (+ dead `C/SettingsModal.jsx:72`) |
| GET | `/channels/{guildId}` | `P/SettingsPage.jsx:205` |
| GET | `/discord-channels/{guildId}` | `P/SettingsPage.jsx:208` |
| GET | `/discord-roles/{guildId}` | `P/SettingsPage.jsx:215` |
| GET | `/discord-members/{guildId}` | `P/SettingsPage.jsx:219` |
| POST | `/settings/oda-kurulum/{guildId}` | `P/SettingsPage.jsx:232` |
| POST | `/settings/oda-kurulum/manual/{guildId}` | `P/SettingsPage.jsx:249` |
| DELETE | `/settings/oda-kurulum/{guildId}` | `P/SettingsPage.jsx:266` |
| POST | `/settings/tickets/{guildId}` | `P/SettingsPage.jsx:294` |
| POST | `/settings/{guildId}` `{setting_name, state}` | `P/SettingsPage.jsx:309` (+ dead modal `:89`) |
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

Backend-counterpart check: the counterparts, within frontend scope, of the calls above were
separately verified to be defined in `web/api/main.py` (e.g. `/logs` `:1026`, `/commands*`
`:1755,1783,1974,1993`, `/forms*` `:1819,1838,1863,1891,1901`, `/settings*`
`:555,602,1443,1479,1546,1626`, `/channel-setting` `:1663`, `/channels` `:1182`,
`/discord-channels` `:1213`, `/discord-roles` `:1589`, `/discord-members` `:1604`,
`/voice_rooms` `:1242,1341`, `/voice_settings` `:1260,1287`).

## 10. Working / missing status table for pages

"Working (static)" = bound to a route, import targets exist, dependency in `package.json`;
not live build/request evidence. "Half-done/missing" evidence is line-referenced.

| Page | Route | Status | Evidence / note |
|---|---|---|---|
| OverviewPage | `/` | Works; error UX half-done | `P/OverviewPage.jsx:226-232` infinite loading |
| LoginPage | tokenless `*` | Works | hardcode client-id (`:56`), home URL (`:70`) |
| CallbackPage | `/auth/callback` | Main flow works; edges half-done | state-bypass `:26-29`, falsy-token spinner `:68-75`, redirect env mismatch `:33` |
| PanelAuthPage | `/auth` | Works (static) | POST=upsert assumption `:215`; infinite loading if owner+no guild `:237-241` |
| BannerUpload | `/upload/:token` | Works; has half-done points | mock preview `:219`; CSS-var barColor `:203,270,438` |
| CommandManagementPage | `/commands` | Works; 1 missing, 2 weak | backend `roles/remove` unused (`main.py:2023`); no rollback `:216-220`; `addRoleToCategory` guardless `:300` |
| FormManagementPage | `/forms` | Works; guard missing | Summon guardless `:216-223` |
| SettingsPage | `/logs/settings` | Works; no permission check | `guildPermission` not read `:167` |
| AppLogPage | `/logs/basvuru` | Works (static) | `onUserClick` dead (no destructure at `:22`) |
| InviteLogPage | `/logs/davet` | Works (static) | leave branch dead `:58`; exact matcher `:19` |
| MessageLogPage | `/logs/mesaj` | Works (static) | does not take `onUserClick` |
| ModLogPage | `/logs/mod` | Works (static) | unknown type falls to `mod_slowmode` `:26` |
| OdaLogPage | `/logs/oda` | Works (static) | participant parsing is text-substring `:99-123` |
| RoleLogPage | `/logs/rol` | Works (static) | no event filter (deliberate, `:138-140`) |
| ServerLogPage | `/logs/sunucu` | Works (static) | does not take `onUserClick` |
| TicketLogPage | `/logs/ticket` | Works (static) | `ticket_msg` label is a dead branch `:21-27,34` |
| VoiceLogPage | `/logs/ses` | Works (static) | open-ended segments `nowTS` (`:94,127,136`) |
| WarnLogPage | `/logs/uyari` | Works (static) | — |
| SettingsModal (component) | — | **Dead code** | no caller (all of `C/SettingsModal.jsx`) |
| `U/time.js getPercent` | — | **Dead code** | definition only (`:21-28`) |

Common: all 10 log pages depend on the `LogPageLayout.hasAnyData` empty-state message;
if the `logs` prop is empty the Gantt is never drawn. Event-type strings must match backend production
exactly: Invite (`:19`), Ticket (`:34`), Message (`:20-21`) exact match =
fragile; App (`:27`), Mod (`:44`), Warn (`:22`) substring = tolerant.

## 11. Step-by-step guide for common changes

### 11.1 Adding a new log page
1. Create `P/YeniLogPage.jsx`; copy the `useLogFilter(logs,{typeFilter,eventMatcher,selectedEvents,
   selectedTags,reducer})` signature (e.g. follow `P/WarnLogPage.jsx:14-38`).
2. In the reducer, convert rows to `LogGanttChart` format: `{id,name,group?,onLabelClick?,
   segments:[{start,end,kind,progress,event}]}`; use `pointSegment` for point events
   (`C/LogGanttChart.jsx:18-22`).
3. Define `EVENT_OPTIONS` (`{value,label,color}`); pass it to the chart with `configFromOptions` (`:8-14`).
4. Wrap it with `LogPageLayout` (§5); derive the `hasAnyData` computation from the reducer result.
5. Add it to the imports in `L/LogSystemLayout.jsx:11-21`, bind it to the route list at `:188-197`
   with the same prop package.
6. Add an item to the nav list in `C/LogSidebar.jsx:10-22`.
7. Write the Tooltip function inside the page itself; import `TooltipHeader` for the common header
   (`charts/tooltip/tooltip-content`).
8. If a user click is wanted, bind `onLabelClick` to the row → destructure the `onUserClick` prop
   (the missing pieces in the App/Message/Server pages exist for this reason).

### 11.2 Adding a new API call
1. Write the path as absolute: `` `${API_BASE_URL}/...` `` (`config.js:19-22`); do not add the `/api` suffix,
   the base already contains it.
2. Make the call with axios; do not write an `Authorization` header — the request interceptor adds it
   (`config.js:25-34`). If you will use raw `fetch`, add Authorization manually or switch directly
   to axios (the RoomAdminPanel `:24-33` pattern is an example).
3. Do not touch the 401/refresh flow; on error use the `err.response?.data?.detail` pattern
   (e.g. `P/FormManagementPage.jsx:79`) and, if possible, roll back optimistic state
   (`P/SettingsPage.jsx:315` pattern).
4. Check the `read` permission in the UI: at the start of the handler, `if (guildPermission==='read') return`
   (`P/CommandManagementPage.jsx:224` pattern) and make the controls `disabled` (`:437`).
   Note: existing examples that do not follow this are on the task list (Form summon, SettingsPage).

### 11.3 Adding a new settings toggle
1. Inside `P/SettingsPage.jsx`, add `{id, label}` to the relevant category's `SETTINGS_MAP` entry (`:90-138`);
   the id must be the same as the backend's `setting_name` value (`:309`).
2. The state default comes from the `settings` object (`:193` GET response); if the new field is not in the backend
   response, the toggle always looks off — it must change together with the backend side.
3. If a channel assignment is needed, add the category's `CATEGORIES` (`:76-87`) `channelKey` and
   `channelSettings` field; writing is done with `POST /channel-setting/{guild} {column, channel_id}`
   (`:325`).

### 11.4 A new command category/permission flow
1. `POST /commands/{guild}` body `{command_name, is_enabled: 0|1,
   allowed_roles: JSON.stringify(roles)}` (`P/CommandManagementPage.jsx:211`); do not send the role list
   without JSON.stringify (the backend parse expects its counterpart at `:173-182`).
2. Category toggle is `POST /commands/category/{guild} {commands[], is_enabled}` (`:254`).
3. Add a manual rollback on error — the existing code does no rollback (`:216-220`); in new code
   use the `SettingsPage` pattern (`:315`).

### 11.5 Changing log chart behavior (zoom/minimap/tag)
1. The time window comes from a single source: `viewWindow` (LogSystemLayout `:41`) ← minimap
   (`C/TimelineMinimap.jsx:47-83`), zoom area (`C/TimelineZoomArea.jsx:41-55`),
   GlobalTimePicker in the page header → `fetchRange` (`C/GlobalTimePicker.jsx:28-48`).
   When making a change, think of all three together; do not add new window state to the page component.
2. Tag filter `selectedTags` (LogSystemLayout `:44-45`) → GlobalTagSelector (`:12-16`,
   first 15, type order user>role>category>channel) → `useLogFilter` tag layer (`:49-58`).
   If a new tag type will be added, update all three places.
3. Gantt tick/format change is inside `C/LogGanttChart.jsx:40-46,191-197` (tick selection) and
   `:131-169` (prepared memo); do not touch `charts/gantt/**` (unused).

### 11.6 Adding a new page/route
1. Token tree (`App.jsx:34-53`): import the component, add the route under the correct layout
   (main pages MainLayout `:40-44`, log pages LogSystemLayout `:185-199`).
2. If the page needs a guild, take `activeGuildId` from `GuildContext`
   (`P/SettingsPage.jsx:167` pattern); it crashes outside the provider because there is no context default
   (`GuildContext.jsx:6`) — do not use context in the tokenless branch.
3. Nav item: main pages `C/MainSidebar.jsx:12-17`, log pages `C/LogSidebar.jsx:10-22`.

### 11.7 Adding a field to the user detail panel (UserLookPanel)
1. The panel is rendered as a modal at `L/LogSystemLayout.jsx:211-217`; click chain
   `LogGanttChart:373` (label onClick) → the page's `onLabelClick` → `onUserClick`.
2. New data: add an axios call to the `UserLookPanel` effects (`:51-69` pattern); all logs
   come via the `allLogs` prop, the statistics computation is inside `:31-44`.
3. For the backend `{error}`/`{detail}` distinction, copy the `getApiError` pattern in `C/RoomAdminPanel.jsx:8-12`
   (the shared `U/apiError.js` does **not** exist in this branch).

## 12. Known risks

1. **Auth guard is limited to token presence** (`App.jsx:22,34`): an expired token is counted valid on first render;
   recovery depends on the `config.js:64,75` hard redirect.
2. **Refresh recursion / double-cleanup risk** (`config.js:37-79`): `_retry` is only on the original
   request; if there is no `error.config`, `:43` can throw.
3. **CallbackPage state check is conditional** (`P/CallbackPage.jsx:26-29`): if there is no registered state,
   matching is not checked; infinite spinner on falsy token (`:68-75`); Login redirect_uri env
   mismatch (`:33` vs `LoginPage.jsx:57`).
4. **BannerUpload barColor default is broken** (`P/BannerUpload.jsx:203,270,438`): the CSS variable
   produces NaN in hex parsing; the preview and the saved value are affected.
5. **Permission checks are inconsistent from page to page:** none at all in SettingsPage (`:167`);
   Form summon guardless (`:216-223`); Command `addRoleToCategory` guardless (`:300`).
   If protection is not enforced in the backend, unauthorized writing is possible (the backend is outside this guide's scope;
   it cannot be proven from the frontend).
6. **No rollback on the command page** (`P/CommandManagementPage.jsx:216-220,258-259,323-324`):
   even if the server rejects it, the UI looks updated.
7. **Log event-type matching fragility:** Invite/Ticket/Message must match exactly
   (`P/InviteLogPage.jsx:19`, `P/TicketLogPage.jsx:34`); the Oda page depends on a Turkish text substring
   (`P/OdaLogPage.jsx:99-123`); a backend text/type change silently leads to data loss.
8. **`useLogFilter` memo pattern** (`U/useLogFilter.js:12-22,73`): a change in reducer identity alone
   does not trigger recomputation; closures must rely on logs/events changing.
9. **Overview/PanelAuth infinite-loading edges:** on stats error
   (`P/OverviewPage.jsx:226-232`) and in the owner+no-guild case (`P/PanelAuthPage.jsx:237-241`)
   the error/empty state is not shown.
10. **Dead code:** `C/SettingsModal.jsx` (no caller), `U/time.js:getPercent` (no caller),
    the 72 files of the `charts/**` tree (only `tooltip-content.tsx` + its indirect uses are used) and
    `src/assets/{hero.png,react.svg,vite.svg}`. Must be re-verified with grep before deletion.
11. **`PanelAuthPage` POST upsert assumption** (`P/PanelAuthPage.jsx:215-219`): add and update
    are the same endpoint; backend behavior cannot be proven from the frontend.
12. **SearchableSelect crash risk** (`P/PanelAuthPage.jsx:25-28`): if name/username is undefined,
    `toLowerCase` explodes.
13. **README staleness:** the `Navbar.jsx`/`Sidebar.jsx` list in the dashboard `README.md` is not
    current; this guide should be taken as the basis.
14. **No mount token verification in BannerUpload** (`P/BannerUpload.jsx:196-252`): the invalid
    token error is only visible at the moment of Save.

## 13. Verification note (walkthrough)

While this document was being written: (1) all `.jsx`/`.js` files under `web/dashboard/src` were counted and
each one scanned section by section; (2) all axios/`fetch` calls were inventoried with grep and
compared with the table in §9; (3) `charts` imports were verified with grep — it was proven that from app code
only `tooltip-content.tsx` is used; (4) the sub-scans were divided into three parallel
reviews (core/main pages, log+command/form/settings pages, components+charts)
and their findings were merged in this document; (5) it was separately verified that `U/apiError.js`
is not present in this branch of the run (it should not be confused with the local `getApiError` function in
the room admin panel). No code file was changed, only this `.md` was added; no push/deploy
was made. No live build or request evidence was produced — the "works" judgments are based on static
evidence and are explicitly marked as such above.
