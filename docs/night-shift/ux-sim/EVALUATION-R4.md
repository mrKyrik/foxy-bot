# UX-EVAL-R4 — Tour 4 validation + early-finish/closure decision + FIXLIST-R4

Task: verify the 5 persona R4 reports (`persona-p1..p5-report-r4.md`) and the R3 fix round
(F1-R3..F4-R3 + Harness v4) against the source code; **no product code was changed**
(no touches outside this file + the WALKTHROUGH line). `git merge main` was done first
(the STATE.md conflict was resolved preserving both sides).

Classes: **A** = real defect · **B** = persona misconception (the surface is correct/honest) ·
**C** = snapshot artifact (harness fixture/render shortfall; not a product defect).
Severity: **1** blocks · **2** chafes/misleads (the job cannot be completed or is misunderstood) ·
**3** cosmetic.

## EARLY-FINISH DECISION (result first)

**Criterion not met — NO early finish.** Class A: **sev-1 = 0, sev-2 = 2**
(E4-1 `form sil` wrong summary — the bare `cmd.sil.help` collision continues;
E4-2 leveling `reward_add` etc. parameter descriptions printing in Turkish on the EN surface).
Since the criterion is "sev-1 = 0 AND sev-2 = 0", the loop does not close;
running FIXLIST-R4's F1/F2 sev-2 cards and a short re-run of only the affected tasks with snapshot v5 is recommended.

The R3 fixes are largely real: F1-R3 signature and F4-R3 bundle in product code
**FIXED**, F3-R3 role hierarchy on the product side **FIXED** (its invisibility on the surface is
C — E4-19), F2-R3 bare-fallback examples were cut but **the mechanism remains** →
**PARTIAL** (E4-1 evidence). Harness v4 removed the first-token fallback and the hand fixtures belong to
the right command; however it prints the modpanel confirmation flags inverted relative to the product (E4-21/C).

## NUMERICAL SUMMARY

- Full-signature examples in SURFACE-tr: `f.log mod channel <state>` = 1,
  `f.giveaway end <message_id>` = 1, `f.market buy [esya]` = 1;
  truncated `f.channel` signature = 0 (F1-R3 confirmation).
- F2-R3 keys exist in three languages: `cmd.rage-set.help`,
  `cmd.leaderboard-xp.help`, `cmd.leaderboard-voice.help`,
  `cmd.wallet-profile.help` (with their tr/en/de counterparts one-to-one).
- `form sil` still prints the wrong summary: SURFACE-tr:2056
  "Belirtilen metin kanalını kalıcı olarak siler" (= bare `cmd.sil.help`).
- R4 scores: P1 13/14 (R1 8, R2 9, R3 12) · P2 6/10 on the 5 items run
  (P2-1/P2-2/P2-5 partial for four rounds; no failures with the carried-over items) ·
  P3 4/6 on the 3 jobs run (repeat set R3 9/10; P3-7 again 1/2) ·
  P4 repeat set 5/6 (same as R3, rationale narrowed) · P5 main tasks
  14/14 100% (R1/R2 43%, R3 93%).

---

## 1) R3 FIX REGRESSION (F1-R3..F4-R3 + HARNESS V4)

| Item | Status | Evidence (file:line) |
|---|---|---|
| F1-R3 signature | **FIXED** | `main.py:374-380` `MyHelp.__init__` now passes `show_parameter_descriptions=False` (rationale comment `:374-378`); thus `HelpCommand.get_command_signature` prints the full parent chain + parameters. The snapshot drives the real `MyHelp` class (`snapshot.py:513`), i.e. the fix works on the render path too, not only on paper. SURFACE-tr: `f.log mod channel <state>` full path (1), `f.giveaway end <message_id>` (1), `f.market buy [esya]` (1); truncated `f.channel`/`f.set` signature 0. All four of P2/P3/P4/P5 confirmed with quotes. |
| F2-R3 bare-fallback | **PARTIAL** | Examples fixed: `cmd.rage-set.help` = "Bir üyenin rage puanını belirtilen değere ayarlar." (3 languages), `cmd.leaderboard-xp.help`/`cmd.leaderboard-voice.help` Turkish sub-summaries (P5-7 confirmation), `cmd.wallet-profile.help` present — all three in tr/en/de. **But the mechanism is the same:** candidate generation tries bare even when a parent exists (`main.py:150-154`: grandparent → parented → bare); protection depends only on "does a parented key exist". In `form sil` there is no parented key (`cmd.form-sil.help`/`cmd.form.sil.help`), so bare `cmd.sil.help` (text channel deletion) is printed → E4-1/sev2. So F2-R3 saved three commands, not the class. |
| F3-R3 role hierarchy | **FIXED** (product; surface C) | The audit helper `_role_above_bot` (`Commands/leveling.py:116-129`). Both recording paths audit: command path `leveling.py:956-967` (before saving, `leveling.reward.above_bot_title/body` error embed + `log.warning` trace), modal path `leveling.py:1708-1717` (`leveling.modal.reward_role_above_bot_msg`). The silent failure at grant time is gone: if `add_roles` fails, `log.warning` (`:758-762`) **and** a user-visible notification (`:763-773`, `leveling.reward.grant_failed_msg`). Despite this, "hiyerarşi" has 0 hits in SURFACE — the snapshot does not render the error branch → E4-19/C. |
| F4-R3 small bundle | **FIXED** | (a) `hedef_roller` example: `forms.create.param_hedef_roller` = "…rol ID'leri (virgülle ayrılmış, en fazla 5; ör. 123456789012345678)" (3 languages). (b) Invite label: `setup.log.opt_invite_desc` = "…Üyelerin katılımı (davetli veya davetsiz) buraya yazılır" (F2-R2's invite half closed; the role half continues partially at E4-6). (c) `cmd.setup.help` TR = "Sunucu kurulum ve yönetim panelini açar."; `cmd.sync-roles.help` TR = "Kullanıcı rollerini veritabanıyla senkronize eder." (the ASCII friction is gone, P2-1 confirmation). (d) Modpanel action label: `mod.action_label_warn` = "Uyarı" (+kick/ban/softban siblings); `_mod_action_label` (`Commands/administration/moderation.py:2234-2237`) uses it in the title (`:2254`) — the panel form is now "**Uyarı - alex**" (P3 confirmation). (e) Syntax legend: `help.syntax_legend` in three languages + prints on the detail page (`main.py:561`); the text was already softened ("açılabilir ya da kullanım gösterilir") — its residue is E4-9/sev3. |
| Harness v4 | **PARTIAL** | First-token fallback removed: `result_example` matches only the FULLY qualified name, returns `[]` for multi-word names without a fixture (`fixtures.py:580-600`). Hand fixtures belong to the right command: `fixtures.py:321` `form olustur` closing, `:322` `wallet deposit`, `:323` `market buy`, `:325` `room-setup` (P1 NV-1/NV-2, P5 P5-3 confirmations). Panel interiors are rendered: `_modpanel_subviews` member selection + modals + flow-by-flow confirmations + undo screen (`snapshot.py:785-922`), giveaway panel interiors (`snapshot.py:1059+`). **New defect:** the `irreversible` flags in the `_flows` list are inverted relative to the product (`snapshot.py:858-868` vs `moderation.py:2269,332,424`) → E4-21/C. Plus the hierarchy error branch and some sub-command fixtures are still missing (E4-19/20/22). |

Summary: **FIXED 3 (F1, F3-product, F4) · PARTIAL 2 (F2, Harness v4).** F2-R2's role
side also continues partially (E4-6).

---

## 2) R4 FINDINGS

### A — real defect, sev-2 (blocking early finish)

| ID | Persona+Task | Evidence | Minimal fix | Files |
|---|---|---|---|---|
| E4-1 | P5 remaining-2: `form sil` page says "metin kanalını kalıcı olarak siler" | **A sev-2.** Root cause is the same bare-fallback as F2-R3, recurring in a new command: for `form sil` (`Commands/forms.py:1294-1296`) there is no parented key (`cmd.form-sil.help`/`cmd.form.sil.help` undefined in all three languages); candidate generation falls to bare (`main.py:150-154`) and bare `cmd.sil.help` = "Belirtilen metin kanalını kalıcı olarak siler" (tr) — this is the key of the text-channel deletion command. SURFACE-tr:2054-2056 prints it verbatim. The user may give up deleting their form or may be steered to the wrong command (same class/severity as E3-2 `rage set`). The same page also has no example result (the missing-fixture side is C). | Add `cmd.form-sil.help` ×3 languages ("Bir formu ve sorularını veritabanından siler"); as defense, evaluate a rule in candidate generation: when a parent exists, skip bare only if the key is defined in another top-level command. | `locales/*.json`, if needed `main.py:140-154` |
| E4-2 | P4-7R: `level reward_add` parameter descriptions in Turkish on the EN surface | **A sev-2.** Root cause: `@app_commands.describe(level="Ödülün verileceği seviye", role="Seviyede verilecek rol")` is a fixed Turkish string (`Commands/leveling.py:935`) — not a `locale_str` key. The same pattern exists in siblings: `reward_remove` (`:982`), multiplier commands (`:1037`, `:1065`). On the EN page the example result is EN ("Role Reward Set") but the two fields to fill are explained only in TR (SURFACE-en:2918-2919). An EN-only admin cannot fill the fields with zero knowledge. | Move the four describes to `locale_str` keys + add the keys in 3 languages (e.g. `leveling.reward.param_level/param_role`). | `Commands/leveling.py`, `locales/*.json` |

### A — real defect, sev-3

| ID | Persona+Task | Evidence | Minimal fix | Files |
|---|---|---|---|---|
| E4-3 | P5 remaining-3/6: `f.form_create` shortcut page generic+EN; `form mesaj` summary EN | **A sev-3.** Two separate gaps: (a) for `form mesaj` there is no parented key (`cmd.form-mesaj.help` undefined) and no bare counterpart either → the summary falls back to the EN docstring (`Commands/forms.py:1351-1352` "Posts the form trigger message…"), SURFACE-tr:2015 verbatim. (b) The shortcuts (`form_create`/`form_delete`/`form_send_message`, `forms.py:1428-1475`) have fixed EN descriptions + are parentless, so there are no `cmd.*.help` keys either; detail fixtures are the generic cog template (`fixtures.py:488` "form çalıştırıldı; sonuç gösterildi", SURFACE-tr:2077/2091/2105). The main page (`form olustur`) is fixed; the same command's shortcut page is EN+jen
...[truncated 12128 chars]
