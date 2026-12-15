# Flow engine — independent security code review (FLOW-SEC-REVIEW)

**Reviewer:** independent audit agent (did not author the flow code).
**Date:** 2026-12-15. **Mode:** read-only. No product code was changed.
**Scope:** `core/flows.py` (dispatcher, ceiling, limiter, breakers, template
rendering), `Commands/flows.py` (executor, recheck, persistence, commands),
`core/database.py` flow accessors, `web/api/main.py` flow endpoints,
`tests/test_flow_redteam.py` + related flow suites.
**Benchmark:** `FLOW-SECURITY-RESEARCH.md` §4 guardrails (4.1–4.8) and §5
red-team scenarios R1–R20.
**Evidence:** every load-bearing finding below was re-verified first-hand
with read-only Python probes against `core.flows` (marked ★) or direct
source reads; sub-audit claims are cited by file:line. Sandbox rule honored:
no live Discord or production contact; unit-level probes only.
**Baseline:** full `pytest -q` 2894 passed, 8 skipped (unchanged tree);
red-team suite 26 passed; `compileall` clean on all audited files.

> Scope note: the shipped engine is wider than the research spec's Phase-1
> slice (§6.1). `timeout_member`/`untimeout_member` (spec tier L2, deferred
> behind second-admin approval), `add_reaction`, `set_nickname`,
> `grant_xp` and `grant_coins` all ship today and were audited. Where
> shipped behavior deviates from the spec, this review says so explicitly
> and leaves the accept-vs-fix decision to the owner (fix cards phrased
> accordingly).

---

## 1. Executive verdict

**The core security architecture is sound and mostly implemented as
specified.** The intersection ceiling (owner ∩ bot, re-checked at fire
time), deny-by-default typed dispatch, single-pass template rendering with
mention-safe sends, token buckets + circuit breakers, audit-by-hash, and
the three kill switches are all present, and the strongest paths
(grant/revoke/timeout ceilings, template sanitisation, panic lock, cross-
guild scoping in the DB layer, web auth on every endpoint) verified
correct.

**But two defects are live today, not theoretical:**

1. **Guard-state persistence is dead code (HIGH).** The DB upsert helpers
   `_flow_actor_state_key` / `_flow_breaker_state_key` are called at
   `core/database.py:3595,3652` but defined nowhere in the repo. Every
   `upsert_flow_actor_stamp` / `upsert_flow_breaker_state` raises
   `NameError`, the cog swallows and logs it, and actor cooldown stamps
   and breaker snapshots **never persist**. Any restart (or crash loop)
   silently resets per-actor cooldowns and breaker state to zero — the
   §4.3 durability layer does not exist in practice.
2. **The web enable path bypasses the §4.1 enable-time ceiling (HIGH).**
   `POST /api/flows/{guild}/{rule}/enable` (`web/api/main.py:3017-3070`)
   checks kill-switch, cycle and dry-run count, then snapshots roles from
   the synced `user_current_roles` table — it never runs the live
   `ceiling_denial` pre-check the bot enable path runs
   (`Commands/flows.py:1120-1137`). Worse, `_flow_owner_snapshot` returns
   `[]` on any DB error (`main.py:2690-2691`), and an empty snapshot makes
   the core snapshot-subset check vacuous (`core/flows.py:618`). A
   panel-write user who is **not** a `manage_guild` manager can enable
   another author's (or their own) L1/L2 rule; for `send_message` /
   `grant_xp` / `grant_coins` the fire-time ceiling needs only bot
   permissions + membership, so those rules go fully live. The endpoint
   docstring claims "the same gates as the bot enable command" — that
   claim is false today.

Beyond those two, the residual risk concentrates in **binding and
durability gaps**, not in the headline guardrails: the execution recheck
never binds a queued decision to the rule's current state/version/actions
(a rule disabled or edited mid-flight can still execute its stale queued
action); the §4.2 Layer-2 static cycle check is vacuous because
`ACTION_EMITTED_EVENTS` maps every action to `()` (a `grant_xp → level_up`
self-loop passes `find_cycle`); the limiter is spent before
ceiling/target/render denials, so denied fires burn guild tokens and stamp
actors; `actor_id=None` silently disables the per-actor interval including
the 1-hour timeout floor; and there is no 429 backoff (R15 unimplemented).

**No critical issue was found:** no unauthenticated or cross-guild
execution path, no eval/SQL/command-injection surface, no path that lets a
rule exceed the bot's own Discord authority, and live sends are
mention-locked. The red-team suite's 26 green tests overstate §5
conformance in specific, enumerated places (§4 below) — R1/R2 are
tautological, R15/R20 effectively untested, R4/R10 compromised by the web
enable path, and R19's second-admin gate absent.

**Recommendation:** fix HIGH-1 and HIGH-2 before widening the rollout;
treat the L2-timeout-without-second-admin-approval deviation as an
explicit owner decision (accept, or gate). Everything else is a bounded,
card-sized hardening list (§5).

---

## 2. Guardrail verdicts (§4.1–4.8)

### §4.1 Permission ceiling — intersection, re-checked at trigger time
**Verdict: present-but-bypassable.**

Correct for `grant_role`/`revoke_role`/`timeout_member`/`set_nickname`
(live owner perms + hierarchy + elevated-role ban + snapshot subset,
`core/flows.py:629-689`). Gaps: no live owner-permission recheck for
`send_message`, `add_reaction`, `grant_xp`, `grant_coins` (MED-5 ★);
snapshot check vacuous when snapshot is empty (MED-5, feeds HIGH-2);
elevated-role check fails open when role flags are missing/misformatted
(LOW-4 ★); guild-owner target denied for all kinds and panic-lock
fail-closed are correct. Bot-owner gains no extra grant authority (§4.1.5
correct); there is no bot-owner command path to disable a foreign guild's
rule (env kill switches only).

### §4.2 Loop prevention — three layers
**Verdict: present-but-bypassable (Layer 2 missing in effect).**

Layer 1 (bot-origin suppression) present when flags are set
(`core/flows.py:965`), but `build_event` derives `origin` from
`member.bot` and ignores `bot_initiated` (`Commands/flows.py:1712-1713`),
and the cog's `_FLOW_IN_FLIGHT` ContextVar suppresses only same-task
nested chains, not gateway follow-up events on other tasks
(`Commands/flows.py:464-473`). Layer 2 (static cycle check) is
**vacuous**: `ACTION_EMITTED_EVENTS` is all-`()` (`core/flows.py:202-215`;
★ probe: `find_cycle` returns `None` for a `grant_xp` level_up self-loop).
Layer 3 (depth cap 3 + trace visited-set) present but fail-open on absent
`trace_id`/negative depth. Today's four triggers are user-originated only,
so loops are bounded by buckets/cooldowns — but the save-time rejection
the spec requires does not exist.

### §4.3 Rate limits, counters, circuit breakers
**Verdict: present-but-bypassable; durability broken (HIGH-1).**

Bucket math, per-rule/per-guild caps, 5-rules-per-event, timeout 1h floor
and the three breakers are implemented and unit-pinned. Defects:
limiter spent before ceiling/target/render denials burn guild tokens and
stamp actors (MED-3); `actor_id=None` disables the per-actor interval
entirely (MED-4 ★); per-effect cap `send_message ≤1/fire` not enforced
(MED-1 ★); no bounded execution queue / `queue_full` drop (unbounded
per-guild lock waiters); daily-cap suspend-all absent in core; breaker
persistence dead (HIGH-1 ★); `_seed_guard_state` marks keys seeded before
the DB read, so one transient failure loses state for the process
lifetime (MED-13 equivalent in §3); wall-clock (`time.time`) lets a
forward clock jump refill buckets and expire the timeout floor.

### §4.4 Action tiers — allowlist by tier, forbidden by absence
**Verdict: present-and-correct, with one deliberate spec deviation.**

Closed `ACTIONS`/`ACTION_TIERS`, deny-by-default dispatch, no
eval/shell/SQL/FS/command-string surface anywhere (source-grep pinned by
`test_flows_template_safety.py:402`). Deviation: `timeout_member` is
tiered L2 (`core/flows.py:70`) yet enableable by a single admin with only
the generic dry-run gate — §4.4/§4.8 require second-admin approval before
any L2 action ships, and R19 gates timeout on it. Fire-time hierarchy +
panic + 1h floor gates are strong; the approval layer is absent (owner
decision, FIX-3).

### §4.5 Dry-run / enablement lifecycle
**Verdict: present-but-bypassable.**

State machine, draft-cannot-enable, L1/L2 dry-run-required (no bypass
branch), edit-of-enabled → `testing`, dry-run-never-mutates all hold on
the bot path. Gaps: web dry-run uses a fictional omnipotent preview ctx
(`web/api/main.py:2761-2777`, `owner_top=10⁹`) whose audit rows then
satisfy the enable gate (MED, §3 W-3); `rule_version` ignores
cooldown/owner/guild/name, so security-relevant edits keep an enabled
rule enabled (MED-8 ★); dry-run decisions carry `suspend_rule=True` on
ceiling loss (LOW-6); first-fire L1 notice (§4.5) does not exist;
re-enable after snapshot change does not require a fresh dry-run.

### §4.6 Template and parameter safety
**Verdict: present-and-correct, with one residual hole (MED-2).**

Closed variable allowlist enforced at save; single-pass `re.sub` rendering
(replacements never rescanned — R8 proven); escape order
strip→mass-mention→markdown; ASCII snowflakes on the render path;
post-render 2000-char recheck; executor sends carry
`AllowedMentions(everyone=False, users=False, roles=False)`. Residual:
markdown link syntax `[text](url)` and `#` headings in user-derived
values are not escaped (MED-2 ★), and admin-authored literal
`<@…>`/`<@&…>` in template text survives rendering, relying entirely on
the executor `AllowedMentions` backstop (the core docstring claim at
`core/flows.py:518-522` overstates this). Command-layer dry-run previews
echo rendered text via bare `ctx.send` without `allowed_mentions`
(`Commands/flows.py:1074-1079`).

### §4.7 Audit schema
**Verdict: present-but-incomplete.**

`flow_executions` is append-only by construction (zero UPDATE/DELETE in
code), stores hash+length only (no rendered content), carries
`rule_version`, typed targets and stable reason codes. Missing vs spec:
no `admin_events` mirror for L1+ role actions (zero writes from the flow
cog — the table is only read by the web layer); no `latency_ms`; no
sampled `suppressed_bot_origin` rows (suppression is unaudited);
channel/role name snapshots absent (only member `target_name`, retained
indefinitely — itself beyond the metadata-only schema); audit is written
*after* execution and every failure is swallowed, so actions execute
unaudited on audit-path failure; web L0-bypass rows are written with
`outcome="executed"`, polluting execution/daily counts; web dry-run
audit attribution is caller-forgeable (synthetic actor fields).

### §4.8 Approval, kill switches, operational bounds
**Verdict: present-and-correct for switches; approval layer missing (by
Phase-1 decision, but L2 shipped anyway).**

Global default-off env switch, guild suspension, per-rule state — all
checked before limiter spend in the dispatcher and re-checked at
execution. Guild layer is env-only (`FLOW_SUSPENDED_GUILDS`, bot-owner
controlled) rather than the spec's guild-owner/panel toggle; env-read
exception fails open to `""` (practically unreachable). Second-admin
approval: correctly absent for L0/L1 per the Phase-1 decision — but
`timeout_member`/`untimeout_member` shipped as L2 without it, which the
spec explicitly forbids (§4.8: "mandatory design requirement before any
L2 action ships"). Caps (50 rules, 3 actions, 2000 chars, no user regex)
hold. Denial-silent-to-chat holds for live paths; command-layer previews
are the exception (MED-2 companion, §3 C-6).

---

## 3. Findings

Severity: **HIGH** = live defect defeating a §4 guardrail today.
**MED** = guardrail bypassable or spec-required layer missing, bounded by
other layers. **LOW** = conditional/latent or defense-in-depth.
★ = re-verified first-hand by the reviewer with a probe or direct read.

### HIGH

| ID | Location | Attack sketch | Evidence |
|---|---|---|---|
| H-1 ★ | `core/database.py:3595,3652` (calls); helpers defined nowhere | Any restart resets actor cooldowns + breaker state: stamps/snapshots never persist because every upsert raises `NameError`, swallowed+logged by the cog (`Commands/flows.py:1267-1288`). A flapping voice actor or denial-storming rule gets a fresh budget after every deploy/crash. §4.3 durability absent. | `grep -rn _flow_actor_state_key` → only call sites. Probe: `hasattr(core.database, "_flow_actor_state_key") == False`. Comment at `database.py:2567-2569` describes intended keys (`a:{guild}:{rule}:{actor}` / `b:{guild}:{rule}`) that were never implemented. |
| H-2 ★ | `web/api/main.py:3017-3070` (enable), `:2690-2691` (snapshot), `core/flows.py:618` (vacuous subset) | Panel-write-but-not-`manage_guild` user enables L1/L2 rules (own or another author's). Web enable runs no live `ceiling_denial` pre-check (bot path does, `Commands/flows.py:1120-1137`); snapshot comes from sync table and is `[]` on any DB error → subset check vacuous. Authority then rests only on fire-time ceiling, which for `send_message`/`grant_xp`/`grant_coins` needs only bot perms + owner membership (`core/flows.py:700-709`) → those go fully live. R4/R10 bypass via API. | Direct read: enable handler = kill-switch + `find_cycle` + `can_enable(dry_runs)` + snapshot; no `ceiling_denial` call. `_flow_owner_snapshot` returns `[]` on exception/no-conn. Docstring claim "same gates as the bot" is false. |

### MED

| ID | Location | Attack sketch | Evidence |
|---|---|---|---|
| M-1 ★ | `core/flows.py:202-215,749-791` | `grant_xp → level_up` self-loop (and any future message/role trigger cycle) is never rejected at save: prod emitted-events map is all-`()`, so `find_cycle` can only fire on injected maps in tests. Runtime suppression becomes the *only* loop layer, contrary to §4.2 defense-in-depth. | Probe: `find_cycle([{event_type: level_up, actions:[grant_xp]}])` → `None`; `ACTION_EMITTED_EVENTS` all empty. Cycle tests inject fake maps (`tests/test_flows_impl1.py:420`). |
| M-2 ★ | `Commands/flows.py:1214-1247` (`_execution_recheck`), `:604,:617` | Rule enabled → queued → admin disables/edits it mid-flight → queued action still executes: recheck validates the *loaded rule's* ceiling against the *decision's* action but never checks loaded `state ∈ {enabled}`, `version` equality, or that the action exists in the loaded rule. Companion lost-update: `_suspend_rule` whole-record writes (`:680-685`) can overwrite a concurrent disable. Commands take no `_guild_lock` (`:908,1152`). | Direct read of recheck: kill-switch/panic/target/ceiling only. |
| M-3 | `core/flows.py:1025-1031` vs `:1085,1111,1141,1165` | Denied fires burn shared budget: limiter take + actor stamp happen *before* ceiling/target/render/reward-cap denials. An actor repeatedly triggering a ceiling-lost or dangling-target rule drains the guild bucket (120/min), starving legitimate rules; a legitimate actor is cooldown-stamped (incl. the 1h timeout floor via `extra_cooldown`) by a fire that never executed. Sequential takes also lose the rule token when the guild bucket denies (`:877-880`, no rollback). | Probe-verified ordering in source; actor stamp recorded on `denied_ceiling` decision. Kill/depth/daily pre-checks (`:1021-1024`) correctly spend nothing — the pattern exists, it just doesn't cover ceiling/target/render. |
| M-4 ★ | `core/flows.py:859,881-882` | System/no-actor events bypass the per-actor interval entirely: `actor_id=None` skips both the check and the stamp, including the 3600s timeout floor. Any emitter producing `trigger_actor_id NULL` (contemplated by §4.7 itself) lets a timeout rule refire at bucket speed (burst 20). | Probe: two `check(..., actor_id=None, extra_actor_cooldown=3600)` at same clock → `(True,'ok')` twice; with a real actor the second is `rate_rule_actor`. |
| M-5 ★ | `core/flows.py:95,262,1038-1045` | Spam fan-out ×3: §4.3 per-effect cap (`send_message ≤1/rule-fire`) unenforced — only the total-actions cap (3) exists. A rule with three `send_message` actions validates and fires three messages per trigger (bounded by 10/min rule bucket). | Probe: `validate_rule` with 3×`send_message` → `(True,'ok')`. |
| M-6 ★ | `core/flows.py:146,460-461` | Display-name link injection: `_MD_SPECIALS` omits `[ ] ( ) #`, so a member named `[phish](https://evil.example)` or `# heading` renders verbatim into flow sends — clickable phishing link from an unprivileged member's name (§4.6.3/R7 residual). Mass-mention + control handling is correct. | Probe: `render_template("{user.name}", {"user_name":"[phish](https://evil.example) # head"})` → verbatim. |
| M-7 ★ | `core/flows.py:618,691-709` | Stale-authority (R5) partial: `send_message`/`add_reaction`/`grant_xp`/`grant_coins` have no live owner-permission recheck, and an empty snapshot makes the subset check vacuous for every kind. Owner demoted by permission-edit on a retained role (same role ids) keeps firing these kinds. | Probe: `ceiling_denial(grant_xp, owner_permissions=set(), snapshot=[])` → `None`. Grant/timeout/nickname branches do recheck live perms (`:637-639,657-659,683-685`). |
| M-8 ★ | `core/flows.py:917-927,1465-1470` | Edit-after-enable variant (R18): `rule_version` covers only `{event_type, conditions, actions}`. Editing `cooldown_seconds` 5→1 (dispatcher trusts it unclamped, `:1028`; negative collapses interval to 0), `created_by`, `guild_id` or `name` on an enabled rule leaves the version identical → rule stays `enabled`, never re-dry-runs, keeps old snapshot semantics. §4.5 hash-bound approval violated for these fields. | Probe: version equal after cooldown/owner/guild/name edits. |
| M-9 | `Commands/flows.py:676-692` | Silent non-suspension: `_suspend_rule` persist failure is log-only and there is no in-memory suspended set — next event reloads the still-`enabled` row and refires (compounded by M-2). Ceiling suspensions (`why="ceiling"`, `:648,654`) never notify: only `BREAKER_SUSPEND_REASONS` post notices, contradicting §4.1.2's log+owner notice on ceiling loss. | Direct read. |
| M-10 | `Commands/flows.py:793-796,619-625` | R15 unimplemented: every Discord error (403/404/429 alike) is caught, counted, and retried on the very next event — no `Retry-After` handling, no backoff. During a 429 storm the executor keeps hammering until the ≥10-error breaker trips. §4.3: "429s additionally back off exponentially and are never retried in a tight loop." | No `HTTPException`/`Retry-After` handling in file (grep). |
| M-11 | `Commands/flows.py:47-53,464-473,1712-1713` | Loop-suppression scope: `_FLOW_IN_FLIGHT` ContextVar covers same-task chains only; flow-caused gateway events arrive on discord.py's gateway task (context copied at startup) and are not suppressed. `build_event` computes `origin` from `member.bot`, ignoring `bot_initiated` — a bot granting a role to a *user* produces a follow-up event tagged `user`. Latent today (triggers are user-only) but any future role/message trigger inherits the hole; drops are also unaudited (`return []`, no row). | Direct read + contextvar semantics. |
| M-12 | `core/flows.py:56-82,1449-1462`; `web/api/main.py:2819` | Spec deviation (§4.4/§4.8/R19): L2 `timeout_member`/`untimeout_member` ship enableable by a single admin (bot and web/catalog) with only the generic dry-run gate. Second-admin approval (enabler≠author, hash-bound) absent. Fire-time gates are strong (hierarchy, panic, 1h floor, bot-owner protection), so this is a governance deviation — **owner decision required**: accept explicitly or gate (FIX-3). | `ACTION_TIERS` places timeout at L2; `can_enable` has no approval branch. |
| M-13 | `Commands/flows.py:1295-1337` | `_seed_guard_state` marks keys seeded/loaded *before* the DB read (`:1311-1312,1327-1328`): one transient failure → keys never retried this process → cooldowns/breakers silently zero (fail-open), compounding H-1. `_persist_*` failures likewise log-only. | Direct read. Daily DB cap still binds (documented `:1300-1303`). |
| W-3 | `web/api/main.py:2751-2777,2982-2988,3041-3048` | Fictional dry-run satisfies the real gate: `_flow_preview_ctx` asserts owner-is-guild-owner, top position 10⁹, full permissions (`ceiling_verified: False` flagged at `:3009`), yet its `dry_run` audit rows count toward the L1/L2 enable requirement. "Dry-run required" degrades to a shape/template check on the web path. Fire-time re-check prevents execution impact for role/timeout; integrity impact for the rest. | Direct read. |

### LOW (selected; all bounded, most conditional on caller/context defects)

| ID | Location | Sketch / note |
|---|---|---|
| L-1 | `core/flows.py:1108-1109` | Panic-lock `setdefault` fragility: a pre-set `ctx["panic_locked"]=False` beats the dispatcher's authoritative `True` → punitive action executes during panic lock. **Not exploitable today** — `Commands/flows.py:521-524` overwrites unconditionally. Fix is one word (`setdefault`→assignment). ★ probe-confirmed at core level. |
| L-2 ★ | `core/flows.py:735-737` | `target_denial` member-in-guild check covers only grant/revoke/timeout; `set_nickname`/`grant_xp`/`grant_coins`/`untimeout_member` pass for departed members (probe-verified). Executor fails soft, but R14's core-level `denied_target` + breaker counting is skipped. `MEMBER_TARGET_ACTIONS` (`:190-193`) is defined but never used. |
| L-3 ★ | `core/flows.py:630-631` | Elevated-role ban fails open on missing role flags: `target_role_permissions=set()` → grant passes (probe-verified). The six-flag set itself matches §4.1.1 verbatim but omits `moderate_members`, `manage_channels`, `manage_messages`, `manage_webhooks` — a flow-grantable `ModerateMembers` role is a residual escalation path (spec-conformant, flagged for owner). |
| L-4 | `core/flows.py:586-587,666-678` | Hierarchy gate skipped when target facts absent (enable-time precheck design leaks into fire-time contexts built without those keys). Contradicts the module's own "missing fact denies" contract (`:606`). |
| L-5 | `core/flows.py:965,982,993,1006,1074` | Dispatcher fail-opens on missing emitter facts: no `trace_id` → reentry check off; negative depth passes; unbound rule (`guild_id` empty) fires in any guild; daily count is a caller snapshot never incremented in dispatch (≤15 overshoot per 5-rule batch). DB rows always carry guild, so conditional. |
| L-6 | `core/flows.py:1113` | Dry-run decisions carry `suspend_rule=True` on ceiling loss — §4.5 says dry-run mutates nothing; safe only if every caller ignores the flag on dry-runs. |
| L-7 | `core/flows.py:228-237` | Save-time snowflake/int coercion laxness: non-ASCII digits pass `_is_snowflake` (`"١٢٣٤٥"` stored; render path's `_ascii_snowflake` rejects — inconsistent), `minutes=True`→1, float truncation (`1000.9`→1000) silently within caps. Fire-time resolution is the backstop. |
| L-8 | `core/flows.py:1441-1462` | `can_enable` trusts an in-rule `_l0_bypass` boolean (core accepts it unauthenticated; both callers set it only from an explicit request, and the web path audits it — core contract is still fragile). Unknown action kinds tier-fallthrough to `"L0"` in `rule_tier` (dispatcher still denies them at fire time). |
| L-9 | `core/flows.py:1210-1286,834,1215` | Breaker/limiter robustness: no locks (safe single-threaded asyncio; loses updates under threads); wall-clock `time.time` (forward jump refills buckets/expires timeout floor — `monotonic` would remove the class); `BreakerTracker.restore` blindly overwrites live state, accepts future stamps/negative streaks (stale-snapshot replay = breaker bypass; needs clamp + merge semantics). |
| L-10 | `core/flows.py:1061-1175` (fire-time revalidation) | Tampered-row gaps: timeout minutes, reward amounts and reaction emoji revalidate at fire time (good), but action count, snowflake shapes and condition fields do not — hand-built 5-action rule executes 5×; `channel_is` with empty `channel_id` matches `channel_id=None`; `actor_lacks_role` with `role_id=None` matches. Requires store-write access beyond panel paths. |
| C-1 | `Commands/flows.py:738,811` | Deleted configured channel falls back to the *event* channel for sends/reactions — a staff-templated message lands in the trigger channel. |
| C-2 | `Commands/flows.py:694-724` | Audit written after execution, failures swallowed (`recorder is None` → silently no row): actions execute unattributed on audit-path failure (§4.7 accountability fail-open). `target_name` stores display names indefinitely beyond the metadata schema; no `latency_ms`; `rule_version` taken from freshly loaded rule (mid-flight edits misattribute). |
| C-3 | `Commands/flows.py:479-488,840` | `handle_event(rules=...)` trusts caller-supplied rule dicts at dispatch (recheck mitigates ceiling, but see M-2 binding gap). Trace-less events get a random UUID per execute, defeating reward-claim idempotency on re-emission. |
| C-4 | `Commands/flows.py:73-116,139,217-227` | Parser looseness: role/channel/user mention regex doesn't distinguish kinds; name resolution checks roles before channels for all contexts (a role named like a channel stores as `channel_id`); `\|` inside template text silently splits segments; unknown `action=` options silently ignored; `send_message` without `channel=` accepted (event-channel fallback, vs §4.4 "fixed channel"). Cross-guild ids accepted at save die at fire-time resolution (R11 holds). |
| C-5 | `Commands/flows.py:1191-1193` | `_find_rule` id-prefix fallback acts on the first prefix match — `f.akıs sil a` can delete an unintended rule (integrity/accident, not privilege; all managers can delete by name anyway). Cross-guild scoping is correct. |
| C-6 | `Commands/flows.py:1027,1033,1074-1079` | Command-layer mention leaks: dry-run preview echoes rendered template text (may contain literal `@everyone`/`<@…>`) via bare `ctx.send`; not-found/deleted replies interpolate raw rule names. Live sends are protected (L-6/M-6 companions). |
| C-7 | `Commands/flows.py:957-965,968-977,1105-1109` | Fail-open gates: cycle-check DB failure → `siblings=[]` (only self-loop checked at create; enable passes vacuously); duplicate-name check failure → duplicates allowed (check-then-create also races, no guild lock in commands). L1 dry-run default-0 still blocks enable on that path. |
| C-8 | `Commands/flows.py:350-360,367-429` | `_require_manager` sound (guild-only + `manage_guild`, fail-closed on `perms is None`); `_ceiling_ctx` brittle: unguarded `owner.top_role.position` (`:411`) aborts whole dispatch on `top_role is None` (no per-rule isolation); `guild_unavailable` exception → fail-open `False` (`:380-381`); enable-time send/reaction ceiling unions bot *guild* perms instead of channel perms (`:1127-1129`) — misleading enable, fire-time still denies. |
| C-9 | `Commands/flows.py:771-796,1235-1247` | Unknown action kind at execute → `return False` audited as `discord_error` (feeds error breaker, no alert) instead of an unknown-kind denial per §4.4. Reaction recheck builds `_ceiling_ctx` not `_send_ctx`, dropping channel-permission facts dispatch used. Per-guild lock is an unbounded waiter queue (no §4.3 bounded queue/`queue_full`); no Discord-call timeouts — one hung call stalls that guild's flows. |
| D-1 | `core/database.py:3515-3541,2555-2564` | `claim_flow_reward` check-then-insert spans two pool acquisitions; no unique constraint on `(guild,rule,trace,kind,target)` — concurrent duplicate double-pays caps-exempt. Mitigated in-process by the per-guild lock (`Commands/flows.py:468`); needs multi-process deployment to bite. Docstring concedes "in one bot process". |
| D-2 | `core/database.py:2500-2501,2687-2693,2585-2594,2727-2736` | Append-only is convention, not enforcement (no trigger/permission; zero UPDATE/DELETE today — R20 holds by construction). Rule delete is hard, not soft (§4.5); guard rows leak. `_ensure_flow_tables` is CREATE-only (no ALTER for missing later columns), no index on `(guild_id, created_at)`. Daily counter counts dry-runs/denials (fail-closed direction, trips early). |
| D-3 | `web/api/main.py:3064,2701-2734` | L0-bypass audit row written as `outcome="executed"` (pollutes execution + daily-cap counts). Synthetic dry-run events accept caller-supplied `actor_id`/`values` → dry-run audit attribution forgeable (no execution impact). |
| W-4 | `web/api/main.py:2643-2647` | `_flow_cooldown` permits 0 (spec §4.3 floor is 1s for the actor interval); in-memory buckets still cap. Note 0 interacts with M-8 (cooldown edits don't re-version). |

### Verified present-and-correct (no action)

- DB layer: every flow accessor parameterized (`?` binds; the three
  f-string sites use placeholder-only/constants — `database.py:2604,2700,
  3545-3559,3679`) and guild-scoped without exception; executions limit
  clamped 1..200 at the DB layer; PK registry entries present for all
  four flow tables; audit stores hash+length, never rendered content.
- Web layer: `verify_guild_access` on all reads, `verify_write_access`
  on all mutations, path `guild_id` bound to token `allowed_guilds`,
  write level re-derived live per request; `validate_rule` reused on
  create/update; tier/version computed server-side; state/created_by
  not client-settable; edit-of-enabled → `testing`; cycle re-check on
  create/update/enable (vacuous map notwithstanding, M-1); dry-run
  executes no Discord calls; no stack/SQL detail in errors.
- Executor: allowlist dispatch, fail-closed fallthrough;
  `AllowedMentions` all-off on live sends and safeguard notices; reward
  claim-before-pay; bounds rechecked in executor (timeout minutes,
  XP/coins amounts, held-role no-ops); fresh panic/target/ceiling at
  recheck; `rule is None` → deny.
- Dispatcher: kill/depth/daily pre-checks spend no limiter tokens;
  dry-run peeks without consuming; timeout minutes + reward amounts
  revalidated at fire time; reward caps fail closed on missing ledger
  totals; role-mention allowlist overwrites payload role fields.
- Cog: DM/no-guild guard before any work (`Commands/flows.py:462-463`);
  daily-cap DB failure fails closed; reward-context failure leaves caps
  unknown → core denies; stamps persisted before execution (crash can't
  refund cooldowns — once H-1 is fixed, this actually persists);
  per-guild lock serializes dispatch+execute within the process.
- Templates: save-time allowlist hard-reject, single-pass rendering
  (R8), bidi/control stripping, name truncation, post-render length
  recheck for both `send_message` (2000) and nickname (32).

---

## 4. Red-team scenario verdicts (R1–R20) and coverage gaps

Coverage assessed in `tests/test_flow_redteam.py` (26 tests) plus the
eight related flow suites. Strength: **E2E** = cog + fake Discord asserts
calls; **Unit** = pure `core.flows`; **Weak** = tautological/hypothetical.

| # | Verdict | Coverage | Gap |
|---|---|---|---|
| R1 self-loop | **Partial** | Weak: cycle proven only with injected fake emitted-map (`test_flows_impl1.py:420`); redteam tests event-kind rejection + origin suppression instead | Prod map empty (M-1); the literal R1 rule is indistinguishable from any grant rule in today's trigger set |
| R2 two-rule cycle | **Partial** | Weak: A→B→A via fake map (`redteam:268`); trace-reentry by hand-threaded `visited` | No real chained emission test; save-time rejection never fires in prod config |
| R3 voice flapping | **Pass** | E2E strong (`redteam:471`: 55 flaps → 1 send, breaker suspends) | "≤12/min" timing bound not asserted (frozen-clock flaps only) |
| R4 low-priv author | **Partial (web bypass)** | Unit-only at core (`redteam:312`); bot enable pre-check untested | **Web enable has no ceiling check (H-2)** — no test drives low-priv API enable |
| R5 stale authority | **Partial** | Unit (`redteam:324`) + partial E2E (`edge_cases:430,446`) | No cog test of demotion-after-enable asserting suspend+notice+audit; M-7 kinds exempt |
| R6 owner promotion | **Partial** | Weak (`redteam:339` elevated-only; `impl1:248` subset unit) | Live `owner_top_position` check (`core/flows.py:643`) means promotion silently widens non-elevated grants without re-enable — untested, likely non-compliant |
| R7 name injection | **Pass\*** | E2E strong (`redteam:370,383,667`; template_safety suite) | \*Except markdown links (M-6) — no test uses `[text](url)` names |
| R8 double-render | **Pass** | Unit strong (`redteam:391`, `template_safety:283`) | No cog-level literal-once send assert (render is pure; acceptable) |
| R9 spam cannon | **Pass-with-waste** | Medium (`redteam:457,471`; daily cap `impl1:372`) | Sustained-rate-over-time and guild-bucket-only saturation untested; M-3 token burn unmeasured |
| R10 compromised admin | **Partial** | Medium (`redteam:422,437`; `api:590,617` cold-enable + audited bypass) | First-fire L1 notice absent in prod+tests; web enable bypass (H-2) |
| R11 cross-guild probe | **Pass (conditional)** | Medium (`redteam:510,523`; `api:310` 403; dangling-target `edge_cases:387,414`) | No API-tamper-then-fire integration test; dispatcher guild check skipped for unbound rules (L-5) |
| R12 DM trigger | **Pass (weak)** | Cog `guild=None` → `[]` (`redteam:550`) | No real DM listener test |
| R13 bot-actor trigger | **Partial** | Unit/medium (`redteam:250`, `impl1:284`, `p2:643` nested suppression) | No listener-level origin test; sampled suppression audit + counter not implemented (M-11) |
| R14 deleted target | **Pass** | E2E strong (`redteam:499`; `edge_cases:387` 3× → suspend+audit) | Trip reason `target_missing` ∉ `BREAKER_SUSPEND_REASONS` → **no safeguard notice** on this path (untested) |
| R15 429 storm | **Fail (unimplemented)** | Weakest: tracker unit only (`impl1:399`) | No 429/403 injection into `_execute`; no backoff in prod (M-10); queue isolation untested |
| R16 raid fan-out | **Partial** | Components only (per-event cap, daily, 10-way burst) | No integrated raid scenario; bounded queue absent (C-9) |
| R17 template length | **Pass** | Medium-strong (`redteam:404` dispatcher-level) | No cog send/no-send assert |
| R18 edit-after-enable | **Partial** | E2E strong on API (`api:455`) | Cooldown/owner/guild edits evade re-versioning (M-8) — untested |
| R19 timeout abuse | **Partial** | E2E strong for hierarchy/panic/bot-owner (`redteam:565-638`, `p2:175-235`) | **Second-admin gate absent (M-12)**; arbitrary-target-X variant unpinned (impossible by construction today) |
| R20 audit tampering | **Partial** | Untested — no append-only pin | Holds by construction (no UPDATE/DELETE paths); audit-write failure swallowed (C-2) |

**Mutation survivors** (cheapest change that keeps the suite green —
each is a coverage hole to close in the fix cards):
delete all `find_cycle` call sites; delete the bot enable-time ceiling
pre-check; drop snapshot-freeze semantics (live-top only); remove the
per-guild lock; delete the guild-bucket `take()` (rule burst trips first
in every flood test); remove `record_error` wiring in the cog; ignore
`rule_version` in `count_flow_dry_runs` (FakeDB counters don't enforce it
like prod SQL); add a `DELETE` path on `flow_executions`; accept
`timeout_member` with an arbitrary `target_id` field.

**Phase-2 actions** (nickname/reaction/xp/coins/untimeout) are covered in
`test_flows_p2.py` but appear in no named §5 attack; e.g.
untimeout-under-panic is unit-only (`p2:223`).

---

## 5. Prioritized fix list (ready-to-delegate cards)

Each item is phrased as a standalone card. Acceptance criteria include
the named pin test. No card here was implemented by this review.

### P0 — before widening rollout

**FIX-1 (H-1): Implement the missing guard-state key helpers.**
Scope: `core/database.py` — define `_flow_actor_state_key(guild, rule,
actor)` / `_flow_breaker_state_key(guild, rule)` per the `:2567-2569`
comment, collision-safe encoding (length-prefixed or escaped segments;
ids are snowflake strings but the encoding must not rely on that).
Acceptance: `upsert_flow_actor_stamp` + `upsert_flow_breaker_state`
round-trip against a real sqlite DB in a new test; breaker state survives
a simulated restart (fresh `BreakerTracker.restore` from DB read);
existing full suite stays green. Also fix `_seed_guard_state` ordering
(M-13) in the same card or a sibling: mark seeded only after successful
read, retry on next event after failure.

**FIX-2 (H-2 + W-3): Web enable parity with the bot enable gate.**
Scope: `web/api/main.py` enable handler — (a) refuse enable when the
owner snapshot read fails/returns empty for a rule whose actions need a
snapshot (fail closed, mirroring the house DB-error pattern), (b) require
the enabler to independently pass the ceiling for the rule's action kinds
at enable time (live Discord check is impossible from the panel; use the
synced role/permission data and document the residual), or restrict web
enable of L1/L2 rules to users who are guild managers per synced data,
(c) dry-run rows from the fictional preview ctx must not satisfy the
enable gate unaccompanied — either tag them and exclude from
`count_flow_dry_runs`, or require one bot-side/live-ceiling dry-run for
L1/L2 enable via web. Update the false "same gates as the bot" docstring.
Acceptance: API tests — panel-write non-manager cannot enable an L1 rule;
empty-snapshot enable is refused; preview-only dry-runs don't enable L1.

**FIX-3 (M-12) — OWNER DECISION, then implement:** L2 timeout approval.
Either (preferred per §4.8) implement second-admin approval for
`timeout_member`/`untimeout_member` enable (enabler ≠ author, enabler
independently passes ceiling, approval bound to `rule_version`, single-
use) on bot + web paths; or record an explicit owner acceptance of
single-admin L2 in `FLOW-SECURITY-RESEARCH.md` §6.2 terms. Do not ship
further L2 actions until one of these lands. Acceptance: approval flow
tested (self-approval rejected, re-edit invalidates approval).

### P1 — binding, durability, loop layers

**FIX-4 (M-2): Bind execution to rule state/version/actions at recheck.**
`_execution_recheck` (or `_apply_decision`) must load the rule and refuse
when `state != "enabled"`, when loaded `rule_version` ≠ decision's
version, or when the decision's action is not present in the loaded rule.
Commands that mutate rules (`akis_disable/sil/enable`) take the guild
lock. `_suspend_rule` uses a partial update (state column only) instead
of whole-record write. Acceptance: E2E test — disable mid-queue → no
Discord call; edit mid-queue → stale action refused and audited.

**FIX-5 (M-1 + M-11): Make the static cycle check real; fix origin tagging.**
Populate `ACTION_EMITTED_EVENTS` honestly for today's surface
(`grant_xp`/`grant_coins` → possible `level_up` emission where the host
leveling path can level; role ops → member-update events for future
triggers) so `find_cycle` catches grant_xp self-loops at save/enable on
both surfaces; `build_event` must feed `bot_initiated` into `origin` (a
flow-caused event on a user member is `origin="flow"`). Keep the
ContextVar guard as belt-and-braces and audit sampled suppressions.
Acceptance: save-time rejection test with the *prod* map (no injection);
origin-tagging unit tests; R1/R2 named tests rewritten against prod map.

**FIX-6 (M-3 + M-4): Limiter accounting order + no-actor fail-safe.**
Pre-check ceiling/target/render *before* consuming tokens/stamping (peek
pattern already exists for dry-run); roll back the rule token when the
guild bucket denies; `actor_id=None` must still enforce the interval via
a per-rule system key (or deny for punitive kinds). Acceptance: dispatcher
tests — ceiling-denied fire leaves guild bucket and actor stamps
untouched; `actor_id=None` timeout refire denied within 1h.

**FIX-7 (M-9 + C-2): Suspension and audit must not fail silently.**
In-memory suspended-set consulted at dispatch when persist fails;
ceiling-loss suspensions post the §4.1.2 log notice (rate-limited via
existing `NoticeRateLimiter`); audit-write failure after a successful
execution raises the rule to a visible alert state (suspend + log) rather
than proceeding unattributed on subsequent fires. Acceptance: FakeDB
failure-injection tests for both paths.

**FIX-8 (M-10): 429 handling in the executor.**
Honor `Retry-After` (discord.py `HTTPException.retry_after`) with
exponential backoff capped per rule; a 429'd rule pauses instead of
retrying next event; 403/404 count to the error breaker as today.
Isolate slow Discord calls from the guild lock (bounded queue per §4.3:
drop + count `queue_full` beyond N waiters). Acceptance: executor test
injecting 429 → no immediate retry, backoff respected, breaker counts.

### P2 — hardening batch

**FIX-9 (M-5): Per-effect caps at validate + dispatch.** `send_message`
≤1/fire (and role ops ≤3 already capped) enforced in `validate_rule` and
re-checked in `_decide_action` for tampered rows. Acceptance: 3×send rule
rejected at save; tampered 2×send row executes at most 1.

**FIX-10 (M-6 + C-6): Close the markdown-link hole; mention-safe previews.**
Add `[ ] ( ) #` (and line-start `-`/`!` where feasible) to `_MD_SPECIALS`
or switch user-derived values to link-neutral escaping; command-layer
sends (dry-run preview, name echoes) carry `allowed_mentions` all-off /
sanitised names. Acceptance: R7 test extended with `[phish](url)` and
`#` names asserting inert output end-to-end (cog send).

**FIX-11 (M-7 + L-3): Live owner-permission recheck for all kinds; elevated
set fail-closed.** `send_message`/`add_reaction`/`grant_xp`/`grant_coins`
branches recheck the owner's live Discord permission for the capability;
missing/misformatted `target_role_permissions` denies `grant_role`;
owner decision on expanding `ELEVATED_ROLE_PERMISSIONS` (`moderate_members`,
`manage_channels`, `manage_messages`, `manage_webhooks`). Acceptance:
demotion-by-permission-edit E2E per kind; empty-flags grant denied.

**FIX-12 (M-8): Version the security-relevant fields.** Include
`cooldown_seconds`, `created_by`, `guild_id` in the `rule_version`
payload (or a companion `ceiling_version` that forces `testing` +
re-snapshot on change); clamp dispatcher-side `cooldown_seconds` to
§4.3 hard bounds (1…86400, timeout floor via `extra_cooldown` already
max'ed). Acceptance: cooldown-edit on enabled rule returns to `testing`;
negative cooldown cannot zero the interval.

**FIX-13 (L-1, L-2, L-4, L-5, L-6, L-8): Core fail-closed contract pass.**
`panic_locked` assignment not `setdefault`; `target_denial` uses
`MEMBER_TARGET_ACTIONS` for the member check; hierarchy gate denies on
absent target facts at fire time (keep enable-time leniency explicit);
unbound/trace-less/negative-depth dispatches deny; dry-run decisions
never carry `suspend_rule`; `_l0_bypass` moves out of the rule dict
(parameter, audited by caller). Acceptance: one pin test per item.

**FIX-14 (L-7, L-9, L-10): Coercion + breaker robustness.** ASCII-digit
snowflakes at save (match `_ascii_snowflake`); reject `bool` where int
expected; `BreakerTracker.restore` clamps negatives/future stamps and
merges take-max; monotonic clock for limiter/breaker defaults;
fire-time revalidation of action count + snowflake shapes + condition
fields. Acceptance: probe cases from §3 become pin tests.

**FIX-15 (C-1…C-5, C-7…C-9, D-1…D-3, W-4): Executor/parser/DB/web polish.**
No event-channel fallback for deleted configured channels; unknown kind
audited as its own outcome + alert log; `_find_rule` prefix match
requires unique prefix (ambiguous → refuse with candidates); parser
kind-aware mention resolution + reject unknown `action=` options;
command-layer cycle/duplicate checks fail closed; `_ceiling_ctx`
per-rule isolation (one rule's exception must not abort dispatch for
remaining rules); `claim_flow_reward` gains a unique constraint on
`(guild_id, rule_id, trace_id, reward_kind, target_member_id)` with
`INSERT OR IGNORE` semantics; append-only pin test (no UPDATE/DELETE
callable on `flow_executions` from flow code); index on
`(guild_id, created_at)`; L0-bypass audit outcome corrected; web
cooldown floor 1s. Acceptance: pin tests per item; full suite green.

**FIX-16 (coverage): Promote the survivors.** Add the §4 mutation-survivor
tests (prod-map cycle rejection, bot enable ceiling, guild-bucket-only
saturation, `count_flow_dry_runs` version binding against real SQL,
R15 429 injection, R6 promotion-widening, M-8 cooldown-edit) and extend
the red-team suite with named Phase-2 attacks (untimeout-under-panic
E2E, nickname/reaction/XP cap tampering at cog level). Acceptance: each
mutation in §4 now fails at least one test.

---

## 6. Method notes

- Four parallel read-only sub-audits (core / cog / DB+web / coverage),
  then first-hand verification of every HIGH/MED claim by probe or direct
  read (★ markers). Two sub-audit calibrations were corrected during
  verification: the panic-lock `setdefault` issue (L-1) is latent, not
  exploitable, because the cog overwrites the key; and the web executions
  `limit` parameter is bounded at the DB layer despite being unbounded at
  the endpoint.
- No files were changed by this review. All probes ran against
  `core.flows` pure functions and source reads; no live Discord, no
  production server, no emulator run was needed for a code-level audit.
- Line numbers refer to the tree after `git merge main` (HEAD
  `c1fae82` + merge) on branch
  `kumiho/t_e8b1a29e-flow-sec-review-independent-security-cod`.
