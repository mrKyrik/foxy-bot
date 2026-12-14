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

(Filled in after the fix step; re-audit evidence appended below.)

## Re-audit after fixes (live-fire)

(Pending: FLOW_ENABLED=1 emulator restart, then level-up → grant role,
voice-join → send message, voice-leave → timeout owner gate, dry-run.)
