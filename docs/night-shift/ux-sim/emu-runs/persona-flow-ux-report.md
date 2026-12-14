# FLOW-NIGHT-1 — Blind persona UX audit of logic flows (emulator only)

Method: a server admin who never saw the bot, driven through the sandbox
emulator (`docs/night-shift/ux-sim/emu`, 127.0.0.1:8799) only. Personas:
`p2` (kurucu/guild-owner, Manage Server) and `p1` (uye/member), locale
`en` first (blind), then `tr` spot-check. No product source was read before
the audit battery; the walkthrough grammar from FLOW-IMPL-1 was used only
to phrase *some* novice guesses. The running emulator was restarted once
from the task worktree because the pre-existing process predated the flows
cog (`f.akıs` → "Command not found!"); all evidence below is from the
restarted server on current code. Live-fire scenarios (level-up/voice)
could not be exercised in this pass because finding F1 blocks every rule
creation in the emulator; they are re-audited after the fix (see "What was
fixed" and the re-audit section).

## Score table (pass = a first-time admin can proceed without guessing)

| # | Step (surface) | Verdict | Evidence (verbatim bot output) |
|---|---|---|---|
| D1 | Discover flows via `f.help` select menu | FAIL | Help category select has 10 categories, none for flows; flows is reachable only via `f.help flows` landing on a General Tools page |
| D2 | `f.help akis` (ascii guess) | PASS | Embed shows signature `f.[akıs\|akis\|flow\|flows] [rest]` and subcommands |
| D3 | `f.flows` / bare `f.akıs` / `/akıs` (slash) | PASS | Same one-line usage text; group + aliases discoverable |
| D4 | Slash form via `act_slash` (`/akıs liste`) | PASS | Routed to the group correctly |
| D5 | Mention form `@Kumiho akıs liste` | PASS | Routed correctly |
| D6 | Plain message `/akıs liste` | FAIL (emu note) | No bot output at all (emulator dispatches `/…` messages silently; real slash is an interaction, so this is an emu surface limit, not shipped behaviour) |
| C1 | `f.akıs ekle` (no args) | FAIL | Bot sends the raw locale key `flows.invalid_missing_name` (content and embed desc) |
| C2 | Usage-example create: `ekle LV15 \| on=level_up \| min_level=15 \| action=grant_role role=Üye` | FAIL | `flows.invalid_bad_role` — role by name rejected; no hint which form works |
| C3 | Same with `role=<@&4003>` (mention form) | FAIL (F1) | Generic crash embed "❌ Something went wrong" (server: `TypeError: '>' not supported… NoneType >= int` at `Commands/flows.py:507`) |
| C4 | `f.akıs ekle VJ \| on=voice_join \| action=send_message text=… {user}` (valid) | FAIL (F1) | Same generic crash; rule never created |
| C5 | `action=timeout minutes=10` (token from usage text) | FAIL (F1) | Same generic crash — validation passed, creation died at the count check |
| C6 | `action=timeout_member minutes=10` (natural parallel token) | FAIL | `flows.invalid_action_not_allowlisted` — raw key, does not list valid actions |
| C7 | `f.akıs liste` after failed creates | PASS (text) | "No flow rules in this server yet." — but see F1: always empty in emu |
| C8 | `f.akıs test LV15` / `enable LV15` after failed create | FAIL (cascade) | "No flow rule named **LV15** in this server." — correct text, unreachable state caused by C2/C3 |
| B1 | Unknown subcommand `f.akıs bilmedigim` | PARTIAL | Silently reprints bare usage; never names the unknown subcommand |
| B2 | `f.akıs add …` (English guess) | FAIL (F1) | Generic crash embed (falls through to ekle, dies at count check) |
| B3 | Bad event `on=yok` | PARTIAL | "Rule rejected (bad_event)." — sentence, but does not name the failing argument or list valid events |
| B4 | Missing `on=` / missing `action=` | FAIL | Raw keys `flows.invalid_missing_event` / `flows.invalid_missing_action` |
| B5 | Unknown template var `{bilinmeyen}` | PARTIAL | "Rule rejected (unknown_template_var)." — does not name the offending `{…}` |
| B6 | Forbidden action `invoke_command` | FAIL | Raw key `flows.invalid_action_not_allowlisted` |
| B7 | Grant elevated role `role=Kurucu` | FAIL | Same `flows.invalid_bad_role` as a typo'd role name — ceiling vs typo indistinguishable |
| B8 | Unknown option `boguskey=3` | FAIL | Raw key `flows.invalid_unknown_option` — offending key not named |
| B9 | `test`/`enable`/`sil` nonexistent rule | PASS | "No flow rule named **olmayan-kural** in this server." |
| B10 | `f.akıs test` (no argument) | FAIL | "No flow rule named **** in this server." — missing-argument case disguised as not-found |
| B11 | `min_level=abc` / `cooldown=abc` / `cooldown=-5` / no-text send / grant with no role | FAIL | Raw keys `flows.invalid_bad_level`, `flows.invalid_bad_cooldown`, `flows.invalid_bad_template`, `flows.invalid_bad_role` |
| B12 | `min_level=0` / `min_level=-1` | PARTIAL | "Rule rejected (bad_condition)." — no range hint (valid range undiscoverable) |
| B13 | Duplicate rule name | FAIL (F1) | Generic crash embed instead of a duplicate-name message |
| B14 | Rule name with spaces (`Benim Akisim`) | FAIL (F1) | Generic crash embed |
| B15 | No-pipe novice syntax (`ekle G1 on=level_up action=…`) | FAIL | `flows.invalid_missing_event` — pipe grammar undiscoverable from the error |
| B16 | Pipe inside `text=` (`text=a \| b`) | FAIL | `flows.invalid_unknown_option` — `text=` rest-of-segment rule undiscoverable |
| B17 | Member persona (`p1`/uye) `f.akıs liste` + create attempt | PASS | "You need the Manage Server permission to manage logic flows." — names the missing permission |
| B18 | Uppercase keys/values (`ON=LEVEL_UP`), tight pipes (`a\|b`) | PASS | Both accepted (validation passed; died later at F1) — parser is forgiving here |
| B19 | `role=Üye` / `role=@Üye` / `role=4003` / `has_role=Üye` | FAIL | All `flows.invalid_bad_role`: only `<@&id>` mention form parses. Name/id forms are the emu-provable paths for other commands (emu README) but flows rejects them, so owner example 1 cannot be built in the emulator at all |
| B20 | `channel=duyurular` / `channel=#duyurular` on send_message | PASS* | Validation passed (died at F1); *whether the channel actually binds is unverifiable until F1 is fixed — re-audit |
| TR | Same errors in `tr` locale | FAIL | Identical raw `flows.invalid_*` keys leak in Turkish too — keys missing in all 5 locales |

## Top-5 frictions

1. **F1 — Every valid create crashes in the emulator (feature dead end).**
   Any grammatically valid `f.akıs ekle …` ends with the generic
   "❌ Something went wrong" embed. Server log: `Commands/flows.py:507`
   `existing_count >= MAX_RULES_PER_GUILD` with `existing_count is None`
   (the emulator FakeDB has no `count_flow_rules`, so it returns `None`;
   the real `core/database.py:2657` returns an int). A novice cannot tell
   "my syntax is wrong" from "the bot crashed", and no rule can be created,
   tested, enabled, or fired in the emulator — the entire lifecycle
   (dry-run → enable → level-up/voice fire) is unobservable there.
2. **F2 — Raw locale keys leak as the whole error message.**
   The cog sends keys like `flows.invalid_missing_name`; the shipped
   locales carry `flows.missing_name` (no `invalid_` infix), so i18n falls
   back to printing the key itself — in every locale (en and tr both
   verified; server log: `i18n: missing key 'flows.invalid_bad_role' for
   locale 'en'`). Novice sees `flows.invalid_bad_role` instead of a
   sentence, and the text never names the failing argument or its value.
3. **F3 — Usage/code-name contradictions (`timeout` vs `timeout_member`).**
   Bare-group usage advertises action `timeout`; the natural parallel
   token `timeout_member` (and the FLOW-IMPL-1 walkthrough's own name) is
   rejected as not allowlisted, with a raw-key error that lists no valid
   tokens. The novice must guess the exact token set.
4. **F4 — Role/channel-by-name undiscoverable and rejected.**
   `role=Üye`, `role=@Üye`, bare id `4003`, and condition `has_role=Üye`
   all fail with the same opaque key; only the `<@&id>` mention parses.
   The usage example `role=@Role` does not say a Discord role *mention*
   is required, and in the emulator mention/bare-id snowflake forms are
   the ones that cannot prove out (4-digit fake ids) — so flows are doubly
   unbuildable there. Elevated-role ceiling rejections are
   indistinguishable from typos (B7).
5. **F5 — Missing-argument and unknown-token errors don't name the token.**
   `f.akıs test` (no name) answers "No flow rule named ****"; unknown
   subcommand silently reprints usage; `boguskey=3`, `{bilinmeyen}`,
   `min_level=0` errors name neither the offending key/var/value nor the
   valid range/set. The rough sentence-shaped errors (`Rule rejected
   (bad_event).`) are one step better but still dead ends — the admin must
   re-guess instead of correct-one-thing.

## What was fixed (post-audit)

All fixes are in `Commands/flows.py` (plus locale keys and the emulator
harness); `core/flows.py` needed no change. Each fix is pinned in
`tests/test_flows_ux_audit.py` (15 tests at time of writing).

- **F1 (create crash):** `akis_ekle` treats a `None` rule count as 0
  (exceptions stay fail-closed at the cap), and the cycle check treats a
  `None` rule list as empty (same guard in `enable`, plus `dry_runs or 0`).
  Pinned by `test_create_with_none_count_does_not_crash` and
  `test_create_with_none_siblings_does_not_crash`. The emu FakeDB also
  gained a dict-backed flow store (`docs/night-shift/ux-sim/fixtures.py`)
  so the lifecycle is auditable in the emulator at all
  (`test_fakedb_flow_roundtrip`).
- **F2 (raw keys):** the cog looked up `flows.invalid_<reason>`; shipped
  keys are `flows.<reason>`. The lookup now uses the shipped keys, so the
  existing arg-specific sentences (which list valid actions, ranges and
  forms) reach the admin in all 5 locales. Two keys were added x5 by
  targeted line patches: `flows.missing_rule_name`,
  `flows.unknown_subcommand` (and later `flows.duplicate_name`);
  `bad_role`/`bad_channel` texts now mention the exact-name form.
  Pinned by `test_every_reason_key_ships_in_all_locales` and
  `test_bad_role_sends_sentence_not_raw_key`.
- **F3 (timeout token):** `action=timeout_member` now parses as an alias
  of `timeout` (stored kind unchanged). Pinned by
  `test_timeout_member_alias_parses`.
- **F4 (name resolution):** `_extract_id` gained guild resolution —
  exact/case-insensitive role and channel names (optional `@`/`#`) and
  bare digit ids that resolve in the guild; mentions and snowflake bare
  ids unchanged. `role=Üye`, `has_role=Üye`, `channel_is=duyurular` and
  `channel=duyurular` now work in the emulator and on Discord. Pinned by
  `test_role_by_name_at_name_and_bare_guild_id`,
  `test_has_role_and_channel_by_name`,
  `test_unknown_role_name_still_bad_role`.
- **F5 (unnamed tokens):** `test`/`sil`/`enable`/`disable` with no name
  answer `missing_rule_name`; an unknown group subcommand is named back
  (`unknown_subcommand` + help in one message). Pinned by
  `test_missing_name_guards`, `test_unknown_subcommand_is_named`.
- **F6 (found in re-audit — dry-run owner trap + ceiling crash):**
  `test` on a grant_role rule crashed in emu (`FakeRole` has no
  `.permissions`); `_ceiling_ctx` now reads role position/permissions via
  `getattr` (`test_ceiling_ctx_tolerates_role_without_permissions_attr`).
  Deeper: a guild-owner author's dry-run always evaluated themselves as
  the target, so grant/timeout rules always denied `target_guild_owner`,
  never recorded a dry-run, and could never enable — an owner-created
  rule was stuck forever. The dry-run synthetic actor is now another
  ordinary member when the author is the guild owner
  (`_synthetic_member`, also passed as the dispatch member in `test`);
  the permission ceiling still evaluates the rule owner.
  Pinned by `TestSyntheticActor`.
- **F7 (found in re-audit — duplicate names):** creating a second rule
  with an existing name was silently accepted, making
  test/enable/sil by name ambiguous. `ekle` now rejects duplicates with
  `flows.duplicate_name` guidance. Pinned by
  `test_duplicate_name_rejected_with_guidance`.

Residual frictions left deliberately (noted, not fixed):

- `enable` denials print the raw reason code, e.g. "Cannot enable yet
  (not_tested). Run a dry-run first…" — readable, but code-shaped.
  The L0 `bypass` suffix (enable without dry-run) remains undiscoverable
  by design (safe default; the denial text teaches the dry-run path).
- A guild-owner *actor* can never be the target of grant/timeout flows
  (RES-1 §4.1.3) — in single-actor emu sessions the voice-leave timeout
  therefore denies silently at fire time; the dry-run line shows the
  reason. On Discord the leaving member is normally not the owner.
- Flows are absent from the help category select (D1); reachable via
  `f.help flows` / `f.help akis`. Help-surface ownership is outside this
  card's fix scope.

## Re-audit after fixes (live-fire, FLOW_ENABLED=1 emu)

Emulator restarted with `FLOW_ENABLED=1` from the fixed tree; persona
`p2` (kurucu) and `p1`, locale `en`. Verbatim results:

| Step | Verdict | Evidence |
|---|---|---|
| `f.akıs ekle` (bare) | PASS | "Usage: `f.akıs ekle <name> \| on=... \| action=...`" (sentence, was raw key) |
| Create level flow `role=Üye` (by name) | PASS | "Flow **LV1** created as a draft (tier L1)…" |
| Dry-run LV1 | PASS | "• grant_role: dry_run (ok)" (was crash, then owner-trap denial) |
| Enable LV1 | PASS | "Flow **LV1** enabled." |
| Duplicate name LV1 | PASS | "A flow named **LV1** already exists. Pick another name or delete the old one with `f.akıs sil LV1`." |
| Create `action=timeout_member minutes=10` | PASS | "Flow **VL** created as a draft (tier L2)…" |
| Dry-run VL (owner gate visible) | PASS | "• timeout_member: dry_run (ok)"; before the F6 fix it read "denied_target (target_guild_owner)" — the gate is shown, not hidden |
| Enable VL | PASS | "Flow **VL** enabled." |
| Voice-join → send message (create/test/enable) | PASS | Dry-run preview "> hos geldin <@1002>"; live on `voice_join`: bot posted "hos geldin <@1001>" |
| Voice-leave → timeout (owner actor) | PASS (by design) | Silent at fire time (target is the guild owner; denials are chat-silent per RES-1 §4.3, gate visible in dry-run) |
| Slash create (`act_slash` content form) | PASS | "Flow **SL** created as a draft (tier L0)…" |
| Unknown subcommand | PASS | "Unknown flow subcommand **bilmedigim**. Use ekle, liste, sil, test, enable or disable." + help |
| `test` with no argument | PASS | "A rule name is required, e.g. `f.akıs test <name>`." |
| `sil` / `disable` / `liste` lifecycle | PASS | "Flow **VJ** deleted." / "Flow **VL** disabled (preserved, will not fire)." / state column tracks draft→enabled→disabled |
| Member persona (`uye`, `yonetici` actors) | PASS | "You need the Manage Server permission to manage logic flows." |

Not observable in the emulator within this audit (honest gaps):
a live `level_up` emission did not occur during 20-message spam
(XP gain is cooldown-gated; LV1 was enabled but never fired in-session —
the grant path itself is pinned end-to-end by `test_flows_impl1.py`), and
a timeout *execution* against a non-owner member cannot be staged in a
single-actor session (the manager-capable personas are the owner or lack
Manage Server); both paths are covered by the FakeDB unit e2e suites.
Plain-message `/akıs liste` remains silent in emu (D6, emulator surface
limit; `act_slash` and mention forms pass).
