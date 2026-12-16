# Night-Shift Progress Compendium — The Complete Story in One File

> Compiled from the night-shift record on `main` at `be4c21b11c30431d41a1515fb99757c84aed304d`
> (`be4c21b1`), on branch `night/flow20-compendium` created from `be4c21b1` in `final4/wt`.
> This synthesizes and compresses the milestone record; it is not a dump of raw logs.
> `STATE.md` and `WALKTHROUGH.md` are unchanged and remain authoritative for step-level detail.
> English throughout, per the standing repo language directive; quoted UI/log wording stays as recorded.

## How to read this file

- Sections 1-26 are the chronological spine, earliest night-shift entries through HEAD `be4c21b1`.
- Section 27 regroups the same story by topic: flows research/Phases 1-4, dashboard waves,
  bot-mediated web bridges and gates, persona/emulator waves, welcome/goodbye cards and
  `f.quote`, production deploys and the published release, i18n completeness.
- Hashes are given wherever the logs record them. Test counts are integration-time measurements
  recorded in the logs, not a re-run at compile time.

## Source map — what was mined (data-map first)

| Source | Shape | How mined |
|---|---|---|
| `docs/night-shift/STATE.md` | 741 lines, 267,326 bytes, very long entries | Headings, Done/Queue tables, all dated entries in chunks |
| `docs/night-shift/WALKTHROUGH.md` | 6,422 lines, 1,500,971 bytes, 669 headings | Headings + milestone lines (not linear); tail wave sections in full |
| `STATE.md` (root) | 83 lines | Health snapshot: `DPY-1002` pool root cause, 10-test baseline |
| `docs/night-shift/flows/` (8) | SECURITY-RESEARCH 813, EVENTS-CATALOG 480, PHASE3-DESIGN 1,081, PHASE4-DESIGN 974, SECURITY-REVIEW 524, TEMPLATE-AUDIT 182, FLOW3-SHIP-NOTES 317, VOICE-PERSISTENCE-PROPOSAL 445 | Headings + decision/gate sections |
| `docs/night-shift/ai-integration/` | ADVOCATE 448, SECURITY-REVIEW 597, FOXY-AI-SECURITY-REPORT 554 | Phase gates, thresholds, kill conditions |
| `competitor-gap/` | GAP-REPORT 202, JOIN-GATE 82, INVENTORY 356, TAXONOMY 167 | Gap register + sequencing |
| `i18n-research/` | 01-05 + ROADMAP 81 | Decisions restated as shipped |
| `ux-sim/` | PERSONAS, RUBRIC, SCENARIOS-20/25, LOOP, SURFACE-{tr,en,de}, DASHBOARD-I18N-PLAN 479, EVALUATION*, `emu/` engine, ~90 `emu-runs/` reports/transcripts | Persona/emulator scores + A/B/C classifications |
| Other reports | analysis/dashboard-audit/discord-ux/mod-/rank-panel-ux/deleted-channel/bot-deploy/bare-except-webapi/slash-ticket-form/ux-d-inventory/WEB_SESSIONS_DESIGN 142/WALLET-ROTATE 123/`slash-grouping/` (7)/final PDF | Inventoried; headlines folded into spine |
| Git to `be4c21b1` | 2,539 commits total; 2,365 dated 2026-12-11..16 | Integration hashes cross-checked; flow19 tips verified directly |

## Timeline at a glance

| Date | Wave | Headline | Recorded verification |
|---|---|---|---|
| Dec 11 00:xx | Setup + triage | Board/cron watchdog; health check; P0-P3 cards | 10 passed (`5d2718f`, `9057313`) |
| Dec 11 11:16 | FINAL | 45 branches merged/pushed `a112cfa` | 133 passed; build OK, lint 0 |
| Dec 11 14:36 | FINAL-2 | 16 branches merged `f036a0e` | 166 passed; npm 8/8 |
| Dec 11 22:3x | FINAL-3 slash | 11 slash merged `c0e0f10`; overflow guild-scope | 274 passed; registry 243; sync 100+22 |
| Dec 11-12 | UX loop A-O | Typo suggest, error formatter, tour, panels+undo, security tests | Per-card suites green (Sec. 5) |
| Dec 11-12 | Harvest | Bare-except/print/logger/timeout + API test files, 100+ cards | 159 -> 291 -> 1,281 passed |
| Dec 12 11:1x | Wallet purge + FINAL-4 | Purge/transplant; push `6b0ad8f`, CI fix `3d98a34` | 1,281 passed/7 skipped |
| Dec 13 00:44 | FINAL5+i18n | Slash groups, cog ingestion, DE catalogue; ship `f05bd25` | 1,460 passed; EN 2,654 = DE 2,654 |
| Dec 13 06:0x | UX-SIM R1-R5 | Blind personas; loop closed sev1/2=0 | 1,585 passed |
| Dec 13 12:0x | NEXT+FR+DASH ship | FR parity 2,944; dashboard language slice; push `6b817b5` | 1,638 passed |
| Dec 13 12:0x+ | Emulator + EN-DOC | Real-render emu :8799; docs to English | Emu 55 passed first integration |
| Dec 13 15-18 | EMU R1-R5/FIX | Sev-1 `rowcount` money bug fixed; DM spam 12x->0 | 1,752 -> 1,816 passed |
| Dec 13 19:30 | Ship `f602ded` | 270+ commits; slash 50035 cap fixed same evening | Sync 57; domains 200 |
| Dec 13-14 | EMU R6-R9/LANG | DEC-D1..D4; grant button flow proven R9 | 1,942 -> 2,014 passed |
| Dec 14 11-22 | CONF+COMP+AI+GAP | Token gate held CONF-1; top-10 gaps; Batches 1-3 | 2,205 -> 2,299 -> 2,348 |
| Dec 14 23:50 | Mega-wave ship | GAPFIX+G4R..G21R+CONF-1; push `3833d4c` (529) | 2,623 passed; sync 70 |
| Dec 14 21:40Z | Flows P1 + Oracle fix | Dispatcher live; `mode`->`menu_mode`/`lock_mode` | 2,679 passed; tables live-created |
| Dec 15 04:40 | Flows P2/web/sec | Graph API/editor `dd77a23`; H-2 closed `ab87ac85` | 2,894 -> 3,007 passed |
| Dec 15 14:30 | Flows P3+P4 local | M-12, 3A/3B/3C, P4 catalogue; merge `96085998` | 3,551 passed/1 xfailed; dash 25/25 |
| Dec 15 16:40-17:45 | Dashboard waves | First-run `a54e96db`; cleanup `7cf1b580`; FLOW9 `d4916d64` | 3,565 passed; dash 40/40; es 1,166/locale |
| Dec 15 18-23 | FLOW10-12 | `f.panel`, slowmode, voice-persist OFF, bridges start | 3,580 -> 3,710 passed |
| Dec 16 00-04 | FLOW12a-x | Bridges proven in emu rounds 1-4; draft release refreshed | 3,847 passed; dash 74/74 |
| Dec 16 04:20 | Deploy #1 + release | `ab87ac85`->`d5e9e9fd`; bridge gates ON; `v2026.12-flows-wave` | Sync 71; openapi 200; release published |
| Dec 16 04:35-07:15 | FLOW13 + deploy #2 | Persona fixes a-j; prod `eb6667c4` | Dash 81->189; slash 71 after 50035 fix |
| Dec 16 07:45-07:55 | FLOW14+15 | Essentials/search/switcher; es flows, alert() out, dirty guard | 3,992 passed; dash 246/246 |
| Dec 16 08:10 | FLOW16 | First-glance overview/nav/logs/flows | Dash 263/263 |
| Dec 16 08:35 | FLOW16b cards | Welcome/goodbye image cards bot+web+token | 4,024 passed; dash 264/264 |
| Dec 16 08:50 | FLOW17 | `f.quote` reply-to-quote image; merge `04e6abc3` | Targeted 92; full 4,040 |
| Dec 16 09:00 | FLOW18 -> HEAD | Panel clarity 5 merges `39b3ac3f`..`1c3dcb4e`; HEAD `be4c21b1` | Dash 285/285; suite 4,040 green |

## 1. Setup and first watchdog triage (Dec 11, 00:xx)

- Stood up: board `kumiho-night`, project `kumiho`, 15-min watchdog cron, `approvals.mode=off`
  by user approval. Autonomous limit: code+test+commit only; push/deploy/SSH/DB-schema needed a
  FINAL card with explicit approval. STOP-file rule governed the loop until the Dec 13 regime
  change cancelled the watchdog permanently (waves fed by main session instead).
- Root `STATE.md` (anchor `d101629`): test package 10 passed; `DPY-1002` root cause — closed
  Oracle pool not cleared in `Database.close()` — fixed via `is_pool_open()` + idempotent
  `init(ensure_schema=...)`; test-only fake `JWT_SECRET` so collection works without `.env`.
- First cards: health check `5d2718f` (10 passed), bug scan `9057313` (`analysis-2026-12-11.md`:
  5 P0/6 P1/10 P2/6 P3). Findings that drove the night: no real TODO/FIXME, only 2 test files,
  17 one-off root scripts, tracked `Wallet_kumihodb.zip`/`kumiho.db` despite Oracle-only rule.
- Triage ran in threes (re-scan, open next conflict-free slice). Recorded: P0-5 JWT tz-aware
  (`1056fb7`), root cleanup+untrack (`98d3da1`), P1-2 soft-delete (`4ee705d`), P0-4 token type
  (`b6ee6d5`), P1-1 on_ready guard (`30500ef`), docs freshness (`26795c6`), P0-3 rate-limit TTL
  (`5d0a8a3`), P1-5 fail-closed checks (`360571e`), P2-8 lifespan (`25499b0`), P1-3 cog CWD
  (`5cd001f`), P1-4 API DB cursor (`a65cd4c`), P2-5 CORS env (`cda23ca`), P1-6 token out of JWT
  (`fcd866a`), P2-3 literal protection (`31360f4`), P2-10 SQLite remnants (`175149c`), P2-7
  `DBRow.__iter__` (`6ca700e`), P3-6 gitignore (`8cdead6`), P2-9 npm ci+pin (`a4f2e5a`), P2-6
  ecosystem env (`0d1aad9`), P3-1/2 debug prints (`3b341ea`), P3-3 dead branches (`b18e1b5`),
  requests `timeout=5` (`e78955e`), bare-except Events (`9b10516`), P3-5 needs.txt (`bc97088`).
- Never auto-opened: P0-1 wallet rotate (human/SSH) and P0-2 registry DDL (schema boundary).
  P1-6 follow-up `web_sessions`+HttpOnly cookie (`t_3a3f2d07`, design `5638f4a`) stayed blocked
  on schema decisions; later approved with `TOKEN_ENCRYPTION_KEY` option (a), user runs DDL.

## 2. Audits, error-leak and timeout waves (Dec 11)

- User cards: dashboard gap audit (`616c850`/`b548699`), Discord UX (`62db413`), deleted-channel
  name (`fe21f7e`), log scroll fix (`2b3880a`), settings-panel fix (`3c02af9`), rank/moderation
  button panels. Reports in `docs/night-shift/*-2026-12-11.md`.
- Bare-except remainder in slices: Events server (`t_7032a768`), Commands
  private_voice/permissions/setup (`18945c2`), web/api fail-closed (`ef64201`).
- Raw error leakage -> generic user message + server log: cog handlers, fun/owner Card-B
  (`t_64b91735`), web/api `detail=` (`t_fc1c882e` + B-slice `t_28a8b0d8`), forms/setup
  (`t_0f5446eb`); dashboard equivalents axios/fetch timeouts (`t_43caef35`), `loadError` banner
  (`t_fa220482`), silent parse/roles (`t_67195eea`). Rule set for the whole night: never fail
  silently, never echo internals.
- Hygiene: fun aiohttp timeouts (`t_96a4b4ee`), moderation/forms defer order (`t_c23f337c`,
  `t_b5973eb3`), RoomAdminPanel `localhost:8000`->`API_BASE_URL` (`t_a5d1695f`), docstring fixes
  (`t_eb15a909`, `t_8ac9de28`). Every card: two-layer impact analysis (call sites + string/load scan).

## 3. FINAL and FINAL-2 (Dec 11)

- FINAL (`t_cf9e6ed5`): 45 `night/*` merged to main (to `49f000b`), pytest 133, build OK, lint 0,
  pushed `a112cfa`; deploys + live HTTP verified via Actions (no local foxy SSH key). First PDF:
  `final-rapor-2026-12-11.pdf`. Unblocked then: P2-1 ci.yml (`t_28ea2198`), P2-4 cursor contract
  (`t_cf1195f7`), forms/setup leak (`t_0f5446eb`).
- FINAL-2 (`t_c682d0a8`): 16 more branches merged (one docstring-test conflict, both classes kept);
  pytest 166, npm 8/8, lint 0; `main`=`origin` `f036a0e`; kyrik.duckdns.org HTTP 200.
  DEV-DOC series + bot-deploy card (pull/pm2 restart/modlog alias/warns panel) alongside.

## 4. Slash transition and FINAL-3 (Dec 11 afternoon/evening)

- SLASH series (plan/moderation/leveling/economy/entertainment/ticket-form/private-voice/audit/test)
  ran 8+ parallel cards through blocked/cooldown cycles under a rate-limit guardian.
- FINAL-3 (`t_49e8e598`): 11 branches merged in order, semantic conflicts resolved; pytest 274.
  Critical: Discord 100 global slash limit exceeded, moderation cog dropping — 22 commands moved
  to guild scope. Push `c0e0f10`: sync 100 global + 22/guild x2, registry 243 rows. The 100-cap
  shaped all later grouping (FINAL5 pin 57; flow10 70->71; `f.quote` 71->72).

## 5. Continuous UX loop UX-A..UX-O (Dec 11 23:4x - Dec 12)

- Owner loop: typo suggestion, polite errors, onboarding+buttoned help, confirm/undo, security
  tests; target 7 running, impact+tests+walkthrough per card. Wave 1: UX-A suggestion
  (`t_659be411`), UX-B central formatter `core/command_errors.py` (`t_63b90bd6`), UX-C onboarding/
  tour (`t_eab14ab8`), UX-D panel inventory (`t_70768248`), UX-E confirm/undo `ModUndoView`
  (`t_b6b3c5ca`), UX-F ownership/permission tests (`t_b19d0eac`), UX-G leak/DM/fuzzy/cooldown
  (`t_b91e1683`), UX-H verification (`t_2118faf6`).
- Panels (0 new hybrid/slash nodes, re-check at confirm, nothing deleted pre-confirm):
  `f.formpanel` (`t_6b62781c`, 10 tests), `f.forumpanel` (`t_936220af`, 17), `f.oneripanel`
  (`t_8fa0602f`, 20 tests, suite 287), giveaway panel (`t_9ff187ee`), XP-multiplier panel (`t_748b9afe`).
- Habit formed here and kept for months of waves: separate product defects from harness artefacts
  (A/B/C) before fixing anything.

## 6. Wallet purge (P0-1) and FINAL-4 (Dec 12)

- FINALIZE mode order: P0-1 purge, `t_3a3f2d07` web_sessions, FINAL-4 merge/push/deploy.
- P0-1 (`t_26a9a717`, `WALLET-ROTATE.md`): filter-repo on mirror clone -> verified -> transplanted
  to main clone, permanent purge + `.gitignore`; no force-push; rotation a joint human step.
- FINAL-4 (`t_ec2c8cfc`): all night/kumiho branches merged (UX-I `d7f2519`; 3 ancient excepted),
  registry `_ensure` hardened (ORA-00955 own try); pytest 1,281/7 skipped. Approved force-with-lease
  `6b0ad8f`; CI lifespan pin for fastapi 0.168 `3d98a34` (CI `48950399701`); server at `3d98a34`
  (backup `final4-20261212-080739`, wallet/db kept), pm2 online, sync 100+22x2, registry 252.

## 7. The long harvest (Dec 11-12)

- ~100 narrow cards, same loop (scan -> smallest slice -> RED pin -> walkthrough): `print`->logger
  across web/api (`t_f60ce272`, `t_090681f2`, `t_d14ebe4e`/`t_06ced8d3`, `t_df31d91c`,
  `t_85ea5647`/`t_fb6b5da8`, `t_532631cf`); silent-except logging (automod `t_0147d38b`, offline forms
  `t_bcd7a002`, giveaways `t_982f23ab`, database `t_034f1e56`); modal defers (`t_74379736`,
  `t_1cf19dc2`); MERGE nested-VALUES fix (`t_3eae3c17`, 14 tests RED9->GREEN).
- Test-only safety net: resolve-guilds 30 (`t_2bc138d9`), notes 18, EmbedBuilder 21, commands-write
  18, settings-write 26, guild-stats 22, discord-live 24, room-setup (`t_6905673d`), voice happy
  (`t_d1a03d84`), auth callback (`t_1113b716`), logs API (`t_ec2f0629`), lifespan 10 (`t_57508ba2`),
  panel-auth (`t_70d1d14d`). Suite points: 159 -> 177 -> 180 -> 291 -> 1,281.
- Restraint proof points: pyflakes slices opened only after proving names unused in every unmerged
  branch; `t_3a3f2d07` held for its schema decision; P2-4/P2-1 waited for merge prerequisites.

## 8. FINAL5 grouping, i18n core, DE catalogue (Dec 12-13)

- Basis: `i18n-research/` + ROADMAP — default EN, TR prefix names as aliases, TR+EN first,
  DE/FR/ES phased, DDL script for DBA with `_ensure` fallback.
- FINAL5-G1..G6 hybrid groups (`/ban`+`/timeout`; `/ses`/`/kanal`/`/kayit`; `/yetki`; economy/
  giveaway groups; leveling+voice 6->4; fun/utils; forms/forum/suggest EN; `/owner`+`/setup`+
  `/tur`+`/help` with alias-conflict fix `t_c2b9992f`). FINAL5-INT (`t_2af7dfde`): perm-key
  migration, 55 slot pins. CATPERM (`t_f2a17c78`): category sync/set-role + quick-setup visibility.
- I18N: C1 core (`t_401e9ffe`), C2 (`t_ab6dc7e1`), S1 `/language`+guild default+backfill
  (`t_10601b1b`), S2 error core/Translator/help/tour (`t_f467a342`); Wave D cog ingestion D1-D12
  (setup, fun, leveling, economy, moderation, private_voice, utils, tickets, forums+suggestions,
  admin remainder, owner/nsfw/role_sync, Events A/B); Wave E DE (E-CORE + 7 cards). Parity
  EN 2,654 = DE 2,654 exact, 0 placeholder mismatches; TR 2,643 by plural design. Suite 1,304/38F
  -> 1,375/26F -> 1,450/1F -> 1,451/0 -> 1,460/0; INT-2 proved 26/26 integration-caused. Slots 57.

## 9. FINAL ship + live fixes (Dec 13, 00:34-01:xx)

- FINAL (`t_7f8f942f`): FF to main `f05bd25`, pytest 1,460, pushed; CI `49029177263`; server pull+
  restart, sync 57, registry 302, i18n tables created, 3 guilds backfilled (`main`=origin=server
  `1a53bc8` at verification).
- Translator setter (live finding): `t_fd8f72ef` -> `await tree.set_translator` helper, 10 tests;
  cherry-pick `c32fc2d` pushed/deployed, log "Translator baglandi", error 0.
- Utils `owner` alias (live finding): worker done-without-commit caught; manager commit `9b8ac29`
  -> main `e28841a`, suite 1,472, pushed/deployed. Human jobs stayed: `i18n_schema.sql` DBA run,
  `.env` TOKEN_ENCRYPTION_KEY, live test, CATPERM for the observed log-channel 403.

## 10. UX-SIM snapshot personas R1-R5 (Dec 13)

- Setup: SURFACE snapshot generator (`t_5db7e0f7`, harness 6 tests) + 5 blind 0-knowledge personas
  (P1 Novice TR, P2 Owner TR, P3 Moderator TR, P4 English Admin, P5 Event Mgr TR; `t_0f91500f`).
  Loop (`ux-sim/LOOP.md`): snapshot -> personas -> A/B/C evaluator -> fixes -> score compare;
  close when A sev1/sev2=0.
- R1: P2 2F/3P/2fail, P5 43%, P4 EN leaks, P3 Warn unclear. `EVALUATION.md`: no sev-1; sev-2 roots =
  docstring `.help` bypass, parentless `cmd.*.help`, TR help.* 21/33, `loc` missing in 9 views,
  TR-only log tokens, missing Warn button, nonexistent greeting setting. Fixes: suite 1,547, EN=DE 2,827.
- R2 eval A-sev2=2 (39 undescribed log/db paths, category map) -> fixes: 1,562, EN=DE 2,893, "no desc"=0.
  R3 personas up (P3 4/10->9/10, P5 43%->93%); eval A-sev2=3 (signature clipping, rage fallback,
  hierarchy audit) -> fixes: 1,581, EN=DE 2,905. R4 eval A-sev2=2 (form-delete summary, TR describe)
  -> fixes: 1,581, EN=DE 2,922, snapshot v5.
- R5 + `EVALUATION-R5`: CLOSED sev1=0 sev2=0 (sev3 backlog 2). Suite 1,585; main 256 ahead of origin;
  ship gate to user.

## 11. NEXT + FR + dashboard slice; ship `6b817b5` (Dec 13)

- Wave: NEXT-A1 toggle note, NEXT-A2 save hint, NEXT-B modpanel history/warn Undo/period filter,
  NEXT-SWEEP leveling TR describe, NEXT-C1 harness (`t_2303d946`), DASH-SCOPE plan (`t_95d962b4`:
  47 files, 38 TR, SettingsPage worst; panel chain localStorage>navigator>en), FR wave (CORE+7).
- Integrated: suite 1,619; EN=DE 2,944, FR 2,900 (44 missing) -> FR-SYNC parity exact, suite 1,620.
- DASH-IMPL-1 (`t_d87edfbf`): settings `language` GET + `GET/POST /api/settings/language/{guild}`
  (whitelist, write-gated), light LocaleProvider, SettingsPage block. Suite 1,638, node i18n 6/6.
- SHIP `6b817b5` (325 commits, approved): CI + dashboard deploy success, server pull (backup
  `20261213-1002`), pm2 online, registry 302, domains 200.

## 12. Emulator era: EMU R1-R9, LANG, EN-CLEAN (Dec 13)

- Built a real-render Discord emulator (`t_bb9c0f52` core, `t_def19d42` UI, `t_95053a41` protocol;
  contract 127.0.0.1:8799 session/state/act/transcript; emu tests 55 at integration). EMU-DM
  (`t_53914bfa`) measured real facts: DM `f.help` 12x Server-Required spam, `f.daily` double embed.
- EN-DOC T1-T6: all repo docs + live logs to English; rule EN-CLEAN-5 (new entries English, quoted
  output verbatim) still stands.
- EMU-EVAL sev-1: `Database.execute` returned None, economy read `.rowcount` x13 — `/pay` debited
  sender, crashed before credit (live money bug). FIX-EMU: A1 rowcount contract, A2 side-effect-free
  cog_check + keyed titles, A3 help-not-found i18n, A4 panel guidance, A5b bundle, HARNESS-EMU-1/2;
  manager fix for cog+bot double-render (`error_already_rendered`). DM spam 12x->0. Suite 1,752.
- R2-R5: wallet KeyError=B (FakeDB), panel silent=A/sev2 -> FIX-R2-A2 `on_error`; R3 money loop passes
  (655->605); R4 pay/purge complete, eval all-B (FakeDB warns/icon) -> FIX-R4-H pins 110; R5 warns->
  history->Undo executed, leaderboard sorted. Suite 1,816. EN-CLEAN-1..5: comments 0/959 TR verified.
- SHIP `f602ded` (270+): first boot slash 50035 (desc >100) -> `_fit_slash_description` cap + pin,
  redeployed sync 57. SCENARIOS-20/N1-N20 + EMU-R6: harness-B heavy (converter internals, lifecycle,
  isolation); product: converter taxonomy STAR, empty help category, `unit_coin`, purge-log content.
  Owner DEC-D1 mention prefix ON, D2 giveaway edit, D3 event-role grants, D4 rank enrichment
  (weekly blocked: no timestamps in cumulative counters), D5 owner-bypass stays. FIX-R6 suite 1,942.
- R7: N19/N1/N20/N13 verified; edit-log raw keys (13/14 `events.messages.*` missing, A/sev2) ->
  FIX-R7 suite 1,990. R8: P5 giveaway chain proven; N6 gap = no button grant flow in setup panel ->
  FIX-R8-A1 adds it. LANG-1..5: web/api TR->EN (0 left), Docusaurus en, SettingsPage i18n, test cleanup
  (132 files). Suite 2,014; dashboard 15 green. R9: causal grant ring proven in emu (deny -> panel-button
  grant `/purge` -> positive control opens); double-mention cosmetic fixed (43 tests). `@bot f.help`
  no-dispatch found here; shipped as CONF-1 in Sec. 14.

## 13. CONF, token-sharing gate, competitor + AI debate (Dec 14)

- CONF-2..5 integrated: slash short-desc keys, welcome-DM guidance, landing EN+showcase, three-form
  help/tour guidance. Locale merge repaired by deep-merge (218 dup keys out); targeted 72 passed.
- Token-sharing gate: live mentions might hit Hermes (server+PC) sharing Kumiho's token alongside
  DEC-D1; CONF-1 (`t_ec93cea2`) held unmerged. Resolution: Hermes DM-only — PC
  `discord.ignored_channels="*"` (DM exempt), owner-only users, server verified Hermes-free.
  Activates on owner's separate-shell gateway restart. CONF-1 merged in mega-wave.
- COMP-1/2/3 + AI-A/B/C (6 reports; synthesis `FOXY-AI-SECURITY-REPORT.md`). GAP top-10: role
  menus+auto-role, join gate, automod depth, appeals, ticket depth, suggestion completion, giveaway
  completion, anti-nuke, polls+starboard, invite achievements.
- GAP B1 (8 features, suite 2,205; TR 3,456, slash 61), B2 (automod depth, ticket depth, anti-nuke,
  join-verify button native; 2,299; TR 3,616), B3 (voice roles, edit/delete logs; 2,348; TR 3,644).
  Top-10 done except suggestion tally (D-R7-2). EMU-GAP blind: P1 41% P2 33% P3 52%; manager classed
  PRODUCT sev-2 set/status mismatch (+ harness panel-post/voice gaps) -> GAPFIX-1/2.

## 14. Mega-wave, ship `3833d4c`, Oracle `mode` bug (Dec 14)

- Max-parallelism wave (music G18 + captcha deferred): G4R automod ladders, G5R tally persistence,
  G7R snapshot/restore, G9R ticket pre-forms+autoclose, G14 custom commands, G15-P0 AI Phase-0
  measurement (`intent_metrics`, `/owner intent-summary`, suite 2,365 at step, no model), G16 string
  overrides (welcome slice), G17 analytics/activity roles, G19-ES Spanish catalogue, G20 rep, G21R logs.
- Integrated (GAPFIX + 11 + CONF-1): suite 2,623. Repairs: PK union (+10 tables), restored sync helper,
  constants, G4R/GAPFIX-2 transplant, es EN-fallback fill (ES-FILL later real).
- SHIP `f32da36..3833d4c` (529 commits, "pushla"): CI `49395127415`, 4 domains 200, backup+ff-pull+pm2,
  sync 70, registry 388. Same-window live bug: Oracle ORA-00904 on bare `mode` column — `role_menus`/
  `anti_nuke_settings` never existed live despite FakeDB-green tests. Renamed `menu_mode`/`lock_mode`,
  suite 2,679, push `1253576`, redeploy verified in boot log. Lesson: no bare keyword columns in DDL;
  always grep live boot created-table lines.

## 15. Flows research + Phase 1 (Dec 14-15)

- RES-1 (`FLOW-SECURITY-RESEARCH.md` 813): Carl-bot/YAGPDB/MEE6/Dyno/Sapphire -> invariants: ceiling
  intersection re-checked per fire, layered loop prevention, buckets+breakers, tier allowlists
  (forbidden by absence), dry-run lifecycle + audit. R1-R20 red-team; narrow Phase 1; invoke/content/
  chaining deferred behind gates.
- RES-2 (`FLOW-EVENTS-CATALOG.md` 480): 12 in-tree proto-flows, event catalog (incl. explicit
  non-events), action catalog (bot perm/ceiling/target/reversibility), NEEDS-EMISSION E1-E8.
  Owner examples as P1 rules: level>=15 crossing->role; voice_join->bot send (no webhook `say`);
  voice_left->capped timeout with provenance suppression.
- IMPL-1 (`t_6b1a08ba`): rule store + dispatcher (ceiling bot∩owner∩enable-snapshot per fire; depth 3
  + visited; buckets actor 5s floor, rule 10/min burst20, guild 120/min burst240, daily 10k, max5/event;
  breakers; kill switches `FLOW_ENABLED` OFF default / suspended guilds / per-rule), template allowlist
  single-pass render (mask `@everyone`, 2000-char recheck, mentions off), dry-run lifecycle
  (edit->testing; enable needs dry-run on current hash), 1 audit row/decision, denials silent.
  Pins `test_flows_impl1.py` 48. Fixes: budget once/rule/event, dry-run peek, cache keys, enable
  pre-check, `<@&id>` parse. Shipped with mega-ship window (2,679).

## 16. Flows Phase 2, web, overnight audits (Dec 15 01:xx-04:40)

- Wave: FLOW-P2 (`t_aed35428` reaction/nick/XP-coin caps, timeout hardening), DDL-GUARD (`t_f4269777`
  CREATE TABLE sanity from the `mode` incident), PV-FIX (`t_78361f98` channel123 residual),
  ES-FILL (`t_ef2d5d59` 274 es keys), WEB-FLOW-API (`t_76c7b86b` CRUD+dry-run+audit server-ceiling),
  WEB-FLOW-UI (`t_de8a9a27` Flows page), WEB-COVERAGE (`t_0b35e83b` settings pages for mega-features).
- OVERNIGHT LOOP (min 5 parallel, English cards, sandbox-only tests): NIGHT-1 blind emu UX+fixes
  (`t_1563f8ef`), NIGHT-2 red-team fix-on-success (`t_e16f0853`), NIGHT-3 soak/fuzz invariants
  (`t_5f511b42`), NIGHT-4 observability (`t_33c2b6c0`), NIGHT-5 template audit doc, NIGHT-6 dangling+
  persisted guard state (`flow_guard_state`; buckets stay memory, documented), NIGHT-7 docs guide x5.
  Plus FLOW-LOAD (`t_ddf02b14` before/after numbers), FLOW-UX-PERSONA2 (`t_cee6b6fd`; emu defaults
  `FLOW_ENABLED=1` sandbox, kill-switch unit-pinned), FLOW-I18N-AUDIT (FlowsPage localized).
- Wave-2: N8N-API (`t_52fef281` graph model+`flow_rule_graphs`+endpoints+view) + N8N-UI
  (`t_d8ed7f72` visual editor). 14 cards integrated (2,894 -> 2,962 pre-ship); shipped `dd77a23`
  (graph/editor live, load soak, blind UX2 report, P3 design spike Sec. 18).

## 17. Security review + fix wave (Dec 15)

- SEC-REVIEW (`t_e8b1a29e`, 524 lines) vs RES-1 SS4.1-4.8: H-2 HIGH = web enable lacked bot-ceiling
  pre-check (empty snapshot vacuous-pass); H-1 = guard stamps never persisted (manager-fixed in
  `dd77a23`, `TestGuardStateKeys`); M-1..M-11/M-13 (executor binding, origin tagging, suspend
  persistence, 429 backoff, seed guard, denial budget-burn...), L-1..3, prioritized fix list.
- FIX-SEC-WEB (`t_d04234c2`) closes H-2 (server-side ceiling, fail-closed 503; real-eval dry-runs);
  FIX-SEC-CORE (`t_d838cf16`) dispatcher; FIX-SEC-COG (`t_4b197491`) cog findings. Shipped at
  `ab87ac85`: suite 3,007, locale 0 lost vs `dd77a23`. Open then, taken same day: M-12 L2 approval, Phase 3.

## 18. Flows Phase-3 + Phase-4 (Dec 15)

- P3-DESIGN (`t_26f62159`, 1,081): 3C invoke = leaf-adapter registry (never command strings; structured
  argv; invoker-tier = rule owner, 4-gate re-eval; risk-tiered starter set); 3A `message_created`
  closed-match only (no regex v1; matched in memory, stored never; content = condition, never value);
  3B chaining DAG-only (static cycle check, shared trace budget, worklist). All default OFF.
- P4-DESIGN (974): 4C boolean AND/OR/NOT (leaf cap 3); 4A channel-scoped content (already expressible);
  4E voice-duration leave-threshold v1; 4B level role-swap (expressible); 4D velocity alerts + new L1
  `send_embed`. Schema proposals approval-gated (SS9); as-implemented status SS13.
- Autonomous build -> local main merge `96085998` (base `ab87ac85`, 122 ahead, not yet pushed):
  M-12 L2 hash-bound second-admin approval (fail-closed audits); 3A (`FLOW_CONTENT_TRIGGERS_ENABLED`
  OFF), 3B DAG (`FLOW_CHAINING_ENABLED` OFF), 3C registry v1 rep_count+grants (`FLOW_INVOKE_ENABLED`
  OFF); editor + P4 catalogs; boolean any/not_; `msg_burst` (`FLOW_BURST_CONDITIONS_ENABLED` OFF);
  `actor_is`; voice/stream minutes in-memory v1 (`FLOW_VOICE_TIME_CONDITIONS_ENABLED` OFF);
  `send_embed` L1; 7 unified presets. RT3 16 findings + P4 12 pins closed (1 xfail: literal markup,
  mentions-off mitigates); L2 audit fail-closed; gate tree-walk; tracker LRU 4096; children cap;
  create-stamp deadlock fixed; `feature_off` wired; suite 3,551/9skip/1xfail, dash 25/25, independent
  rerun matched. Test hang root-caused (load_extension sys.modules/ContextVar split), fixed test-side.
  Ship notes `FLOW3-SHIP-NOTES.md`. Boot-log DDL greps owed on ship; pushes landed Sec. 20.

## 19. Dashboard first-run / cleanup (Dec 15)

- First-run (`a54e96db`, base `217d5910`): audits found Settings buried in `/logs/settings`, no guild
  selector/loading in logs, zero-guild blank, 3 unlabelled perm systems, no onboarding, empty-states
  blaming time filter, 763 hardcoded TR; blind personas 1P/10P/4F. Fixes: grouped sidebar+Settings nav,
  LogSystemLayout selector/loading/back-link, NoGuildState, PanelAuth own-level read-only, Overview
  checklist (verifiable only), switcher persisted, i18n namespaces (tr/en/de/fr 1,058; es 797 pre-gaps),
  dual-cause empty states, presets endpoint+section (fill only), silent-fetch notices. Suite 3,553;
  dash 38/38; 0 lost/parity 0; verifier counted 56 TR lines left; persona retest 5/10/0.
- Cleanup (`7cf1b580`): es settings created (133) + es flows 306 -> 1,166/locale x5 parity, TR 60->0
  visible, welcome web UI on existing `welcome_settings` columns (`GET/PUT /api/settings/welcome`,
  row=enabled, no schema), preset quick-create (server expand, draft only, never auto-enable).
  Suite 3,565/1xfail; dash 40/40; union 0 lost; welcome/person-watch PASS, burst PARTIAL (gate at denial).
- Residuals (`ec66c611`): welcome checklist deep-links web block w/ live GET state; preset modal defaults
  + amber env-gate upfront (`params_schema.default`+`env_gate`); welcome channel mention/name resolve.
  npm 40/40, API 63 passed.
- FLOW9 web (`d4916d64`): landing 5-lang honest flows card/og/CTA/permissions=8 note; docs quickstart P0s
  (env names, `FLOW_ENABLED` named); mobile shell <=860px (375px screenshot-verified); es fixes; a11y
  (native buttons, focus trap/Escape/return-focus, combobox keys).

## 20. FLOW9/10/11 tails (Dec 15)

- Tail merges (`bb87a9bc`/`c4fe5a27`/`92be0378`/`b0f07e55`): landing visuals, preset gate badges,
  voice-persistence PROPOSAL doc (no schema), docs local search; MDX `{user}` SSG crash fixed
  (`beaa242d`). Flow waves pushed same day (`faa5d59e`/`beaa242d`/`1d0b8de7`, CI green); server bot
  pull+restart awaited owner word (`ab87ac85` stayed live until Sec. 22).
- FLOW10 (`3855f298`): `f.panel` + `PANEL_URL` (default admin-foxy.duckdns.org) on help/tour/setup;
  flows help category + double-prefix strip + `akis` alias (pin 70->71); member nick/avatar/thread web
  toggles. Suite 3,580/1xfail; dash 40/40.
- FLOW11 (`e21ef3e5`): slowmode invoke 2nd leaf (L1, 0..3600s, panic-blocked, shared gate);
  `send_message` literal-markup neutralisation (xfail closed); skip-link/vh-h1 a11y; es slash <100.
  Suite 3,606/0xfail independently reproduced; dash 40/40.
- FLOW11b (`73e15650`/`0f83fd19`): 9 es catalog strings <=90 (307 long es = help bodies via <=100 desc
  siblings); voice persistence behind `FLOW_VOICE_PERSISTENCE_ENABLED` OFF (`flow_voice_day_totals`
  `_ensure`, MERGE at segment close, SUM read only when rule loaded, DB-fail -> memory, UTC buckets).
- Translator2 (`b848ec7e`/`17c340fc`): reads `TranslationContext.data` first — 66 literal slash nodes
  localize (de/fr probe <=100). FR/DE terminology fixes. Editor P1 (`f524afd0`): slowmode registry,
  trigger-gating warnings + one-click switch, disabled-with-reason catalog, range hints; tail: editable
  boolean groups (cap3/depth2, round-trip) + `actor_is` member picker over `/discord-members`.
  Accidental `git add -A` staging .worktrees gitlinks corrected (`4cd85cdc`); lesson logged.

## 21. FLOW12 parity sweep + bot-mediated bridges (Dec 15-16)

- Parity merges in order: observability (`4248c0db` gate line + latest-5 executions), join-verification
  web (`45edf9d9`), auto-role web, level-rewards web (replace-all, bot cache refresh), automod web
  (ladders/exemptions stay Discord), giveaways list+history (`?include_history=true` latest20),
  leveling-settings web, role-menus read list, polls read list (live-only, counts w/o voter ids).
  Dash npm 56->58->62->64->68->74; builds green. Real bug in sweep (`c76c973b`): `get_role_menu`
  selected reserved bare `mode` (canonical `menu_mode`) so lookups silently failed — dual-read fix.
- Perf: async locales (entry 495->127kB branch, merged 85.9kB+vendors; 66/66), route-lazy+vendor chunks
  (970->907kB), landing below-fold lazy (352->322kB), 73-file dead charts subtree + d3 deps deleted
  (BFS zero importers), dead SettingsModal deleted, 52 unused locale keys x5 deleted (1,299/locale),
  9 dead assets, CSS -20kB. Execution retention: prune at init, `FLOW_EXECUTION_RETENTION_DAYS` def. 90.
  Draft release `v2026.12-flows-wave` notes refreshed (431-473 commits) while draft.
- Bridges (pattern: API writes per-request files atomically; bot cog drains on tick via own code;
  own default-OFF gate each; gate-off POST = localized 503): giveaway cancel (`f294e22f`+UI `2a48b401`;
  shared-file race fixed -> `Data/giveaway_requests/req-*.json`+atomic replace `929eb8c4`; `json_save`
  atomic temp+fsync+replace, 28 sites audited, `365c156a`), start (`89ee6803`, text-prize, drain-before-load),
  reroll (`60a3ea33`, history-only idempotent pay), role-menu publish (`5cc5bf76`, 10s drain loop),
  poll end (`d20585bb`). Emu rounds: R1 blocked harness-only (`wait_until_ready` death) -> tick fix
  (`8ce4bb15`); R2 START/CANCEL/REROLL/PUBLISH/END drain OK (`FakeReaction.users` mirror `20f40064`);
  R3 all OK except STATE mirroring -> FLOW12w mirrors tick sends; R4 start->react->cancel(winner)->reroll
  ALL PASS. CI locale-cache pollution fixed (`67d0c678`). Suite at `cae2ae83`: 3,847/9skip; prune2 543->10 wts.

## 22. Deploy #1 + published release (Dec 16, 04:20)

- PROD (approved): foxy `144.24.243.224` `~/prc/foxy` `ab87ac85`->`d5e9e9fd` ff-only (backup `.env.bak`
  + `Data/*.json`); pm2 Bot+API restarted; boot: `flow_command_allowlist`+`flow_voice_day_totals` created,
  slash sync 71, openapi 200.
- Bridge gates ON in prod `.env` (read True): `FLOW_GIVEAWAY_WEB_CANCEL/START/REROLL_ENABLED`,
  `FLOW_ROLE_MENU_WEB_PUBLISH_ENABLED`, `FLOW_POLL_WEB_END_ENABLED`; unauth POST -> 401.
- Release `v2026.12-flows-wave` PUBLISHED (github.com/mrKyrik/foxy-bot/releases/tag/v2026.12-flows-wave;
  docs `a9381f13`). Sandbox `emu-test.service` created server-side; SC2/SC3/SC4 voice legs PASS after
  FakeDB mirror (`5c44d0f2`).

## 23. FLOW13 persona-fix wave + deploy #2 (Dec 16, 04:35-07:15)

- Path locales (`9202bfc9`): dashboard `/tr|en|de|fr|es` prefix + URL-preserving switcher; landing en+tr
  84 keys (de/fr/es->en); docs en+tr (flows+settings TR, rest EN fallback). Dash 81/81, landing 6/6.
- Level-reward mode (`75da9604`): stack (default) vs sequential (swap at grant, hierarchy-guarded),
  `level_reward_settings` table, API+web+Discord toggle. Dash 82/82.
- Analytics names + Settings nav (`07b34331`/`5475fe03`): `#channel`/`@user` resolved, deleted calm label;
  scroll-container nav + jump chips; Custom Texts human labels + real default previews (API
  `default_text`). Dash 101/101. Contrast AA (`8b1a4ac3`, muted 3.41->5.37:1) + inviter names
  (`e3ac3738`): dash 116/116. Gantt (`bd74936d` legend==fill, blue #1D4ED8 6.25:1): 121/121.
  Invite arity (`d2cc0a32`): stray args dropped, AST audit test; agent conftest deliberately excluded.
- FLOW13g wave-2 (7 merges): dry-run content parity (bot `_content_match_view` mirror, gate badges,
  remedy texts), deduped giveaway-start endpoint, voice SELECT+labels, join-gate master switch +
  `channel_type` picker, zero-guild row-on-join+heal, suggestions upsert (SQLite wipe dead), automod
  no-materialize PUT, overview names. FLOW13h wave-3: epoch guards+resets, keyboard/SR a11y, auth
  honesty, ticket timing, queue outcome polling, unified `canWrite`. Dash 166/166.
- FLOW13i hard surfaces: Custom Commands comprehension (validator-true labels/hints, honest
  no-variables sheet — `{user}` literal verified, verbatim preview, humanized errors); Custom Texts
  precedence fix + LIVE EMBED MOCK (click-focus, blanks show defaults); flows errors humanized (41 codes).
- FLOW13j wave-4: cmd template variables `{user}/{username}/{server}/{channel}/{args}` pre-sanitise;
  panel-perm parity (owner-only Discord, highest-wins, `/panel-access` primary); ticket honesty;
  L2 explainer/demotion/audit note; retention prunes 365d + all-time captions + analytics-window DESIGN
  (buckets deferred, GO batched-flush — Sec. 29.1); role-menu edit-in-place queued (message-first).
  Dash 189 tests.
- REDEPLOY #2: `d5e9e9fd`->`eb6667c4` (cmd vars, panel guard, prunes, ticket timing, voice/join/zero-guild/
  suggestions/automod/invite/dry-run fixes). First boot `ozelkomut` desc >100 (50035) -> 92 chars, redeploy,
  sync 71, gates True. Last deployed commit at HEAD (62 behind `be4c21b1`; docs `94f49e07`).

## 24. FLOW14 simplification + FLOW15 (Dec 16, 07:45-07:55)

- FLOW14 (5 merges, dashboard-only/CI): Overview essentials card (welcome/log/language, collapses when
  set) + Settings search (20-section index); LanguageSwitcher on Login/logs/sidebar chip; mobile sticky
  saves/drawer/overscroll; `f.log` hints registry-checked (26 hinted/4 web-only); quick-rule wizard
  (selam-reaction/welcome-voice/level-swap/+grant_role, gate badges) + "advanced editor" label. Dash 229/229.
- FLOW15 (7 merges, tip `2d01ef1d`, docs `b7e4c48d`): es flows 22 keys (2 placeholder-identical legit;
  deferred scan 158 sentence + ~119 short -> Sec. 28 `flow19-esrest`); outcome/reason badges x5 (11+63,
  raw code in tooltip); 19 `alert()` -> inline role feedback + visible PanelAuth delete; dirty-draft
  guard (9 snapshots, GuildContext veto+snap-back, anchor guard, beforeunload; popstate remainder);
  MultiSelect listbox keyboard pattern; html `lang` sync (LocaleContext+boot script; OAuth via
  localStorage); paged `discord-members` envelope (q/limit/offset, deterministic, 10-page bound;
  bare call byte-parity — consumer wiring deferred to flow19); fresh-guild log ON-defaults materialized
  at 15 row sites (no schema). Suite 3,992/9skip (802 sub); dash 246/246; `alert(` grep src = 0.

## 25. FLOW16 first-glance + FLOW16b welcome/goodbye cards (Dec 16, 08:10-08:35)

- FLOW16 (5 merges, dashboard-only, tip `413b7845`/`c9b1c038`): Overview status sentence + ONE primary
  action (null never "missing"); sidebar plain hints + jargon descs + inset-bar active cue; log-layout
  guild select guarded+snap-back (closes FLOW15 remainder); 20 Settings subtitles; Flows explainer +
  gate line + summary strip (zero-rules -> wizard) + plain tier chips (L0 sends / L1 preview / L2
  preview+second-person, code suffix kept); 10 log-page subtitles + empty states deep-link settings.
  Dash 263/263.
- FLOW16b cards (merges `0abbaba1` bot/`f8285866` token/`3bc566c0` web + fixes `af3d7bd1`/`fbdf889a`/
  `d7e40000`/`b3ff2033`, docs `027d74b1`; owner screenshot spec): bot `core/welcome_card.py` 1200x480
  (cover-crop, circular avatar+ring, scrim panel, LRU16, Roboto TR-safe), storage
  `Data/welcome_cards/bg-{guild}.*`+sidecar (welcome/goodbye enabled+phrases, atomic writes); welcome
  falls back to embed on any failure; goodbye path newly added minimal sidecar-gated (no schema change).
  Token: rank mechanism mirrored reverse (web mints/Discord consumes) — `welcome_card_tokens` ensure
  table (PK entry restored at integration), 5MB/4000px/10MP magic-byte caps, burn-on-success,
  `/setup welcome-card` leaf. Web: upload/delete/preview/PUT in welcome block, additive `card` GET block,
  defaults OFF on web upload vs token-path default-True-if-absent (both intentional, recorded).
  Composed via AST graft (22/22), filename unified `bg-`, locale sorted x4, PIL `MAX_IMAGE_PIXELS`
  pollution root-caused+isolated. Suite 4,024/9skip; dash 264/264; targeted 144; sample PNGs vision-checked.

## 26. FLOW17 `f.quote` + FLOW18 clarity -> HEAD (Dec 16, 08:50-09:00)

- FLOW17 (merge `04e6abc3`, feature `c042a683`): owner screenshot (portrait right, serif quote, attribution
  bottom-left); mid-flight owner correction = EN name `quote`, no soz/alıntı aliases (clash-checked).
  `core/quote_card.py` 1200x675 (gradient+vignette, rounded portrait cover-crop, initial-disc fallback,
  curly serif wrap/shrink, `MAX_QUOTE_CHARS=600`, dash+name / at-username attribution). Hybrid fun cog:
  prefix reply-only (resolved else fetch mirror; empty/system distinct errors), slash optional jump-link
  via new `parse_message_link` (no-link/invalid/wrong-guild localized), 1/5s cooldown, locales x5 sorted,
  slash top-level pin 71->72. Targeted 92; full 4,040 merged; sample PNG vision-checked vs screenshot.
- FLOW18 (5 merges `39b3ac3f`..`1c3dcb4e`, dashboard-only): login/callback plain (+who-can-enter/privacy,
  identical redirects); cmdmgmt blocked-not-hidden truth + On/Off word pills + no-match state + aria;
  forms both creation paths named + "Post in Discord"; panelauth summary-from-rows + Can-edit/Read-only
  chips (rules-not-people honest); analytics subtitles + all-time (not %) titles (payload verified).
  Dash 285/285, build OK. HEAD `be4c21b1` "(full suite 4040 green) + surface regen" — base of this file.

## 27. Topic regrouping

### Flows research and Phases 1-4

Invariants before code (RES-1/2): ceiling per-fire, layered loops, buckets/breakers, tier allowlists,
dry-run lifecycle, 1 audit row/decision. P1 narrow slice (owner examples pinned). P2: more actions +
timeout hardening, template audit, persisted guard state, observability, soak/fuzz invariants,
red-team fixes, load numbers, n8n graph API + visual editor. Review H-1/H-2+M/L closed in FIX-SEC
wave (`ab87ac85`). P3: M-12 L2 approval, 3A content, 3B DAG chaining, 3C invoke registry — all OFF.
P4: boolean groups, msg_burst, actor_is, voice minutes, `send_embed`, presets; slowmode invoke +
voice persistence (OFF) followed. Detail: `docs/night-shift/flows/` (8 docs, Source map).

### Dashboard first-run / cleanup / clarity

First-run: reachable Settings, guild selector/loading, zero-guild, own-level auth, honest checklist,
i18n 1,058 keys. Cleanup: es 1,166/locale parity, TR visible 60->0, welcome UI, preset quick-create.
Clarity FLOW13-18 then per-surface: path locales, names resolved, AA contrast, Gantt, dry-run parity,
epoch guards, a11y, comprehension layers (live previews), first-glance copy everywhere (FLOW16/18).
Dash tests pulse: 15 -> 40 -> 74 -> 121 -> 166 -> 189 -> 229 -> 246 -> 263 -> 264 -> 285.

### Bot-mediated web bridges and gates

API cannot act in Discord, so: per-request atomic files -> bot tick drains -> bot's own code executes;
per-bridge default-OFF gate; panel shows gate state, 503 localized when off. Bridges: giveaway
cancel/start/reroll, role-menu publish, poll end. Hard parts: queue race (per-request files, atomic
`json_save`), emu tick fidelity (ready flag, FakeReaction, STATE mirroring) — rounds 1-4 to ALL PASS.
All five gates turned ON in prod at deploy #1, still True at #2. Flow-engine gates are separate (Sec. 29.3).

### Persona and emulator waves

Four generations, one A/B/C discipline: (1) SURFACE snapshot personas R1-R5 -> closed sev1/2=0, shipped;
(2) live emulator R1-R9/N1-N20 -> sev-1 money bug, DM spam, panel on_error, R9 grant ring proven;
(3) GAP personas -> set/status sev-2 -> GAPFIX; (4) flows personas (NIGHT-1, PERSONA2, ux2) + dashboard
personas P01-P32 feeding FLOW13, blind retests 1/10/4 -> 5/10/0. Harness debt (FakeDB, converters,
tick survival, STATE mirror) paid round by round in `ux-sim/` + `emu-runs/`.

### Welcome/goodbye cards and `f.quote`

Screenshot-driven image features (Sec. 25-26): cards = full-bleed bg, avatar circle, greeting/user/ID/
count; f.quote = dark portrait card, serif quote, attribution. Both synthetic-sample vision-checked
(TR glyphs, no clipping) pre-merge; suites 4,024 / 4,040.

### Deploys and the published release

FINAL `a112cfa` -> FINAL-2 `f036a0e` -> FINAL-3 `c0e0f10` -> FINAL-4 `3d98a34` -> FINAL5 `f05bd25` +
fixes `c32fc2d`/`e28841a` -> UX `6b817b5` -> EN-CLEAN `f602ded` -> mega `3833d4c` + `mode` fix `1253576`
-> flows `dd77a23`/`ab87ac85` -> pushes `faa5d59e`/`beaa242d`/`1d0b8de7` (server pending) -> DEPLOY #1
`d5e9e9fd` + release `v2026.12-flows-wave` published -> REDEPLOY #2 `eb6667c4`. Standing checks: backup
(`.env.bak`+Data), boot DDL greps, sync count, registry rows, openapi 200, pm2, unauth POST->401 probe.

### i18n completeness

Bot: TR base, EN default, DE parity 2,654 (Dec 13), FR parity 2,944 (FR-SYNC), ES assembled mega-wave
(274 fallback) -> ES-FILL real -> FLOW15 flows namespace; ~277 deferred keys = flow19 (Sec. 28).
Audit: user>guild>en verified, placeholders 0, TR plural by design. Dashboard: LocaleProvider slice ->
1,058-key migration -> es 1,166 parity -> async lazy + prune 1,299/locale -> path prefixes FLOW13 ->
html lang FLOW15. Landing: TR-heavy -> EN showcase -> en+tr 84 -> de/fr/es in flow19. Docs: EN sweep
T1-T6/EN-CLEAN -> en+tr locales FLOW13 -> TR admin batch flow19. Code English: comments 0/959 TR
verified Dec 13; logs English-only since EN-CLEAN-5.

## 28. The flow19 wave — integrated after `be4c21b1`

Five branches, each exactly 1 commit ahead of `be4c21b1`, merged to local `main` immediately
after this compendium was compiled (merges `028769e6`, `80e52231`, `e3fbf929`, `dcdba635`,
`67267a8b`; docs `7602c2c8`). Verified on the merged tree: targeted python 85 passed,
dashboard 296/296, landing 6/6, docs build en+tr green.

| Branch | Tip | Carries |
|---|---|---|
| `night/flow19-esrest` | `7af0c044` | Spanish leftovers: remaining EN-identical `es.json` translated (264+/264-) — closes FLOW15 deferred scan |
| `night/flow19-actorpaging` | `610d1346` | Actor picker paging: `actor_is` picker -> paged discord-members envelope (debounced q, 50/page, load-more, snowflake fallback, key x5) |
| `night/flow19-panelpaging` | `01152b89` | Panel paging: Panel Access member picker -> same envelope (scroll-append dedupe; role selects unchanged) |
| `night/flow19-landingi18n` | `2ca2a2b2` | Landing locales de/fr/es full parity (96 lines each) + Navbar/i18n wiring + tests |
| `night/flow19-docstr` | `91d27aba` | Docs Turkish batch: 6 admin pages (intro/kurulum/ayarlar/overview/commands/audit, 922 lines) |

Next in flight after the flow19 integration: the flow20 wave (welcome-block residue,
graph-editor residue, oda log parity, automod normalizer unification, remaining member
consumers) plus this compendium branch itself, merged above.

## 29. Open owner decisions

### 29.1 Schema approval — analytics daily buckets

Design-only, not implemented (`2db93154`; `scratch/flow13-analytics-window-design.md` at that commit).
`channel_message_stats` is cumulative-only (+`updated_at`), so windowed ("last 30d") rankings are
uncomputable. Proposal: additive `channel_message_daily_stats(guild_id, channel_id, user_id,
activity_day DATE, message_count)` PK-all, UTC days. Writer costed on hottest path (already 2 writes/
msg): per-message MERGE rejected (+~50%); recommended B = in-memory aggregate, 60s `executemany` MERGE
flush (crash loses <=60s advisory counts, documented). API: additive `?window_days=` (0/absent =
today's all-time) + `window_complete`/`window_from` honesty (pre-deploy history unbackfillable; synthetic
opening bucket rejected as fabrication). UI: All-time|7d|30d|90d, default All-time. Verdict: GO option B
as own task. Decision: approve table+writer+API, or stay all-time-only (captions already honest).

### 29.2 Schema approval — `xp_activity_daily` (weekly activity)

DEC-D4 shipped richer rank card; weekly ranking NOT built (no timestamps in cumulative counters; no
fake data shown). Proposal (approval required): `xp_activity_daily(guild_id, user_id, day DATE,
xp_gained, voice_minutes, message_count, PK(guild_id,user_id,day))`, MERGE upsert in `add_xp`,
`day=TRUNC(SYSTIMESTAMP)`; weekly = SUM last 7d (or ISO week); no backfill; optional 90d prune.
Decision: approve table+write path (+7d vs ISO-week + retention), or drop weekly ranking permanently.

### 29.3 Default-off flow gate enablement

Enabled in prod: only the five bridge gates (Sec. 22). Still default-OFF, no recorded enablement
decision: master `FLOW_ENABLED`, `FLOW_CONTENT_TRIGGERS_ENABLED` (3A), `FLOW_CHAINING_ENABLED` (3B),
`FLOW_INVOKE_ENABLED` (3C incl. slowmode/rep_count), `FLOW_BURST_CONDITIONS_ENABLED`,
`FLOW_VOICE_TIME_CONDITIONS_ENABLED`, `FLOW_VOICE_PERSISTENCE_ENABLED`; plus per-guild suspend +
breakers. Panel already renders gate state honestly (FLOW12 line, FLOW9/10 badges). Emu sandbox sets
`FLOW_ENABLED=1` by design. Decision: which gates, what order (P3-DESIGN SS6/SS9), what soak criteria.

### 29.4 Production deploy past the last deployed commit

Last deployed: `eb6667c4` (redeploy #2). HEAD is 62 commits past: FLOW14 (dash/CI), FLOW15 bot bits
(log defaults, paged members API), FLOW16 (dash), FLOW16b cards (bot+token table+web; boot grep for
`welcome_card_tokens` created still owed), FLOW17 `f.quote` (slash 71->72 sync), FLOW18 (dash).
Decision: approve next deploy (`eb6667c4`->main, +flow19 if merged first) with standing checklist:
backup, ff-pull, pm2 restart, boot greps, sync count, openapi 200, gates True, unauth->401.

### 29.5 AI phase thresholds

No model ever called. Exists: debate reports + Phase-0 measurement (G15-P0: `intent_metrics`,
`/owner intent-summary`, suite 2,365 at step). Synthesis gates Phase 1 on owner-set numerics:
Phase-0 gate = top-20 intent list, material intent-shaped share (owner sets threshold pre-build);
Phase-1 utility = resolution rate, wrong-command rate (emu persona script), fallback rate, p95,
cost/resolved vs baseline (AI-A >=50% example is proposal only); security gate mandatory = red-team
pass on exact launch config, zero forbidden tools/cross-guild/egress — fail = no ship regardless of
utility. Phase 1b/2/2b gates + SS7 kill conditions in `FOXY-AI-SECURITY-REPORT.md`. Decision: set
thresholds + adopt/amend kill conditions, or park AI (instrumentation keeps measuring at zero cost).

### 29.6 Older residuals

Still on books at HEAD: `.env` `TOKEN_ENCRYPTION_KEY` + DBA `web_sessions` DDL (memory/`_ensure`
fallbacks work); optional `scripts/i18n_schema.sql` DBA run; wallet rotate confirmation post-purge;
live Discord test with user; PC gateway restart (separate shell) to activate DM-only config. Non-blocking.

## Appendix — verification spine + where detail lives

- Python full-suite recorded counts in order: 10 -> 133 -> 166 -> 274 -> 1,281 -> 1,460 -> 1,472 ->
  1,547 -> 1,562 -> 1,581 -> 1,585 -> 1,619 -> 1,620 -> 1,638 -> 1,752 -> 1,797 -> 1,816 -> 1,820 ->
  1,942 -> 1,990 -> 2,014 -> 2,205 -> 2,299 -> 2,348 -> 2,365 -> 2,623 -> 2,679 -> 2,894 -> 2,962 ->
  3,007 -> 3,551 (1 xfail) -> 3,553 -> 3,565 -> 3,580 -> 3,606 (0 xfail) -> 3,630 -> 3,710 -> 3,748 ->
  3,845 -> 3,847 -> 3,992 -> 4,024 -> 4,040 -> 4,063 (HEAD at Sec. 30). Skips settled 9 (802 subtests FLOW15/16b; 820 FLOW20).
- Dashboard npm: 8 -> 15 -> 25 -> 38 -> 40 -> 52 -> 56 -> 64 -> 66 -> 68 -> 74 -> 81 -> 101 -> 116 ->
  121 -> 166 -> 189 -> 229 -> 246 -> 263 -> 264 -> 285 -> 296 -> 308.
- Detail: `WALKTHROUGH.md` + `docs/night-shift/STATE.md` (unchanged); flows `docs/night-shift/flows/`;
  AI `ai-integration/FOXY-AI-SECURITY-REPORT.md`; gaps `competitor-gap/GAP-REPORT.md`; i18n
  `i18n-research/ROADMAP.md` + `ux-sim/DASHBOARD-I18N-PLAN.md`; personas `ux-sim/` + `emu-runs/`;
  analytics design `scratch/flow13-analytics-window-design.md` @`2db93154`; release `v2026.12-flows-wave`.

## 30. Postscript — flow19 + flow20 integration (after `be4c21b1`)

- flow19 merged directly after compilation (Sec. 28 merge hashes; docs `7602c2c8`): Spanish
  leftovers closed (262 translated, 118 legit-identical classified), actor-picker and
  Panel Access paging adoption, landing de/fr/es (84/84 x5), docs TR batch 2 (6 pages,
  23 remain).
- This compendium merged (`34096a50` + Sec. 28 refresh `6cec2237`).
- flow20 merged: welcome-block residue (disabled-reason line, off-save delete confirm,
  known-channel validation with shape fallback); graph-editor residue (palette notice,
  node-face parameter summaries, trigger-only `message_created` blank seed); oda parity
  (`f.log oda create/delete/update` + `f.log voice camera`, dashboard hints unified
  30/30 at integration); automod normalizer unification (shared core normalizer on
  slash+web, anticaps window reject-on-change with echo allowed, antispam constants);
  member-consumers disposition (label resolvers deliberately legacy, pinned by tests).
- Integration fixes: dashboard hints for the four new leaves; three ES slash strings
  shortened under Discord's 100-char cap (translator-replication probe: 0 failures).
- Verification spine now ends at Python 4,063 passed / 9 skipped and dashboard 308.
