# EVALUATION-EMU — Source-code verification of live emulator persona findings

Scope: `emu-runs/persona-p{1,2,3,4,5}-report.md` (+ P3 transcript, P4 report-emu)
Every finding recorded in the sessions was compared line by line with the product
code and the emulator engine. **No code was changed; this report is from the outputs alone.** The analysis
was done on the tree after `git merge main` (the STATE.md conflict was resolved preserving both sides).

Classes: **A** = genuine product defect · **B** = emulator fixture/engine gap
(the product is correct, the environment is missing something) · **C** = persona misconception (the surface was identical to the product).
Severity: **1** blocks · **2** chafes/misleads · **3** cosmetic.

## Summary counts

| Class | sev-1 | sev-2 | sev-3 | Note |
|---|---|---|---|---|
| A (product) | 1 | 3 | 7 | EMU-07 alone is sev-1; EMU-01+02 are the same root card |
| B (emulator) | 0 | 5 | 4 | The persona×permission mapping root (EMU-05/06) is the source of most "yetki duvarı" reports |
| C (persona) | 0 | 0 | 3 | The surface was correct; the expectation does not exist in the product or was sought on the wrong surface |

The heaviest finding is not from the emulator but from the product: **13 economy
points, including purchase/`pay`, hit a `rowcount` crash against the real
`Database.execute` contract (EMU-07, A/sev-1)** — the silent `AttributeError` in the emulator was literally real, and
in `pay` the money is deducted from the sender's balance and lost without ever being written to the recipient.

---

## 1) Findings table

| ID | Persona + scenario | Class | Severity | Evidence (file:line) | Minimal fix |
|---|---|---|---|---|---|
| EMU-01 | P1/S1 DM `f.help` → 12× "Sunucu Gerekli" + help | A | 2 | `main.py:465` MyHelp (no `verify_checks` override) → `send_bot_help main.py:535-541` `filter_commands` → discord.py `can_run` per command → `Commands/economy.py:626-638` cog_check **sends a reply and** returns False (12 economy commands × 1 embed). The ban branch `:644-655` uses the same pattern. | FIX-EMU-A2: cog_check side-effect-free; throw keyed `CommandNotAllowed` (see §2.1). |
| EMU-02 | P4/S2 DM `f.daily` → "Server Required" + "Action could not be performed" double error | A | 2 | `economy.py:626-638` (send+False) → `main.py:1460-1474` second embed `core/command_errors.py:341-346` check_failure (generic check-your-permissions text). `daily` has no `guild_only` (`economy.py:1041-1042` only `kumiho_check`); the restriction is at cog level. | FIX-EMU-A2 (same root). Task note: the "guild içinde" wording in the task text does not match the report; the report measured the double error in DM, in guild cog_check passes. |
| EMU-03 | P3/P5 `f.help <bilinmeyen>` → `No command called "X" found.` (EN in a TR session) | A | 2 | `main.py:465-511` MyHelp does not override `command_not_found`/`subcommand_not_found`; discord.py `help.py:593` fixed EN string. Yet the `errors.*` keys are complete in 4 languages (64 keys each, 0 missing — verified). The break is not in the locale files but in the library default. | FIX-EMU-A3: override the two methods in MyHelp, new `help.command_not_found` key ×4 languages. |
| EMU-04 | P2/Y3+G7, P5/G5-G8, P4: panel buttons bare "yetkiniz yok", no reason/whom | A | 2 | `setup.py:139-149` `_GuardedSetupView` prints only `setup.common.access_denied` (TR: "Bu paneli kullanma yetkiniz yok."). Same bareness: `private_voice.py:129,147`, `forms.py:344-345`, `giveaways.py:679-683,828`. Counterexample is the product's own central path: `command_errors.py:287-302` names the permission + says to "yöneticiden iste". | FIX-EMU-A4: add the required permission/role + who to ask to the refusal text (×4 languages), shared helper in all panel guards. |
| EMU-05 | P2 "sunucu sahibi" + P4 "English Admin" + P5 event manager unauthorized in the panel | B | 2 | `emu/engine.py:40-45` no p1–p5 key in `_PERSONA_MEMBERS` → unknown persona gets the `uye` template (`engine.py:191-196`): only send/view perms (`fixtures.py:153-155`), not `owner_id=KURUCU_ID` (`fixtures.py:186`). Product is correct: ownership `setup.py:64-68` + `core/checks.py:131-133,181-182`. **On real Discord the owner never sees this** (the owner always has administrator + id match). | HARNESS-V6-1: p2→kurucu, p3→moderator, p4→kurucu/admin, p5→custom-permission template. |
| EMU-06 | P3 purge/warn/modpanel, P4 setup: always synthetic permission refusal | B | 2 | `emu/engine.py:47-59,683,698-708`: every persona with a member id gets a fabricated `MissingPermissions` embed on `_PRIVILEGED` commands without the callback/check running. Product gates differ: purge `moderation.py:811-812` (kumiho owner + bot manage_messages). The named permission (`Mesajları Yönet`) is the emulator's label (`engine.py:55`), not the product's. | HARNESS-V6-1: remove the synthetic path, run the real checks with persona permissions. |
| EMU-07 | P5/G3 purchase confirmation silently crashes, inventory empty; P5/G4 pay without confirmation | **A** | **1** | `core/database.py:586-592` `execute()` **returns None** (no return); `Commands/economy.py` reads `res.rowcount` at 13 points: `:594 execute_buy, :619 execute_sell, :944 deposit, :1013 withdraw, :1718 slots, :1838 gamble, :1913 roulette, :1994 blackjack, :2303 scratch, :2429/:2448/:2473 rob, :2523 pay`. The emulator's FakeDB (`fixtures.py:67-68`) faithfully returns the same None; tests mask it (`tests/test_econ_panel_ux.py:41` mock rowcount=1). Effect: UPDATE commits, then crash — in pay the sender is deducted (`:2519-2522`), the write to the recipient (`:2535`) never runs; in buy the balance is deducted, the item is not given (`:590-600`). | FIX-EMU-A1: `Database.execute` should return an object carrying cursor.rowcount (most callers ignore the return, safe); test with the real contract. |
| EMU-08 | P1/G1 + P4/G1 tour "Sonraki" loops in Fun/Economy; "Örnekle Dene" dead end | B | 2 | Product is correct: `core/onboarding.py:158-163` `next_category` linear, `_advance:480-497` new category view, `_retire:499-506` old view stop+disable. Emulator: control ids fixed category-independent (`engine.py:247-249` always `tur:next`), overwrites `session.controls` (`:321`), `_handle_button:770-793` does not check stopped/disabled, `FakeInteraction.message` always a fresh fake (`fakes.py:83`) — a stopped old view can be called again. Try: product `_try_demo onboarding.py:470-478` sends a view-less ephemeral preview, the main panel stays alive on Discord; in the emulator's single-message model the persona cannot return to the main panel. | HARNESS-V6-3: controls bound to message/view instance; a stopped view cannot be called; ephemeral separate message. |
| EMU-09 | P1/G1 + P4/G1 "🎉 Tur tamam! Tüm kategorileri gördün" (with unseen categories) | A | 3 | `onboarding.py:482-488` unconditionally calls `build_tour_done_embed` when finishing from the last category; text `locales/tr.json:606` / `en.json:607`. | FIX-EMU-A5b: neutral text ("Turu bitirdin") or track seen categories. |
| EMU-10 | P1/G2 rank, P1/G10 userinfo, P5 daily/wallet/pay/suggest/giveaway/log-set/ticket-setup stub or panel repeat | B | 2 | `emu/engine.py:555-572` calls the callback with a positional argument, retries arg-less on TypeError; no output → stub (`:745-750`). `_convert_args:519-543` resolves only member names. Product realities: rank card `leveling.py:854-893`, userinfo `utils.py:298`, daily `economy.py:1041-1077`, suggest text path `suggestions.py:322,354,373-381` (*different* error if the channel is not set up), giveaway `list giveaways.py:582-617` / `start:355-414`, `log set` `settings.py:85-101` (confirmation embed exists), `ticket setup` `tickets.py:898-903`. All stuck on dispatch/converter in the emulator. | HARNESS-V6-2: real `process_commands` dispatch; stub only for what truly cannot run. |
| EMU-11 | P1/G2 "Rank Kartım/XP Durumum" click → TypeError; HEX modal refusal | B | 3 | `leveling.py:611-620` `_fetch_rank_data` after INSERT OR IGNORE `profile["xp"]` — FakeDB `fetchone` always None (`fixtures.py:61-62`). Modal: product accepts `#FF5733` (`leveling.py:176-184,1665-1671`); emulator could not map the field key (`engine.py:864-881`), the persona also noted this in their report. | HARNESS-V6-2/4: stateful FakeDB; modal field keys in state. |
| EMU-12 | P5/G3 price not visible in the shop select | B | 3 | Product puts the price in description: `economy.py:433-436`. Emulator passes options with only label+value (`engine.py:296-299`), description drops. | HARNESS-V6-3: description/emoji passthrough. |
| EMU-13 | P1/G13+S3, P3/S5: `f.hepl` → no suggestion, only generic embed | B | 2 | Product **produces a suggestion**: `main.py:1237-1254` difflib (cutoff 0.6) + `:1391-1437` suggestion embed + "Dene" button; if no close match, `:1453` localized plain text. Emulator `engine.py:686-696` skips this path and directly prints `build_error_message`. | HARNESS-V6-4: unknown command goes through `main._handle_command_error`. |
| EMU-14 | P2/Y4, P3, P4/Y4: ❓ Yardım button does not open help, repeats the usage text | A | 3 | Design: `core/command_errors.py:132-141` button only sends `help_text` (example usage); label ❓ Yardım (`:117`). Label and expectation do not match. | FIX-EMU-A5a: button opens the MyHelp landing or the label becomes "Örnek kullanım". |
| EMU-15 | P2/Y4, P3: `f.help modpanel` page does not state the permission requirement | A | 3 | `main.py:638-668` `send_command_help` prints only summary+syntax; no permission info. The error itself points correctly (`command_errors.py:287-302`), the detail page drops it. | FIX-EMU-A5a: if the command has MissingPermissions/default_permissions, a one-line permission note. |
| EMU-16 | P2/G12, P4/G12 language confirmation double contradictory lines; no DE/FR in the panel | A | 3 | Double line is a deliberate product pattern: `language.py:378-380` adds the **previous language's** confirmation next to the new language's confirmation (`CONFIRM_LINES :36-39`) but unlabeled — it looks contradictory to the reader. Also the language panel buttons are TR/EN only (`language.py:33-34` SUPPORTED), while the catalog has 4 languages. | FIX-EMU-A5b: single line (in the new language) or second line with an "önceki:" label; add DE/FR buttons. |
| EMU-17 | P2/G12: after selecting English `f.ping` is still in Turkish | B | 3 | Product chain is correct: user > guild (`core/i18n_store.py:155-173`), ping resolves via `utils.py:61-96`. Emulator resets the preference at the start of every `act`: `engine.py:920` → `_set_session_locale:162-180` (writes the user's language back to the session language). | HARNESS-V6-4: locale seed only at session opening. |
| EMU-18 | P1/S4 `@Kumiho f.help` and prefix-less text → silence | A | 3 | Product: `main.py:922-927` `command_prefix="f."` alone (no when_mentioned); `on_message:1686-1694` only `process_commands`. Emulator has the same gate (`engine.py:669`) and state gives no bot mention. On real Discord mention-prefix also does not work — the most natural attempt of a zero-knowledge user goes unanswered. | FIX-EMU-A5a (product decision): `when_mentioned_or("f.")`; HARNESS-V6-4: mention act type. |
| EMU-19 | P3/S5 message edit + `> f.ping` reply imitation could not be measured | C+B | 3 | Product reality: edit does not re-run the command (no `process_commands` in edit, `main.py:1686-1694`); text "f.ping" sent as a real reply would have worked, but the literal `>` sign is not a command on Discord either. No edit/reply act type in the emulator (`engine.py:924-936`). Persona correctly noted: could not be measured. | HARNESS-V6-4: edit/reply act types (edit=no-op pin). |
| EMU-20 | P2/G7, P5/G7 ticket help description in English in a TR session | A | 3 | `tickets.py:874` slash description `ticket.cmd_group_description` is localized but docstring `:878` is EN ("Opens the support ticket setup panel."); `cmd.ticket.help` key is **absent** in all 4 languages (verified) → help fallback prints the docstring (`main.py:642-646`). | FIX-EMU-A5b: `cmd.ticket.help` ×4 languages + systematic scan for docstringed-but-keyless commands. |
| EMU-21 | P3/Y1 no "belirli mesajdan itibaren 20 sil" path | C | 3 | Product: `moderation.py:816-854` only amount + preview + confirmation; no starting-message parameter at all. The surface does not promise it either. (Permission-wall part is EMU-06/B; product gate `moderation.py:811-812`.) | Feature-card candidate (if wanted): starting message for purge. Not a defect. |
| EMU-22 | P3/Y5 no "bu hafta" filter; Y2 no panel history/Geri Al | C+B | 3 | **All three exist in the product** (NEXT-B, after R5): period filter `moderation.py:1933-1959` + `"bu hafta"->7` parser `:2040`; panel "Geçmiş" button `:2623,2725-2727`; warn Geri Al `:1092-1131` + its promise `locales/tr.json:2599`. Persona used `f.dblog` (`db_settings.py:300-301`, no period parameter, type required) and hit the EMU-06 synthetic gate on modpanel/warn. Remaining small A: the tour moderation list (`onboarding.py:139-144`) does not mention these surfaces. | Discoverability note to FIX-EMU-A5b; main fix HARNESS-V6-1/2. E5-B2/B3/B6 closure §2.7. |
| EMU-23 | P3 step 14: `/modpanel`, `/purge` plain text → silence | C+B | 3 | Real Discord slash is not message text; hybrid commands run from the slash UI. No slash act type in the emulator. Small A note: tour entries inconsistent (`f.modpanel` vs `/purge`, `onboarding.py:140-143`). | HARNESS-V6-4 slash act; FIX-EMU-A5b prefix priority in tour entries. |
| EMU-24 | P3 step 3: modpanel not visible in the help category list | C | 3 | `filter_commands` lists permitted commands (discord.py `verify_checks` default True; MyHelp `main.py:468-480` does not change it) — an unauthorized member does not see it in the list, by design. The name can be found via tour and error/hint paths (the persona found it that way too). | Decision note: the list behavior may be kept; if wanted, a hidden entry with a "yetki gerekir" badge in FIX-EMU-A5a. |
| EMU-25 | P2 no options in ticket selection menus; P5 room selects empty | B | 3 | Ticket choices are Discord-native `ChannelSelect`/`RoleSelect` (`setup.py:567-569`); emulator fills only UserSelect/MemberSelect options (`engine.py:300-306`), Channel/Role options stay empty. The room panel is the same family. Permission-wall part is EMU-04/05. | HARNESS-V6-3: fill native selects with fake guild roles/channels. |

---

## 2) Targeted verifications (task items 1–7)

### 2.1 S1 DM `f.help` spam — root layer: not the help landing, the economy cog_check side effect

Chain: `f.help` → `MyHelp.send_bot_help` (`main.py:516-552`) calls
`filter_commands` for every cog (`:536`). discord.py's `filter_commands`, when
`verify_checks` is True, runs `can_run` per command; `can_run` calls the cog's
`cog_check`. `EconomyCog.cog_check` in DM, **on every call sends a
"Sunucu Gerekli" embed and** returns False (`economy.py:626-638`).
12 economy commands = 12 embeds; the landing is printed last. The ban branch sends in the same
way (`:644-655`) — meaning a banned user in guild would also get a ban embed per command
while opening help. The `on_message` layer is innocent.

**Expected fix design (FIX-EMU-A2):**
1. `Commands/economy.py` `cog_check`: remove `respond()`; the DM branch
   throws `raise CommandNotAllowed(key="economy.cog_guild_required_body")`,
   the ban branch throws `CommandNotAllowed(key="economy.cog_banned_body")`.
   `can_run` swallows CheckFailure and returns False → the filter becomes side-effect-free.
2. `core/command_errors.py:254-259`: sibling of the `_keyed_body` pattern for the title —
   if a key ends with `_body` and a `_title` counterpart exists, use it. The title
   keys already exist (`economy.cog_guild_required_title`, in 4 languages).
   Thus a real DM call gets **one** decisive embed (the invite button
   already exists in `HelpPagesView`: `main.py:345-352`).
3. Optional product decision: `verify_checks=None` on `MyHelp` — in DM the filter
   never runs, the economy category is also listed (P1's "Gelişim ve Ekonomi
   yok" note). 1+2 alone ends the spam; category visibility is a separate decision.

### 2.2 "No command called X found." — locale files complete, the break is in the library default

`core/command_errors` and `errors.command_not_found` (`main.py:1453`) are localized
in 4 languages; `errors.*` key parity was measured: tr=en=de=fr=64, 0 missing.
The leak path is different: `f.help <bilinmeyen>` → `MyHelp.command_callback`
(`main.py:482-511`) → since discord.py `DefaultHelpCommand.command_not_found` is not
overridden, it prints the library's fixed EN text
(`help.py:593`, verified locally with 2.7.1). Likewise
`subcommand_not_found` is EN. `f.help seviye` (P5) is this path too: "seviye" is not a command
but a category key; the product HELP does not support searching by category name —
once the error text is localized, this becomes understandable too.

### 2.3 P4 `f.daily` double error — product defect (A), not a fixture

The report is in DM (the "guild içinde" wording in the task text is a faulty transfer).
`daily` has no `@commands.guild_only()` (`economy.py:1041-1042`); the restriction
is at cog level and the **send+False** pattern produces the double error: cog_check
decisive embed (`economy.py:632-633`) + the central handler's generic
check_failure embed ("izinlerinizi kontrol edin", `command_errors.py:341-346`;
in DM the problem is not permissions). The emulator faithfully produces this
(`emu/engine.py:614-625,717-721` real cog_check + `_error_output`).
Fix is the same card as FIX-EMU-A2.

### 2.4 P2 owner's panel refusal — fixture (B); the real owner does not see it

`_setup_interaction_allowed` (`setup.py:56-73`): administrator **or**
`user.id == guild.owner_id` **or** DB special role. The central path is the same
(`core/checks.py:131-133` owner bypass, `:181-182` admin). In the emulator p2
arrived with the uye template, so none of the three matched (EMU-05). On real Discord
the server owner's `guild_permissions.administrator` is already True and the
id match holds too — the panel opens. The bareness of the refusal text is a separate real
defect (EMU-04/A).

### 2.5 P5 suggest loop + rank plain text — both are emulator stubs (B)

- Suggest: product `suggest(ctx, *, text=None)` (`suggestions.py:315-354`);
  if text exists `_submit_suggestion` (`:365-381`) **also** says so when the channel is not set up.
  Since the emulator could not pass the keyword-only argument positionally
  and fell back to the arg-less path (`emu/engine.py:568-571`), every attempt
  returned the "metinsiz" usage card — the loop is the emulator's.
- Rank/daily/wallet/userinfo: real callbacks exist (EMU-10 evidence);
  the stub embed is the work of the emulator's TypeError swallowing + empty-output stub (`:745-750`).
  **Exception:** pay's field-indiscriminate single error text is product reality
  (`economy.py:2492-2502` single condition) but the main pay defect is the EMU-07
  rowcount crash (A/sev-1); the `f.pay uye 10` stub is B.

### 2.6 `f.help` via @mention — the product really is like this (A/sev-3)

`command_prefix="f."` (`main.py:922-927`), no `when_mentioned_or`; plain
`on_message` only `process_commands` (`:1686-1694`). Meaning on real Discord too,
`@Kumiho f.help` goes unanswered, the tour does not open. The emulator copies the same gate
(`engine.py:669`) but since the bot id/mention is not in state, this
attempt could not be verified separately in the emulator either (harness note). Class: product design
preference + silence; sev-3 (the bot shows the `f.` prefix on every surface,
slash exists too).

### 2.7 P3 purge + "bu hafta" + panel history — relation to EVAL-R5 B items

- **Purge permission refusal (B):** emulator synthetic `manage_messages` label
  (`engine.py:55`, EMU-06). Product gate `kumiho_check("owner")`
  (`moderation.py:811`) = owner/admin/special role; meaning a real moderator
  role also hits this gate if there is no default DB assignment — the gate design is
  deliberate, the message is the emulator's.
- **"Bu hafta" filter: EXISTS in the product** (`moderation.py:1955` usage,
  `:2040` parser). E5-B2, solved with NEXT-B after the R5 closure. Persona
  went to the `f.dblog` surface (`db_settings.py:300-301` — the old type-required command
  with no period window). Remaining: discoverability (EMU-22).
- **Panel history button: EXISTS in the product** (`moderation.py:2623,2725-2727`).
  E5-B3 solved. Persona could not open modpanel because of EMU-06.
- **Warn Geri Al: EXISTS in the product** (`moderation.py:1092-1131`; `keyed` undo
  pattern). E5-B6 solved. Persona guessed the name from help
  (`unwarn/warnings/warnlar` — its product counterpart is `clearwarn`, `:1225-1232`),
  and warn itself hit EMU-06.

Summary: all three of R5's B items are closed on the product side; their repeats in EMU-P3
are surface/emulator sourced, not product regressions.

---

## 3) Root causes

1. **`Database.execute` contract drift (EMU-07).** On transition to the Oracle layer
   `execute` silently became None-returning; economy code kept using the old
   cursor contract (`res.rowcount`) at 13 points.
   Unit tests mask the contract with mocks. The most dangerous side is crashing *after* the mutation
   is committed: half-completed money movements.
2. **Cog_check side effect (EMU-01/02).** Check functions are also called to be queried
   (`can_run`/`filter_commands`); a check that sends a message inside produces spam on every query.
   Checks must be pure, the error must be carried by a keyed
   exception (the pattern already exists in the product: `core/checks.py:12-32`).
3. **The emulator persona model does not really exist (EMU-05/06/10/13/17/25).**
   p1–p5 identities are not bound to a template; dispatch is a positional callback call;
   synthetic permission path; locale reset on every act. Most of the persona reports'
   "yetki duvarı" and "stub" themes come from this root.
4. **Panel guard texts have not learned the central error language (EMU-04).**
   Command gates are exemplary (`command_errors`); view `interaction_check`s
   do not carry the same guidance.
5. **Library defaults not localized (EMU-03).** Help's
   "bulunamadı" text comes from outside the catalog; catalog parity does not see this path.

---

## 4) FIXLIST-EMU (file-grouped, parallel cards)

### Product cards

**FIX-EMU-A1 — `Database.execute` rowcount contract (A/sev-1, this first)**
- Files: `core/database.py:586-592` (capture cursor.rowcount before commit and put it on
  the returned object), for verification `Commands/economy.py` 13 points,
  `tests/test_econ_panel_ux.py` real-contract test (pin the real `Database.execute` return instead of mock rowcount).
- Acceptance: no AttributeError on pay/buy/sell/deposit/withdraw/gamble/slots/roulette/blackjack/scratch/
  rob paths; insufficient-balance branches keep working exactly;
  no regression in other callers that ignore the return (full suite).

**FIX-EMU-A2 — Economy cog_check side-effect-free + double-error removal (A/sev-2)**
- Files: `Commands/economy.py:626-655`, `core/command_errors.py:223-259`
  (keyed title derivation). Keys exist (4 languages).
- Acceptance: DM `f.daily` single decisive embed; DM `f.help` spam-free landing;
  a banned user gets no per-command embed in guild help.

**FIX-EMU-A3 — Localizing help not-found texts (A/sev-2)**
- Files: `main.py` MyHelp overrides, `locales/{tr,en,de,fr}.json`
  (`help.command_not_found`, `help.subcommand_not_found`).
- Acceptance: in TR/DE/FR sessions `f.help <yok>` and group-subcommand errors in the relevant
  language.

**FIX-EMU-A4 — Guidance in panel permission refusals (A/sev-2)**
- Files: `Commands/administration/setup.py:139-149` shared helper +
  `private_voice.py:120-147`, `forms.py:329-345`, `giveaways.py:144-154,667-683`
  guards; `locales/*.json` required-permission lines.
- Acceptance: every refusal states the required permission/role and the "sahip/yöneticiden iste" path;
  same language as the command gates.

**FIX-EMU-A5a — Help surfaces (A/sev-3 bundle)**
- Files: `core/command_errors.py:102-141` (button label/behavior),
  `main.py:638-668` (permission line in detail), `main.py:922-927` (mention prefix
  decision — needs product approval).
- Acceptance: ❓ Yardım either opens the panel or its name carries its promise; `f.help modpanel`
  prints the permission requirement.

**FIX-EMU-A5b — Text fixes (A/sev-3 bundle)**
- Files: `core/onboarding.py:482-488` (tour closing text) + `:139-144`
  (prefix-first entries, kayit/history mention), `Commands/administration/language.py:33-39,378-380`
  (confirmation line + DE/FR buttons), `Commands/tickets.py:878` + `locales/*.json`
  (`cmd.ticket.help` ×4 and keyless-docstring scan).
- Acceptance: tour closing does not exaggerate; language confirmation single or labeled; ticket help in TR in TR.

### Harness cards (emulator — together with §5)

**HARNESS-EMU-1 — Persona memberships + removal of the synthetic permission path**
**HARNESS-EMU-2 — Real dispatch (process_commands) + type-faithful converter**
**HARNESS-EMU-3 — Message-bound controls, native select options, modal keys**
**HARNESS-EMU-4 — Stateful FakeDB, suggestion path, locale persistence, slash/edit/reply/mention acts**

---

## 5) Harness-v6 notes (emulator-side tasks for class B)

1. **Persona→member mapping** (`emu/engine.py:40-45,183-200`): `p1`→uye,
   `p2`→kurucu (`fixtures.py:167-169`, owner_id must match), `p3`→moderator
   (`:170`, mod_perms), `p4`→kurucu or a new administrator-permissioned template,
   `p5`→event template with manage_guild/manage_channels. Otherwise every
   "yetki duvarı" finding keeps producing artifacts.
2. **Delete the synthetic `_PRIVILEGED` path** (`engine.py:47-59,683,698-708`):
   commands run through the real check chain; persona permission is already correct in (1).
3. **Dispatch:** instead of the positional callback call (`:555-572`) use the bot's
   `get_context`+`process_commands` path; group/subcommand routing,
   keyword-only and optional parameters, Member/Channel/int conversions
   go through discord.py converters. Stub (`:745-750`) stays only for what truly cannot run
   and marked in the transcript. This single change fixes most of EMU-10/11/25, P2 `log set` silence and P5 giveaway
   list/panel confusion.
4. **Controls bound to messages** (`:247-323,770-845`): of two views carrying the same generic id, the newest *and live-message* one wins;
   a `view.is_stopped()`/disabled child cannot be called (Discord behavior).
   Ephemeral replies must not overwrite the main message. Select options carry description+emoji
   (`:296-299`); ChannelSelect/RoleSelect options are filled from the fake guild.
5. **Stateful FakeDB** (`fixtures.py:32-76`): after FIX-EMU-A1 `execute` mimics
   the real contract (rowcount-bearing return); INSERT OR IGNORE +
   fetchone roundtrip works (rank panel EMU-11). Button callback
   exceptions stay as visible errors in the transcript +
   state instead of silent `act hatasi` — but the EMU-07 lesson: this may be a product error;
   the harness keeps the "maskeleme yok" principle.
6. **Suggestion path:** unknown command goes through `main._handle_command_error`
   (including `_send_command_suggestion`) — EMU-13.
7. **Locale persistence:** `_set_session_locale` only at opening (remove from the start of `:920` act);
   panel preferences live across later acts — EMU-17.
8. **Act types:** add slash interaction, message edit (product=no-op pin), reply
   (with meta), bot mention (`<@id> f.help`) types; bot member id/mention visible in state — EMU-18/19/23.
9. **Modal field keys** visible in the modal definition in state
   (by custom_id or field-order label) — EMU-11.

---

## 6) Closing decision

- **A/sev-1 = 1** (EMU-07) → this is the emulator wave's most expensive gift to the product;
  FIX-EMU-A1 must close before ship.
- **A/sev-2 = 3 card roots** (EMU-01/02 single card, EMU-03, EMU-04) → FIX-EMU-A2/A3/A4.
- EMU-P3's three items carried from R5 (period filter, panel history, warn
  Geri Al) are **solved in the product**; their reappearance is harness-sourced.
- The persona "yetki duvarı" theme is largely an EMU-05/06 artifact; the real
  product share is the guidance-less refusal texts (EMU-04).
