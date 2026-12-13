# UX-EVAL-R3 — Round 3 verification + early-end decision + FIXLIST-R3

Task: verify the 5 persona R3 reports (`persona-p1..p5-report-r3.md`) and the R2 fix round
(F1-R2..F6-R2 + Harness v3) against the source code; **no product code was changed**
(no touching beyond this file + the WALKTHROUGH line). `git merge main` was done first
(the STATE.md conflict was resolved preserving both sides).

Classes: **A** = real defect · **B** = persona misconception (surface is correct/honest) ·
**C** = snapshot artifact (harness fixture/render gap; not a product defect).
Severity: **1** blocks · **2** chafes/misleads (the job cannot be completed or is misunderstood) ·
**3** cosmetic.

## EARLY-END DECISION (result first)

**The criterion is not met — NO early end.** Class A: **sev-1 = 0, sev-2 = 3**
(E3-1 subcommand signature trimming, E3-2 wrong `rage set` summary, E3-3 missing role
hierarchy check + silent grant error). Since the criterion is "sev-1 = 0 AND
sev-2 = 0", the loop does not close; it is recommended to run FIXLIST-R3's F1/F2/F3 sev-2 cards
and then a short re-run of only the affected tasks with snapshot v4.
The time gate (14 Dec 12:00 ship) also stands separately; this decision concerns the quality criterion.

The R2 fixes are largely real: F1/F3/F4/F5/F6 are **FIXED** in product code, F2
**PARTIAL** (E3-6). The cause of the score jumps (P3 9/14→13/14, P5 %43→%93, P4 4/8→7/8,
P1 9/14→12/14) was verified in code; the remaining ceiling is no longer fixture errors
but a narrow group of real help-surface defects + C-class fixture gaps.

## NUMERICAL SUMMARY

- In SURFACE-tr/en, "Açıklama yok."/"No description." = **0** (F1-R2 confirmation).
- The "işlemi uygulandı ve #mod-log kanalına kaydedildi" template = **0** (E2-7 gone);
  instead the neutral "`{cmd}` çalıştırıldı; sonuç gösterildi" = 82 (tr) / 83 (en).
- "Örnek sonuç (statik fixture)" = **151** lines (full-name matched).
- `cmd.*.help` keys TR=EN=DE **207 each**, the log/db subset 68 (both branches);
  `cmd.*.help` whose TR value is identical to EN = **0**.
- Signature trimming: in SURFACE-en the `f.channel` signature appears alone on 3 pages, `f.set` on 2 pages
  (E3-1); the root cause was reproduced with a live bot object (below).
- R3 scores: P1 12/14 (R1 8, R2 9) · P2 repeat set 7/10 (R2 5/10; the total table
  cannot be fully verified because the report tail is truncated, §5) · P3 13/14 (R1 8, R2 9;
  repeat set 4/10→5/10→**9/10**) · P4 repeat set 7/8 (R1 3/8, R2 4/8) · P5 13/14
  (R1/R2 6/14).

---

## 1) R2 FIX REGRESSION (F1-R2..F6-R2)

| Item | Status | Evidence (file:line) |
|---|---|---|
| F1-R2 log/db descriptions | **FIXED** | `cmd.log-*.help` + `cmd.db-*.help` exist in all three languages (e.g. `cmd.log-mod-channel.help`, `cmd.db-voice-join.help`, `cmd.log-warn.help` — TR/EN/DE). The grandparent resolution is correct: `main.py:112-124` `_cmd_grandparent_name`, candidate generation `main.py:127-141` first `cmd.{grandparent}-{parent}-{name}.help`, then parented (`.`/`-`), last bare — `log warn` no longer falls to bare `cmd.warn.help` (a separate `cmd.log-warn.help` exists). SURFACE-tr/en "Açıklama yok." = 0. Residual bare-fallback risk in E3-2 (`rage set`). |
| F2-R2 entrance/exit log label | **PARTIAL** | The role side is complete: `setup.log.opt_role_desc` = "Kullanıcı rol alma/verme logları. Ayrılan üyenin rol dökümü buraya yazılır" (`locales/tr.json:1501`). The invite side is narrow: `setup.log.opt_invite_desc` = "…Üyelerin davetle katılımı buraya yazılır" (`tr.json:1497`) — yet **all** joins (even when no invite is found) are written to the same invite channel (`Events/invites.py:129-149`, the `else` branch logs `joined_no_invite_text` but still sends the embed to `log_channel`). Joining without an invite stayed unlabeled → E3-6. |
| F3-R2 category map | **FIXED** | `main.py:85` `"Destek ve İletişim": "help.category_destek"`; key `tr.json:576` / en / de. In the EN surface "Destek ve İletişim" = 0, "Support & Contact" = 6. **Parity test exists**: `tests/test_i18n_surfaces.py:255-272` pins that all cog `category` literals are in the map + that every map key resolves in 3 languages; support test `:245-253`. |
| F4-R2 setup Welcome status | **FIXED** | `welcome` was added to `_SYSTEM_STATUS_ORDER` (`Commands/administration/setup.py:2010`); `_fetch_system_status` produces a predicate from the `welcome_settings` row (`setup.py:2178-2180`). Status summary 11/11 (P2-1/P4-2 confirmation). |
| F5-R2 small bundle | **FIXED** (product; fixture staleness E3-12) | (a) The ticket body button name was pulled to the current label: `ticket.setup_description` (tr/en "…**Destek Paneli Gönder**/**Send Support Panel**…") = `setup.ticket.send_panel_btn` (`tr.json:1615`, printing site `setup.py:575`). (b) `special_role_required` gained a hint sentence (`tr.json:28`). (c) Cooldown double `**`: `duration_seconds` is now `{count} saniye` (`tr.json:128`), the single bolding comes from the `cooldown_body` wrapping. (d) `leveling.rank.usage_line` TR = `{prefix}rank [@member]` (`tr.json:1778`). (e) Remaining XP: the product code computes it (`Commands/leveling.py:854` `remaining=max(needed-xp,0)`; `xp_value` `tr.json:1779` "…{remaining} kaldı") — **but the static rank fixture is stale** → E3-12/C. (f) Setup voice embed fields: `setup.py:2548-2556` embeds the quick/current fields. |
| F6-R2 duration language + syntax legend | **FIXED** (with one excess → E3-9) | `cmd.timeout.help` = "…Panel: `1d2h30m` bileşik · Komut: yalnız dakika." (tr, 3 languages); `mod.usage_timeout_desc` is the same sentence. Legend: `help.syntax_legend` (`tr.json:567`) + the live help prints it (`main.py:542`). Residual: while the legend says "boş bırakınca panel açılır", `/pay` and `/market buy` with no arguments give an **error** embed (`economy.py:2492-2502`, `:1416-1424`) → E3-9/sev3. |

Summary: **FIXED 5 · PARTIAL 1 (F2-R2).**

---

## 2) HARNESS V3 VERIFICATION

| Check | Result | Evidence |
|---|---|---|
| Did the first-token fallback go away? | **Yes** | `fixtures.py:536-563` `result_example`: only a fully qualified name matches; a multi-word name without a fixture gets `[]` (no line printed); the cog template only with a single-word name + not denylisted + neutral text. Denylist `fixtures.py:478-520`. |
| Did the wrong-match examples go away? | **Yes** | `giveaway end` now gets the winner embed (`fixtures.py:287`); `leaderboard xp/voice` its own table (`:290-291`); there is no longer the same line for every `wallet *` — "alex Bakiyesi" appears **once** in SURFACE-tr (`:259` only on the `wallet` key). The "kaydedildi" pattern is 0 (above). |
| Are panel interiors rendered? | **Yes, all four** | Warn form: `warn` added to `_modpanel_subviews` + `ReasonModal("warn")` (`snapshot.py:795,807`); SURFACE-tr "Warn - alex" = 1. Giveaway panel: `_giveawaypanel_subviews` view+modal+confirm (`snapshot.py:987-1044`). Welcome modal: `WelcomeMessageModal` in the setup subview (`snapshot.py:966-978`). Purge confirmation: flow-by-flow confirm summary (`snapshot.py:~830`, "toplu silinecek" SURFACE-tr = 1). Round closure (`snapshot.py:617-619`) and post-setup-registration examples (9 panels, SURFACE-tr "Kayıt sonrası örnek" = 9) also exist. |
| Remaining fixture gaps | C list §4 | `form olustur` closure, subcommand results, stale rank fixture, generic detail fixtures, alias-page fixture difference, ModUndoView, AutoMod saved example, ping offline branch, channel_store contamination. |

---

## 3) R3 FINDINGS

| ID | Persona+Task | Class | Sev. | Evidence (code:line + quote) | Minimal fix | Files |
|---|---|---|---|---|---|---|
| E3-1 | P4-5/P4-2, P2-2, P1-NV2: `f.log mod channel` → signature "f.channel", `f.log set` → "f.set", `market buy` → "f.buy" | **A** | **2** | Root cause verified with a live repro: `MyHelp` (`main.py:357-366`) does not turn off `show_parameter_descriptions`; discord.py `DefaultHelpCommand.get_command_signature` with this flag on returns **only** `clean_prefix + command.name` (drops the parent chain). `send_command_help` prints the signature from here (`main.py:540-543`); the title is also bare `command.name` (`main.py:536`). Repro: the bot was loaded and `get_command_signature(bot.get_command('log mod channel'))` was called → while the parent chain (`log mod`) is intact, the output was `f.channel`. SURFACE-en:3056,3150. If the user copies this signature they go to the wrong command (`set`/`channel` exist in multiple groups). | Set `show_parameter_descriptions=False` in `MyHelp.__init__` (the signature then prints the full path + parameters) or override `get_command_signature` with `qualified_name`; also write the full path in the detail title. | `main.py` (+test) |
| E3-2 | P4-5 residual note: the `rage set` page prints log-channel text, the slash usage is member points | **A** | **2** | There is no `cmd.rage-set.help` for `rage set`; candidate generation (`main.py:137-141`) falls to bare `cmd.set.help`, and that key holds **log set**'s text (`tr.json:787`: "Belirtilen log türünün kanalını ayarlar (türler: …)"). The real command sets member rage points (`Commands/fun.py:671-685`). The contradiction at SURFACE-en:3713-3720 stands as-is. The F1-R2 fix for `log warn` skipped this sibling. | Add `cmd.rage-set.help` ×3 languages; consider using the bare fallback only for top-level commands (stop falling to bare when a parent exists in candidate generation). | `locales/*.json`, if needed `main.py:127-141` |
| E3-3 | P5-4: no hierarchy warning for a role the bot cannot grant | **A** | **2** | Verified: `top_role` check in `leveling.py` = **0**. Both registration paths INSERT without checks: the command (`leveling.py:900-933`, only a level None/negative check) and the modal (`leveling.py:1669`). At grant time the `add_roles` error is only a `log.warning` (`leveling.py:740-746`) — the user is never notified; the registration confirmation ("Rol Ödülü Tanımlandı") claims success even if the role is above the bot. Counterexample: economy perk purchase checks the role hierarchy (`economy.py:766`). | In `reward_add` (on both paths), if the role `position >= bot.top_role`, warn/error before registering; on a grant error, at least one user-visible note (log channel message). | `Commands/leveling.py`, `locales/*.json` |
| E3-4 | P5-7/P1: TR-surface sub-summaries for `leaderboard xp/voice` in EN; `wallet profile` description in EN | **A** | 3 | `cmd.leaderboard-xp.help`/`cmd.leaderboard-voice.help`/`cmd.wallet-profile.help` do **not** exist in any of the three languages (only `cmd.leaderboard.help` + `cmd.wallet-leaderboard.help` exist); they fall back to the summary docstring: "Show the XP leaderboard." (`leveling.py:1314`), "Show the voice-time leaderboard." (`:1341`), "Shows your economy profile." (`economy.py:2699`). | Add the three keys ×3 languages (F4-R3 bundle). | `locales/*.json` |
| E3-5 | P1-NV1/NV2 + P5-V2: `hedef_roller` and `market buy esya` ID format given without an example | **A** | 3 | The product expects IDs: form `re.findall(r'\d+', hedef_roller)` (`forms.py:1221`), buy `esya in SHOP_ITEMS` keys are IDs (`economy.py:1416`, slash autocomplete `_ac_shop_item` exists but not in prefix). The describes give no example: `forms.create.param_hedef_roller` = "…rol ID'leri (virgülle ayrılmış, en fazla 5)" (`tr.json:2568`); `economy.param_buy_item` = "Satın alınacak eşya" (`tr.json:2101`). | Add an example ID to both describes ("ör. 123456789012345678"). | `locales/*.json` |
| E3-6 | P2-2: joining without an invite is still unlabeled | **A** | 3 | F2-R2 residual (§1): the invite label only says "davetle katılımı" (`tr.json:1497`); in reality joining without an invite is also written to the same channel (`Events/invites.py:129-149`). The exit side is complete (`tr.json:1501` + `Events/members.py:104-117`). | Make `opt_invite_desc`'s sentence "Üyelerin katılımı (davetli veya davetsiz) buraya yazılır". | `locales/*.json` |
| E3-7 | P2-1 small: the `f.setup` line is dotless ASCII "yonetim/acar" | **A** | 3 | `cmd.setup.help` TR = "Sunucu kurulum ve yonetim panelini acar." (`tr.json:696`) — the neighbouring `cmd.sync-roles.help` on the same line is also ASCII. | Pull the TR texts into proper Turkish (two lines). | `locales/tr.json` |
| E3-8 | P3-1 remaining-3: mixed label language in the warn flow ("Warn - alex", "`warn` işlemi") | **A** | 3 | On the product side the action token passes through raw: modal title `action.capitalize()` (`moderation.py:2241`, key `mod.modal_reason_title` = "{action} - {member}", `tr.json:2349`), confirmation summary `action=self.action` (`moderation.py:2253`, `mod.summary_action_reason` `tr.json:2469`). While the TR-panel button is "Uyar", the title/summary print the EN token. (The snapshot's flow titles also use the raw action — a harness label, secondary.) | A localized label per action (e.g. `mod.action_label_warn`) or use the TR action name in the summary/title. | `Commands/administration/moderation.py`, `locales/*.json` |
| E3-9 | P1-5(b): the legend says "boş bırakınca panel açılır"; `/pay [kullanici] [miktar]` errors when empty; P3 remaining-4, same note | **A** | 3 | The legend is absolute: `help.syntax_legend` (`tr.json:567`). `/pay` empty gives a usage **error** embed (`economy.py:2492-2502`), it does not open a panel; the same pattern in `market buy` (`economy.py:1416-1424`). Correct for commands that open panels, misleading for those that error. | Soften the legend: "boş bırakınca seçim/kullanım açılır **ya da kullanım gösterilir**" (3 languages) or add a panel branch to pay/buy (a feature — the text is the minimal option). | `locales/*.json` |
| E3-10 | P2-1/P4-2: no global setup closure; the status summary does not flip | **B** (+C) | 3 | The product design is independent per system; there is no global "setup complete" screen, and the status summary gives the answer (`setup.py:2178+` now 11/11). The summary always showing the initial state is the snapshot's FakeDB initial state (C side); the product code prints ✅ on the status row if installed (`setup.py:2189+`). The surface does not promise a global closure. | None (a feature if wanted: a "next system" chain). Harness: render an installed-state example (§4). | — |
| E3-11 | P1-5(a) pay confirmation step; P3-7 "bu hafta" filter; P3 panel history button; P2-5 ready-made "sorumlu yap" | **B** | 3 | None of the four is promised on the surface: `/pay` transfers directly + a success embed (`economy.py:2538-2545`, including the remaining-balance field); `kayit liste` takes only `user`+`limit` (`moderation.py:1841-1858`, no date parameter); ModPanelView has 10 buttons, no history button (`moderation.py:2450-2459`) — history is in the `kayit liste` command, with no date filter; the permission paths are documented (`rol-ekle` per command / `panel-ekle` web). The E2-16 verdict stands as-is. | None (separate cards if the features are wanted). | — |
| E3-12 | P1-4/V-2: no remaining XP in the rank example ("XP 320/500"); P1-NV1/NV2 no subcommand results; P5-3 no `form olustur` closure | **C** | 3 | All three **exist** in product code, absent/stale in fixtures: remaining XP — the product prints it at `leveling.py:854` but the fixture is still the old one (`fixtures.py:265` "XP 320/500", no remainder). Subcommands (`wallet deposit`, `market buy`) — no multi-word fixture key, so `[]` by policy (`fixtures.py:555-556`): the wrong copy went away, the correct result never arrived. `form olustur` — the product closure embed exists (`forms.created_title/body` `tr.json:1358-1359`; `forms.create.success_body` `:2577`) but there is no key in `RESULT_EXAMPLES` → the page has no results. | Harness v4 fixture set (§4): pull the rank fixture to the current text; add hand fixtures for `form olustur`, `wallet deposit`, `market buy`. | harness only |
| E3-13 | P5-1/P5-2: `giveawaypanel`/`room-setup` detail pages are generic fixtures; P3-2/P3-7 alias pages have different fixtures | **C** | 3 | These keys do not exist in `RESULT_EXAMPLES`; because they are single-word, the neutral cog template is printed (`fixtures.py:559-563`, e.g. "`giveawaypanel` çalıştırıldı; sonuç gösterildi."). The tasks were completed with the Section 4 panel screens but the user reaching them from the detail page is left with the generic line. Alias: `f.warns` and `f.kayit uyarilar` share **the same body** (`warns_prefix` → `self.warns`, `moderation.py:1815-1819`) but their fixture keys are separate (`fixtures.py:248` vs `:297`) → two different examples are rendered; the product is consistent, the surface fixture diverges. `f.modlogs` follows the same pattern (`:254` generic vs `:296` concrete). | Harness v4: give these keys the same closure fixture as in Section 4; share the canonical fixture on alias pages. | harness only |
| E3-14 | P3 remaining-6: the "Geri Al" screen is absent from the inner flows | **C** | 3 | It exists in code: `ModUndoView` (`moderation.py:2158-2176`, button label `mod.btn_undo`); its places of use are the ends of ban/timeout/slowmode/clearwarn (`:449-451`, `:726-728`, `:983-985`, `:1270-1272`). The confirmation text says "sonrası **Geri Al** seçeneği sunulacak" but the snapshot's `_modpanel_subviews` does not render ModUndoView (not in the import list, `snapshot.py:774-782`). The code snapshot misses it; the product does what it promises. | Harness v4: a ModUndoView example in `_modpanel_subviews` (summary + buttons). | harness only |
| E3-15 | P4-2(b): no post-registration example in the AutoMod subview | **C** | 3 | The product closure exists: `setup.py:1806-1817` (title `setup.automod.saved_title` + composite body `saved_body_base` + conditional rows). The snapshot's `_setup_saved_example_rows` looks for the exact `saved_body` key (`snapshot.py:890-891`); automod only has `saved_body_base` → no example is printed (one of the 9 panels is missing for this reason). | Harness v4: a `saved_body_base`(+dummy fill) branch for automod. | harness only |
| E3-16 | P2-V1: the ping "ölçülemiyor" text is absent in v3 | **C** | 3 | The product text did not change: `utils.latency_unmeasured` = "ölçülemiyor" (`tr.json:2858`), places of use `utils.py:384-385,498-499`; the tour demo is the same (`core/onboarding.py:333-340`). The v3 absence is a harness narrowing: `pin_fake_latency` always pins the bot latency to `0.042` (`fixtures.py:208-220`, call `snapshot.py:457`) — the offline branch can no longer be rendered. | Harness v4: render the latency-unmeasured branch separately (a second tour example without the pin, or a static line). | harness only |
| E3-17 | P4 remaining-4: in the EN surface, under "Giveaway panel entry" a TR ticket panel comes first | **C** | 3 | Harness contamination: `render_callback` reads `channel_store.sent` without clearing it (`snapshot.py:1064-1070`); clearing happens only before the ticket render (`:1133`). Because the same fake server is reused across locales, the ticket panel from the TR run is printed as the first screen under the giveaway heading in the EN run. The product EN panel is correct (`panel_ticket` EN entry is separate, P4-2V confirmed). | Harness v4: `channel_store.sent.clear()` at the start of every `render_callback`. | harness only |
| E3-18 | P1-V1: daily "Yarın tekrar gelin!" vs the 37-second cooldown contradiction | **B/C** | 3 | Both are separate real texts read side by side: the success text "…Yarın tekrar uğrayın." (`tr.json:1925`, correct for a 24h cooldown); the 37s general-cooldown error example (errors-section fixture). Not a contradiction on the same screen; the persona ran two static examples back to back. The **** bolding is fixed (F5-R2 confirmation). | None. | — |
| E3-19 | P2 R3 report tail truncated | **C** (process) | 3 | `persona-p2-report-r3.md` ends with the literal "...[truncated 8180 chars]"; V1 is half, V2 (channel-only variation) and the score table are missing. The 5 repeat tasks + the reason V1 got stuck exist and were used; the P2 total score was therefore given over the repeat set in the table. Not a product finding. | Have the missing tail completed from the persona card (optional, for the score table). | report |

### Theme answers (briefly)

- **Signature trimming:** A product defect (E3-1). The parent chain is intact on the object;
  the trimming comes from `DefaultHelpCommand.get_command_signature`'s
  `show_parameter_descriptions` flag (`main.py:360-366` does not turn the flag
  off). The snapshot renders correctly — the live bot prints the same trimmed signature.
  This is not "the snapshot misses it": the repro was taken with a live bot object.
- **`f.warns` vs `f.kayit uyarilar`:** Same job, same body (E3-13). The two pages exist separately because
  they are two separate command registrations (legacy shim `moderation.py:1815-1819`);
  the content difference comes only from the fixture keys.
  Product consistency is complete, fixture consistency is not → C.
- **The "Geri Al" screen:** It exists in code (`ModUndoView`), the snapshot does not render it → C (E3-14).
- **Role hierarchy warning:** Really absent — both at registration time and at grant time
  (E3-3). Beyond the silent `log.warning` there is never any user notification.
- **`form olustur` closure + `hedef_roller` format:** The closure product text exists,
  the fixture key does not → C (E3-12). The ID format is numeric on the product side (`\d+`)
  but the describe gives no example → A sev3 (E3-5).
- **Ping "ölçülemiyor":** The product text is in place (`tr.json:2858`); harness's v3
  42ms pin removed it → C (E3-16).
- **Remaining XP / pay confirmation / leaderboard summary language:** Remaining XP exists in the product,
  the fixture is stale → C. Pay confirmation does not exist in the product design → B. The EN remaining of the leaderboard sub-summaries is a real key gap → A sev3 (E3-4).

## 4) ROOT CAUSES

- **K1 — Help signature flag.** F1-R2 fixed the summary keys but the detail
  page's signature line (`main.py:542`) is still in discord.py's default bare
  `{name}` behaviour; every page under a two-level group prints a parentless signature.
  The summary-correct/signature-wrong combination produces, for P4, the friction "I found the path, I can't write the command".
- **K2 — The bare fallback is still circulating.** The grandparent candidate was added but
  the last link of the candidate chain, bare `cmd.{name}.help` (`main.py:140-141`), can still
  bind any `set` subcommand to the log-set text. The `rage-set`
  key was never opened; in the same family the `leaderboard-xp/voice` and `wallet-profile`
  keys were also never opened (the docstring fallback prints EN).
- **K3 — Harness v3's "no example instead of a wrong example" policy is right but
  incomplete.** Wherever no hand fixture was written for multi-word commands the page
  stayed without results (`form olustur`, `wallet deposit`, `market buy`); single-word
  panel commands (`giveawaypanel`, `room-setup`) fell to the neutral template; alias
  pages do not share the canonical fixture. The policy protected the product, the surface still
  cannot show some closures.
- **K4 — Snapshot render state variability.** Because `channel_store.sent` is not
  cleared across locales the EN surface inherited a TR panel (E3-17);
  the latency pin completely shut off the offline branch (E3-16); the `_setup_saved_example_rows`
  key-pair assumption missed the AutoMod composite body (E3-15).

## 5) SCORE SUMMARY (persona R1/R2/R3)

| Persona | R1 | R2 | R3 | Note |
|---|---|---|---|---|
| P1 Acemi Üye | 8/14 | 9/14 | **12/14** | Repeat: P1-1/3/7 Completed; the remaining partial = E3-12 (C) + E3-9 (A3) |
| P2 Sunucu Sahibi | 7/14* | repeat 5/10 | repeat **7/10** | *The R1 total is from the task table (2C/3P/2F); the R3 total table's report tail is truncated (E3-19) — repeat set: P2-4/P2-7 Completed |
| P3 Moderatör | 8/14 | 9/14 | **13/14** | Repeat set 4/10→5/10→9/10; the only partial P3-7 = E3-11 (B) |
| P4 English Admin | repeat 3/8 | repeat 4/8 | repeat **7/8** | P4-2 partial = E3-10 (B); did not block on the E3-1/E3-2 routes |
| P5 Etkinlik Yöneticisi | 6/14 (%43) | 6/14 (%43) | **13/14 (%93)** | The only partial P5-3 = E3-12 (C) + E3-5 (A3) |

Trend: all four personas rose monotonically; the R3 jump came from fixture/panel-interior
fixes (verified in code). Distribution of the remaining partial points:
C-class fixture gaps (E3-12/13) > B-class non-product promises (E3-10/11)
> A sev3 texts; the A sev2s (E3-1/2/3) did not block the persona tasks but
block closure by the criterion.

## 6) FIXLIST-R3 (grouped by file; splittable into parallel cards)

### F1-R3 [sev2] Subcommand help signature — E3-1
- Files: `main.py` (MyHelp), test `tests/test_i18n_surfaces.py` (signature pin)
- Work: with `show_parameter_descriptions=False` or a `get_command_signature` override,
  the fully qualified path (`f.log mod channel`); the detail title also in the full path.
- Card size: half an hour. Acceptance: parented signatures on subcommand pages in SURFACE.

### F2-R3 [sev2] Bare-fallback collision + missing parent keys — E3-2 (+E3-4 sev3 part)
- Files: `locales/tr.json`, `locales/en.json`, `locales/de.json`; (if needed `main.py:127-141`)
- Work: `cmd.rage-set.help` ×3; in the same card the sev3 keys: `cmd.leaderboard-xp.help`,
  `cmd.leaderboard-voice.help`, `cmd.wallet-profile.help` ×3. Preferably try the bare candidate
  only on parentless commands (root prevention).
- Card size: 1 card. Acceptance: the `rage set` page describes rage points; the TR `leaderboard xp`
  summary is Turkish.

### F3-R3 [sev2] Role hierarchy check — E3-3
- Files: `Commands/leveling.py`, `locales/*.json`
- Work: on both registration paths (command `:900-933`, modal `:1655-1680`), if the role is above the bot role,
  error/warn before registering; a user-visible trace on a grant error.
- Card size: 1 card. Acceptance: a warning before registration when a role the bot cannot grant is chosen.

### F4-R3 [sev3] Small text bundle — E3-5, E3-6, E3-7, E3-8, E3-9
- Files: `locales/*.json`, `Commands/administration/moderation.py` (E3-8)
- Work: (a) an ID example in the `hedef_roller` + `param_buy_item` describes; (b) the invite
  label also covers joining without an invite; (c) `cmd.setup.help`/`cmd.sync-roles.help`
  proper Turkish; (d) modpanel action-label localization (modal title +
  confirmation summary); (e) softening the syntax-legend wording to "panel or usage".
- Card size: 1 card, splittable.

### Harness v4 (NOT a product card — E3-12..E3-17)
1. `channel_store.sent` should be cleared at the start of every render (`snapshot.py:1064`).
2. Hand-fixture set: `form olustur` (created closure), `wallet deposit`,
   `market buy`, `giveawaypanel`, `room-setup`; the rank fixture should be pulled to the current remaining-XP
   text (`fixtures.py:265`).
3. Alias pages should share the canonical fixture (`warns`≡`kayit uyarilar`,
   `modlogs`≡`kayit liste`).
4. A ModUndoView example in `_modpanel_subviews`; an AutoMod `saved_body_base` composite branch in `_setup_saved_example_rows`;
   a separate render of the latency-unmeasured branch.

## SCOPE NOTE

Only `docs/night-shift/ux-sim/EVALUATION-R3.md` and the WALKTHROUGH
line were written in this card. Product code/tests/snapshot were untouched; the commit is local, no push.
The signature-trimming root cause was verified by reproducing it with a live bot object
(`get_command_signature` output `f.channel`); the SURFACE counts are from the current v3 snapshot in this tree.
