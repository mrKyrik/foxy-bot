# FLOW3 Ship Notes — Phase 3 as implemented

Base: `night/flow4-integration2` @ `bddebe3f` ("Merge commit 'cb085b5f'
into night/flow4-integration2"). This note summarizes Phase 3 exactly as
implemented on that base (`core/flows.py`, `Commands/flows.py`,
`core/database.py`, `web/api/main.py`). Design intent lives in
`FLOW-PHASE3-DESIGN.md`; where the code and the design differ, the code
wins here.

Phase 3 ships three independent, default-off slices behind the existing
flow kill switches:

- **3A** — message-content triggers (`message_created` + `content_*`
  conditions)
- **3B** — flow-to-flow chaining (declared internal hops only)
- **3C** — bounded `invoke_command` (leaf-adapter registry, `rep_count`
  only in v1)

## Env gates (all default OFF)

Truthy values are `1` / `true` / `yes` / `on` (case-insensitive,
stripped). Everything else — unset included — is off.

| Env | Controls | Denial when off |
|---|---|---|
| `FLOW_ENABLED` | All flows (global; pre-Phase-3) | nothing fires |
| `FLOW_CONTENT_TRIGGERS_ENABLED` | 3A emission + `content_*` conditions | `feature_off` |
| `FLOW_CHAINING_ENABLED` | 3B hop enqueueing only | hops drain as no-ops; depth-0 firing unaffected |
| `FLOW_INVOKE_ENABLED` | 3C `invoke_command` actions | `invoke_feature_off` |
| `FLOW_SUSPENDED_GUILDS` | Per-guild suspend list (pre-Phase-3) | that guild's rules stay inert |

Each Phase-3 gate is independent of `FLOW_ENABLED`: both the global
switch and the feature switch must be on for the feature to act.
Flipping a gate off mid-flight is safe — the chaining worklist checks
its gate per hop, so an in-flight trace finishes its current hop and
enqueues nothing new.

## 3A — Content triggers

**Event.** `message_created` joins `EVENTS` (`level_up`, `voice_join`,
`voice_leave`, `member_join`). It is guild-only: emission returns early
when there is no guild/member or the author is a bot, and the
dispatcher suppresses bot-origin events as before. Command-prefixed
messages are skipped for content matching (`is_command_invocation`).

**Conditions.** Four new closed literal kinds join `CONDITION_KINDS`,
counted in the usual ≤3-conditions-per-rule AND:

- `content_exact` — stripped examined content equals the literal
- `content_prefix` — stripped examined content starts with the literal
- `content_contains` — literal occurs in the examined content
- `content_word` — literal occurs bounded by start/end or a
  non-alphanumeric/non-underscore neighbour

Matching is case-sensitive, byte-for-byte, with no regex or glob.
Literals are validated at save: 1–128 chars
(`CONTENT_LITERAL_MAX_CHARS`), no control characters, no leading or
trailing whitespace. Examined content is capped at 2000 chars
(`CONTENT_EXAMINE_MAX_CHARS`) before matching. Garbage input never
matches and never raises.

**Privacy.** Content is matched in memory and stored never:

- The match view (`_content_match_view`) lives only on the ephemeral
  event dict, outside the template `values`, capped at 2000 chars.
- It is popped from the event when the handler call returns, stripped
  from every chained hop, and never written to `flow_executions`
  (audit rows keep metadata + hashes only). No audit row may contain
  message text.
- There is no `{content}` template variable: matched content is a
  condition, never a value, so it cannot be echoed into a send,
  nickname, or any other action.
- Dry-run previews build a synthetic view from the rule's own
  admin-authored literals; nothing is persisted.

**Kill switch.** `FLOW_CONTENT_TRIGGERS_ENABLED` (default off).
Emission checks it before building an event, and the dispatcher denies
content rules `feature_off` while it is off — including rules already
saved enabled.

## 3B — Chaining

**One path, DAG-only.** Chaining happens only through internal hops
the cog generates after a successful action — never through
gateway-visible side effects (real role grants and real sends are
origin-suppressed and earn no edge, so gateway re-entry stays closed).
The declared edge table is `ACTION_EMITTED_EVENTS`:

- `grant_xp` → `level_up` (leveling decides the crossing; only a
  `level_up` emission captured during `add_xp`, with its real
  old/new level pair, becomes a hop)
- `send_message` → `message_created` (ids only: target channel id
  rides the hop; message ref dropped, no content view)
- every other kind, including `invoke_command` → emits nothing in v1

Static cycle detection (`find_cycle`) is load-bearing at save time on
both the bot and web paths: an edge exists when an action of rule R1
can emit R2's trigger event, and a self-loop counts as a cycle. Cyclic
rule sets are rejected (400 on web, refused on bot), so the rule graph
is a DAG by construction.

**Depth and trace semantics.** Hops are drained by a worklist inside
the already-held per-guild lock — no recursion, because the lock is
not reentrant. Each hop inherits the origin guild, actor, and
`trace_id` verbatim (there is deliberately no guild parameter, so a
hop can never cross guilds) and advances `depth` by one under
`origin="flow"` + `internal_hop=True`. External events never carry
that flag: the cog strips it at entry, so only cog-built hops chain.

- `DEPTH_CAP = 3`: depth < 0 or depth > 3 denies
  `denied_depth` / `depth_exceeded`. A would-be hop beyond the cap is
  audited `denied_depth` instead of enqueued.
- Per-trace visited set: the same rule twice in one trace denies
  `denied_loop` / `trace_reentry`.
- Per-trace firing budget: `MAX_RULES_PER_EVENT` (5) caps rules fired
  per *trace*, not per hop, threaded across hops via `fired_so_far`
  so fan-out cannot multiply through chaining.
- Content conditions are closed on hops in v1: a hop carries no
  content match view, so no `content_*` literal can ever match
  bot-generated output through a chain. Hop construction also strips
  any content-bearing keys defensively.
- A hop is produced only after the producing action succeeded
  (`executed`, or `dry_run` in a preview) and only for declared edges.

**Kill switch.** `FLOW_CHAINING_ENABLED` (default off). With it off,
depth-0 firing is unaffected, nested emissions are dropped/counted as
before, and nothing is enqueued. Both `FLOW_ENABLED` and
`FLOW_CHAINING_ENABLED` must be on for a hop.

## 3C — Invoke

**Registry v1: `rep_count` only.** `invoke_command` never dispatches a
discord.py command. The action stores only a closed registry key
(`flow_command_key`) plus structured argv (`flow_args`); the cog maps
the key to a leaf adapter in `INVOKE_LEAF_ADAPTERS`. The single v1
entry mirrors the manual `rep count [@member]`:

- read-only (`mutating=False`), not panic-blocked, emits no events
  (invoke can never chain; depth accounting is unchanged)
- owner-as-invoker permission key `rep`, default access `public`
- `actor_binding=subject_read_only`: the rule owner invokes, the
  trigger actor is only the read subject — no adapter may act as or
  debit the trigger actor
- closed argv schema only: `target_member_ref` ∈ {`actor`} (default
  `actor`), `target_channel_ref` ∈ {`event`} (default `event`). No
  free-text args exist in v1; unknown keys, non-token values, and
  unregistered keys are rejected at save and re-validated at fire
- bot must hold `send_messages` + `view_channel` in the output channel
  at fire time
- owner-scoped cooldown of 5 s keyed (key, guild, owner) — never
  per-rule or per-trigger-actor, so rule churn cannot refund it

**Grants.** Invocation additionally requires a per-guild grant row in
`flow_command_allowlist` (`allow_id` PK, `guild_id`,
`flow_command_key`, `flow_granted_by`, `flow_granted_at`; registered
in `TABLE_PRIMARY_KEYS`), created by `_ensure_flow_tables` in
`core/database.py` alongside the nullable `flow_executions.flow_command_key`
column (NULL = "not an invoke" for old rows). Accessors
(`flow_command_granted` / `grant_flow_command` /
`revoke_flow_command`) use bound parameters only. The grant is the
guild-level switch for 3C: no row → `invoke_guild_denied`, checked at
fire time and in web preview/dry-run; revoking a grant disables the
key for that guild without touching rule rows.

**Fire-time gates (all must pass).** Authority is invoker-tier: the
rule owner is the invoker, re-evaluated live on every fire (the
trigger actor is only a subject). The four gates deny with stable
`invoke_*` reasons:

1. code allowlist — key in `INVOKE_REGISTRY`, else
   `invoke_not_allowlisted`
2. guild allowlist — grant row present, else `invoke_guild_denied`
   (a future mutating adapter also gates `invoke_panic_locked` here)
3. owner-as-invoker — owner still a member and the manual command's
   `command_permissions` gate proven true, else `invoke_owner_lost`
   (absent facts fail closed, never a vacuous pass)
4. bot permission — registry flags present in the output channel,
   else `invoke_bot_lost`

Plus argv re-validation (`invoke_bad_args`), the owner-scoped cooldown
(`invoke_cooldown`), and dangling target/channel denials. Denials are
silent in chat and audited like every other decision.

**Tier L2 / M-12.** `invoke_command` is tier **L2** in
`ACTION_TIERS`: it needs a dry-run against the current rule version
before first enable, and enable additionally requires the M-12
second-admin approval — a hash-bound approval (`rule_version`) minted
by an approver who differs from the author, consumed by that approver
as enabler, single-use, and audited (`l2_second_admin_approval`). Both
the bot and web enable paths pass `enabler_id` + approval into
`can_enable`; L0/L1 enablement is unaffected. Approval is enable-time
only: ceiling, hierarchy, panic, rate, and all four invoke gates are
re-checked on every execution regardless of any approval. (One stale
comment above `ACTION_TIERS` still says M-12 is absent on this base;
the machinery — `make_l2_approval` / `l2_approval_denial` /
`can_enable` — is present and wired, and is the implemented behaviour.)

**Kill switch.** `FLOW_INVOKE_ENABLED` (default off). While off,
invoke actions deny `denied_ceiling` / `invoke_feature_off`, web
preview denies the same way, and saved rule rows stay inert. The web
switch payload exposes this as `invoke_enabled`.

## Web graph editor — Phase-3 catalogs

The API catalog is the authority and is Phase-3 complete on this base:
`GET /api/flows/{guild_id}/catalog` returns the live `core.flows`
lists — events including `message_created`, condition kinds including
the four `content_*`, actions with tiers including `invoke_command`
(L2), template vars, rule states, and limits (rule/action/condition
caps, template chars, graph node caps). List/status/catalog responses
also carry the switch payload (`flow_enabled`, `kill_switch_global`,
`guild_suspended`, `invoke_enabled`); the content and chaining feature
flags are **not** exposed there on this base.

Server-side graph conversion (`rule_to_graph` / graph validation)
already knows the Phase-3 params: `GRAPH_PARAM_KEYS` includes
`literal` for every `content_*` kind and `flow_command_key` +
`flow_args` for `invoke_command`. Graphs stay single linear chains
(trigger → conditions → actions); the graph transport cap (5
conditions) never widens the rule cap (3) enforced by `validate_rule`
on conversion.

The dashboard (`FlowsPage`, `FlowGraphEditor`) is catalog-driven —
its palettes, kind selects, and tier badges come from this endpoint,
so the new kinds appear with tier labels, and the graph editor shows
the L2 approval warning. But as implemented on this base the
dashboard's hardcoded label maps, `PARAM_KEYS`, `defaultParams`, and
fallback catalog predate Phase 3: `message_created`, the `content_*`
kinds, and `invoke_command` render with raw-kind fallback labels, and
the inspector has no dedicated fields for a content `literal` or for
invoke key/argv params (unrendered params in a loaded graph are
preserved untouched). Two backend gaps ride along: the web rule-form
schema (`FlowConditionIn`) has no `literal` field, so content
conditions cannot be authored through the web form API on this base
(the bot parser accepts `content_exact=` etc.); and graph documents
carrying a `flow_args` dict are rejected `bad_params` by the
scalar-only graph validation — see residuals.

## Rollout procedure

All four gates default OFF; rule rows saved while a gate is off stay
inert and deny with the feature's reason. Rollout follows
`FLOW-PHASE3-DESIGN.md` §6 (evidence-gated):

1. **Owner approvals first** (human, not env): 3A semantics, 3B edge
   table + per-trace budget, 3C registry starter set — before the
   corresponding slice is enabled anywhere.
2. **Enable per feature, then per guild cohort.** Recommended cohort
   order from §6: owner-trusted test guild (the emulator + FakeDB
   suites) → 1–2 real guilds → wider. In practice: set
   `FLOW_ENABLED=1` plus exactly one feature env
   (`FLOW_CONTENT_TRIGGERS_ENABLED`, `FLOW_CHAINING_ENABLED`, or
   `FLOW_INVOKE_ENABLED`) in the service environment (restart/redeploy
   as the host requires), and for 3C grant the guild its
   `flow_command_allowlist` row before enabling any invoke rule.
   Start with one feature at a time so denials stay attributable.
3. **Observe before widening each step**, from `flow_executions`:
   fire counts by outcome/reason, breaker trips, `invoke_*` denials,
   content-rule match→execution ratio, and max observed trace
   depth/fan-out.
4. **Abort criteria**: any `executed` row a replay of the decision
   logic cannot reproduce; any content-bearing audit row (§4.4
   violation); any chain exceeding caps; breaker-trip rate above the
   Phase-1 baseline.

## Rollback

Rollback is flags off — no data migration, no rule-row edits:

- Per feature: unset/0 the feature env
  (`FLOW_CONTENT_TRIGGERS_ENABLED`, `FLOW_CHAINING_ENABLED`, or
  `FLOW_INVOKE_ENABLED`). Saved rules stay inert (`feature_off` /
  `invoke_feature_off` denials; hops stop enqueueing).
- Per guild: add the guild to `FLOW_SUSPENDED_GUILDS`, or — for 3C
  only — revoke its `flow_command_allowlist` grants.
- Global: `FLOW_ENABLED=0`/unset halts all flow firing.

Rule rows are preserved inert and resume firing if the gate is turned
back on, exactly like today's guild suspension.

## Test evidence (branch reports)

Counts below are as reported by the branches; they were not re-run for
this note.

- Integration base `night/flow4-integration2` @ `bddebe3f`
  (pre-rt3tail): **590 passed / 4 failed**.
- `night/flow5-rt3tail` flow subset, on its base: **594 passed /
  0 failed**.

Phase-3 behaviour is pinned by, among others,
`tests/test_flows_p3_content.py`, `tests/test_flows_p3_chain.py`,
`tests/test_flows_p3_invoke.py`, `tests/test_flows_invoke_grants.py`,
and `tests/test_flows_m12_approval.py`.

## Known residuals

- **Slowmode adapter deferred.** The design starter set's only write,
  `slowmode`, is deliberately absent from the v1 registry: an
  unregistered `slowmode` key denies `invoke_not_allowlisted`.
  Adding it later means one registry row (mutating, panic-blocked,
  bounded `seconds` arg) plus its leaf adapter in `Commands/flows.py`
  — no other surface changes.
- **Graph `flow_args` backend** lives on branch
  `night/flow5-graphinvoke` (`f71eddce`), not on this base: it lets
  graph validation special-case the `flow_args` dict against the
  registry argv schema (stored normalised) instead of rejecting it
  `bad_params`, and exposes `content_literal_max_chars` plus
  `invoke_keys` / `invoke_registry` on the catalog endpoint. Until
  that lands, invoke graphs cannot be saved through the graph
  endpoints on this base (rule-form and bot paths are unaffected).
- **Emu harness.** `docs/night-shift/ux-sim/emu/` only sets
  `FLOW_ENABLED=1`; it has no Phase-3 content/chaining/invoke emulator
  scenarios on this base (follow-up branch:
  `night/flow5-emu-message`, currently at this base with no delta).
- Bot-tier invoke (bot itself as invoker, rather than the rule owner)
  remains deferred behind its own future approval, per design D8.
