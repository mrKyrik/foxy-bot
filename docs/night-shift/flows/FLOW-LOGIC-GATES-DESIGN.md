# FLOW-LOGIC-GATES-DESIGN — True splitter / fan-out branching for flow graphs

- Role: decision-ready design spike. **Docs only — no product code in
  this card.** A later card implements the approved prefix only.
- Base: `98061ffa421eb1ccc7d4aaf2ded87201dfece321`
  (`night/flow21-gatedesign`, created from `98061ffa` in repo
  `C:/Users/kIrik/AppData/Local/hermes/cache/scratch/final4/wt`).
  Every `file:line` below was checked against that tree.
- Owner request: logic gates in the flows editor, including the
  picture of **one arrow entering a gate and two arrows leaving it**
  (fan-out / splitter), plus NOT applied to actions.
- Sibling assumption (read first): this wave's siblings ship v1
  **condition-side** AND/OR/NOT gate nodes that compile down to the
  existing boolean groups in `core/flows.py` (leaf
  `{"kind": ...}`, OR `{"op": "or", "children": [...]}`, NOT
  `{"op": "not", "children": [<one entry>]}`,
  `core/flows.py:1237-1248`, `core/flows.py:1279-1298`). Those
  sibling branches are not on this base yet, so this design treats
  them as a contract to preserve, not as code to cite (§7.1): on
  this base a boolean group is already **one** condition canvas
  node whose children live in `params`
  (`core/flows.py:1927-1995`, `core/flows.py:2033-2082`), edited
  only through the inspector
  (`web/dashboard/src/components/FlowGraphEditor.jsx:497-574`).
  Whatever node ids the siblings choose, the migration rules in §7
  must hold.
- Invariant carried over unchanged: **the rule proposes;
  deterministic bot code authorizes, bounds, and executes**
  (`core/flows.py:1-14`). Gates widen *what may propose*, never
  *who executes* or *with what authority*.

## 0. Recommendation up front

1. **Ship the splitter as an editor-only compile to sibling rules
   (Option A, §3.1)** — one visible graph, N ordinary rules at
   execution time, each branch carrying
   `conditions = prefix_conditions + branch_conditions` and its own
   action list. This reuses today's multi-rule composition (§1.3)
   verbatim: dispatcher, limiter, breakers, cooldowns, trace
   budget, static cycle check, dry-run lifecycle and audit all
   already work per rule.
2. **Do not ship native multi-branch execution (Option B, §3.2) in
   this wave.** It is not "the same rules, one row": it re-opens
   every per-rule accounting decision (leaf budget, send cap,
   limiter spend, timeout floor, breaker attribution, trace
   visited key, `rule_version`) inside the security core. §8 keeps
   it as a dated follow-up gated on named evidence that sibling
   rules are insufficient.
3. **Reject per-action NOT (§4).** "Skip this action when X" is
   already expressible today by moving X (or NOT X) into the
   rule's conditions, or — under Option A — into that branch's
   conditions. A per-action guard adds a second evaluation site
   with ambiguous cap/cooldown/audit semantics for a case the
   branch model already covers. Branch-level inversion (an
   "else" branch whose conditions are the NOT of the sibling
   branch's) is ordinary condition logic, not a new primitive.
4. **Defer / reject the AND-join (§5)** in any temporal sense.
   An intra-event join (all branches matched this same event) is
   just AND over conditions and needs no new machinery; a
   wait-for-all-across-events join needs durable correlation
   state this codebase deliberately does not have.

The one-sentence version: **draw the picture in the editor,
compile it to rules the engine already knows how to bound, and
make the seams (caps, ordering, lifecycle) honest instead of
hiding them inside a new executor.**

## 1. Data map (current ground truth on `98061ffa`)

### 1.1 Graph model and compiler (dashboard + API + core)

- Node types are closed: `trigger | condition | action`
  (`core/flows.py:1878`, `_GRAPH_NODE_TYPES`). There is no gate /
  splitter node type on this base; boolean groups ride inside a
  condition node's `params` (`core/flows.py:1882-1919`,
  `GRAPH_PARAM_KEYS`, incl. the `or` / `not` / `any_of` passthrough
  shapes at `core/flows.py:1904-1906`).
- A graph is valid **only** as a single linear chain
  `trigger -> conditions* -> actions+` (`core/flows.py:1860-1872`
  comment; enforced at `core/flows.py:2195-2228`): any node with
  two outgoing edges or two incoming edges rejects as
  `"branching"` (`core/flows.py:2207-2208` — pinned by
  `tests/test_flow_graph.py:196-205`), cycles reject as
  `"cycle"`, leftovers as `"disconnected"`, stage disorder as
  `"bad_edge_order"`. This rejection is deliberate and pinned:
  "Anything branching … is rejected, never dropped silently"
  (`core/flows.py:1863-1867`).
- Caps at the graph layer: `GRAPH_MAX_CONDITIONS = 5`,
  `MAX_GRAPH_NODES = 1 + 5 + 3 = 9` (`core/flows.py:1874-1875`),
  enforced at `core/flows.py:2110` and `core/flows.py:2186-2191`.
  The graph cap is a transport bound only; conversion still runs
  `validate_rule`, which enforces the tighter rule caps
  (`core/flows.py:1870-1873`), so the graph path can never widen
  the rule path.
- Compiler: `graph_to_rule` (`core/flows.py:2231-2258`) walks the
  validated chain and emits exactly one rule payload
  `{name, event_type, conditions[], actions[]}` through
  `validate_rule`. Inverse: `rule_to_graph`
  (`core/flows.py:1927-1995`) renders a stored rule as a
  deterministic linear chain (`trigger`, `condition1..n`,
  `action1..m`, generated positions). Boolean groups render as
  one condition node with `params = {"op", "children"}`
  (`core/flows.py:1944-1971`).
- Editor (`web/dashboard/src/components/FlowGraphEditor.jsx`,
  1514 lines): `chainOrder()` (`:371-380`) assumes exactly one
  outgoing edge per node (`out[e.from] = e.to`); `addNode`
  (`:387-446`) splices new nodes into the single chain;
  `onHandleClick` (`:575-585`) lets the user draw any edge in
  the canvas, but the server then rejects branching (§1.1) and
  the save error is localized via `flowSaveErrors.js`. Boolean
  *group* editing is inspector-only through pure helpers in
  `web/dashboard/src/components/flowCatalog.js`
  (`MAX_BOOL_LEAF_COUNT = 3`, `MAX_BOOL_GROUP_DEPTH = 2` at
  `flowCatalog.js:568-569`; `totalConditionLeafCount` at `:608`;
  `validateBoolEntry` at `:689-695`).
- API (`web/api/main.py`): request shapes `FlowGraphNodeIn` /
  `FlowGraphEdgeIn` / `FlowGraphIn` (`:2882-2906`) — nodes carry
  `{id, type, kind, params, position}`, edges are bare
  `{from, to}` with no labels or branch ids.
  `_flow_graph_dict` (`:3825-3835`) shapes the body for
  `core.flows.validate_graph`; `_flow_canonical_graph`
  (`:3838-3845`) rebuilds the storable graph from the validated
  **chain**; `PUT /graph` (`:4490-4539`) converts, cycle-checks,
  updates **one** rule row, stores the canonical graph;
  `POST /graph/convert` (`:4541-4601`) converts to **one** new
  draft rule; graph dry-run (`:4603-…`) converts in memory and
  credits the enable gate only on an identical `rule_version`.
- Storage: the rule row is the execution source of truth;
  `flow_rule_graphs.graph_json` is subordinate editing state
  (`core/database.py:2907-2911`, `get_flow_graph` `:3126-3160`,
  `put_flow_graph` `:3162-3178`). On read,
  `_flow_graph_for_record` (`web/api/main.py:3873-3899`) serves
  the stored graph **only** if it still converts to the record's
  current `rule_version`; otherwise it serves the generated
  graph. Corrupt stored JSON reads as `None` and degrades to the
  generated view — a broken editing view must never break
  execution (`core/database.py:3127-3131`).
- Limits advertised to the editor come from core constants
  (`web/api/main.py:4066-4081`: `max_rules_per_guild`,
  `max_actions_per_rule`, `max_conditions_per_rule`,
  `max_graph_nodes`, `max_graph_conditions`, …). Any branching
  design must publish its new caps through this same dict, not
  hard-code numbers in the client.

### 1.2 Rule execution model (`core/flows.py`)

- Rule shape: one `event_type`, one flat `conditions` list, one
  ordered `actions` list (`validate_rule`,
  `core/flows.py:929-1010`). Hard caps in code, not rule rows:
  `MAX_RULES_PER_GUILD = 50` (`:166`),
  `MAX_ACTIONS_PER_RULE = 3` (`:168`),
  `MAX_CONDITIONS_PER_RULE = 3` top-level entries **and**
  `MAX_LEAF_CONDITIONS_PER_RULE = 3` leaves total across groups
  (`:170`, `:180-182`), group nesting depth `<= 2`
  (`MAX_BOOL_GROUP_DEPTH`, `:181`; enforced in
  `_validate_condition` `:1237-1277` and
  `_validate_bool_group` `:1279-1298`). Groups reorganise ≤3
  leaves; they do not multiply them (`:174-179`).
- Condition semantics: top-level entries are AND-ed
  (`conditions_match`, `core/flows.py:2763-2776` — "AND of
  entries with one shared leaf budget"); inside an entry,
  `_eval_condition_node` (`:2682-2740`) evaluates `or` / `not`
  recursively with a shared one-element leaf budget, and
  **preserves `None` (malformed / hop-closed leaf) through every
  combinator — NOT over garbage is garbage, never a rescue**
  (`:2686-2692`). Evaluation is pure and fail-closed:
  `condition_matches` returns `False` on any malformed shape
  (`:2743-2760`). There is exactly **one condition set per
  rule**; there is no per-action condition anywhere in the model.
- Action semantics: actions run in list order. The dispatcher
  first decides **every** action of a matching rule
  (`dispatch_decisions`, `core/flows.py:3462-3649`), then spends
  limiter budget **once per rule** if at least one action would
  execute (M-3, `:3583-3592`, `:3620-3648`); the cog then applies
  the decisions sequentially under the per-guild lock
  (`Commands/flows.py:2430-2487`), re-binding each action to a
  freshly re-read rule copy immediately before it runs
  (`Commands/flows.py:2457-2465`).
- Per-rule/per-effect caps that any branching design inherits:
  `MAX_SENDS_PER_FIRE = 1` send-kind action per rule-fire,
  counting `send_message` / `send_embed` / `invoke_command`
  together (`core/flows.py:235`, `:963-967`, re-checked per
  action at `:3600-3612`); `MAX_ROLE_OPS_PER_FIRE = 3`
  (`:169`); timeout actions raise the per-(rule, actor) floor
  to ≥1 h for the **whole rule** if any sibling action is a
  `timeout_member` (`:3593-3599`, `TIMEOUT_MIN_USER_COOLDOWN`
  `:210`); per-actor cooldown floor 5 s
  (`RULE_ACTOR_MIN_INTERVAL`, `:225`), rule cooldown clamped to
  `[5, 86400]` (`:240`, `:3623-3630`).
- Limiter: `FlowLimiter.check` (`core/flows.py:3225-3285`) keys
  the min-interval stamp by `(guild_id, rule_id, actor_id)`
  (`:3263`) plus per-rule and per-guild token buckets
  (`RULE_RATE_PER_MIN = 10`, `RULE_BURST = 20`,
  `GUILD_RATE_PER_MIN = 120`, `GUILD_BURST = 240`, `:226-229`).
  Dry-runs peek without spending (`:3246-3252`).
- Breakers: `BreakerTracker` (`core/flows.py:3875-3959`) counts
  per rule id — 50 denials / 60 s
  (`DENIAL_BREAKER_COUNT` / `DENIAL_BREAKER_WINDOW`, `:242-243`),
  10 consecutive Discord errors (`ERROR_BREAKER_COUNT`, `:244`),
  3 consecutive dangling-target denials
  (`TARGET_MISSING_SUSPEND_COUNT`, `:248`). The cog always keys
  it by the `(guild, rule)` composite
  (`Commands/flows.py:4518-4528`, `_breaker_key`), and a trip
  suspends **that rule** (`Commands/flows.py:2777-2810`).
  Breaker/cooldown state is in-memory with best-effort DB
  snapshots (`Commands/flows.py:3891-4033`); a restart can refund
  at most one window — an accepted, documented trade.
- Trace / cycle / hop machinery (the existing answer to
  "fan-out cannot multiply"):
  - Static: `find_cycle` (`core/flows.py:3106-3178`) builds a
    rule graph from `ACTION_EMITTED_EVENTS` (`:400-419`:
    `send_message`/`send_embed -> message_created`,
    `grant_xp -> level_up`, everything else emits nothing) and
    rejects any cycle at save/enable
    (`Commands/flows.py:3406-3412`, `web/api/main.py:4529-4534`).
    Content/burst/voice-time-conditioned rules draw no hop edge
    (gateway-only, `core/flows.py:3133-3141`).
  - Runtime: depth cap `DEPTH_CAP = 3` (`core/flows.py:224`,
    checked in `_decide_action` `:3681-3687` and again when the
    cog would enqueue a hop, `Commands/flows.py:2572-2593`).
    `build_hop_event` (`core/flows.py:538-575`) advances depth
    by one, strips content-bearing keys, and inherits guild +
    trace verbatim.
  - Per-trace budgets in `dispatch_decisions`: a
    `(trace_id, rule_id)` visited set denies re-entry as
    `denied_loop`/`trace_reentry` (`core/flows.py:3564-3571`),
    and `MAX_RULES_PER_EVENT = 5` (`:230`) caps **matched rules
    per trace, not per hop** — `fired_so_far` is threaded across
    hops and back-stopped by the visited set (`:3462-3482`,
    `:3514-3521`, `:3576-3581`), explicitly so "fan-out cannot
    multiply through chaining" (`:3477-3480`). The cog threads
    both (`Commands/flows.py:2438-2450`).
- Audit/lifecycle identity: `rule_version`
  (`core/flows.py:3357-3387`) hashes trigger + conditions +
  actions + cooldown + author + snapshot + guild + name;
  editing any of them changes the version, returns an enabled
  rule to `testing`, and voids prior dry-run credit
  (`edited_rule_state`, `core/flows.py:4152-4157`). Every
  decision becomes one `flow_executions` row in the cog.

### 1.3 Multi-rule composition (can one trigger fire several rules today?)

**Yes — legitimately, and this is the load-bearing fact for
Option A.**

- Loading: `get_flow_rules` returns one guild's rules
  `ORDER BY created_at` (`core/database.py:3015-3041`); the cog
  loads `enabled` rules live / dry-run states for previews
  (`Commands/flows.py:2320-2325`).
- Dispatch: `dispatch_decisions` iterates the list in order and
  every rule whose `event_type`, state, guild binding and
  conditions pass contributes decisions (`core/flows.py:3522-3649`).
  There is no exclusivity, no "first match wins", no priority
  field. The only orderings are (a) DB load order =
  `created_at`, and (b) action list order within a rule.
- Cap: at most `MAX_RULES_PER_EVENT = 5` **matched** rules fire
  per trace; the 6th matched rule gets one `queue_full` /
  `event_rule_cap` decision and no actions
  (`core/flows.py:3576-3581`). A splitter compiled to ≥6
  siblings therefore silently loses branches 6+ on a single
  trigger today — see §3.1 trade-offs and decision D4.
- Per-rule isolation: each sibling keeps its own
  `cooldown_seconds`, limiter stamps `(guild, rule, actor)`,
  breaker streaks, tier, state and `rule_version`. One branch's
  breaker trip suspends that branch only
  (`Commands/flows.py:2790-2810`).
- Snapshot semantics: all conditions in one dispatch are
  evaluated against the **same origin event dict before any
  action executes** (decide-all-then-spend, §1.2). A sibling
  branch cannot see another branch's side effects through
  conditions in the same dispatch; it can only see them via a
  chained hop (depth +1) if chaining is on
  (`Commands/flows.py:2498-2595`). Execution-time ceiling
  rechecks, by contrast, run per action against live objects
  (`Commands/flows.py:2457-2465`, `:3825-3880`).
- No cross-rule atomicity: a mid-trace disable/edit or a
  breaker trip on branch 1 does not roll back branch 1's
  already-applied actions, and does not stop branch 2 except
  through its own rechecks.

### 1.4 What the owner's picture actually asks for

"One arrow in, two arrows out" conflates three different
semantics that must be separated before any code (decision D1):

| Picture | Meaning | Today expressible? |
|---|---|---|
| **Fan-out** | Both branches run (each with its own conditions/actions) | Yes, as two rules sharing a trigger — manually, in two editor sessions |
| **If/else** | Exactly one branch runs: branch A if its conditions hold, else branch B | Yes, as two rules where B carries the NOT of A's branch conditions — manually, with the leaf-cap pain in §3.1 |
| **Fork + join** | Both branches run, then a downstream node runs only when both finished | **No** (§5) |

The splitter node itself carries no semantics until the owner
picks a row of this table. This design recommends **fan-out
(all branches evaluated independently) as the only v2
semantics**, with if/else expressed by authoring a NOT branch —
because that is exactly what sibling rules already do, and
because exclusivity is a condition statement, not an execution
mode (§4.3).

## 2. Scope of this spike

In scope, docs only: splitter semantics options (§3), NOT on
actions (§4), AND-join feasibility (§5), cycle/depth/cap and
validation interactions (§6), migration from v1 gate graphs
(§7), phased sketch with file-level touch points and test
strategy (§8), recommendation (§9), owner decision list (§10).

Out of scope: any product code, schema change, locale string,
or editor behaviour change in this card; the sibling v1 editor
work itself; temporal joins implemented anywhere.

## 3. Splitter semantics options

Notation for examples: `T` trigger, `P` prefix conditions
(between trigger and splitter), `A` / `B` branch-local
conditions (between splitter and that branch's actions),
`→x` actions. Owner picture:

```
        ┌─ A ──→ actionA
T ─ P ──┤
        └─ B ──→ actionB
```

### 3.1 Option A — editor-only compile to sibling rules (recommended for v2)

The graph remains an **editing representation** (as today,
`core/flows.py:1860-1872`). A branching graph compiles to one
ordinary rule per leaf branch:

```
ruleA: event=T, conditions = P + A, actions = A's actions
ruleB: event=T, conditions = P + B, actions = B's actions
```

Each sibling is a full row: own id, name (derived, see §7.3),
`cooldown_seconds`, tier, state, `rule_version`, limiter
stamps, breaker streaks. The graph store keeps the drawn
picture; execution never reads the graph (already true today,
§1.1). Grouping metadata (which siblings belong to one drawn
graph, and in which branch order) is additive and described in
§7.3 — it is lifecycle/UI metadata, never an execution input.

Semantics inherited for free:

- **Conditions:** each sibling ANDs prefix + branch through the
  existing `conditions_match` with the shared ≤3-leaf budget
  (§1.2). An if/else picture is: branch B's conditions are the
  negation group of branch A's branch-local conditions — but
  note the cap arithmetic below.
- **Leaf-cap arithmetic (the real cost):** prefix leaves count
  against **every** sibling. With `MAX_LEAF_CONDITIONS_PER_RULE
  = 3` (`core/flows.py:180`), a 2-leaf prefix leaves each
  branch exactly 1 branch-local leaf; a 3-leaf prefix leaves
  **zero**. `P1 AND (A OR B)` as branches therefore does not
  fit any sibling. The editor must surface this at draw time
  (§6.3), not at save time. Raising the cap is decision D9 —
  it is a core security-bound change (`core/flows.py:174-179`
  records it as a separate owner decision), not a splitter
  detail.
- **Ordering:** siblings fire in DB load order (`created_at`,
  §1.3) — **not** in drawn branch order, and siblings created
  in one save can tie on `created_at` timestamps, making their
  relative order unspecified. Option A therefore needs an
  explicit persisted branch sort key (§7.3) *and* an
  `ORDER BY created_at, <sort>` change, or the honest product
  statement "branch order is not guaranteed; branches are
  independent" (decision D6). Conditions still see one frozen
  event snapshot (§1.3), so order only matters for action
  side effects (e.g. grant then revoke) — which is precisely
  the case an owner would draw a splitter for.
- **Caps:** every existing per-rule cap applies per sibling,
  unmodified. Consequences the owner must see coming:
  total sends per trigger can reach `MAX_SENDS_PER_FIRE ×
  branches` (each sibling may send once, `core/flows.py:235`),
  bounded in practice by `MAX_RULES_PER_EVENT = 5` matched
  rules per trace (`core/flows.py:230`) — a 6-branch splitter
  loses branch 6+ to `queue_full` depending on load order
  (§1.3). Total actions per drawn graph is unbounded except
  by the 50-rule guild cap (`MAX_RULES_PER_GUILD`,
  `core/flows.py:166`) — each branch burns a rule slot.
- **Cooldown / limiter / breaker attribution:** per sibling,
  automatically (§1.2–1.3). A branch whose actions keep
  denying trips **its own** breaker and suspends only itself;
  the other branch keeps firing. This is arguably the correct
  fault isolation, and the editor/list UI must make "which
  branch is suspended" visible (decision D10).
- **Trace / cycles:** each sibling is a normal rule in
  `find_cycle` (`core/flows.py:3106-3178`); a branch emitting
  a hop that re-enters a sibling is caught by the existing
  static check and, at runtime, by `visited`
  `(trace_id, rule_id)` denying the second entry
  (`core/flows.py:3564-3571`). No new cycle machinery.
- **Lifecycle tax (honest cost):** each sibling needs its own
  dry-run before enable (§1.2) and any graph edit that changes
  a sibling's content voids that sibling's dry-run credit and
  returns it to `testing`. A one-line prefix edit touches
  every sibling. The graph PUT must therefore report, per
  sibling, what changed state — decision D10.
- **Atomicity:** graph save now writes N rule rows + 1 graph
  row. The DB layer has no multi-statement transaction helper
  in the flow paths today (single `execute` calls,
  `core/database.py:3068-3107`); a mid-save failure can leave a
  partial group. Mitigations in §8 Phase 1 (create-all-drafts
  first, then flip; or accept-and-surface). This is Option A's
  ugliest seam and must not be papered over.

### 3.2 Option B — native multi-branch execution in one rule

One rule row carries branches:
`{event_type, prefix_conditions, branches: [{conditions,
actions}, …]}`. The dispatcher evaluates the prefix once,
then each branch's conditions, then decides each branch's
actions under one `rule_id`.

What this buys: one lifecycle (one dry-run, one enable, one
breaker), prefix evaluated once, branch order = stored array
order (deterministic), no rule-slot burn, no 5-rule trace cap
surprise, grouped listing for free.

What it costs — every item is a *change to a pinned security
invariant*, not a refactor:

- **Leaf budget:** prefix + per-branch leaves must fit *some*
  budget. Either the ≤3 cap becomes per-branch (worst case
  `3 + 3×branches` leaf evaluations per event — a deliberate
  widening of `core/flows.py:174-179`), or it stays global
  (branches starve exactly as in Option A, but now silently
  inside one rule). `conditions_match`'s shared budget
  (`core/flows.py:2763-2776`) and `_eval_condition_node`'s
  budget threading (`:2682-2692`) would need a branch-aware
  redesign, including fail-closed `None` propagation per
  branch (a malformed leaf in branch B must not poison A —
  today `None` poisons the whole rule, by design).
- **Trace accounting:** `visited` is keyed `(trace_id,
  rule_id)` (`core/flows.py:3564-3566`). Native branches must
  either share one key (a hop re-entering the rule denies all
  branches — correct but coarse) or gain a branch segment
  `(trace_id, rule_id, branch_id)`, which then lets a hop
  re-fire *other* branches of an already-fired rule — a new
  fan-out multiplier the current `fired_so_far` accounting
  (`core/flows.py:3476-3482`) was built to prevent. Getting
  this wrong reopens §4.2 Layer-3 loop defence.
- **Effect caps:** `MAX_SENDS_PER_FIRE = 1` is **per rule-fire**
  (`core/flows.py:235`, `:3600-3612`). Native branches either
  share it (branch 2's send denies `send_cap_exceeded` — likely
  not what the drawn picture promises) or get per-branch send
  budgets (total sends per trigger multiplies silently). Same
  question for `MAX_ROLE_OPS_PER_FIRE`, reward daily/weekly
  caps (keyed per rule in the cog's prefetch,
  `Commands/flows.py:2593-2604` `_reward_context`), and the
  timeout floor (today: *any* timeout action floors the whole
  rule, `core/flows.py:3593-3599` — per-branch fairness would
  need branch-scoped floors).
- **Limiter / breaker attribution:** `FlowLimiter.check` keys
  stamps by `(guild, rule, actor)` and is spent once per rule
  (`core/flows.py:3246-3285`, `:3620-3648`). Per-branch
  attribution keys every stamp and bucket by branch id —
  new cardinality, new persistence snapshots
  (`Commands/flows.py:3891-4033`), new "which branch tripped"
  audit shape. Whole-rule attribution keeps today's code but
  makes one bad branch suspend all branches — the property
  Option A gets right for free.
- **Cycle check:** `find_cycle` operates on rules
  (`core/flows.py:3106-3178`). Native branches would need
  expansion to virtual per-branch rules for the static check,
  with hop-edge rules (`ACTION_EMITTED_EVENTS`,
  `core/flows.py:400-419`) applied per branch — doable, but it
  is new security-core code that must be proven equivalent to
  Option A's "just run the existing check".
- **Identity:** `rule_version` (`core/flows.py:3357-3387`),
  tier computation (`rule_tier`, `:4109-4120`), L2 approval
  binding (`:3416-3448`) and every persisted JSON column
  (`conditions_json` / `actions_json VARCHAR2(4000)`,
  `core/database.py:2841-2842`) change shape. Rollback to the
  old binary against new rows must fail closed, never
  half-execute (§7.4).

Verdict: Option B is a legitimate *later* step if sibling
rules prove operationally painful (lifecycle tax, slot burn,
ordering). It is not a v2 step: its cost is concentrated
exactly where this codebase keeps its pinned invariants.

### 3.3 Trade-off matrix

| Axis | A: sibling compile (recommended) | B: native branches |
|---|---|---|
| Execution engine change | **None** — existing dispatcher/limiter/breakers | Dispatcher, limiter, breaker, eval budget all branch-aware |
| Prefix evaluation | Per sibling (pure, ≤3 leaves — cheap) | Once |
| Leaf cap behaviour | Prefix leaves tax every branch (§3.1) | Owner must re-decide budget (§3.2) |
| Sends per trigger | ≤1 per branch, ≤5 matched branches/trace | Must re-decide shared vs per-branch |
| Rule slots (guild cap 50) | 1 per branch | 1 per graph |
| Ordering guarantee | Needs explicit sort key (§7.3) | Stored array order |
| Cooldown/breaker fault isolation | Per branch, free | Per branch only with new keying; else whole-graph |
| Cycle/depth safety | Existing `find_cycle` + trace visited, unchanged | Virtual-rule expansion + visited re-keying |
| Lifecycle (dry-run/enable/suspend) | Per sibling — honest but taxing | One per graph |
| Save atomicity | N rows — partial-group risk (§8) | 1 row — atomic |
| Rollback | Sibling rows are ordinary rules; old binary runs them | New row shape must fail closed on old binary |
| Editor work | Generalise chain→DAG validation + compile (§8) | Same, plus branch-scoped inspector/limiter surfacing |

### 3.4 Semantics that must be pinned either way

Whichever option the owner picks, these need explicit answers
(decisions D1–D6, §10): fan-out vs exclusive; branch condition
scope (prefix shared, branch-local ANDed on top); whether a
branch with **no** branch-local conditions is legal (it is —
it is just the prefix rule; the editor should say so); whether
empty-action branches are legal (no — `no_actions` today,
`core/flows.py:2188-2189`); and whether branch order is a
guarantee or an accident (D6).

## 4. NOT applied to actions

### 4.1 The three meanings people conflate

1. **Guard:** "run this action only when condition X is false"
   (per-action `skip_if`).
2. **Inverse effect:** "undo this action" (NOT(grant_role) =
   revoke_role). For most kinds this is nonsense or dangerous:
   NOT(send_message) has no meaning; NOT(timeout) conflates
   `untimeout_member` with "do not time out"; NOT(grant_xp)
   would invent negative-XP authority that no cap model covers.
   **Rejected outright** — no action kind gains an inverse by
   negation; inverses that exist (`revoke_role`,
   `untimeout_member`) are already first-class actions.
3. **Branch inversion:** "the else branch" (§3.4). This is
   NOT over *conditions*, evaluated by the existing
   `_eval_condition_node` (`core/flows.py:2682-2740`), including
   its fail-closed `None` propagation. It needs no new
   primitive.

### 4.2 Is the guard already expressible? Yes — three ways today

- **Whole-rule:** put NOT(X) — canonical
  `{"op": "not", "children": [X]}` (`core/flows.py:1279-1298`)
  or the `not: true` leaf alias (`:1264-1277`) — in the rule's
  conditions. One rule = one action group, so "skip all
  actions when X" is already one `not` entry.
- **Per-action, via splitting:** today per-action guarding
  *is* rule splitting: actions-with-X-guard in one rule,
  the rest in a sibling rule without it. Under Option A this
  becomes literal: the guarded actions go on their own
  branch whose branch conditions include NOT(X). The cost is
  the §3.1 lifecycle tax, paid only by rules that use the
  feature.
- **Kind-specific negation already exists** where semantics
  allow: `actor_lacks_role` vs `actor_has_role`
  (`core/flows.py:2597-2605`).

What is **not** expressible today is a guard on one action
*inside* a multi-action rule while siblings run unguarded,
with one shared limiter spend. That is the only gap, and it
is narrow.

### 4.3 Does per-action NOT earn its complexity? Recommendation: no

A guard primitive (`{"when_not": <condition>}` on an action)
touches every accounting decision in §1.2:

- **Cap counting:** does a guarded-off send count toward
  `MAX_SENDS_PER_FIRE` (`core/flows.py:235`,
  `:3600-3612`)? Does a guarded-off `timeout_member` still
  raise the whole-rule 1 h floor (`:3593-3599`)? Either
  answer surprises someone; both must be pinned by tests.
- **Audit:** a skipped action needs a decision row (new
  outcome/reason) or it vanishes — vanishing breaks the
  "every decision is audited" rule (§1.2) and makes dry-run
  previews lie by omission.
- **Evaluation budget:** guard conditions are extra leaves
  outside `MAX_LEAF_CONDITIONS_PER_RULE = 3`
  (`core/flows.py:180`); either they tax the same budget
  (starving real conditions) or they bypass it (a second,
  unbudgeted evaluation path in the security core).
- **Breaker/limiter:** a rule whose only action is guarded
  off must not spend limiter budget (M-3 discipline,
  `core/flows.py:3583-3592`) — but "guarded off" is only known
  after evaluating the guard, i.e. after the shape of
  `dispatch_decisions` changes from decide-all-actions to
  decide-with-guards.

All of this buys one narrow case that Option A's branches
already cover (§4.2). **Recommendation: reject per-action
NOT/guards in this wave** (decision D7). If a future wave
proves demand, the guard belongs on the *branch* (Option B
branch conditions), never on the action.

## 5. AND-join across branches

Two different requests hide under "join":

- **Intra-event join:** downstream actions run iff all
  branches' conditions matched *this* event. This needs no
  machinery at all: it is prefix-AND-branch-conditions on one
  rule today (`conditions_match`, `core/flows.py:2763-2776`),
  or, in graph terms, a node with ≥2 incoming arrows that the
  compiler reads as AND. It could be drawn later as pure
  editor syntax sugar over Option A (the join node's actions
  compile to a sibling carrying all branches' conditions) —
  subject to the same ≤3-leaf budget. Cheap, but also
  near-useless: it expresses nothing the condition list can't.
- **Temporal wait-for-all:** branch A fired on event 1,
  branch B fired on event 2 (maybe minutes later, maybe a
  different actor/channel), and the join action runs when
  both have happened within a timeout. **This is a stateful
  correlation engine, and it is out.** Concretely, it would
  need: a durable pending-join store (today's limiter/breaker
  state is in-memory with best-effort snapshots,
  `Commands/flows.py:1630-1647`, `:3891-4033` — a restart
  refunding a join is a semantics change, not a nuisance);
  a correlation key definition (actor? channel? guild-wide?
  — each is a new owner decision with privacy/DoS edges);
  expiry + exactly-once firing across the per-guild lock
  (`Commands/flows.py:2297-2301`); interaction with trace
  budgets (`core/flows.py:3476-3482`) when the completing
  event arrives on a *different* trace; and audit rows for
  partial joins that expire. None of this exists, and none of
  it is small.

**Recommendation: no temporal join in this wave or the next**
(decision D8). If the owner wants the drawn picture, ship
only the intra-event reading, labelled honestly as "all of
these conditions" — and prefer not drawing a join node at all
over drawing one that means AND-of-conditions.

## 6. Cycle, depth, cap and validation interactions

### 6.1 Graph validation changes per option

Today `validate_graph` rejects branching outright
(`core/flows.py:2195-2228`, §1.1). Both options replace the
single-chain walk with DAG validation; what differs is what
the validator must then guarantee.

Common requirements (either option):

- Exactly one trigger; every node reachable from it
  (`disconnected` today); no cycles (`cycle` today); stage
  partial order `trigger < condition < action` along every
  path (today's `bad_edge_order`, `core/flows.py:2225-2228`,
  becomes a per-edge stage check instead of a chain check).
- Fan-in only where defined: under Option A, fan-in is the
  intra-event AND-join sugar (§5) or illegal; under Option B
  fan-in is illegal until a join semantics exists. A node with
  two parents whose meaning is unstated must reject, not guess.
- Caps become graph-wide budgets: total nodes, total leaves
  *per compiled sibling* (Option A) or per rule (Option B),
  total actions per sibling, at most one send per sibling.
  The editor must check these at draw time (§6.3).
- New stable reason strings (`branching` remains for illegal
  fan-in; add e.g. `split_without_actions`,
  `branch_leaf_cap`, `too_many_branches`) following today's
  enum style (`core/flows.py:2085-2104`), each with a localized
  dashboard mapping (`flowSaveErrors.js`, pinned at
  `web/dashboard/src/pages/flowsSaveErrors.test.mjs:57`).

Option A additionally: validation output is **N chains**, one
per branch (trigger+prefix+branch+actions); each chain must
pass today's per-chain checks unchanged. The cleanest
implementation is a new `validate_branching_graph` that
normalises a DAG into per-branch chains and reuses
`validate_graph`'s per-node checks — the existing chain checks
then apply verbatim to each emitted chain.

Option B additionally: validation must bound branches
(`MAX_BRANCHES_PER_RULE`), leaves per branch and in total, and
actions per branch, and must define the stored shape
versioning (§7.4). None of these constants exist today.

### 6.2 Runtime cycle/depth/cap interactions

- **Option A:** no runtime change. `find_cycle`
  (`core/flows.py:3106-3178`) sees siblings as rules; a branch
  whose action emits a hop (`ACTION_EMITTED_EVENTS`,
  `core/flows.py:400-419`) into a sibling is a normal rule
  edge. Depth cap 3 (`:224`) binds hops exactly as today;
  drawn graph depth is *not* execution depth and must not be
  conflated in UI copy. The `MAX_RULES_PER_EVENT = 5` trace
  cap (§1.3) is the binding constraint on branch count — a
  6th matched sibling denies `queue_full`.
- **Option B:** `find_cycle` needs virtual per-branch rules;
  the visited key needs a branch decision (§3.2); the trace
  cap needs a branch-counting rule (does one native rule with
  4 firing branches spend 1 or 4 of the 5?). Each is a
  security-core change requiring its own pins. Graph depth
  still must not be conflated with hop depth.

### 6.3 Editor validation (draw-time honesty)

`FlowGraphEditor.jsx` today assumes one outgoing edge per node
(`chainOrder`, `:371-380`; splice-inserts in `addNode`,
`:417-446`). Branching requires: multi-edge `chainOrder`
replacement (topological branch enumeration), branch-aware
add/remove (deleting a splitter node must rewire or refuse —
never silently orphan a branch), and draw-time cap feedback
using the published limits (§1.1): per-branch leaf arithmetic
(§3.1), per-branch action/send caps, branch count vs the
5-rule trace cap (§1.3). The existing pattern to copy is the
boolean-group inspector: refuse illegal edits client-side with
a localized hint, never emit a graph the server will reject
(`FlowGraphEditor.jsx:497-574`, `flowCatalog.js:689-695`).

## 7. Migration: extending v1 gate graphs without breaking saved rules

### 7.1 What must not move

- Stored rule rows are never rewritten by a code deploy.
  Boolean-group rows (v1 siblings' output) and flat legacy
  rows execute on the new code byte-identically: a plain leaf
  stays `{"kind": ...}`, groups normalise only on edit
  (`core/flows.py:1237-1277` alias normalisation is the
  precedent — accept-and-normalise on write, never rewrite on
  read).
- `rule_version` inputs (`core/flows.py:3357-3387`) are
  unchanged by Option A: a sibling's version is computed from
  its own row exactly as today. Enabling, L2 approval binding
  (`core/flows.py:3416-3448`) and dry-run credit therefore
  keep working per sibling with zero migration.
- The stored-graph fallback (§1.1): a v1 saved graph must
  still validate and still convert to its rule on the new
  code. `_flow_graph_for_record` serves "stored" only on an
  exact version match (`web/api/main.py:3873-3899`); branching
  support must be **additive** in `validate_graph` —
  linear graphs validate exactly as before, pinned by the
  existing suite (`tests/test_flow_graph.py`,
  `tests/test_flows_graph_api.py`, `tests/test_flows_bool6.py`).

### 7.2 Saved v1 graphs under Option A

A v1 graph (linear chain, possibly with boolean-group
condition nodes — whatever node shape the siblings ship)
continues to compile to exactly one rule. The branching
compiler path triggers only when the graph actually contains
a fan-out; the PUT handler branches on that fact (§8). No
saved graph changes meaning; no rule row is touched until an
admin edits that graph.

### 7.3 Grouping metadata (Option A lifecycle seam)

Siblings need a durable answer to "which drawn graph do I
belong to, and in which branch position?" Options:

1. **Graph-row only:** grouping lives solely in
   `flow_rule_graphs.graph_json` (`core/database.py:2907-2911`).
   Editing a sibling through the plain rule PUT/UI silently
   desyncs it from the graph (the stored graph then fails
   the version check and the editor falls back to a generated
   single-chain view, §1.1 — honest but destructive).
2. **Name convention:** derived names like `My flow · branch 2`.
   Visible, but names are user-editable and already capped
   (`MAX_NAME_CHARS`, `core/flows.py:208`); grouping by name
   is a lie waiting for a rename.
3. **Additive columns (recommended if grouping is wanted):**
   nullable `group_id` + `branch_index` on `flow_rules`
   (one DDL addition via the existing idempotent table-ensure
   path, `core/database.py:2821-3013`; selected in
   `get_flow_rules` `:3020-3031` with `ORDER BY created_at,
   branch_index`). `NULL` group = ordinary rule, untouched.
   This also solves the `created_at` tie-ordering problem
   (§3.1) if the owner wants guaranteed branch order (D6);
   without the columns, the honest statement is "order not
   guaranteed".

Whichever is chosen, the list/editor UI must surface group
membership, per-sibling state (a suspended branch is visible,
§3.1), and group-level actions (edit graph, enable-all,
delete-group) — decision D10. Deleting one sibling through
the plain endpoint currently also deletes its graph row
(`core/database.py:3109-3125`); under grouping, deleting a
sibling must either refuse-with-explanation or dissolve the
group explicitly. Silent partial deletion is the worst option.

### 7.4 If Option B is ever chosen (migration notes, for the record)

- New stored shape needs a version marker (e.g. a `branches`
  key in the rule JSON); the row reader
  (`core/database.py:4287-4312`, `_flow_rule_record`) coerces
  unknown shapes today — a native row read by the *old* binary
  during rollback must deny closed (`bad_shape` → no fire),
  never execute branch 1 only. This requires an explicit
  old-binary audit before any native deploy.
- `conditions_json`/`actions_json` are `VARCHAR2(4000)`
  (`core/database.py:2841-2842`); a multi-branch row can
  exceed this. Widening is schema work in the idempotent
  ensure path — possible, but it is a deploy-gated migration,
  not a hotfix.
- Nilpotent path: keep Option A compile available as the
  downgrade target (native graph → sibling rules) so rollback
  is a compile, not a data rescue.

## 8. Phased implementation sketch (later cards; docs only here)

### Phase 0 — decisions (§10) and sibling v1 contract pin

- Land D1–D12 (§10). Pin the sibling v1 graph node contract
  (gate node ids/params for AND/OR/NOT-on-conditions) in a
  test fixture both waves consume, so Phase 1 compiles
  against a frozen shape instead of a moving branch.

### Phase 1 — Option A splitter (editor-only compile)

Touch points (all real files on this base):

| File | Change |
|---|---|
| `core/flows.py` | `validate_graph` gains DAG path (new reasons, §6.1); new `graph_to_rules(graph) -> [(reason, payload)]` plural compiler splitting prefix/branches, reusing per-node checks (`:2085-2228`) and `validate_rule` (`:929-1010`); new caps `MAX_BRANCHES_PER_GRAPH` (≤5 to respect the trace cap, §6.2 — owner decision D4/D9); `GRAPH_PARAM_KEYS` (`:1882-1919`) gains splitter param keys if the node carries any. **No dispatcher/limiter/breaker change.** |
| `core/database.py` | Optional §7.3(3): `group_id`/`branch_index` columns in ensure-DDL (`:2835-2850`-area), `create/update/get_flow_rules` (`:3015-3107`) carry them, `ORDER BY created_at, branch_index` if D6 = guaranteed. Group delete helper. |
| `web/api/main.py` | `FlowGraphIn` (`:2894-2906`) unchanged shape (edges already carry `{from,to}`); `_flow_graph_dict` (`:3825`) unchanged; `_flow_canonical_graph` (`:3838`) canonicalises a DAG, not a chain; `PUT /graph` (`:4490`) compiles plural, cycle-checks the sibling set (`find_cycle`, `core/flows.py:3106`), applies per-sibling lifecycle (`edited_rule_state`); `POST /graph/convert` (`:4541`) creates N drafts and returns all ids; graph dry-run (`:4603`) previews per sibling; limits dict (`:4066-4081`) publishes new caps. Save atomicity: create/update all siblings as drafts first, flip states last, report partial failure per sibling (§3.1) — no silent half-groups. |
| `web/dashboard/src/components/FlowGraphEditor.jsx` | Replace `chainOrder` (`:371-380`) with branch enumeration; splitter palette node; branch-aware `addNode`/`removeNode` (`:387-460`); draw-time cap hints (§6.3) via `flowCatalog.js`; per-branch dry-run/enable affordances. |
| `web/dashboard/src/components/flowCatalog.js` | Branch helpers mirroring core caps (leaf arithmetic per branch, branch count), next to the bool helpers (`:562-695`). |
| `web/dashboard/src/components/flowSaveErrors.js` + locales `web/dashboard/src/i18n/locales/*/flows.js` | New reason strings (§6.1), all five locales, following the `branching` precedent (`flowsSaveErrors.test.mjs:57`). |
| `web/dashboard/src/pages/FlowsPage.jsx` | Grouped listing (group header, per-sibling state), group delete/enable (§7.3). |
| `Commands/flows.py` | **None expected** for execution. Only if §7.3(3) ordering is adopted: load order already follows `get_flow_rules`. |

Test strategy (Phase 1):

- Core: DAG validation pins (legal fan-out, fan-in rejected,
  cycle through a branch rejected, disconnected branch,
  stage violations per branch); compiler pins (prefix
  duplication, leaf-cap arithmetic at the boundary,
  per-branch action/send caps, empty-branch rejection);
  round-trip `rule_to_graph` per sibling stays linear;
  tamper tests (branch payloads bypassing `validate_rule`
  fail closed at fire time as today).
- API/cog integration: one trigger fires both siblings in
  branch order (if D6) with independent breaker suspension;
  6-branch graph denies branch 6 `queue_full` (§1.3) — pinned,
  not discovered; partial-save failure surfaces per sibling.
- Editor (`*.test.mjs` beside existing suites): catalog
  helpers for branch leaf arithmetic; save-error localisation
  for every new reason; `FlowGraphEditor` residue tests
  (`flowsGraphEditorResidue.test.mjs`) extended for splitter
  delete/undo.
- Regression: full existing flow suites green untouched —
  `tests/test_flow_graph.py`, `tests/test_flows_graph_api.py`,
  `tests/test_flows_bool6.py`, `tests/test_flows_p3_chain.py`
  are the pins that v1/linear behaviour did not move.

### Phase 2 — only on evidence: native branches (Option B)

Gate criteria to write into the Phase-2 card (any two met):
sibling lifecycle tax is the top flows-support complaint;
real graphs need >5 branches or >3 total leaves per branch
path; owners routinely break groups by editing siblings.
Work: stored-shape versioning (§7.4), dispatcher branch
loop + branch-scoped budget/caps (§3.2), limiter/breaker
branch keying, virtual-rule cycle check, `rule_version`
extension, old-binary fail-closed audit. This is a
multi-card epic, not a follow-up tweak — which is the point
of §0.

### Kill switch

Follow the established pattern (`core/flows.py:459-527`):
`FLOW_BRANCHING_ENABLED` env gate, default OFF, independent
of `FLOW_ENABLED` and `FLOW_CHAINING_ENABLED`. Effect when
off: branching graphs fail validation with a stable reason;
already-saved sibling rules (ordinary rules under Option A)
keep executing — disabling the *editor picture* must never
silently disable live automations. That asymmetry is correct
under Option A and impossible under Option B (another point
for A).

## 9. Recommendation summary

Approve **Option A** (editor-only splitter compiling to
sibling rules, §3.1) as the next step after the sibling v1
condition gates, with: fan-out semantics only (D1), ≤5
branches per graph (D4/D9), per-branch leaf arithmetic shown
at draw time (§6.3), explicit grouping metadata (D10,
§7.3(3) if order/group-UX is wanted), and the
`FLOW_BRANCHING_ENABLED` default-off gate (§8). Reject
per-action NOT (§4.3) and temporal AND-join (§5). Keep native
multi-branch execution (Option B) as an evidence-gated Phase
2 (§8), not a parallel track.

## 10. Owner decision list

Each decision: purpose, options, recommendation. D1–D6 and
D9–D11 gate Phase 1; D7–D8 close off scope creep; D12 only
binds if Option B is ever revisited.

### D1 — Splitter meaning

- **Purpose:** the drawn picture is ambiguous (§1.4); the
  compiler cannot guess.
- **Options:** (a) fan-out, all branches independent;
  (b) exclusive if/else (exactly one branch); (c) both, via a
  node mode.
- **Recommendation:** (a) only. (b) is expressible today as a
  NOT branch (§4.3); (c) doubles validation/UX for a condition
  statement.

### D2 — Execution model

- **Purpose:** where branches live: editor compile vs engine
  native (§3).
- **Options:** (a) sibling rules (Option A); (b) native
  multi-branch rule (Option B).
- **Recommendation:** (a) for this wave; (b) only through the
  Phase-2 evidence gate (§8).

### D3 — Branch condition scope

- **Purpose:** what each branch inherits and adds.
- **Options:** (a) prefix (pre-splitter conditions) duplicated
  into every sibling, branch-local conditions ANDed on top;
  (b) branches independent, no shared prefix (splitter right
  after trigger only).
- **Recommendation:** (a). It matches the picture (conditions
  before the gate guard everything after it) and the leaf-cap
  tax is honest (§3.1). (b) is the degenerate case of (a)
  with an empty prefix.

### D4 — Per-trigger effect caps under fan-out

- **Purpose:** how many effects one event may cause (§3.1):
  sends, role ops, rewards, and matched-rule budget.
- **Options:** (a) per-sibling caps unchanged (≤1 send per
  branch; ≤5 matched siblings per trace, branch 6+
  `queue_full`); (b) graph-wide shared caps enforced at
  compile time (e.g. total sends across branches ≤1);
  (c) compiler rejects graphs whose branches could exceed
  trace budget.
- **Recommendation:** (a) for v2, with the editor warning at
  draw time when branch count approaches 5 and copy saying
  branches beyond the cap deny `queue_full`. (b) needs
  cross-rule runtime accounting that does not exist (§1.2)
  and contradicts per-rule isolation (§1.3).

### D5 — Cooldown, limiter and breaker attribution

- **Purpose:** a bad branch must not silently take down (or
  be starved by) its siblings.
- **Options:** (a) per sibling (today's keying,
  §1.2–1.3); (b) per graph/group.
- **Recommendation:** (a). It is free under Option A, it is
  the fault isolation owners actually want, and the timeout
  floor subtlety (any timeout action floors its rule,
  `core/flows.py:3593-3599`) then applies per branch —
  document it in help copy.

### D6 — Branch ordering guarantee

- **Purpose:** whether branch 2's actions are guaranteed to
  run after branch 1's (matters for grant-then-revoke
  pictures, §3.1).
- **Options:** (a) no guarantee — branches independent,
  conditions see one frozen snapshot anyway (§1.3);
  (b) guaranteed drawn order via persisted `branch_index` +
  load-order change (§7.3(3)).
- **Recommendation:** (b) if the columns land for D10 anyway;
  otherwise (a) stated plainly in the editor. Never (c)
  "usually in order" — that is (a) with false confidence.

### D7 — NOT on actions

- **Purpose:** guard/inverse semantics per action (§4).
- **Options:** (a) reject — conditions and branches only;
  (b) per-action `when_not` guard; (c) per-action inverse
  effect.
- **Recommendation:** (a). (c) is rejected unconditionally
  (§4.1); (b) buys one narrow case at the price of §4.3's
  cap/audit/budget ambiguity, already covered by branches.

### D8 — AND-join

- **Purpose:** downstream node waiting on multiple branches
  (§5).
- **Options:** (a) none; (b) intra-event AND sugar only;
  (c) temporal wait-for-all with timeout.
- **Recommendation:** (a) for this wave — (b) adds a drawn
  construct that means "AND of conditions" and invites users
  to expect (c); (c) is a separate stateful epic (§5).

### D9 — Branching caps

- **Purpose:** bounds for the new construct (§6.1).
- **Options:** branch count ≤5 (trace-cap aligned) vs ≤3
  (action-cap aligned); leaf cap unchanged at 3 per sibling
  vs raised (separate security decision,
  `core/flows.py:174-179`).
- **Recommendation:** ≤5 branches, leaf cap **unchanged**.
  Raising `MAX_LEAF_CONDITIONS_PER_RULE` is its own owner
  decision with its own red-team pass; do not smuggle it into
  the splitter.

### D10 — Grouping identity and lifecycle UX

- **Purpose:** list/editor behaviour for sibling groups
  (§7.3): visibility, group edit/enable/delete, suspended
  branch surfacing, dry-run tax (§3.1).
- **Options:** (a) graph-row only (§7.3(1)); (b) name
  convention (§7.3(2)); (c) additive `group_id` /
  `branch_index` columns (§7.3(3)).
- **Recommendation:** (c) if any group UX is shipped;
  (a) only for a minimal v2 with explicit "branches are
  independent rules" copy. Never (b). Deleting/dissolving a
  group must be explicit (§7.3).

### D11 — Kill switch

- **Purpose:** safe rollout and instant disable (§8).
- **Options:** (a) `FLOW_BRANCHING_ENABLED` default OFF
  gating graph validation only; (b) no switch; (c) switch
  that also disables saved sibling groups.
- **Recommendation:** (a), following the established
  per-feature pattern (`core/flows.py:459-527`). (c) would
  silently stop live automations — under Option A siblings
  are ordinary rules and must keep running.

### D12 — Native execution revisit trigger (only if Option B returns)

- **Purpose:** prevent a quiet re-litigation of D2 (§8
  Phase 2).
- **Options:** (a) evidence gate (any two §8 criteria);
  (b) schedule anyway; (c) never.
- **Recommendation:** (a). (b) spends security-core churn
  (§3.2) with no proven need; (c) forecloses a legitimate
  future if sibling lifecycle pain proves real.

## 11. Evidence index (base `98061ffa`)

Key citations used above, all verified in this worktree:
linear-only graph + `branching` rejection
`core/flows.py:1860-1872`, `:2085-2228` (branching at
`:2207-2208`), pinned `tests/test_flow_graph.py:196-205`;
compiler `core/flows.py:1927-1995` (`rule_to_graph`),
`:2231-2258` (`graph_to_rule`); boolean groups
`core/flows.py:1237-1298`, caps `:166-182`, `:1874-1875`;
evaluation `core/flows.py:2682-2776`; dispatcher
`core/flows.py:3462-3649` (trace cap `:3476-3482`,
`:3514-3521`, `:3576-3581`; timeout floor `:3593-3599`;
send cap `:3600-3612`; limiter spend `:3620-3648`);
`_decide_action` depth `:3681-3687`; limiter
`core/flows.py:3225-3285`; breakers `:3875-3959` + cog keying
`Commands/flows.py:4518-4528`; `find_cycle`
`core/flows.py:3106-3178`, emitted map `:400-419`; hops
`core/flows.py:538-575`, cog worklist
`Commands/flows.py:2374-2495`, `_success_hops` `:2498-2595`;
multi-rule load order `core/database.py:3015-3041`, cog load
`Commands/flows.py:2312-2325`; graph storage
`core/database.py:2907-2911`, `:3126-3178`; API graph surface
`web/api/main.py:2882-2906`, `:3825-3899`, `:4066-4081`,
`:4476-4601`; editor `chainOrder`/`addNode`/bool inspector
`web/dashboard/src/components/FlowGraphEditor.jsx:371-446`,
`:497-585`; catalog bool caps
`web/dashboard/src/components/flowCatalog.js:562-695`;
`rule_version` `core/flows.py:3357-3387`; switches
`core/flows.py:459-527`. Prior design lineage:
`docs/night-shift/flows/FLOW-PHASE4-DESIGN.md` §2 (boolean
branching v1 — this doc's condition-side foundation) and
`docs/night-shift/flows/FLOW-PHASE3-DESIGN.md` §5 (chaining
hops — the runtime fan-out bounds §6.2 inherits).
