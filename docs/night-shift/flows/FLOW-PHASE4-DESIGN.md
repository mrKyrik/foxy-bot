# FLOW-PHASE4-DESIGN — Phase 4 design: boolean branching, channel-scoped content triggers, voice-duration thresholds, level role swap, message-velocity alerts

- Role: decision-ready design document. **No product code in this card.**
  Implementation is a later card per approved slice, each gated on
  explicit owner approval of §7 (decision list).
- Owner requests covered, one section each:
  1. Boolean branching (AND/OR/NOT) — §2.
  2. Channel-scoped content triggers ("in #channel, message containing
     'selam' → reaction") — §3.
  3. Voice-duration thresholds ("X minutes/hours in voice, or streamed
     X hours → VIP role") — §4.
  4. Level-reached role swap (revoke A, grant B) — §5.
  5. Message-velocity alerts ("≥20 msgs in 3 min → editable embed to
     log channel"), usable by admins as a warning aid — §6.
- Cross-cutting: backward compatibility (§2.1), security gates (§8),
  DB schema proposals — **all approval-gated, none silent** (§9),
  graph-editor impact (§10), rollout kill-switches, all default OFF (§11).
- Invariant carried over unchanged: **the rule proposes; deterministic
  bot code authorizes, bounds, and executes** (`core/flows.py:3-13`).
  Phase 4 widens *what may propose*, never *who executes*.

## 0. Evidence base and base discrepancy (read first)

- Requested base was `night/flow5-integration4 @b2415ec6`. **Neither
  the branch nor the commit exists in this clone** (verified:
  `git rev-parse b2415ec6` fails; `git branch -a` lists no
  `flow5-integration4`; fetch impossible — no network/DNS to github).
  This document is therefore authored against the closest integrated
  tip present locally, **`night/flow5-killswitch @4dbf2093`**, which
  already merges the Phase-3/4-content/parser/invoke slices
  (`4dbf2093`, `fc328cbe`, `12866ec0`, `438b0b1d`, `398e81ef`,
  `a10739c8`, `03eb7dc1`, `e5b26c1c`, `a15172fa`, `ea64e69d`).
  Every `file:line` below is against that tree. The deliverable is
  doc-only, so it cherry-picks onto the real integration4 unchanged;
  line numbers must be re-checked after the cherry-pick.
- Current shipped ground truth this design builds on:
  - Closed vocabularies: events `level_up, voice_join, voice_leave,
    member_join, message_created` (`core/flows.py:59`); 10 actions
    (`core/flows.py:60-70`); condition kinds `level_at_least,
    actor_has_role, actor_lacks_role, channel_is, content_exact,
    content_prefix, content_contains, content_word`
    (`core/flows.py:103-108`). Anything outside is rejected at save
    (`core/flows.py:54-57`).
  - Hard caps in code, not rule rows: `MAX_CONDITIONS_PER_RULE = 3`
    (`core/flows.py:123`), `MAX_ACTIONS_PER_RULE = 3` (`:121`),
    `MAX_RULES_PER_EVENT = 5` (`:147`), `MAX_SENDS_PER_FIRE = 1`
    (`:152`), breakers 50 denials/60 s and 10 consecutive errors
    (`:159-161`).
  - Conditions are flat AND: `conditions_match` is a single `all(...)`
    (`core/flows.py:1194-1195`); leaf evaluation is pure and
    side-effect-free in `condition_matches` (`core/flows.py:1160-1191`).
  - Parser: `f.flow add` splits the rest on `|` into segments
    (`Commands/flows.py:195`); each condition is its own `key=value`
    segment (`Commands/flows.py:216-246`), each action is an
    `action=` segment (`Commands/flows.py:252-256`); `text=` (and
    content literals) consume the rest of their segment
    (`Commands/flows.py:185-186, 240-246, 286-290`).
  - Kill-switch pattern: global `FLOW_ENABLED` default OFF
    (`core/flows.py:305-312`) plus per-feature env gates, each
    default OFF and independent — `FLOW_CONTENT_TRIGGERS_ENABLED`
    (`core/flows.py:315-323`), `FLOW_CHAINING_ENABLED`
    (`core/flows.py:326-335`), `FLOW_INVOKE_ENABLED`
    (`core/flows.py:448-456`). Rules using a gated kind deny
    `feature_off` at dispatch (`core/flows.py:1786-1790`).
  - Storage: `conditions_json VARCHAR2(4000)` / `actions_json` on
    `flow_rules` (`core/database.py:2522-2523`); tables created
    idempotently by `_ensure_flow_tables` (`core/database.py:2503-2504`);
    row mapping coerces non-list JSON to `[]`
    (`core/database.py:3631-3652`).

## 1. Recommendation up front

Ship Phase 4 as five independently gated slices, in this order
(ordered by added authority and by how much already exists):

| Slice | What | New authority? | New schema? |
|---|---|---|---|
| 4A (§3) | Channel-scoped content triggers (preset/example + docs) | **None** — condition, action and event already ship | No |
| 4B (§5) | Level role swap (parser sugar expanding to grant+revoke) | **None** — both actions already ship | No |
| 4C (§2) | Boolean AND/OR/NOT over existing conditions | None — widens matching only, caps unchanged | No (JSON in existing column) |
| 4D (§6) | Message-velocity alert: tracker + `send_embed` action | Low — new L0/L1 send kind, alert-only | No in v1 (in-memory tracker); persistent variant is §9-P2 |
| 4E (§4) | Voice/stream duration thresholds | Low — new conditions, (v2) new ticker event | No in v1 (in-memory sessions already exist) |

Rationale: 4A/4B are composition of shipped primitives and can ship
first at near-zero risk. 4C changes the evaluator, which is the
security core, so it goes after the free wins. 4D/4E introduce the
only new *state* (rolling windows, session timing) and the only new
*action kind* (`send_embed`); both are alert/condition-only in v1 and
never gain punitive authority without a separate approval (§6.4).

---

## 2. Boolean branching (AND/OR/NOT) — slice 4C

### 2.1 Data model and backward compatibility

Today a stored rule's `conditions` is a flat list whose meaning is
implicit AND (`core/flows.py:1194-1195`, `:3` "≤3 AND conditions").
`validate_rule` rejects more than `MAX_CONDITIONS_PER_RULE = 3`
(`core/flows.py:562-563`) and normalises each leaf via
`_validate_condition` (`core/flows.py:695-724`).

**Proposal (additive, no migration):** a condition entry may be
either

- a **leaf** — exactly today's shape, e.g.
  `{"kind": "content_contains", "literal": "selam"}`, or
- a **group** — `{"op": "or", "children": [...]}` or
  `{"op": "not", "children": [<one leaf>]}`.

Normalisation rules:

1. A stored flat list with no `op` key anywhere is a legacy rule and
   means implicit AND over leaves — **byte-identical behaviour, rows
   are never rewritten** until an admin edits the rule (and any edit
   to an enabled rule already returns it to `testing`,
   `core/flows.py:2327-2332`).
2. `validate_rule` gains a recursive `_validate_condition_node` that
   returns today's leaf shape for leaves and rejects: unknown `op`,
   empty `children`, `not` with ≠1 child, nesting depth > 2
   (group → leaf, or `not` → group → leaf), and **leaf count > cap**.
3. **Leaf cap stays 3 in v1** (`core/flows.py:123` unchanged). The
   graph transport already allows 5 (`GRAPH_MAX_CONDITIONS = 5`,
   `core/flows.py:742`) but conversion is held to the tighter rule cap
   (`core/flows.py:738-741`) — boolean v1 inherits that discipline:
   groups reorganise ≤3 leaves, they do not multiply them. Raising
   the leaf cap is a separate owner decision (D3, §7).
4. Top level remains implicit AND over its entries (leaves and
   groups). So `A AND (B OR C)` is
   `[A, {"op":"or","children":[B,C]}]` — 3 leaves, no precedence
   guessing anywhere in the evaluator.

`conditions_json VARCHAR2(4000)` (`core/database.py:2522`) comfortably
holds ≤3 leaves plus group wrappers; no DDL. Tampered rows (group in
a `not`, depth 99, 500 children) must fail closed at *fire* time too:
the evaluator (§2.3) treats any structurally invalid node as
no-match, mirroring `condition_matches` returning `False` for unknown
kinds (`core/flows.py:1191`).

### 2.2 Grammar (fits the existing pipe parser)

The parser splits on `|` (`Commands/flows.py:195`) and content
literals consume the rest of their segment (`Commands/flows.py:240-246`),
so **parentheses/`( )` syntax is rejected as a design**: literals may
legally contain parens and spaces, and a parenthesis grammar would
make `content_contains=hi (there)` ambiguous. Instead, two new
*segments* in the existing flat pipe grammar:

```
| group=any            # opens an OR group
| <conditions…>        # leaves inside the group
| group=end            # closes it
| not_<key>=<value>    # NOT wrapper on a single leaf
```

`not_` reuses every existing condition key with a prefix, parsed in
`parse_add_rest` (`Commands/flows.py:203-258`) before the plain-key
branches:

- `not_has_role=@X` → `{"op":"not","children":[{"kind":"actor_has_role","role_id":X}]}`
- `not_content_contains=selam` → NOT over that content leaf
- `not_channel_is=#genel`, `not_min_level=15` — allowed mechanically,
  but see the meaning warning below.

Examples (full commands):

```
f.flow add vip-genel | on=message_created | channel_is=#genel | group=any | content_contains=selam | content_word=merhaba | group=end | action=add_reaction emoji=👋
f.flow add sakin | on=member_join | not_has_role=@BotRolü | action=send_message text=hoş geldin {user}
```

Grammar errors are hard errors, never silent flattening:
`group=end` without `group=any`, nested `group=any`, unclosed group
at end of input, `not_` on an unknown key → `unknown_option` /
new reason keys (`bad_group`), in the same style as the existing
missing-`|` rejection (`Commands/flows.py:207-214`).

Semantic warning to document in help: `not_min_level=15` on a
`level_up` event interacts with crossing semantics
(`new >= threshold and old < threshold`, `core/flows.py:1167-1171`) —
NOT(never-crossed-15) is true on *every* level_up below 15-step, so
the rule fires repeatedly unless a cooldown is set. v1 keeps it
legal (admin-authored, dry-run visible) but help text must say so.

### 2.3 Engine semantics (`core/flows.py`)

- `conditions_match(conditions, event)` (`core/flows.py:1194-1195`)
  becomes: `all(_eval_node(n, event, budget) for n in conditions)`
  where `_eval_node` recurses over `op`/`children` and delegates
  leaves to the unchanged `condition_matches` (`core/flows.py:1160`).
  Top-level AND short-circuits exactly as `all()` does today;
  inside `or`, first-true short-circuits. Evaluation is pure (no
  state mutation), preserving the leaf contract.
- **Eval-cost budget:** one shared leaf budget per rule evaluation,
  initialised to the leaf cap (3) at validation; the evaluator
  decrements per leaf evaluated and returns `False` when exhausted.
  Worst case per dispatch is unchanged: ≤3 leaf evaluations, each
  content leaf capped at `CONTENT_EXAMINE_MAX_CHARS = 2000` examined
  chars (`core/flows.py:110`, `:1130`). Cost stays O(1) and tiny;
  no new DoS surface. (If D3 raises the cap to 5 later, the same
  budget bounds it.)
- **Dispatch integration:** `dispatch_decisions` calls
  `conditions_match` once per rule (`core/flows.py:1791`) — unchanged
  call site, unchanged caps around it (`MAX_RULES_PER_EVENT`,
  `core/flows.py:1803-1806`; limiter spend only after a match,
  `core/flows.py:1811-1817`; breakers untouched,
  `core/flows.py:2072+`).
- **Two flat-list assumptions must become tree walks** (security,
  not cosmetics):
  1. `_rule_has_content_condition` (`core/flows.py:1155-1157`) drives
     both the content kill-switch denial (`core/flows.py:1786-1790`)
     and the internal-hop closure (`core/flows.py:1784-1785`). If it
     stops at top-level leaves, a `content_*` leaf nested in an
     `or`/`not` group would **bypass `feature_off` and hop
     closure**. It must walk the tree.
  2. `_synthetic_event` (`Commands/flows.py:2931-2947, 2963-2967`)
     builds dry-run events by iterating flat conditions (level,
     channel, roles, content literals). With groups it must collect
     leaves recursively — and for `not` leaves it must *not* satisfy
     them (a dry run that "satisfies" `not_has_role` by adding the
     role would be a lying preview). Rule: synthetic event satisfies
     positive leaves in AND positions, leaves `not`-wrapped leaves
     unsatisfied, and for OR groups satisfies the first child only.
- A rule whose tree contains any group denies `feature_off` under a
  new per-feature switch (§11) until boolean is deliberately enabled;
  stored such rows (only creatable post-approval) stay inert while
  the switch is off, exactly like invoke rows today
  (`core/flows.py:448-456`).

### 2.4 Graph-editor impact

The graph layer today is a **single linear chain**: branching edges
are rejected with reason `branching` (`core/flows.py:935-936`), the
module contract says anything branching is rejected, never dropped
(`core/flows.py:727-735`), and `rule_to_graph` emits a flat
left-to-right chain (`core/flows.py:778-819`). The web editor mirrors
this (`web/dashboard/src/components/FlowGraphEditor.jsx:50-51` three
node types; param keys mirror `GRAPH_PARAM_KEYS`,
`FlowGraphEditor.jsx:18`).

Impact plan (no silent loss):

- `rule_to_graph` learns a recursive layout for groups **only for
  viewing**: group nodes (`type:"group"`, `params.op`) with generated
  positions. A boolean rule opened in the editor displays truthfully.
- `validate_graph` keeps rejecting branching in v1 with the existing
  `branching` reason; the API surfaces it verbatim today
  (`FlowGraphEditor.jsx:287`). Saving a boolean rule *from the graph*
  requires a phase-2 editor change (group containers, edge semantics
  for OR/NOT) — explicitly out of v1 scope, listed as D4.
- `GRAPH_PARAM_KEYS` (`core/flows.py:750-769`) gains no new leaf keys
  (boolean adds none); group nodes carry only `op`.

---

## 3. Channel-scoped content triggers — slice 4A (already expressible)

Owner example: "in #channel, message containing 'selam' → reaction".

**Ground truth: every piece already ships.** Verification chain:

- Event `message_created` exists (`core/flows.py:59`) and is emitted
  for guild human messages, gated by `content_triggers_enabled()`
  (`Events/messages.py:190-191`, `Events/messages.py:206-209`), with
  raw content handed over in-memory only (`Events/messages.py:180-181`;
  the view is capped at build time, `Commands/flows.py:3032-3035`).
- `channel_is` condition: parser segment `channel_is=`/`kanal=`
  (`Commands/flows.py:231-235`), snowflake validation
  (`core/flows.py:706-709`), match on `event.channel_id`
  (`core/flows.py:1176-1177`).
- `content_contains` condition: parser (`Commands/flows.py:236-246`),
  literal validation ≤128 chars, no controls (`core/flows.py:710-720`),
  matching in `content_match` (`core/flows.py:1115-1152`), gated to
  `message_created` events with a guild and a non-command message
  (`core/flows.py:1178-1190`).
- `add_reaction` action: parser (`Commands/flows.py:325-335`), emoji
  validation (`core/flows.py:630-640`, `:670-682`), execution against
  the triggering message or a fetched `(channel, message_id)`
  (`Commands/flows.py:1675-1696`).

So the owner example is, today:

```
f.flow add selam-tepkisi | on=message_created | channel_is=#genel | content_contains=selam | action=add_reaction emoji=👋
```

(For "the word selam" use `content_word=selam` — bounded occurrence,
`core/flows.py:1137-1149` — instead of `content_contains`.)

**Phase-4 design for 4A is therefore deliberately small:**

1. Ship this as a documented preset/example in help + docs (the
   `f.flow add` docstring examples are at `Commands/flows.py:180-183`
   and are the surface snapshot-mirrored elsewhere). No new condition
   kind, no new action, no schema.
2. Document the three shipped caveats admins will hit:
   - **Case-sensitive**: `content_match` is case-sensitive by design
     (`core/flows.py:1116`); `Selam` does not match literal `selam`.
     A case-insensitive variant is a new matcher mode — deferred,
     D5; do not silently lowercase (Turkish İ/i folding is
     locale-sensitive and would need its own design).
   - **Command-prefixed messages never content-match**
     (`core/flows.py:1185-1186`); the event still emits for
     non-content rules (`Events/messages.py:177-179`).
   - **Content rules on internal flow hops are closed silently**
     (`core/flows.py:1165-1166`, dispatch `core/flows.py:1784-1785`),
     and while `FLOW_CONTENT_TRIGGERS_ENABLED` is off they deny
     `feature_off` (`core/flows.py:1786-1790`).
3. Reaction targeting decision (D6): `_execute_reaction` honours an
   action-level `channel_id` by fetching the message there
   (`Commands/flows.py:1687-1691`). For a channel-scoped rule that
   channel should be the event channel; a mismatched channel makes
   the fetch fail (caught, returns `False`, `Commands/flows.py:1691-1696`
   via the caller's exception path). Recommendation: at save time,
   warn/deny when a `channel_is` condition and an `add_reaction`
   `channel_id` disagree — a validation-time consistency check, no
   engine change.
4. Rate behaviour is already safe: content rules floor per-(rule,
   actor) cooldown at 5 s in dispatch (`core/flows.py:1855-1858`)
   on top of the generic limiter (`core/flows.py:1859-1874`).

Graph impact: none — linear chain `trigger → channel_is →
content_contains → add_reaction` is exactly today's shape
(`core/flows.py:788-819`).

---

## 4. Voice-duration thresholds — slice 4E

Owner ask: "X minutes/hours in voice, or streamed X hours → VIP role".

### 4.1 Ground truth: what exists

- Sessions are **in-memory, keyed by member only**:
  `self.sessions: {member_id: join_timestamp}` set on join
  (`Events/voice.py:48`, `:292`), popped on leave with
  `duration_minutes = diff // 60` computed (`Events/voice.py:322-334`).
- `voice_leave` flow events carry that duration: emission passes
  `duration_minutes` (`Events/voice.py:352-353`) into
  `build_event`, which stores it **only under
  `values["duration_minutes"]`** (`Commands/flows.py:3023-3024`) —
  there is no top-level event key today. `{duration}` renders from
  values (`core/flows.py:1086-1089`, var table
  `core/flows.py:244-252` — `"duration": ("voice_leave",)`).
- Channel **switch** emits `voice_leave` **without** duration and
  does not touch the session (`Events/voice.py:366-390` — the
  emission at `:390` passes no `duration_minutes`), then a fresh
  `voice_join`. So "duration" today means *time since entering any
  voice channel*, and a switch silently restarts the clock's
  *reporting* (session continues from original join, but the
  switch's leave event reports nothing).
- Stream toggling is observed (`before.self_stream != after.self_stream`,
  `Events/voice.py:413-415`) for logging only (`Events/voice.py:423-431`);
  **no flow event is emitted and no stream-start timestamp is kept**.
- A second, independent session tracker exists for voice XP:
  `voice_sessions` in leveling (`Commands/leveling.py:603`), set when
  eligibility starts (`Commands/leveling.py:974`), popped on end
  with minutes credited (`Commands/leveling.py:977-983`), plus an
  hourly sync loop that credits and resets the start
  (`Commands/leveling.py:986-999`). Its eligibility **excludes AFK
  and deafened-non-streaming** (`Commands/leveling.py:961-968`)
  — unlike the flow session in `Events/voice.py`, which counts AFK
  time.
- Branch-restart blindness: sessions live in memory; after a bot
  restart `join_time` is `None` and duration is "unknown"
  (`Events/voice.py:322-324`).

### 4.2 Proposal v1 (leave-threshold, no ticker, no new event)

New condition kinds (leaves, evaluated like `level_at_least`):

```
{"kind": "voice_duration_at_least", "minutes": 60}              # on voice_leave
{"kind": "stream_duration_at_least", "minutes": 120}           # on voice_leave (v1: stream ended by leave)
```

- Semantics mirror level crossing (`core/flows.py:1167-1171`):
  true iff this leave's measured duration ≥ threshold. No
  "crossing while still inside" firing in v1 — the VIP role is
  granted *because the session ended having lasted ≥ X*, which is
  the only semantics triggerable from existing emission points
  without a ticker. (Pattern admins already use: leave → timeout,
  `core/flows.py:75-77`.)
- Bounds (code constants, new): `VOICE_DURATION_MIN_MINUTES = 1`,
  `VOICE_DURATION_MAX_MINUTES = 10080` (7 days). Validation in
  `_validate_condition` beside `level_at_least`
  (`core/flows.py:701-705`); event-type restriction beside the
  content restriction (`core/flows.py:570-572`): these kinds are
  legal only on `voice_leave` in v1.
- Engine: `condition_matches` reads duration from
  `event["values"]["duration_minutes"]` (the only place it exists
  today, §4.1) — or `build_event` additionally mirrors it top-level.
  Recommendation: mirror top-level in `build_event`
  (`Commands/flows.py:3023-3024` site) so conditions never reach
  into template `values`. `None`/absent duration (restart, switch)
  → `False`, fail-closed, consistent with `{duration}` rendering
  empty (`core/flows.py:1056-1062` docstring contract).
- Switch semantics need an explicit fix-or-document decision (D7):
  on switch, `Events/voice.py:390` should pass the *elapsed*
  duration (session start is still known) so a channel-hopper does
  not reset a threshold; or document that switches report nothing.
  Recommendation: pass elapsed — it is already computed identically
  on the leave path (`Events/voice.py:325-328`).
- Stream duration v1: track stream start beside `self.sessions`
  (new dict in `VoiceEvents.__init__`, `Events/voice.py:48` site),
  set on `self_stream` false→true (`Events/voice.py:413`), cleared
  on stream-off/leave/switch; on `voice_leave`, emit
  `stream_duration_minutes` analogously. **Counting rules decision
  (D7):** recommend adopting the leveling eligibility pair (exclude
  AFK; deafened counts only while streaming/video,
  `Commands/leveling.py:961-968`) for *duration* conditions, even
  though the legacy leave-duration includes AFK — mixing both in one
  condition would be unexplainable. This changes nothing for
  existing `{duration}` rendering (kept as-is).
- Dry-run: `_synthetic_event` (`Commands/flows.py:2917-2983`) must
  set `duration_minutes = threshold` for these kinds (today it sets
  none; its docstring at `Commands/flows.py:2923-2924` notes
  duration renders empty — that behaviour changes only for rules
  using the new kinds).

### 4.3 Proposal v2 (deferred): threshold reached *while inside* voice

Granting VIP at minute 60 to a member still sitting in voice
requires a periodic checker. Precedent exists: leveling already runs
an hourly task over its sessions (`Commands/leveling.py:986-999`,
task started `:613`). A v2 `voice_duration_reached` event would:

- be emitted by a `tasks.loop` in `Events/voice.py` (proposed:
  every 60 s) scanning active sessions — O(active voice members)
  per tick, bounded by guild size, no DB;
- carry crossing state per (guild, member, rule-threshold) in memory
  so it fires once per session per threshold (else every tick
  re-fires; dispatch limiter would mask but not fix semantics);
- be a **new event kind** in `EVENTS` (`core/flows.py:59`) — the
  expensive part is not emission, it is touching the closed event
  vocabulary, template-var table (`core/flows.py:244-252`), graph
  trigger validation (`core/flows.py:878`), and catalogs.

Recommendation: **defer v2**; ship v1 leave-thresholds first (D8).
If the owner wants in-voice granting, v2 is a follow-up design card.

### 4.4 Privacy / security gates

- **No persistence in v1**: session timestamps stay in the existing
  in-memory dicts (`Events/voice.py:48`). Voice presence is
  behavioural data; persisting per-member voice timelines in a new
  table is proposal §9-P1 and requires separate approval (retention,
  deletion-on-member-leave, guild-only scoping). Restart ⇒ unknown
  duration ⇒ condition false (fail-closed, §4.1).
- **No content/PCAP risk**: durations are integers; nothing about
  *what was said* exists anywhere in this design.
- **Eval cost**: O(1) integer compare per `voice_leave` dispatch;
  v2 ticker is O(active sessions)/tick and gated by its own switch.
- New per-feature switch `FLOW_VOICE_DURATION_ENABLED` (§11): rules
  using the new kinds deny `feature_off` while off (same dispatch
  pattern, `core/flows.py:1786-1790`, via the tree-walked gated-kind
  check from §2.3).

---

## 5. Level-reached role swap (revoke A → grant B) — slice 4B

Owner ask: "level X reached → revoke role A, grant role B".

### 5.1 Ground truth: already expressible with shipped actions

- `level_up` emission happens at the level write in leveling
  (`Commands/leveling.py:852-855`, `level=new_level, old_level=level`),
  wrapped so flow failure never breaks leveling
  (`Commands/leveling.py:856-857`).
- `level_at_least` has **crossing semantics**:
  `new_level >= threshold and old_level < threshold`
  (`core/flows.py:1167-1171`) — a member grinding from 15→16→17 does
  not re-fire a `min_level=15` rule. This is exactly "reached".
- Both actions ship: `grant_role` / `revoke_role` are L1
  (`core/flows.py:73-74`), validated as snowflake role ops
  (`core/flows.py:604-608`), executed idempotently — granting a held
  role or revoking an unheld role is a no-op success, not a Discord
  call (`Commands/flows.py:1619-1632`).
- Ceiling per role op: elevated-permission roles are ungrantable
  (`core/flows.py:1321-1323` over `ELEVATED_ROLE_PERMISSIONS`,
  `core/flows.py:169-172`); owner and bot must hold Manage Roles /
  Administrator live at fire time and sit above the target role
  (`core/flows.py:1328-1343`). A swap rule therefore gets *both* ops
  ceiling-checked independently — two chances to deny, both fail
  closed. Note the asymmetry: the elevated check applies to grant
  only (`core/flows.py:1321-1322`); revoking an elevated role still
  needs the position/manage checks (`core/flows.py:1328-1343`), which
  is the safe direction.
- Action budget: swap = 2 of `MAX_ACTIONS_PER_RULE = 3`
  (`core/flows.py:121`), and `MAX_ROLE_OPS_PER_FIRE = 3`
  (`core/flows.py:122`) covers it even in a 3-action rule.
  `level_up` + `min_level=` + revoke + grant + optional
  `send_message` announcement all fit in one rule today:

```
f.flow add seviye10-vip | on=level_up | min_level=10 | action=grant_role role=@VIP | action=revoke_role role=@YeniÜye | action=send_message text=tebrikler {user} {role}
```

### 5.2 Design choices (no new action kind)

1. **Ordering (D9): grant-first, then revoke.** Actions execute in
   list order (`dispatch_decisions` iterates `rule.actions` in order,
   `core/flows.py:1828`). Grant-B-then-revoke-A leaves the member
   holding both roles if the revoke then fails (429/missing role) —
   recoverable, visible, no permission gap. Revoke-first risks a
   member with *neither* role if the grant fails. The 429 backoff
   machinery already exists (`Commands/flows.py:1655-1666`) but it
   does not retry the failed op within the fire; error-breaker
   suspension after 10 consecutive errors (`core/flows.py:161`) is
   the backstop, unchanged.
2. **Parser sugar only (optional, D10):** accept
   `action=swap_role from=@A to=@B` in `_parse_action_segment`
   (`Commands/flows.py:279`+) and expand it **at parse time** into
   the two stored actions `[grant_role B, revoke_role A]`. Stored
   form stays today's two actions — zero engine/schema change, and
   the ceiling layer sees two ordinary ops. Recommended if admins
   find the two-line form error-prone; pure sugar either way.
3. **Interaction with leveling's own role rewards (must document):**
   leveling grants the level-reward role *after* emitting `level_up`
   (`Commands/leveling.py:902-907` vs emission `:852-855`). So in the
   same `add_xp` call: flow swap fires first, then leveling adds the
   reward role. A swap rule revoking the *same* role leveling is
   about to grant for this level would be silently undone. Design
   constraint to document + (proposed) save-time warning when the
   revoke target equals `level_rewards[level]` for the rule's
   `min_level` (`Commands/leveling.py:607, 658-664` load site):
   "this revoke will be overwritten by the level reward for this
   level". Moving emission after the reward grant is a leveling
   behaviour change — out of scope here, flagged for owner (D11).

No new condition, event, action in the engine; no schema; no new
kill-switch (the swap uses only shipped kinds — it inherits
`FLOW_ENABLED`, `core/flows.py:305-312`, alone). Graph impact: none
(linear chain; `{role}` resolves from the rule's own configured
grant/revoke role, `core/flows.py:1986-1992` area).

---

## 6. Message-velocity alerts — slice 4D

Owner ask: "≥20 msgs in 3 min → editable embed to log channel",
explicitly so admins can build *new warnings* on top.

### 6.1 Ground truth: the pieces and the gaps

- **No velocity primitive exists in flows.** Conditions are pure
  functions of one event (`core/flows.py:1160-1195`); nothing counts
  past events. `message_created` *is* emitted per human guild
  message (`Events/messages.py:206-209`) but early-returns when
  content triggers are off (`Events/messages.py:190-191`) — velocity
  tracking must not piggyback on that gate (see §6.3).
- **A counting precedent exists in automod, with hard-coded
  behaviour:** antispam keeps `spam_history[guild][user] = [timestamps]`
  in memory (`Commands/automod.py:138`), appends+prunes to a 4-second
  window per message (`Commands/automod.py:504-508`), fires at ≥5
  (`Commands/automod.py:509`), and a 5-minute cleanup loop deletes
  empty entries (`Commands/automod.py:164-173`). The flow version
  generalises *count/window/threshold* into admin config and replaces
  the hard-coded timeout with an alert action. It must not silently
  double-fire alongside automod antispam — both can coexist; the
  alert is informational (§6.4).
- **No embed action exists.** `send_message` sends rendered *content*
  with all mentions off (`Commands/flows.py:1597-1602`) and is capped
  at 1 send per fire (`core/flows.py:152`, enforced `:1834-1840`).
  `EmbedBuilder` (`core/embed.py:28-96`) does **no length or content
  enforcement** — setters pass straight to `discord.Embed`
  (`core/embed.py:37-41, 53, 67, 73`) — so embed limits must be
  enforced by the new validator, not assumed from the builder.
- **No warn action exists.** `warn` is a moderation command inserting
  into a `warns` table (`Commands/administration/moderation.py:1116`,
  `:1146`); flows cannot write it (`ACTIONS` closed list,
  `core/flows.py:60-70`). Today's only bridge is `invoke_command`
  (§6.4).

### 6.2 Data model proposal

New condition kind (leaf, legal only on `message_created`):

```
{"kind": "message_velocity_at_least", "count": 20, "window_seconds": 180}
```

- Bounds (new code constants): `count` 2…100,
  `window_seconds` 10…3600. Validation beside other leaves
  (`core/flows.py:695-724`); event restriction beside
  `core/flows.py:570-572`.
- **Evaluation is stateful, so it cannot live in `condition_matches`
  as a pure function of the event.** Design: the tracker computes,
  per message, an ephemeral event field (same pattern as
  `_content_match_view`, `Commands/flows.py:3029-3035`):
  `event["values"]["message_count_in_window"]` (top-level mirror
  recommended, §4.2). The leaf then compares count ≥ threshold —
  pure again at dispatch.
- **Crossing-only firing (critical):** the 20th message in-window
  fires; messages 21, 22, … must not each fire an alert. The tracker
  reports `count_in_window` *and* the leaf is defined as
  `prev_count < count_threshold <= count` — i.e. the crossing
  pattern of `level_at_least` (`core/flows.py:1171`) applied to a
  counter. After the window slides below threshold, a later re-cross
  fires again, subject to the rule cooldown floor below.

Tracker (in the Flows cog, beside emission — `Commands/flows.py:3060-3079`
`emit_flow_event` is the funnel, or in
`Events/messages.py:169-211`'s listener; recommendation: cog-side so
`Events/messages.py` stays a thin emitter):

- Key: `(guild_id, actor_id)` — per-actor velocity in the guild
  (all channels). Per-channel scope doubles keys and memory for a
  v1 nicety; deferred (D12).
- Value: `collections.deque` of timestamps, pruned from the left
  while older than the **maximum window among that guild's enabled/
  testing velocity rules**. Prune-on-append is O(expired); the
  automod precedent prunes by list-comprehension per message
  (`Commands/automod.py:506-508`) — deque popleft is strictly better
  and bounded.
- **Memory bound (hard):** one entry exists only for actors who sent
  within the window in a guild that *has* a velocity rule; deque
  length ≤ max configured `count` for that guild (timestamps older
  than the window are pruned on append, and a periodic sweep —
  automod's 5-min loop pattern, `Commands/automod.py:164-173` —
  deletes empty keys). Worst-case memory is therefore
  O(guilds-with-rules × actors-active-in-window × max-count), all
  code-capped (count ≤100). A guild with no velocity rule costs
  exactly one dict lookup per message and stores nothing.
- Bots never enter the tracker (emission already excludes bot
  authors, `Events/messages.py:186`; dispatch layer-1 bot-origin
  suppression, `core/flows.py:1755-1761`, is the second wall).
  Command-prefixed messages: decision D12 — recommendation **count
  them** (velocity is about volume, not content; the listener already
  computes `is_command_invocation`, `Events/messages.py:195-196`),
  document it.
- Restart loses windows (in-memory) — an alert may simply trigger
  slightly later after a restart. Acceptable, documented; persistent
  variant is §9-P2.

### 6.3 Emission gating (privacy)

The tracker must run **only** when `FLOW_MESSAGE_VELOCITY_ENABLED`
is on (§11) — counting behaviour when the feature is off would be
collecting data with no use. Note the deliberate separation from
`Events/messages.py:190-191`: a guild must be able to run velocity
alerts with content triggers off, and vice versa. The listener's
early return therefore needs a second, independent gate check for
the velocity path (design note for implementation; no code here).

### 6.4 The alert action: `send_embed`, and the "new warnings" path

New action kind proposal:

```
{"kind": "send_embed", "channel_id": "<snowflake log channel>",
 "title_template": "Hız uyarısı", "description_template": "{user} 3 dakikada 20 mesajı aştı",
 "color": "red"}
```

- **Tier:** recommend **L1** alongside `send_message`'s neighbours
  (`core/flows.py:71-102` table) — it is a *send*, but into a
  designated log channel with admin-authored templates; if the owner
  prefers L0 parity with `send_message` (`core/flows.py:72`), D13.
  Either way it joins `SEND_MESSAGE_ACTIONS` (`core/flows.py:153`)
  so the one-send-per-fire cap (`MAX_SENDS_PER_FIRE`,
  `core/flows.py:152,1834-1840`) covers `send_message` +
  `send_embed` + `invoke_command` *combined* — an alert rule cannot
  fan out to three channels in one fire.
- **Required target:** `channel_id` mandatory (no event-channel
  default) — velocity alerts belong in a log channel, and forcing
  the choice at save time prevents accidental public shaming in the
  channel where the member posted. Execution resolves the channel
  live and fails (returns `False`, breaker-visible) if deleted —
  same failure posture as `send_message` (`Commands/flows.py:1591-1602`).
- **Colour:** closed palette enum (`red/yellow/green/blue/purple/
  teal/blurple/grey`), validated at save; no free-form hex from
  admins in v1 (house pattern: closed vocabularies,
  `core/flows.py:54-57`).
- **Usage example (the owner's ≥20/3min):**

```
f.flow add hiz-uyarisi | on=message_created | message_velocity=20/180 | action=send_embed channel=#mod-log color=red title=Hız uyarısı text={user} 3 dk içinde 20 mesajı aştı
```

(Grammar: a `message_velocity=<count>/<window_seconds>` segment —
one segment, slash-separated, parsed like other `key=value`
segments; `title=` consumes to end-of-segment like `text=` does,
`Commands/flows.py:286-290`. Exact token layout is implementer's
choice within these constraints — D12.)

**Sanitisation (embed-specific):**

1. Title/description templates go through the existing save-time
   template validation (`validate_template`, `core/flows.py:986-1000`)
   and single-pass render with escaping (`render_template` +
   `_escape_value`, `core/flows.py:1019-1042`): user-derived values
   are control-stripped, mass-mention-broken, markdown-escaped, and
   name values capped (`MAX_NAME_CHARS`, `core/flows.py:1040-1042`).
   The final-output mass-mention pass (`core/flows.py:1095-1100`)
   applies unchanged.
2. **Discord embed limits enforced in the new validator** (platform
   limits, not present in `EmbedBuilder`, §6.1): title ≤256,
   description ≤4096, total ≤6000 characters across title+
   description+footer — checked on the *rendered* string at fire
   time (`rendered_too_long` pattern, `core/flows.py:1103-1105`),
   because escaping can lengthen output.
3. **No `{content}` variable, ever**: message content is never a
   template value (by design, `core/flows.py:1179-1180`,
   `Commands/flows.py:3029-3031`). The velocity embed therefore
   cannot quote the member's messages — by construction, not by
   policy promise.
4. Execution passes `allowed_mentions` all-false exactly like
   `send_message` (`Commands/flows.py:1599-1601`) — belt and braces
   even though embed text does not ping.
5. **Links:** admin template literals may contain URLs (they are
   admin-authored, save-time validated company-wide for other
   templates); user-derived values cannot inject a URL because
   they are escaped data (§6.4.1) and no user value carries raw
   message text (§6.4.3). No extra URL filter in v1.

**"Usable by admins for new warnings" — honest scope:**

- v1 delivers an **alert**, not a warn record. The embed lands in the
  log channel; a moderator warns manually (`moderation.py:1146`
  path). This is the safe ship.
- A future `record_warn` action (insert into `warns`) is **L2-class
  punitive authority** and must not ship as a silent rider: the
  codebase itself flags that the hash-bound second-admin approval
  machinery (M-12/RES-1 §4.8) is **not present on this base**
  (`core/flows.py:91-100`), and `invoke_command` — the only existing
  bridge that *could* reach warn-like leaves — is L2, single-leaf,
  default-off (`core/flows.py:91-102, 448-456`) with exactly one
  read-only leaf registered (`core/flows.py:402-435`). Any
  warn-writing path is therefore a separate owner decision (D14)
  gated on that approval machinery, not part of 4D v1.

### 6.5 Cooldowns, caps, failure posture

- New code floor: velocity rules get a per-(rule, actor) minimum
  cooldown (proposed 300 s, constant `VELOCITY_MIN_COOLDOWN_SECONDS`)
  applied like the content-rule floor (`core/flows.py:1855-1858`) —
  re-crossing inside the window after a slide cannot re-alert a
  mod-log every few minutes.
- Log-channel deleted/moved: execution fails → existing error/target
  breakers suspend the rule after their thresholds
  (`core/flows.py:159-165, 2072+`) with the standard safeguard
  notices; no new failure machinery.
- Velocity conditions on `message_created` interact with §2 groups:
  they are ordinary leaves (counted in the leaf cap); a velocity
  leaf inside an `or` group still uses the tracker's crossing field.
  A velocity leaf inside `not` is **rejected at save** (NOT of a
  rate is meaningless and would fire on every ordinary message).

---

## 7. Decision list for the owner

Each item: recommendation first. Nothing ships without its decision.

- **D1 — Slice order.** Approve §1 order (4A presets → 4B swap sugar
  → 4C boolean → 4D velocity → 4E voice-duration)? *Recommend: yes.*
- **D2 — Boolean grammar.** Pipe-segment `group=any … group=end` +
  `not_<key>=` (§2.2), no parenthesis syntax? *Recommend: yes.*
- **D3 — Leaf cap under groups.** Keep `MAX_CONDITIONS_PER_RULE = 3`
  (`core/flows.py:123`) for boolean v1, or raise to the graph
  transport's 5 (`core/flows.py:742`)? *Recommend: keep 3; raise later
  with eval-cost data.*
- **D4 — Graph editor scope.** Boolean rules view-only in the editor
  v1 (save-via-graph deferred, `branching` rejection kept)? *Recommend: yes.*
- **D5 — Content case-sensitivity.** Keep case-sensitive matching
  (`core/flows.py:1116`) and document it, or commission a
  case-insensitive mode next? *Recommend: keep + document.*
- **D6 — Reaction channel consistency.** Deny save when
  `channel_is` ≠ `add_reaction` channel (§3.3)? *Recommend: deny.*
- **D7 — Voice duration semantics.** (a) Leave-only v1 (§4.2) vs.
  in-voice ticker v2 (§4.3); (b) adopt leveling eligibility (exclude
  AFK, deaf rules) for duration conditions; (c) pass elapsed
  duration on channel switch instead of nothing
  (`Events/voice.py:390`)? *Recommend: leave-only v1; adopt leveling
  eligibility; pass elapsed on switch.*
- **D8 — Streaming duration.** Track stream sessions to offer
  `stream_duration_at_least` on leave (§4.2), or defer entirely?
  *Recommend: include — it is ~30 lines beside `self.sessions`.*
- **D9 — Swap ordering.** Grant-then-revoke (§5.2)? *Recommend: yes.*
- **D10 — `swap_role` parser sugar** (§5.2.2)? *Recommend: yes,
  parse-time expansion only.*
- **D11 — Level-reward collision.** Save-time warning when a swap
  revokes the same level's reward role (§5.2.3), or leave documented
  only? *Recommend: warning.*
- **D12 — Velocity scope/token.** Per-(guild, actor) v1 (all
  channels); count command-prefixed messages; `message_velocity=
  <count>/<window>` segment syntax (§6.2/6.4)? *Recommend: yes to all.*
- **D13 — `send_embed` tier.** L1 (recommended) or L0 parity with
  `send_message` (§6.4)? *Recommend: L1.*
- **D14 — Warn-writing future.** Confirm explicitly out of scope for
  4D v1, gated on the missing M-12 approval machinery
  (`core/flows.py:91-100`)? *Recommend: confirm.*
- **D15 — Persistent state (§9).** Approve *in-memory-only* v1 for
  voice sessions (§4.4) and velocity windows (§6.2), with P1/P2 as
  separately-approved follow-ups? *Recommend: yes.*
- **D16 — Kill-switch names/defaults** (§11): five new env gates, all
  default OFF, boolean/velocity/voice-duration/embed each deny
  `feature_off` when off? *Recommend: yes.*

## 8. Security gates (cross-cutting, all slices)

1. **Eval-cost budget.** Every new evaluator path is bounded by
   code constants before it touches data: boolean leaves ≤ cap
   (§2.3), content examined ≤2000 chars (`core/flows.py:110,1130`),
   velocity deque ≤ max-count with window pruning (§6.2), voice
   duration O(1) (§4.4). No rule row can widen any bound — caps live
   in code (`core/flows.py:117-118` house comment).
2. **Closed vocabularies only.** New kinds join `CONDITION_KINDS`
   (`core/flows.py:103-106`) / `ACTIONS` (`core/flows.py:60-70`) /
   `ACTION_TIERS` (`core/flows.py:71-102`) explicitly; save-time
   denial and fire-time re-validation both apply (tampered rows are
   a tested threat class throughout, e.g. `core/flows.py:1829-1840`).
3. **Feature-off denials go through the tree-walked gated-kind
   check** (§2.3) — a gated leaf nested in `or`/`not` must deny
   `feature_off` exactly like a top-level leaf does today
   (`core/flows.py:1786-1790`), and must close silently on internal
   hops (`core/flows.py:1784-1785` pattern).
4. **Breakers unchanged.** Denial storm (50/60 s), consecutive-error
   (10), and target-missing (3) suspension (`core/flows.py:159-165,2072+`)
   cover all new kinds with no new thresholds to tune.
5. **No new authority.** 4A/4B add none. 4C widens matching only.
   `send_embed` (§6.4) is a send into an admin-chosen channel under
   the shared one-send cap. No punitive kind, no warn write, no
   generic command dispatch is introduced by any slice.
6. **Privacy.** Content: ephemeral view only, never stored, never a
   template var (`core/flows.py:1179-1180`; `Commands/flows.py:3029-3035`).
   Voice: in-memory timestamps only in v1 (§4.4). Velocity:
   timestamps of message *times* only — no content, no channel
   text — and tracking exists only while its switch is on (§6.3).
   Audit rows remain metadata+hashes only (`core/flows.py:34-35`);
   none of the new slices changes what `flow_executions` stores.
7. **Dry-run honesty.** `_synthetic_event` changes are specified per
   slice (§2.3 `not`/OR handling, §4.2 duration). A dry run must
   never report `executed` for a rule whose gated kind is off — it
   reports `feature_off`, matching live dispatch.

## 9. DB schema proposals — approval-gated, none silent

**v1 of every slice needs zero DDL.** Boolean trees, channel/content
conditions, swap pairs and velocity/embed params all serialise into
the existing `conditions_json`/`actions_json VARCHAR2(4000)` columns
(`core/database.py:2522-2523`) under the ≤3-leaf / ≤3-action caps.

The following are **flagged proposals requiring explicit owner
approval before any `_ensure_flow_tables` change**
(`core/database.py:2503-2674`, whose guarded-ALTER precedent at
`:2641-2655` shows the *mechanics* — it is not blanket authorisation):

- **P1 — Persistent voice sessions** (`flow_voice_sessions`:
  guild, member, joined_ts, stream_started_ts). Needed only if
  restart-surviving durations are wanted (§4.3 v2 ticker would also
  need crossing state). Privacy review required: retention window,
  purge on member-leave/guild-remove, never exported to audit.
- **P2 — Persistent velocity windows** (`flow_velocity_windows` or
  guard-state rows in the `flow_guard_state` style,
  `core/database.py:2603-2613`). Needed only if alerts must survive
  restarts exactly. In-memory v1 (§6.2) is recommended instead.
- **P3 — Embed colour/title columns**: explicitly **not proposed** —
  embed params live inside `actions_json` like every other action's
  params (`core/flows.py:584-667`).

No proposal above may be implemented silently as part of a slice;
each is its own approval (D15).

## 10. Graph-editor impact (summary)

| Slice | Rule (flat) | Editor view | Editor save |
|---|---|---|---|
| 4A channel/content | linear today | unchanged | unchanged |
| 4B swap | linear today | unchanged | unchanged |
| 4C boolean | tree (§2.1) | generated group layout, view-only (§2.4) | still rejects `branching` (`core/flows.py:935-936`) until editor phase 2 (D4) |
| 4D velocity/embed | new leaf + action kinds | new palette entries mirror `GRAPH_PARAM_KEYS` (`core/flows.py:750-769`); limits surface via catalog (`web/api/main.py:3370-3374`) | linear chain, unchanged shape |
| 4E voice-duration | new leaf kinds | palette entries + param keys | linear chain, unchanged shape |

The API endpoints (`web/api/main.py:3721-3766` PUT graph,
`:3827+` dry-run) and the editor's verbatim-reason display
(`FlowGraphEditor.jsx:287`) need no changes for 4A/4B/4D/4E. `rule_to_graph`
(`core/flows.py:778-819`) is the only conversion function touched,
and only for 4C viewing.

## 11. Rollout: kill-switches (all default OFF)

Existing, unchanged: `FLOW_ENABLED` (`core/flows.py:312`),
`FLOW_CONTENT_TRIGGERS_ENABLED` (`core/flows.py:323`),
`FLOW_CHAINING_ENABLED` (`core/flows.py:335`),
`FLOW_INVOKE_ENABLED` (`core/flows.py:456`).

Proposed new per-feature gates, same helper shape
(`core/flows.py:315-323` pattern), each **default OFF**, each
independently flippable, each denying `feature_off` at dispatch
while off:

| Gate | Covers | Off behaviour |
|---|---|---|
| `FLOW_BOOLEAN_CONDITIONS_ENABLED` | any rule whose tree contains `op` | rule denies `feature_off` per action (§2.3) |
| `FLOW_VELOCITY_ENABLED` | velocity leaf + tracker itself (§6.3) | no tracking; rules with the leaf deny `feature_off` |
| `FLOW_EMBED_SEND_ENABLED` | `send_embed` action | action denies `feature_off`; `send_message` unaffected |
| `FLOW_VOICE_DURATION_ENABLED` | voice/stream duration leaves (§4) | leaves' rules deny `feature_off`; `{duration}` rendering unaffected |

4A needs **no new gate** (content already sits behind
`FLOW_CONTENT_TRIGGERS_ENABLED`). 4B needs **no new gate** (shipped
kinds only). Rollout order = §1 order; each slice's gate is flipped
only after its dry-run/test pass, per slice, never bundled.

## 12. Testing commitments (for the implementation cards)

- RED-first pins in the existing suites' style
  (`tests/test_flows_p3_content.py`, `tests/test_flows_p3_chain.py`,
  `tests/test_flow_graph.py` are the neighbouring patterns):
  boolean tree-walk bypass attempts (`content_*` nested in `or`/`not`
  under `feature_off` and on hops), velocity crossing-only firing,
  tracker memory bound under a synthetic flood, embed rendered-length
  denial, voice-switch elapsed reporting, swap grant-failure ordering.
- Fuzz/corpus: extend the existing flow fuzzers rather than adding a
  new harness (`tests/flow_fuzz.py`).
- No behaviour change for pre-4 rules: a stored-rules corpus replay
  (existing rules → identical decisions) is the 4C acceptance gate.

---

*End of design. Implementation begins only on owner approval of §7.*

---

## 13. As-implemented status — 2026-12-15 (Phase-4 ship notes)

Appended 2026-12-15. This section records Phase 4 **as implemented**,
per slice branch, and supersedes the §11 gate proposals where the
implemented names differ. It is documentation only; the slice branches
below are not yet a single integrated tip on this ship-notes branch
(`night/flow6-shipnotes4`, branched from the design at
`night/flow6-p4design @b89407c9`). Test counts are the agent-report
counts supplied for these ship notes, not rerun here, except where a
row says otherwise.

| Slice | Branch @ commit | Grammar (as implemented) | Kill-switch env | Caps | Tests |
|---|---|---|---|---|---|
| bool | `night/flow6-bool @cef91974` | Canonical stored shapes: leaf unchanged; `{op: or\|not, children}` groups. Chat parser: `group=any … group=end`, `not_<key>=`; aliases `any_of=` / `or=` / `!` map to canonical, and alias stored shapes (`any_of` group, `not:true` leaf) are accepted and normalised at validate/fire/graph time. Graph: one condition node per boolean entry (`kind=op`, params `op`+`children`), re-validated on conversion. | **None dedicated** (see Residuals). Only the pre-existing global `FLOW_ENABLED` gate applies. | ≤3 leaves total, *counting group leaves* (design D3); group nesting depth ≤2; fail-closed on unknown keys/ops/caps/depth, with a malformed sentinel so NOT/OR over garbage or hop-closed content never rescues. | 30 |
| burst | `night/flow6-burst @134e0ac2` | `msg_burst=<count>[/<window>]` (alias `message_velocity_at_least=`), on `message_created` only; window is bare seconds or `s`/`m`-suffixed. Crossing-only firing from a cog-owned in-memory rolling window per (guild, actor), monotonic injectable clock, timestamps only. | `FLOW_BURST_CONDITIONS_ENABLED`, **default OFF**; rules using the leaf deny `feature_off` while off. (Implemented name; the §11 proposal was `FLOW_VELOCITY_ENABLED`.) | count 1–100, window 1–600 s (core defaults 20 / 180 s for stored shapes missing a field); tracker ≤4096 actors (LRU-evicted), ≤100 timestamps per actor. | 22 |
| actoris | `night/flow6-actoris @ad293ab0` | `actor_is=<user>`: user mention, bare ASCII snowflake, or member name. Role/channel names and role mentions do **not** resolve as a user (`bad_actor`). Stored `{kind: actor_is, actor_id}`; fail-closed on missing/DM actor and on a tampered configured id. | None dedicated; global `FLOW_ENABLED` only. | `MAX_ACTOR_IS_PER_RULE = 3` (on top of the landing base's `MAX_CONDITIONS_PER_RULE = 3`). Non-ASCII digits in a snowflake are rejected. | 19 |
| voicetime | `night/flow6-voicetime @41e2bfdb` | `voice_minutes_at_least=<minutes>` / `stream_minutes_at_least=<minutes>`, on `voice_leave` only. Cumulative totals from the Flows cog's in-memory `VoiceTimeTracker` (no DB schema); internal hops strip the totals and never match. `levels.voice_time` is deliberately not reused (eligibility-filtered, per-segment truncation, flush-timing races, no stream counterpart). | `FLOW_VOICE_TIME_CONDITIONS_ENABLED`, **default OFF** (implemented name; §11 proposed `FLOW_VOICE_DURATION_ENABLED`). | 1–10080 minutes hard cap per kind (`VOICE_MINUTES_MAX` / `STREAM_MINUTES_MAX`), enforced identically in parser, `validate_rule`, `condition_matches`, and graph. | 29 |
| embed | `night/flow6-embed @5c797700` | Action `send_embed` (tier **L1**): `action=send_embed title= text= color= footer= channel=`; the same template variables render in `title=`/`text=`/`footer=`. Colour: closed palette names (`EMBED_COLORS`), `#RRGGBB` / `0xRRGGBB`, decimal string, or int 0–0xFFFFFF; anything else is `bad_color` at save. | None dedicated; global `FLOW_ENABLED` only. (The §11-proposed `FLOW_EMBED_SEND_ENABLED` was not implemented.) | Save-time literal caps: title ≤256 chars, description (`text=`) ≤4096, footer ≤2048; the same caps clip at render. Shares the existing `MAX_SENDS_PER_FIRE = 1` send bucket with `send_message`/`invoke_command`. | 11 |
| presets | `night/flow6-presets @61c41c5d` (stacked on embed `5c797700`) | Parser sugar only: `f.akıs ekle <name> from=<preset> [params…]` (pipes optional) expands to a plain rule dict through the normal validation/storage path — no new stored shape, no preset marker. `f.akıs templates` lists them. Shipped presets: `selam-reaction` (`channel= [emoji=] [content=]`), `level-swap` (`revoke_role= grant_role= [min_level=]`), `welcome-voice` (`[text=] [channel=]`). Burst/voice-time presets are deliberately **not** listed (their kinds live on sibling branches). | None dedicated; the expanded rule sits under the normal gates. | Inherits the normal rule caps; the shared preset `cooldown=` is 0–86400 s. | 20 |
| editor | `night/flow6-editor-p4 @1ef5e007` | Graph-editor catalog (`flowCatalog.js`, new): `PARAM_KEYS`+defaults for `actor_is` (`actor_id`), `msg_burst` (`count`/`window_seconds`), voice/stream minutes (`minutes`), and `send_embed` (`title`/`text`/`color`/`footer`/`channel_id`), with a closed `EMBED_COLORS` palette overridable via `catalog.embed_colors`. `or`/`not` are recognised for round-trip. Degrade-by-catalog: only kinds the live catalog advertises are shown/addable; `FALLBACK_CATALOG` is deliberately unchanged, so a failed/old catalog never advertises Phase-4 kinds; existing unadvertised nodes render as a disabled orphan + `kind_unavailable`. | None (frontend only; it surfaces the server's `FLOW_ENABLED` error, it does not set gates). | Boolean groups are **read-only (D4)**: op badge + flat child summaries on canvas and inspector, no palette entry, kind/param/delete/connect edits blocked — the editor cannot create malformed trees. Voice/stream minutes show a `voice_leave`-only hint when the trigger differs; `send_embed` shows a required-channel hint. | — not in the agent-report list supplied; the commit itself reports `flowCatalog.test.mjs` (4 tests) wired into `npm test`, 19/19 pass, vite build ok. |
| webbool | `night/flow6-webbool @a986d24e` | REST `FlowConditionIn` becomes leaf-or-group: `{op, children}` groups (`op ∈ {and, or, not}`, `not` = exactly 1 child; a group must not carry a leaf `kind`, a leaf must not carry `children`) plus Phase-4 leaf params `literal`, `count`, `window_seconds`, `minutes` (with `voice_minutes`/`stream_minutes` aliases), `actor_id`. `_flow_rule_payload` recurses; core `validate_rule` stays the sole authority on create/update. | None dedicated; global `FLOW_ENABLED` only. | Web model: group nesting depth ≤2 (`FLOW_CONDITION_MAX_GROUP_DEPTH = 2`); `children` list capped at 16 at the model layer. Ultimate leaf/depth validity is core `validate_rule` once integrated (see Residuals). | — not in the agent-report list supplied; the commit adds cases to `tests/test_flows_api.py`. |

### Known residuals (2026-12-15)

- **REST flat-create is leaf-only until webbool.** Before `webbool`,
  REST create/update accepted only flat leaf conditions. `webbool`
  adds the group + Phase-4 leaf shapes to the *web model*, but on its
  own base the core lacks boolean groups / `msg_burst` / voice-stream
  minutes / `actor_is` (sibling branches), so those payloads return
  `400 bad_condition` with nothing stored until webbool is integrated
  with the core slices — its tests assert the round-trip once core
  accepts.
- **Editor base lineage differs.** `editor @1ef5e007` is branched from
  `night/flow5-killswitch @4dbf2093` (the base the bool/actoris/design
  branches used), not from `b2415ec6` (`night/flow5-integration4`,
  the requested base, absent in that clone) and not directly from the
  design commit. For the same reason the slice parents are not uniform:
  burst/voicetime/embed/webbool sit on `b2415ec6`, presets is stacked
  on embed `5c797700`, and bool/actoris/editor/design sit on
  `4dbf2093`. Integration has to reconcile these lineages.
- **Voicetime in-memory restart loss.** Voice/stream totals live only
  in the Flows cog's in-memory `VoiceTimeTracker` (no DB schema), so a
  restart loses accumulated totals and any open segment.
- **Bool no kill-switch.** No dedicated env gate was implemented for
  boolean combinators (the §11-proposed `FLOW_BOOLEAN_CONDITIONS_ENABLED`
  is proposal only): combinators cannot be disabled independently of
  the global `FLOW_ENABLED` gate. Content leaves inside a combinator
  still stay hop-closed and behind `FLOW_CONTENT_TRIGGERS_ENABLED`.
