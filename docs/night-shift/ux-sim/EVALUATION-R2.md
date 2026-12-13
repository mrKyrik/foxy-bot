# UX-EVAL-R2 — Tour 2 findings verification + R1 regression check + FIXLIST-R2

Task: verify the 5 persona R2 reports (`persona-p1..p5-report-r2.md`) and the R1 FIXLIST
(`EVALUATION.md` F1–F12) against the source code; **no product code was changed**
(nothing touched apart from this file + the WALKTHROUGH line). `git merge main`
was done first (the STATE.md conflict was resolved preserving both sides).

Classes: **A** = real defect · **B** = persona misconception (the surface is correct/honest) ·
**C** = snapshot artifact (harness fixture/render gap; not a product defect).
Severity: **1** blocks · **2** grates/misleading, the job cannot be completed or is misunderstood ·
**3** cosmetic.

## EARLY CLOSING DECISION (result first)

**The criterion is not met.** Class A: **sev-1 = 0, sev-2 = 2** (E2-1 log/db sub-command
descriptions, E2-2 member join/leave log label). Since the criterion is "0 sev-1/sev-2 A",
the tour does not close early; an R3 fix tour (only the FIXLIST-R2 F1+F2 sev-2 cards
+ the sev-3 bulk card) and then a short re-run of only the affected tasks with snapshot v3
are recommended. All sev-3 A findings are single-sentence/single-key fixes; they can be
collected in the bulk card.

## NUMERICAL SUMMARY

- `cmd.*.help` keys: TR=EN=DE parity complete at **143 each**. Despite this, the "**Açıklama yok.**" line
  appears **78 times / 39 unique command paths** in SURFACE-tr (each is rendered twice, on the
  category page + the detail page). Full list in E2-1.
- `help.*`: of 33 keys, those with TR=EN identical: **0** (the 21 from R1 are fixed).
- Result fixtures: "**Örnek sonuç (statik fixture)**" on **372** lines in SURFACE-tr;
  the generic moderation template ("`{cmd}` işlemi uygulandı ve #mod-log kanalına
  kaydedildi.", `fixtures.py:388`) appears **106** times — all of these are not product
  behaviour but the harness template (E2-6, class C).
- R2 scores: P1 9/14 (R1 8/14), P2 re-run 0T/5K (P2-4, P2-7
  Failed→Partial), P3 5/10→total 9/14 (R1 8/14), P4 re-run 6/10 (R1 4/10),
  P5 6/14 (same number, rationales narrowed). The progress on the language/translation front is real
  and verified in code; the reason for the score ceiling is now mostly that the fixtures show
  examples belonging to the wrong command (class C → harness v3).

---

## 1) R1 REGRESSION CHECK (F1–F12)

| Item | Status | Evidence (file:line) |
|---|---|---|
| F1 Parent-aware cmd summary + colliding keys | **FIXED** | `main.py:98-117` `_cmd_parent_name` + `_cmd_help_key_candidates` (`cmd.{parent}.{name}.help` → `cmd.{parent}-{name}.help` → bare); keys exist: `cmd.kayit-liste.help`, `cmd.yetki-liste.help`, `cmd.form-olustur.help`, `cmd.wallet-leaderboard.help` (locales, 143 keys). The P3-7/P5-3/P5-7 contradictions are also confirmed by the personas in R2. |
| F2 Docstring `.help` bypass | **FIXED** | `main.py:459-464` (group) and `:501-507` (command): `_localized_cmd_help` first, docstring only as keyless fallback. Internal notes moved to comment lines: `Commands/economy.py:1391`, `Commands/fun.py:1061` ("# Prefix-only: …100 global slash limit."). Remaining effect: on a command without a key the docstring is still the monolingual fallback — this enlarges E2-1's scope but the bypass is removed. |
| F3 `help.*` TR 21 keys | **FIXED** | Scan: of 33 `help.*` keys, those with TR=EN byte-identical: **0**. |
| F4 Missing `cmd.*.help` coverage | **PARTIALLY** | level/rank/form/set/reward_add/oneripanel etc. added (`cmd.level.help`, `cmd.rank.help`, `cmd.set.help` exist; 110→143 keys). Gap: the log/db subtree — 39 unique paths still show "Açıklama yok." (E2-1). |
| F5 Modpanel Warn button + labels | **FIXED** | `Commands/administration/moderation.py:2459` `btn_warn.label = _t("mod.panel_btn_warn")`; `:2555-2558` button → `MemberSelectView("warn")`; the labels of all 10 buttons also come from `mod.panel_btn_*` keys (`:2450-2459`); member selection binds `warn` to `ReasonModal` (`:2419`). Label literals (decorator `label="Kick"` etc.) are overwritten in `__init__` — they never reach the user. |
| F6 `loc` at 9 points | **FIXED** | 9/9: `tickets.py:896`, `settings.py:82`, `automod.py:320`, `forms.py:1078`, `forums.py:412`, `giveaways.py:341`, `leveling.py:897`, `private_voice.py:635` (`VoiceSetupView(bot, loc=locale)`), `suggestions.py:343` — all pass `loc=`. |
| F7 Language panel single-language | **FIXED** | `Commands/administration/language.py:267-288`: header/body from `lang.panel_*` keys via `self.loc`; no fixed bilingual literal remains. The EN values of `setup.language.*` and `setup.main.opt_language_*` are monolingual (e.g. en `setup.language.title` = "🌐 Language"). P4-1 Completed in R2. |
| F8 Log type EN aliases + `cmd.set.help` | **FIXED** (aliases/`set`; sub-command descriptions E2-1) | `settings.py:43-53` `LOG_TYPE_COLUMNS` message/voice/warning/application/invite/server/role aliases map to the same columns; `cmd.set.help` + `cmd.log-set.help` exist (the type list is a fixed bilingual text — acceptable, both spellings are valid). |
| F9 Customizable welcome | **FIXED** | Setup system 11: `setup.py:2509` menu row, `:2566` branch; panel `WelcomeSetupView` (`:2368`), text modal (`:2335`), Save embed (`:2465-2468`); DB `welcome_settings` (`:2457-2460`, read by `core/onboarding.py`). P2-4 Failed→Partial (panel exists; the modal/content is not in the snapshot → E2-8/C). |
| F10 Category map + tour fixes | **PARTIALLY** | Tour fixes FIXED: Next/Finish Tour buttons `core/onboarding.py:440-455`, closing embed `build_tour_done_embed` `:270` (sent on click `:476-480`; the snapshot does not render clicks → P1-1 closing complaint is C), XP description `tour.category_seviye_intro` (tr/en), tour `/leaderboard xp` line. **Category map GAP**: `_HELP_CATEGORY_KEYS` (`main.py:76-87`) still has 10 entries; "Destek ve İletişim" (`Commands/tickets.py:759`) is not in the map and the `help.category_destek` key is **absent in all 3 languages** → E2-3. |
| F11 Small texts | **PARTIALLY** | Fixed: permission error readable label + hint (`core/command_errors.py:218` `_perm_labels`, `:288-299` adds `missing_permissions_hint`; P3-3V Completed); ticket description "panelden veya Web Dashboard" (E18); `form olustur` describes via `locale_str` + localized Choices (`Commands/forms.py:1149-1172`); suggest bare-command distinction in a single sentence (`cmd.suggest.help`, confirmed by P5-6); giveaway `end` mandatory `<message_id>` + source sentence (`Commands/giveaways.py:435-438`). Remaining → E2-10 (ticket button name mismatch), E2-11 (special-role error without hint), E2-12 (cooldown `****`), E2-5/E2-13. |
| F12 Setup status summary | **FIXED** (with one sub-gap) | `setup.py:2007-2010` `_SYSTEM_STATUS_ORDER`, `:2117-2175` `_fetch_system_status`, `:2177+` `_format_system_status`, attached to the main menu embed (`:2194-2200`). Sub-gap: system 11 Welcome (`setup.py:2509`) is not in the status list → E2-4. |

Summary: **FIXED 8 · PARTIALLY 3 (F4, F10, F11) · GAP 1 (F10 category map).**

---

## 2) R2 FINDINGS

| ID | Persona+Task | Class | Sev. | Evidence (code:line + quote) | Minimal fix | Files |
|---|---|---|---|---|---|---|
| E2-1 | P2-2, P4-5: `log mod` etc. "Açıklama yok./No description."; also `log warn` shows the wrong summary | **A** | **2** | 78 hits / **39 unique paths** in SURFACE-tr/en: `log {app,invite,mod,role,server,text,ticket,voice}` (8), `db {app,invite,mod,role,server,text,ticket,voice}` (8), and level-2 children: `app {accept,create,reject}`, `invite {create,use}`, `mod {channel,msg,role}`, `role {add,remove}`, `server {emoji,perm,role,update}`, `text {delete,edit}`, `ticket {close,create}`, `voice {join,stream,switch}`, `warn {add,remove}` (23). Root: there is no `cmd.log-*.help`/`cmd.{parent}-{name}.help` key for any of these nodes; `_cmd_help_summary` (`main.py:135-140`) falls back to `help.no_description`. Definitions: `settings.py:131-265` (log group — docstring-less `@log.group/@*.command`s), `db_settings.py:163+` (db group). Also the `log warn` line says "Bir üyeye uyarı verir…" (SURFACE-tr:725): the bare fallback `cmd.warn.help` (`main.py:111-117`) prints the wrong command's summary. `log set` is documented because `cmd.log-set.help` exists. | Parent-aware keys for the log/db groups: 8 top (`cmd.log-app.help` …) + 23 children (`cmd.log-mod-role.help` pattern `cmd.{parent}-{grandparent}-{name}` or add the grandparent to the existing two-level candidate generation) ×3 languages; a separate `cmd.log-warn.help` key (cuts the fall-through to bare `cmd.warn.help`). Cheaper alternative: a one-line TR/EN docstring on each toggle command + using the summary's docstring fallback (but the docstring is monolingual — the key path is correct). | `locales/tr.json`, `locales/en.json`, `locales/de.json`, (if needed) `main.py:111-117` |
| E2-2 | P2-2: which type holds member join/leave is unlabelled | **A** | **2** | Among the log types (`settings.py:43-53`) and switch labels (`logsys.label_*`, 22 labels) there is no member "join/leave" switch. In reality joining is written to the **invite** channel with the invite drop (`Events/invites.py:84-117` `on_member_join` → invite log channel; `events.invites.invite_use_text` "Davetle Katıldı…") and on leaving the role dump goes to the **role** channel (`Events/members.py:104-117`). No surface label says this; the only hit for a "join/leave" search is the voice log. | An honest sentence in the labels: on the invite category description "Üyenin davetle katılımı buraya düşer", on the role category "Ayrılan üyenin rol dökümü buraya düşer" (or a new `uye` type+switch — a feature card). The former is the minimal fix. | `locales/*.json` (`setup.log.cat_*_desc` / group descriptions), if needed `Events/invites.py`, `Events/members.py` (none) |
| E2-3 | P4-3: "Destek ve İletişim" stayed TR in EN help | **A** | 3 | F10 gap: `_HELP_CATEGORY_KEYS` (`main.py:76-87`) 10 entries; accident `Tickets.category = "Destek ve İletişim"` (`tickets.py:759`); the `help.category_destek` key is **absent** in all 3 languages; `_help_category_name` (`main.py:90-95`) returns the unknown one raw. SURFACE-en:23,296-298,508. | `"Destek ve İletişim": "help.category_destek"` in the map + the key in 3 languages (TR "Destek ve İletişim", EN "Support & Contact", DE "Support & Kontakt"). | `main.py`, `locales/*.json` |
| E2-4 | P2-1: no Welcome in the status summary (menu 11, summary 10) | **A** | 3 | `_SYSTEM_STATUS_ORDER` 10 keys (`setup.py:2007-2010`); the menu has 11 options (`setup.py:2499-2510`, incl. `value="welcome"`). `_fetch_system_status` does not read welcome (`:2117-2175`). | Add `welcome` to the order; a `welcome_settings` row-exists/installed predicate in `_fetch_system_status` (row exists ∨ custom text ∨ channel). | `Commands/administration/setup.py`, if needed `core/onboarding.py` (`fetch_welcome_settings`) |
| E2-5 | P3-6, P5-4, P5-6, P1-5, P3-2/5/7: duration-language duality + square-bracket mandate ambiguity | **A** (duration language + functionally-mandatory fields) / **B+C** (snapshot slash line) | 3 | Two real syntaxes: panel `parse_timeout_duration` compound w-d-h-m (`moderation.py:1929-1930`, modal label `:2261`, localization `mod.modal_timeout_duration_label`) vs command `minutes: int` (`:649-660`). Bracket front: the snapshot slash line produces `<x>`/`[x]` from the `required` flag (`snapshot.py:619-624`) — the same is visible on Discord; the problem is that on **functionally mandatory but Optional-signed** fields the help does not state the leave-blank behaviour: `reward_add` (`leveling.py:905` `level/role=None`, error when missing `:912-917`), `suggest channel` (`suggestions.py:448-461`, usage embed when missing), `purge` (`moderation.py:816-834`, panel when missing), `kayit uyarilar` (`:1159-1182`, member selection when missing — here `[user]` is correct and has a solution, but the help page does not say so). The correctly-behaving counterparts: `giveaway start` opens a panel when missing (`giveaways.py:367-381`) — `[duration]` is honest. | (a) One line in command help: "Panel: bileşik süre `1d2h30m`; komut: yalnız dakika (`minutes`)" — in `cmd.timeout.help`/`mod.usage_timeout_desc`. (b) A legend line beside `help.syntax_format` ("`<>` zorunlu, `[]` isteğe bağlı; boş bırakılırsa seçim/kullanım paneli açılır") or one sentence in the usage of each Optional-but-required command. (c) Harness v3: a "(boş → panel/kullanım)" note on the slash line (see §4). | `locales/*.json`, `Commands/administration/moderation.py`, `Commands/leveling.py`, `Commands/suggestions.py` (usage texts) |
| E2-6 | P5-1/5/6/7, P1-3/5/7, P3-2/7, P2-2/7: result fixtures show the wrong command's example | **C** | — (harness) | `fixtures.result_example()` (`fixtures.py:436-453`): without a full name it falls back to the **first token** (`qualified_name.split(" ")[0]`, `:444-448`). Results: all five of `giveaway {start,end,list,reroll}` show "**Çekiliş başlatıldı…**" (`fixtures.py:268` "giveaway" entry; 5 times in SURFACE-tr); `leaderboard {xp,voice}` "**En zengin üyeler listelendi.**" (`:260`); every `wallet *` "**Bakiye: 1.250**" (`:255`); `suggest channel` "Öneriniz … paylaşıldı" (`:266` — the real confirmation prints the channel setting, `suggestions.py:465-474`); `level reward_add` "Seviye ayarları gösterildi." (`:262` — the real one is the added embed, `leveling.py:929-933`); `kayit liste/uyarilar` "**Üye kaydı oluşturuldu.**" (`:281` — the real ones are `moderation.py:1863` modlogs_empty/liste and `:1109` warns_empty); `timeout untimeout` "susturuldu" (`:241` first-token "timeout"). | Harness v3 spec (§4): fixture mapping requires the fully-qualified name; the first-token fallback is removed, and if there is no cog template for a sub-command either, the line is **dropped** (a wrong example > no example). | only `docs/night-shift/ux-sim/fixtures.py` (harness card) |
| E2-7 | P2-2/7, P4-5: "`yetki liste` işlemi uygulandı ve #mod-log'a kaydedildi" confirmation pattern | **C** | — (harness) | The line is not product code: the moderation cog template `fixtures.py:388`, mapping `:449-453` (`_COG_TEMPLATE_HINTS` "settings/permissions" → moderation). The real `yetki liste` sends a list embed (`permissions.py:465-471` and panel-list `:614-632`); the real `log set` is `settings.py:101` `logsys.log_set_ok` (names the type+channel). All 106 template lines on the surface come from this source. | The same harness fix as E2-6; the template sentence cannot assert "kaydedildi" independent of the command type — in v3 the templates should only be used on certainly-mutating commands (denylist: `*liste*`, `*list`, `uyarilar`, `history`…). | only harness |
| E2-8 | P2-3V/P3-1 (warn form), P5-1V (giveawaypanel form), P2-4 (welcome modal), P3-5 (purge confirmation) | **C** | — (harness; present in code) | All four exist in code: warn — button `moderation.py:2555-2558` → `MemberSelectView("warn")` → `ReasonModal` (`:2419`); the snapshot `_modpanel_subviews` lists only kick/ban/softban/timeout (`snapshot.py:716,729-730`) — warn is skipped. Giveaway panel — `GiveawayStartModal` (`giveaways.py:693-714`, duration+prize fields localized) + `GiveawayStartPanelView`; the snapshot renders only the setup-dropdown sub-views (`snapshot.py:758+`), not the command panel. Welcome modal — `setup.py:2335-2362` `WelcomeTextModal`, save feedback `:2465-2468`. Purge confirmation — `PurgeModal` → `mod.summary_purge` (`moderation.py:2328`) → `_show_confirm` (`:2330`); the snapshot renders `ModConfirmView` as a context-free generic (`snapshot.py:745-752`) — the persona sees the confirmation pair under the slow-mode flow and cannot connect it to purge. | Harness v3 (§4): warn in `_modpanel_subviews`; giveawaypanel command view/modal rendering; welcome modal rendering; flow-by-flow rendering of the confirm embed together with its summary text. | only harness |
| E2-9 | P1-3 (bank), P1-7 (product list), P3-2 ("kayıt yok"), P1-1 (tour closing), P2-1/P4-2 (setup closing), P5-5 (list output/winner) | **C** (mostly) / **B** (global closing) | — | The real text of all of them is in the code: wallet wallet+bank+total fields (`economy.py:891-893`); market product+price list (`economy.py:1367-1380`); `mod.warns_empty` (`moderation.py:1109`); tour closing embed (`core/onboarding.py:270,476`); every setup system's saved/quick_done embeds (`setup.ticket.saved_*` etc.); the giveaway list entry prints `message_id` (`giveaways.py:616` `list_entry_body`) and the finish `end_done_*` embed announces the winner (`:465-473`). They are invisible because the snapshot renders no clicks/results. **B part**: a global "setup completed" screen does not exist in the product design (systems are independent; the status summary answers it via F12) — the persona expectation is not unmeetable, it is undefined. | Harness v3: example results from real rendering (or real text mapped to the right command in a hand fixture). No product fix. | only harness |
| E2-10 | P4-2V: the body says "**Send Ticket Menu**", the button says "**Send Support Panel**" | **A** | 3 | Body `ticket.setup_description` (en: "Click the **Send Ticket Menu** button…", tr: "**Ticket Menüsü Gönder** butonuna…") vs button `setup.ticket.send_panel_btn` = "📩 Send Support Panel" / "📩 Destek Paneli Gönder" (`locales/en.json:1421`; the printing spot `setup.py:575`). Mismatched in TR too. | Pull the button name in the body text to the current label (both strings) or feed both from the same key. | `locales/tr.json`, `locales/en.json`, `locales/de.json` |
| E2-11 | P3 remaining-7: special-role error without hint/old text | **A** | 3 | The main permission path is fixed (`_perm_labels` + `missing_permissions_hint`, `core/command_errors.py:218,288-299`) but the special-role path is separate: `errors.special_role_required` = "Web Panel üzerinden atanan özel role sahip değilsiniz." (`locales/tr.json:28`) — neither the role name nor a "yöneticinden iste" hint; the `CommandNotAllowed` branch (`core/command_errors.py:254-258`) does not add the hint line as the main path does. (Note: a hint was added to `errors.permission_denied_body` — `locales/tr.json:22` — but that key is not used on this path.) | Add a hint sentence to the `special_role_required` text (same pattern as the main path) or add the same hint in the `_keyed_body` branch. | `locales/*.json`, `core/command_errors.py` |
| E2-12 | P1-V1: raw `****37 saniye****` in cooldown | **A** | 3 | Double bold: `errors.cooldown_body` = "**{wait}**" (`locales/tr.json:102`, same pattern in EN/DE) and the duration formats are already bold: `errors.duration_seconds` = "**{count} saniye**" (`:128`) → `****37 saniye****` (SURFACE-tr:5062). | Reduce one side to single bold: remove `**` from the format keys or the wrapper in cooldown_body (3 languages, the whole duration_* key family must be scanned). | `locales/*.json` |
| E2-13 | P4-7V clean but general pattern: `[member]`/`[uye]`/`[kullanici]`/`[user]` confusion; TR `[@üye]` remnant | **A** (remnant) + **B/C** (limitation) | 3 | Rank is fixed (docstring `leveling.py:830` `[@member]`, slash line `[member]`) but the error-path text is still `[@üye]` in TR: `leveling.rank.usage_line` TR = "{prefix}rank [@üye]" (using spot `leveling.py:838-843`). The general pattern is a limitation: the slash parameter **name** cannot be localized (Discord), code names stay as `uye` (`Commands/fun.py:1469` etc., `[uye]` ×24 on the EN surface), `kullanici` (`economy.py:868`); the descriptions (`describe`) are localized. This was also the acceptable boundary for the persona in R1 E31. | Make the `rank.usage_line` TR value `[@member]` (same as the docstring). Parameter-name pattern: do not touch (Discord limit) — if wanted, a bulk `uye`→`member` rename as a separate cosmetic card. | `locales/tr.json` |
| E2-14 | P1-4: "kalan XP" is not written on screen | **A** | 3 | The Rank fallback embed prints only `{xp} / {needed} XP` (`leveling.rank.xp_value`; printing spot `leveling.py:853`). The main path is a visual card (`:845-860`); the progress bar shows fill visually but the remaining number text exists on no surface. | Add the remainder to `xp_value`: "`{xp} / {needed} XP — {remaining} kaldı`" (remaining = needed−xp computed in code). | `Commands/leveling.py`, `locales/*.json` |
| E2-15 | P5-2/V2: no Quick-Setup explanation when arriving via setup | **A** (+C) | 3 | The direct `/oda-kurulum` panel explains both paths (`private_voice.py:631-632` fields; values: "Kategori ve hub kanalı otomatik oluşturulur" / "Hazır bir ses kanalını hub olarak seçebilirsiniz"). But the embed opened from the `/setup` menu prints only `setup.voice.setup_desc` (`setup.py` voice branch `_embed(...)`) — no fields. The snapshot setup rendering does not show the fields either (C side). | Add the same two field sentences to the embed of the setup voice branch (the keys exist). | `Commands/administration/setup.py` |
| E2-16 | P1-5 (pay confirmation), P3-2/7 (history button on the panel, "this week" filter), P2-5 (ready-made "make responsible"), P5-4 (role hierarchy warning), P4-1 (bilingual language gate), P2-1/P4-2 (global closing) | **B** | 3 | The surface promises nothing: `/pay` has no confirmation step, there is a direct success embed (`economy.py:2539` `pay_success_*`); ModPanelView has no history button (10 buttons, `moderation.py:2450-2459`) — history is only the `kayit liste` command (`:1841-1852`, no date parameter, `limit` exists); `yetki` documents two paths (`rol-ekle`/`panel-ekle`); `reward_add` performs no hierarchy check but the surface promises no warning either (record `leveling.py:924-933`); the pre-tour language gate is a pre-selection screen, being bilingual is by design (R1 B3 continues). | None (if wanted, feature cards: panel History button, date filter, hierarchy warning). | — |
| E2-17 | P2-4 minor: the hint gives only the `{member}` example | **B** | 3 | The hint pattern says: "süslü parantezle kullanabilirsin (ör. {member})" (`setup.welcome.placeholder_hint`); all three work (`core/onboarding.py:189-196` `{member}/{guild}/{mention}` replace). The line spelling out `{mention}` literally is also absent from the modal placeholder, but the pattern can be inferred from the example. | If wanted, write all three in the hint (one line, sev-3 cosmetic — optional). | `locales/*.json` (optional) |
| E2-18 | P5-3: `form_id` format / `form_turu` values absent on the surface | **C** (B dimension) | — | Both exist on the real slash surface: describe = "Formun benzersiz ID'si (ör. itiraf, kayit)" (`locales/tr.json:2369`, EN `:2374`) and the Choice list is localized (`forms.py:1149-1153` type_log_only/role/auto_publish). The prefix help page does not render describe/choice; neither does the snapshot. Had the persona been a slash user, they would have seen both. | Harness v3: Choice values + describe text rendering on the usage line (§4). No product change needed. | only harness |

### Theme answers (briefly)

- **"Açıklama yok." coverage:** 39 unique paths (8 log top + 8 db top + 23 second-level
  toggles) + 1 wrong-summary (`log warn` → bare `cmd.warn.help`). Root: no
  `cmd.{log|db}-*.help` key is bound to any node of the log/db
  tree; the group commands have no docstrings either (`settings.py:131-265` — each only
  sends a usage embed). This tree was skipped in F4.
- **Category "Destek ve İletişim":** the F10 map entry was genuinely not processed
  (E2-3). It is still absent from `main.py:76-87`, the key is absent in 3 languages.
- **Fixture mapping:** broken and systematic (E2-6/E2-7). The first-token fallback
  (`fixtures.py:444-448`) + the cog-template fallback (`:449-453`) print a wrong-generic
  "result" on almost every sub-command. This is the main reason for the R2 score ceiling —
  but it is the harness's defect, not the product's (class C).
- **Panel interiors:** all four are in the code, absent/abstract in the snapshot rendering (E2-8).
  The `kayit/history` panel button, however, is absent in code too, but the surface promises nothing (B, E2-16).
- **Duration language:** two real syntaxes side by side, both work; the contradiction
  is a documentation gap (E2-5a).
- **Confirmation pattern (`#mod-log`'a kaydedildi`):** **absent** in the real flow — the line
  is entirely a harness template (`fixtures.py:388`). Real list commands print a list
  embed, real mutations print a variable confirmation embed.

## 3) ROOT CAUSES

- **K1 — the log/db tree is unkeyed.** F4 covered top-level commands but
  skipped the `log`/`db` inner tree (31+ nodes); on top of that the bare-fallback pollutes `log warn` with
  a wrong summary. After key generation became parent-based, the key set for this
  tree was never extracted.
- **K2 — F10 was partially applied.** The tour fixes are complete; the category map
  item (one line + 3 keys) was dropped. It stayed invisible because the verification test did not check
  category↔map parity.
- **K3 — Harness fixtures were produced on the assumption "one result per page".**
  The first-token + cog-template fallbacks chose fullness over correctness; persona
  scores got stuck on this. The "result examples", V2's main gain, were therefore
  labelled unreliable and the scores hit the ceiling again in R2.
- **K4 — The snapshot renders only entry views.** Modal/confirm/
  done flows (warn form, giveaway form, welcome modal, tour closing,
  setup saved embeds) are in the code but not on the surface — the persona says "the panel interior is empty"
  (correct observation, wrong layer).
- **K5 — The F11 tail is long, verification stayed at spot-checks.** The main permission path
  is fixed but sibling lines of the same family were skipped, such as the special-role variant, the ticket button name, the cooldown double bold,
  the rank usage_line TR remnant.

## 4) FIXLIST-R2 (grouped by file; can be split into parallel cards)

### F1-R2 [sev2] log/db subtree descriptions — E2-1
- Files: `locales/tr.json`, `locales/en.json`, `locales/de.json`; (if needed, adding the grandparent to the candidate list at `main.py:111-117`)
- Work: 8 `cmd.log-*.help` + 8 `cmd.db-*.help` top keys; keys in the `cmd.log-{group}-{name}.help` pattern for 23 second-level toggles (candidate generation should also try the grandparent) ×3 languages. A separate `cmd.log-warn.help` (cuts the bare `cmd.warn.help` pollution). The texts can be derived from the `logsys.label_*` labels ("X şalterini aç/kapat").
- Card size: 1 card. Acceptance: "Açıklama yok." = 0 in SURFACE; the `log warn` line describes the log warn switch.

### F2-R2 [sev2] Member join/leave log label — E2-2
- Files: `locales/*.json` (group descriptions)
- Work: on the Invite category description "Üyelerin davetle katılımı buraya yazılır"; on the Role category "Ayrılan üyenin rol dökümü buraya yazılır". (If a new type is wanted, a separate feature card — this card is label honesty.)
- Card size: 1 card (same locale files as F1 — can be merged into the same card).

### F3-R2 [sev3] Category map — E2-3
- Files: `main.py:76-87`, `locales/*.json`
- Work: `"Destek ve İletişim": "help.category_destek"` + the key in 3 languages. Optional: a category↔map parity test.
- Card size: half an hour.

### F4-R2 [sev3] Welcome in the setup status summary — E2-4
- Files: `Commands/administration/setup.py`
- Work: `welcome` into `_SYSTEM_STATUS_ORDER`; a `welcome_settings` predicate in `_fetch_system_status`.
- Card size: ~1 hour.

### F5-R2 [sev3] Small-text bundle (F11 tail) — E2-10, E2-11, E2-12, E2-13 (TR remnant), E2-14, E2-15
- Files: `locales/*.json`, `Commands/leveling.py:830-860` (the remaining-XP computation), `Commands/administration/setup.py` (voice embed fields)
- Work: (a) ticket body button name = the real label; (b) a hint on `special_role_required`; (c) cooldown double `**` de-duplication (the duration_* family); (d) `leveling.rank.usage_line` TR `[@member]`; (e) the remainder on xp_value; (f) the quick/existing fields on the setup voice embed.
- Card size: 1 card, splittable.

### F6-R2 [sev3] Duration language + bracket legend — E2-5
- Files: `locales/*.json` (`cmd.timeout.help`, `mod.usage_timeout_desc`, `help.syntax_format`), (if wanted) `Commands/suggestions.py`/`Commands/leveling.py` usage docstrings
- Work: one sentence in the timeout help text "Panel: `1d2h30m` bileşik · Komut: yalnız dakika"; a syntax legend line ("<> zorunlu [] isteğe bağlı; boş bırakınca seçim/kullanım açılır").
- Card size: 1 card (can merge with F5).

### Harness v3 (NOT a product card — E2-6, E2-7, E2-8, E2-9, E2-18)
1. **Fixture mapping must require the full name.** Remove the first-token
   fallback in `result_example` (`fixtures.py:444-448`); if there is no hand-made
   fixture for a sub-command, do not print the result line **at all**. Priority hand-fixture set:
   `giveaway end` (winner embed), `giveaway list` (list with ids),
   `leaderboard xp`/`voice` (table example: name/rank/points), `wallet` (incl. bank),
   `suggest channel` (channel-set confirmation), `level reward_add` (added
   embed), `kayit liste`/`kayit uyarilar` (list + empty state),
   `timeout untimeout`, `yetki liste` (list embed), `log set` (the real confirmation
   naming the type+channel).
2. **The cog template must have a denylist:** never on `*liste*`, `*list*`, `uyarilar`,
   `history/modlogs`, question-answer/query commands.
   If a template stays, its text should be neutral ("{cmd} çalıştırıldı; sonuç gösterildi" —
   the "kaydedildi" claim only in a mutation fixture).
3. **Panel interiors flow by flow:** add warn (member selection +
   ReasonModal) to `_modpanel_subviews` (`snapshot.py:716,729`); render `ModConfirmView` for each flow
   with its own summary text (so the purge summary is visible).
4. **Command panels:** render the `giveawaypanel` view+modal and the setup Welcome modal
   (the setup sub-views should include not only the dropdown views but
   also the modals).
5. **Closings after clicks:** add the tour done embed and the setup saved/quick_done
   embeds statically at the end of the section as examples.
6. **Choice/describe on the slash line:** `_slash_usage` (`snapshot.py:619-626`)
   should show the values on choosable parameters (`<seviye: read|write>`,
   `<form_turu>` choice names) and a "(boş → panel/kullanım)" note should be attachable
   to Optional fields.
7. **Nested page titles:** second-level toggle pages should start with the fully-qualified
   path (`f.log warn add` exists; the bare `warn add` appearance in the category list is
   acceptable once the F1-R2 keys fix it).

## SCOPE NOTE

Only `docs/night-shift/ux-sim/EVALUATION-R2.md` and the WALKTHROUGH
line were written in this card. Product code/tests/snapshots were not touched; the commit is local, no push.
The R1 regression verdicts, the A/B/C split of the R2 findings and every quote were cross-verified,
line by line in code; the SURFACE counts are from the current snapshot in this tree
(after the merge, `SURFACE-tr.md`: "Açıklama yok." 78, fixtures 372).
