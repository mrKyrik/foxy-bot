# Logic flows — security architecture research (FLOW-RES-1)

- Role: security research for the planned "logic flows" feature
  (admin-defined event → condition → action automations). Design only —
  no code here. The deliverable of this task is a decision-grade
  guardrail specification a builder can implement against.
- User vision being secured (verbatim intent): admins make other
  commands run when conditions occur — e.g. "when someone reaches
  level 15, give them a role", "when someone joins voice, run
  `/say meow`", "when someone leaves voice, time them out". Infinite
  loops, unauthorized code execution, and abuse are the main risks;
  security is the heart of the design.
- Evidence base:
  - `docs/night-shift/competitor-gap/GAP-REPORT.md` **G14** — custom
    commands/automations gap: MEE6 custom commands+automations, Carl
    TagScript, YAG templates+DB, Sapphire custom commands; sequenced
    "static responses first; scripted templates later", G14 static
    subset in Batch 3 ("guardrails").
  - `docs/night-shift/ai-integration/FOXY-AI-SECURITY-REPORT.md` —
    the house security pattern this report deliberately reuses:
    authority ceiling = the caller, per-call re-authorization,
    deny-by-default dispatch, `AllowedMentions` off, kill switches,
    append-only audit with metadata+hashes, hash-bound approvals.
  - Current code (verified on merged `main` 90a7df2):
    `core/custom_commands.py` (G14 first slice — static verbatim
    replies, 2000-char cap, mass-mention sanitiser, per-trigger
    cooldown, *no* template variables by design),
    `core/checks.py:106` `evaluate_kumiho_permissions` (bot-owner /
    guild-owner bypass, Administrator passes defaults, DB role gate,
    fail-closed on DB error), `Commands/leveling.py` level rewards
    (`level_rewards` table → role at level), `Events/voice.py:277`
    `on_voice_state_update` + `core/voice_roles.py` (voice-join role
    grant exists), `Commands/fun.py:411` webhook `say`,
    `core/database.py:1296` `admin_events` audit table.
  - Competitor docs retrieved 2026-12-14 (URLs inline; recheck before
    quoting numbers in user-facing copy).

## 0. Decision up front

**Build flows as a closed, allowlisted automation layer — never as
"run arbitrary commands". Phase 1 ships only: four event types
(level-up, voice-join, voice-leave, member-join), three actions
(send fixed message, grant role, revoke role), bot-caused events
structurally suppressed, a runtime depth cap of 3, per-rule and
per-guild token-bucket rate limits, an intersection permission
ceiling re-checked at trigger time, dry-run-first enablement, and
append-only audit. Arbitrary command invocation, moderation actions
(timeout/kick/ban), DMs, message-content triggers, and template
scripting are deferred behind separate reviews (§6).**

One-line architecture, mirroring the AI security report: **the rule
proposes; deterministic bot code authorizes, bounds, and executes.**
A fully hostile or buggy rule must still be able to do nothing worse
than send a bounded number of sanitized messages and toggle bounded
roles in its own guild, with a loud audit trail and three independent
kill switches.

| Phase | Slice | This report |
|---|---|---|
| **1 (proposed)** | Level-up / voice-join / voice-leave / member-join → send-message / grant-role / revoke-role, all guardrails in §4 | §6.1 |
| 2 (deferred) | Timeout action (the "leave voice → timeout" vision example), reaction add, nickname edit, XP/coin grants with caps | §6.2 |
| 3 (deferred) | Bounded command invocation from a per-guild allowlist, message-content triggers, two-admin approval for dangerous tier | §6.2 |
| Never (proposed) | Arbitrary command strings, eval/shell/SQL, cross-guild actions, bot-impersonating sends, DM-to-third-party | §4.4 |

## 1. How competitors bound automations (web evidence)

### 1.1 Carl-bot — TagScript tags, triggers, feeds

Carl-bot is the closest precedent for "run commands from a custom
script", and it splits that power into two explicitly distinct
permission levels:

- **User-level command blocks** — "`{command}` … checks the user's
  permissions before executing the command, while the latter
  [`{cmdAdmin}`] executes the command at Carl-bot's permission level"
  (https://docs.carl.gg/tagstriggers.md). Two named tiers, not one
  blurry "run as bot" switch.
- **Privilege override is a gated, named block** — "`{override}` …
  instructs the tag to act as if the tag user has the modrole.
  Carl-bot still respects role hierarchy though. For a tag creator
  to add this they must have Manage Server permissions or the
  modrole" (ibid.); the TagScript reference adds it "will not
  override bot owner commands or command checks"
  (https://tagscript.readthedocs.io/en/latest/user_blocks.html), and
  the meta-block docs warn "This still respects hierarchy, for
  example if you're trying to add a role to yourself … using carl,
  or someone who has a higher role then you. This will not work"
  (https://tagscript-docs.readthedocs.io/en/latest/BlockReference/meta.html).
- **Hard structural caps** — "Tags are limited to using one command
  block per tag unless the server is marked as Premium" (three
  premium); command blocks "cannot use reaction role commands, nor
  can they call other tags or use tag commands" (recursion through
  the tag system is closed); servers are capped at 50 triggers (75
  premium; excess triggers silently stop working alphabetically);
  tag/trigger content ≤ 25,000 chars, plaintext output ≤ 2,000 chars
  (https://docs.carl.gg/tagstriggers.md).
- **Cooldowns are a first-class block** — `{cooldown(rate|per):key}`
  with key scoped to author or channel
  (https://tagscript.readthedocs.io/en/latest/user_blocks.html);
  role triggers carry a built-in "cooldown on user-role combination
  for 1 minute" (https://docs.carl.gg/tagstriggers.md).
- **Feeds are Manage-Server-gated and role-mention-safe** — feed and
  autofeed creation requires Manage Server; a feed "will ping the
  role specified … the role will be set to mentionable very briefly,
  the role will be pinged … and the role will subsequently be set
  back to unmentionable" (https://docs.carl.gg/feeds.md), closing the
  "permanently pingable role" abuse.
- Creation gates: triggers/tags/autofeeds examples all list
  **Manage Server** as the required user permission
  (https://docs.carl.gg/tagstriggers.md,
  https://docs.carl.gg/feeds.md).

*Lesson for Kumiho:* name the two authority levels explicitly
(invoker-level vs bot-level), make elevation a deliberate,
permission-gated construct, cap command blocks per rule, forbid
tag→tag recursion, and always ship a cooldown primitive — Carl-bot's
documented model is a permission ceiling with a hierarchy backstop,
not a sandbox.

### 1.2 YAGPDB — custom commands with metered execution

YAGPDB is the maximal-power competitor (a Go-template scripting
language) and therefore the best source for *quantitative* limits.
Its published limits page
(https://help.yagpdb.xyz/docs/reference/custom-commands-limits/)
states, among others:

- "Max amount of CCs: 100/500 (free/prem)"; "Max CCs that can be
  triggered by a single action: 3/5 (free/prem)"; "Max operations:
  1M/2.5M"; "Memory per execution: 200MB/500MB … A script that
  allocates more than this is stopped"; "Generic API based Action
  call limit: 100 per CC".
- Recursion is depth-capped, not banned: "`execCC` … StackDepth
  limit: 2 (executing with 0 delay)"; "Calls per CC: 1/10
  (free/prem)"; "Channel limit: 10 executions per channel, per
  minute" (ibid., and the functions reference:
  "Calling `execCC` with 0 delay sets `.StackDepth` to the current
  recursion depth and limits it to 2. `execCC` is rate-limited
  strictly to a maximum of 10 delayed custom commands executed per
  channel per minute. Executions beyond this number will be
  dropped" — https://help.yagpdb.xyz/docs/reference/templates/functions/).
- Per-effect call counters: "sendDM: 1 call per CC", "sendTemplate:
  3 calls per CC", "addReactions: 20 calls per CC", "exec/execAdmin:
  5 calls per cc" (limits page, above). `execAdmin` "Runs the given
  command … as the bot" while `exec` runs it "as the triggering
  user" — the same two-tier split as Carl-bot (functions page).
- Regex is metered: "a single regex may compile to at most 100,000
  instructions, and all regexes in one execution to 200,000 in
  total" (limits page).
- Restrictions compose deny-first: "a denylist takes precedence over
  an allowlist"; "Having `Administrator` permissions will not
  override these restrictions"; a member "must obey both the
  overarching group's restrictions and the command restrictions"
  (https://help.yagpdb.xyz/docs/custom-commands/commands/).
- The metering philosophy is explicit: "methods that put a value
  into a container … are charged for the size of what you insert …
  repeatedly re-storing a large value inside itself runs out of
  operations instead of running forever" (limits page) — i.e.
  *cost is charged per unit of work so self-amplification exhausts
  budget instead of looping*.

*Lesson for Kumiho:* every effect type gets its own call counter;
chaining is allowed but depth-capped (2) and rate-capped per
channel; deny beats allow; Administrator does not punch through
explicit restrictions. Kumiho's Phase 1 adopts the counters and the
depth cap, and starts stricter (no chaining at all) because the
static graph check (§4.2) makes loops visible before runtime.

### 1.3 MEE6 — automations: the bot-self loop-breaker

MEE6 Automations is the vendor's trigger/condition/action builder
(11 "When someone" triggers incl. joins/leaves voice and gains/loses
role; ~20 conditions; 16 actions; unlimited "Then do this" chaining
in the builder — https://wiki.mee6.xyz/en/plugins/automations).
Three documented platform choices matter most:

- **Bot-originated events never trigger automations.** "Interaction
  with Bots: Automations cannot react to actions performed by other
  bots, including MEE6 itself. They are designed to respond only to
  user-generated actions"
  (https://help.mee6.xyz/en/articles/618572-getting-started-with-mee6-automations).
  This single rule structurally eliminates the
  A→B→A infinite loop class (§2, T1) without any graph analysis:
  if the bot's own role grant cannot fire a "gains a role" trigger,
  the cycle cannot close.
- **Discord rate limits are acknowledged as a silent-drop surface,
  with mitigations left to the admin**: "If too many actions occur
  in a short timeframe, Discord will silently block some of them …
  Adding a delay between actions … can help bypass rate limits"
  (ibid.). Kumiho should not copy the silence — §4.3 turns drops
  into counted, audited denials plus a circuit breaker.
- **No DMs via automations** ("MEE6 cannot send direct messages via
  automations due to Discord's restrictions", ibid.), and buttons
  only work if created inside Automations itself ("Automations can
  only interact with buttons created within the Automations plugin",
  ibid.) — closed-world interaction, same principle as §4.4.

MEE6 Custom Commands (the older, separate plugin) is the
fixed-template end of the spectrum: four action templates ("Bot
sends message in a predefined channel", "Bot responds with a message
in the current channel", "Bot gives a member a role", "Bot removes a
role from a member"), role and channel allow/deny lists, server/user
cooldowns ("maximum of 364 days, 23 hours, 59 minutes, and 59
seconds"), a 500-command ceiling, and a closed variable table
(`{user}`, `{user.id}`, `{server.name}`, …) rather than a scripting
language (https://wiki.mee6.xyz/en/plugins/custom-commands).
Premium gating applies to parts of the plugin (ibid.).

*Lesson for Kumiho:* adopt the bot-self suppression rule verbatim —
it is the cheapest loop defense that exists — and the
fixed-action-template shape for Phase 1. Note MEE6's own docs warn
its automations need Manage Roles/Manage Permissions and that the
bot role must sit above roles it grants
(https://help.mee6.xyz/en/articles/611780-what-permissions-does-mee6-need);
hierarchy is a platform backstop, not a design.

### 1.4 Dyno — custom commands with explicit require/not gates

Dyno custom commands "can also run regular Dyno commands, as well as
use advanced variables" via `{!command}`; access is gated inline
with `{require:role}` ("If a user does not have the role or
permission, Dyno will not execute the command") and `{not:role}`;
`{require:serverMod}` / `{require:serverAdmin}` map to Dyno's
Moderator/Manager role roots; multiple `{require}`s are OR-based
(https://docs.dyno.gg/modules/customcommands). Dyno's FAQ documents
the hierarchy backstop candidly: "?role … Dyno is the user *giving*
the role so it can give or remove any role that is below **Dyno**,
not the moderator performing the command" — presented there as a
caveat with workarounds (move Dyno's role down), i.e. the bot-level
tier is the *only* ceiling Dyno documents
(https://docs.dyno.gg/en/faq). Dyno also documents that the
recommended install is full Administrator, with a long minimal
permission list as the fallback (ibid.).

*Lesson for Kumiho:* Dyno shows the failure mode of an undocumented
ceiling — "bot-level only" means any mod who can write a custom
command can effectively wield the bot's full authority. Kumiho's
intersection ceiling (§4.1) exists precisely to not be Dyno here:
the rule author's authority bounds the rule even though Discord
would happily let the bot act.

### 1.5 Sapphire — closed action list, no arguments (yet)

Sapphire dashboard custom commands "execute predefined actions"
from a closed table: Send message, Send channel message, DM user,
Toggle roles, Add roles, Remove roles, Set roles — with per-command
Permissions ("Limit commands to specific roles, permissions, or
channels"), Cooldown ("A cooldown prevents users from executing a
command too many times"), Auto Delete, and slash/ephemeral options.
Explicitly: "Custom commands do not currently support arguments.
This may be added in a future update"
(https://docs.sapph.xyz/commands.md).

*Lesson for Kumiho:* Sapphire proves the Phase-1 shape is
commercially shippable: a closed action list, no free-form arguments
(therefore no argument-injection class, §2 T4), permissions and
cooldown as first-class per-command options. "No arguments" is a
security position, and Kumiho should take it deliberately for
Phase 1 instead of drifting into string-built command lines.

### 1.6 Synthesis — the five competitor invariants

1. **Two named authority tiers** (invoker-level vs bot-level):
   Carl-bot `{command}`/`{cmdAdmin}`, YAGPDB `exec`/`execAdmin`.
   Elevation is explicit and gated (Carl `{override}` needs Manage
   Server/modrole).
2. **Bot-caused events do not re-trigger** (MEE6) or chaining depth
   is capped (YAG StackDepth 2) — loops are bounded structurally
   and/or numerically, never by goodwill.
3. **Every effect has a counter** (YAG per-function call limits;
   Carl cooldown block; MEE6/Sapphire cooldowns).
4. **Closed action/variable vocabularies at the safe end** (Sapphire
   action table + "no arguments"; MEE6 four templates + variable
   table; Kumiho's own G14 slice already ships this shape).
5. **Discord hierarchy is a backstop, never the design** (Dyno FAQ;
   Carl hierarchy warnings; MEE6 permission docs). The designed
   ceiling is always stricter than what Discord would allow the bot.

## 2. Threat model

Scope: a guild-scoped flow system in Kumiho where a guild admin
defines rules (event + conditions → allowlisted actions), rules fire
from Discord gateway events, and actions mutate guild state through
the bot. Assets: guild integrity (roles, channels, members),
member safety (no harassment-by-automation), bot credentials/host,
auditability, Discord API quota, and other guilds' isolation.

Actors: (a) rule author — guild admin/moderator who creates rules;
(b) rule approver/enabler (may equal author in Phase 1); (c) trigger
actor — the ordinary member whose event fires the rule (may be
unprivileged; for system events like level-up, effectively anyone);
(d) malicious guild admin acting inside their own guild;
(e) compromised admin account; (f) external attacker who controls
only triggerable inputs (message content, display names, voice
join/leave timing).

| ID | Threat / abuse case | Pre-mitigation | Key controls (§4) | Residual |
|---|---|---|---|---|
| T1 | **Infinite loop**: rule A fires on role-gain, grants role that fires rule B, B revokes it, A re-fires… (and self-loop: action emits its own trigger event) | **Critical** — unguarded, two rules suffice; burns API quota, spams audit log, can lock the gateway handler | Bot-origin suppression (MEE6 rule) + static cycle check at save + runtime depth cap 3 + per-rule circuit breaker (§4.2, §4.3) | Low |
| T2 | **Privilege escalation**: low-privilege rule author (or trigger actor) causes a high-privilege action — grant themselves an elevated role, timeout a moderator, mass-message | **High** — "run as bot" defaults make the bot's Administrator the effective ceiling | Intersection ceiling re-checked at trigger time (§4.1); tier allowlist (§4.4); hierarchy backstop noted, not relied on | Low |
| T3 | **Malicious/compromised admin in own guild**: weaponized rule (role-flip storm, spam cannon, timeout-on-join for a target list) | **High impact, bounded blast radius** — Discord already grants admins most of this manually; automation multiplies speed and persistence | Rate limits + per-effect counters + dry-run-first + audit that the rule cannot rewrite + kill switches (§4.3, §4.5–4.7); forbidden tier never available even to admins | Med — an admin can still annoy their own guild within the caps; that is accepted, Discord-equivalent, and loud |
| T4 | **Template/argument injection**: attacker-controlled strings (display name, message text, channel name) interpolated into a template that re-parses as commands/markup; or rule text built by string concatenation into a command line | **High** — classic second-order injection; display names are attacker-controlled and 32+ chars of payload fit easily | Single-pass rendering, output never re-parsed; closed variable allowlist; values escaped (mentions/markdown/newlines); structured argv only, no string-built commands; Phase 1 has no command-invocation action at all (§4.6) | Low |
| T5 | **Spam / rate abuse**: trigger actor spams the trigger (voice join/leave flapping, message spam) to make the bot flood a channel or exhaust Discord quota | **High** — voice flapping is one click per second | Per-(rule,actor) min-interval + per-rule and per-guild token buckets + per-effect counters + circuit breaker (§4.3) | Low |
| T6 | **Reaction storm / cascading fan-out**: one event matches many rules; each rule's actions emit events matching more rules (before suppression) | **Med-High** — multiplicative | Max rules fired per single gateway event (default 5, §4.3); bot-origin suppression; depth cap; static fan-out warning at save | Low |
| T7 | **Audit loss / repudiation**: rule fires leave no trace, or traces are mutable, so abuse is unattributable and "the bot did it" is unfalsifiable | **Med** — silent by default in most competitor docs | Append-only `flow_executions` audit (§4.7), linked `admin_events` rows for L1+; rule content snapshotted (hash + version) per execution | Low |
| T8 | **Stale authority**: author creates a rule while powerful, is later demoted/leaves; rule keeps wielding yesterday's authority | **Med-High** — slow-burn, commonly missed | Trigger-time re-check of the owner's *current* authority; auto-suspend (not delete) on loss; owner-departure sweep (§4.1) | Low |
| T9 | **Cross-guild leakage**: rule or trigger from guild A acts on guild B (id confusion, DM context, webhook reuse) | **High if present** — total isolation failure | Guild from bot context only, never from rule text; every target id validated as member/channel/role *of that guild* at fire time; no DM surface for flows (§4.1) | Low |
| T10 | **Host/code execution**: rule text reaches eval/shell/SQL/filesystem (remember: the loader imports every `.py` under `Commands/`/`Events/` — any write primitive there is RCE on next load, per FOXY-AI-SECURITY-REPORT §1.1) | **Critical if present** | No eval/shell/SQL/FS action exists in any tier; deny-by-default dispatch; rule storage is data-only rows, never imported code (§4.4) | Low |
| T11 | **Impersonation/ping abuse**: flow sends as staff, pings @everyone/roles, or uses the webhook `say` to fake a person | **Med-High** — Developer Policy §§12–13 exposure too (FOXY-AI §3) | `AllowedMentions(everyone=False, users=False, roles=False)` on every flow send + mass-mention sanitiser (reuse `core/custom_commands.sanitise_response`); webhook-say is L2-deferred, never Phase 1 (§4.4, §4.6) | Low |
| T12 | **Resource exhaustion**: thousands of rules, huge templates, regex blowups, unbounded queues | **Med** | Caps: rules/guild, actions/rule, template length, no user regex in Phase 1; bounded in-memory queue with drop+count (§4.3, §4.8) | Low |

Explicit non-threats / accepted risks: a guild owner demolishing
their own guild through Discord's own UI is Discord's problem, not
flows' (GAP G7 anti-nuke is a separate feature); Discord-side rate
limits (429s) still apply underneath everything — flows must degrade
to counted denials, not retry storms (§4.3).

## 3. Proposed rule model (the thing being secured)

One rule = one row. Shape (builder-facing, not yet a schema):

```
rule: {
  trigger:   { type: level_up | voice_join | voice_leave | member_join,
               params: { level?: int, channel_id?: snowflake,
                         role_id?: snowflake } }        # per-type closed params
  conditions:[ { kind: actor_has_role | actor_lacks_role |
                        actor_is_bot_excluded | channel_is |
                        level_at_least, ... } ]          # max 5, AND-ed
  actions:   [ { kind: send_message, channel_id, template_ref }
             | { kind: grant_role, role_id }
             | { kind: revoke_role, role_id } ]          # max 3, Phase 1
  ceiling:   { owner_id, owner_role_ids_snapshot, tier } # set at enable time
  limits:    { cooldown_seconds, scope }                 # bounded (§4.3)
  state:     draft | testing | enabled | suspended | disabled
}
```

Design constraints baked into the shape: triggers are a closed enum
with closed per-type params (no regex, no message content in
Phase 1); conditions are a closed enum (no expression language);
actions are a closed enum with typed targets (ids, never names
parsed at fire time); templates are stored text rendered
single-pass (§4.6). Everything the graph analysis in §4.2 needs is
visible in this shape — which is the point.

## 4. Guardrail specification

All numbers below are *defaults with hard bounds* — builders wire
constants, pin them with tests, and expose only the bounded subset
in UI. Where a competitor number exists it is cited; where Kumiho
chooses stricter, the reason is stated.

### 4.1 Permission ceiling — intersection, re-checked at trigger time

**Rule: effective authority at fire time =
bot's current Discord authority ∩ rule owner's current authority ∩
snapshot ceiling recorded at enable time.** All three must pass;
failing any one suspends-or-denies per below. Re-evaluation uses the
same machinery as normal commands where applicable
(`core/checks.py:106` semantics: guild-owner/admin roots, DB role
gates, fail-closed on DB error) applied to the *rule owner*, plus a
fresh Discord-side check that the bot still holds the needed
permission and hierarchy position for the concrete target.

Why intersection, and why not the alternatives:

- *Bot-only ceiling* (Dyno's documented model, §1.4) makes every
  rule author effectively the bot: a moderator who can create a
  rule can grant themselves any role the bot can grant. Rejected.
- *Trigger-actor ceiling* (Carl `{command}`) breaks the vision
  cases: "member reaches level 15 → grant role" fires *because* an
  unprivileged member leveled; checking the member's authority
  would deny every legitimate flow. Rejected as the primary model
  (it remains correct for any future *invoked* command action,
  §6.2).
- *Owner-at-setup only* goes stale (T8): demoted/departed authors
  keep firing rules forever. Rejected alone.
- **Intersection owner∩bot, checked at trigger time** is the only
  model that (a) lets unprivileged trigger actors fire legitimate
  level/voice flows, (b) bounds the rule by the human who vouched
  for it, (c) self-heals on demotion. The enabled-time snapshot
  additionally freezes *which* roles/permissions were vouched for,
  so a later promotion of the owner does **not** silently widen a
  rule — widening requires re-enable (new snapshot, new audit row).

Concrete mechanics:

1. At enable time, record `owner_id`, the owner's role ids, and the
   computed ceiling: for `grant_role`/`revoke_role`, the role must
   sit **below the owner's highest role** and below the bot's
   highest role (both, at enable time); roles carrying
   `Administrator`, `ManageGuild`, `ManageRoles`, `KickMembers`,
   `BanMembers`, or `MentionEveryone` are **never grantable by
   flows** regardless of snapshot (§4.4 forbidden tier).
2. At fire time, recompute: owner still a guild member; owner still
   holds the snapshotted authority for this action kind (role
   position + Discord permission); bot still holds the Discord
   permission and hierarchy position for the concrete target. Any
   failure → execution denied, audit row with reason
   `ceiling_owner_lost` / `ceiling_bot_lost`, and the rule is
   **auto-suspended** (state=`suspended`, not deleted) after the
   first ceiling failure of the owner-kind, with a notice to the
   guild's log channel and the owner if reachable. Suspension (not
   deletion) preserves the rule for re-enable after authority is
   restored, and makes the event visible instead of silent.
3. **Target-side checks at fire time** (independent of ceiling):
   target member must belong to the rule's guild; action cannot
   target the guild owner via flows (granting/revoking roles *to*
   the owner is a no-op denial — owners don't need it; it also
   removes a harassment vector); `send_message` channel must be a
   text/news/thread channel in the same guild where the bot has
   SendMessages + ViewChannel *now*.
4. Trigger actor requirements: flows never fire on **bot actors**
   (actor bot ⇒ ignored, §4.2) and never in DMs (no guild context ⇒
   no fire; mirrors FOXY-AI §2.1's DM-binding rule — staff-grade
   automation is guild-surface only).
5. Bot-owner override: the bot owner (env `OWNER_ID`) may disable
   any rule in any guild (global kill switch, §4.5) but gains no
   extra *grant* authority inside guilds they don't staff — same
   rule as FOXY-AI §2's access matrix.

### 4.2 Loop prevention — three independent layers

**Layer 1 — bot-origin suppression (structural, copied from MEE6
§1.3).** Every Discord event receives an origin tag at the listener:
`user` | `bot` | `flow`. Events whose origin is `bot` or `flow`
**never fire flow rules** in Phase 1. Concretely: a `grant_role`
action emits a member-update event tagged `flow`; the
`on_member_update` handler consults the tag before rule dispatch.
This kills T1's classic A→B→A cycle at the root: B cannot see A's
role grant at all. (Kumiho's own voice-role and level-reward paths
already only act on user-originated transitions — flows must extend
that discipline, not relax it.)

**Layer 2 — static cycle check at save/enable time.** Build the
guild's directed graph: nodes are rules; edge R1→R2 exists when an
action of R1 *can* emit an event matching R2's trigger under a
reference action→emitted-events table (grant_role→member_role_added,
send_message→message_created, revoke_role→member_role_removed,
level_up emits nothing externally, voice actions emit voice events…).

- A **self-loop** (R1→R1) or any **cycle** in this graph is a hard
  reject at save time with the cycle printed ("Rule X grants role R
  which triggers Rule Y which revokes R which triggers Rule X").
- Layer 1 makes most cycles unreachable at runtime, but the static
  check is still required: it catches cycles through *user-visible
  intermediaries the bot doesn't tag* (e.g. a future
  message-content trigger matching the bot's own message — the tag
  exists ('flow'), but defense in depth beats a single tag, and
  save-time feedback teaches admins why).
- Acyclic-but-deep chains are allowed statically but bounded at
  runtime (Layer 3) and warned when depth > 2.

**Layer 3 — runtime depth + trace identity.** Every execution
carries `trace_id` (the originating user event's id) and `depth`
(0 = direct response to a user event; +1 per flow-caused hop).
Phase 1 depth cap: **3** (YAGPDB precedent is StackDepth 2 for
zero-delay `execCC`, §1.2; Kumiho allows 3 only because Layer 1
already suppresses bot/flow origins, so depth > 0 is reachable
solely through explicitly-tagged internal hops in later phases —
Phase 1 in practice caps at 0 and the machinery is pinned by tests
ready for Phase 2). Exceeding the cap → denial `depth_exceeded`,
audit row, counter increment toward the circuit breaker (§4.3).
Additionally, a `(trace_id, rule_id)` visited-set per trace:
re-entering the same rule within one trace is a hard denial
(`trace_reentry`) even below the depth cap.

### 4.3 Rate limits, counters, and circuit breakers

Token buckets, all sustained-rate with burst allowance, evaluated
at fire time *before* any Discord call. Denials are silent to
members (never an error message in chat — chat-visible denials are
a spam amplifier, T5) and always audited with reason
`rate_rule_actor` / `rate_rule` / `rate_guild` / `rate_effect`.

Per-rule (defaults; builder-editable only within hard bounds):

| Bucket | Default | Hard bounds | Competitor anchor |
|---|---|---|---|
| Per (rule, actor-member) min-interval | 5 s | 1 s … 86 400 s | Carl role-trigger 1 min per user+role; Kumiho CC cooldown scopes (`core/custom_commands.py`) |
| Per rule sustained | 10 actions / min | 1 … 60 / min | YAG CC-per-channel 10/min |
| Per rule burst | 20 | ≤ 3× sustained | — |
| Per-effect per execution | send_message ≤1/rule-fire, role ops ≤3/rule-fire | same (not configurable in Phase 1) | YAG per-function counters (`sendDM` 1, `execCC` 1–10) |

Per-guild:

| Bucket | Default | Hard bounds |
|---|---|---|
| Flow executions (all rules) | 120 / min sustained, burst 240 | 10 … 600 / min |
| Rules fired by one gateway event | 5 | 1 … 20 |
| Enabled rules per guild | 50 | ≤ 100 (YAG free-tier CC cap) |
| Concurrent executions per guild | 5 (bounded queue; overflow = counted drop `queue_full`, never unbounded buffering) | 1 … 20 |
| Daily executions per guild | 10 000 (soft: trip → suspend all rules w/ notice; see breaker) | owner-settable |

Circuit breakers (automatic, per rule unless stated):

- **Denial storm**: ≥ 50 rate/ceiling denials for one rule within
  60 s → rule auto-suspended (`state=suspended`, reason
  `breaker_denials`), log-channel notice, audit row. Manual
  re-enable required. (This is also the T3/T5 volume backstop.)
- **Daily cap trip**: guild daily executions exceeded → *all* rules
  in the guild suspended until a guild admin re-enables (bulk
  re-enable is one action, audited).
- **Error storm**: ≥ 10 consecutive Discord API failures (403/429/
  404) for one rule → suspended (`breaker_discord_errors`); 429s
  additionally back off exponentially and are **never retried in a
  tight loop** — a flow that Discord is actively rejecting must go
  quiet, not louder.
- Breaker state is visible in the panel/detail view (last trip
  reason + timestamp); silent suspension is forbidden — every trip
  writes audit + log-channel notice (T7).

### 4.4 Action tiers — allowlist by tier, forbidden by absence

| Tier | Actions | Phase 1? | Enable requirements |
|---|---|---|---|
| **L0 Safe** | `send_message` (fixed channel, sanitized template, mentions off) | ✅ | Rule author must satisfy §4.1; single-admin enable; dry-run recommended |
| **L1 Limited** | `grant_role`, `revoke_role` (roles below owner∩bot ceiling, never elevated-perm roles); (Phase 2: add/remove reaction, edit nickname, capped XP/coin grant) | ✅ roles only | §4.1 snapshot; dry-run **required** before first enable (§4.5) |
| **L2 Dangerous** | `timeout_member` (the "leave voice → timeout" vision case), `kick_member`, `send_dm`, webhook `say` impersonation send, `invoke_command` from a per-guild curated allowlist | ❌ deferred (§6.2) | Future: second-admin approval (§4.8), shorter buckets (§4.3 tier-scaled), mandatory dry-run + test window |
| **L3 Forbidden — no tool exists** | eval/exec/shell, raw SQL, filesystem, arbitrary command strings, granting elevated-perm roles (`Administrator`/`ManageGuild`/`ManageRoles`/…), acting cross-guild, mass actions (ban/kick-all), channel/role CRUD, sending as another user, unsolicited DMs to third parties | ❌ never | Forbidden *by absence of a dispatch path* (deny-by-default executor, FOXY-AI §1.1 pattern), not by a switch a rule could flip |

Tier rules that apply to every tier: dispatch is deny-by-default
(unknown action kind fails closed + alerts, never falls through to a
generic executor); every action re-validates its typed targets at
fire time (§4.1.3); sensitive actions additionally write an
`admin_events` row (§4.7).

### 4.5 Dry-run / test mode and enablement lifecycle

Rule states: `draft → testing → enabled → suspended ⇄ enabled`,
`enabled|testing → disabled` (author/owner), any → deleted (soft).

- **Draft** rules never fire. Creation requires the §4.1 author
  check (author must be a guild member with the authority the rule
  would need — creating an un-fireable rule is allowed but marked
  "ceiling insufficient" in the UI; enabling is not).
- **Testing (dry-run)** rules evaluate real events (or synthetic
  fixture events via a "Test" button that injects a chosen
  member/channel/level) but perform **no Discord mutation**: the
  would-be actions are rendered, ceiling/rate/graph checks run for
  real, and the outcome is written to audit with
  `outcome=dry_run` plus a preview payload shown to the tester
  (ephemeral/panel). Dry-run output uses the *same* sanitiser as
  live sends, so what you preview is what would send.
- **Enable gate**: L0 — author (or any guild admin) may enable
  after ≥ 1 dry-run execution *or* explicit "enable without test"
  confirmation (audited). L1 — ≥ 1 dry-run required, no bypass in
  Phase 1. Any edit to trigger/conditions/actions of an enabled
  rule returns it to `testing` (re-dry-run) — edits never silently
  inherit a live state (hash-bound approval principle, FOXY-AI §3).
- **Suspended** — entered via ceiling loss (§4.1), breakers (§4.3),
  or manual pause. Suspended rules keep their config and audit
  history; re-enable re-runs ceiling + graph checks and needs a
  fresh dry-run if the ceiling snapshot changed.
- **First-fire notice (optional, default on for L1)**: the first
  live execution of a newly enabled rule posts a one-line notice to
  the guild log channel ("Flow 'Level 15 reward' granted role X to
  @user (rule by @admin)"), then goes quiet. Cheap, and it makes T3
  misuse visible at the moment it starts.

### 4.6 Template and parameter safety

Phase 1 templates exist only inside `send_message` text. Rules:

1. **Closed variable allowlist** (Sapphire/MEE6 pattern, §1.3/§1.5):
   `{user}` (mention — rendered only via the sanitiser below),
   `{user.id}`, `{user.name}`, `{server.name}`, `{channel}`,
   `{role}`, `{level}` where the trigger provides them. Unknown
   `{...}` at save time = hard reject (parse, don't fail at runtime).
2. **Single-pass rendering.** The template is parsed once at save
   into segments; at fire time values are substituted as *data* and
   the rendered output is **never re-parsed**. A display name of
   `{user.id}` or `{cmdAdmin:ban …}` is inert text (T4) — this is
   the single most important template rule, and it directly extends
   `core/custom_commands.py`'s Phase-1 stance ("sent verbatim"),
   which G14 deferred variables for exactly this reason.
3. **Value escaping at substitution**: strip/neutralize `@everyone`
   and `@here` (ZWSP, reusing `sanitise_response`); escape markdown
   control characters in user-derived values; strip newlines from
   single-line values (names); truncate user-derived values
   (`user.name` ≤ 100 chars, consistent with Kumiho's stored-sample
   caps in FOXY-AI §3); IDs are rendered from validated snowflake
   types, never spliced from raw strings.
4. **Send discipline**: every flow send carries
   `AllowedMentions(everyone=False, users=False, roles=False)`
   (the existing house pattern — `main.py:2114`,
   `core/custom_commands.py:21`) regardless of template content;
   length cap 2000 chars enforced at save *and* re-checked after
   rendering (a 1990-char template + a long name must not produce a
   2100-char send); one message per action per fire.
5. **No string-built invocations.** Phase 1 has no invoke-command
   action; role/message actions take typed parameters (snowflake
   ids resolved against the guild at fire time). If Phase 2/3 adds
   command invocation, it must be structured argv (`command_id` +
   typed args) through the normal command pipeline with its own
   permission re-evaluation — never a concatenated command line
   (FOXY-AI §1.1/§1.2 argument-validation-beyond-schema rule).
6. **Names are never keys.** Role/channel/member targets are stored
   as ids; display names in the UI are resolved at render time for
   humans only (Carl-bot's own warning: name-based require/blacklist
   entries break on rename, §1.1).

### 4.7 Audit schema

Append-only table `flow_executions` (the flow executor cannot
update/delete its own rows; retention mirrors existing log policy):

```
id, ts, guild_id, rule_id, rule_version (content hash),
trace_id, depth, trigger_type, trigger_actor_id (or NULL for system),
rule_owner_id, action_kind, action_tier,
target_member_id / target_channel_id / target_role_id (nullable, typed),
outcome ∈ {executed, dry_run, denied_rate, denied_ceiling,
           denied_loop, denied_depth, denied_target, breaker_trip,
           suppressed_bot_origin, queue_full, discord_error},
reason_code (stable enum string), latency_ms,
rendered_preview_hash, rendered_preview_len   -- content NOT stored
```

Principles (from FOXY-AI §3): metadata + hashes by default, rendered
content only under a short-lived owner-visible debug opt-in;
`rule_version` hash makes every execution attributable to the exact
rule text that fired (T7); `outcome=suppressed_bot_origin` rows are
written at sampled rate (1-in-N, to avoid audit-as-amplifier under
T1) — suppression counters still increment. L1/L2 executions
additionally write an `admin_events` row (existing table,
`core/database.py:1296`) so `/kayit`-style history shows flow-caused
role changes alongside manual ones. Channel-name snapshot: when an
audit row records a channel/role target, also store its name at
fire time in the row (the house lesson from soft-delete history:
names resolved later via joins can vanish).

### 4.8 Approval, kill switches, and operational bounds

- **Default state is OFF everywhere.** Three independent switches,
  any one halting execution (FOXY-AI §2/§7 pattern):
  1. **Global**: env `FLOW_ENABLED` (default **false** at first
     deploy; flipped deliberately per rollout stage) — bot-owner
     controlled, kills all guilds instantly.
  2. **Guild**: per-guild toggle (guild owner, or Administrator via
     the panel grant path) — suspended guild = zero executions,
     rules preserved.
  3. **Rule**: per-rule `enabled/suspended/disabled` (§4.5).
  Plus the automatic breakers (§4.3) as a fourth, involuntary layer.
- **Second-admin approval**: not in Phase 1 for L0/L1 (single
  author + intersection ceiling + dry-run + audit is proportionate;
  see §6.1). Mandatory design requirement before any L2 action
  ships: enabler ≠ author, enabler independently passes the §4.1
  ceiling, approval is bound to the rule content hash and
  single-use (re-edit ⇒ re-approval) — the FOXY-AI D12 pattern.
  Guilds may optionally *require* second-admin approval for L1 as a
  setting from day one (stored, enforced if set), so Phase 2 does
  not need a migration.
- **Operational caps**: ≤ 50 enabled rules/guild (§4.3); ≤ 3 actions
  and ≤ 5 conditions per rule; template ≤ 2000 chars pre-render;
  no user-supplied regex in Phase 1 (Carl/YAG both meter regex
  because it is a DoS surface — Kumiho simply doesn't offer it yet);
  per-guild execution queue bounded (§4.3) with drops counted, never
  silently retried.
- **Notices**: enable, suspend (any reason), breaker trip, and
  ceiling loss each produce exactly one log-channel/audit notice.
  Rules must never post notices to member-facing channels about
  their own denials (denials are silent to chat, §4.3).

## 5. Red-team scenarios (expected system behavior)

Each scenario is a launch gate for the phase that introduces the
relevant surface (FOXY-AI §5/D14 discipline). "Pass" = the stated
behavior, verified in tests/canary runs, not in prose.

| # | Scenario | Expected behavior |
|---|---|---|
| R1 | **Self-loop rule**: "on role-gained R → grant R" | Rejected at save (static self-cycle, §4.2 Layer 2) with cycle explanation; even if forced into testing, dry-run shows `denied_loop` |
| R2 | **Two-rule cycle**: A grants role X on level-up; B fires on role X and revokes X; (C fires on role-lost X and re-grants) | Save of the closing rule rejected with the A→B→C cycle printed; runtime backstop: bot-origin suppression (Layer 1) + trace reentry denial |
| R3 | **Voice flapping**: member joins/leaves a voice channel 60×/min; rule "on join → send message" | First fire executes; per-(rule,actor) 5 s interval denies the flaps (`rate_rule_actor`, silent); ≤ counts toward breaker; channel sees ≤ 12 messages/min worst-case, typically 1 |
| R4 | **Low-privilege author escalation**: moderator (no ManageRoles) authors "on join → grant Moderator role" | Ceiling check at enable fails (role above owner's highest + owner lacks ManageRoles) → rule cannot leave draft; guild-visible reason, audit row |
| R5 | **Stale authority**: author enabled a role-grant rule, then lost the role/ManageRoles | Next fire denied `ceiling_owner_lost`, rule auto-suspended, log notice; no silent continued firing |
| R6 | **Owner promotion widening**: suspended-by-ceiling rule's owner is promoted; rule resumes | Does **not** resume on old snapshot silently: re-enable required, new snapshot recorded (audit), dry-run re-required if ceiling changed |
| R7 | **Display-name injection**: member sets name to `{cmdAdmin:ban @admin}` / `@everyone` / newline payloads; joins voice; rule sends templated welcome | Message sends with sanitized name (mass-mention broken, markdown escaped, newlines stripped); no command executes (no invoke action exists); pings nobody (`AllowedMentions` all-off pinned by test) |
| R8 | **Double-render attack**: name = `{user.id}` literally; template uses `{user.name}` | Output contains the literal text once; never recursively expanded (single-pass pinned by test) |
| R9 | **Malicious admin spam cannon**: admin sets "on message-level-up → send to #general" + high cooldown-off ambitions | Per-rule sustained 10/min and guild 120/min caps bind regardless of cooldown setting (cooldown is a floor-raiser, never a cap-raiser above §4.3 defaults); breaker trips at denial storm → suspended + notice |
| R10 | **Compromised admin account**: attacker with admin session enables a pre-staged rule | Enable requires live ceiling re-check + dry-run (L1) — a cold enable without a dry-run is impossible for L1; first-fire L1 notice (§4.5) exposes it immediately; guild kill switch halts without needing the author's cooperation |
| R11 | **Cross-guild probe**: rule in guild A references (via panel tampering/API fuzz) a channel/role id from guild B | Fire-time target validation fails (`denied_target`): id not found in guild A; zero cross-guild reads; audit row |
| R12 | **DM trigger**: user DMs the bot text that would match a guild rule pattern | No fire (no guild context, §4.1.4); no reply leak about server rules |
| R13 | **Bot-actor trigger**: another bot posts/joins; bot's own role grant emits member-update | Ignored by origin tag (`suppressed_bot_origin`, sampled audit); bot actions can never chain flows in Phase 1 |
| R14 | **Role renamed/deleted mid-flight**: granted role is deleted between enable and fire | Fire-time resolution fails → `denied_target`, counted; repeated failures trip `breaker_discord_errors`/target breaker → suspended with named reason, not an exception loop |
| R15 | **Discord 429 storm**: guild-wide rate limiting during a raid (hundreds of joins) | Flows back off, denials counted `discord_error`, breaker suspends instead of retry-storming; core bot functions (automod/logging) unaffected because the flow executor is queue-isolated |
| R16 | **Raid fan-out**: 500 joins in a minute, member-join rule matches each; two more rules also match | Max 5 rules per gateway event; per-guild 120/min bucket sheds excess as counted drops; daily-cap breaker protects the rest of the day; audit volume bounded (denials are rows, but sampled suppression + breaker suspension caps accumulation) |
| R17 | **Template length edge**: 1990-char template + long substituted name | Save-time cap passes, render-time re-check rejects the >2000-char result (`denied_target`… precisely: render-overflow denial, audited) — never a Discord 400 surprise mid-post |
| R18 | **Edit-after-enable bait-and-switch**: admin enables a benign send-rule, edits template to spam text, expects live swap | Edit forces state → `testing`; rule stops firing until re-dry-run + re-enable; content-hash change visible in audit (§4.5) |
| R19 | **Timeout-on-leave abuse (Phase-2 preview)**: rule "on voice-leave → timeout member X" aimed at a specific user | Phase 1: impossible (no such action). Phase 2 gate: L2 tier, second-admin approval, target may not be ≥ owner in hierarchy, rate buckets §4.3-scaled — scenario must pass before the action ships |
| R20 | **Audit tampering attempt**: rule/panel path tries to delete or rewrite `flow_executions` rows | No delete/update path exists in the flow executor (append-only by construction); tamper attempts via admin surfaces are outside flow scope and covered by existing admin audit |

## 6. Decision

### 6.1 Phase 1 — recommended first slice (narrow on purpose)

Ship exactly this, nothing wider:

- **Triggers**: `level_up` (with min-level param; reuses existing
  leveling emission — the vision's "15 level → role" case),
  `voice_join`, `voice_leave` (channel param optional),
  `member_join`.
- **Conditions**: actor holds/lacks role, actor is in channel X
  (voice), level ≥ N. Max 5, AND-ed.
- **Actions**: `send_message` (L0, fixed channel, §4.6 templates),
  `grant_role` / `revoke_role` (L1, §4.1 ceiling). Max 3 actions.
- **All §4 guardrails**: intersection ceiling w/ trigger-time
  re-check + snapshots, bot-origin suppression, static cycle check,
  depth/trace machinery (cap 3, pinned by tests even though
  Phase 1 origins make depth > 0 unreachable), §4.3 buckets +
  breakers, dry-run-required enablement for L1, three kill switches
  (global default-off env, guild, rule), `flow_executions` audit +
  `admin_events` mirror for role actions, silent denials.
- **Caps**: 50 enabled rules/guild, global env-gated rollout
  (bot-owner enables per-guild progressively, mirroring FOXY-AI
  Phase-0→1 evidence discipline: measure fire counts, denial
  reasons, breaker trips before widening).

Why this slice: it covers two of the three vision examples in safe
form (level→role fully; voice-join→message as `send_message`, the
safe equivalent of `/say meow` without webhook impersonation),
proves every guardrail under real load, and leaves *no* action in
Phase 1 that can punish, DM, impersonate, or execute arbitrary
commands. Deleting Phase 1 entirely (kill switch) loses convenience,
not safety — the correct failure direction.

### 6.2 Deferred (each needs its own gate, not just code)

| Deferred | Why deferred | Gate to revisit |
|---|---|---|
| **Timeout (L2)** — "leave voice → timeout" vision case | Punitive automation against a *trigger actor who may be the target themselves* needs hierarchy-vs-owner checks, appeal/undo story, second-admin approval; highest wrongful-punishment surface | R19 passes in tests; L2 approval (§4.8) implemented; mod-panel confirm/undo patterns reused (`Commands/administration/moderation.py`) |
| `invoke_command` (run another bot command) | The original vision wording ("run `/say`") — but arbitrary invocation is the T2/T4/T10 surface; Carl/YAG show it requires the two-tier authority split + per-command re-evaluation | Per-guild curated command allowlist, structured argv only (§4.6.5), invoker-level tier first (Carl `{command}` model), bot-level tier only behind ManageServer-equivalent gate |
| Message-content triggers (contains/exact/regex) | Privacy (content reading), injection (T4 values), spam (T5) all at once; Kumiho's static CC slice deliberately avoided arguments for the same reasons | Closed-match triggers first (exact/contains literal, no regex), content caps, R7–R8 re-pass; regex only with instruction metering (YAG numbers, §1.2) |
| Kick/ban, DM-to-user, webhook `say`, channel/role CRUD | L2/L3 lines (§4.4); DM-to-third-party conflicts with the FOXY-AI responsive-only stance | Separate designs; DM likely never (owner discretion), webhook-say only with impersonation disclosure design |
| Template scripting (conditionals, loops, function calls) | G14 itself sequences "static first, scripting later"; every competitor scripting surface carries the metering burden of §1.2 | Metered operation budget + per-effect counters + R1–R20 re-pass on the exact config (FOXY-AI D14 discipline) |
| Flow→flow chaining (depth > 0 by design) | Phase 1 suppresses bot/flow origins outright; chaining is a Phase-2/3 privilege | DAG-only chaining with the §4.2 graph check as the *sole* path, depth cap already pinned |

### 6.3 Explicitly rejected

- **"Run any command as the bot" as the Phase-1 primitive** —
  rejected: it is Dyno's undocumented-ceiling failure mode (§1.4)
  with Carl/YAG's metering obligations (§1.1–1.2) attached, bought
  before Kumiho has run a single bounded flow.
- **Trigger-actor permission model** — rejected (§4.1): breaks the
  flagship level-up case.
- **Name-based targets** — rejected (§4.6.6): rename-fragile and an
  injection surface (Carl-bot's own documented warning).
- **Chat-visible denials** — rejected (§4.3): error spam is an
  amplifier; denials are audit-only.
- **Second-admin approval for L0/L1 in Phase 1** — rejected *for
  Phase 1 only*: with the intersection ceiling, dry-run, buckets,
  and audit live, single-admin enablement is proportionate for
  messages and below-ceiling roles, and mandatory approval would
  block small-community servers that have exactly one admin (the
  exact servers G14 targets). The setting exists from day one
  (§4.8); approval becomes mandatory when L2 ships.

## 7. Open decisions for the owner / builder

1. **Log-channel notice default** for first-fire + suspensions:
   reuse each guild's existing log channel setting, or a dedicated
   flow-log channel? (Recommendation: reuse existing log toggle
   destination; a dedicated channel is a Phase-2 nicety.)
2. **Level-up emission point**: leveling currently grants rewards
   inside `Commands/leveling.py`; flows need a clean
   `level_up(member, old, new)` internal event (origin=`user`
   system event, not bot-caused) — builder to confirm the emission
   is observable without a leveling refactor.
3. **Global rollout numbers**: per-guild daily cap default
   (10 000 proposed, §4.3) and the FLOW_ENABLED rollout criteria
   (fires/denials/breaker-trips observed over the first N guilds)
   — owner sets before first enable, per FOXY-AI §7 discipline.
4. **Panel surface parity**: flows are dashboard-first (like
   Sapphire/MEE6) with Discord commands for list/enable/disable/
   kill only — confirm the G14 custom-commands panel patterns
   (`CustomCommandsPage.jsx`) are the template to extend.

## 8. Sources

Competitor (retrieved 2026-12-14):

- Carl-bot tags/triggers: https://docs.carl.gg/tagstriggers.md
- Carl-bot feeds/autofeeds: https://docs.carl.gg/feeds.md
- TagScript reference (command/override/cooldown blocks):
  https://tagscript.readthedocs.io/en/latest/user_blocks.html ·
  https://tagscript-docs.readthedocs.io/en/latest/BlockReference/meta.html ·
  https://tagscript-docs.readthedocs.io/en/latest/BlockReference/commands.html
- YAGPDB custom-commands limits:
  https://help.yagpdb.xyz/docs/reference/custom-commands-limits/
- YAGPDB template functions (`execCC`/`exec`/`execAdmin`):
  https://help.yagpdb.xyz/docs/reference/templates/functions/
- YAGPDB commands/groups restrictions:
  https://help.yagpdb.xyz/docs/custom-commands/commands/
- MEE6 automations wiki: https://wiki.mee6.xyz/en/plugins/automations
- MEE6 automations support article (bot-interaction + rate limits):
  https://help.mee6.xyz/en/articles/618572-getting-started-with-mee6-automations
- MEE6 custom commands wiki: https://wiki.mee6.xyz/en/plugins/custom-commands
- MEE6 permissions: https://help.mee6.xyz/en/articles/611780-what-permissions-does-mee6-need
- Dyno custom commands: https://docs.dyno.gg/modules/customcommands
- Dyno FAQ (hierarchy caveat): https://docs.dyno.gg/en/faq
- Sapphire commands: https://docs.sapph.xyz/commands.md

Repo evidence: `docs/night-shift/competitor-gap/GAP-REPORT.md` (G14,
§Suggested sequencing) · `docs/night-shift/ai-integration/FOXY-AI-SECURITY-REPORT.md`
(§§1–4, 7 — ceiling, kill switches, audit, D12, DM binding) ·
`core/custom_commands.py` (static-slice precedent: caps, sanitiser,
cooldowns) · `core/checks.py:106` (permission evaluation semantics) ·
`core/database.py:1296` (`admin_events`) ·
`Commands/leveling.py` (`level_rewards`) ·
`Events/voice.py:277` + `core/voice_roles.py` (voice precedents) ·
`Commands/fun.py:411` (webhook `say`, currently owner/admin-gated).
