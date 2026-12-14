# DASHBOARD-I18N-PLAN — Web dashboard i18n scope + vertical language flow

Card: DASH-SCOPE `t_95d962b4` (research+plan; no product code).
Measurement date: 2026-12-13 (local `main` merge after, commit `749ca06` with working tree on top).
Sources: this card's inventory measurement (§1), `docs/night-shift/i18n-research/`
(especially `04-admin-sunucu-dili.md` §4/§9, `ROADMAP.md` Phase 3),
`docs/night-shift/ux-sim/EVALUATION-R5.md` (bot surfaces closed; dashboard
was not in its scope — no dashboard item in its §4 backlog), product code
(evidence with line numbers in §2–§4).

## 0. Summary decisions (result first)

| # | Decision | Recommendation | Rationale (short) |
|---|---|---|---|
| K1 | Dashboard language source | **User/browser preference** (`localStorage`, suggested key `kumiho_ui_lang`) > `navigator.language` > `en`. Guild language does **not** enter the chain. | The panel is a multi-server tool; when the guild changes the panel language must not flip; at Login there is no guild yet (§3). |
| K2 | i18n approach | **Lightweight context dictionary** (JS counterpart of the bot `core/i18n.py` contract) + i18next-compatible API surface; the migration gate to i18next is measured after W2. | Zero new dependencies, does not touch the Vite/React 19 build, `{param}` interpolation identical to the bot, namespace files preserve card parallelism (§4). |
| K3 | First vertical slice | **SettingsPage "Sunucu Dili" block** + web API `GET` (additive) / `POST /api/settings/language/{guild_id}`. | The bot side (`/language`, setup panel, `guild_preferences`) is live; the only missing link is the web (§2, §5). |
| K4 | POST whitelist | In the first slice **`en` \| `tr`** (parity with the Discord selectors); GET returns the stored code as-is (if `de` arrives the UI shows "mevcut ama seçilemez"). | The core supports `de` but `/language` + setup selectors offer only tr/en; if the web alone writes `de`, the Discord UI cannot show it (§5.4/D1). |
| K5 | Authorization | POST = `verify_write_access` (read → 403). **Not** owner-only. | I18N-4 §3.2 decision; same gate as the toggle/channel writers (§5.2). |
| K6 | Panel language ≠ server language | Two separate controls on the same page, separate labels ("Panel dili" / "Sunucu dili"); saving the server language does **not** change the panel language. | Mixing the two concepts in a single control is the biggest UX risk (§3.3, §5.5). |

Out of scope (not left to this plan's implementation cards, marked separately):
`Intl` constants under charts (`en-US`), all web API error `detail` texts,
merging the bot-side selector lists with the core list (§7 D1).

---

## 1. Inventory (measured)

### 1.1 Method and limits

- Universe: under `web/dashboard/src` `.js/.jsx/.ts/.tsx` — **121 files**.
  Of these **74 are `components/charts/`** (visx/d3 charts; TR characters **0**).
  The remainder counted as product code: **47 files** (pages 18, components-non-chart 17,
  layouts 2, root 4, hooks 1, lib 1, utils 4). The statement in the card text "46 dosyanın
  38'i" is consistent with this count (difference: 1 file depending on the counting unit).
- Two measurements were produced in the same run:
  1. **TR-character line**: number of lines containing `[çÇğĞıİöÖşŞüÜ]` (including comments).
  2. **Visible-proxy line**: number of lines where a TR character is in a quoted string or in JSX text
     (`>…<`). This is a **lower bound**: Turkish strings containing no TR character ("Kaydet", "Geri Al", "Ara", "Tümü" like — most except `ü`)
     and multi-line JSX texts are not captured; a quoted expression inside a comment
     can produce a false positive (corrected manually below).
- Manual correction: 4 files whose TR lines were only **comments** were removed from the visible set:
  `config.js` (all 12 lines are comments), `components/DitherFox.jsx`
  (6), `components/TailMark.jsx` (2), `App.jsx` (1).
- Result: **38 files** containing a TR character; of these **34** carry a
  user-visible TR string (by proxy). Totals: 625 TR-character lines,
  467 visible-proxy lines (approximate after manual correction; 1
  false-positive line from config.js was dropped). Implementation cards must
  separately produce an exact string-literal-based count for their own file (§6 acceptance criterion).

Category summary:

| Category | Files | Files with TR characters | Visible files | Visible lines | Total lines |
|---|---|---|---|---|---|
| pages | 18 | 18 | 18 | 349 | 4.879 |
| components (excluding charts) | 17 | 14 | 12 | 107 | 2.608 |
| layouts | 2 | 1 | 1 | 4 | 261 |
| root | 4 | 3 | 2 | 4 | 263 |
| utils | 4 | 2 | 2 | 4 | 101 |
| hooks + lib | 2 | 0 | 0 | 0 | 80 |
| **Product code subtotal** | **47** | **38** | **34** | **~467** | **8.192** |
| components/charts | 74 | 0 | 0 | 0 | 15.734 |

Root cause: the dashboard has **no** i18n library or dictionary (`package.json`
dependencies contain no translation package; §4). Strings are embedded as JSX text, `label/desc`
constant arrays, `alert(...)` and error fallbacks.

### 1.2 File-by-file inventory (visible-proxy lines ↓)

| # | File | Visible | TR lines | Lines | Note |
|---|---|---|---|---|---|
| 1 | `pages/SettingsPage.jsx` | 80 | 108 | 786 | Category toggles (`CATEGORIES:77-87`, `SETTINGS_MAP:91-139`), ticket/private-room blocks, `alert` success/error texts. **First vertical slice target.** |
| 2 | `pages/OverviewPage.jsx` | 48 | 49 | 246 | Intro-screen statistic labels. |
| 3 | `pages/FormManagementPage.jsx` | 32 | 42 | 420 | Form list/wizard texts. |
| 4 | `components/SettingsModal.jsx` | 30 | 30 | 233 | ⚠️ **No importer** (search across src: only its own definition). Dead-code candidate — a usage decision is needed before translating (D5). |
| 5 | `pages/PanelAuthPage.jsx` | 25 | 28 | 484 | Authorization management; including `confirm/alert` texts. |
| 6 | `pages/OdaLogPage.jsx` | 23 | 31 | 341 | `RoomAdminPanel` + `RoomSettingsModal` embedded. |
| 7 | `pages/BannerUpload.jsx` | 23 | 26 | 474 | Public token page open to everyone (non-provider branch, §3.4). |
| 8 | `pages/CommandManagementPage.jsx` | 20 | 32 | 645 | Line count is small but admin-critical; error texts (`setSaveError` chain) are dense. |
| 9 | `components/UserLookPanel.jsx` | 18 | 31 | 361 | Rendered inside `LogSystemLayout` (`LogSystemLayout.jsx:222`). |
| 10 | `components/RoomSettingsModal.jsx` | 15 | 22 | 251 | Only `OdaLogPage:331`. |
| 11 | `pages/ServerLogPage.jsx` | 13 | 13 | 118 | Log pages (12–19) in a common pattern. |
| 12 | `components/LogSidebar.jsx` | 12 | 13 | 65 | Common sidebar of all log pages. |
| 13 | `pages/RoleLogPage.jsx` | 11 | 15 | 236 | |
| 14 | `components/RoomAdminPanel.jsx` | 10 | 14 | 184 | Only `OdaLogPage:321`. Success message with a separate `success` state pattern (previous card). |
| 15 | `pages/ModLogPage.jsx` | 10 | 12 | 121 | |
| 16 | `pages/WarnLogPage.jsx` | 10 | 12 | 138 | |
| 17 | `pages/AppLogPage.jsx` | 10 | 10 | 96 | |
| 18 | `pages/VoiceLogPage.jsx` | 9 | 13 | 243 | |
| 19 | `pages/TicketLogPage.jsx` | 9 | 9 | 97 | |
| 20 | `components/GlobalTimePicker.jsx` | 8 | 9 | 148 | Common component. |
| 21 | `pages/LoginPage.jsx` | 7 | 12 | 130 | Few lines but **first screen** + unauthed branch. |
| 22 | `pages/CallbackPage.jsx` | 7 | 7 | 79 | Unauthed branch. |
| 23 | `components/MainSidebar.jsx` | 6 | 9 | 115 | Few lines but **on every page**; nav labels + brand subtitle. |
| 24 | `pages/MessageLogPage.jsx` | 6 | 6 | 146 | |
| 25 | `pages/InviteLogPage.jsx` | 6 | 6 | 79 | |
| 26 | `layouts/LogSystemLayout.jsx` | 4 | 6 | 232 | Log shell. |
| 27 | `utils/channelLabel.js` | 3 | 8 | 24 | "`Silinmiş kanal (…)`" user label — small but common. |
| 28 | `components/DiscordMention.jsx` | 3 | 3 | 79 | |
| 29 | `GuildContext.jsx` | 3 | 3 | 113 | Error fallbacks (`'Sunucu listesi yüklenemedi…'`). |
| 30 | `components/LogGanttChart.jsx` | 2 | 2 | 457 | Only Gantt component outside charts. |
| 31 | `utils/apiError.js` | 1 (+12 comments) | 12 | 26 | `GENERIC_API_ERROR` single constant across the whole panel — common key candidate. |
| 32 | `components/TimelineMinimap.jsx` | 1 | 6 | 189 | |
| 33 | `components/GlobalTagSelector.jsx` | 1 | 2 | 130 | |
| 34 | `components/LogPageLayout.jsx` | 1 | 1 | 78 | |

Comment-only (not visible, needs no translation; code-English standard is
separate work): `config.js` (12), `components/DitherFox.jsx` (6), `components/TailMark.jsx` (2), `App.jsx` (1).

Product files containing no TR string: `hooks/useLogFilter.js`, `lib/utils.ts`,
`utils/discord.js`, `utils/time.js`, `components/EventCheckboxFilter.jsx` etc. —
the exact list was verified as zero-line in the run output (74 chart files
excluded because all of them are TR-free).

### 1.3 Priority order (count × surface importance)

Count alone does not rank; first-screen / every-screen / admin-critical surfaces were pulled forward:

1. **P0 — SettingsPage** (80): largest set + the vertical slice itself.
2. **P0 — MainSidebar + LoginPage** (6+7): on every screen / on the first screen; small, early win.
3. **P0 — common utils** (`apiError`, `channelLabel`, `GuildContext` fallbacks):
   small but every page's error/label passes through here; `common` namespace in the foundation card.
4. **P1 — OverviewPage** (48): intro screen.
5. **P1 — CommandManagementPage** (20): count is small, risk is high (a wrongly translated
   save/error text misdirects the admin); must be handled together with the error chain.
6. **P1 — PanelAuthPage** (25): authorization surface; `confirm` texts are critical.
7. **P1 — FormManagementPage** (32).
8. **P2 — log set**: common ones first (`LogSystemLayout`, `LogSidebar`, `LogPageLayout`,
   `UserLookPanel`), then the 10 log pages in a single parallel wave (§6 DASH-I18N-9/10).
9. **P2 — Room set** (`OdaLogPage` + `RoomAdminPanel` + `RoomSettingsModal`): the three
   are embedded in each other, in the same wave but with file-disjoint cards.
10. **P2 — BannerUpload + CallbackPage**: unauthed branch; after provider hoisting (§3.4).
11. **P3 — SettingsModal**: decide first whether it is live (D5); if dead, do not translate, open a deletion card.
12. **P3 — charts `Intl('en-US')` constants** (`chart-formatters.ts:1-21`,
   `gantt/gantt-axis.tsx:15-21` etc.): not TR strings, formatting language;
   separate backlog (§7).

---

## 2. Bot-side diagnosis (what is guild language today?)

Bot i18n is **live and its contract is clear**; the dashboard must connect to this contract,
must not invent a new one:

- **Core** (`core/i18n.py`): `SUPPORTED_LOCALES = ("en","tr","de")`,
  `DEFAULT_LOCALE = "en"` (lines 29-30). `t(key, locale, **params)`:
  locale → `en` → the key itself as fallback; `{param}` interpolation;
  a missing parameter stays in the text + one warning (129-184). Dictionaries:
  `locales/tr.json` 2911, `en.json` 2922, `de.json` 2922 keys (flatten;
  same as EVALUATION-R5 §Sayısal Özet).
- **Store/resolution chain** (`core/i18n_store.py:3-17,155-173`):
  automatic recording (slash `interaction.locale`, only on an unprotected row) →
  `user_preferences.locale` → `guild_preferences.default_locale` → `en`.
  TTL: user 600 s, guild 1800 s, DB-error negative cache 60 s.
  A DB error never raises, the chain falls through.
- **Schema** (`core/database.py:302-308`): `guild_preferences(guild_id PK,
  default_locale VARCHAR2(10) DEFAULT 'en', updated_at)`; `_ensure_i18n_tables`
  creates it idempotently at startup (00955 is swallowed). `set_guild_locale` SQL:
  `INSERT OR REPLACE … (guild_id, default_locale, updated_at) VALUES (?,…,SYSTIMESTAMP)` (440-446).
- **`/language`** (`Commands/administration/language.py`): ephemeral panel,
  personal choice (`explicit`) + Geri Al + Sıfırla; for whoever has `manage_guild`
  **server default** buttons + confirmation step + mod-log audit embed
  (`send_guild_locale_audit:82`). At startup, once, a `default_locale='tr'` backfill
  to existing guilds (a guild with a row is not overwritten; 458-475).
- **Setup panel** (`Commands/administration/setup.py:2221-2327`):
  `LanguageSetupView` + `LanguageSelect` (options `en`,`tr`), a second authorization
  check in the callback (`_setup_interaction_allowed`), confirmation in the new language,
  audit best-effort. A factory reset does not delete the language (separate table; `locales/*/setup.*.reset_note`).
- ⚠️ **Selector/core mismatch**: the core supports `de` and `de.json`
  is complete but **both user-facing selectors offer only `tr`/`en`**:
  `/language` `SUPPORTED=("tr","en")` + `ENDONYMS` (language.py:33-34);
  setup `LANGUAGE_ENDONYMS={"tr","en"}` + options `en,tr` (setup.py:2218,2226-27).
  The web slice must not enlarge this mismatch; see K4/D1.

**Web side today (measured):** search in `web/api/main.py` for `language|default_locale|guild_preferences`
result **0**. `GET /api/settings/{guild_id}` (1838-1893) returns only
`settings/channels/private_voice/ticket_settings`; there is no language field.
There is no language block in SettingsPage. So the web proposal in I18N-4 §4 has **not yet been
implemented**; the item in ROADMAP Phase 3 "Web panelden dil ayarı Faz 3 sonrası
opsiyonel" (ROADMAP.md:36) stands as open backlog. The first slice of this plan
is that item.

---

## 3. Dashboard language preference diagnosis + recommendation

### 3.1 There are two different "languages", do not conflate them

| | Panel language (dashboard chrome) | Server language (guild default) |
|---|---|---|
| Who it affects | The screen of the admin using the panel | Bot responses of members without a preference + shared surfaces |
| Where it is stored (proposal) | Browser `localStorage` | `guild_preferences.default_locale` (exists) |
| Where it is changed | Language switcher in the panel | `/language` (manager buttons), `f.setup` > Dil, **web SettingsPage (new)** |
| Its place in the bot chain | **None** (the bot does not read this preference) | 2nd link: user > **guild** > en |

### 3.2 Proposed resolution chain (panel)

```
localStorage[kumiho_ui_lang]  (explicit user preference)
  > navigator.language        (normalize: tr-TR→tr, en-US→en, de-DE→de; unsupported→next link)
  > "en"                      (same last link as the bot DEFAULT_LOCALE)
```

- **The guild default was deliberately not included in the chain.** Reasons:
  1. The panel manages multiple guilds in a single browser (`GuildContext.activeGuildId`
     + server switcher, MainSidebar "Seçili Sunucu"); if the guild were a link,
     switching server would silently flip the panel language.
  2. On Login/Banner/Callback surfaces there is no guild context; the chain must work there too.
  3. The panel is a **user tool**, not guild content. The guild link on the bot side
     is for the "henüz seçim yapmamış üye"; the panel user is the person who can make a choice.
- **Parity with `/language`**: first-link semantics are the same (an explicit preference overrides everything,
  reset = remove → fall to the next link, language names shown as endonyms). Difference:
  on the bot the 2nd link is the guild, in the panel it is `navigator` — because in the panel "ekranda bakan tek
  kişi" is not a guild member as in Discord, but the session-owning admin.
- **The server-side user preference (`user_preferences`) is not used for the panel**
  (in the first slice): the same row is written by bot auto-record (`interaction.locale`);
  if connected, the Discord client language would flip the panel language and the panel preference would change the bot
  DM language — a two-way surprise. If later "cihazlar arası senkron" is wanted
  across devices, that is a separate decision (§7 D6).
- Storage pattern is ready: `localStorage` is today used for `kumiho_token` and
  `kumiho_active_guild` (`App.jsx:22`, `GuildContext.jsx:11,39,100`;
  on logout the guild key is cleared `config.js:66,75`). The language key
  is **not cleared** on logout (a browser preference is independent of the session; the token pattern is not copied).
- First run: if there is no key, `navigator` speaks. Because existing TR users'
  browser language is mostly `tr-*`, the transition will be invisible. A silent
  `'tr'` seed is **not recommended** (it would override a user with an EN browser). Decision item in D4.

### 3.3 Switcher placement

- In-session: `MainSidebar` bottom info area (next to Çıkış Yap) — new
  `LanguageSwitcher` component, endonym options (Türkçe/English/Deutsch),
  marked active. The sidebar is already on every page.
- Out-of-session: `LoginPage` corner (same component). At Login there is no guild; this is
  practical proof that the guild is not included in the chain.
- The "Sunucu Dili" block in SettingsPage is a **separate control** with a separate label (§5.5);
  it does not replace the switcher.

### 3.4 Provider placement trap (measured, important)

`GuildProvider` exists only **in the authed branch**: `App.jsx:24-31` (unauth:
Login/Banner/Callback, provider-less) vs `App.jsx:35` (`<GuildProvider>`).
If the language provider is placed **inside** GuildProvider, Login/Banner/Callback
stay languageless. The foundation card must move the provider in `main.jsx` inside `<BrowserRouter>`
(above both branches) or place it in App wrapping both branches.
This is one of the foundation card's acceptance criteria (§6).

---

## 4. Approach proposal: lightweight context vs i18next

Measured ground: Vite 5 + React 19.2 + Tailwind 4 (`web/dashboard/package.json`,
`vite.config.js` — no i18n plugin), no TypeScript compiler
(only `@types/*`; `.ts/.tsx` for charts), test = only
two utils tests with `node --test`. `npm view` measurement (2026-12-13): `i18next@27.2.12`
unpacked 634.410 bytes, `react-i18next@18.0.3` unpacked 496.030 bytes
(peer: react ≥18 ✓, i18next ≥27 ✓, typescript **optional** ✓ — the absence of a compiler
is not a blocker). The packaged (min+gzip) size was **not measured** in this card;
whichever approach is chosen, the foundation card must record the before/after `npm run build`
output-size difference (charts are already heavy; the admin panel is not a public
landing open to everyone).

| Criterion | A) Lightweight context dictionary (recommended) | B) i18next + react-i18next |
|---|---|---|
| New dependency | **0** (does not touch lockfile/CI) | 2 packages + lockfile renewal; tarball unpacked ~1,13 MB (packaged size must be measured) |
| Compatibility with the bot contract | `t(key,{param})`, `{param}`, locale→en→key fallback exactly the same mental model (`core/i18n.py`) | `{{param}}` interpolation, `Trans` component, plural rules — powerful but a dual contract with the bot |
| Detection chain (K1) | ~20 lines of pure function, unit-testable with `node --test` | extra `i18next-browser-languagedetector` package or the same work by hand |
| File parallelism | Same: `locales/{tr,en,de}/<namespace>.json` | Same: namespace files |
| Use outside React (`apiError.js`, `channelLabel.js`) | Singleton `t()` already exists (by design) | `i18n.t` singleton also exists; no gain |
| Plural/format need | None today: strings are labels/descriptions; dates/numbers already with `Intl.*` (fixed `en-US` in charts, §7) | Plural rules/endonym format ready — if a need arises, moving to B is cheap |
| Long-term risk | If homegrown plural is needed, rewrite pressure (the K2 gate catches this) | Version churn (i18next 27/react-i18next 18), learning surface for new cards |
| Test | Pure functions enter node tests (existing pattern) | No component-test infrastructure; mock load |

**Decision (K2): A.** Reason: 90% of the work is string extraction + translation; the library
choice does not make that work cheaper. A mirrors the bot's proven contract, with zero
dependencies does not touch CI/deploy, and its API surface (`t(key, params)`,
namespaces, `useTranslation`-like hook) is shaped to be carried 1:1 to i18next.
**Migration gate:** if, while the W2 cards finish, a plural/fallback-lazy need
emerges (see D2), the move to B is done with a single foundation card; the namespace
JSON files are carried over unchanged.

Design skeleton (the foundation card implements this; this card writes no code):

```
web/dashboard/src/i18n/
  i18n.js          # singleton: getLocale/setLocale/t(key,params)/subscribe + detector (saf, testli)
  LocaleContext.jsx# LocaleProvider (main.jsx seviyesinde) + useLocale() hook
  locales/tr/{common,settings,commands,login,overview,forms,panel-auth,logs-*}.json
  locales/en/…  locales/de/…
```

- Keys are dotted and field-based following the bot pattern: `settings.language.title`,
  `common.error_generic`, `commands.roles_load_failed`… The namespace file =
  page/component; **there is no single giant JSON** (parallel cards do not write to the same file).
- Interpolation `{param}` (not double braces) — bot parity; for the escape trap in JSX template
  literal conversion a lint/grep acceptance criterion is set (§6).
- Missing key: active → `en` → the key itself (same as the bot), in dev `console.warn` once.

---

## 5. First vertical slice spec — SettingsPage "Sunucu Dili"

Goal: the admin sees and changes the guild default language from the web; the panel language
does not change; the same table, the same values, the same authorization spirit as the bot-side `/language` + setup panel. (The concrete form of the web item in I18N-4 §4/§9.3.)

### 5.1 GET — additive field on the existing settings response (primary)

`GET /api/settings/{guild_id}` (existing, `verify_guild_access`) response gets:

```jsonc
{ "guild_id": "…", "settings": {}, "channels": {}, "private_voice": {},
  "ticket_settings": {}, "language": "tr" }   // "tr"|"en"|"de"|null
```

- `language`: the normalized raw code from `guild_preferences.default_locale`
  (reduction to the core list is **not** done at GET; if `de` is in the store it returns
  `de` — K4). If there is no row, `null` (the chain falls to EN; the UI shows this as "varsayılan (EN)").
- If there is no DB connection, existing behaviour is preserved: fields empty/`null` (the endpoint
  does not turn into a 500; 1839-1893 existing graceful pattern). The language read must be in **its own
  try block**: if the `guild_preferences` table is missing, the rest of settings
  must not die, `language: null` + `logger.warning(exc_info=True)`.
- Old clients ignore the field (additive, no breakage).

### 5.2 POST — write (dedicated)

`POST /api/settings/language/{guild_id}` — next to the existing toggle/channel/ticket
POSTs (`web/api/main.py` 1985+, 1905+ patterns):

| Item | Contract |
|---|---|
| Authorization | `verify_write_access` (591-593): `guild_permission ∈ {write, owner}`; `read` → **403**. Not owner-only (K5). |
| Body | `{"language": "tr"}` — new `class LanguageUpdate(BaseModel): language: str` (TicketSettingsUpdate pattern, 1895). |
| Normalize | `str.strip().lower()`, part before `-`/`_` (`tr-TR`→`tr`, `EN`→`en`) — exactly `core/i18n.py:78-91`. |
| Whitelist | After normalization, outside `{"en","tr"}` → **400** `detail` (below). `de` is 400 in the first slice (K4/D1). |
| Write | `INSERT OR REPLACE INTO guild_preferences (guild_id, default_locale, updated_at) VALUES (?, ?, SYSTIMESTAMP)` — `core/database.py:444-445` SQL verbatim. Single table; **no** `log_settings` sync. |
| Success | `200 {"status":"ok","guild_id":"…","language":"tr"}` (with echo added to the ticket POST's `{"status":"ok"}` pattern). POSTing the same value = idempotent 200. |
| No DB | **500** (pattern of existing POSTs: `get_db_connection()` falsy → 500 "Veritabanına bağlanılamadı" 1991-1993). |
| DB error | **500** + `logger.error(..., exc_info=True)` (1941-1943 pattern). |
| Invalid | **400**. A constant code is recommended for `detail` in the new endpoint: `"invalid_language"` — reason: `apiError.js` prints the backend `detail` raw; so that no TR detail leaks when the panel is EN, the frontend translates the code with `t()`. (The TR details of old endpoints are backlog, §7.) |
| Audit | In the first slice **DB-only + `logger.info`** (actor `payload.user_id`, old→new). There is no Discord mod-log embed in this slice (the web process has no bot object; the REST message is a separate card — D3). Same line as the open question in I18N-4 §7.4. |
| If there is no table | The API does no DDL at startup (the schema gate is with the human/DBA — the `_ensure` pattern in the bot in `database.py`). If INSERT errors, 500 + log; the deploy note states the "bot bir kez çalışmış olmalı / tablo hazır" condition (for/against discussion in D3). |

Optional symmetry: `GET /api/settings/language/{guild_id}` →
`{"guild_id","language","supported":["tr","en"]}`, `verify_guild_access`,
fed by the same reading helper. **Recommendation: do it** — it is cheap, a single reading helper
(`_read_guild_language(cursor, guild_id)`) feeds both GETs and consumers outside SettingsPage
(future mobile/another panel) read with a single contract.
The additive field is still added (SettingsPage lives with a single fetch).

### 5.3 Bot cache reality (must be accepted)

A web write does not invalidate the bot process's `i18n_store` guild cache (TTL **1800 s**,
`i18n_store.py:34`) — there is no cross-process invalidation. Result:
an admin changing the language from the web may see the old language in bot responses for **at most ~30 min**;
because web GET reads fresh from the DB, the web always shows it correctly.
This is the **accepted** limitation in the first slice and is not hidden in the plan; follow-up
options: (a) lowering the TTL, (b) an invalidate call to the bot API on a web write
(new surface), (c) leave as is. The decision is in the D3/D6 set; UI
text must not promise this delay ("kaydedildi" = the DB was written, that's all).

### 5.4 If a `de` value arrives, UI behaviour

If GET returns `de` (or any code outside the whitelist): the block shows the valid value
as a raw code that is not an endonym + a "bu dil panelden seçilemez" note,
the options still offer `tr/en`, and Save becomes active only if the user makes a new choice.
No trimming/coercion (silently dropping to `en` would corrupt the evidence).

### 5.5 UI flow (SettingsPage.jsx)

Without breaking the existing structure on the page (`fetchSettings:196` already issues a single GET;
h1:349, category toggles, ticket/private-room blocks) a **new standalone block** —
not tied to a toggle category, always visible on the page:

1. **Title** `settings.language.title` ("Sunucu Dili") + a one-sentence description:
   which language the bot will speak for members who have not chosen their own language
   (the panel counterpart of the bot `lang.guild_confirm_body` text). The second sentence
   boundary: "Bu, panelin dilini değiştirmez; kendi diliniz için aşağıdaki/kenardaki panel dili değiştiricisini kullanın."
2. **Choice**: two radio rows, endonym labels (`Türkçe`/`English`),
   `aria-checked`, the current value marked ✅ (setup panel pattern).
   If `null`, none is marked + a "Varsayılan: English" hint.
3. **Save**: while there is no edit **disabled** + text giving the activation condition
   (EVALUATION-R5 E5-A2 lesson: write why it is disabled). Click →
   POST; on success an **inline green confirmation** line (`RoomAdminPanel` success
   pattern; the page's old `alert` pattern is not used in the new block) and the block
   updates its "mevcut değer". Error → inline red banner
   (`getRequestError` + `t('settings.language.save_failed')` fallback;
   if the 400 code is `invalid_language`, the translated text).
4. **Authorization**: `GuildContext.guildPermission` is already in context (GuildContext.jsx:54,104).
   If `read`, the block is visible but the controls are **disabled** + a single line
   "Bu ayarı değiştirmek için yazma yetkiniz olmalı" — still it does not go to POST;
   the server 403 (defense in depth) stays as the error path.
   (While permission is still loading the default is `read` — the safe direction on the blocking side.)
5. **Loading**: `loadError` banner pattern (t_fa220482) — the language block is
   fed from the settings fetch; if the fetch fails the block must not treat `language: null` as real,
   it shows a general "yüklenemedi" state (contradiction with the §5.1 graceful pattern: if the API returns `null` the block is in an empty state; if there is a fetch error the page
   already has a banner — the implementation card clarifies this boundary, silent `null` is forbidden).

The **panel-language switcher** can still appear on the page at the same time after this block
(Sidebar + Login); no second panel-language control is put on SettingsPage — it would enlarge
the confusion.

### 5.6 Test contract (the implementation card writes it, this plan sets the condition)

`tests/test_settings_language_api.py` (with the settings-write test patterns):
401 with no token · 403 `read` write · GET additive field (row present/absent/no-DB) ·
POST normalization (`tr-TR`,`EN` accepted) · outside-whitelist 400 coded ·
`de` 400 · successful write DB row + `updated_at` · idempotent same value ·
500 pin on missing-table error. Dashboard side: `demo` build + lint +
i18n unit tests (§6).

---

## 6. Phase plan (file-disjoint implementation waves)

Card numbers are this plan's proposal; the kanban `t_` identities are opened by the manager.
Each card: impact analysis (before/after) + the relevant criterion (§1 method rerun in its own
file) + `WALKTHROUGH.md` record + `night(<alan>): …` commit, no push.

| Card | Work | Files (disjoint area) | Gate |
|---|---|---|---|
| **DASH-I18N-0** Foundation: singleton `t()` + detector + `LocaleProvider` (`main.jsx` level, §3.4) + `common` namespace + `LanguageSwitcher` component + node unit tests. Proof that the provider also wraps the unauth branch. | `src/i18n/*`, `src/main.jsx`, `src/components/LanguageSwitcher.jsx`, `package.json` (test script only) | — (first) |
| **DASH-I18N-1** API: §5.1+§5.2 (+optional dedicated GET) + `tests/test_settings_language_api.py` | `web/api/main.py` (language endpoints only), new test | parallel with 0 (contract §5) |
| **DASH-I18N-2** Vertical slice UI: SettingsPage "Sunucu Dili" block + `settings` namespace (in this card only the language-block keys; the rest of SettingsPage in DASH-I18N-7) | `pages/SettingsPage.jsx`, `locales/*/settings.json` | 0, 1 (contract) |
| **DASH-I18N-3** Common surfaces: `MainSidebar` (nav+brand), `LoginPage`, `CallbackPage` | 3 pages/components + `login.json`/`common.json` | 0 |
| **DASH-I18N-4** Banner (public token page) | `pages/BannerUpload.jsx`, `banner.json` | 0, 3 |
| **DASH-I18N-5** Overview | `pages/OverviewPage.jsx`, `overview.json` | 0 |
| **DASH-I18N-6** Command management (+error chain) | `pages/CommandManagementPage.jsx`, `commands.json` | 0 |
| **DASH-I18N-7** SettingsPage remainder (toggles/ticket/room blocks/`alert`→inline conversion) | `pages/SettingsPage.jsx` (after DASH-I18N-2), `settings.json` | 2 |
| **DASH-I18N-8** Form management + PanelAuth (two cards, parallel) | `FormManagementPage.jsx`/`forms.json`; `PanelAuthPage.jsx`/`panel-auth.json` | 0 |
| **DASH-I18N-9** Log commons: `LogSystemLayout`, `LogSidebar`, `LogPageLayout`, `UserLookPanel`, `GlobalTagSelector`, `GlobalTimePicker`, `DiscordMention`, `TimelineMinimap`, `LogGanttChart` | layout+component files, `logs-common.json` | 0 |
| **DASH-I18N-10** Log pages (10 files; grouped in a single card or parallel per-file cards — the manager splits them) | `pages/{App,Invite,Message,Mod,Role,Server,Ticket,Voice,Warn}LogPage.jsx` except `OdaLogPage.jsx` + `logs-<sayfa>.json` | 9 |
| **DASH-I18N-11** Room set | `OdaLogPage.jsx`, `RoomAdminPanel.jsx`, `RoomSettingsModal.jsx`, `rooms.json` | 9 |
| **DASH-I18N-12** Utils + context fallbacks | `utils/apiError.js`, `utils/channelLabel.js`, `GuildContext.jsx` | 0 (can also be early) |
| **DASH-I18N-13** SettingsModal decision: prove it is used or refer it as dead code to a deletion card | `components/SettingsModal.jsx` | — (must be clarified before DASH-I18N-7) |
| **DASH-I18N-14** Closing: DE full translation parity (key-equality test in three languages), charts `Intl` backlog decision (§7), build-size report, docs update | locale files + test | 3–12 |

Acceptance criterion of each extraction card:
1. No visible TR string remains in the file (method §1.1, rerun for its own file; comments excluded).
2. Key parity in the three languages is complete for that namespace (no missing EN/DE; test).
3. `npm run build` + `npm run lint` + `npm test` green; the build-size difference vs foundation is noted.
4. Grep clean for TR-character JSX template-literal residue (so interpolation conversion is not missed).
5. Keys alphabetical in the namespace file; at integration a `common` conflict is resolved by key-merge (new key under the relevant section).

**Hotspot note:** `locales/*/common.json` and `web/api/main.py` are the two files many cards
will touch. Solution: namespace files per page (above);
`common` only DASH-I18N-0/12; `main.py` only DASH-I18N-1. If a conflict arises at
integration, these cards must be marked as hotspots, no parallel second card opened on the same file.

---

## 7. Open decisions (before implementation, manager/user)

| # | Question | Recommendation | Alternative + cost |
|---|---|---|---|
| D1 | `de` whitelist and selectors | Web POST first slice `en\|tr`; a separate card is opened to pull the bot-side `/language`+setup selectors to the core list (`en,tr,de`). | Open `de` on the web immediately → the inconsistency that an existing `de` cannot be shown/reselected when the Discord panel is opened. |
| D2 | i18next migration gate | At the end of W2, measure the plural/rich-text need; if none, the lightweight dictionary stays. | i18next from the start (K2 matrix). |
| D3 | Audit on web write + table `_ensure` | First slice logger-only audit, no DDL; the mod-log embed is a separate card (via REST). | Putting `_ensure` at API startup bypasses the schema gate. |
| D4 | First-run default | `navigator` > `en` (no seed). | Silent `tr` seed (invisible transition for existing users, surprise for an EN user). |
| D5 | `SettingsModal.jsx` (30 visible lines, no importer) | If there is no usage proof, a deletion card; do not open a translation card. | Translating invests in dead code. |
| D6 | Bot cache 30 min delay (§5.3) + cross-device sync of the panel language | Accept and monitor first; sync is a Phase 3 option. | Invalidate endpoint from the web (new surface/security decision). |
| D7 | Charts `Intl('en-US')` constants (not a TR string) | Separate backlog in DASH-I18N-14: bind `chart-formatters` + gantt axes to the active language. | As is: charts in en-US even on an EN panel — acceptable but documented. |
| D8 | API error `detail` language | Code on the new endpoint (`invalid_language`); the old ones as is, sweep is separate work. | Keeping TR detail and printing it raw to the frontend leaks TR on an EN panel. |

---

## 8. Measurement repeat (evidence for this card)

- File universe and counts: scan of `web/dashboard/src` with `execute_code`
  (method §1.1; working tree after merge `749ca06`). Total 121 code
  files, charts 74/TR-free, product 47, TR-character 38, visible (with manual
  correction) 34. Category and file tables §1.2.
- Bot/web evidence: `core/i18n.py:29-30,78-91,129+`, `core/i18n_store.py:3-17,34,155-173`,
  `core/database.py:302-308,426-446`, `Commands/administration/language.py:33-34,82,458-475`,
  `Commands/administration/setup.py:2218,2221-2327`,
  `web/api/main.py:536-593,1838-1893,1905-1946,1985+` (language search 0),
  `web/dashboard/src/{App.jsx:21-53,main.jsx,GuildContext.jsx:11,54,100-104,config.js:66,75}`,
  `package.json` (no i18n package), `npm view i18next/react-i18next` (size+peer, §4).
- In this card product code/test/locale did not change; the sole product is `DASHBOARD-I18N-PLAN.md`
  + WALKTHROUGH/STATE records. No push/deploy.
