# I18N-5 — Migration Plan: Inventory, Division of Work, Parallelism, Test Matrix, Duration, and FINAL-5 Ordering

**Card:** I18N-5 · **Type:** Research (doc-only, no product code changes) · **Date:** 2026-12-12
**Measurement base:** This card's worktree HEAD (bot Python scope: `Commands/`, `core/`, `Events/`, `main.py`)
**Design charter (fixed across all cards):** Command names (prefix + slash) stay in English; descriptions and bot replies are in the user's language. Language chain: user preference (`/language`) > server default (admin) > English. On slash, `interaction.locale` can be captured automatically and saved as the user preference.

---

## 1. Inventory — what will be translated, and how much?

### 1.1 Measurement method (reproducible)

AST-based scan (run in this card with a scratch probe; no product file was modified):

| Metric | Definition | What it means |
|---|---|---|
| `loc` | File line count | Scope size |
| `strings` | Total string literal count (AST `Constant`) | Upper bound (incl. SQL, logs, docs) |
| `uf` (user-surface proxy) | String literal occurrences in `title=/description=/content=/label=/placeholder=/help=/text=/name=/value=` parameters and in `.send(`, `respond(`, `Embed(`, `add_field(`, `set_footer(`, `Button(`, `Select(`, `TextInput(`, `Modal(` calls | **Lower bound**: texts assigned to a variable and passed to a helper (esp. economy/moderation) do not appear here |
| `trD` | **Distinct** strings containing Turkish characters (ğüşöçıİ) | Existing Turkish text load |
| `sentD` | **Distinct** strings containing a space + ≥3 letters + ≥8 characters | Broad upper estimate (inflates by ~15–25% incl. log/SQL/docstring noise) |
| `emb/btn/vw/md/sel` | Embed/Button/View/Modal/Select counts (grep) | Surface types |
| `hlp` | `help=/description=` occurrences | Slash/prefix description surface |

**Total:** 37 files, **19,492 lines**, 8,410 string literals, **uf = 2,192**, trD (file-total) = 2,185, sentD (file-total) = 3,235, 172 embed calls, 395 help/description occurrences (additionally counted as 275 literal `description="…"`/`help="…"` forms by grep).

**Key number for planning:** Between the uf lower bound (2,192 occurrences, incl. repeated short labels) and the sentD upper bound (3,135 repo-wide distinct; ~2,500–2,800 after log/SQL/docstring are filtered out), assume **~2,200–2,800 translatable keys**. The total of distinct sentences is ~20,700 words / ~152k characters (incl. noise); the real UI text estimate is **15–18k words**. Capacity should be planned on **~2,500 keys**; once the catalog format in I18N-1 is finalized (key naming, f-string parameters), this number will settle within ±20%.

### 1.2 Per-file inventory (in uf order)

| File | LOC | strings | uf | trD | sentD | emb | vw/md/sel | Note |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `Commands/administration/setup.py` | 1,525 | 721 | **392** | 246 | 323 | 45 | 32/10/16 | Setup wizards; the densest View/Modal/Select file. **Discord-visible channel category names** such as `create_category("Kumiho Loglar", …)` are here too — a decision is needed on translate vs. keep fixed (see §6). |
| `Commands/fun.py` | 1,976 | 1,137 | **310** | 235 | 480 | 21 | 0 | Game replies; some are already English (`Cooldown active!…`). `Data/answers.json` does not exist in this worktree (runtime data) — list contents are outside translation scope / a separate candidate. |
| `Commands/leveling.py` | 1,711 | 644 | **211** | 184 | 261 | 14 | 10/6/0 | Rank card texts + panel. |
| `Commands/forms.py` | 952 | 357 | **148** | 103 | 154 | 5 | 14/4/4 | Form flows; **user-defined** form titles/questions (`custom_forms` DB) are not translated, only the bot skeleton is. |
| `Commands/administration/moderation.py` | 1,781 | 753 | 139* | 229 | 275 | 0 | 6/10/0 | *uf undercounts: texts go through a variable/helper. By trD/sentD the real load is greater than ~139. |
| `Commands/utils.py` | 554 | 323 | 137 | 43 | 106 | 9 | 0 | Utility commands; cog-level error catching (`MissingPermissions`…) is also here. |
| `Commands/private_voice.py` | 798 | 306 | 123 | 113 | 156 | 3 | 10/4/4 | Private room panels/modals. |
| `Commands/economy.py` | 2,702 | 1,514 | 115* | 304 | 420 | 0 | 0 | *uf is clearly undercounting (largest file, most strings). Number formatting such as `f"{wallet:,} coin"` needs localization. Real load is ~2× uf. |
| `main.py` | 926 | 233 | 77 | 59 | 103 | 14 | 2 | **Help system** (`MyHelp`/`HelpPagesView`, mostly English) + global `on_command_error` + sync overflow logic. |
| `Commands/administration/db_settings.py` | 322 | 215 | 68 | 62 | 71 | 2 | 0 | Short status texts such as the "`🟢 Açık`/`🔴 Kapalı`" switches (occurrence-inflating). |
| `Commands/administration/permissions.py` | 239 | 114 | 64 | 37 | 58 | 12 | 0 | `Choice(name="Okuma (Read)")` — Choice labels should be localized, `value` stays fixed. |
| `Commands/administration/settings.py` | 216 | 141 | 53 | 38 | 48 | 2 | 0 | |
| `Commands/tickets.py` | 815 | 249 | 44* | 62 | 109 | 0 | 6/2/0 | *Embeds are largely in the helper/`setup.py` side; ticket panel texts are split across tickets+setup. |
| `Commands/automod.py` | 437 | 198 | 42 | 47 | 67 | 4 | 0 | `Choice(name="Aç"/"Kapat")`. |
| `Events/server.py` | 252 | 118 | 42 | 23 | 43 | 10 | 0 | Welcome/log embeds. |
| `Commands/giveaways.py` | 528 | 202 | 37 | 67 | 81 | 0 | 0 | |
| `Events/voice.py` | 198 | 108 | 28 | 22 | 23 | 1 | 0 | |
| `Commands/owner.py` | 413 | 172 | 27 | 55 | 84 | 0 | 0 | Owner commands (low priority; still should be cataloged). |
| `Events/members.py` | 298 | 76 | 22 | 17 | 24 | 4 | 0 | Join/leave (welcoming/parting). |
| `Commands/suggestions.py` | 415 | 143 | 21* | 60 | 74 | 0 | 0 | *Largely via helper. |
| `Commands/nsfw.py` | 159 | 58 | 19 | 10 | 33 | 2 | 0 | |
| `Events/messages.py` | 189 | 61 | 17 | 16 | 21 | 3 | 0 | Log messages. |
| `Commands/forums.py` | 257 | 90 | 15* | 42 | 51 | 0 | 0 | |
| `Events/applications.py` | 90 | 39 | 12 | 7 | 9 | 2 | 0 | |
| `Events/invites.py` | 121 | 44 | 11 | 9 | 12 | 1 | 0 | |
| `Commands/role_sync.py` | 105 | 32 | 6 | 10 | 14 | 2 | 0 | |
| `Events/moderation_events.py` | 92 | 31 | 5 | 9 | 9 | 1 | 0 | |
| `Events/offline_forms.py` | 102 | 20 | 1 | 7 | 11 | 0 | 2/0/0 | |
| `core/checks.py` | 140 | 31 | 1* | 12 | 14 | 0 | 0 | *Error texts via `raise`; uf does not catch them but they are critical as an error surface (see Phase 1). |
| `core/utils.py` | 105 | 24 | 1 | 6 | 6 | 0 | 0 | |
| `core/embeds.py` | 82 | 13 | 4 | 1 | 2 | 3 | 0 | `success/error/warning/info` single entry point — **the single highest-leverage file** (footer `"Kumiho • /{command}"`). |
| `core/embed.py` | 200 | 26 | 0* | 12 | 12 | 12 | 0 | Builder class; carries no text, the language parameter hooks in here in Phase 0. |
| `core/database.py` | 646 | 202 | 0 | 32 | 73 | 0 | 0 | SQL/log — translation scope **excludes** it (the main source of sentD noise). |
| `core/logger.py` | 79 | 11 | 0 | 3 | 4 | 0 | 0 | Log — out of scope. |
| `core/responses.py` | 59 | 3 | 0 | 3 | 3 | 0 | 2 | `respond/defer` contract — Phase 0 closes through here. |
| `core/__init__.py`, `Commands/administration/__init__.py` | 8 | 1 | 0 | 0 | 0 | 0 | 0 | Empty. |

Module totals (uf): administration 716 · fun 310 · leveling 211 · forms 148 · utils 137 · private_voice 123 · economy 115* · main.py 77 · tickets 44* · automod 42 · Events/server 42 · giveaways 37 · voice 28 · owner 27 · members 22 · suggestions 21* · nsfw 19 · messages 17 · forums 15* · applications 12 · invites 11 · role_sync 6 · moderation_events 5 · core (total) ~5*.

### 1.3 Command and description surface

- Decorator counts (grep): `@commands.command` 43 · `@commands.group` 4 · `@commands.hybrid_command` 69 · `@commands.hybrid_group` 9 · `app_commands.Group` 4 (groups additionally carry subcommands).
- Top-level slash total **122**; since the Discord global limit is 100, 22 commands overflow into guild scope (`tests/test_slash_global_limit.py` locks this as a regression: `global_top + overflow = 122`). This is the justification for the FINAL-5 grouping work (§5).
- `description=/help=` occurrences: 395 in the AST scan, 275 by literal grep. Slash descriptions are **limited to 100 characters** on Discord — translation-length risk exists here too (§4).
- `Choice(` + autocomplete occurrences: 48 lines. Choice **labels** are translated, `value`s stay fixed (e.g. `value="enable"`).
- Cog category names (`category = "Eğlence ve Araçlar"` etc.) appear in the help panel → they must be catalog keys; `main.py:687` additionally uses the default `"Diğer"`.

### 1.4 Out of scope (deliberately)

| Surface | Rationale |
|---|---|
| `web/` dashboard (~106 files, ~20.4k lines of JS/JSX) | A separate product surface; needs its own i18n (frontend). This migration plan covers the **bot**; the dashboard intersects only via the decision that the `language` setting can also be chosen from the web (I18N-4). |
| Log/SQL/docstring texts | Users never see them; most of `core/database.py`'s sentD comes from here. |
| User-defined content (form titles/questions, ticket texts, names given at server setup) | The bot does not translate them; only skeleton texts are translated. |
| Channel/category **names** the bot creates on a server (`"Kumiho Loglar"`, `"🎫 Ticket Sistemi"`, `"TICKETLAR"`…) | A decision is needed: translating them would break matching against existing channels on existing servers (`guild.get_channel(name=…)` lookups). Recommendation: **keep them fixed**, translate only the `reason=` fields. To be finalized in I18N-1. |
| Data lists such as `Data/answers.json` | Runtime data; translating them is separate data work, non-blocking. |
| Command names and `value`/alias/internal keys | Fixed by the design charter. |

### 1.5 Risky grammar points (f-string fragments)

The codebase uses f-strings heavily (195 interpolations in `Commands/economy.py` alone). In languages where word order changes (e.g. German verb-final), fragmented f-strings break. The catalog design must use **full-sentence keys + `{placeholder}`** (e.g. `eco.insufficient: "…{balance}…"`); fragmented concatenation (`"Merhaba " + name`) must be pulled into a single key during the migration. Number formatting (`{wallet:,}`) needs localization (thousands separator) — a single helper (`fmt_num`) is recommended in Phase 0. Number/date/duration formats should hook into the same helper.

---

## 2. Division of work — how many cards, in what order?

Unit of measure: **1 card ≈ 1 subagent, 1 worktree/branch, a single-file/module-weighted diff** (existing night-shift practice). Two cards editing the same file is forbidden; parallelism is possible only in file-disjoint work.

### Phase 0 — Core (first, serial gate) · 1 card

**I18N-C1 · Core infrastructure** (dependencies: I18N-1 architecture + I18N-4 admin/server language decisions)

- Catalog loader + `t(key, **params)` resolver; language chain (user > server > `en`) and, for a missing key, `en` fallback + log.
- Saving `interaction.locale` as the user preference (automatic on the slash path; the server link of the chain on prefix).
- Persistence: user language + server default language (table/column per the I18N-4 design; following the `TABLE_PRIMARY_KEYS` pattern in `core/database.py` — **DB schema changes are a separate, human-approved step**, this card does not make schema changes on its own).
- `/language` command (English name, admin sets the server default + users pick their own language; with the I18N-3 UX decisions).
- `core/responses.py` + `core/embeds.py` + `core/embed.py` integration: embed builders become feedable from keys; `fmt_num`/date helper.
- Pseudo-locale test infrastructure (§4) and a catalog integrity test (missing key/placeholder mismatch must break CI).

Cog cards do not start until this phase is done; but Phase 0 can run in parallel with the FINAL-5 grouping cards as long as it is **file-disjoint** from them (§5).

### Phase 1 — Surfaces (help / tour / error) · 2 cards (parallel, after Phase 0)

| Card | Files | Scope |
|---|---|---|
| **I18N-H1 · Help + error surfaces** | `main.py` (`MyHelp`, `HelpPagesView`, `on_command_error`, slash error handler), `core/checks.py` (`CommandDisabled`, `CommandNotAllowed` texts) | Help panel (already mostly English — if the catalog source language is `en`, this becomes the source text), category names, all global error branches (CommandNotFound suggestion, BadArgument, MissingPermissions, cooldown, CheckFailure…). The ban on leaking raw errors to users is preserved. |
| **I18N-H2 · Tour / onboarding** | `/tur` (HelpTourView) + the tour/setup parts* of `Commands/administration/setup.py` | Tour steps, setup wizard skeleton texts. *Because setup.py is a single file, H2 would collide with the cog card; so setup is handled as a **single card** in Phase 2 and H2 covers only the tour texts (if they are in a separate file). If the tour lives inside setup.py, H2 is cancelled and the tour is embedded in Phase 2. |

Note: `cog_error` handlers scattered across cogs (e.g. the cooldown/permission branches in `fun.py`, `nsfw.py`, `economy.py`, `utils.py`) go to their own cog card (Phase 2); H1 takes only the global handler + checks, so there is no collision.

### Phase 2 — Cogs (cards per file) · ~10 cards, in waves of 3 in parallel

Order follows inventory size + user visibility: first the public daily surfaces, then administration.

**Wave A (large + visible):**
1. `Commands/administration/setup.py` (uf 392 — the largest on its own; if needed, two sub-cards: setup-log/ticket + setup-other, but the same file → **sequential**, no parallelism)
2. `Commands/fun.py` (uf 310 + sentD 480)
3. `Commands/leveling.py` (uf 211)

**Wave B:**
4. `Commands/economy.py` (the largest file; because texts reach helpers via variables, the key count will come out above uf — the card estimate must be grown)
5. `Commands/administration/moderation.py` (uf 139* but trD 229; including its modals)
6. `Commands/forms.py` (uf 148; View/Modal-heavy)

**Wave C:**
7. `Commands/private_voice.py` (123) + `Commands/utils.py` (137) — two separate cards, can run in parallel
8. `Commands/tickets.py` + `Commands/forums.py` + `Commands/suggestions.py` (tickets as a single card thanks to the shared banner/helper; forums+suggestions as separate cards)
9. `Commands/giveaways.py` + `Commands/automod.py` + `Commands/administration/db_settings.py` + `settings.py` + `permissions.py` (the rest of administration; permissions Choice labels are critical)
10. `Commands/owner.py` + `Commands/nsfw.py` + `Commands/role_sync.py` (the small ones can be gathered into a single card; since the files are separate, one subagent works through them sequentially)

**Wave D — Events (2 cards, parallel):**
11. `Events/server.py` + `members.py` + `messages.py` (welcoming/log)
12. `Events/voice.py` + `invites.py` + `applications.py` + `moderation_events.py` + `offline_forms.py`

### Phase 3 — Translations (cards per language) · number of languages × 1–2 cards

- The source catalog is produced in Phases 0–2 (source-language decision in I18N-1: recommendation **`en` as the source key text**, existing Turkish texts enter as the `tr` translation — the codebase is already mixed TR/EN, and if the source language is `en`, the `main.py` help texts are not rewritten).
- Since catalog files per target language are **file-disjoint**, languages can be translated in parallel. Word load is ~15–18k words per language; one language per card (or two cards for a long language, split by cog groups).
- A **review** requirement applies to translation cards: automated production + a second checking pass (placeholder integrity, terminology consistency — moderation/economy terms in particular are bound to a glossary).

### Phase 4 — Closing · 1–2 cards

- **I18N-F1 · Full regression + smoke matrix** (§4): at least one command from every cog in every language, help, error path; embed limit audit; proof that the command-name inventory is unchanged.
- **I18N-F2 (FINAL) · Merge order + live verification** in the main session (push/deploy only with the FINAL card; the existing rule applies unchanged).

**Total card count:** Phase 0: 1 · Phase 1: 1–2 · Phase 2: ~11–12 · Phase 3: 1–2 per language (e.g. 2 target languages = 2–4) · Phase 4: 2 → **total ~16–20 cards**. Parallel subagents **at most 3–4** (host load + review capacity); waves of 3 cards.

---

## 3. Parallelism rules

1. **Phase 0 is the gate:** Cog cards do not start before Phase 0 is merged (at least before the catalog API + `respond/embed` contract is fixed). Otherwise 10 cards would be written against the same API change.
2. **File-disjoint rule:** Two cards are never opened in parallel on the same file (even sub-cards are sequential in large files such as setup.py, economy.py, moderation.py).
3. **Cross-branch collision surface:** The `core/embeds.py`/`core/responses.py` contract is locked in Phase 0; afterwards cog cards touch only their own files.
4. **Translation cards** work on catalog files, so they do not collide with code cards; but translation cannot start before the relevant cog's extraction is done → Phase 3 follows Phase 2 **wave by wave** (translation of Wave A cogs can start while Wave B extraction is running).
5. Each card: brief in its own language (TR), WALKTHROUGH record, commit+block on 429 (guardian reopens) — the existing night-shift protocol unchanged.

---

## 4. Test matrix

Existing base: 32 files under `tests/`, 274 test functions (verified as 274 passed on 2026-12-12). The migration must not lower this number; the i18n tests below are added on top. Each cog card writes its own surface's tests inside the card; Phase 4 runs them all in a single matrix.

| # | Test | Where | Critical detail |
|---|---|---|---|
| T1 | Language-chain unit tests: user > server > `en`; missing key → `en` + log | Phase 0 | A separate scenario for every link of the chain; `interaction.locale` recording (save if present, do-not-overwrite policy if absent — I18N-3). |
| T2 | Catalog integrity: every key exists in every language, placeholder set identical to the source, unused-key warning | Phase 0 + every translation card | A placeholder mismatch = test fail (silent `{count}` loss is the most common error). |
| T3 | Command-name freeze: 122 top-level slash + prefix names/aliases hash/list comparison, **must not change per file** | Phase 0 (baseline snapshot) + FINAL | Design-charter regression: catches a translation card accidentally translating a command name. |
| T4 | Embed limit audit: title ≤256, description ≤4096, field name ≤256, field value ≤1024, footer ≤2048, total ≤6000 | Every cog card (its own embeds) + Phase 4 bulk | **Long-language risk:** TR→DE is typically +%30–40 in length. Especially the leveling rank card, economy balance rows, setup wizard fields. |
| T5 | UI limit audit: slash description ≤100, Select option label/description ≤100, Button label ≤80, Modal title ≤45, TextInput label ≤45 | Phase 1 + relevant cog cards | A Discord API rejection must be caught in tests, not silently. A trimming strategy (meaningful trimming, …) for long languages must be decided. |
| T6 | Pseudo-locale test: catalog texts rendered in a fake language stretched by +%40; fail if embed/UI limits T4/T5 cannot pass | Phase 0 infrastructure, Phase 4 run | Overflow risk becomes visible before any real translation; cost stays fixed even as the number of target languages grows. |
| T7 | Smoke in every language: ≥1 happy-path command from every cog + help panel + 1 error path (permission/cooldown/bad-arg) | Phase 4 | Runs even when a new language is added (matrix = cog × language). |
| T8 | Error-path localization: `on_command_error` branches + cog `cog_error` + checks texts in every language; raw exception text must **not leak** to the user | Phase 1 + cog cards | The `tests/test_webapi_error_leak.py` pattern is carried to the Discord side. |
| T9 | Number/date/duration format: `{x:,}` thousands separator, duration (`5dk`/`5m`) per language | Phase 0 helper + economy/leveling cards | Helper at a single point; cogs do not format without the helper. |
| T10 | Multi-word-order cases: examples where f-string fragments in verb-final languages are pulled into single-sentence keys (economy insufficient balance, moderation confirmation texts) | Relevant cog cards | Closes the risk in §1.5. |
| T11 | Existing regression: `pytest tests/` (274 tests) + dashboard build (if unchanged) | Every card (the part relevant to its own diff) + Phase 4 full | Especially `test_slash_global_limit.py` (122 total locked), `test_command_docstrings.py` (docstring contract on description changes). |
| T12 | Backward compatibility: a user/server without a language setting works exactly as before with `en` (and the `tr` default decision for existing TR servers — I18N-4); if the DB has no language column, fallback must not crash | Phase 0 | The schema transition must not break production (the existing `web_sessions` fallback pattern). |

---

## 5. Ordering with FINAL-5 grouping — **grouping first**

**Decision: FINAL-5 (slash grouping) is applied first, the i18n migration after it.** Reasons:

1. **Same surface touched twice:** Grouping changes command registrations (decorators, group/subcommand structure, `description=`/`help=` texts, Choice lists). If i18n is done first, catalog keys are extracted once and moved a second time after grouping — two large diffs, two rounds of collision/review in the same files.
2. **Slot pressure is real today:** 122 top-level slash commands against a 100 global limit; 22 commands overflow into guild scope (`test_slash_global_limit.py`). Grouping solves this; new commands such as `/language` that i18n brings also fit comfortably only after grouping. Moreover, the ≤25-per-group subcommand limit is a new design constraint — the i18n test matrix (T3 command-freeze snapshot) must be taken **after grouping**, or the snapshot is updated twice.
3. **Description texts are rewritten in grouping:** Since `description=` fields change together with the group structure, their localization keys are meaningful only once the structure is fixed.
4. **Exception — Phase 0 can run in parallel:** To the extent it is file-disjoint, the core infrastructure (catalog resolver, language chain, persistence, `/language`, pseudo-locale) can proceed **concurrently** with the grouping cards. Condition: the `core/responses.py`/`embeds.py` contract and resolution logic that does not touch command registrations. Phase 1 and everything after it starts once grouping is merged.

The cost of the alternative (i18n first): extraction + regroup collisions in every cog file, catalog key names changing twice, the T3 snapshot being taken twice. Its single advantage (language reaches users earlier) is disproportionate to this cost.

**Recommended sequence:** GROUP implementation cards (FINAL-5) → parallel Phase 0 core → Phase 1 surfaces → Phase 2 cog waves → Phase 3 translations (overlapping the waves) → Phase 4 FINAL.

---

## 6. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| F-string fragmentation (word order) | Broken meaning in translation, esp. economy/moderation confirmation texts | Full-sentence key + placeholder discipline (§1.5, T10); fragmented concatenations are pulled into a single key during extraction. |
| Embed/UI overflow in long languages (DE etc. +%30–40) | Discord API rejection; broken/lost replies | T4/T5 limit tests + T6 pseudo-locale; the description-trimming strategy must be decided. |
| Texts routed through helpers are invisible to the uf proxy (economy/moderation/tickets) | Key count and card duration are underestimated | Card estimates are inflated by trD/sentD (§2 notes); after Phase 0, the real key count is measured once more before Phase 4. |
| Translating channel/category names created in the DB | Channels on existing servers cannot be found, double setup | Names stay fixed (§1.4); only `reason=` is translated. The decision is locked in I18N-1. |
| Mixed source language (the codebase is mixed TR+EN) | If the catalog source language is undecided, key texts are written twice | Recommendation: source `en`; TR enters as the `tr` translation. If I18N-1 does not finalize this, Phase 0 does not start. |
| Schema change (user/server language persistence) | Risk of breaking the live DB | Human-approved schema step with fallback (T12); follow the pattern from the `web_sessions` card. This research card does not touch the schema. |
| Dashboard forgotten | Discord language ≠ web panel language inconsistency | Declared out of scope (§1.4); web i18n is a separate plan. At minimum, how the `/language` decision reflects on the web must be clarified in I18N-4. |
| Parallel card collision (same file) | Merge conflict, lost work | File-disjoint rule + wave discipline (§3). |
| Terminology inconsistency (same concept, different translations) | Loss of user trust (esp. moderation/economy) | A terminology glossary in Phase 3; a single translation pass + review requirement. |
| 429 / night-shift interruptions | Cards left half-done | Existing protocol: commit + block + guardian (the main session reopens if paused). Each card is sliced so it can close independently. |

---

## 7. Estimated duration

Assumption: 1 card ≈ 1–3 hours of subagent work + review/merge loop; ~2–3 waves per day at 3 parallel cards. Translation durations depend on the number of languages (2 target languages assumed below; if the source is TR, read the targets as `en` + 1 additional language).

| Phase | Cards | Subagent-hours (estimate) | Explanation |
|---|---:|---|---|
| FINAL-5 grouping (first) | (existing GROUP plans) | — | Outside this card's scope; ordering decision in §5. |
| Phase 0 core | 1 | 3–5 h | Depends on design decisions (I18N-1/3/4); excluding the schema step. |
| Phase 1 surfaces | 1–2 | 3–5 h | Help panel + error branches; if the tour is inside setup.py, embedded in the setup card. |
| Phase 2 cogs | ~11–12 | 15–25 h | Large files (setup, fun, economy, moderation) take 2–4 h each on their own; the small ones are fast in total. |
| Phase 3 translations | 1–2 per language | 4–8 h per language (production+review) | ~15–18k words/language. Automated production is cheap, human-style review is the dominant cost. |
| Phase 4 closing | 2 | 4–6 h | Matrix run + correction rounds + FINAL merge support (merge in the main session). |
| **Total (i18n part)** | **~16–20 cards** | **~30–50 subagent-hours + translation review** | **Calendar: ~3–5 night waves** (assuming 3 parallel, 2–3 waves per night). |

Uncertainties: key count ±20%, the real load of helper-routed texts (settles in Phase 2), number of target languages, and the terminology glossary decision. Duration must be priced **after grouping**; if grouping is postponed, the Phase 2+ work above is done twice.

---

## 8. Conclusion — card list summary

| Order | Card(s) | Gate |
|---|---|---|
| 0 | FINAL-5 grouping implementation cards (settled GRUP plans) | Existing GRUP chain |
| 0‖ | I18N-C1 core (can run in parallel with grouping, subject to file-disjointness) | I18N-1 + I18N-4 decisions |
| 1 | I18N-H1 help+error, I18N-H2 tour (if outside setup.py) | C1 merge |
| 2 | Cog waves A–D (~11–12 cards, 3 in parallel, file-disjoint) | C1 + FINAL-5 |
| 3 | Translation cards per language (can start overlapping Phase 2 waves) | Relevant cog extraction |
| 4 | I18N-F1 matrix/regression, I18N-F2 FINAL (main session) | All |

**This card's output is only this document.** No product code changed, no push/deploy was made; every step was written to `docs/night-shift/WALKTHROUGH.md`.
