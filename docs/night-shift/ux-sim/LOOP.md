# UX LOOP — Persona Cycle Protocol

Final deadline: **2026-12-14 12:00** (tomorrow noon). Manager: main session (Hermes, manager).
No watchdog — the manager drives the loop wave by wave (watcher + STATE). Evidence is mandatory every round: scores and finding classes go in the file.

## Round (cycle) definition

1. **Refresh the snapshot** — once fixes are merged to local main, rerun `docs/night-shift/ux-sim/snapshot.py` and update the SURFACE-*.md files (manager commit, local main).
2. **Persona round (Round N)** — 5 blind personas (reading source code is forbidden; only SURFACE-<locale>.md + PERSONAS.md + their own previous report) rerun the tasks. Each persona produces 2 new variation tasks from its own task set. Output: `persona-pX-report-r<N>.md` + RUBRIC score + comparison with the previous round.
3. **Evaluator** — the source-access card verifies every finding: (A) real defect / (B) persona misconception / (C) snapshot artifact; severity 1-3; file-grouped FIXLIST.
4. **Fix round** — FIXLIST items are split into file-disjoint cards, run in parallel, the manager merges them into the integration branch/main (local), full-test green gate.
5. **Score table** — persona percentages per round are entered into this file; the trend goes into the manager report.

## Ending conditions

- **Time:** Dec 14 12:00 — at that point the loop stops, integration + full test are done, and the ship gate (merge already on main, local; push+deploy) is presented to the user.
- **Quality:** If a round produces no severity-1/2 real defects (A), the loop ends early (do not manufacture a fake round: new task variations would be fabricated at that point).
- **Budget:** 4M output per day; between rounds the manager monitors consumption, and if near the limit the wave start is deferred (reset at midnight).

## Score table

| Round | P1 Beginner | P2 Owner | P3 Moderator | P4 English | P5 Effectiveness | Note |
|---|---|---|---|---|---|---|
| R1 | mostly partial | %57 (2T/3K/2B) | mostly partial | mixed-language leaks | %43 | first measurement, including snapshot artifacts |

## Rounds

- **R1 (complete):** SIM1 harness + SIM2 tasks → 5 personas → reports on local main.
- **R1-EVAL (running):** UX-EVAL t_e58b88fa — finding verification + FIXLIST.
- **R2 (ready, gated):** 5 persona Round-2 cards blocked; will be released once fixes land on main and the snapshot is refreshed.
- **R1 fix integration:** F1-F12 (11 cards) merged to local main; keys overwritten during the key-merge (help.* TR, cmd.leaderboard.help, setup.language.*, tour.category_seviye_intro, ticket.setup_description, errors.permission_denied_body, cmd.suggest.help, giveaway.param_message_id_end) were re-uploaded from the source branches (manager). Snapshot v2 produced (TR 179KB). Full test: 1547 passed / 0 failed. EN=DE=2827 exact.
- **R2 evaluation (EVALUATION-R2):** R1 regression 8 FIXED / 3 PARTIAL (F4 log-db scope, F10 category map, F11 queue) / 1 GAP (category map). A sev-1=0, A sev-2=2 (E2-1 log/db \"Açıklama yok\" 39 paths; E2-2 member join/leave label) -> early-end criterion NOT MET, loop continues. Fixture mismatches + panel interiors came out C (artifact): warn form/purge confirmation/giveawaypanel exist in code.
- **R2 fix wave (running):** F1-R2 log/db keys, F3-R2 category map, F4+F5+F6-R2 small bundle, Harness v3. Next: integration + snapshot v3 regen + R3 personas.
- **R2 fix integration:** F1-R2..F6-R2 + Harness v3 merged to local main. Acceptance evidence: in the SURFACEs \"Açıklama yok.\"/\"No description.\" = 0; no TR leak in EN category headings. Full test 1562 passed / 0 failed. EN=DE=2893 exact. Snapshot v3 regen committed.
- **R3 scores (persona reports):** P1: most repeat tasks completed (P1-1/P1-3/P1-7 full; no failures, the rest are secondary-criterion gaps). P2: two tasks Failed->Completed. P3: repeat tasks 4/10 -> 5/10 -> **9/10** (overall 13/14 %93). P4: 3/8 -> 4/8 -> **7/8**. P5: 6/14 (%43) -> 6/14 -> **13/14 (%93)**.
- **R3 integration:** 5 reports merged to local main (walkthrough/state union only). EVAL-R3 running: R2 fix regression + early-end decision (A sev1/sev2 count).
- **EVAL-R3 decision:** NO EARLY END — A sev1=0, A sev2=3 (E3-1 signature truncation: root cause DefaultHelpCommand show_parameter_descriptions, verified with a live repro; E3-2 rage set bare cmd.set.help collision; E3-3 missing hierarchy check in the leveling reward role + silent grant error). R2 regression: F1/F3/F4/F5/F6 FIXED, F2 PARTIAL remaining (category map -> was in F3-R2, being closed this round). Panel interiors + most confirmations came out C artifacts (present in code). R3 fix wave (5 cards running): signature, bare-fallback+parent keys, hierarchy check, small bundle, harness v4. Next: integration + snapshot v4 + R4 personas (early-end measurement).
- **R3 fix integration:** F1-R3..F4-R3 + Harness v4 merged to local main. Acceptance evidence: full signature \"f.log mod channel <state>\" in SURFACE; `rage set` page correct text; full test 1581 passed/0 failed; EN=DE=2905 exact. Snapshot v4 regen committed (TR 210KB).
- **R4 scores:** P1: 8/14 -> 9/14 -> 12/14 -> **13/14** (no failures). P2: two tasks completed over three rounds; the rest partial (log channel selection guide, responsible-do path, offline state). P3: repeat set R3 9/10; in R4 P3-7 again 1/2 partial, 4/6 with variations. P4: repeat set 2/6 -> 3/6 -> 5/6 -> **5/6** (plateaued). P5: main tasks 6/14 -> 6/14 -> 13/14 -> **14/14 (%100)**.
- **EVAL-R4 decision:** NO EARLY END — A sev1=0, A sev2=2 (E4-1 form sil bare cmd.sil.help collision, root cause main.py:150-154 trying the bare candidate even when a parent exists; E4-2 leveling describe hardcoded TR strings :935/:982/:1037/:1065). R3 regression: F1/F3(product)/F4 FIXED, F2+norpun PARTIAL. Hierarchy warning + panel interiors ARE in the product (C artifact). R4 fix wave (4 cards running): form keys+bare hardening, leveling describe, small bundle+status+hub, harness v5. Next: integration + snapshot v5 + R5 personas (final measurement) + EVAL-R5 closing decision.
- **R4 fix integration:** F1-R4..F4-R4 + Harness v5 merged to local main. Evidence: correct `form sil` summary in SURFACE-tr; 0 TR describe leaks in SURFACE-en leveling; full test 1581 passed/0 failed; EN=DE=2922 exact. Snapshot v5 regen committed.
- **R5 scores (final measurement):** P1: 13/14 plateau (no failures; the rest are share confirmation/daily time fixture contradiction/alex monotony). P2: log-step/role-labels/hierarchy branch/permission-two-paths/offline contradiction closed; the rest narrowed. P3: repeat set score unchanged (P3-7 partial continues: no date filter, Undo promise, no past button in the panel). P4: repeat set 5/6 plateau; R4 fixes (signature, rage set, describe EN, hierarchy branch, hub name) verified. P5: main tasks **14/14 %100 preserved**; remaining: suggest closing fixtures, room-setup closing line, reward_add pre-warning.
- **CLOSING (EVALUATION-R5):** A sev1=0, A sev2=0 -> LOOP CLOSED. Remaining A sev3=2 taken into backlog (log switch <state> values; Save [disabled] hint). R5 results: P1 13/14, P3 core chain sound, P4 5/6 repeat set plateau, P5 %100. R1->R5 trend in the LOOP table; all reports under docs/night-shift/ux-sim/.
- **NEXT wave integration (local main):** NEXT-A1/A2/B/SWEEP + C1(new card) + FR-CORE + 7 FR translations merged (fr key-merge leaf-conflict=0). Full test 1619 passed + 1 FR transition test updated by the manager (fr is now a full catalog: \"Oui\") -> i18n_core 64 passed. Parity: EN=DE=2944 exact; FR 2900 (44 keys added by NEXT missing -> FR-SYNC card t_90b2d987 running). DASH-SCOPE plan: DASHBOARD-I18N-PLAN.md (35KB; inventory: 38/46 files TR, no i18next; recommendation in sections 4-5).
- **FR-SYNC integration:** The missing 44 keys were translated; EN=DE=FR=2944 exact, 0 placeholder mismatches. Full test 1620 passed/0 failed. Full parity in four languages (TR 2933, plural single-form difference).
