# FLOW-UX-PERSONA2 — Blind UX round 2: Phase-2 actions + observability (emulator only)

Method: a zero-knowledge admin persona driven through the sandbox
emulator (`docs/night-shift/ux-sim/emu`, 127.0.0.1:8799) only, knowing
just `f.help akis`, the `f.akıs` bare usage text and the SURFACE
snapshot. Personas: `p2` (kurucu/guild owner), `p5` (etkinlik/
manager, non-owner), `p1` (uye/member); locale `en` first (blind),
`tr` spot-check. No product source was read until the blind battery
finished; classification came after. The pre-existing emulator
process predated the merged Phase-2 code and was restarted from this
worktree. Post-fix rounds (E–H) re-measured the same steps on the
fixed code. Verdicts below are the **pre-fix blind** measurements;
the last column records the post-fix state.

## Score table (blind round, pre-fix)

| # | Step (surface) | Verdict | Evidence (verbatim bot output) | Post-fix |
|---|---|---|---|---|
| D1 | Discover `son`/`istatistik` via `f.help akis` | PARTIAL | Both subcommands listed with one-line descriptions; no argument grammar (`son [N] [rule]` undiscoverable) | PASS (help grammar added) |
| D2 | Discover Phase-2 actions via help/bare usage | FAIL | Neither surface lists `add_reaction`/`set_nickname`/`grant_xp`/`grant_coins`; bare usage Actions line ends at `timeout` | PASS (help lists all, x5) |
| D3 | `f.akıs son` / `istatistik` on empty server | PASS | "No recent flow runs recorded for this server." / "No flow rules in this server yet." | PASS |
| D4 | `f.akıs son 5` limit guess | PARTIAL | Accepted silently, indistinguishable from no-arg on empty log; `son -3` is treated as a rule name | PARTIAL (grammar documented) |
| D5 | `f.akıs istatistik <rule>` nonexistent | PASS | "No flow rule named **R1** in this server." | PASS |
| C1 | Create `add_reaction emoji=👍` (canonical guess) | PARTIAL | Created (tier L1) — guessable token works, but undiscoverable from any help text | PASS |
| C2 | Create `grant_xp amount=25` / `grant_coins amount=25` | PARTIAL | Both created (L1) on the naive parameter guess | PASS |
| C3 | Create `set_nickname nick=` / `name=` guesses | FAIL | "A template text is required after text=." — never names set_nickname or its real parameter | PARTIAL (text now names both actions; `nick=` still rejected) |
| C4 | Create `set_nickname text=…` (after error guess) | PASS | Created (L1) | PASS |
| C5 | Hardened timeout `minutes=90` / `minutes=0` | FAIL | "Rule rejected (bad_action_params)." — no argument, no range | PASS ("timeout needs minutes=<1-60>.") |
| C6 | `grant_xp amount=abc` / `-5` / `999999999`, `coins=5` | FAIL | "Rule rejected (bad_amount)." / generic `bad_action_params`, in en and tr alike | PASS (bad_amount sentence x5) |
| C7 | `add_reaction` no emoji / `emoji=abc` | FAIL | "Rule rejected (bad_emoji)." / generic code | PASS (bad_emoji sentence x5) |
| C8 | Unknown action `action=fly_to_moon` | FAIL | "That action is not in the Phase-1 allowlist (send_message, grant_role, revoke_role, timeout)." — actively false: Phase-2 actions exist but are denied in text | PASS (full allowlist, no Phase-1 claim) |
| L1 | Dry-run any rule (Phase-2 AND Phase-1 controls) | FAIL (F1) | Every test answered `denied_ceiling (kill_switch_global)`; no surface explains the switch | PASS in emu (FLOW_ENABLED default); PASS text (kill_switch_hint) |
| L2 | Enable after that dry-run | FAIL (F1 loop) | "Cannot enable yet (not_tested). Run `f.akıs test <name>`…" — told to re-run the test that just denied for an unrelated global reason | PASS (hint breaks the loop) |
| L3 | Post-fix dry-runs: reaction/nick/timeout/combo | PASS | `dry_run (ok)` each; nick and combo render previews | PASS |
| L4 | Post-fix dry-runs: grant_xp/grant_coins | FAIL (F2) | `denied_target (reward_cap_unknown)`, enable loops `not_tested` | PASS in emu (ledger mirror) |
| L5 | Post-fix enable: xp/coins/timeout (p2) | FAIL (F3, timeout) | XP/coins enable after ledger fix; timeout: "Cannot enable yet (ceiling_bot_lost)" forever despite `dry_run (ok)` | PASS (enable-shape ceiling fix; verified e2e) |
| L6 | Non-owner manager (p5) own timeout/nick rule | FAIL (F4) | Dry-run `denied_target (target_rule_owner)` against themselves → enable `not_tested` forever | PASS (synthetic substitute; p5 then stops correctly at `ceiling_owner_lost` — persona lacks Moderate/Nick perms) |
| T1 | Live fire voice_join, reaction rule | FAIL (design gap) | Dry-run `ok`, live `denied_target (missing_message_ref)` and no STATE reaction; even the send+reaction combo does not react to its own sent message | PARTIAL (hint + help caveat; no message-carrying event exists yet — see Remaining) |
| T2 | Live fire grant_xp/grant_coins (p5 actor) | PASS (post-ledger) | Executed; `f.rank` shows `25 / 100 XP`, `f.balance` wallet `25` coin | PASS |
| T3 | Live fire set_nickname / timeout (owner actor) | BLOCKED by design | `denied_target (target_guild_owner)` — flows never act on the guild owner; emu's single actor is also the rule owner, so no live nick/timeout proof is possible in one session (dry-run preview + unit pins cover rendering/execution paths) | (unchanged, by design) |
| O1 | `f.akıs son` after dry-runs (pre-fix) | FAIL (F2) | "No recent flow runs recorded" after three `test` runs; istatistik all-zero — observability lied over a non-empty audit log | PASS (FakeDB recent/counters; counts now match son) |
| O2 | `f.akıs son` post-fix: order/limit/filter | PASS | Newest-first; `son 3` limits to 3; `son R1` filters by rule | PASS |
| O3 | `f.akıs istatistik` post-fix | PASS | Per-rule fires/dry-runs/denials by reason match son rows; last-fire timestamp renders after the created_at stamp fix (was "never" forever in emu) | PASS |
| O4 | Observability aliases `recent`/`stats` | PARTIAL | Both work silently; undiscoverable (not in help) | PARTIAL (unchanged; noted) |
| O5 | Unknown subcommand `f.akıs bilmemne` | PARTIAL | Names the token, but the "Use …" list omits son/istatistik | PASS (list completed x5) |
| G1 | Member persona (p1) `son`/`istatistik`/`liste` | PASS | "You need the Manage Server permission to manage logic flows." | PASS |
| G2 | Multi-action create with pipes | PASS | `send_message … \| action=add_reaction …` created at tier L1 (max of parts) | PASS |
| G3 | Multi-action comma guess | FAIL (silent) | Comma version silently swallows `action=add_reaction…` into the message text (tier L0, no warning) | FAIL (unchanged; noted) |
| TR | Turkish spot-check of the above errors | FAIL | Same generic codes; allowlist text still claimed "Faz-1" | PASS (x5 sentences) |

## Top-5 frictions

1. **F1 — Kill-switch dead loop (emu harness + product text).**
   In the emulator every dry-run — Phase-2 and Phase-1 controls
   alike — answered `denied_ceiling (kill_switch_global)` because
   the sandbox never set `FLOW_ENABLED` (the env-gated deploy
   default), and `enable` then looped on `not_tested`, instructing
   the admin to re-run the very test that had just denied for a
   global, bot-owner-level reason. No command surface names the
   switch. The lifecycle was unobservable in the sandbox and
   undiagnosable for a real admin.

2. **F2 — Observability silently reported empty/zero in the emulator.**
   After multiple dry-runs, `f.akıs son` said "No recent flow runs
   recorded" and `f.akıs istatistik` showed all zeros. The emulator
   FakeDB lacked `get_recent_flow_executions` /
   `get_flow_rule_counters` (and later the reward-ledger surface),
   so the cog's `__getattr__` noop returned empty results over a
   non-empty audit log — the exact "silent failure the admin cannot
   diagnose" class. Product paths were fine (pinned by unit tests);
   the sandbox surface lied.

3. **F3 — Phase-2 actions undiscoverable, and the allowlist error lied.**
   Help and bare usage listed only the Phase-1 actions; the
   unknown-action error claimed a "Phase-1 allowlist
   (send_message, grant_role, revoke_role, timeout)" while
   `add_reaction`/`grant_xp`/`grant_coins`/`set_nickname` in fact
   parsed. A blind admin could only succeed by guessing the exact
   tokens the task names, and was actively told they did not exist.

4. **F4 — Two enable dead-ends the dry-run preview did not predict.**
   (a) Timeout rules could never enable: dry-run `ok`, then
   `Cannot enable yet (ceiling_bot_lost)` forever — the timeout
   branch of `core.flows.ceiling_denial` judged a None target
   position at enable time, contradicting the documented
   enable-shape skip; the unit pin used a context shape the cog
   never builds. (b) A non-owner manager's own set_nickname/timeout
   rule could never dry-run, because the preview actor was the
   author and the target was therefore the rule owner
   (`target_rule_owner`); enable stayed `not_tested` forever.

5. **F5 — Validation errors did not name the failing argument.**
   Out-of-range timeout minutes, XP/coin amounts and invalid
   emojis collapsed to `Rule rejected (bad_action_params).` (and
   code-only `bad_amount`/`bad_emoji` with no shipped sentences);
   `set_nickname nick=` answered only "required after text=";
   the unknown-subcommand list omitted son/istatistik. Every one
   of these forces a re-guess instead of a one-token correction.

## Fixes landed (each pinned in tests/test_flows_ux2_audit.py)

- **F1:** `docs/night-shift/ux-sim/emu/engine.py` defaults
  `FLOW_ENABLED=1` (sandbox simulates an enabled deployment;
  kill-switch-off remains unit-tested via env patches).
  Product side: `akis_test` appends `flows.kill_switch_hint`
  (bot-owner env switch, nothing fires until re-enabled) whenever
  a decision was kill-switch-denied — x5 locales.
- **F2:** `docs/night-shift/ux-sim/fixtures.py` implements the
  observability reads mirroring `core/database.py`
  (`get_recent_flow_executions` newest-first, 1..25 clamp;
  `get_flow_rule_counters` grouped rows) and the Phase-2 reward
  ledger (`claim_flow_reward` check-then-insert,
  `flow_reward_exists`, trailing-window `sum_flow_rewards`),
  stamps `created_at` on audit rows like the production default,
  and clears the ledger in `reset()`.
- **F3:** `flows.help` (x5) lists add_reaction (with the
  triggering-message caveat), set_nickname, grant_xp/grant_coins
  with caps, untimeout, and the `son [N] [rule]` /
  `istatistik [rule]` grammar. `flows.action_not_allowlisted`
  (x5) drops the Phase-1 claim and lists all nine actions.
  Guide actions table gained the Phase-2 rows.
- **F4:** `core/flows.ceiling_denial` timeout branch now skips the
  target-position layer when `target_member_present is False`
  (the cog's enable-time shape); a concrete live target with an
  unknown position still fails closed. `_dry_run_member(ctx,
  record)` substitutes another member as preview actor for
  set_nickname/timeout-family rules when the author is the rule
  owner, used identically for the synthetic event actor and the
  handle_event target member.
- **F5:** Parser range/validity checks in
  `_parse_action_segment` return the arg-specific reasons
  (`bad_minutes` for minutes outside 1–60, `bad_amount` for
  amounts outside the per-kind caps, `bad_emoji` for invalid
  emojis) with shipped sentences x5 (`bad_amount`, `bad_emoji`
  new keys); `bad_template` names set_nickname alongside
  send_message; `unknown_subcommand` lists son/istatistik.
  `akis_test` also appends `flows.reaction_hint` for
  add_reaction rules (preview borrows the test command's
  message; live fires need a real one).

## Remaining known issues (not fixed here)

- **add_reaction has no live trigger today.** No emission point
  passes a message (`Events/members.py`, `Events/voice.py`,
  `Commands/leveling.py` emit member/voice/level events only), so
  a reaction rule dry-runs ok (the preview borrows the test
  command's message id) but every live fire denies
  `missing_message_ref` until a message-carrying event exists.
  The hint + help caveat make this diagnosable; wiring a message
  event is feature work for the manager to schedule.
- **Comma-joined multi-action guess is silently swallowed** into
  the send_message text (tier computed from the surviving action
  only). Pipe grammar is the documented form; no warning emitted.
- **`son -3`** is parsed as a rule-name filter (signed limits are
  not recognized); `son 0` clamps silently. Documented grammar
  covers the intended forms.
- **Emulator persona limits:** nick/timeout live proof needs
  creator ≠ actor ≠ guild-owner in one session, which the
  single-actor sandbox cannot express (owner persona can dry-run
  previews via substitution; rendering is unit-pinned). The fake
  bot member also carries no roles (top position 0), so live
  hierarchy denials in-emu are stricter than production.
- Test output prints the stored kind `timeout_member` while the
  grammar token is `timeout` (pre-existing token disagreement,
  unchanged).

## Verification

- `tests/test_flows_ux2_audit.py`: 16 tests (emu engine default,
  FakeDB recent/counters/ledger round-trips, timeout enable-shape
  ceiling both directions, parser specific reasons, x5 locale
  truth, synthetic rule-owner substitution, cog dry-run hints).
- Related suites (ux_audit, impl1, p2, observability, redteam):
  green. One redteam expectation was updated deliberately: it
  previously asserted over-cap timeout minutes pass the parser and
  fail core validation as `bad_action_params`; it now asserts the
  parser rejects with `bad_minutes` and that a programmatic
  over-cap rule still fails validation as `bad_action_params`.
- Full `pytest -q`: **2910 passed, 8 skipped, 690 subtests passed,
  0 failed**. `python3 -m compileall -q core Commands Events
  main.py tests/test_flows_ux2_audit.py`: clean.
- No push. Sandbox rule honored throughout: emulator + FakeDB
  unit tests only; no live Discord, no production server.
