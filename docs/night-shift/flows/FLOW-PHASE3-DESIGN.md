# FLOW-P3-DESIGN — Phase 3 design spike: bounded command invocation, message-content triggers, flow→flow chaining

- Role: decision-ready design document. **No product code in this card.**
  Implementation is a later card, gated on explicit owner approval of
  this design (§9).
- Evidence base (read first, cited inline):
  - `FLOW-SECURITY-RESEARCH.md` (RES-1) §4 (guardrail spec), §5
    (red-team R1–R20), §6.2 (deferred gates — this document is the
    gate review for the three Phase-3 rows).
  - `FLOW-EVENTS-CATALOG.md` (RES-2) §1A–1C (what code can emit),
    §2 (actions are bot-service leaves, never fake ctx), §3
    (condition primitives; content predicates restricted), §4
    (NEEDS-EMISSION register), §6 (safety architecture).
  - `FLOW-TEMPLATE-AUDIT.md` (FLOW-NIGHT-5): single-pass rendering,
    escaping order, `{role}` configured-only allowlist, structured
    params only (zero `process_commands`/`get_context(`/`eval` in
    flow modules, pinned by test).
  - Code as shipped on merged `main` (Phase 1 + Phase 2): cited
    `file:line` below. Where shipped reality differs from RES-1's
    proposal, this document designs against shipped reality and
    flags the delta (§2, §7).

## 0. Decision up front (recommendation)

**Phase 3 ships as three independently gated sub-slices, in this
order:**

1. **3A — Message-content triggers (closed-match only)** on a new
   guild `message_created` event. No new action, no new authority:
   existing 9 actions fire on literal exact/contains matches.
   Smallest blast radius, no regex, no content storage, no
   `{content}` template variable.
2. **3B — Flow→flow chaining via internal hops only** (DAG-only,
   static cycle check as the sole path, depth cap 3 already
   pinned). Gateway-visible side effects of bot actions still
   never re-enter the engine (R13 holds unchanged); only
   cog-generated internal events chain, processed by a worklist
   inside the existing per-guild lock.
3. **3C — `invoke_command`, invoker-tier only, leaf adapters only**
   behind a **global code allowlist ∩ per-guild grant ∩ enable-time
   snapshot ∩ fire-time re-check**. Starter set: four read-only
   output commands (`rep count`, `avatar`, `userinfo`, `rank`)
   plus one reversible write (`kanal slowmode`). Bot-tier
   invocation (Carl `{cmdAdmin}` / YAG `execAdmin`), punitive
   invokes (`warn` etc.), and every command whose manual path is
   confirm/interaction-shaped stay **deferred behind a further
   gate** (§3.7, §9 D8).

The three slices are ordered by added authority, and each is
kill-switchable independently of the others and of Phase 1/2
(§6). If the owner approves only part of this design, the
approved prefix ships; nothing later auto-ships with it.

One-line invariant carries over unchanged: **the rule proposes;
deterministic bot code authorizes, bounds, and executes.** Phase 3
widens *what may propose* (message content, chained hops, a
curated command registry) — it never widens *who executes* or
*with what authority*.

## 1. What RES-1 §6.2 actually deferred (the gates being reviewed)

| Deferred item | RES-1 §6.2 gate (paraphrased, decisive clauses) | This doc |
|---|---|---|
| `invoke_command` | "Per-guild curated command allowlist, structured argv only (§4.6.5), invoker-level tier first (Carl `{command}` model), bot-level tier only behind ManageServer-equivalent gate" | §3 |
| Message-content triggers | "Closed-match first (exact/contains literal, no regex), content caps, R7–R8 re-pass; regex only with instruction metering (YAG numbers)" | §4 |
| Flow→flow chaining (depth > 0) | "DAG-only chaining with the §4.2 graph check as the *sole* path, depth cap already pinned" | §5 |

RES-1 §4.4 already placed `invoke_command` in the L2 tier and
§4.8 already specified the future L2 approval shape (enabler ≠
author, enabler independently passes the ceiling, approval bound
to the rule content hash, single-use). §3.5/§7 below reconcile
that with what Phase 1/2 actually shipped.

## 2. Ground truth: Phase 1/2 as shipped (design deltas start here)

Verified against merged `main` in this worktree; line numbers are
the evidence.

- **Events (4):** `level_up`, `voice_join`, `voice_leave`,
  `member_join` (`core/flows.py:55`). Emission sites funnel
  through `Commands/flows.emit_flow_event` → `build_event` →
  `handle_event` (`Events/voice.py:308/:352/:390/:397`,
  `Events/members.py:707`, `Commands/leveling.py:852`).
- **Actions (9):** `send_message` (L0), `grant_role`/`revoke_role`
  (L1), Phase-2 `add_reaction`/`set_nickname`/`grant_xp`/
  `grant_coins` (L1), `timeout_member`/`untimeout_member` (L2)
  (`core/flows.py:56-83`).
- **Deviation 1 — timeout shipped without second-admin approval.**
  RES-1 §6.2 gates the L2 timeout on R19 + L2 approval (§4.8);
  shipped Phase 1 made it L2-tiered but enablement is
  single-manager (`_require_manager`, `Commands/flows.py:350` =
  Manage Server) + dry-run-required (`can_enable`,
  `core/flows.py:1449`; no enabler≠author check anywhere in
  `Commands/flows.py`). Phase 3 must not silently widen this
  precedent, and must not silently retrofit it either — see
  owner decision D5.
- **Conditions (4):** `level_at_least` (crossing semantics),
  `actor_has_role`, `actor_lacks_role`, `channel_is`
  (`core/flows.py:84`, `_validate_condition` `:390`). Max 3,
  AND-ed. No content condition exists (§4 adds two).
- **Ceiling:** intersection bot ∩ owner ∩ enable-time snapshot,
  re-checked at fire time in `ceiling_denial`
  (`core/flows.py:603`) with per-kind branches; unknown facts
  fail closed; panic-lock blocks punitive kinds (unknown =
  locked). Context built from live objects in
  `Commands/flows.py:_ceiling_ctx` (`:364`) / `_send_ctx`
  (`:431`), cached per (rule, kind, targets) per event.
- **Loop defense is triple today:** (a) dispatcher suppresses
  `actor_is_bot` / `origin in (bot, flow)` events
  (`core/flows.py:965`, outcome `suppressed_bot_origin`);
  (b) the cog drops *all* nested emissions via the
  `_FLOW_IN_FLIGHT` context-var (`Commands/flows.py:464-465` —
  "actions never chain into new firings", catalog §6.1c);
  (c) `find_cycle` (`core/flows.py:749`) runs at save and enable
  (`Commands/flows.py:962`, `:1109`) but `ACTION_EMITTED_EVENTS`
  (`core/flows.py:202`) is **all-empty**, so the static check is
  currently vacuous (pinned: `tests/test_flows_impl1.py:426` —
  `find_cycle(rules)` with the default map returns `None`).
  Depth cap 3 (`DEPTH_CAP`, `core/flows.py:115`) and the
  per-trace visited set (`core/flows.py:992`) exist and are
  tested, but depth > 0 is unreachable by construction.
- **Serialization:** per-guild `asyncio.Lock`
  (`Commands/flows.py:1249`), held across dispatch+execution.
  `asyncio.Lock` is **not reentrant**: a nested `handle_event`
  call from inside `_execute` (same task, lock held) would
  deadlock. This single fact dictates the chaining shape in §5
  (worklist, not recursion).
- **Execution-time re-check exists** (`_execution_recheck`,
  `Commands/flows.py:1214`, called at `:612`): dispatch verdicts
  are re-validated against fresh objects right before
  `_execute`. Phase 3 invoke inherits this pattern (§3.4).
- **Rate/breaker machinery:** per-(rule,actor) interval (5 s
  floor; 1 h floor when a timeout action is present), per-rule
  10/min burst 20, per-guild 120/min burst 240, ≤5 rules fired
  per gateway event, daily guild cap 10 000, denial-storm and
  Discord-error breakers (`core/flows.py:116-129`, `FlowLimiter`
  `:830`, `BreakerTracker` `:1210`). Denials are silent in chat,
  always audited (`flow_executions`, metadata + hashes only —
  rendered content never stored, `core/database.py:2524`).
- **Kill switches today (3 layers + breakers):** global env
  `FLOW_ENABLED` default-off (`core/flows.py:218`), guild env
  allowlist-denylist `FLOW_SUSPENDED_GUILDS`
  (`Commands/flows.py:1578`), per-rule state. **No per-feature
  gates exist** — §6 adds them.
- **Message path today:** `intents.message_content = True`
  (`main.py:65`); `on_message` (`main.py:2009`) returns early
  for bot authors, then custom commands (`_try_custom_command`,
  `main.py:2027`), then `process_commands`. Content is already
  read by automod/analytics/leveling listeners, but **no flow
  event carries content** (catalog §3: "flow events carry ids
  and numbers, not message text"). Log-layer caps exist as
  precedent: `MESSAGE_LOG_CONTENT_CAP = 1000`,
  `BULK_DELETE_CONTENT_CAP = 120` (`Events/messages.py:24-41`).
- **Permission core is ctx/interaction-shaped:**
  `evaluate_kumiho_permissions(ctx_or_interaction, cmd_name,
  default_access)` (`core/checks.py:106`) reads
  `ctx.author/.guild/.bot` or `interaction.user/.guild/.client`,
  then the `command_permissions` DB row, fail-closed on DB
  error. `kumiho_check` (`core/checks.py:216`) wraps it as a
  discord.py check predicate bound to `ctx.command`. **There is
  no principal-only (plain-facts) entry point today** — §3.4
  requires one before any invoke ships.
- **Template audit (FLOW-NIGHT-5) pins:** closed variable
  allowlist, single-pass rendering, escape order (control/bidi
  strip → mass-mention break → markdown+`<` escape → 100-char
  name caps), snowflakes ASCII-typed, `{role}` only from the
  rule's own configured role actions, and zero
  `process_commands`/`get_context(`/`eval(`/`exec(` in flow
  modules. Phase 3 must keep every one of these pins green.

## 3. `invoke_command` (slice 3C)

### 3.1 The non-negotiable shape: registry of leaf adapters, never command dispatch

Catalog §2 already decided the principle: most commands take a
`ctx`/`interaction` (defer, followups, views, confirm buttons —
e.g. moderation's `_is_confirmed` gate) and several *require* an
interactive user. A flow has no interaction to confirm with, so
it must call the same leaf operations the commands call after
confirmation — **never synthesize a fake ctx/interaction.**

Phase 3 therefore defines `invoke_command` as selecting a
**registered flow adapter**, not a discord.py command:

```
action: {
  kind: "invoke_command",
  flow_command_key: "rep_count" | "avatar" | "userinfo" | "rank"
                  | "slowmode" | ...        # closed code enum (§3.6)
  flow_args: {                              # closed per-key schema (§3.3)
    target_member_ref?: "actor" | <snowflake>     # event-bound or configured
    target_channel_ref?: "actor" | "event" | <snowflake>
    seconds?: int                                   # slowmode only, bounded
    ...
  }
}
```

Each registry entry is bot code (in the implementation card,
living next to the flows cog) that declares: the manual command
it mirrors, its arg schema, its authority requirement (§3.4),
its own cooldown, its emitted-events declaration for the static
graph (§5), and a leaf function
`(guild, member, channel, args, loc) -> FlowCommandResult`
returning either a sendable payload (text/embed/file — sent by
the flow executor under the usual `AllowedMentions`-off +
length-cap discipline) or a performed mutation (slowmode).
**The executor never calls `bot.get_command`, `process_commands`,
`get_context`, or the command callback.** A grep pin in the
test suite (extending FLOW-NIGHT-5 §5) asserts this.

Why not "just call the command callback with a fake ctx"? Three
independent failures, each disqualifying: (1) callbacks call
`ctx.defer()` / `interaction.response` / build views — a fake
ctx either crashes or silently drops the confirm/undo surface
the manual path promises (warn's undo button, slowmode's undo
view); (2) identity: `ctx.author` would have to be coined —
trigger actor (spend-their-coins trap, catalog §2 rule 1) or
owner or bot — each choice is a different security model
smuggled in as plumbing (§3.2 settles it explicitly instead);
(3) cooldowns/checks bind to the fake ctx's author, corrupting
the exact accounting §3.4 needs. Rejected in §8 (A1).

### 3.2 Authority model: invoker-tier (rule owner), bot-tier deferred

Two named tiers, mirroring Carl `{command}` vs `{cmdAdmin}` and
YAG `exec` vs `execAdmin` (RES-1 §1.1/§1.2). Phase 3 ships
exactly one:

| | **Invoker-tier (Phase 3C — ship)** | **Bot-tier (deferred gate)** |
|---|---|---|
| Authority = | rule owner ∩ bot ∩ snapshot ∩ command's own gate, evaluated **as the owner** at fire time | bot ∩ snapshot only; owner gate replaced by a Manage-Server-equivalent + second-admin approval |
| Precedent | Carl `{command}` "checks the user's permissions before executing"; YAG `exec` "as the triggering user" (here: as the *rule owner*, see below) | Carl `{cmdAdmin}`; YAG `execAdmin` |
| Owner demoted | next fire denied `invoke_owner_lost`, rule auto-suspends (same shape as `ceiling_owner_lost`, §4.1 of RES-1) | rule keeps firing as long as bot can — the Dyno failure mode (RES-1 §1.4) |
| Enable requirement | author passes §3.4 at enable; dry-run required (L1 lifecycle) | enabler ≠ author, enabler independently passes, hash-bound single-use approval (RES-1 §4.8) — **not built yet** |

Why "invoker" means the **rule owner**, not the trigger actor:
RES-1 §4.1 already rejected the trigger-actor ceiling as the
primary model ("member reaches level 15 → grant role" fires
*because* an unprivileged member leveled; checking the member
would deny every legitimate flow). Invoke inherits the Phase-1
answer: the human who vouched for the rule is the invoker. The
trigger actor is only ever a *subject/target* (e.g. the member
whose avatar `avatar` shows), never an identity. This also
closes the catalog §2 identity trap by construction: no adapter
may debit, spend, or act-as the trigger actor; adapters that
cannot be expressed owner-as-actor are excluded (§3.6).

Bot-tier is not rejected forever — it is the only model that
makes "run `/timeout` for me" (owner lacks Moderate Members,
bot has it) work — but it converts every rule author into the
bot for allowlisted commands, which is precisely T2
(privilege escalation) if the gate is ever mis-set. It needs
the §4.8 approval machinery Phase 1/2 did not build (Deviation
1), per-command explicit opt-in at the *guild* level on top of
the code registry, and its own red-team pass. Owner decision
D8 keeps it out of 3C.

### 3.3 Structured argv only (no string interpolation, ever)

- `flow_args` is a **closed per-key schema** validated at save
  (same posture as `_validate_action`, `core/flows.py:298`):
  each arg is one of — a ref enum (`actor`/`event`/configured
  snowflake, resolved against the rule's guild at fire time),
  a bounded int (slowmode seconds ∈ [0, 3600] in v1 — stricter
  than the manual command's 21 600 cap, §3.6), or a closed enum
  string. Snowflakes must pass the existing ASCII-digit typing.
- **No free-text args in v1.** No arg may be filled from event
  content, display names, template rendering, or matched
  message text (§4.5). A future text-arg adapter (none in the
  starter set) would need its own design: admin-literal template
  rendered single-pass through the §4.6/FLOW-NIGHT-5 escaping
  pipeline, like `send_message` text — never raw splice.
- Args are **re-validated at fire time** (tampered row ≠ widened
  invocation; same posture as the timeout-minutes re-check at
  `core/flows.py:1104`). Unknown arg keys, wrong types, or
  out-of-bound values → `denied_target/bad_invoke_args`,
  audited, counted toward breakers.
- The action stores `flow_command_key` + `flow_args` JSON only.
  There is **no command-line string anywhere** — not in the
  rule row, not in the audit row, not in logs. (Column naming
  follows the house DDL lesson: `flow_command_key`, never bare
  `command`/`key`/`value` — §7.)

### 3.4 Per-command re-evaluation at fire time (four gates, all must pass)

An `invoke_command` action passes through the existing
`_decide_action` pipeline (kill switches → depth → daily cap →
dangling-target → ceiling) and then, inside the ceiling layer,
a new `invoke_command` branch enforces — in order, fail-closed:

1. **Code allowlist:** `flow_command_key` ∈ the global registry
   (§3.6). Unknown key (tampered row, future renamed command) →
   `invoke_not_allowlisted`. This is the security boundary;
   it is code, reviewed in PRs.
2. **Guild allowlist:** the key must be granted for this guild
   in the per-guild allowlist table (§7) — guild admins may
   *narrow* the global set, never widen it. Missing grant →
   `invoke_guild_denied`. (RES-1 §6.2 says "per-guild curated
   allowlist"; the global∩guild intersection is the stricter
   reading and the only safe one — a guild grant for a key the
   code registry dropped must be inert.)
3. **Owner-as-invoker gate:** the command's own manual gate,
   evaluated with the rule owner as principal:
   - `kumiho_check` default access (`owner` for slowmode,
     `public` for the read-only four) via
     `evaluate_kumiho_permissions` semantics — bot-owner bypass,
     guild-owner bypass, Administrator-passes-defaults, DB
     `command_permissions` row (disabled → deny; role list →
     owner must hold one), fail-closed on DB error.
   - plus each registry entry's Discord-permission requirement
     on the **owner** (slowmode: owner needs `manage_channels`
     or Administrator/guild-owner, at fire time) and on the
     **bot** (slowmode: bot `manage_channels` in the target
     channel *now*; read-only adapters: bot `send_messages` +
     `view_channel` in the output channel).
   - plus the Phase-1 snapshot bound: owner must still hold
     the snapshotted roles (`ceiling_denial` shared prelude,
     `core/flows.py:618`) — a promotion never widens, a demotion
     suspends (`invoke_owner_lost` → auto-suspend, mirroring
     `ceiling_owner_lost`).
   - Target-side: same house rules as member-target actions —
     target resolved in the rule's guild, never the guild
     owner for writes, never a bot target where the manual
     command refuses bots (`rank` refuses bots today), target
     strictly below owner∩bot where the adapter mutates.
   - Panic lock: `slowmode` (a channel-config write) is
     blocked while panic-locked — unknown lock state = locked
     (same fail-closed posture as punitive kinds,
     `core/flows.py:613`). Read-only adapters are not blocked
     by panic (they mutate nothing; audit logging still runs).
4. **Both cooldown systems, stricter wins:** the flow buckets
   (per-(rule,actor) interval, per-rule, per-guild — spent
   once per rule per event as today) **and** the mirrored
   command cooldown (e.g. `rank`/`avatar` manual cooldown is
   1 per 5 s per user). The command cooldown bucket is keyed
   `(flow_command_key, guild_id, owner_id)` — **owner-scoped,
   never trigger-actor-scoped**: keying it to the trigger actor
   would let any member burn or bypass it by spamming/avoiding
   triggers, and keying it per-rule would let rule churn reset
   it. Denial → `invoke_cooldown` (a `denied_rate` outcome with
   this reason_code), silent in chat, breaker-counted.

**Prerequisite refactor (impl card, not this design):**
`evaluate_kumiho_permissions` takes a ctx/interaction
(`core/checks.py:106`). The invoke path has neither. The
implementation card must extract a principal-facts entry point
(e.g. `evaluate_kumiho_permissions_for_principal(*, user_id,
guild facts…, cmd_name, default_access)`) with the ctx/ilib
wrapper delegating to it, pinned by equivalence tests against
the current function (same DB-row semantics incl. the
legacy-rename probe and fail-closed errors). Building a
namespace fake-ctx to reuse the current signature is rejected
(A2): it would quietly reintroduce the fake-ctx class §3.1
bans. This refactor touches `core/checks.py` — a double-pass
impact surface per house rules — and is the riskiest plumbing
in 3C; it should land as its own reviewed step before any
adapter.

**Execution-time re-check:** the adapter call goes through the
existing `_execution_recheck` point (`Commands/flows.py:612`):
gates 1–4 are re-evaluated against fresh objects immediately
before the leaf runs, not only at dispatch. A command granted
then revoked between dispatch and execution must not run.

### 3.5 Tiering and approval

- Read-only output adapters (`rep_count`, `avatar`,
  `userinfo`, `rank`): **L1** (dry-run required before first
  enable, single-manager enable — the shipped L1 lifecycle).
  They mutate nothing; their risk is output spam/disclosure,
  bounded by §3.4.4 + output discipline (§3.6 notes).
- `slowmode`: **L1 invoker-tier in v1** if the owner so decides
  (D6), else L2. Recommendation: L1 *with* the owner-side
  `manage_channels` requirement live at fire time (strictly
  stronger than today's shipped timeout-L2 single-manager
  enable), dry-run required, panic-blocked. Rationale: it is
  reversible, channel-scoped, audit-reasoned, and the owner
  gate is re-checked per fire. If the owner prefers uniform
  "any write invoke = L2", D6 flips it and §3.2's bot-tier
  approval machinery becomes a 3C prerequisite for slowmode
  only — the design supports either; the decision must be
  explicit, not inherited from Deviation 1.
- **Bot-tier invoke (any key): L2, deferred.** Requires
  enabler ≠ author + independent ceiling pass + hash-bound
  single-use approval (RES-1 §4.8) — machinery that does not
  exist in tree today. Building it is a separate card (§9).

### 3.6 Starter set (global code registry v1) with per-command risk notes

Recommendation: **five keys.** Each row: manual surface today,
gate, cooldown, output/mutation, risk notes specific to
invoking it from a flow.

| Key | Mirrors | Gate (manual → invoker) | Cooldown (manual) | Effect | Risk notes |
|---|---|---|---|---|---|
| `rep_count` | `rep count [@member]` (`Commands/reputation.py:357`) | none explicit (guild check in body) → public | none | read-only embed/text of a member's rep total to the output channel | Cheapest read. Output is a number + name — names pass through adapter output discipline (mentions off). Per-(guild,owner) flow cooldown still applies, so it cannot become a rep-spam cannon. |
| `avatar` | `avatar [@user]` (`Commands/utils.py:150`) | public | 1 / 5 s per user | embed with avatar URLs (global + server) | External URLs in embed image/fields — bot-fetched, not member-supplied text; still sent with mentions off. `member or ctx.author` default becomes `actor`-ref default in the adapter. |
| `userinfo` | `userinfo [@user]` (`Commands/utils.py:298`) | public | 1 / 5 s per user | embed: join/create dates, status, activity name, key perms | Richest disclosure of the four: perms list + activity are already profile-visible to members who can run the public command, so no *new* class of data — but a flow can post it on a trigger (join → userinfo) into a channel where the subject never asked. Mitigation: guild grant required (§3.4.2) + output channel is admin-chosen. Activity name is app-controlled text → output discipline applies verbatim. |
| `rank` | `rank [@member]` (`Commands/leveling.py:1009`) | `kumiho_check("public")`, `guild_only` | 1 / 5 s per user | embed + rendered PNG rank card file | **File output is new for the flow executor** (today text-only sends). PNG rendering is CPU work per fire — flow buckets bound it, but the adapter must reuse `_render_rank_card`/`build_rank_embed` (no reimplementation) and the send must cap file size. Bot targets refused (manual parity). Wave-2 candidate if file-send complicates 3C (D7). |
| `slowmode` | `kanal slowmode <seconds> [#channel]` (`Commands/administration/moderation.py:990`) | `kumiho_check("owner")` + bot `manage_channels` | none (manual) | sets channel slowmode delay; reversible (0 = off) | Only write in the starter set. Flow cap seconds ≤ 3600 (manual allows 21 600). Owner must hold `manage_channels` live (§3.4.3). Panic-lock blocked. Oscillation (on/off flip-flop) is bounded by per-(rule,actor) interval + guild buckets + breakers; static graph edge: none (slowmode emits no flow event). Manual path's undo view is *not* reproduced — the flow audit row + `reason="flow:<rule>"` is the undo trail (set slowmode 0 via a paired rule or manually). |

Explicitly **excluded from v1**, with the decisive reason each
(this list is the review surface — adding a key later is a code
change + this table updated + red-team re-pass):

| Command(s) | Why excluded |
|---|---|
| `say` (prefix + slash, `Commands/fun.py:411/:1363`) | Webhook impersonation as a named user — L3 forbidden for flows (RES-1 §4.4, catalog §2 `say_as_user` EXCLUDE). The safe form already exists: `send_message` as the bot. |
| `timeout`/`untimeout` *as invokes* | Redundant: direct flow actions already ship (L2, capped ≤60 min, ≥1 h floor). Invoking the command would also drag in its confirm/undo view surface for zero gain. |
| `warn` (`Commands/administration/moderation.py:1116`) | Punitive DB write + member-visible ping + `can_moderate` hierarchy + panic refusal + interactive undo. This is a bot-tier/L2 candidate for a *future* gate (adapter would need hierarchy, panic, and a no-view undo story), not an invoker-tier starter. |
| `kick`, `ban/unban/softban`, `purge` | Confirm-gated manual paths (`_is_confirmed`); destructive/irreversible; catalog §2 Phase-2-at-earliest / flows-excluded. No adapter may bypass a manual confirmation. |
| Channel/role CRUD (`kanal olustur/sil/nuke`, role create/delete) | L3 (RES-1 §4.4). `nuke` clones+deletes a channel — never automatable. |
| Voice punish/move (`ses mute/deafen/disconnect/move`) | Member-visible disruption with private-voice interactions (catalog §2); no starter need. Defer with warn-class review if ever. |
| Economy self-service (`daily`, `work`, gamble, `pay`, balance…) | Identity trap (catalog §2 rule 1): `ctx.author`-keyed money movement cannot be re-keyed to owner/actor safely. Capped minting already exists as direct `grant_coins`. |
| `owner eco-give/eco-take/ban…`, `owner sync` (`Commands/owner.py`) | Bot-owner authority, not guild authority. Never in any registry (double lock: code registry + `kumiho_check` owner semantics both refuse). |
| Config writers (`yetki …`, `setup`, `db *`, `language`, ticket/poll/giveaway/suggestion setup & creators) | Permission/config writes are L3 (catalog §2 never-actions). Creators (`poll create`, giveaway create, ticket open, `suggest send`) are content-generation surfaces (fake giveaways with coin prizes = minting). |
| Interactive panels (`modpanel`, `oneripanel`, multiplier panel, tur/onboarding) | Views/buttons require a real interaction; no leaf exists. |
| `nsfw …` | Channel NSFW-gating semantics (slash `nsfw=True`) would need per-channel re-evaluation the registry does not do in v1. |
| Flows' own management (`f.akıs …`), custom-command *management* (`ozelkomut ekle/sil`) | Self-modification: a flow must never create/edit/disable flows or triggers. (Firing a static custom-command *response* already has the `send_message` equivalent; no key needed.) |
| `ping`, `about`, `owners`, `banner` | Harmless but worthless as automation (`ping` output is latency noise; `banner` needs a `fetch_user` round-trip for an embed nobody automates). Excluding keeps the starter set reviewable; adding later is one registry row. |

### 3.7 Recursion through invoked commands (depth accounting)

- An invoke is **one action hop**: depth is unchanged *by* the
  invoke itself (the rule firing is the hop; §5 owns depth).
- Side effects of the leaf (slowmode edit, rank read) emit
  gateway events whose origin is the **bot** — Layer-1
  suppression applies exactly as today (R13): they never fire
  flows on their own. The only way an invoke's consequence
  chains is the declared internal-emission edge (§5.2) — and
  **no starter adapter declares one** (all five are
  edge-free), so in 3C-as-shipped, invoke→chain is structurally
  impossible, not merely policy-denied. A future adapter with
  an internal edge (e.g. an XP-granting leaf) must declare it
  in the registry, feeding `find_cycle` (§5.3) — undeclared
  edges are a review blocker.
- Invoked output messages are bot-sent gateway messages:
  `message_created` content rules (§4) must **not** match them
  (origin suppression, R27). The bot never becomes its own
  trigger audience.

### 3.8 Audit deltas for invoke

`flow_executions` gains `flow_command_key` (§7) + existing
`action_kind='invoke_command'`, `action_tier`, typed targets.
New reason codes (stable enum strings, matching existing
style): `invoke_not_allowlisted`, `invoke_guild_denied`,
`invoke_owner_lost`, `invoke_bot_lost`, `invoke_cooldown`,
`invoke_bad_args`, `invoke_panic_locked`. Outcomes reuse
`executed` / `denied_ceiling` / `denied_rate` / `denied_target`.
The Discord-side audit reason remains `flow:<rule_id>`
(existing `_execute` convention, `Commands/flows.py:729`) —
slowmode's channel edit will show it in the guild audit log.
No arg values beyond ids/enums are stored (there are no
free-text args to leak).

## 4. Message-content triggers (slice 3A)

### 4.1 New event: `message_created` (guild only)

One new event type in `EVENTS`, emitted from `main.py:2009`
`on_message` next to the existing custom-command hook, through
a new `emit_flow_event`-compatible builder that carries the
same payload contract as today **plus two ephemeral fields**
that never reach storage (§4.4):

```
event: { type: "message_created", guild_id, actor_id,
         actor_is_bot: False|True, actor_role_ids, channel_id,
         message_id, created_at, origin: "user",
         _content_match_view: <ephemeral, see §4.4> }
```

Guards at emission (all fail-silent, never break `on_message` —
host-listener rule, catalog §6.3):
- `message.guild is None` → no emission (DMs never fire flows;
  R12 holds).
- `message.author.bot` → no emission (today's early return at
  `main.py:2010` already covers it; belt-and-braces in the
  builder, dispatcher suppression remains the backstop).
- Emission is wrapped so a flows failure can never break
  command processing (existing `emit_flow_event` posture).

**Ordering vs commands (owner decision D2, recommendation):**
emit *after* `_try_custom_command` returns False but
*independently* of `process_commands` — i.e. a message that is
both a content match and a bot command fires flows **and** the
command (flows never consume messages). v1 additionally
**skips content matching for messages that parse as bot
invocations** (prefix/mention form, reusing the
`parse_invocation` posture in `core/custom_commands.py:148`):
admins write literal triggers against member chatter, not
against `f.` commands — this prevents "contains `<literal>`"
rules from firing on command traffic the admin did not mean,
and prevents a content rule from becoming a shadow command
system. Alternative (match everything) is recorded in §8/A5.

### 4.2 Closed-match conditions only (no regex in v1)

Two new condition kinds, AND-ed with the existing four, max 3
conditions total unchanged:

| Kind | Semantics | Caps (save + fire time) |
|---|---|---|
| `content_exact` | full message content == configured literal (case-sensitive in v1, see below) | literal 1–128 chars; no control/newline chars (save-time reject) |
| `content_contains` | configured literal is a substring of message content (case-sensitive in v1) | literal 1–128 chars; examined content capped at 2 000 chars (Discord's regular limit; longer content is truncated for *matching* only, never stored) |

- **No regex, no glob, no word-boundary mode, no OR-trees.**
  Regex returns only behind YAG-style instruction metering
  (RES-1 §6.2 / §1.2: per-regex instruction caps) — a separate
  future design, explicitly not smuggled into 3A as a
  "contains with patterns" flag.
- **Case policy (owner decision D3):** recommendation is
  case-sensitive matching in v1. Casefolding is locale-loaded
  (Turkish `İ/i` — Kumiho ships tr/en/de/fr/es) and turns
  "`!SOS` triggers" into surprising matches; admins can write
  one rule per casing variant. If owners find this painful,
  add an explicit `content_contains_ci` kind later with
  Unicode-default casefold pinned by tests — do not retrofit
  silently.
- Trimming: `exact` compares against content with leading/
  trailing whitespace stripped (a literal `hello` matching
  `" hello "` is the admin's intent; a literal with meaningful
  edge spaces is rejected at save as whitespace-only-edge —
  simpler: literals may not have leading/trailing whitespace).
- Match evaluation is a **pure function** over (literal, capped
  content) in `core/flows.py`, same deterministic-decision
  posture as `condition_matches` (`core/flows.py:540`): no
  I/O, no DB, never raises (garbage in → no match).

### 4.3 Rate posture (content is the highest-volume trigger)

`message_created` is orders of magnitude busier than voice/
level events, and the *trigger actor* is fully
attacker-controlled (any member can type the literal). Existing
buckets already bind: per-(rule,actor) interval (default 5 s —
a spammer re-typing the literal gets 1 fire/5 s/rule, silent
denials after), per-rule 10/min burst 20, per-guild 120/min,
≤5 rules per event, daily cap, breakers. 3A adds two contours:

- **Content rules carry a floor:** a rule with any
  `content_*` condition has an effective per-(rule,actor)
  min-interval of **max(configured, 5 s)** — i.e. cooldown 0 is
  not available for content rules (the dispatcher already
  floors at `RULE_ACTOR_MIN_INTERVAL` when `cooldown_seconds`
  is unset; 3A makes the floor explicit for content rules even
  if an admin sets `cooldown=0`). Rationale: voice-flap
  mitigations assumed a human-speed trigger; typing is 60/min.
- **No per-channel exemption:** `channel_is` conditions still
  available to scope a content rule to one channel; the
  per-guild bucket is shared regardless (a literal matched in
  50 channels cannot exceed guild caps).

### 4.4 Privacy: content is matched in memory, stored never

This is the load-bearing privacy rule of 3A, stated as
invariants the implementation card must pin with tests:

1. **No content storage, anywhere.** The matched message's
   content is not written to `flow_executions`, not written to
   logs (no `log.info("%s", content)` — reason codes only),
   not written to any new table, not kept in the limiter state
   (stamps are timestamps only, as today). Audit rows for a
   content-rule fire record: `trigger_type='message_created'`,
   `trigger_actor_id`, `target_channel_id`, `message_id`
   (an id, not content — needed so `add_reaction` can target
   the message, Phase-2 parity), outcome, reason_code
   (`content_matched` is *not* even stored — `executed` +
   the rule's `rule_version` hash already identifies which
   literal matched; the literal itself lives only in the
   rule row the admin wrote).
2. **Counters only.** "How often did this rule match/fire?"
   is answered from `flow_executions` counts by outcome/
   reason (the Phase-1 observability derivation pattern:
   counters derived from append-only audit at read time, no
   counter table). Never from sampled content.
3. The ephemeral match view exists only inside the emission
   call stack: builder → `condition_matches` → dropped.
   It is not copied into `event["values"]` (the template-value
   dict), not into `ctx_for` caches, not into dry-run
   previews beyond a boolean "would match".
4. **Dry-run parity:** synthetic dry-run events for content
   rules use a *fixture literal supplied by the tester*
   (the test button takes the sample text) — the same
   in-memory posture; the fixture text is rendered back only
   to the tester in the ephemeral preview, never persisted
   (preview discipline = today's §4.5 posture).
5. Retention: rule rows hold admin-authored literals (data the
   admin typed into a rule — same storage class as template
   text today). Deleting a rule deletes its literals with it.
   No member content outlives the emission call.

Why this is acceptable at all: the bot already holds the
message-content intent (`main.py:65`) and already reads content
for automod/leveling/analytics. 3A does not widen *collection*;
it widens *one additional in-memory consumer* whose outputs are
counts and ids. The alternative readings (store matched
content "for debugging", sample into logs) are rejected in
§8/A6 — every competitor's content surface that stores text is
a privacy incident waiting for a guild to ask.

### 4.5 Injection via matched content: content is a condition, never a value

The threat (RES-1 T4, R7/R8): attacker-controlled message text
reaches a template, an argv, or a command line. 3A's rule is
absolute and simpler than escaping:

- **Matched content never becomes a template variable.** No
  `{content}` in `TEMPLATE_VARS` in v1. A rule that matches
  `!sos` and sends "help is coming" is the shape; a rule that
  echoes the message is not constructible. (A future
  `{content}` var would need the full FLOW-NIGHT-5 escaping
  pipeline + a ≤100-char cap + multiline policy + its own
  red-team re-pass — separate design, D4.)
- **Matched content never becomes an invoke arg** (§3.3: no
  free-text args in v1; refs are `actor`/`event`/configured
  ids resolved by the cog, never parsed out of text).
- **Matched content never becomes a target.** Role/channel/
  member targets in 3A rules are the same configured ids or
  event-subject bindings as Phase 1/2 — never substrings of
  the message (an `@everyone`-bearing message cannot aim a
  grant).
- The literal itself is admin-authored (Manage-Server gated,
  ceiling-checked like every rule) and is matched, not
  rendered. A literal containing `@everyone` matches messages
  containing that text; it cannot *send* a ping — sends carry
  `AllowedMentions` all-off as today, and template literals
  with mass mentions are already neutralized by the send
  discipline (FLOW-NIGHT-5 §3).

### 4.6 What 3A deliberately does not add

- No `message_edited` trigger (edit-to-match double-fires and
  lets a member bait a rule after posting innocently; parity
  with catalog §1A `message_edited` existing but unused).
- No attachment/embed-content matching (metadata only is a
  different surface; not needed for the vision cases).
- No content rules in DMs (no guild context — R12).
- No cross-channel content reads (a rule sees only its own
  guild's message that triggered it).

## 5. Flow→flow chaining (slice 3B)

### 5.1 The one path: internal hops, DAG-only

Phase 3 permits depth > 0 through exactly one mechanism:

> After an action **succeeds**, the flows cog may enqueue an
> **internal hop event** — generated by bot code, tagged
> `origin="flow"`, `internal_hop=True`, carrying the original
> `trace_id` and `depth+1` — if and only if the action's
> registry declaration lists that hop event (§5.2) **and** the
> static graph (§5.3) contains the corresponding edge.

Everything else about origins is unchanged from Phase 1/2:

- **Gateway events caused by bot actions never chain.** A
  `grant_role` produces a real `on_member_update`; a
  `send_message` produces a real `on_message`; an invoke
  produces real edits/sends. All arrive with bot/`flow`
  origin (audit-actor resolution + dispatcher suppression,
  `core/flows.py:965`) and are suppressed — R13's guarantee
  ("bot actions can never chain flows") survives Phase 3
  verbatim for the gateway surface. This matters because
  gateway events are *not reliably taggable*: Discord does
  not stamp our `flow:<rule>` reason onto events we can read
  synchronously, and audit-log actor resolution lags. Chaining
  on gateway re-entry would be both racy and unauthenticated;
  chaining on cog-generated hops is deterministic and inside
  our own audit boundary.
- **The `_FLOW_IN_FLIGHT` drop is replaced, not removed.**
  Today any nested emission during execution is dropped
  (`Commands/flows.py:464`). In 3B the cog processes hops from
  an explicit per-trace worklist (§5.4); *gateway* re-entry
  during execution (a host listener firing mid-action) is
  still dropped/counted exactly as today (`suppressed_bot_origin`
  sampled audit). The drop becomes origin-aware instead of
  blanket.

### 5.2 Emitted-events declaration (filling the vacuous map)

`ACTION_EMITTED_EVENTS` (`core/flows.py:202`) gains real edges
for internal hops only. Proposed v1 table (each row is a
reviewable claim "this action, on success, can synchronously
produce this fact inside the cog"):

| Action | Internal hop (on success) | Why |
|---|---|---|
| `grant_xp` | `level_up` (if the grant crossed a level — leveling's `add_xp` already decides this at `Commands/leveling.py:852`) | The one Phase-2 action whose consequence is an existing Phase-1 trigger. Today the cog suppresses the nested emission via in-flight guard (comment at `core/flows.py:209`); 3B makes it a declared hop instead. |
| `send_message` | `message_created` (hop carries ids only — **no content match view**, §5.5) | Lets "on level-up post in #announce" chain to "on bot announce, add reaction" style rules — but see §5.5: content conditions never evaluate on hops in v1. |
| `invoke_command` | per-adapter declaration; **starter set declares none** | §3.7. A future adapter with a hop must declare it here + in its registry row. |
| all others (`grant_role`, `revoke_role`, `timeout_member`, `untimeout_member`, `set_nickname`, `add_reaction`, `grant_coins`) | — none in v1 | Their gateway consequences stay suppressed (R13). Adding e.g. `grant_role → role_added` needs a `role_added` trigger event first (catalog §1A has the listener shape; not in 3B scope, D9). |

Note the `grant_xp → level_up` hop is *edge-triggered by the
leveling decision itself* (old_level < new_level crossing), not
"XP was granted" — the hop event carries the same
`level`/`old_level` pair the guest emission carries today, so
`level_at_least` crossing semantics (§3 catalog) apply
unchanged at depth 1.

### 5.3 Static cycle check becomes load-bearing (sole path)

`find_cycle` (`core/flows.py:749`) is already called at save
and enable (`Commands/flows.py:962/:1109`); with §5.2's table
it stops being vacuous. 3B rules:

- The graph is built per guild over **non-disabled** rules
  (drafts included at save-time check of the edited rule;
  enabled+testing at enable-time check — the implementation
  card pins the exact sibling sets, mirroring today's calls).
- A self-loop or any cycle → **hard reject at save** with the
  cycle printed by rule name ("Rule X grants XP → levels →
  Rule Y posts → Rule X …"), same UX as RES-1 §4.2 Layer 2.
  No override flag exists (an admin override would defeat
  "sole path").
- Acyclic depth of the chain (longest path) > 2 → save-time
  **warning** (not reject): depth cap 3 (§5.4) still bounds
  runtime, but a 3-hop chain is announced so admins see the
  fan-out they built. Depth is computed from §5.2 edges only.
- Invoke adapters participate via their declared edges (§3.7);
  starter adapters add none, so 3C alone cannot create a
  cycle — but the check must run on the union graph
  (direct actions + invoke edges) from day one, because a
  later adapter row is a one-line change that must not
  silently open a cycle.

### 5.4 Depth/trace semantics at depth > 0 (worklist, no recursion)

Constraints inherited: `DEPTH_CAP = 3` (`core/flows.py:115`),
per-trace visited set denies `(trace_id, rule_id)` re-entry
(`denied_loop/trace_reentry`, `core/flows.py:992`), per-event
fired cap `MAX_RULES_PER_EVENT = 5`.

Design (implementation shape, for the impl card to follow):

1. `handle_event` keeps its per-guild lock
   (`Commands/flows.py:468`). Inside the lock it runs a
   **worklist loop**: dispatch event → execute allowed
   decisions sequentially → for each successful action with a
   declared hop, append the hop event to the worklist →
   dispatch next hop (depth+1, same `trace_id`, visited set
   threaded through — `dispatch_decisions` already returns
   the updated visited set, `core/flows.py:953`) → until the
   worklist drains or caps trip. **No recursive `handle_event`
   call** — the non-reentrant lock (§2) makes recursion a
   deadlock, and a loop makes depth accounting trivially
   auditable (every hop is one audit-visible iteration).
2. **Depth semantics:** depth = hop count from the originating
   user event (0 = direct response, as today). A hop is only
   enqueued if `depth+1 <= DEPTH_CAP`; beyond →
   `denied_depth/depth_exceeded` audit row per would-be hop
   action (existing machinery, `core/flows.py:1074`). The
   cap counts *hops*, and the visited set counts *rules* —
   both bind (a 2-rule ping-pong A→B→A is caught by visited
   at depth 2 long before the cap).
3. **Trace-wide firing budget:** `MAX_RULES_PER_EVENT` today
   caps rules fired per *gateway event*. In 3B the same
   constant caps rules fired **per trace** (all hops summed):
   a trace that has fired 5 rules denies further matching
   rules on later hops as `queue_full/event_rule_cap`.
   Rationale: per-hop caps would allow 5×4=20 firings from one
   user action — fan-out multiplication (T6) reintroduced
   through the chaining door. (Owner may tune the number via
   the existing constant; the *per-trace* scoping is the
   security-relevant part, D10.)
4. **Rate buckets are spent per dispatch** as today (limiter
   check inside `dispatch_decisions`), hops included — a
   chained rule firing consumes its own (rule,actor) stamp
   with the *original* actor (the user whose event started
   the trace), never a synthetic bot actor. This keeps R3
   flapping math intact across hops: the flapper's trace
   still gets one interval window.
5. **Fail-closed mid-trace:** a hop whose context fails to
   build (member left between hops) denies as
   `denied_target` on that hop only; earlier hops' effects
   are **not rolled back** (Discord mutations have no
   transaction), but the trace stops enqueueing further hops
   from the failed action (its success precondition failed).
   Partial-trace visibility is via audit rows sharing the
   `trace_id` — "why did/didn't this fire" stays answerable
   (§4.7 of RES-1).
6. **Dry-run:** hops are evaluated in dry-run too (preview
   shows the whole would-be chain, each hop `outcome=dry_run`),
   spending no live budget (existing peek semantics). The
   L1/L2 dry-run-required enable gate therefore covers chains,
   not just first hops. A chain whose any hop denies in
   dry-run shows the denial in the preview — admins fix the
   chain before enabling, not after.

### 5.5 Content conditions on hops (explicitly closed in v1)

A hop event (§5.2) carries **no content match view**: content
conditions evaluate **False** on hop events in v1. Consequences:
`send_message → message_created` hops can chain to
non-content rules (e.g. add_reaction to the announcement by id,
grant a role), but a `content_contains` rule can only fire on
real member messages (3A). This closes R27 (bot's own output
matching a content literal → loop) structurally: the loop
needs a content match on a bot message, and hops never match,
while gateway bot messages are origin-suppressed. Two locks,
either sufficient. Lifting this (content rules on hops) needs
the §4.4 ephemeral-view design to extend to cog-generated
text (admin-authored template output — actually *less*
untrusted than member text) — recorded as future work in §8/A7,
not v1, because it reopens the "bot output as trigger text"
question the owner should decide with eyes open (D10).

### 5.6 What chaining must never become

- No gateway re-entry chaining (§5.1) — the cog does not
  subscribe to its own side effects.
- No cross-guild hops (hop events inherit the origin guild;
  `dispatch_decisions` cross-guild denial `core/flows.py:982`
  applies per hop).
- No hop without a declared edge (§5.2 table is exhaustive;
  undeclared = no enqueue, no audit surprise).
- No cycles (static, §5.3) and no re-entry (visited, §5.4.2) —
  defense in depth: the static check teaches at save time, the
  runtime checks catch whatever the static model missed
  (e.g. `grant_xp` crossing behavior changing in leveling).

## 6. Rollout gates and kill switches

Existing layers (unchanged): `FLOW_ENABLED` (global, default
off) → `FLOW_SUSPENDED_GUILDS` (per-guild env) → rule state →
breakers. Phase 3 adds **per-feature env gates, each default
off, each independent**:

| Gate (env) | Controls | Default |
|---|---|---|
| `FLOW_CONTENT_TRIGGERS_ENABLED` | 3A emission + the two content conditions (rules using them deny `feature_off` if flipped mid-flight) | off |
| `FLOW_CHAINING_ENABLED` | 3B hop enqueueing (declared hops drain as no-ops when off; depth-0 firing unaffected) | off |
| `FLOW_INVOKE_ENABLED` | 3C invoke actions (deny `invoke_feature_off` when off) | off |

Plus the per-guild invoke allowlist (§3.4.2) as the guild-level
switch for 3C, and bot-owner control of all env values (same
trust as `FLOW_ENABLED` today). Flipping any gate off mid-flight
must be safe: in-flight traces finish their current hop and
enqueue nothing new (worklist checks the gate per hop).

**Rollout sequence (evidence-gated, mirroring RES-1 §6.1 /
FOXY-AI §7 discipline):** bot-owner enables per feature, then
per guild cohort (start: owner-trusted test guild / the
emulator + FakeDB suites → 1–2 real guilds → wider). Before
widening each step, observe from `flow_executions`: fire counts
by outcome/reason, breaker trips, `invoke_*` denials, content-
rule match → execution ratio, max observed trace depth/fan-out.
**Abort criteria:** any `executed` row that a replay of the
decision logic cannot reproduce; any content-bearing audit row
(§4.4 violation); any chain exceeding caps; breaker-trip rate
above Phase-1 baseline. Rollback = flip the feature env (and,
for 3C, revoke guild grants); rule rows are preserved inert,
exactly like today's guild suspension.

**Owner approvals required before each slice ships** (human,
not env): 3A — approve §4 semantics (case policy D3, command-
message skip D2); 3B — approve §5.2 edge table + per-trace
budget (D10); 3C — approve starter set (§3.6), slowmode tier
(D6), and the `core/checks.py` principal refactor (§3.4);
bot-tier invoke — separate future approval (D8) incl.
building §4.8 approval machinery.

## 7. Guardrail spec deltas vs Phase 1/2 (consolidated)

| Surface | Phase 1/2 (shipped) | Phase 3 delta |
|---|---|---|
| Events | 4 | + `message_created` (3A, guild-only, bots suppressed at emission + dispatcher) |
| Conditions | 4 kinds, ≤3 AND | + `content_exact`, `content_contains` (3A; literal ≤128 chars, case-sensitive v1, examined content ≤2 000 chars, never stored) |
| Actions | 9 closed kinds | + `invoke_command` (3C; `flow_command_key` closed registry + `flow_args` closed schema; no free text) |
| Authority | owner ∩ bot ∩ snapshot | unchanged for direct actions; invoke adds command's own gate asOwner + guild allowlist ∩ code allowlist (§3.4); bot-tier deferred (needs §4.8 machinery) |
| Loops | origin suppression + vacuous cycle check + depth machinery (unreachable) | + internal-hop chaining (3B): declared edges only, `find_cycle` load-bearing with real edges, per-trace firing budget, worklist inside guild lock; gateway re-entry still suppressed (R13 intact) |
| Rates | buckets + breakers | unchanged constants; content rules floor per-(rule,actor) interval at 5 s; invoke adds owner-scoped command cooldown; trace-wide rule budget for chains |
| Templates | closed vars, single-pass | unchanged; **no `{content}` var in v1**; invoke args may not be template-filled in v1 |
| Audit | `flow_executions` metadata+hashes | + `flow_command_key` column (below); new reason codes (§3.8, `feature_off` family in §6); content rules audit ids/counts only (§4.4 — pin test: no audit row contains message text) |
| Kill switches | global/guild/rule env | + 3 per-feature env gates (§6), all default-off; guild invoke grants as guild switch |
| Approval | single-manager enable + dry-run (L1/L2) | read-only invoke = L1 lifecycle; slowmode tier per D6; bot-tier invoke blocked on building hash-bound second-admin approval (not in 3C) |

**DB schema deltas (spec for the impl card; house DDL rules
apply — no bare keyword column names, feature-prefixed,
`_ensure` after the last flow `_ensure` call in
`_ensure_flow_tables`, module constants travel with methods,
PKs registered in `TABLE_PRIMARY_KEYS`):**

- New table `flow_command_allowlist`
  `(allow_id VARCHAR2(40) PK, guild_id VARCHAR2(20),
  flow_command_key VARCHAR2(64), flow_granted_by VARCHAR2(20),
  flow_granted_at TIMESTAMP)` — one row per (guild, key)
  grant; register `flow_command_allowlist: [allow_id]` in
  `TABLE_PRIMARY_KEYS` beside the existing flow entries
  (`core/database.py:146-156`). Accessors mirror
  `flow_reward_ledger` claim patterns (bound params only).
- `flow_executions` gains nullable `flow_command_key
  VARCHAR2(64)` via guarded ALTER in the same `_ensure` flow
  (existing column-add pattern); old rows read NULL = "not an
  invoke". No other schema change: content rules and chains
  reuse `event_type`, `depth`, `trace_id`, `reason_code`
  columns already present (`core/database.py:2524-2548`).
- Rule rows: `content_*` conditions and `invoke_command`
  actions live inside the existing `conditions_json` /
  `actions_json` validated-JSON columns — no new columns on
  `flow_rules` (validation is the schema, as today).

**Locale/UI deltas (impl card; targeted patches only, x5
locales tr/en/de/fr/es, manager key-merges at integration):**
new keys for content-condition tokens in help/panel, invoke
denial reasons (admin-facing only — denials stay silent in
chat), the cycle-print sentence, starter-set names. Panel
(`FlowsPage`) gains: content-condition fields, invoke key
picker (registry ∩ guild grants only — the UI cannot offer a
key the code registry lacks), chain-depth warning display.
No locale files are rewritten by load/dump (card rule).

## 8. Alternatives considered

| # | Alternative | Verdict | Decisive reason |
|---|---|---|---|
| A1 | Invoke via synthesized ctx / `process_commands` on a fake message | **Rejected** | §3.1: confirm/view/interaction surface breaks or is silently dropped; identity smuggled as plumbing; cooldowns corrupt. Catalog §2 decided this before Phase 1. |
| A2 | Reuse `evaluate_kumiho_permissions` via namespace fake-ctx for invoke | **Rejected** | Same fake-ctx class as A1, one layer down. Principal-facts refactor (§3.4) is the honest shape, equivalence-pinned. |
| A3 | Bot-tier invoke first (Carl `{cmdAdmin}`) | **Rejected (deferred)** | RES-1 §6.2 order: invoker-tier first. Bot-tier without §4.8 approval machinery = Dyno failure mode (T2). |
| A4 | Trigger-actor authority for invoke (Carl `{command}` read literally as *event user*) | **Rejected** | RES-1 §4.1: breaks flagship cases; identity trap (catalog §2). Invoker = rule owner (§3.2). |
| A5 | Content triggers match *all* messages incl. bot commands | **Rejected (v1)** | Shadow-command surface + unintended matches on `f.` traffic (§4.1, D2). Matching everything is a one-line later change if D2 goes the other way. |
| A6 | Store/sample matched content for debugging or `{content}` echo in v1 | **Rejected** | §4.4/§4.5: privacy + injection. Counters-only is sufficient for every Phase-3 operator need identified. |
| A7 | Chain on gateway events (subscribe to own role-grants/messages) | **Rejected** | §5.1: untaggable/racy; R13's structural guarantee is worth more than the convenience. Internal hops only. |
| A8 | Regex content conditions in v1 (with caps) | **Rejected (deferred)** | RES-1 §6.2: regex needs YAG-style instruction metering + ReDoS analysis; literal matching covers the vision cases. Separate future design. |
| A9 | Per-guild free-form command allowlist (admins list any command name) | **Rejected** | Guild list narrows a code registry (§3.4.2); a free-form list is A1 with extra steps — any command an admin can name becomes invocable, including guides A1 protects against. |
| A10 | Ship 3C before 3A/3B | **Rejected (order)** | §0 rationale: invoke adds the most new authority; content+chaining reuse shipped actions and prove the new emission/graph machinery first. Owner may reorder (D1) — the gates are independent by design. |
| A11 | No Phase 3 (stay at Phase 2) | **Rejected** | The owner vision ("when someone joins voice, run `/say`", content reactions) is unmet by direct actions alone for the command-shaped cases; §3.6's starter set covers the safe subset honestly. If D-list answers skew conservative, 3A+3B alone still deliver most value. |

## 9. Owner-decision list (implementation is gated on these)

Each item: the question, the recommendation in this design, and
what flips if decided otherwise. **No impl card starts until
the owner answers D1–D6 at minimum** (the slicing decisions);
D7–D12 may be answered per-slice.

- **D1 — Slice order/scope.** Approve 3A → 3B → 3C as separate
  gated slices (§0), or reorder/merge? *Recommendation: as
  ordered; each independently killable (§6).*
- **D2 — Content matching vs bot-command messages.** Skip
  messages parsing as bot invocations (§4.1) or match
  everything? *Recommendation: skip in v1.*
- **D3 — Case sensitivity.** Case-sensitive literal matching
  (§4.2) or casefolded? *Recommendation: case-sensitive v1;
  a `_ci` kind later if needed.*
- **D4 — `{content}` template variable.** Absent in v1 (§4.5)
  — confirm, or commission its (separate) design now?
  *Recommendation: absent in v1.*
- **D5 — Second-admin approval.** Phase 1/2 shipped L2 timeout
  with single-manager enable (Deviation 1, §2). For Phase 3:
  (a) leave as-is, invoker-tier read-only invoke = L1
  lifecycle; (b) also retrofit hash-bound approval for
  existing `timeout_member`; (c) require it only for future
  bot-tier invoke. *Recommendation: (c) now + decide (b)
  explicitly — do not drift.*
- **D6 — `slowmode` invoke tier.** L1 invoker-tier with live
  owner `manage_channels` (§3.5) or L2 (needs approval
  machinery first, delaying the only write starter)?
  *Recommendation: L1 as specified.*
- **D7 — `rank` in starter set.** File-output adapter in 3C
  wave 1, or wave 2 after text adapters prove the registry?
  *Recommendation: wave 2 (file send is new executor surface).*
- **D8 — Bot-tier invoke.** Deferred beyond 3C (§3.2) —
  confirm, and is a future bot-tier design wanted at all?
  *Recommendation: deferred; revisit only with §4.8 machinery.*
- **D9 — `role_added`/`role_removed` trigger events** (would
  give `grant_role` a chain edge, §5.2). In 3B scope or later?
  *Recommendation: later; 3B edges = `grant_xp→level_up`,
  `send_message→message_created` only.*
- **D10 — Chain budgets.** Per-trace firing budget = 5 (same
  constant, §5.4.3); depth cap stays 3; content conditions
  never match hops (§5.5). Confirm or tune numbers?
  *Recommendation: confirm as specified.*
- **D11 — Content-rule literal cap.** 128 chars, examined
  content 2 000 chars (§4.2). Confirm?
  *Recommendation: confirm.*
- **D12 — Warn-as-invoke.** Keep deferred (§3.6) or pull into
  a punitive-invoke design with bot-tier? *Recommendation:
  keep deferred; timeout direct action already covers the
  vision case.*

## 10. Threat analysis (per attack; R-numbers reused, new R21+)

RES-1 §5 scenarios R1–R20 remain launch gates; the rows below
map each Phase-3 surface onto them and add R21–R27. Every row
names the controlling mechanism in this design + the test gate
the impl card must pass (sandbox: FakeDB unit tests + emulator
only, never live Discord).

| # | Attack on Phase 3 | Disposition |
|---|---|---|
| R1 | Self-loop via chain: rule grants XP → level_up hop → itself matched again | Static self-loop reject at save (§5.3, `find_cycle` with real edges); runtime backstop: visited `(trace,rule)` denial (§5.4.2) even if graph model missed an edge. Test: save-reject + forced-test dry-run denial. |
| R2 | Two-rule cycle A→B→A through hops (XP→level→grant→…) | Static cycle reject with printed path (§5.3); visited-set runtime backstop; per-trace budget (§5.4.3). Test mirrors red-team R2 with hop events. |
| R3 | Voice/message flapping amplified by content rules (retype literal 60/min) | Per-(rule,actor) floor 5 s for content rules (§4.3) + rule/guild buckets + denial breaker. Test: 60/min literal flood → ≤12 fires/min/rule worst case, silent denials, breaker trips. |
| R4 | Low-privilege author invokes `slowmode` (no ManageChannels) | Gate 3 (§3.4): owner-as-invoker `kumiho_check("owner")` + live `manage_channels` → `invoke_owner_lost`, cannot enable (dry-run ceiling check), audit row. Test mirrors R4. |
| R5 | Author demoted after enabling an invoke rule | Fire-time re-evaluation (§3.4.3) denies + auto-suspends; snapshot bound prevents silent widening on re-promotion (re-enable required — R6 parity). Test mirrors R5/R6 for invoke. |
| R7 | Display-name / message-text injection into templates, now via content rules and invoke output | Matched content never becomes a value (§4.5 — no `{content}`, no text argv); invoke outputs pass the existing send discipline (mentions off, length cap); names escaped per FLOW-NIGHT-5. Tests: hostile literal + hostile name + hostile activity (userinfo) renders inert; source pin: no invoke path interpolates event text. |
| R8 | Double-render: message text = `{user.id}` matched by a content rule whose action sends a template | Single-pass rendering unchanged; matched text is never the template. Test: literal `{user}` content rule + templated send → literal never substituted into output (it only *matched*). |
| R9 | Spam cannon via invoke (rule churn resets manual cooldowns) | Command cooldown bucket keyed `(key, guild, owner)` not per-rule (§3.4.4) + flow buckets; churn cannot refund. Test: 5 rules same invoke key → shared bucket denies at the command's own rate. |
| R11 | Cross-guild invoke/content (tampered rule references guild B's channel/command grant) | Guild allowlist is per-guild rows; targets resolved in rule's guild at fire time (existing `cross_guild` denial, `core/flows.py:982`); invoke grants of guild A inert in guild B. Test mirrors R11 for grants + args. |
| R12 | DM content matching / DM invoke | No guild → no emission (§4.1), no fire, dispatcher guild check backstops. Test mirrors R12 with `message_created`. |
| R13 | Bot's own invoke output / send_message chains a flow via gateway | Origin suppression unchanged (§5.1); hops never carry content view (§5.5). Test: bot output containing a content literal → `suppressed_bot_origin`, zero chained fires. |
| R14 | Invoked command's target deleted mid-flight (channel gone before slowmode) | Dangling-target denial before ceiling (existing `target_denial` posture extended to invoke args); execution-time re-check (§3.4) re-resolves. Test mirrors R14. |
| R16 | Raid fan-out × content triggers × chains (500 joins/messages, rules chain) | Per-trace budget 5 (§5.4.3) + per-event cap + guild bucket + daily cap; hops share the trace budget so fan-out cannot multiply past it. Fuzz harness extended: invariant "firings per trace ≤ 5" across hops. |
| R17 | Rendered-length edge via invoke output (rank embed/file oversize) | Adapter output length-capped before send (`rendered_too_long` posture); file size cap for `rank` (D7). Test: oversize adapter result → denial, no partial send. |
| R18 | Edit-after-enable bait-and-switch on invoke args / content literal | Existing hash-bound lifecycle: any edit → `testing`, dry-run re-required (§5.4.6 covers chains; same for literal/args edits — `rule_version` hash changes). Test mirrors R18 for `flow_args` and content literals. |
| R19 | Punitive invoke aimed at a user (future `warn`) | **Not shipped in 3C** (§3.6). Gate when proposed: L2/bot-tier machinery (§3.2), hierarchy-vs-owner, panic, R19 re-pass. Recorded so the deferral is a decision, not an omission. |
| R20 | Audit tampering via invoke (adapter writes its own rows) | Adapters return results; only the cog writes `flow_executions` (append-only posture unchanged). No adapter receives the DB audit accessor. Test: adapter signature has no audit/DB write surface beyond its leaf need. |
| R21 (new) | **Invoke-as-owner escalation**: owner loses the command's role grant in `command_permissions` (panel disables `slowmode`) but keeps ManageChannels | Gate 3 re-reads the `command_permissions` row per fire (§3.4.3) → `invoke_owner_lost` + suspend. Test: flip row to disabled mid-enable → next fire denied. |
| R22 (new) | **Identity trap**: trigger actor aims an invoke whose manual form debits/acts-as `ctx.author` | Starter set contains no author-keyed adapter (§3.2/§3.6); registry review rule: any adapter whose leaf keys on the invoker-as-actor for money/punishment is refused. Test: registry-schema pin — every entry declares its actor binding (`owner`/`subject`-read-only). |
| R23 (new) | **Argv injection**: event text/actor name flows into invoke args | No free-text args (§3.3); refs are enums/ids resolved by cog. Test: hostile actor name + hostile message → args byte-identical to configured values (or denial). |
| R24 (new) | **Cooldown bypass via chained hops** (each hop re-spends/refunds?) | Limiter spent once per dispatch incl. hops, peek-only in dry-run (§5.4.4); stamps persisted before execution (existing FLOW-NIGHT-6 posture). Fuzz invariant extended to traces. |
| R25 (new) | **Common-literal content rule** (`contains "a"`) matches everything → de facto always-on rule | Save-time *warning* (not reject) when literal length < 3 or in a small common set? — design: warn at save "matches almost everything; rate limits will bind" + the §4.3 floors. (A hard minimum-length reject was considered and dropped: legit single-word triggers like `!sos` are short; the floors, not length, are the control.) Test: save warning present; flood bounded per R3. |
| R26 (new) | **Invoke side-effect chain**: future adapter grants XP → level hop → role grant (depth-2 chain nobody static-checked) | Undeclared edges impossible: registry row must declare §5.2 edges; `find_cycle` runs on union graph (§5.3). Test: fixture adapter with declared edge participates in cycle reject. |
| R27 (new) | **Bot output matches content literal** (send_message text contains the literal a content rule matches) | Gateway bot messages origin-suppressed (§5.1) **and** hops carry no content view (§5.5) — double lock. Test: rule A sends literal L; rule B `content_contains L` → B never fires from A's output, only from member messages. |

T residual-risk note (T3 parity): a malicious guild admin can
still fire bounded, audited, kill-switchable automations inside
their own guild within the caps — accepted in RES-1, unchanged
here. Phase 3 does not add any action an admin could not
already approximate manually with the bot (invoke starter set ⊂
manual command surface, gated strictly tighter).

## 11. Implementation card sketch (later, gated — for the manager)

Suggested split, each its own card with red-team/fuzz/test
gates above; order 3A → 3B → 3C per §0/D1:

1. **FLOW-P3A-IMPL** — `message_created` emission at
   `main.py:2009` (wrapped, guild-only), `content_exact`/
   `content_contains` in `core/flows.py` validation +
   `condition_matches`, §4.3 floor, §4.4 no-storage pins,
   `FLOW_CONTENT_TRIGGERS_ENABLED`, locale keys x5, panel
   fields, R3/R7/R8/R12/R13/R25 tests, fuzz invariant for
   content floods.
2. **FLOW-P3B-IMPL** — `ACTION_EMITTED_EVENTS` real edges
   (§5.2), worklist dispatch in `handle_event` (§5.4),
   per-trace budget, origin-aware in-flight replacement,
   `FLOW_CHAINING_ENABLED`, cycle-print UX, R1/R2/R16/R24/R26/
   R27 tests, fuzz harness trace invariants, emulator chain
   scenarios.
3. **FLOW-P3C-0** — `core/checks.py` principal-facts refactor
   (§3.4) with equivalence pins (standalone card; touches the
   permission core — double-pass impact analysis).
4. **FLOW-P3C-IMPL** — registry + adapters (`rep_count`,
   `avatar`, `userinfo`, then `slowmode`; `rank` per D7),
   `flow_command_allowlist` table + accessors,
   `flow_command_key` audit column, `FLOW_INVOKE_ENABLED`,
   guild-grant management surface, R4/R5/R9/R11/R14/R21/R22/
   R23 tests, source pins (no `process_commands`/`get_context`
   in invoke path), template-safety re-pass.

Bot-tier invoke + §4.8 approval machinery: separate future
design (D8), not sketched as an impl card here.

## 12. Sources

- RES-1 `FLOW-SECURITY-RESEARCH.md` §§1–6 (Carl `{command}` vs
  `{cmdAdmin}`, YAG `exec`/`execAdmin` + StackDepth/metering,
  MEE6 bot-self suppression, Dyno ceiling failure mode, Sapphire
  closed actions; T1–T12, R1–R20, §6.2 deferral gates).
- RES-2 `FLOW-EVENTS-CATALOG.md` §§1–6 (proto-flows P1–P12,
  event/action/condition catalogs, NEEDS-EMISSION E1–E8 —
  Phase 3 needs no new E-item except the `message_created`
  emission in §4.1, whose detection site already exists).
- `FLOW-TEMPLATE-AUDIT.md` (FLOW-NIGHT-5): escaping/rendering
  pins Phase 3 inherits (§2, §4.5).
- Code (merged `main`, this worktree): `core/flows.py:55-83,
  115-129, 202-215, 298-410, 540-557, 603-709, 749-791, 946-1159,
  1441-1470`; `Commands/flows.py:350-361, 364-445, 449-548,
  597-649, 726-796, 962, 1109-1116, 1214-1247, 1249-1257,
  1578-1589, 1658-1731`; `core/database.py:146-156, 2492-2588`;
  `core/checks.py:106-231`; `core/custom_commands.py:46-48,
  134-200`; `main.py:65, 2009-2128`; `Events/messages.py:24-41`;
  candidate commands: `Commands/reputation.py:357`,
  `Commands/utils.py:150/:298`, `Commands/leveling.py:1009`,
  `Commands/administration/moderation.py:990/:1116`,
  `Commands/fun.py:411/:1363`, `Commands/owner.py:199`.
- Sandbox rule for all future impl cards: local emulator
  (`docs/night-shift/ux-sim/emu`, 127.0.0.1:8799) + FakeDB unit
  tests only — never live Discord or production.
