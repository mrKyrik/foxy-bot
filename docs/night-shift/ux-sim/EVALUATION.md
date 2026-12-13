# UX-EVAL — Persona findings verification + FIXLIST (source-accessible evaluator)

Task: verify each of the 5 core (`persona-p1..p5-report.md`) reports against the source code one by one, separate genuine defects (A), mark persona error (B) and snapshot artefacts (C), and produce a FIXLIST ready for fix cards. **There is no product code change in this file; only this evaluation + a WALKTHROUGH line.**

Classes: **A** = genuine defect (wrong/missing/contradictory information on the user surface or a broken flow) · **B** = persona error (the surface was correct) · **C** = snapshot artefact (the generator did not render that surface; not a product defect, a harness v2 note).
Severity: **1** = blocks daily work · **2** = causes friction/misleading, work cannot be completed or is misunderstood · **3** = cosmetic. **There are no severity-1 findings** — none of the core flows is completely broken; but below, 6 root causes pollute many surfaces at sev-2 level.

## METHOD + NUMERICAL SCOPE

- 424 lines containing `description=` under `Commands/` + `core/` were scanned: **91 TR literals, 51 EN literals, 51 catalog keys (`locale_str`/cmd.*), 221 multi-line/other**. That is, ~142 of the literal descriptions are fixed to a single language; whichever is correct, the other language looks wrong.
- `cmd.*.help` keys: TR=EN=DE **110 each**, parity complete (no missing translation) — the problem is key *coverage* and *namespace* (M1/M2 below).
- Decorator `name=` nodes (lower bound; multi-line definitions are undercounted): 249, distinct bare names 156, **bare names with >1 node: 64**.

### Root cause consolidation

**M1 — `cmd.<çıplak-isim>.help` flat namespace + coverage gap.** The help summary `_cmd_help_summary` (`main.py:98-105`) looks up `cmd.{name}.help` only by bare command name; if the key is missing it falls back to `short_doc` (the description literal/docstring). The Discord slash translator `KumihoTranslator` (`main.py:589-614`) also returns `None` for the same missing key → Discord keeps the original literal language. Result: every command without a key appears in the wrong language in one of the two languages, or in only one language. Example missing keys: `cmd.level.help`, `cmd.rank.help`, `cmd.language.help`, `cmd.form.help`, `cmd.set.help`, `cmd.reward_add.help`, `cmd.start.help`, `cmd.end.help` (110 keys / 156 bare names; only 49 bare names covered).

**M2 — Bare-name collisions (parentless key).** Multiple nodes under the same bare name (64 names; `add`×9, `remove`×9, `create`×7…) share the same `cmd.*.help` key. Direct evidence: `cmd.liste.help` is used for both `kayit liste` (`Commands/administration/moderation.py:1832`) and `yetki liste` (`Commands/administration/permissions.py:465`); `cmd.olustur.help` = "Sunucuda yeni bir metin kanalı oluşturur" (channel `olustur`, `moderation.py:1670`) but this same text also appears on the `form olustur` detail page (`Commands/forms.py:1150`); `cmd.leaderboard.help` = "en zengin üyeler" (`Commands/economy.py:2744` `wallet leaderboard`) but the top-level `leaderboard` group (`Commands/leveling.py:1294`) also gets the same summary. There is also a double *top-level* registration in the Registry: `name="leaderboard"` in two separate cogs (one a `wallet` subcommand, one a hybrid group) — see E21.

**M3 — Docstring `.help` bypass.** `send_command_help` (`main.py:461`): if `command.help` is filled, the **docstring as-is** is used instead of the localized summary. `send_group_help` (`main.py:424`) likewise prints the `group.help` docstring raw. Since docstrings are mostly written in English, the category list is TR while the detail page comes out EN (evidence: `Commands/economy.py:1041` TR `description=` + `:1044` EN docstring `"Claims your daily reward."`). The same bypass also leaks internal notes to the user (`Commands/economy.py:1392`, `Commands/fun.py:1062`: "Prefix-only: no new hybrid node…100 global slash limit.").

**M4 — `help.*` TR values untranslated.** In `locales/tr.json`, **21 of 33** `help.*` keys are **identical to EN**: `help.title`, `help.welcome_body`, `help.category_option_description` ("{count} commands in {category}."), `help.no_description`, `help.group_no_description`, `help.footer_hint`, `help.syntax_format` etc. (`main.py:371-372` landing prints these.)

**M5 — Category map incomplete.** `_HELP_CATEGORY_KEYS` (`main.py:76-87`) maps 10 categories; the cog categories are 9, and only **`Destek ve İletişim`** (`Commands/tickets.py:759,766`) is missing from the map (`main.py:90-95` returns the unknown raw) → raw TR category name in EN help.

**M6 — Fixed / loc-less texts in views.** (a) Fixed bilingual or monolingual literal strings: language panel title/body (`Commands/administration/language.py:271,276,278`), `setup.language.*` (5 keys, EN=TR bilingual) and `setup.main.opt_language_*` bilingual even in EN (`locales/en.json`). (b) **`loc`-less view construction**: `TicketSetupView/FormSetupView/ForumSetupView/GiveawaySetupView/LevelSetupView/VoiceSetupView/SuggestionSetupView/LogSetupView/AutoModSetupView` — the `View(self.bot)` pattern in 9 places (`Commands/tickets.py:896`, see E17 for the forms…) and the `_initial_loc(None)` default TR (`Commands/administration/setup.py:14-20`). While the embed body is in the right language, the buttons stay TR. (c) Modpanel button labels are fixed EN literals (`Commands/administration/moderation.py:2473-2541`: "Kick", "Mute/Unmute"…).

## FINDINGS TABLE

| ID | Persona+Task | Class | Sev. | Evidence (code:line + report quote) | Proposed minimal fix (A only) | Files to touch |
|---|---|---|---|---|---|---|
| E1 | P1-6, P2-1, P3-1, P4-3: help opening EN on a TR server | **A** | 2 | `locales/tr.json` `help.title/welcome_body/category_option_description` = EN (21/33 identical). Report: "❓ Interactive Help Center ❓", "16 commands in Gelişim ve Ekonomi", "Welcome! Use the selection box menu…" (`main.py:371-372` prints). Root: M4. | 21 `help.*` TR translations (tr.json only). | `locales/tr.json` |
| E2 | P1-2/3/5, P3-2/6, P5-2/4: EN description on the detail page (list TR) | **A** | 2 | `main.py:461` docstring bypass; `main.py:424` group page. E.g. `economy.py:1044` docstring EN; `leveling.py:866` group docstring EN ("Open the setup panel for admins…"). Report: "`/daily`: Claims your daily reward." / "`f.level`: Open the setup panel…" Root: M3 (+M1). | In `send_command_help/send_group_help`, use the `cmd.*.help`/localized summary first and make the docstring only a keyless fallback; or bind docstrings to translation keys. | `main.py` |
| E3 | P1-4, P4-7, P5-4: `level`/`rank`/`reward_add` single-language description | **A** | 2 | `cmd.level.help`/`cmd.rank.help`/`cmd.reward_add.help` missing (not in the 110-key list). `leveling.py:863` level group `description=` TR literal, `:866` docstring EN — EN shows in TR, and in EN the group summary falls back to the TR literal. `reward_add`: `leveling.py:898` TR literal vs `:905` EN docstring. Root: M1. | Add the missing `cmd.*.help` keys (tr/en/de): level, rank, set, start, end, reward_add, channel etc. | `locales/tr.json`, `locales/en.json`, `locales/de.json` |
| E4a | P3-1, P4-6: warn detail page "warn add/remove No description" | **C** | — | Snapshot draws `warn` as a group page (SURFACE-tr:1587-1592). In code the top-level `warn` is a hybrid command (`moderation.py:1029-1047`, no subcommands); `warn add/remove` are really **log toggles** (`Commands/administration/settings.py:186-194` `log warn add/remove`, `db_settings.py:231-239`)._The snapshot flattens subcommands by bare name._ | Harness v2: show subcommand pages by parent path, or only take top-level commands to detail pages. | `docs/night-shift/ux-sim/snapshot.py` (not a fix card, harness note) |
| E4b | P3-1, P4-6: real `f.help warn` EN docstring in TR | **A** | 3 | `moderation.py:1045` docstring `"Warn a user and record it in the database."` + `main.py:461` bypass. Report quote from the flat warn page in P4-6: "The detailed warn page on its own is unhelpful — 'No comprehensive description provided.'" (that part is an E4a artefact; the flat page shows the EN docstring). | The E2 fix covers this too; additionally shorten the warn docstring / bind it to a translation key. | `main.py`, `Commands/administration/moderation.py` |
| E5 | P4-1, P4-2: language panel + setup language row bilingual in every language | **A** | 2 | Fixed literals: `language.py:271` `"Şu an: …"`, `:276` `"Bir dil seç… / Pick a language…"`, `:278` title `"🌐 Dilin / Your language"`. `setup.language.*` 5 keys and `setup.main.opt_language_*` are bilingual even in EN (EN=TR in en.json). Report P4-1: "🌐 Dilin / Your language", "Şu an: English (tercihin / your preference)…". Root: M6a. (Bilingualism of the language gate *before* the tour is by design — see B3.) | Move these strings to `lang.*`/`setup.language.*` keys, make EN values monolingual; print the panel title/body in the selected language. | `Commands/administration/language.py`, `locales/*.json`, `Commands/administration/setup.py` |
| E6 | P4-2, P2-4: "[internal detail hidden]" lines in the environment | **C** | — | Snapshot scrub: hidden-name list `snapshot.py:335-346`, application `:816-834`. Real EN setup row: `setup.main.opt_automod_label` EN="AutoMod" (en.json). SURFACE-tr:311/400/448 category titles were also scrubbed. | Harness v2: apply the scrub only in code-like context (inside backticks); do not touch render titles/labels. | `docs/night-shift/ux-sim/snapshot.py` (harness note) |
| E7a | P2-1, P4-2: setup sub-views and closing missing | **C** (sub-views) + **A** (no status/closing in the main menu) | 3 (A part) | The 10 systems' sub-views exist in code: `setup.py:2144-2182` (log/ticket/voice/level/form/suggestion/automod/forum/giveaway/language branches). Snapshot renders only the main menu (snapshot STRINGS `panel_setup`). A part: the main menu does not show which system is installed, and there is no global "done" concept (each system is independent). Report P2-1: "kurulumun bittiğini söyleyen kapanış mesajı yok". | Add a system-status summary row (installed/not installed) to the main-menu embed; the sub-views' existing "saved/quick_done" embeds are already there. | `Commands/administration/setup.py` |
| E8 | P2-2, P4-5: log type names are TR tokens, detail "Safely performs…", subcommands "No description." | **A** | 2 | Type keys fixed TR: `settings.py:74-78` `{"mesaj","ses","uyari","ticket","mod","basvuru","davet","sunucu","rol"}` — an EN admin also writes a TR token into the command, no EN alias. Docstring `:72` EN + type list TR. Subcommand summaries: `cmd.set.help` missing → M1 fallback `help.no_description` (itself EN in TR, E1). Report: "`log set` - Sets the channel… (types: mesaj, ses, uyari…)" / "Safely performs the log operation". | Add EN aliases to the `log set` type dictionary (message/voice/warning/…→same column), list both languages in the invalid-type message; add the `cmd.set.help` key. | `Commands/administration/settings.py`, `locales/*.json` |
| E9 | P2-2, P2-7, P4-5: "kaydedildi" confirmation not visible | **C** | — | Confirmation exists in code: `settings.py:88` `logsys.log_set_ok` ("✅ **{type} Log** kanalı başarıyla {channel} olarak ayarlandı."). Snapshot does not run commands. Flow-by-flow table below (Theme 2). | — (harness v2: add fixed result examples to the fixture) | — |
| E10 | P2-3, P3-1, P4-6: **no Warn button** in the modpanel | **A** | 2 | `ModPanelView` has 9 buttons: `moderation.py:2473-2541` (Kick/Ban/Softban/Mute/Unmute/Unban/Purge/Nuke/Lock/Slowmode) — no warn. The panel text says "aşağıdaki butonlardan seçin". The warn command also exists (`:1029`) and there is a result embed (`:1080-1092` `mod.warn_done_*`). Report P3-1: "Uyarı butonu yok… İki kapı da kapalıydı" (command-gate part is an E4a artefact; in reality the command works). | Add a "⚠️ Warn" button to the panel: member-select → `ReasonModal` → existing `_show_confirm`/warn record + `warn_done` embed. Also move button labels to `mod.*` keys (M6c, EN-label problem on the TR panel). | `Commands/administration/moderation.py`, `locales/*.json` |
| E11 | P3-5, P3-6, P3-1: in-panel flows (purge confirmation, timeout modal, result messages) not visible | **C** | — | They exist in code: `_show_confirm` `moderation.py:2037`, `ReasonModal:2225`, `TimeoutModal:2257` (min+reason→summary before confirmation `:2294-2295`), `PurgeModal:2300` (`summary_purge:2326`), results `timeout_done:715`, `purge_done:859`. Snapshot renders only the panel entry. The `/purge` command path runs without confirmation and returns a usage+panel embed when `amount=None` (`:825-834`) — that part is by design, see B2. | — | — |
| E12 | P3-6: timeout duration field's EN name "minutes", unit unclear | **A** | 3 | Usage docstring literal: `moderation.py:635` "`/timeout timeout user:@member minutes:10 reason:reason`". The slash parameter name stays `minutes` in Discord (describe localizes but the parameter *name* cannot be translated — `main.py:586-603`). Report: "süre alanının yanında birim yazmıyor… 'minutes' İngilizce kalmış". | Add a unit note to the docstring usage line ("minutes = dakika"); also write the unit in the slash parameter description (describe is already locale_str). Acceptable limit: the parameter name is fixed. | `Commands/administration/moderation.py` |
| E13 | P3-3, P4-4: permission/cooldown error guides but does not say "who has this permission, how do I get it" | **A** | 3 | Texts are localized but the content is raw: `errors.missing_permissions_body` = "…şu yetki(ler) gerekiyor: {perms}." + help hint; the special-role variant `errors.permission_denied_body` does not even count the role name. E.g. the `kick_members` name is printed with Discord's raw translation. Report P3-3: "bu yetkinin kimde olduğunu… söylemiyor". | Add one line to the error embed: convert the Discord permission name to a readable label (e.g. kick_members→"Üyeleri At") and guide "if this permission belongs to a role, ask your admin". | `locales/*.json`, the error-embed builder (`main.py` error path) |
| E14 | P4-4: cooldown error says `f.help kick` | **B/C** | — | Snapshot error examples were rendered with a single fixture context (kick); in code the hint command is built according to context. No evidence of a genuine defect. | — | — |
| E15 | P2-4: **no custom welcome-message setting surface** | **A** | 2 | Welcome is fixed: `core/onboarding.py:177` `build_welcome_embed` fixed text; channel auto-selected `:268` `pick_welcome_channel`. There is **no** adjustable welcome text/channel key or column (grep: `welcome_channel\\|welcome_message\\|set_welcome` 0 results). Welcome is not among setup's 10 systems (`setup.py:2144-2182`). Not something the snapshot missed — the surface does not exist in the product either. Report P2-4: "Başarısız… Ayar yüzeyine ulaşamadım". | Minimal: a "Karşılama" system in setup — text (default: the current fixed text) + channel selection, with a DB column; `build_welcome_embed` reads the guild setting. | `Commands/administration/setup.py`, `core/onboarding.py`, `core/database.py` (column), `locales/*.json` |
| E16 | P2-5: no ready-made "make deputy" path | **B** | 3 | The surface describes it correctly: the `yetki rol-ekle` command gives role-leading permission (`cmd.rol-ekle.help`), `yetki panel-ekle` is for the web panel (`cmd.panel-ekle.help`). The persona's expected "make moderator in one selection" promise does not exist on the surface. Note: if a new card is requested it can be opened as a feature. | — | — |
| E17 | P4-2, P5-2, P5-6: setup sub-view buttons TR on an EN server | **A** | 2 | View built without `loc`: `Commands/tickets.py:896` `TicketSetupView(self.bot)`; same pattern in 9 places (`automod.py:320`, `forms.py:1078`, `forums.py:412`, `giveaways.py:341`, `leveling.py:895`, `private_voice.py:635`, `suggestions.py:340`, `tickets.py:896`, `settings.py:67`). `_initial_loc(None)` → `"tr"` (`setup.py:14-20`). SURFACE-en:3797-3800: while the embed is EN the buttons are "💾 Kaydet / ✨ Hızlı Kurulum / 📩 Destek Paneli Gönder". Correct-path example: `setup.py:2150` opens with `loc=loc` from the dropdown — only direct command entries are broken. Root: M6b. | Pass the resolved `loc` to the view at the 9 setup points (the function already computes `loc`: e.g. `tickets.py:882`). | the 9 files above |
| E18 | P2-2: ticket text says "Web Dashboard üzerinden yapılandırılır", although there is bot-side setup | **A** | 3 | `ticket.setup_description` (tr/en) directs to the Web Dashboard; but the `/ticket` group command opens `TicketSetupView` with the same embed (`tickets.py:884-896`), and the ticket system is also in the `/setup` menu (`setup.py:2147-2150`). Two doors to the same panel; the description mentions only the web → impression of contradiction. | Update the description: "bu panelden veya Web Dashboard'dan". | `locales/tr.json`, `locales/en.json`, `locales/de.json` |
| E19 | P1-7: market/shop/store/pazar/econpanel many doors | **B** | 3 | All intentional aliases: `economy.py:1357-1358` market alias=[shop, store]; `:1386` econpanel alias=[marketpanel, pazar]. **No double registration** in the Registry — aliases are not separate nodes; help lists them in brackets as `f.[market|shop|store]`. The persona found the door. | — (if wanted, a single "dükkân" umbrella label in the help title; not required) | — |
| E20 | P1-7: internal note in help detail "Prefix-only: no new hybrid node…100 global slash limit." | **A** | 3 | Docstring literal: `economy.py:1392` (econpanel), same pattern `fun.py:1062`. With the `main.py:461` guarantee it reaches the user. Root: M3. | Move these notes from the docstring to a code comment; leave only usage in the user-facing docstring. | `Commands/economy.py`, `Commands/fun.py` |
| E21 | P5-7, P4-7: `leaderboard` three meanings (money / XP / voice) | **A** | 2 | (i) `economy.py:2744-2747` `wallet leaderboard` TR literal "en zengin üyeler" + `cmd.leaderboard.help` same text; (ii) `leveling.py:1294-1305` top-level `leaderboard` group shows only usage on a bare call, the tables are under `xp`/`voice`; (iii) tour: `core/onboarding.py:114` "`/leaderboard`: Sunucunun XP liderlik tablosu." — the bare command does **not** show an XP table. In the category list `cmd.leaderboard.help` (bare name, M2) sticks to the top-level group: SURFACE-en:159,410 "`f.leaderboard`: Lists the richest…". Report P5-7: "aynı komut için üç ayrı açıklama var". | Pull `cmd.leaderboard.help` to the top-level group's meaning ("XP ve ses süresi tabloları: /leaderboard xp|voice"); a separate (parented, E22 fix) key for the wallet subcommand; make the tour line `/leaderboard xp`. | `locales/*.json`, `core/onboarding.py`, `main.py` (M2 fix) |
| E22 | P3-7: `kayit liste` and `yetki liste` same description | **A** | 2 | Single key `cmd.liste.help`="Sunucunun moderasyon işlem geçmişini listeler"; `moderation.py:1832` and `permissions.py:465` both use `name="liste"`; the summary resolves by bare name (`main.py:100-104`). The moderation-history text appears on the permission-list page. Root: M2. | Make summary resolution parented: `cmd.{parent}.{name}.help` first, else `cmd.{name}.help`. Add `cmd.yetki-liste.help`/`cmd.kayit-liste.help` keys. | `main.py`, `locales/*.json` |
| E23 | P5-3: `form olustur` description contradicts "metin kanalı oluşturur" | **A** | 2 | `cmd.olustur.help` (channel) single key; form side `forms.py:1152` EN literal "Creates a new custom form…". Both nodes use `name="olustur"` (`forms.py:1150`, `moderation.py:1670`). The detail page shows the wrong text (SURFACE P5-3 quote). Root: M2+M3. | E22 parented resolution + `cmd.form-olustur.help` key. | `main.py`, `locales/*.json` |
| E24 | P5-3: `form_id`/`form_turu` values missing from the help page | **A** | 3 | Guidance exists in slash `describe` literals but EN-only and only visible in the Discord client: `forms.py:1155-1172` (EN literals + EN `Choice` names). The prefix help page lists only parameter names. Report: "form_id'ye ne yazacağım belli değil, form_turu değerleri yok". | Move parameter descriptions to `locale_str` keys; localize choice names. | `Commands/forms.py`, `locales/*.json` |
| E25 | P5-6: bare `/suggest` sometimes sends a suggestion, sometimes opens a panel | **A** | 3 | Behaviour branches in code: `suggestions.py:330-349` — no text + `manage_guild` → setup panel, no text → usage embed to the member, text present → submission. But the help text (docstring `:323`) does not say this distinction. Report: "aynı komut bazen öneri gönderiyor, bazen panel açıyor". | Add one sentence of distinction to the group help text (the usage embed already exists and is shown to the member — also reflect it on the help page). | `Commands/suggestions.py` (docstring/help), `locales/*.json` |
| E26 | P5-5: `giveaway end [message_id]` brackets give an "optional" impression; id source unclear | **A** | 3 | Signature `message_id: int = None` (`giveaways.py:431-432`) → generated signature `[message_id]`; whereas missing it returns a usage error (`:440-445`). The id source is partly there: the start confirmation prints the id field (`:419`), but help does not explain that the id appears in `list` output (list body around `:580`; no evidence on the help side). | Mark the parameter required, or say in the usage text "numara zorunlu — başlatma mesajındaki 'Mesaj ID' alanından alınır". | `Commands/giveaways.py`, `locales/*.json` |
| E27 | P5-4: `reward_add` EN summary on a TR server; no role-hierarchy warning | **A** (summary) / **B** (warning expectation) | 3 | Summary: `cmd.reward_add.help` missing; TR literal `leveling.py:898` vs EN docstring `:905` — the detail page prints the docstring (M1+M3): P5 "Defines a role reward for a level" + field names TR. Warning: the registration path `:922-931` performs no hierarchy check, there is a success embed — no promise on the surface (B). | Add `cmd.reward_add.help` (with E3). If a hierarchy warning is wanted, a separate feature card. | `locales/*.json` |
| E28 | P5-2: room-setup description EN docstring + two paths (quick/existing channel) distinction unclear | **A** | 3 | `private_voice.py:641-645` EN docstring reaches the detail page (M3); the panel itself labels the two fields (`:630-633` `voice.setup_quick/existing_field_*` localized) — the help text does not summarize this. Report P5-2 quote is verbatim this docstring. | Summarize the docstring: quick setup = category+hub channel; when to bind an existing channel. (`cmd.oda-kurulum.help` exists; the M3 fix resolves it.) | `Commands/private_voice.py` |
| E29 | P1-1: tour has no "next/finish", no closing message | **A** | 3 | `core/onboarding.py:319-324` the category view has only `try_button`+`back_button`; no completion state/tracking, no closing embed builder (no done in the `build_*` list). Report P1-1: "tur bitti mi anlamadım". | A "🎉 Tur tamam" variant on the last category + "sonraki" buttons in categories (no state needed, fixed order). | `core/onboarding.py`, `locales/*.json` |
| E30 | P2-6: tour demo "Bot gecikmesi (canlı): ölçülemiyor" + "Çevrimiçi" contradiction | **C** | — | `core/onboarding.py:235-248`: fake bot `latency=nan` → "ölçülemiyor" branch; a real bot prints a finite value. The status row was already correct (P2-6 completed). | — | — |
| E31 | P4-7 + Theme 6: `[@üye]` placeholder | **A** (core) + **B** (sub-claim) | 3 | The `leveling.py:830` docstring fixes `[@üye]` in both languages; it also appears 2× in SURFACE-en (TR:2 / EN:2). P4's sub-claim "slash biçimi [member] diyor" is **wrong** (B) — both are `[@üye]` on the same line. General pattern: usage docstrings are static literals, they do not generate parameter names by `locale`; most commands conversely fix `@member` (`moderation.py:1047` etc.) → EN notation leaks into TR. | Localize rank usage: a usage line printed with `t()` instead of the docstring, or bind parameter-name generation to locale (at least rank). | `Commands/leveling.py` |
| E32 | P1-1..5, P1-7, P5-1..7 (almost all the "partial"s): no run-result/confirmation-screen examples | **C** | — | Snapshot renders only help/tour/panel-entry/error/language sections (`snapshot.py` STRINGS §1-6); it does not run commands or drive post-modal/select flows. Confirmations exist in code — see the Theme 2 table. P5's finding that "snapshot'ın tamamında başlatıldı/kaydedildi yok" is correct but is not a product finding. | Harness v2 note: add 1 static result-embed example (fixture) per command — removes the "partial" ceiling on persona scores. | `docs/night-shift/ux-sim/snapshot.py`, `fixtures.py` (harness note) |
| E33 | P1-4: "XP" not explained in the tour | **A** | 3 | Tour level texts do not define XP (`core/onboarding.py` category entries; no explanation in the `tour.*` keys). | One sentence in the level category intro: "XP = sohbet ettikçe biriken puan". | `core/onboarding.py`, `locales/*.json` |
| E34 | P4-3: category name "Destek ve İletişim" raw TR in EN help | **A** | 3 | Category `tickets.py:759` TR literal; not in `_HELP_CATEGORY_KEYS` (`main.py:76-87`); no `help.category_destek` key. Root: M5. | Map entry `"Destek ve İletişim": "help.category_destek"` + key in 3 languages. | `main.py`, `locales/*.json` |
| E35 | P1-6: tour row small on page 2 of help | **B** | — | The row exists on the surface and the persona found it: SURFACE-tr "`f.[tur|yardim-panel|rehber|baslangic]`: Yeni üyeler için…", `cmd.tur.help` localized. | — | — |
| E36 | P2-3 (completed): panel entry and buttons listed correctly | — (verification) | — | Snapshot panel entry matches code verbatim: `moderation.py:2473-2541` 9 buttons. The missing Warn is in E10. | — | — |

### Persona errors (B) — evidence summary
- **B1 (E35/P1-1 discovery):** the tour command is in help; the persona found it, only on page 2.
- **B2 (E11/P3-5):** unconfirmed purge on the command path is by design; the panel path is confirmed and the panel entry text says so ("Yıkıcı işlemler onay aşamasından geçer"). The persona could not see the panel confirmation text outside the snapshot (C side E11).
- **B3 (E5/P1-1):** the pre-tour language gate (`core/onboarding.py:413-455`) is the screen *before* a selection is made; being bilingual is intentional. The defect is in the language panel *after* the selection (E5).
- **B4 (E14/P4-4):** the `kick` name in the cooldown hint is a fixture-context artefact.
- **B5 (E16/P2-5, E27 warning part, E19/P1-7):** expectations that cannot count as "missing" because the surface promises nothing.

## THEME ANSWERS

### Theme 1 — Description localization gaps: NUMBERS
- `description=` literals (Commands+core, 424 lines): **91 TR, 51 EN**, 51 catalog keys, the rest multi-line. Every literal description looks wrong in the other language (via the M1/M3 mechanisms).
- `cmd.*.help`: 110 keys × 3 languages, **parity complete, no translation errors/missing**; the gap is only *coverage* (49 of 156 bare names covered; the rest literal fallback).
- `help.*`: in TR **21/33 keys identical to EN** (E1).
- `setup.*`: EN=TR **12/285** (5 of them `setup.language.*` + 2 `setup.main.opt_language_*` bilingual; the rest language-neutral).
- `logsys.*`: 1/83 identical (healthy). Concrete examples — language panel bilingual fixed (E5), setup language row bilingual (E5), help category Destek raw TR (E34), log type names TR tokens (E8), ticket buttons TR in a `loc`-less view (E17), `öneripanel` TR single sentence leaking into the EN list: no `cmd.oneripanel.help` key, the command's TR literal leaks into the EN list (P4-3 quote; M1 family, goes into the E3 fix).

### Theme 2 — "Kaydedildi/bitti" confirmation: flow by flow
| Flow | Does the confirmation exist in code? | Evidence |
|---|---|---|
| Log channel selection (`log set`) | **Yes** | `settings.py:88` `logsys.log_set_ok` — C because snapshot does not run it (E9) |
| Giving a warning | **Yes** | `moderation.py:1080-1092` `mod.warn_done_title/body` + fields |
| Warning history empty/ filled | **Yes** | `_warns_embed` `moderation.py:1094-1127` (`warns_empty` / list) |
| Suggestion channel setting | **Yes** | `suggestions.py:465-473` `channel_set_*` success embed |
| Level role reward (`reward_add`) | **Yes** | `leveling.py:927-931` `leveling.reward.added_*` |
| Giveaway start/end | **Yes** | `giveaways.py:411-423` started (id field `:419`), `:465-473` end_done |
| Ticket panel send / quick setup / custom setup | **Yes** | `tickets.py:934-941` panel_sent; `setup.ticket.saved_*/quick_done_*` (setup.py flow) |
| Setup general closing | Exists per title, **no general summary** | Every subsystem prints its own saved/quick_done embed; no system-status summary in the main menu (E7a-A) |
| Purge (panel) | **Yes** (pre-confirmation + result) | `PurgeModal:2300` → `summary_purge:2326` → `_show_confirm:2037`; result `purge_done:859`. The command path runs directly (`:825-834` amount-less usage+panel) |
| Timeout (panel) | **Yes** | `TimeoutModal:2257` → summary `:2294` → confirmation; result `timeout_done:715` |
| Kayit (`kayit uyarilar` without member) | **Yes** (member-selecting usage) | `moderation.py:1171-1181` usage embed + `MemberSelectView` — the persona's "boş bırakırsam ne olur" uncertainty is resolved here but the help page does not say it (small A3 note; E2 family) |
| Form creation | **Yes** | success embed around `forms.py:1279` (creation result) |
| Tour completed | **No** | E29 |

Result: in almost all flows the personas flagged, a confirmation embed **exists in code**; the absence is only snapshot-render scope (E32). What is genuinely missing: the tour closing (E29) and the setup main-menu status summary (E7a).

### Theme 3 — Panel interiors
- **Modpanel:** all 9 buttons exist in code (`moderation.py:2473-2541`); **no Warn** — this is a genuine gap (E10, A/2), not a snapshot artefact. All post-button flows (select→modal→confirm→result) exist in code (E11).
- **Setup sub-views:** the 10 systems' views are in code (`setup.py:2144-2182`); the absence is the snapshot's (E7a-C).

### Theme 4 — Conflicting/repeated descriptions + registry
- **shop/market/store/pazar/econpanel:** not double registration, intentional aliases (`economy.py:1357-1358,1386`). B/3 (E19).
- **leaderboard three meanings:** genuine (E21, A/2) — top-level group + `wallet` subcommand share the same bare name; `cmd.leaderboard.help` money text sticks to the top-level group (M2); the tour line presents the bare command as an XP table.
- **kayit liste vs yetki liste same description:** genuine (E22, A/2) — single `cmd.liste.help` key, two `liste` nodes.
- **form oluştur contradiction:** genuine (E23, A/2) — single `cmd.olustur.help` (channel text), two `olustur` nodes.
- Registry duality: apart from alias multiplicity, the only genuine collision is **`leaderboard`** (two cogs, one top-level one subcommand — on Discord the top-level `/leaderboard` is the leveling group; prefix `f.leaderboard` ambiguity depends on cog loading order). The 64 bare-name multiplicities measure M2's scope; not all print wrong text to the user, but since summary/translation resolution is parentless, every one is a candidate.

### Theme 5 — P2-4 welcome: welcome-message setup surface
The product has its own welcome message (`core/onboarding.py:177` fixed embed, `:268` automatic channel selection) but **there is no customizable text/channel setting**: welcome is not among setup's 10 systems, and no column/key is found for welcome. I.e. P2-4's "Başarısız" is not a snapshot artefact but a **genuine surface gap** (E15, A/2). The "[iç ayrıntı gizlendi] — Yeni üye karşılama olayları" line visible in the snapshot, on the other hand, is a scrub artefact (E6) and does not point to a setting that does not exist.

### Theme 6 — `[@üye]` placeholder
Usage lines are **static literals; there is no parameter-name generation by locale.** Evidence: `leveling.py:830` `[@üye]` in both languages (SURFACE-tr:2, SURFACE-en:2). In the opposite direction most commands fix `@member` (`moderation.py:300,366,369,523,635…`) — EN notation appears on the TR surface. P4's claim that the slash form is `[member]` is wrong (B); the core finding (TR parameter name in EN) is genuine (E31, sev3).

## SCOPE NOTE / VERIFICATION
- In this card only `docs/night-shift/ux-sim/EVALUATION.md` was written and one entry was added to `docs/night-shift/WALKTHROUGH.md`; product code/tests/snapshot were not touched.
- The numbers come from a one-off scan (method above); the decorator count is a lower bound (multi-line definitions undercounted).
- Persona quotes match SURFACE verbatim; every finding was cross-verified against its counterpart in code.

## FIXLIST (grouped by file, splittable into parallel fix cards — severity ordered)

Each item can be a separate card; non-overlapping files are parallel. `locales/*.json` is a shared file — if multiple cards touch locales at the same time, key merging is done by the integrator.

### F1 [sev2] Make help summary resolution parented + separate conflicting keys — E21, E22, E23
- Files: `main.py` (`_cmd_help_summary` + `KumihoTranslator`), `locales/*.json`
- Work: `cmd.{parent}.{name}.help` first, else `cmd.{name}.help`. New keys: `cmd.kayit-liste.help`, `cmd.yetki-liste.help`, `cmd.form-olustur.help`, `cmd.wallet-leaderboard.help`; the existing `cmd.leaderboard.help` is left to the top-level group and its text fixed.
- Estimate: ~0.5 day.

### F2 [sev2] Remove the docstring `.help` bypass — E2, E4b, E20, E28
- Files: `main.py` (`send_command_help:461`, `send_group_help:424`); internal notes to a comment line in `Commands/economy.py:1392`, `Commands/fun.py:1062`.
- Work: localized summary first, docstring only a fallback for keyless commands. (Same file as F1 — a combined card is recommended.)
- Estimate: ~0.25 day.

### F3 [sev2] `help.*` TR translations (21 keys) — E1
- Files: `locales/tr.json` (only)
- Work: title, welcome_body, category_option_description, no/group_no_description, footer_hint, syntax_format, command_footer, group_footer, select_placeholder, prev/next/page, shortcut_aliases, available_subcommands, group_signature, category_commands_description, owner_only_category, only_owner_can_interact, no_category_description, no_summary.
- Estimate: ~1 hour.

### F4 [sev2] Missing `cmd.*.help` keys — E3, E8 (partly)
- Files: `locales/*.json` (3 languages)
- Work: level, rank, language, form, set, reward_add, reward_remove, giveaway start/end/list, suggest channel, oneripanel etc. — ~25 keys from user-visible nodes left to fallback.
- Estimate: ~0.5 day.

### F5 [sev2] Warn button on the modpanel + localize button labels — E10
- Files: `Commands/administration/moderation.py`, `locales/*.json`
- Work: Warn button (member-select → `ReasonModal` pattern → existing record + `warn_done` embed); the 9 button labels to `mod.panel_btn_*` keys.
- Estimate: ~0.5 day.

### F6 [sev2] Pass `loc` in view constructions (9 points) — E17
- Files: `Commands/tickets.py:896`, `Commands/administration/settings.py:67`, `Commands/automod.py:320`, `Commands/forms.py:1078`, `Commands/forums.py:412`, `Commands/giveaways.py:341`, `Commands/leveling.py:895`, `Commands/private_voice.py:635`, `Commands/suggestions.py:340`
- Work: pass the already-computed `loc` to the view at each point.
- Estimate: ~1 hour + spot test.

### F7 [sev2] Make the language panel + setup language strings monolingual — E5
- Files: `Commands/administration/language.py`, `Commands/administration/setup.py`, `locales/*.json`
- Work: move the fixed strings at `language.py:271,276,278` to keys; make EN values of `setup.language.*` and `setup.main.opt_language_*` monolingual.
- Estimate: ~0.25 day.

### F8 [sev2] EN aliases for log types + `cmd.set.help` — E8
- Files: `Commands/administration/settings.py`, `locales/*.json`
- Work: message/voice/warning/application/invite/server/role aliases (same columns) in the `types` dictionary; the invalid-type message lists them in the user's language.
- Estimate: ~1 hour.

### F9 [sev2] Customizable welcome message — E15 (feature card)
- Files: `Commands/administration/setup.py`, `core/onboarding.py`, `core/database.py`, `locales/*.json`
- Work: an 11th "Karşılama" system in setup (text + channel; default the current fixed text/auto channel); `build_welcome_embed`/`pick_welcome_channel` read the guild setting.
- Estimate: ~1 day.

### F10 [sev3] Category map + tour fixes — E34, E21 (tour), E29, E33
- Files: `main.py`, `core/onboarding.py`, `locales/*.json`
- Work: `help.category_destek` + map entry; tour `/leaderboard` → `/leaderboard xp`; last-category "tur tamam" variant + "sonraki" button (fixed order); XP explanation in the level category.
- Estimate: ~0.5 day.

### F11 [sev3] Small text fixes — E13, E18, E24, E25, E26, E31
- Files: `Commands/forms.py` (describes to `locale_str`), `Commands/suggestions.py` (bare-command distinction), `Commands/giveaways.py` (end requirement + id in list), `Commands/leveling.py:830` (localize rank usage), `locales/*.json` (readable label for the permission error, `ticket.setup_description` update), error path `main.py`.
- Estimate: ~0.5 day (can also be split into partial cards).

### F12 [sev3] System-status summary on the setup main menu — E7a
- Files: `Commands/administration/setup.py`
- Work: an installed/not-installed mark per system in the main-menu embed.
- Estimate: ~0.25 day.

### Harness v2 notes (NOT product fixes — E4a, E6, E9, E11, E30, E32)
1. Distinguish subcommand detail pages by parent path (do not mistake the `log warn` toggle group for top-level `warn`).
2. Scrub only inside backticks/code context; do not touch titles/labels.
3. 1 static result-embed fixture per command — the main cause of the persona "partial" ceiling.
4. Render in-panel flows (button→modal→confirmation) at least for modpanel+setup sub-views, or state in the section that it is "entry only".
5. Start the fake bot's latency finite.
6. Do not bind error examples to a single fixture command.
