# EVALUATION-EMU-R2 — Source-code verification of EMU-R2 persona findings

Scope: `emu-runs/persona-p{1,2,3,4,5}-report-r2.md` (+ P1/P3 `transcript-r2`)
verified against the post-`git merge main` tree. **No product, test or emulator
code was changed; this report is from the outputs alone.**

Classes: **A** = genuine product defect · **B** = emulator fixture/engine gap
(product correct, environment missing something) · **C** = persona/product-design
decision (surface behaves as designed). Severity: **1** blocks a scenario ·
**2** chafes/misleads · **3** cosmetic.

## Summary counts

| Class | sev-1 | sev-2 | sev-3 | Note |
|---|---|---|---|---|
| A (product) | 0 | 2 | 3 | R2-02 (silent panel failures), R2-04 (tour cooldown TR) are the sev-2 |
| B (emulator) | 1 | 2 | 2 | R2-01 alone blocks the whole P5 money path in the emulator |
| C (decision) | 0 | 0 | 1 | EMU-24 `filter_commands` hiding stands (R2-10) |

Headline: the R1 presentation fixes hold in R2 (DM spam, double errors,
help localization, tour text — see §3). What remains is one harness schema
gap that makes *every* first-touch economy read crash in the emulator
(R2-01), one real product gap it exposed (panel callbacks fail silently,
R2-02), the still-ungranted moderator fixture (R2-03), and the hardcoded
Turkish tour-cooldown text (R2-04).

---

## 1) Findings table

| ID | Persona + scenario | Class | Sev | Evidence (file:line) | Minimal fix |
|---|---|---|---|---|---|
| R2-01 | P5/G3+G4: `btn_balance` and `econconfirm:confirm` → transcript `act hatasi -> KeyError('wallet')`, inventory empty; `daily`/`wallet`/`pay` → single generic "Bir şeyler ters gitti" | **B** | 1 | Panel handlers read the economy row correctly: `Commands/economy.py:455` `eco["wallet"]` (balance), `:595/:600` `eco["wallet"]` (buy insufficient/ok), command paths `:849,1046,2501`. Real `DBRow` (`core/database.py:7-20`) is built from cursor columns; the real `economy` table carries `wallet`/`bank` with defaults (mirrored at `tests/test_db_execute_rowcount_contract.py:195-201`) — `_ensure_economy` (`economy.py:512-517`) inserts only `(user_id, guild_id)` and relies on those defaults. FakeDB instead lazily creates the table from the INSERT column list alone (`docs/night-shift/ux-sim/fixtures.py:84-90,176-181`), so `SELECT *` (`economy.py:525-530`) returns a `FakeRow` with no `wallet` key (`fixtures.py:55-65`) and the first read before any wallet-touching UPDATE raises `KeyError`. The HE-2 rowcount contract itself is fine (`fixtures.py:285-306` returns `ExecuteResult`). | Harness (FIX-R2-B1): column-defaults registry in FakeDB (`economy{wallet,bank,padlock_active}=0`, …) applied at lazy table creation. Pin: emu test p5 `f.pazar → btn_balance` renders a balance and a confirm lands in inventory. |
| R2-02 | P5/G3 silent button deaths; same shape in P2/G7 `open_ticket_btn` | **A** | 2 | No view in the product defines `on_error` (grep: zero hits in `Commands/`, `core/`, `main.py`); discord.py's default `View.on_error` only logs. Economy callbacks `defer(ephemeral=True)` first (`economy.py:313,453`), so on a real Discord exception the user gets **no message at all** — exactly the emulator's silence, minus the transcript line. Worse, `EconConfirmView.confirm` claims the view before executing (`economy.py:318-321` `self._done = True`), so a retry on the same panel only answers "already used". | Product (FIX-R2-A2): `on_error` on `EconPanelView`/`EconConfirmView` (and `TicketOpenView`, `tickets.py:680`) that sends one ephemeral generic-error followup; do not claim `_done` before the execute succeeds, or reset it in `on_error`. Test: callback raising → user-visible error embed, panel reusable. |
| R2-03 | P3: `f.modpanel`/`f.purge`/`f.warn`/`f.modlogs`/`f.kayit …` all single "Yetki reddedildi" | **B** (+design) | 2 | Product gate is `kumiho_check("owner")` (`moderation.py:812` purge, `:1034` warn, `:1174` kayit, `:1964` modlogs, `:1978` modpanel). `core/checks.py:126-187`: passes for bot owner / guild owner / `administrator` / DB special role (`:157-171`, role ids in `command_permissions.allowed_roles`); **`moderate_members`/`manage_messages` are never consulted**. Fixture p3 is the `moderator` template with mod perms but no administrator (`fixtures.py:400-414`, mapped at `emu/engine.py:50`), and FakeDB has no `command_permissions` seed → wall. Answers to the task questions in §2.2. | Harness (FIX-R2-B2): seed `command_permissions` rows granting role `4002` (Moderator) at session open — the product's own panel-grant path — **not** administrator. Keep an ungranted-moderator negative pin. |
| R2-04 | P4/S2: DM tour cooldown in English session is TR "…**10.0 saniye**…", repeated retries always show 10.0, advice points at a panel that is not in DM | **A** (text) + ambiguous (count) | 2 | `Commands/onboarding.py:82-88`: `cog_command_error` builds a hardcoded Turkish f-string; no locale resolution (the `tur` command itself resolves at `:56-68`). There is no `tour.cooldown_*` key in any locale (the `tour` namespace has 78 keys ×4). On the count: discord.py 2.7.1 `Cooldown.update_rate_limit` does **not** re-arm `_window` on rate-limited calls (verified locally), so `retry_after` counts down in real time; the constant 10.0 in the transcript is consistent with rapid successive acts + `:.1f` rounding, and the persona's 11 s sleep is not corroborated by the fake-clock transcript (`emu/engine.py:84-86` ticks 1 s/act). Treat "always re-arms" as unproven; the TR text and the DM-inappropriate "panel zaten açık kaldıysa" advice are proven. | Product (FIX-R2-A1): `tour.cooldown_body` key ×4, resolved like `tur()`; format remaining seconds as `ceil` int; drop/branch the panel-open advice in DM. Pin test with controlled time asserting the second message shows a smaller number. |
| R2-05 | P2: task premise "3× yetkiniz yok" — **not what R2 shows** | **B** | 2 | R2 P2 guild turns contain **zero** "yetkiniz yok" (report `persona-p2-report-r2.md:16,41,64`; the only denial is the 1× DM `f.modpanel`, correct DM-branch behaviour, `core/checks.py:120-124`). The 3 silent act-errors are: 2× `logsetup:quick_setup`/`ticketsetup:quick_setup` → `AttributeError: 'FakeGuild' object has no attribute 'create_category'` (`setup.py:431,623` call `guild.create_category`; `FakeGuild` at `fixtures.py:365-383` has no create methods), and 1× `open_ticket_btn` → `KeyError('ticket_counter')` (`tickets.py:752` unguarded subscript, unlike the guarded siblings at `:724,737`; real table has the column with default 0, FakeDB lazy table does not — same root as R2-01). Owner fixture itself is correct now (p2→kurucu, `engine.py:50`, `owner_id=1001`, administrator). | Harness (FIX-R2-B1/B3): FakeDB defaults registry (R2-01 card) + `FakeGuild.create_category/create_text_channel/create_voice_channel` returning fake objects appended to `guild.channels`. Optional product hardening: `settings.get("ticket_counter") or 0` at `tickets.py:752`. |
| R2-06 | P2/P3: DM denial says "sadece bot sahibi", guild denial names admins/special roles — same command, contradictory steering | **A** | 3 | DM branch of `evaluate_kumiho_permissions` raises `errors.owner_only` (`core/checks.py:120-124`; text `locales/tr.json:27`), guild fallback raises `errors.admin_or_special_role_required` (`core/checks.py:185-187`; `locales/tr.json:32`). In DM there is no guild, so "bot owner only" is technically the branch taken — but it misleads a moderator who *could* be granted. | Product (FIX-R2-A3): DM owner-default denial uses a DM-specific key ("guild'de yönetici/özel rol gerekir") ×4. |
| R2-07 | P1/G13 + P3/S5: suggestion "Dene" button → `act hatasi -> AttributeError("'FakeMessage' object has no attribute 'delete'")` | **B** | 3 | Product `try_again` calls `suggestion_msg.delete()` catching only `discord.HTTPException` (`main.py:1444,1460-1463`) — correct on real Discord. Emulator `FakeMessage` (`emu/fakes.py:14-33`) defines `edit` but no `delete` (the `delete` at `fakes.py:221` belongs to the other message class), and `interaction.message` is a `FakeMessage` (`fakes.py:94`, `engine.py:1120`). | Harness (FIX-R2-B4): add `delete()` to `FakeMessage`. No product change. |
| R2-08 | P1/G10: `f.userinfo`/`f.banner` first call → generic error, then a cooldown wall that never lifts in-session | **B** | 3 | `userinfo` reads `member.status/.activity/.created_at/.joined_at/.color` (`Commands/utils.py:314-318,340`); `FakeMember` (`fixtures.py:332-344`) has none of these → `AttributeError` → single generic embed. The cooldown (1/5 s, `utils.py:297`) is consumed by the failed call before the callback runs, and emulator time advances 1 s/act (`engine.py:84-86`), so retries keep hitting it — the "never lifts" part is clock-model illusion, the first-error part is the missing fake attributes. Real members carry all attributes. | Harness (FIX-R2-B4): give `FakeMember` `status/activity/created_at/joined_at/color/banner`. No product change. |
| R2-09 | P3/A32-33: `f.help kayit liste` / `f.help kayit uyari-sil` return the flat group page; leaf syntax invisible | **A** | 3 | `send_group_help` lists leaf names only (`main.py:709-750`, esp. `:734`); R2 observed both leaf-help attempts returning the identical group page (`persona-p3-report-r2.md:50,88`). The undo leaf (`kayit uyari-sil`, `moderation.py:1229-1236`) is exactly the surface a zero-knowledge user needs. | Product (FIX-R2-A4): leaf help path renders `send_command_help` for a fully-resolved subcommand, or group page includes one-line leaf syntax. |
| R2-10 | P3: modpanel/purge/warn absent from the help category list | **C** | 3 | R1 EMU-24 decision still holds mechanically: `MyHelp.__init__` (`main.py:559-571`) does not override `verify_checks`, so `filter_commands` (`main.py:650,690`) hides commands the caller cannot run — by discord.py design. With the R2-03 grant fixture, a granted moderator *would* see them, matching real Discord. | No change unless product wants a "yetki gerekir" badge entry (R1 optional note stands). |

## 2) Targeted verifications

### 2.1 P5 economy panel (task item 1)

Root chain, end to end: `EconPanelView.btn_balance` → `get_economy`
(`economy.py:525-530`) → `_ensure_economy` INSERT with only id columns
(`:512-517`) → in the emulator the lazy table has only those columns
(`fixtures.py:176-181`) → `eco["wallet"]` at `economy.py:455` raises
`KeyError('wallet')`. Confirm path is identical via `execute_buy`
(`:584,595,600` — the pre-update snapshot `eco` lacks `wallet`, and both
the insufficient and ok branches subscript it). It is **not** a
`data['wallet']` vs `eco['wallet']` mix-up: every handler reads the key
the real schema guarantees. On real Discord the panel would work;
the silence on failure is the product part (R2-02).

### 2.2 P3 moderator wall (task item 2)

(a) **Yes** — a real Discord moderator with `moderate_members` +
`manage_messages` but no administrator flag and no panel-granted special
role hits the identical wall (`core/checks.py:135,181-187`). The product
deliberately does not map Discord mod permissions to its owner-default
gate; the intended grant path is the panel/DB special role
(`checks.py:157-171`, managed by `Commands/administration/permissions.py:398-416`).

(b) Give the fixture the **DB special-role grant**, not administrator:
seed `command_permissions(guild_id=3001, command_name=<root>, is_enabled=1,
allowed_roles='[4002]')` for `modpanel, purge, warn, kayit, modlogs` at
session open (root key via `core/checks.py:192-205`). Granting
`administrator` would break the persona: it passes *every* owner-default
gate (`checks.py:181-182`) including setup panels a moderator must never
reach, and makes the commands appear in help for the wrong reason. Keep
the current ungranted moderator as the negative case.

(c) EMU-24/C stands (R2-10). Note the asymmetry is now consistent:
once granted (b), `filter_commands` shows the commands — the list is
trustworthy in both states.

### 2.3 P4 tour cooldown (task item 3)

Proven product part: hardcoded TR at `Commands/onboarding.py:85-87`, no
key in any of the 4 locales, no locale resolution in the error handler
(contrast `tur()` at `:56-68`). Unproven part: "re-arms every retry" —
see R2-04. Minimal fix is the key ×4 + resolved locale + `ceil` seconds
+ DM-appropriate advice; add a pin with monkeypatched time proving the
countdown decreases.

### 2.4 P2 remaining denials (task item 4)

Premise correction (R2-05): R2 P2 has no guild "yetkiniz yok" left — the
owner fixture works (HE-1 pin `tests/test_ux_emulator.py:191-201` in the
merged tree asserts p2 owner+administrator). The 3 remaining failures
are silent act-errors: 2× quick-setup `create_category` (harness
`FakeGuild` gap) and 1× ticket-open `ticket_counter` (FakeDB lazy-schema
gap, same root as R2-01). The single DM denial is correct product
behaviour with a misleading text (R2-06).

### 2.5 R1 carried items (task item 5) — see §3 closure table.

### 2.6 DM pins (task item 6)

Both pins exist on the merged tree and assert the *single-message*
behaviour, not just absence of the old titles:
`test_dm_help_works_session_alive_and_spam_free`
(`tests/test_ux_emulator.py:281-294`, asserts `titles == [help landing]`)
and `test_dm_daily_pinned` (`:316-324`, asserts `== ["Sunucu Gerekli"]`).
Plus `test_dm_guild_only_rank_pinned` (`:306-313`). **No extra DM pin is
needed**; R2 P1-S1/P4-S2 live results match these pins exactly. If
FIX-R2-A3 changes DM denial wording, update pins in the same card.

## 3) R1 closure table

| R1 item | R2 verdict | Evidence |
|---|---|---|
| EMU-01/02 DM spam + double error (FIX-EMU-A2) | **KAPANDI** (verified live R2, pinned §2.6) | P1 step 26/38, P4 S2-2/3, P5 DM steps: exactly 1 message each; root fix at `economy.py:626-642` side-effect-free `cog_check`. |
| EMU-03 help not-found EN (FIX-EMU-A3) | **KAPANDI** | P3 A25/26, P5 step 40 TR not-found; overrides at `main.py:612-628`. |
| EMU-04 panel refusal text (FIX-EMU-A4) | **KAPANDI** for command gates; panel-view remnant → R2-02 | Single denial embeds now name who-class (`command_errors` path); setup-view bare text no longer observed for authorized personas. |
| EMU-09 tour closing exaggerates | **KAPANDI** | Neutral text `locales/en.json:614` ("That's the tour for now…"), `core/onboarding.py:272,487`; P4 G1 step 5 + P1 step 9 observed neutral close. |
| EMU-14 ❓ Yardım button label/behaviour | **KAPANDI** by relabel | Button now says "❓ Örnek kullanım" and does exactly that (`core/command_errors.py:103-142`); P3/P4 "loop" notes are the honest label working as designed. |
| EMU-15 help detail permission line | **KAPANDI** | `_command_permission_line` wired at `main.py:761-765`; P3 A3 / P4 Y4-5 detail pages show the lock line live. |
| EMU-16 language double line + DE/FR buttons | **KAPANDI (code)**; R2 live-clicked TR/EN only | Single-line confirmation `language.py:387-390,410-414` (P2 steps 23/25, P4 G12 live-verified both directions); `SUPPORTED=("tr","en","de","fr")` (`:35`) with `lang_de`/`lang_fr` buttons built at `:299-309`. DE/FR click-through remains unverified live — add to R3 script, not a defect. |
| EMU-20 `cmd.ticket.help` missing | **KAPANDI** | Key present ×4 (verified programmatically: tr/en/de/fr all carry `cmd.ticket.help`); P2 step 12 / P5 G7 live TR help. |
| EMU-22 discoverability (tour mentions Geçmiş/Geri Al/dönem) | **KAPANDI (text)**; flow reachability → R2-03 fixture | Tour entries now promise all three (`core/onboarding.py:140-145`, `locales/tr.json:655-664`); P3 A11 observed the new copy. Operating them still needs the R2-03 grant. |
| EMU-07 rowcount contract (FIX-EMU-A1) | **KAPANDI** (but see R2-01) | `core/database.py:43-58` `ExecuteResult`; FakeDB mirrors it (`fixtures.py:285-306`). R2 economy failures are the *schema-defaults* gap, not rowcount. |

## 4) FIXLIST-R2 (file-grouped parallel cards)

### Product cards

**FIX-R2-A1 — Tour cooldown localization (A/sev-2)**
- Files: `Commands/onboarding.py:82-88`; `locales/{tr,en,de,fr}.json`
  (`tour.cooldown_body` ×4, new namespace next to existing 78 `tour.*` keys);
  test: cooldown pin with controlled time (EN session → EN text, number decreases).
- Acceptance: EN DM retry renders English; seconds = remaining (ceil), never
  a fresh constant; DM text does not point at a guild panel.

**FIX-R2-A2 — Panel callback `on_error` (A/sev-2)**
- Files: `Commands/economy.py` (`EconPanelView:414`, `EconConfirmView:279`);
  `Commands/tickets.py` (`TicketOpenView:680`).
- Acceptance: a raising callback produces exactly one ephemeral user-visible
  error; confirm view is not permanently claimed by a failed execute
  (`economy.py:321` ordering or reset in `on_error`).

**FIX-R2-A3 — DM denial wording (A/sev-3)**
- Files: `core/checks.py:120-124`; `locales/*.json` (`errors.*` DM key ×4);
  update pins named in §2.6 if titles change.
- Acceptance: DM owner-default denial names the guild-side requirement,
  identical meaning to the guild text.

**FIX-R2-A4 — Group-help leaf syntax (A/sev-3)**
- Files: `main.py:709-750` (`send_group_help`) / `:752-787` leaf path.
- Acceptance: `f.help kayit uyari-sil` shows the leaf usage line.

### Harness cards

**FIX-R2-B1 — FakeDB column defaults (B/sev-1)**
- Files: `docs/night-shift/ux-sim/fixtures.py` (`_create_table:176-181`,
  `_run:200-248`): defaults registry for lazily-created tables, applied as
  sqlite column `DEFAULT`s — at minimum `economy{wallet,bank,padlock_active}`,
  `ticket_settings{ticket_counter}`; audit other product tables the personas
  touch (`inventory`, `command_permissions`) in the same pass.
- Acceptance: pins — p5 `f.pazar → btn_balance` shows balance; buy-confirm
  lands inventory; p2 `open_ticket_btn` opens the reason modal.
  Unlocks: P5 G3/G4 re-verification in R3.

**FIX-R2-B2 — Moderator special-role grant fixture (B/sev-2)**
- Files: `docs/night-shift/ux-sim/emu/engine.py` (session open, after
  `db.reset()` at `:1275-1278`): seed `command_permissions` for role 4002,
  commands `modpanel, purge, warn, kayit, modlogs, purge…` (root keys);
  keep ungranted p3 as negative pin. **Not** administrator (see §2.2b).
- Acceptance: granted-moderator session runs Y1/Y2/Y5 flows end-to-end in
  R3; ungranted session still gets the single denial (existing pin
  `tests/test_ux_emulator.py:191-201` extended).

**FIX-R2-B3 — FakeGuild guild-mutation surface (B/sev-2)**
- Files: `docs/night-shift/ux-sim/fixtures.py` `FakeGuild:365-383`: add
  `create_category`, `create_text_channel`, `create_voice_channel`
  (append to `channels`, return fake objects the setup code chains on —
  check `setup.py:431,623,766,1513` usages).
- Acceptance: log/ticket quick-setup buttons complete visibly in emu.

**FIX-R2-B4 — FakeMessage.delete + FakeMember attributes (B/sev-3)**
- Files: `docs/night-shift/ux-sim/emu/fakes.py:14-33` (add `delete()`);
  `docs/night-shift/ux-sim/fixtures.py:332-344` (add
  `status/activity/created_at/joined_at/color/banner`).
- Acceptance: suggestion Dene button completes the retry flow; `f.userinfo`
  and `f.banner` render for p1 in R3.

### Sequencing

A1/A2/A3/A4 and B1–B4 are independent files/cards and can run in parallel.
B1+B2 unblock the R3 persona re-runs (P5 money path, P3 moderation flows);
B3 unblocks P2 quick-setup; B4 unblocks P1 G10/G13 button flow.
