# Dashboard Gap Audit — 2026-12-11 09:02 (TSS)

Scope: `web/dashboard` (React+Vite) + the `web/api/main.py` endpoints used by the dashboard.
Method: 3 parallel read-only sub-agents (pages/routes/buttons, API contract, a11y/DESIGN/responsive)
+ direct verification in the main session. Baseline: after `npm ci`, **build PASS** (29.9s),
**lint FAIL — 114 problems (104 errors, 10 warnings)**.

## P1 — Broken flows

1. **SettingsPage room toggles crash.** `pages/SettingsPage.jsx:551` calls undefined
   `handleToggle` (lint `no-undef`); in the same block, the `:541` `settings[id] === 1`
   check is also wrong — the API (`main.py:1270` GET) returns `"on"/"off"`, the other block
   (`:625`) uses it correctly. Click → ReferenceError + toggle always looks off.
2. **"Form Yönetimine Git" dead button.** `SettingsPage.jsx:752` goes to `/dashboard/forms`;
   no such route exists (`App.jsx:41` `/forms`), the catch-all sends it to `/` (Overview).
3. **RoomAdminPanel hardcoded base URL.** `components/RoomAdminPanel.jsx:15,38,57`
   `http://localhost:8000/api/voice_rooms/...` — breaks outside localhost / on an API running
   on `:3001`; also bypasses the axios refresh interceptor. Path+method match the backend.
4. **BannerUpload env trap.** `pages/BannerUpload.jsx:7` `VITE_API_URL` (fallback
   `https://kyrik.duckdns.org/api`); `.env.example:2` gives this variable
   `http://localhost:8000` without `/api` → `POST /upload-banner` → 404. Also a different name
   from the `VITE_API_BASE_URL` everyone uses.
5. **Stuck on "yükleniyor".** `SettingsPage.jsx:184-186` after `setLoading(true)`:
   `if(!activeGuildId) return` — `finally` never runs. Same pattern in
   `OverviewPage.jsx:50-62` (`fetchStats` early return, `finally` bypassed).

## P2 — Wrong routing / empty state / silent errors

6. **Overview activity rows go to the wrong log page.**
   `OverviewPage.jsx:91-102`: `srv_*` → `/logs/rol` (correct: `/logs/sunucu`,
   see `ServerLogPage.jsx:28`); there is no `warn_*` branch, falls to `/logs/ses`
   (correct: `/logs/uyari`, see `WarnLogPage.jsx:21`).
7. **`/logs` and unknown subpaths show empty content.** In `LogSystemLayout.jsx:184-195` there is no index/`*`
   route → top bar + sidebar present, content empty.
8. **Callback goes to `/login`** (`CallbackPage.jsx:62`) — no such route; it only "works" because
   the unauth catch-all (`App.jsx:29`) shows LoginPage.
   `.env.example:5` also says `VITE_DISCORD_REDIRECT_URI=.../login`; the real callback is
   `/auth/callback` (`App.jsx:28`).
9. **Loading/error/empty trio missing (DESIGN.md "Durumlar").**
   `LogSystemLayout.jsx:155` error is console-only → error looks identical to the empty state;
   `FormManagementPage.jsx:50` fetch error falls into the "Henüz Form Yok" empty state;
   `OverviewPage` on fetch error `stats=null` → endless "Defter açılıyor…".
10. **Silent save errors.** `SettingsPage:302-314,317-332`, `CommandManagementPage`
    save catches are console-only (UI returns to old state, user is not informed);
    `RoomSettingsModal:62` same + no empty room name validation (`:54-60`);
    `PanelAuthPage:182` empty selection is a silent no-op.
11. **Dead code.** `components/SettingsModal.jsx` is never imported (the routed
    `SettingsPage` is used instead). `components/charts/**` (74 files) is a vendored library; only
    `tooltip/tooltip-content.tsx` is reachable, the remaining 72 files are dead.
12. **Accessibility — basic tasks cannot be completed with keyboard/SR.**
    `tabIndex`/`role`/`onKeyDown` count is zero in app code on clickable div/spans:
    `SettingsPage:141,33,57,355`, `CommandManagementPage:476,511,543`,
    `EventCheckboxFilter:27` (all log pages), `GlobalTagSelector:69`,
    `FormManagementPage:312`, `OdaLogPage:252` etc. Modals have no Escape/focus-trap/
    `role="dialog"`: `RoomSettingsModal:72`, `UserLookPanel:154`,
    `FormManagementPage:241,377`. Icon-only buttons have no accessible name (title-only
    or none): `RoomSettingsModal:100`, `UserLookPanel:257,278`,
    `FormManagementPage:245,353` etc. Inline `outline:'none'` overrides the stylesheet's
    `:focus-visible` rule (`index.css:131`).
13. **Labels are not programmatically associated.** Count of `htmlFor`/`id` pairs in app code is zero;
    inputs-less forms next to a `<label>`: `FormManagementPage:258-387`,
    `RoomSettingsModal:112-139`, `SettingsPage:448-715` etc.

## P3 — DESIGN.md / responsive / polish

14. **Radius 2px rule systematically violated:** inline `16px/12px` everywhere
    (`SettingsPage:348,375`, `FormManagementPage:180-378`, `PanelAuthPage:248-355`);
    the token is correct (`index.css:59-60`) but inline style overrides it.
15. **Glass/glow/gradient:** `backdropFilter: blur` (`RoomSettingsModal:78`,
    `FormManagementPage:241,377`), glow shadows, radial washes on body
    (`index.css:108-109`). `BannerUpload.jsx` is entirely outside the system (dark `#070511`,
    purple gradient, blur-20px glass) — the whole DESIGN "Yapılmayacaklar" list.
16. **Responsive:** sidebar fixed at 272px, 168px at ≤640px (`index.css:145,589,597`) —
    on a 360px screen ~190px remains for content. `SettingsPage:346` fixed 280px side menu +
    no wrap; `BannerUpload:369` `1fr 370px` grid without breakpoints.
17. **Contrast:** dark dropdown surfaces in light theme (`SettingsPage:52` `#1e1e2e`,
    `GlobalTimePicker:80` `#1a1b1e`), `#e2e8f0` text on a white card (`UserLookPanel:314`).
18. **Small touch targets** (4px padding icon buttons), **generic alt texts**
    (`alt="avatar"`/`alt="User"`), `<a href>` full-page reloads
    (`LogSidebar:54`, `OverviewPage:174`), widespread `alert()/confirm()` UX.
19. **Lint debt (baseline):** 66× `no-unused-vars` (mostly unused `React` imports),
    10× `react-hooks/refs`, 9× `set-state-in-effect`, 6× `immutability`, 5× `purity`,
    3× `only-export-components`, 10 warnings (`exhaustive-deps`).

## Verified clean

- Sidebar links ↔ routes match one-to-one; there is no `<button>` without a handler.
- The remainder of the 53 frontend calls (path+method) match the backend's 42 routes;
  no orphan backend route. (`/upload/:token`, `/auth/callback` are link-less but bot/OAuth entry points — intentional.)
- `:focus-visible` + `prefers-reduced-motion` base rules exist (`index.css:131,608`).

## Fix plan (single-purpose commits, `night/dashboard-audit`)

P1.1 room toggle · P1.2 forms path · P1.3 RoomAdminPanel base · P1.4 BannerUpload base
+ `.env.example` · P1.5 stuck loading (Settings+Overview in separate commits) ·
P2.6 Overview routing · P2.7 `/logs` index redirect · P2.8 Callback `/` ·
P2.12 MotionToggle + EventCheckboxFilter keyboard access ·
lint cleanup (unused-vars group; pattern fix/reasoned disable for hooks rules).
Deferred (not done in this card, due to risk/scope): SettingsModal+charts dead code
deletion approval, §14-16 DESIGN/responsive bulk conversion, modal focus-trap, label `htmlFor`
migration, `alert()` → inline error migration.

## Fix status (same day, branch night/dashboard-audit)

- P1.1-P1.5, P2.6-P2.8, P2.12 (toggle/chip keyboard) fixed with single-purpose commits
  (8747eeb, c8adee4, 1e6dfc0, ec61c67, 583ca67, be5c915, dde4e3e, 4f1b083, dc066a5,
  bc63cc8, f3804e6, f6fba66).
- Lint: 104 errors -> 0 errors (10 exhaustive-deps warnings remain). Two commit groups:
  465c2d5 (unused cleanup), 3044c4a (hooks: move fetch fn + purity capture +
  reasoned one-line disables on patterns).
- Verification: `npm run build` PASS (9.2s on the last run), `npm run lint` exit 0.
  Bundle scan: no `localhost:8000` (0 matches), `/logs/sunucu` + `/logs/uyari`
  redirects present, no `/dashboard/forms`.
- Deferred (plan in the report): SettingsModal/charts dead code deletion approval, DESIGN
  radius/glass bulk conversion, modal focus-trap, htmlFor migration, alert->inline error.
