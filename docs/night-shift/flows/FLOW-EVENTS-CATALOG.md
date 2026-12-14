# FLOW-RES-2 — Event / Action / Condition catalog (code-grounded)

- Role: research catalog for the flows feature ("when X happens, run Y"),
  companion to FLOW-RES-1 (security research). This document inventories
  **only what the current code can actually emit or execute**; anything
  without a trigger site today is marked **NEEDS-EMISSION** and is never
  presented as available. Design-only — no code here.
- Base: local `main` merged first (`git merge main`, fast-forward to
  `90a7df2`). Every row cites `file:line` evidence verified against that
  tree. Line numbers are the evidence; if a citation and the prose ever
  disagree, the cited line wins.
- Requirement sources: GAP-REPORT G14 (custom commands / automations,
  `docs/night-shift/competitor-gap/GAP-REPORT.md:77`, deliberately below
  the line at `:139`, Batch-3 placement at `:197`) and the security
  pattern reference `docs/night-shift/ai-integration/FOXY-AI-SECURITY-REPORT.md`
  (authority ceiling = the caller, re-authorized per call, §2 line 153;
  never-accessible list §1.1; per-tool gates + hard caps §1.2).
- Owner vision (verbatim intent): admins make other commands run when
  conditions occur — "if someone hits level 15, give a role", "when
  someone joins voice, /say meow", "when they leave voice, timeout".
  Infinite loops, unauthorized code execution, and abuse are the main
  risks; security is the heart of the design. §5 builds the Phase-1
  slice directly from those three examples.

## How to read this catalog

- **Native** — a listener/handler exists today and the payload fields
  listed are in scope at the cited site.
- **Derived** — no event object exists, but the value is one numbered
  DB/state read at the trigger site (precedent cited). Derived fields
  may be used in conditions, but the flow engine must fetch them at
  evaluation time, never trust a stale snapshot carried in the event.
- **NEEDS-EMISSION** — the fact occurs in code but is never published
  anywhere a flow engine could subscribe. Listed in §4 with the exact
  emission point a later implementation card must add. **These are not
  Phase-1 events unless their emission point is built first.**

---

## 0. Existing proto-flows (the design precedents already in tree)

Kumiho already contains at least ten narrow "condition → action"
mechanisms. The flows feature is a generalization of these, and every
safety pattern in §3/§6 is copied from one of them — nothing needs to
be invented from scratch.

| # | Precedent mechanism | Condition (trigger) | Action | Evidence |
|---|---|---|---|---|
| P1 | Level role rewards | exact level reached inside `add_xp` | `member.add_roles(reward)`; role-vs-bot hierarchy rejected at config time | grant `Commands/leveling.py:890`; config reject `:1099` |
| P2 | Voice roles (GAP G13) | voice join / leave / switch on a mapped channel | grant/remove exactly the roles this feature granted (provenance rule) | grant `Events/voice.py:304`, removal `:336`, switch `:365`; decisions `core/voice_roles.py:23` |
| P3 | Invite achievement roles | counted invite total crosses a threshold | grant permanent role to the *inviter* | `Events/invites.py:59` (record+grant), `core/invites.py:18` |
| P4 | Rep threshold roles (GAP G20) | rep total meets `min_rep` | grant role; hierarchy-checked | `core/rep.py:99`; grant `Commands/reputation.py:167` |
| P5 | Activity roles (GAP G17) | hourly sweep: message activity inside a window | grant desired role / expire undesired role (provenance-recorded) | sweep `Commands/analytics.py:320`, grant `:430`, expire `:397` |
| P6 | AutoMod punishments + ladder (GAP G4R) | per-rule violation counter hits an exact count | delete + warn/timeout/kick per ladder step | decision `Commands/automod.py:280`, execution `:393` |
| P7 | Anti-nuke panic lock (GAP-B2) | ≥threshold dangerous audit actions inside a window | lock guild (stop bot mod actions or strip admin role) | kinds `core/anti_nuke.py:50`, thresholds `:63`, lock `:493`, tracker `Events/moderation_events.py:57` |
| P8 | Join gate (GAP-2) | account age / avatar / name pattern / join-spike window | hold role, kick, or verify-hold | decisions `core/join_gate.py:213`, spike tracker `:309`, applied `Events/members.py:699` |
| P9 | Static custom commands (GAP G14) | `f.<trigger>` message, role gate + cooldown | bot sends fixed text/embed, mention-sanitized | hook `main.py:2027`, rules `core/custom_commands.py:1` |
| P10 | Ticket reminders / auto-close (GAP G9R) | ticket open longer than N hours / inactive M hours | reminder message, then close + transcript | loop `Commands/tickets.py:1326`, autoclose `:1510` |
| P11 | Starboard | ⭐ count reaches threshold | post/update a starboard embed | listener `Commands/starboard.py:271`, sync `:299` |
| P12 | Role-menu auto-role | member joins (guild auto-role configured) | grant auto-role, hierarchy-checked | `Commands/role_menus.py:394` (listener), grant `:355` |

**Patterns to inherit, not reinvent:** Discord-free pure decision
modules (`core/custom_commands.py`, `core/voice_roles.py`,
`core/join_gate.py`, `core/rep.py` — decisions take plain ids/values
and are pinned by tests without a gateway); provenance recording for
role grants (P2/P5: never remove a role another system granted);
hierarchy checks against the bot's top role at *config time* and at
*fire time* (P1/P2/P4); fail-closed on missing data (P8-style peek
failures are the documented exception because they only gate a
welcome, not a punishment — flows must fail **closed** for write
actions, §6); fixed-window counters (P6/P7/P8); per-(guild,user)
rate gates with suppressed-count notes (`Events/messages.py` and
`Events/members.py` log gates).

---

## 1. Event catalog

### 1A. Discord gateway events (Native — listener exists today)

Payload column lists what is *in scope at the cited site*, split into
**carried** (on the event object) vs **derived** (one extra read).

| Event id | Trigger site (evidence) | Carried payload | Derived-at-evaluation fields |
|---|---|---|---|
| `message_created` | `main.py:2009` `on_message` (bot path, DM+guild); consumers: leveling `Commands/leveling.py:918`, analytics counter `Commands/analytics.py:296`, automod `Commands/automod.py:464`, economy (message-XP/earn path) `Commands/economy.py:708`, rep `Commands/reputation.py:286` | `author.id`, `author.bot`, `guild.id` (may be None in DM), `channel.id/type`, `message.id`, `content` (see §3 limits), `created_at`, mention/attachment counts | member's level/XP, message-count total, wallet, held roles |
| `message_edited` | `Events/messages.py:275`; automod re-check `Commands/automod.py:198` | `before.content`, `after.content`, same author/channel ids; log layer caps stored content (1000 chars) at `Events/messages.py:170-346` region | — (content conditions: §3 restrictions apply) |
| `message_deleted` | `Events/messages.py:170` | `author.id`, `channel.id`, `message.id`, capped content sample | whether a moderator deleted it (audit lookup already done at site) |
| `bulk_messages_deleted` | `Events/messages.py:346` | list of deleted messages (count, channel, per-message author/content samples capped at 120 chars / 5 samples) | deleter via audit log |
| `voice_joined` | `Events/voice.py:291` (branch inside `on_voice_state_update:277`) | `member.id`, `guild.id`, `after.channel.id`, `after.{mute,deaf,self_mute,self_deaf,stream,video,afk}` | channel member count, held roles, is-private-voice-room (`Commands/private_voice.py:802` listener), mapped voice-role (P2) |
| `voice_left` | `Events/voice.py:315` | `member.id`, `before.channel.id`, session **duration** computed at site (`:333` text includes it), before-state flags | duration is carried only inside the log text today — a flow event must lift it to a numeric field (trivial emission refactor, §4) |
| `voice_switched` | `Events/voice.py:347` | `before.channel.id`, `after.channel.id`, member/guild ids | both channels' member counts |
| `member_joined` | **Four** listeners: join-gate+saved-role restore `Events/members.py:699`, invite attribution `Events/invites.py:123`, welcome/onboarding `Events/onboarding.py:155`, auto-role `Commands/role_menus.py:394` | `member.id`, `guild.id`, `member.created_at` (account age), avatar presence, `member.bot` | pending/not-yet-restored roles are *not* visible until restore runs; invite used (`Events/invites.py:140` uses-diff) |
| `member_left` | `Events/members.py:294` | `member.id`, `guild.id`, roles held at leave (saved at site `:340`) | kick-vs-leave is **derived**: manual-kick audit lookup at site (`:295`) |
| `member_nick_changed` | `Events/members.py:755` (diff branch) | `before`/`after` nick values | — |
| `member_avatar_changed` | `Events/members.py:755` (diff branch) | before/after avatar URLs | — |
| `role_added` / `role_removed` | `Events/members.py:755` role diff (`:767`); one coalesced summary, per-role DB rows written per role | `member.id`, `guild.id`, added/removed role ids+names, **audit actor** (non-bot actor resolved at site; bot-actor changes suppressed in the Discord layer but DB rows still written) | actor==bot flag is essential for loop suppression (§6) |
| `member_banned` / `member_unbanned` | `Events/members.py:974` / `:999` (audit-resolved, non-bot actor only) | `guild.id`, `user.id`, audit actor + reason | — |
| `audit_mod_action` (kick/ban/unban/timeout/role by a human) | `Events/moderation_events.py:109` (`on_audit_log_entry_create`; bot's own entries skipped at `:114`) | `entry.action`, actor, target, reason | timeout direction (applied vs removed) — see NEEDS-EMISSION E6 |
| `dangerous_audit_action` (ban/kick/role/channel_delete subset) | `Events/moderation_events.py:119` map feeding the anti-nuke tracker `:57` | `kind`, actor id, guild id, timestamp | count of kind inside window (tracker state, P7) |
| `panic_locked` / `panic_unlocked` | lock `core/anti_nuke.py:493`, unlock `:529`; manual surfaces `Commands/antinuke.py:217` / `:254`; automatic surface `Events/moderation_events.py:98` | `guild.id`, settings snapshot (mode, window, thresholds), `locked_by` | `is_locked` re-check `core/anti_nuke.py:363` |
| `channel_created` / `channel_deleted` / `channel_updated` | `Events/server.py:96` / `:121` / `:151` | channel id, type, name; before/after for update | — |
| `role_created` / `role_deleted` | `Events/server.py:195` / `:214` | role id, name, position, permissions | role *update* (permission edits) — **NEEDS-EMISSION E5**: no `on_guild_role_update` listener exists anywhere (grep-verified absence) |
| `guild_updated` / `emojis_updated` | `Events/server.py:232` / `:262` | before/after guild / emoji sets | — |
| `thread_created` / `thread_deleted` / `thread_archived`(+unarchived) | `Events/server.py:372` / `:376` / `:380` | thread id, parent id, owner id, name, archived flags | — |
| `application_accepted` / `application_rejected` | `Events/applications.py:51` forum-tag diff; accept keywords at `:66` | thread id/name, forum parent, `owner_id`, matched tag name | — (tag matching is substring-on-name in code; a flow event should carry the *decided* outcome, not re-derive it) |
| `invite_created` / `invite_deleted` | `Events/invites.py:107` / `:115` | code, inviter id, channel id, uses at observation | — |
| `invite_used` | `Events/invites.py:123` join listener, uses-diff `:140` | `member.id` (invitee), inviter, code, `uses` after increment | inviter's counted total (DB, `core/invites.py:18` read path) |
| `reaction_added` / `reaction_removed` (generic) | **Per-consumer raw listeners only**: starboard `Commands/starboard.py:271`, suggestion votes `Commands/suggestions.py:643`. There is no general reaction bus | `payload.user_id`, `message_id`, `channel_id`, `guild_id`, emoji | message author/content (fetch required, as starboard does) — Phase-2 candidate, §5 |
| `member_went_offline` | presence listener `Events/offline_forms.py:65` (status-transition branch) | `member.id`, `guild.id`, before/after status | only offline-transition is consumed today; online/idle/dnd transitions are in scope on the same object but unused |

### 1B. Bot-internal domain events

These are the events flows most admins actually want. "Native" here
means the *fact* is decided at the cited site today (usually inside a
command or loop) — a flow engine still needs the §6 emission fan-out,
but no new detection logic.

| Event id | Trigger site (evidence) | Carried payload | Derived-at-evaluation fields |
|---|---|---|---|
| `level_up` | `Commands/leveling.py:839` inside `add_xp:797` (increment is exactly +1 per grant; multi-level overflow is not looped) | `member.id`, `guild.id`, `new_level` (`:839`), leftover XP, source flags `is_voice`/`voice_minutes` (`:797`) | **threshold crossing** (`new_level >= 15`) is a *condition* on this event (§3) — today the reward lookup at `:890` is exact-match only, so `>=` semantics are new condition logic, not new detection |
| `xp_gained` | same site, `Commands/leveling.py:797` (post-multiplier amount computed `:807`) | member/guild, amount after role multipliers, is_voice | level before/after around the grant |
| `voice_xp_session_ended` | `Commands/leveling.py:943` eligibility listener; session end `:971`/`:985`, hourly sync `:973` | member/guild, `duration_mins` | — |
| `message_xp_cooldown_passed` | `Commands/leveling.py:918` (60s per-user XP gate `:930`) | member/guild/channel | the *counted* message total lives in analytics (`Commands/analytics.py:296`), not here — two different counters, do not conflate |
| `rep_given` | `Commands/reputation.py:286` listener; decision rules `core/rep.py:1` (daily limit 5/24h, same-pair 24h) | giver id, target id, guild id | target's new total; threshold crossing via `core/rep.py:99` |
| `rep_threshold_crossed` | grant site `Commands/reputation.py:167` (earned-role computation `:124`) | target id, total, granted role ids | — |
| `invite_threshold_crossed` | `core/invites.py:18` grant loop (counted join only — first-join anti-abuse at `Events/invites.py:59`) | inviter id, new counted total, granted role ids | — (note: subject is the *inviter*, not the joiner — target binding must support a non-event-user subject, §2) |
| `activity_role_due` / `activity_role_expired` | hourly sweep `Commands/analytics.py:320`; grant `:430`, expire `:397`; window rule `core/analytics.py:8` | member/guild, desired role id, message counts in window | sweep is periodic, not instantaneous — flow conditions on "inactive 30d" inherit up-to-1h staleness |
| `ticket_created` | `Commands/tickets.py:528` channel create; row insert `:541`; log `:547` | `ticket_id`, guild, channel id, owner id, category, reason text (user-entered) | — |
| `ticket_claimed` | `Commands/tickets.py:705`; row update `:772` | ticket id, claimer id, owner id, channel id | — |
| `ticket_closed` | manual confirm path `Commands/tickets.py:861` (status write `:929`); log `:963` | ticket id, owner id, closer id, channel id | — |
| `ticket_auto_closed` | `Commands/tickets.py:1510` (10-minute-class loop body `:1326`, inactive decision `:1506`) | ticket id, owner id, channel id, closer = system marker | last-activity epoch |
| `ticket_stale_reminder_due` | `Commands/tickets.py:1383` (`is_stale_ticket:180`) | ticket id, channel id, owner id | — |
| `giveaway_ended` | timer `Commands/giveaways.py:477` (10s loop) and manual end `:763`; core end `:500` | giveaway record: `message_id`, channel, guild, host, prize (text or coin amount), `winners[]` (`:573`), entrant count (`:557` region), `paid_winners` | winner member objects need guild resolution |
| `giveaway_prize_paid` | `Commands/giveaways.py:249` (`_pay_prize_once`, idempotent via `paid_winners`) | giveaway id, winner ids, amount/type | — |
| `poll_vote_cast` | `Commands/polls.py:441` handler; pure decision `cast_vote:172` (one vote per member, expiry rule); call `:475` | poll record id, `user.id`, `option_index`, guild/channel | running counts per option (`compute_counts:120`) — vote-count *thresholds* are Derived |
| `poll_closed` / `poll_cancelled` | finalize `Commands/polls.py:381`; 10s timer `:632`; early-end command `:758` | poll id, `winners_of` result (`:163`), counts+pcts (`compute_results:129`), cancelled flag | — |
| `suggestion_created` | `Commands/suggestions.py:452` insert (pending status) | suggestion id, author id, guild, text | — |
| `suggestion_vote_changed` | `Commands/suggestions.py:504` reaction handler; decision `core/suggestion_votes.py:41`; frozen once decided (`:553`) | suggestion id, voter id, choice, new tally | — |
| `suggestion_status_changed` | `Commands/suggestions.py:845` update path; status write `:896`; old status read `:888`; approve/deny/consider aliases `:958/:984/:1010` | suggestion id, **author id (subject)**, old→new status (`pending/approved/denied/considered`, map `:170`), decider, reason | frozen vote tally at decision time |
| `automod_hit` | every filter funnels to `Commands/automod.py:280` (ladder decision) → `:393` `_punish` | `rule_key` (antilink/antispam/antiprofanity/antizalgo/antimention/anticaps/antiduplicate), author, channel, message id, ladder `count` (`:290`), effective action+timeout minutes | content sample is capped in logs (1100/512-char class caps) — flow payloads must carry **no raw content** (§3) |
| `automod_exempt_would_hit` | `Commands/automod.py:197`-region transparency path (`_would_trigger_rule` after `:393` region; sampled 1/5min per (guild,user)) | rule key, author, channel | staff-exempt hits only — useful as a *signal* event, never as a punishment trigger for staff |
| `custom_command_triggered` | `main.py:2027` `_try_custom_command`, called from `main.py:2021` before `process_commands` | guild, channel, author, trigger word, record fields (role gate, cooldown seconds) | **denied** attempts (role/cooldown) are consumed silently at `:2093` region and today produce no observable — splitting success/denied is NEEDS-EMISSION E4 |
| `form_submitted` | modal submits `Commands/forms.py:283` (selection form) / `:639` (general form) | form id, guild, submitter id, channel | answers are user content — payload must carry ids only (§3) |
| `form_role_auto_approved` | `Commands/forms.py:771` (`add_roles` on auto-approve) | submitter id, role id, form id | — |
| `join_gate_blocked` / `join_gate_held` / `join_gate_released` | decision `core/join_gate.py:213`; applied `Events/members.py:699` (gate evaluated before restore/welcome); hold-role swap `:413` region; release `Commands/joingate.py:506` | member/guild ids, matched reasons (age/avatar/pattern/spike — `member_facts:460`), action taken | spike state (`JoinSpikeTracker:309`) |
| `starboard_threshold_reached` | `Commands/starboard.py:299` sync outcomes (`posted` token) | message id, channel, author, `star_count`, threshold | author needs fetch-resolution (message may be deleted by evaluation time) |
| `economy_payment` (`pay`) | `Commands/economy.py:2512` pay command (self-pay and bot-pay rejected at site) | payer, payee, amount | see NEEDS-EMISSION E1 for *all other* balance changes |
| `timer_expired` (generic) | loops: giveaways `Commands/giveaways.py:477`, polls `Commands/polls.py:632`, tickets `Commands/tickets.py:1326`, forms publish `Events/offline_forms.py:46`, restore snapshots `Commands/restore.py:176` | per-feature record (above) | There is **no generic scheduler**: each feature polls its own table. A cron/schedule flow trigger is NEEDS-EMISSION E7 |

### 1C. Events that do **not** exist (explicit negatives — do not design against these)

| Imagined event | Why it cannot be used today |
|---|---|
| `balance_changed` (unified) | Wallet mutations are direct SQL UPDATEs scattered across `Commands/economy.py` (daily `:1093`, work `:1152`, gamble sites, buy path `:646`), plus the shared helper `add_wallet:625`. No single emission point — **E1**. |
| `giveaway_entry_added` | Entry is a 🎉 reaction read *at end time* (`Commands/giveaways.py:532`); nobody observes entries as they happen — **E2**. |
| `member_timed_out` / `member_timeout_removed` (distinct, directed) | Timeout-only member updates are *deliberately silent* in the member listener (documented at `Events/members.py:755` docstring), and the audit listener maps `member_update`→"timeout" without direction (`Events/moderation_events.py:124` region). Direction is computable from `communication_disabled_until` before/after, but nothing emits it — **E6**. |
| `role_permissions_changed` | No `on_guild_role_update` listener exists (grep-verified) — **E5**. |
| `message_created` in DMs as a flow surface | `on_message` exists (`main.py:2009`), but the custom-command hook returns False without a guild (`main.py:2027` region) and leveling/analytics all require `message.guild`. DM flows would be a new, separately-gated surface — out of Phase 1. |
| `scheduled` / cron trigger | No scheduler abstraction exists; see `timer_expired` row — **E7**. |
| `command_executed` (generic audit bus) | `on_app_command_completion` exists at `main.py:1980` and `on_command_error:1774`, but nothing publishes a normalized "command X ran by user Y in guild Z" event. Derivable, but the shape must be defined by the implementation card — **E8** (Phase 2). |

---

## 2. Action catalog

Actions are **bot-service actions** (new internal operations), not
invocations of user commands. Rationale, with evidence: most existing
commands take a `ctx`/`interaction` (defer, followups, views, confirm
buttons — e.g. the moderation confirm gate `_is_confirmed`
`Commands/administration/moderation.py:261`, used by kick `:388`, ban
`:482`, purge `:909`) and several *require* an interactive user. A flow
engine has no interaction to confirm with, so it must call the same
leaf operations the commands call after confirmation — never synthesize
a fake `ctx`/`interaction`. Rows below name the existing command
surface (for permission/gate parity) and the leaf an implementation
card would call.

### Identity semantics (the ceiling model — read before the table)

Adopting the security report's rule *"authority ceiling = the caller;
every call re-authorized in bot code"* (`FOXY-AI-SECURITY-REPORT.md`
§2, line 153) with **caller = the rule creator**, frozen at rule
creation and re-checked at every firing:

1. **The actor is always the bot, acting for the rule.** No flow
   action ever runs "as" the event user. The event user is a *subject*
   or *target*, never an identity. (Counterexample proving the need:
   `pay` debits `ctx.author` — `Commands/economy.py:2512` — so running
   it "as the event user" would let any member make the bot spend
   *their* coins by triggering an event. Likewise prefix `say` talks
   *as another user* via webhook — `Commands/fun.py:411` — which is
   exactly impersonation; see the `say` row.)
2. **Creator ceiling:** creating a rule that uses action class *C*
   requires the creator to currently pass the same gate the manual
   command requires — for all write actions that is the `owner`
   default access of `core/checks.py:106` (`kumiho_check("owner")` =
   bot owner, guild owner, administrator, or holder of a role granted
   the command in `command_permissions`; role-list read at `:174`),
   **and** the per-command `command_permissions` row must still exist
   and be enabled at fire time (the same row `evaluate_kumiho_permissions`
   reads at `:141` region). A creator who loses the role/admin loses
   the rule's writes automatically (rule becomes inert, §6) — the
   ceiling is re-evaluated, never cached-trusted.
3. **Bot ceiling:** the bot's own guild permissions and role hierarchy
   are hard caps (precedents: `bot_has_permissions` decorators §2
   table; hierarchy decision `core/voice_roles.py:23`; config-time
   reject `Commands/leveling.py:1099`). A rule can never widen them.
4. **Target ceiling:** subjects/targets are resolved from the event
   (or a rule-configured member id) and validated as members of the
   *rule's* guild at fire time. Cross-guild ids are rejected
   (the security report's guild-binding rule, §1.2). Guild-owner and
   bot-owner targets are refused for punitive actions (parity with
   moderation self/owner guards; e.g. warn refuses self-target at
   `Commands/administration/moderation.py:1116` region).
5. **Audit identity:** every firing is logged as
   `(rule_id, creator_id, event_id, action, target_id, result)` —
   the flow analogue of `log_admin_event` rows the member/audit
   listeners already write (`Events/members.py:755` region,
   `Events/moderation_events.py:109` region). The bot is the Discord
   audit actor, so the rule id must be in the Discord reason string
   too (precedent: every internal grant passes a reason, e.g.
   `Commands/leveling.py:895`, `Events/voice.py:127`).

| Action id | Existing surface (permission parity) | Bot permission required | Parameters (config / event-bound) | Reversibility & risk |
|---|---|---|---|---|
| `send_message` | custom-command send `main.py:2027` (sanitizer + `AllowedMentions` at `:2118`); plain bot sends everywhere | Send Messages (+Embed Links for embed variant) in target channel | config: channel id (or "event channel"), text/template (§3 template limits), embed flag. event-bound: `{user}` mention only via escaped form | **Low, irreversible once read.** Must reuse the custom-command sanitizer: `@everyone/@here` broken, `AllowedMentions(everyone=False, users=False, roles=False)` (`main.py:2114`). This is the safe form of the owner's "/say meow" example — see `say_as_user` row. |
| `say_as_user` (webhook impersonation) | prefix `say` `Commands/fun.py:411`, slash `say:1363` — both `owner`-gated, webhook posts as the target's name+avatar (`:411` region) | Manage Webhooks | text, target user | **EXCLUDE from flows.** The security report lists "messages posted as staff / the owner-gated say webhook" as never-accessible for delegated actors (§1.1). A flow firing it would put impersonation on a timer. Manual owner use stays. |
| `dm_user` | no standalone DM command; internal sends only: welcome tour `Events/onboarding.py:119`, join-gate notice `Events/members.py:560`, form DM `Commands/forms.py:429` | (none beyond bot DM ability; user may have DMs closed) | config: template. event-bound: subject member | **Medium.** Unprompted DMs are a spam/abuse vector (security report S5: responsive-only, never a second unprompted DM). Flows: Phase 1 only to event subject, per-user cooldown mandatory, no marketing text templates. |
| `add_role` / `remove_role` | **No member role-grant command exists.** `yetki rol-ekle` (`Commands/administration/permissions.py:376`) grants *permission to use a command* to a role — different thing. Internal precedents: `Events/voice.py:127/:187`, `Commands/leveling.py:895`, `Commands/role_menus.py:104/:131`, `core/invites.py:59` | Manage Roles; role strictly below bot's top role (`core/voice_roles.py:23` decision incl. `everyone`/`managed` refusals) | config: role id (validated at rule creation against hierarchy, re-validated at fire). event-bound: subject member (default) or configured member (inviter-style, §1B) | **Reversible** (paired remove), except permission-bearing roles (admin/moderator) — those need the `owner` creator gate *plus* a role-permission ceiling: flows must refuse roles carrying Administrator/Manage Guild/Manage Roles at config time (role-editing by escalation is the classic flow abuse). Provenance: record flow-granted roles like P2/P5 so a later flow `remove_role` never strips a foreign grant. |
| `timeout_member` | leaf `/timeout` `Commands/administration/moderation.py:712`, `bot_has_permissions(moderate_members=True)` at `:706`, creator gate `kumiho_check("owner")` | Moderate Members | config: minutes (hard cap, §6), reason template. event-bound: subject | **Reversible** via `untimeout:805`. Member-visible punishment: requires panic-lock check (mod cog refuses while locked, `:166` region) and creator ceiling (2). The owner's voice-leave example lands here — guards in §5. |
| `untimeout_member` | `Commands/administration/moderation.py:805` (`bot_has_permissions(moderate_members=True):800`) | Moderate Members | event-bound subject | Reversible (inverse). Safe. |
| `warn_member` | `/warn` `Commands/administration/moderation.py:1116` (`owner` gate), row recorded; `clearwarn:1940` | (bot-internal DB write; no Discord perm beyond mod-log) | config: reason template. event-bound: subject | **Semi-reversible** (clearwarn exists, but the member was pinged). Feeds warn-count automations — loop risk §6. |
| `kick_member` | `/kick` `Commands/administration/moderation.py:350`, bot perm `:345` | Kick Members | subject, reason | **Phase 2.** Rejoinable, but combined with `member_joined` triggers it forms a kick/rejoin loop machine. Phase-1 exclusion is deliberate (§5). |
| `ban_member` / `unban_member` | `/ban:443` (bot perm `:438`), `/unban:526` | Ban Members | subject, reason | **EXCLUDE from flows entirely** (both phases): destructive, needs human confirmation semantics (the manual path is confirm-gated, `:482`), irreversible for content/roles. |
| `delete_message` (single, by id from event) | automod delete `Commands/automod.py:393` (`_punish` deletes first); **no standalone delete command** | Manage Messages | event-bound: `message_id`+channel from the triggering event only (never a configured arbitrary id — that would be a remote delete-anything tool) | Irreversible. Phase 1: only the event's own message (automod-parity), never bulk. |
| `purge_messages` | `/purge` `Commands/administration/moderation.py:881` (bot perm `:877`, confirm `:909`, actual purge `:919`) | Manage Messages | amount, channel | **Phase 2 at earliest**, hard amount cap. Confirm-gated manually; a flow bypassing confirmation for bulk deletion is disproportional. |
| `slowmode_channel` | `/slowmode` `Commands/administration/moderation.py:990` (bot perm `:984`) | Manage Channels | config: seconds (capped), channel = event channel or configured | Reversible (0 = off). Low-medium risk; rate-case: slowmode on/off oscillation needs cooldown. |
| `vmute_member` / `vunmute_member` / `vdeafen_member` / `vdisconnect_member` / `vmove_member` | leaves `Commands/administration/moderation.py:1430/:1522/:1619` region; prefix surfaces `:1742/:1749/:1759/:1770/:1777` (bot perms mute/deafen/move at `:1425/:1522/:1619` region) | Mute/Deafen/Move Members | event-bound subject; `vmove` config channel | Reversible except disconnect (member can rejoin). `vdisconnect` from `voice_joined` setups can fight the private-voice owner logic (`Commands/private_voice.py:802`) — Phase 1: vmute only. |
| `add_xp` / `remove_xp` | `/level add/remove` `Commands/leveling.py:1552` — **`has_permissions(administrator=True)`** (`:1553` region), leaf `_apply_xp_delta` | (internal) | config: amount (sign-bounded per action), event-bound subject | `add_xp` can *cause* `level_up` → chain risk (§6 depth cap). `remove_xp` may cross levels downward (arithmetic at `Commands/leveling.py:259` handles level-down). Both reversible arithmetically. |
| `add_coins` (capped mint) | helper `add_wallet` `Commands/economy.py:625`; admin surface is bot-owner-only (`owner eco-give`, `Commands/owner.py:226`) — **flows must not reuse the owner surface's authority** | (internal DB) | config: amount ≤ admin-set cap (recommend ≤ 10 000/fire and a daily guild mint cap, §6); event-bound subject or configured member | **Inflationary.** Only with creator ceiling (2), per-rule daily cap, and fire-log auditing. The debit side (`remove_coins`) has no helper (guarded UPDATE pattern at `Commands/economy.py:646`) — build it with the same `wallet >= amount` guard or exclude. `pay`-as-action is forbidden (identity trap, ceiling rule 1). |
| `close_ticket` | button path `Commands/tickets.py:800`, confirm `:861`, status write `:929`; auto-close internal path `:1510` is the leaf to reuse | Manage Channels (transcript/channel teardown) | event-bound: ticket id via channel lookup (`_ticket_owner:1634` region) | Irreversible (transcript sent). Requires ticket permission parity (`ticket_close_authorized:360`). Phase 1: only for tickets, only closing — never reopen (no such op exists). |
| `end_giveaway` / `reroll_giveaway` | manual end `Commands/giveaways.py:763`, leaf `:500`; reroll path in same file (`:1161` region appends winners) | bot-internal (creator-gated manually via `_panel_can_start:328` region re-check) | event-bound/configured: giveaway `message_id` **in rule's guild** | Ends early = prize drawn now. Medium: can be used to snipe draws. Phase 1: `end_giveaway` only, creator must be giveaway host or pass `owner` gate. |
| `end_poll` | early-end `:758` region, leaf `_finalize_poll:381` | bot-internal | poll id in guild | Low-medium, irreversible (results frozen). |
| `set_suggestion_status` | internal update `Commands/suggestions.py:845`, write `:896`; manual surfaces `:958/:984/:1010` | bot-internal | config: target status enum; event-bound suggestion id | Medium: overwrites a human decision trail. Phase 1 exclusion recommended (decisions are staff acts); listed for completeness. |
| `panic_lock` / `panic_unlock` | `/panic-lock:217` / `/panic-unlock:254` (`Commands/antinuke.py`), guild-owner-only check (`:105` region), leaves `core/anti_nuke.py:493/:529` | (internal; mode may strip admin roles `:417`) | config: mode | **Lock: Phase 2** (powerful safety tool; a flow that locks on false positives DoSes mod actions). **Unlock: EXCLUDE** — a flow must never release a lock a human (or anti-nuke) set; that defeats P7. |
| `run_static_response` (fire a custom command's text) | trigger machinery `main.py:2027`; management `Commands/ozelkomut.py:196` region | Send Messages | config: trigger name (must exist in guild's custom_commands) | Low — inherits sanitizer/cooldowns of P9. Redundant with `send_message` in most cases; keep for parity. |
| `create_poll` / `create_giveaway` / `open_ticket` | poll group `Commands/polls.py:658` region; giveaway create `:414` (`_create_giveaway`); ticket open view `Commands/tickets.py:1224` | varies | full creation params | **Phase 2+.** Creation actions are content-generation surfaces (spam, fake giveaways with coin prizes = minting). |

**Never-actions (no flow may ever expose these, any phase):**
bot-owner commands (`Commands/owner.py` — eco mint/bans are *bot-owner*,
not guild-admin, authority); permission-config writes
(`Commands/administration/permissions.py` — granting command
permissions or panel access); guild setup/config writes
(`Commands/administration/setup.py`, settings toggles); channel/role
CRUD (`Commands/administration/moderation.py:1075` region);
`ban_member`; `panic_unlock`; `say_as_user`; `pay` (as any identity);
shell/eval/SQL/filesystem (security report §1.1 — forbidden *by absence
of a tool*, deny-by-default dispatch).

---

## 3. Condition primitives

Conditions are evaluated by a **pure, Discord-free decision function**
over the event payload + a bounded set of derived reads (the P2/P8/P9
module pattern). A condition is data (a small tree), never code: no
eval, no SQL text, no regex supplied by the rule author, no string
interpolation into queries or commands.

### Supported in Phase 1 (each with an in-tree precedent)

| Primitive | Form | Precedent in tree |
|---|---|---|
| Numeric comparison on a payload int | `field >= n`, `== n`, `<= n` for allowlisted numeric fields: `level`, `xp`, `duration_minutes` (voice), `message_count`, `invite_count` (inviter), `rep_total`, `entrants`, `vote_total`, `star_count`, account-age days | threshold maps: `core/rep.py:99`, `core/anti_nuke.py:63`, starboard threshold `Commands/starboard.py:299` |
| Threshold *crossing* (edge, not level) | "event fired **and** field crossed from `< n` to `>= n` on this event" — prevents refire on every subsequent XP grant | exact-count ladder `Commands/automod.py:280` is edge semantics; level rewards are exact-match `:890` — crossing generalizes both |
| Equality / membership on ids | `channel_id == X`, `channel_id in {…}`, `role_id in member.roles`, `user_id == event subject` (usually implicit) | voice-role mapping `core/voice_roles.py:23`; custom-command role gate `core/custom_commands.py:1` |
| Negated membership (the only NOT) | `role NOT held`, `channel NOT in {…}` | exemption lists `core/automod_rules.py:306` (`is_exempt`) |
| Boolean payload flags | `is_bot == false` (always-on guard), `is_voice_eligible`, `has_avatar`, `member.bot` | leveling eligibility `Commands/leveling.py:943` region; join-gate facts `core/join_gate.py:460` |
| Counter in a time window | `count(event_kind in guild by actor X within W sec) >= N` | anti-nuke tracker `core/anti_nuke.py:50`/`:63`; join-spike `core/join_gate.py:309`; automod ladder counters `Commands/automod.py:280` |
| Cooldown (per rule, per subject and/or per channel) | min seconds between firings | custom-command `CooldownTracker` used at `main.py:2093`; automod exempt-log 300s sample gate `Commands/automod.py:322` region |
| Always-true | no condition — the event alone fires (with cooldowns still applied) | every P1–P12 mechanism's base trigger |

**Composition rules (Phase 1):** `AND` of at most **3** primitives;
`OR` only as *multiple rules* sharing an action (OR-trees deferred —
they multiply the bypass surface and are the classic way a "harmless"
rule quietly becomes always-true). No nesting beyond one level. Every
rule compiles to the pure decision function with a machine-readable
*reason* string (precedent: `grant_decision` verdicts
`core/voice_roles.py:23`, `decide_rep` verdicts `core/rep.py:32`
region) so the fire-log can always answer "why did/didn't this fire".

### Forbidden in any phase (by absence, not by warning text)

- **Arbitrary content predicates**: regex, "content contains X" used
  for punishment. Message *wording* may only gate the benign
  `message_created` → static-response path via exact trigger-word
  equality (P9 `parse_invocation`, `main.py:2027`), never for
  moderation actions. (AutoMod's own content rules are a separate,
  curated system — flows do not become a second, user-programmable
  automod.)
- **Raw content in payloads/templates**: flow events carry ids and
  numbers, not message text (log-layer caps at
  `Events/messages.py:170` region are a *logging* allowance, not a
  license to pipe member text into actions). Templates may reference
  `{user}`, `{channel}`, `{level}` etc. — allowlisted scalars only,
  mention-escaped through the P9 sanitizer (`main.py:2114`).
- **Cross-guild or cross-user data reads** in Derived fields: a rule
  reads its own guild's state about its own event subject (plus the
  §1B inviter-subject exception), nothing else.
- **Self-referential conditions**: a condition may not read state the
  rule's own action writes in the same firing (e.g. `add_role` rule
  conditioned on "member has role" without edge semantics loops;
  bending this is what §5's crossing/cooldown rules prevent).
- **Unbounded windows/counters**: window ≤ 24h, counter keys are
  `(guild, actor, kind)` triples only (tracker precedents above) —
  no free-form key expressions.
- **Time-of-day / cron conditions** in Phase 1 (no scheduler, E7);
  "between 09:00–17:00" is a Phase-2 primitive requiring clock
  emission rules and timezone semantics decision.

---

## 4. NEEDS-EMISSION register (build list for the implementation card)

| Id | Gap | Emission point to add | Size |
|---|---|---|---|
| E1 | Unified `balance_changed` (delta, source, before/after) | Funnel all wallet UPDATEs through `add_wallet`-style helpers (`Commands/economy.py:625` exists; daily `:1093`/work `:1152`/gamble/buy sites bypass it) or emit at each site | M — touches money paths; needs its own pin tests |
| E2 | `giveaway_entry_added` | A 🎉 raw-reaction listener mirroring `Commands/starboard.py:271`, recording entries instead of scanning at end (`Commands/giveaways.py:532`) | S |
| E3 | `voice_left.duration_minutes` as numeric payload | Lift the duration already computed at `Events/voice.py:315` out of the log text | XS |
| E4 | `custom_command_denied` (role/cooldown) split from success | Return-code split in `main.py:2027` hook (today both paths return True silently, cooldown at `:2093`) | XS |
| E5 | `role_permissions_changed` | New `on_guild_role_update` listener (server events pattern, `Events/server.py:151`) | S |
| E6 | Directed `member_timed_out`/`member_timeout_removed` | Diff `communication_disabled_until` in the `Events/members.py:755` listener before its silent-timeout early return | S |
| E7 | Generic scheduler (`schedule_fired`) | One loop polling a `flow_schedules` table (precedent: feature loops §1B) | M |
| E8 | Normalized `command_executed` | Shape defined over `main.py:1980` completion hook; must exclude flow-initiated executions (§6 origin tag) or it becomes a loop source | M |

Phase-1 events in §5 deliberately avoid E1–E8 except E3 (XS, same-site refactor).

---

## 5. Phase-1 first slice: event × action matrix

**Phase-1 events (10):** `level_up`, `voice_joined`, `voice_left`,
`member_joined`, `message_created` (trigger-word path only),
`automod_hit`, `ticket_created`, `ticket_closed` (incl. auto-close),
`invite_used`/`invite_threshold_crossed`, `poll_closed`,
`giveaway_ended`, `panic_locked` (as a *guard signal*, not a trigger
target), `role_added` — pick any **10**; the matrix below covers the
recommended set. **Phase-1 actions (10):** `send_message`, `dm_user`
(subject-only), `add_role`, `remove_role`, `timeout_member` (capped),
`untimeout_member`, `warn_member`, `delete_message` (event's own),
`add_xp` (capped), `add_coins` (capped), `close_ticket`,
`end_poll`/`end_giveaway`. Legend: ● recommended pairing ·
○ allowed with the noted guard · — excluded in Phase 1.

| Event ↓ \ Action → | send_message | dm_user | add_role / remove | timeout / untimeout | warn | delete own msg | add_xp | add_coins | close_ticket / end_* |
|---|---|---|---|---|---|---|---|---|---|
| `level_up` (≥15 etc.) | ● "You hit 15!" | ○ subject-only | ● **owner example 1** (hierarchy-checked, provenance-recorded) | — | — | — | — (chain risk) | ○ capped milestone reward | — |
| `voice_joined` | ● **owner example 2** ("meow" — as *bot*, never webhook-as-user) | ○ | ● (P2 parity) | — | — | — | ○ tiny capped (chain-guarded) | — | — |
| `voice_left` | ● goodbye | ○ | ● remove-on-leave (P2) | ○ **owner example 3**: only ≤60 min, only if the leave was not bot-initiated (actor check E6-class: bot disconnect/move must suppress), per-user cooldown ≥ 1h, never for private-voice rooms | ○ | — | — | — | — |
| `member_joined` | ● welcome (in addition to onboarding) | ○ subject-only | ● auto-role (P12 parity) | — | — | — | ○ welcome XP | ○ welcome coins (capped, first-join only — reuse invite anti-abuse posture `Events/invites.py:59`) | — |
| `message_created` (trigger word) | ● static-reply parity (P9) | — | — | — | — | — | — | — | — |
| `automod_hit` | ● mod-log notice | — | ○ quarantine role (recorded provenance) | ○ ladder-parity (but automod already punishes — flows here *escalate*, §6 note) | ● | ● (already deleted by automod; no-op-safe) | — | — | — |
| `ticket_created` | ● ping support channel | ○ to owner | ○ "pending" role | — | — | — | — | — | — |
| `ticket_closed` | ● log/announce | ○ rating nudge to owner | ○ remove pending role | — | — | — | ○ satisfaction XP to owner | — | — |
| `invite_used` → threshold | ● announce to channel | ○ to inviter | ● **inviter** role (subject≠joiner, P3) | — | — | — | ○ to inviter | ○ to inviter (capped) | — |
| `poll_closed` / `giveaway_ended` | ● announce results/winners | ○ to winners | ○ winner role (temp roles need an expiry mechanism — Phase 1: permanent only, like P1/P3/P4) | — | — | — | ○ winner XP | ○ prize already paid by giveaway path; flows may mirror-notice only | ● `end_poll` on `message_created` trigger-word only |

**Explicit Phase-1 exclusions:** `kick/ban`, `purge`, `panic_lock/unlock`
as actions, `say_as_user`, `create_*`, `set_suggestion_status`,
`vmove/vdisconnect`, any Derived field requiring E1 (wallet-balance
conditions wait for the unified emission), any content predicate
beyond trigger-word equality.

### The three owner examples, as Phase-1 rules

1. **"Level 15 → role"** — Event `level_up`, condition
   `new_level >= 15` **with crossing semantics** (§3), action
   `add_role(configured role)`. Note this subsumes P1's exact-match
   rewards; an implementation may either generalize `level_rewards`
   or, preferably, emit `level_up` and let flows own the >= logic
   with P1 kept for back-compat. Creator gate: `owner` access +
   role-hierarchy check at create *and* fire (P1/P2 precedents).
2. **"Voice join → /say meow"** — Event `voice_joined`, condition
   `channel_id == configured` (optional), action `send_message`
   **as the bot** in the event channel (P9 sanitizer). The literal
   `/say` command impersonates via webhook (`Commands/fun.py:411`)
   and must not be the flow action (§2). Per-channel cooldown
   mandatory (join/leave flapping).
3. **"Voice leave → timeout"** — Event `voice_left`, action
   `timeout_member(minutes ≤ 60)`, guards: suppress when the
   disconnect was bot-initiated (moderator/bot move — needs the
   audit-actor resolution pattern from `Events/members.py:755`);
   suppress for AFK/private-voice churn (`Commands/private_voice.py:802`
   region); per-(rule,user) cooldown ≥ 1h; creator must hold the
   `owner` gate for `timeout` *at fire time* (ceiling rule 2);
   panic-lock suppresses (fail-closed, §6). Flagged in-panel at
   creation time as a *punitive-on-disconnect* pattern (disconnects
   have innocent causes — partner rules with `automod_hit` instead
   where the intent is moderation).

---

## 6. Safety architecture (non-negotiables for the implementation card)

1. **Loop impossibility, by construction.** (a) Every flow action
   carries an origin tag `source=flow:<rule_id>` (Discord reason
   strings + internal event flag). (b) Events whose actor is the bot
   *because of a flow* never re-enter the flow engine for the *same*
   rule — precedents: bot-self/bot-actor suppression documented in
   `Events/members.py:755` docstring, bot entries skipped at
   `Events/moderation_events.py:114`. (c) Global chain depth = **1**
   in Phase 1: a flow firing may not cause another flow firing
   (e.g. `add_xp` → `level_up` → flow is exactly the prohibited
   shape; if a future phase allows depth 2, it needs its own review).
   (d) In-flight re-entrancy guard per rule + per-(rule,subject)
   cooldown + per-guild firing-rate cap (reuse the fixed-window
   gate shape from `Events/messages.py`) + **daily firing cap per
   rule with auto-disable on breach** (circuit-breaker precedent:
   security report D11; static fallbacks keep working while the rule
   is disabled).
2. **Fail-closed executor.** Evaluator/executor errors deny the
   firing (log + count), never partially apply an action multi-step
   (no "role added but timeout failed silently" half-states without
   a log row). Panic lock (`core/anti_nuke.py:363` check) blocks all
   punitive-class actions (timeout/warn/delete/role-remove) while
   locked — note the existing `is_locked` read is fail-open for
   *mod commands* (`:363` docstring); the flow executor must invert
   that for writes: unknown lock state = locked.
3. **Emission never breaks the host.** Flow emission calls are
   wrapped so an exception cannot break the listener that produced
   the event (precedent: voice-role "best effort, never raises",
   `Events/voice.py:82`). The flow engine subscribes at the §1 sites;
   hosts stay oblivious.
4. **No code execution surface.** Rule storage is structured rows
   (event id, ≤3-condition tree, ≤1 action, bound params) validated
   against the §2/§3 allowlists at write time — mirroring how
   `core/custom_commands.py` validates triggers/responses/cooldowns
   before storage and how `core/automod_rules.py` clamps punishment
   configs (`validate_punishment_config`). There is no text field
   anywhere in a rule that is ever parsed as code, SQL, regex, or a
   command line. This is the GAP-G14 "static first; scripted later"
   staging (`GAP-REPORT.md:77`) applied to automations.
5. **Dry-run first.** Rule creation offers a test mode mirroring the
   existing confirm-panel UX (`_send_command_confirm`,
   `Commands/administration/moderation.py:265`): show "this rule
   would have fired N times in the last 7 days" (computed from DB
   logs where available) before enabling. Disabled-by-default with
   explicit enable is the only creation flow.
6. **Creator accountability.** Rules store `created_by`, created-at,
   and the full condition/action snapshot; edits are new revisions,
   not silent mutations (hash-bound approval precedent: security
   report D12). Fire-log rows (ceiling rule 5) are retained under
   the guild's log retention and are panel-visible.
7. **Rate/cap numbers to fix at implementation time** (recommendations
   here, owner to confirm): rule cooldown default 60s (subject) /
   300s (channel) for message-class actions; timeout action cap
   60 min; `add_coins` ≤ 10 000/fire + ≤ 1 000 000/day/guild;
   `add_xp` ≤ 1 000/fire; ≤ 50 rules/guild Phase 1; ≤ 3 AND
   conditions; window counters ≤ 24h. All caps live in evaluator
   code, not in rule rows, so tightening them is a code change.

---

## 7. Open decisions for FLOW-IMPL-1 (not settled by this catalog)

- One `flow_rules` table vs. generalizing each P1–P12 mechanism in
  place (recommendation: new table + emission fan-out; P1–P12 keep
  working untouched — dual-running P1 and a level flow rule granting
  the same role is harmless because `add_role` is idempotent, but
  dual *logging* will confuse; the panel must say so).
- Whether `message_created` trigger-word rules ship in Phase 1 given
  P9 already covers static replies (recommendation: yes, as the
  `send_message` on-ramp, because it is the cheapest rule to author).
- E1 (unified balance emission) scheduling: wallet-conditional rules
  are popular in competitor bots; pulling E1 into Phase 1 widens the
  blast radius into money code — recommend E1 as its own card.
- Expiry for temp roles (winner/quarantine roles) — no mechanism
  exists today (P1/P3/P4 are permanent; P5 expire is feature-scoped).
  A generic `remove_role_after` needs a scheduler (E7) — Phase 2.
