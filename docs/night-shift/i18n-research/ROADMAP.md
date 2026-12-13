# Final Roadmap — English Codebase + Multilingual Bot (i18n)

Date: 2026-12-12 · Sources: I18N-1..5 research documents (this folder) + slash grouping plan (../slash-grouping/INDEX.md)
Status: PLAN — no code changes. Decisions are submitted for user approval.

## 0. Decisions (user instructions)

1. **The codebase will move entirely to English** (comments, docstrings, log messages): agents/models reason more strongly in English code. User-visible texts are NOT in this scope — they move into i18n dictionaries (TR + EN + languages to be added).
2. **Command names stay English** (prefix + slash). Descriptions and replies are in the user's language.
3. Language resolution chain: **user preference > guild default > English**.
4. Ordering: **FINAL-5 grouping first**, then i18n core + cog migration (I18N-5 §5 decision: without grouping, the work is done twice).

## 1. Architecture (I18N-1 synthesis)

- `core/i18n.py`: single entry point. `t(key, locale, **params)` + TTL cache; a missing key falls back to TR, and if that is absent too, to the key itself (the bot never crashes).
- `locales/tr.json`, `locales/en.json`: all user texts behind keys. Keys are English and field-based (`modpanel.purge.confirm`).
- DB (schema approval required): user preference `user_lang_pref(user_id PK, lang, source, locale_prompt_seen_at, updated_at)`; guild default `guild_settings(guild_id PK, language)` (or via the `_ensure_*` pattern if the table does not exist). An idempotent DDL script is run by a human/DBA; while the table is absent the bot keeps running.
- Locale resolution: on slash, `interaction.locale` → if supported, propose saving it as a candidate on first contact; on prefix, the saved preference; otherwise the guild default; otherwise EN.
- Slash descriptions: TR+EN via `description_localizations` (shown in the Discord client's language). Names are not localized (I18N-2: prefix/slash consistency).

## 2. User experience — language selection (I18N-3 synthesis)

Principle: **the command name is the same in every language, the bot speaks the user's language.**

1. **On first slash contact:** a one-click ephemeral suggestion after the reply for a user with no preference ("Discord dilin Türkçe — bot da Türkçe konuşsun mu?"). Accept = save; decline = never ask again.
2. **In the tour (`f.tur`):** a bilingual selection gate for users with no preference; not shown to users who have one.
3. **Canonical path `/language`:** button-based, ephemeral, visible only to its owner; options for "your own language", "reset", and, if authorized, "guild default". No cooldown.
4. **Change safety:** bilingual confirmation + Undo button; language names appear in their own language (endonym) in every language.
5. **Teaching:** help/tour shows every command as a Turkish description + English name pair; the prefix typo suggestion speaks in the user's language.

## 3. Admin — guild default language (I18N-4 synthesis)

- A "Guild Language" category in the `/setup` panel (only admins change it; the panel is already ownership-protected).
- Guest user: their own record if it exists, otherwise the guild language.
- Language changes are written to the audit log; a factory reset does not reset the language (separate button).
- Language setting from the web panel is optional after Phase 3.

## 4. Moving prefix commands to English (I18N-2 synthesis)

- Inventory: 299 command definitions scanned. Slash names are mostly English; Turkish prefix names will move to their English equivalents.
- Old Turkish prefix names: transition announcement + alias for a period (the duration is the user's decision).
- Descriptions are in the user's language in prefix too; the command name is the same English for everyone.

## 5. Phases and cards

| Phase | Work | Card estimate | Gate |
|---|---|---|---|
| 0 | FINAL-5 slash grouping implementation (122→55 slots; incl. /ban, /timeout, /help, /tur) | existing GRUP chain | — |
| 1 | i18n core: `core/i18n.py`, `locales/tr.json`+`en.json` skeleton, DB methods+`_ensure` tables, TTL cache, unit tests | 1 card, ~3-5 h | Schema approval (human runs DDL) |
| 2 | Surfaces: `/language` + guild default + auto-save hook; error core + embed helper migration; `/help` + tour migration | 2-3 cards, ~5-8 h | Phase 1 |
| 3 | Cog migration: **comments to English + user texts to keys** (in the same card, per file) | ~11-12 cards, 3 in parallel, ~15-25 h | Phase 1 + FINAL-5 |
| 4 | Translations: full EN dictionary; additional languages 1-2 cards per language (~15-18k words/language); prefix names EN transition + alias announcement | 4-8 h per language | As the relevant extraction finishes |
| 5 | Closing: language-matrix smoke tests (TR/EN + embed overflow check), FINAL merge, push, deploy, announcement update | 2 cards, ~4-6 h | All |

Total i18n portion: ~16-20 cards, ~30-50 subagent-hours + translation review; calendar ~3-5 night waves.

The code-English standard takes effect with Phase 1: comments in new code are English; Phase 3 cards both Anglicize the file and move it to keys (no double work).

## 6. Parallelism and safety

- File-disjoint rule: each cog card touches only its own file; cog cards do not start before the core (Phase 1) is done.
- Every card: impact analysis + test (translation integrity: does every key exist in every language) + walkthrough.
- Safety: the language value is chosen from a fixed list, parameters go to SQL; the `locale_prompt_seen_at` flag prevents spam.
- Embed overflow risk: field limits in long languages (DE/FR) — tested in the Phase 5 matrix with deliberately long translations.

## 7. Awaiting user decisions

1. Schema approval: `user_lang_pref` + `guild_settings` tables (you will run the DDL script) — same pattern as web_sessions.
2. Default language: English or Turkish at the end of the chain? (Recommendation: EN)
3. Alias duration for old Turkish prefix names (indefinite / for one release / remove immediately).
4. Target languages: start with EN, then which? (DE/FR/ES recommended)
5. Shall I open the FINAL-5 grouping implementation cards now? (Phase 0 gate)

## 8. Source documents

- 01-mimari.md — core, schema, injection points, fallback/test strategy
- 02-prefix-ingilizce.md — 299-definition inventory, phases, benefit/harm tradeoff
- 03-ux-dil-secimi.md — language selection flows, sample teaching table, risks
- 04-admin-sunucu-dili.md — guild default schema, audit, reset interaction, performance
- 05-goc-plani.md — text inventory, card list, duration estimate, FINAL-5 ordering
- ../slash-grouping/INDEX.md — 122→55 grouping plan
