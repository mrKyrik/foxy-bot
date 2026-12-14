# FLOW-NIGHT-5 — Template safety audit + payload completeness

- **Goal:** every template variable an admin can use is safe, escaped,
  and actually populated by its event payload.
- **Audited surface:** `core/flows.py` (validation, rendering,
  dispatcher), `Commands/flows.py` (emission builder, synthetic
  dry-run events, cog executor), emission sites in
  `Commands/leveling.py`, `Events/voice.py`, `Events/members.py`.
- **Evidence base:** `FLOW-SECURITY-RESEARCH.md` §4.6 (template rules),
  §5 red-team scenarios R7/R8/R17; `FLOW-EVENTS-CATALOG.md` §4
  (NEEDS-EMISSION register), §5 (Phase-1 matrix), §6 (safety
  architecture).
- **Sandbox:** unit tests with fakes only
  (`tests/test_flows_template_safety.py`). Nothing was tested against
  live Discord or the production server.

## 1. Final variable table

Machine-readable source of truth: `TEMPLATE_VARS` +
`TEMPLATE_VAR_EVENTS` in `core/flows.py`; human-readable copies live
in the `Commands/flows.py` module docstring, the `f.akis` docstring,
and the `flows.help` locale string (tr/en/de/fr/es).

| Variable | Renders | level_up | voice_join | voice_leave | member_join | Value source |
|---|---|---|---|---|---|---|
| `{user}` | `<@id>` mention | ● | ● | ● | ● | actor id at emission |
| `{user.id}` | bare snowflake | ● | ● | ● | ● | actor id at emission |
| `{user.name}` | escaped display name (≤100 chars) | ● | ● | ● | ● | `member.display_name` snapshot at emission |
| `{server.name}` | escaped guild name (≤100 chars) | ● | ● | ● | ● | `guild.name` snapshot at emission |
| `{channel}` | `<#id>` mention, else escaped channel name (≤100) | ● | ● | ● | — (empty) | channel passed at emission |
| `{role}` | `<@&id>` mention, else escaped role name (≤100) | configured role only | configured role only | configured role only | configured role only | rule's own grant_role/revoke_role action (allowlist, §3) |
| `{level}` | new level (≥0) | ● | — (empty) | — (empty) | — (empty) | `new_level` at emission |
| `{duration}` | whole minutes in voice (≥0) | — (empty) | — (empty) | ● (empty on switch) | — (empty) | session length at `Events/voice.py` leave branch (E3) |

Rules that make the table true:

- **Absent renders empty, never a fabricated `0`.** Before this audit,
  `{level}` rendered `0` on voice/member events and synthetic
  dry-runs showed level 15 for every rule; both are fixed.
- **member_join `{channel}` is legitimately empty:** the event has no
  natural channel (the join listener passes none), so the variable
  renders empty instead of inventing one.
- **Switch-leave `{duration}` is empty:** a channel switch did not end
  the voice session; only a real leave (or an unknown session start,
  which also renders empty) differs.
- Unknown `{...}` names are rejected at save time
  (`validate_template` → `unknown_template_var`); stray braces are
  `bad_template`. Fire-time rendering of an unknown variable is empty
  (total function, never raises).

## 2. Emission points (impact scan, layer 1 + layer 2)

Layer 1 — who calls emission (all wrapped so hosts never break):

| Event | Site | Payload passed |
|---|---|---|
| `level_up` | `Commands/leveling.py:852` (next to level write) | `level=new_level`, `old_level` |
| `voice_join` | `Events/voice.py:308` (join), `:397` (switch-in) | channel |
| `voice_leave` | `Events/voice.py:352` (leave) | channel + `duration_minutes` (E3) |
| `voice_leave` | `Events/voice.py:390` (switch-out) | channel only |
| `member_join` | `Events/members.py:707` | — (no channel by design) |

Layer 2 — who consumes payloads: `Commands/flows.build_event`
(single builder for every site), `_synthetic_event` (dry-run mirror),
`core/flows.dispatch_decisions` → `_decide_action` (render),
`Commands/flows._execute` (one send per action). No other callers
exist (grep-verified); the template text reaches exactly one Discord
call, always behind `AllowedMentions(everyone=False, users=False,
roles=False)`.

## 3. Escaping policy (also the role-mention policy)

Applied to **every user-derived value** at substitution
(`_escape_value` / `_name_value` in `core/flows.py`), in this order:

1. **Control/bidi stripping first**: C0 controls, tab/CR/LF, DEL,
   ZWSP, LRM/RLM, Arabic letter mark, bidi overrides/isolates
   (U+202A–U+202E, U+2066–U+2069), BOM, U+FFFE/U+FFFF are removed.
   ZWJ/ZWNJ are kept (emoji sequences, legitimate names). Stripping
   runs before the mass-mention insert so attacker-supplied ZWSP
   cannot preempt the defense.
2. **Mass mentions broken**: `@everyone` / `@here` (any case) become
   `@` + ZWSP + word.
3. **Markdown + mention-markup escaping**: `\` `` ` `` `*` `_` `~`
   `|` `>` **and `<`** are backslash-escaped (backslash first), so
   payload text can never smuggle raw `<@&id>` / `<@id>` / `<#id>`
   markup. Display names are data, never markup.
4. **Length caps in code**: every name-derived value (user, server,
   channel-name fallback, role-name fallback) truncated to
   `MAX_NAME_CHARS = 100` before escaping; template ≤2000 chars at
   save **and** the rendered result is re-checked after substitution
   (`rendered_too_long` → `denied_target`, audited) — red-team R17.
5. **Snowflakes are typed, never spliced**: mention ids must pass
   `_ascii_snowflake` (ASCII digits only — `str.isdigit()` alone
   accepts Arabic-Indic digits — ≤32 chars). Oversized/hostile ids
   render empty (or the escaped name fallback for channel/role).

**Role-mention allowlist policy:** `{role}` renders a role mention
only when the rule itself configures that role in a
`grant_role`/`revoke_role` action. The dispatcher overwrites any
payload-supplied `role_id`/`role_name` with the configured one, or
removes them when the rule configures none. Payload data therefore
cannot widen the mention surface beyond the admin's own rule
configuration. (Belt and braces: the send itself carries
`AllowedMentions(roles=False)`, so even the configured role mention
does not ping.)

**Single-pass rendering:** the template is scanned once with
`re.sub` and a callback; substituted values are never re-scanned, so
a display name of `{user.id}` or `{cmdAdmin:ban ...}` stays inert
text — red-team R7/R8.

**Admin-literal text:** the template literal itself is admin-authored
(manage-server gated, ceiling-checked) and is not escaped, but every
send carries `AllowedMentions(everyone=False, users=False,
roles=False)`, so a literal `@everyone` in template text cannot ping
either. Payload values are the untrusted layer and are always
escaped as above.

## 4. NEEDS-EMISSION register dispositions (catalog §4)

| Id | Gap | Disposition in this card |
|---|---|---|
| E3 | `voice_left.duration_minutes` numeric | **Done.** Emitted at `Events/voice.py` leave branch (`diff // 60`, same `diff` already computed for the log text); exposed as `{duration}`. Switch-leave/unknown session render empty. |
| E1 | Unified `balance_changed` | Not applicable: no wallet event ships in Phase 1 (`EVENTS` = level_up/voice_join/voice_leave/member_join). Catalog already recommends E1 as its own card (money paths). No template variable depends on it. |
| E2 | `giveaway_entry_added` | Not applicable: giveaway events are not Phase-1 triggers. No template variable depends on it. |
| E4 | `custom_command_denied` split | Not applicable: no custom-command event ships in flows Phase 1. |
| E5 | `role_permissions_changed` listener | Not applicable: no such event ships; `{role}` is populated from rule configuration, not from a role event. |
| E6 | Directed timeout events / bot-initiated-leave detection | Out of scope here, unchanged: `bot_initiated` stays `False` with the existing mitigations (≥1h timeout floor, owner ceiling, panic fail-closed). Recorded in FLOW-IMPL-1 walkthrough; needs audit-actor resolution, a separate card. |
| E7 | Generic scheduler | Not applicable: no scheduled trigger ships in Phase 1. |
| E8 | Normalized `command_executed` | Not applicable: no command-executed trigger ships in Phase 1 (and §3 below proves flows never invoke commands). |

## 5. Structured parameters only (no command strings, no SQL)

Proof, pinned by tests (`TestStructuredParamsOnly`):

- `grep` over `core/flows.py` + `Commands/flows.py`: **zero**
  occurrences of `process_commands`, `get_context(`, `os.system`,
  `subprocess`, `eval(`, `exec(`. There is no command-invocation
  action in the dispatcher (deny-by-default on unknown kinds), so
  template text has no path into a command line — red-team R7/T4.
- No SQL line in either flow module interpolates template text; the
  `core/database.py` flow store (`create_flow_rule`,
  `update_flow_rule`, `record_flow_execution`) uses `?` bound
  parameters exclusively (test asserts placeholders present and no
  `.format(` SQL building in those method bodies). Template text is
  stored as a parameter value inside the actions JSON, never as SQL.
- Hostile behavioral pin: a template of
  `{user.name}'; DROP TABLE flow_rules; --` with a hostile
  `@everyone` name renders as inert text through the real dispatcher
  and validates as plain data; nothing executes it.
- Action parameters are typed at validation: snowflake strings for
  ids, ints for minutes/levels, closed enums for kinds — never raw
  strings reinterpreted downstream.

## 6. Audit findings and fixes applied

| # | Finding | Fix |
|---|---|---|
| F1 | `{role}` dead in the live path: dispatcher read `role_id` off the send_message action itself (which never carries one); only synthetic dry-runs populated it — preview/live mismatch | Dispatcher fills `{role}` from the rule's configured role actions (allowlist) |
| F2 | Payload-supplied `role_id`/`role_name` would have rendered a role mention if an emitter ever set one | Dispatcher strips payload role fields; configured role wins |
| F3 | `{level}` rendered `0` on voice/member events; synthetic events showed level 15 for every rule type | Absent-means-empty; synthetic mirrors live contract |
| F4 | `{channel}`/`{role}` name fallbacks bypassed the 100-char cap (only user/server names were capped) | `_name_value` caps every name field at 100 before escaping |
| F5 | Raw `<@…>`/`<#…>` markup in names not neutralized (`<` unescaped) | `<` added to markdown specials; pinned by unescaped-`<` scan |
| F6 | Control/bidi characters beyond CR/LF passed through (NUL, ESC, bidi overrides, ZWSP smuggling) | `_UNSAFE_CHARS_RE` stripping before mass-mention defense |
| F7 | Non-ASCII digits passed `str.isdigit()` into mention markup; oversized digit strings rendered giant mentions | `_ascii_snowflake` (ASCII-only, ≤32 chars) |
| F8 | `{duration}` missing; E3 unemitted | New `{duration}` variable + `duration_minutes` emission at voice-leave |
| F9 | Negative/garbage numerics rendered verbatim-ish (`-3`) | Level/duration coerced and clamped to ≥0; absent renders empty |

## 7. Verification

- `tests/test_flows_template_safety.py`: 37 tests — per-variable
  populated renders, event×variable matrix vs `TEMPLATE_VAR_EVENTS`,
  synthetic parity, hostile-payload suite (mention smuggling in all
  name fields, brace injection, oversized values, control/bidi,
  non-ASCII snowflakes), dispatcher role allowlist, structured-
  parameter source + bound-parameter proofs, emission-site pins.
- `tests/test_flows_impl1.py`: 48 passed (no regressions).
- Full `pytest -q` + `compileall`: see WALKTHROUGH FLOW-NIGHT-5
  closing entry.
- Locale parity: `flows.help` updated in tr/en/de/fr/es only via
  targeted patches; all five JSON files parse.
