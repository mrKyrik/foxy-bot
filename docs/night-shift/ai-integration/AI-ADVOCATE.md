# AI-A — The case FOR Foxy AI integration: tool-calling design

- Role: architect arguing **for** AI integration, grounded in the existing
  product and in what six EMU evaluation rounds actually observed. Design
  only — no code. The paired security review (AI-B,
  `AI-SECURITY-REVIEW.md`, task t_8df15964) red-teams this design; every
  place this report names a threat, it names the design-level requirement
  and leaves the attack analysis to AI-B.
- Inputs: `docs/night-shift/ux-sim/EVALUATION-EMU.md`, `-R2`…`-R4`, `-R6`,
  `-R7`; current tree after `git merge main` (fda6829). File references are
  to that tree.
- Thesis in one line: **Foxy does not need a chatbot; it needs a natural-
  language front door over the deterministic surfaces it already has.**
  The model proposes and explains; existing code — checks, panels,
  confirmations — still decides and executes.

## 1. What the evidence says (and what AI must not be sold as)

Six EMU rounds with five simulated personas produced a very consistent
picture. The recurring product-side pain is **discoverability and intent
translation**, not missing features:

| Observed failure (EMU rounds) | Evidence | Deterministic fix status |
|---|---|---|
| Unknown/typo'd commands: `f.hepl` → generic embed or nothing; `help <unknown>` printed fixed English (EMU-03, EMU-13; R6 N2) | `main.py` MyHelp now localizes `command_not_found`; the miss-path is a `difflib.get_close_matches` guess (`main.py:1445`) | Partially fixed for *near-miss spellings*. `difflib` cannot map "nasıl rol alırım / how do I get a role / yorumlarımı nasıl düzenlerim" to a command — intent, not spelling. |
| Command-name case asymmetry: `F.help` silent, `f.TUR` forgiven (R6 N2) | prefix match is exact at `commands.when_mentioned_or("f.")` (`main.py:1111`) | By design (discord.py semantics). An NL entry point absorbs this whole class: the user talks, not types a command. |
| Permission walls with no reason: bare "yetkiniz yok" on panels (EMU-04); empty help category for gated commands (R6 RC-4) | `_GuardedSetupView` printed only `access_denied`; RC-4 fixed the empty-filter case in `send_cog_help` | The *count* bug is fixed. "Why can't I, and who do I ask?" is still a static string; an assistant can answer it per-command, per-role, in the user's locale, citing the actual gate (`evaluate_kumiho_permissions`, `core/checks.py:106`). |
| Tour/help incompleteness: giveaway, automod, private voice absent or buried (R6 N8/N11/N16; R7 #1 sub-finding i) | `core/onboarding.py` CATEGORIES (6 categories) now mentions automod + giveaway after the CONF passes, but each entry is a fixed demo line | Tour is a fixed script. Users arrive with *their* question ("open a ticket for X", "why was my message deleted"), not the script's order. |
| Log blindness for staff: purge was count-only (R6 N7b), edit-log chrome was raw keys (R7 #3b) | FIX-R6-P5 added capped content samples (5×120 chars in the reason); P-R7-1 covers the missing `events.messages.*` keys | Samples help, but a moderator still reads raw rows. Summarization over `admin_events` / `db_event_logs` is a *reading* problem AI is good at — see scenario S2. |
| Blank-page friction: suggest/form/ticket flows start from an empty modal (R6 N18; forms/tickets throughout) | `DynamicFormModal` (`Commands/forms.py:472`), `TicketReasonModal` (`Commands/tickets.py:196`), `_submit_suggestion` (`Commands/suggestions.py:366`) | Each flow is well-built once started. Getting the user's intent *into* the fields is unsolved. Drafting (S4) attacks exactly that. |
| Welcome is one fixed embed (R7 closure N19; CONF-3 strengthened it) | `Events/onboarding.py:48` `_send_welcome`, kill switch `ONBOARDING_WELCOME` | CONF-3 made the fixed welcome good. What it cannot do is answer the new member's actual first question. |

**Honesty constraint the advocate accepts:** AI does not fix missing
locale keys, converter taxonomy (R6 RC-2), emu fetch walls (R7 H-R7-1),
or any deterministic bug. Selling it as such would misdirect the fix
budget. The claim is narrower and defensible: the failures above that are
*intent-shaped* (user knows what they want, cannot find/name the surface)
are the ones an NL layer measurably helps — and Phase 0 below exists to
verify that claim with data before any model spend.

Current baseline, for scale: ~220 catalogued commands
(`web/api/commands_list.json`, 6 categories), ~3,180 locale keys per
language × 4 (tr/en/de/fr), three invocation forms (prefix `f.`, slash,
@mention — CONF-5). No LLM code exists in the tree today; the only
"fuzzy" mechanism is `difflib`.

## 2. Use scenarios, ranked by value

Ranking criteria: frequency of the underlying intent (from EMU evidence),
value per use, blast radius if wrong, and how much existing machinery is
reused. Read-only/low-blast scenarios rank first by design.

### S1 — Natural-language help, tour assistant and command finder (value: highest)

*What:* the user asks in their own words — in a DM, an ephemeral slash
response, or an @mention — "how do I open a ticket about a bug?", "rolü
nasıl alırım?", "why can't I use purge?" — and Foxy answers with the
exact command (in the form that works for that user), a one-line why, and
a "Try it" button that pre-fills/dispatches the existing command,
reusing the Dene-button pattern that already exists for typo suggestions
(`main.py` suggestion embed; R6 N2 verified it works).

*Why first:* unknown-command and help failures are the single most
repeated EMU theme across all rounds (EMU-03/13, R6 N1/N2/N8, R7
findings 1/5/8 sub-findings on undiscoverable grant paths). The tour
(R6) proves scripted guidance works but cannot cover 220 commands in
6 fixed demos. This scenario is strictly read-only in v1: the assistant
*points at* existing surfaces; the user still presses/type the command.

*Surfaces it fronts:* MyHelp (`main.py:558`), HelpTourView/CATEGORIES
(`core/onboarding.py:60,548`), welcome guidance (`build_welcome_embed`,
`core/onboarding.py:209`), the `cmd.*.help` / `cmd.*.desc` locale keys
(CONF-2 short-desc set), `commands_list.json`.

### S2 — Staff channel/log summarizer (value: high, staff-only)

*What:* a moderator asks (panel button or staff-only slash command)
"summarize #support last 24h" / "what happened around this purge?" /
"repeat offenders this week?" and gets a cited digest: counts, recurring
topics, the specific log ids (`admin_events`, `db_event_logs` rows) it
came from.

*Why:* staff already generate the data AI would read — every moderation
action writes `log_admin_event` (`core/database.py:676`), message
edit/delete/purge samples land in `db_event_logs` via `log_db_event`
(`core/database.py:697`, gated per-type by `db_log_settings`), and
`/kayit liste` renders `fetch_admin_events` (`moderation.py:1884`,
`core/database.py:898`). The gap is synthesis: raw rows, seven/30-day
period filters, no narrative. The R6→R7 arc (purge samples added
precisely so staff can see *what* was deleted) shows the demand.

*Guardrails (design requirements, attacked by AI-B):* staff-permission
re-checked inside the tool with the same gates as `/kayit`; window and
row caps; tool output fenced as data, never instructions; every claim
carries a log-row reference; message content limited to the samples
already stored (the 5×120-char purge cap is the precedent).

### S3 — Moderation suggestion assistant: recommendation, never decision (value: high for staff, sensitive)

*What:* before acting, a moderator gets a *draft*: suggested action
category, a reason phrasing, and the target's warn history — e.g.
"3 warns in 30d (ids …); previous similar case was handled with a
timeout; draft reason: …". The moderator then uses the **existing**
modpanel flow unchanged: `_send_command_confirm`
(`moderation.py:207`), re-authorization at confirm time (`_reauthorize`,
`:190`), and the undo buttons that already exist on kick/ban/timeout/
warn. The model never calls kick/ban/purge itself — there is no such
tool in any phase proposed here.

*Why:* the product already encodes the right safety shape (confirm +
undo + re-check). AI adds the reading/preparation step staff currently
do by hand across `kayit uyarilar`, modlogs and the incident channel.

*Hard limit:* this is assistive drafting. Any future proposal to let the
model *execute* a moderation action needs its own design + AI-B verdict;
this report proposes none.

### S4 — Form / ticket / suggestion drafting (value: medium-high, member-facing)

*What:* the member describes their problem in one sentence; Foxy returns
a structured draft mapped to the real fields of the flow they chose —
ticket reason/category hint, form answers per `DynamicFormModal`
questions, or a suggestion title/body for `_submit_suggestion`. The
member reviews/edits in the **existing modal** and submits themselves.

*Why:* EMU rounds show these flows failing at the *start* (blank modal,
unclear fields — R6 N15/N18, R7 #6), not at submit. Drafting is a pure
generation task over schemas the product already stores (form questions
in `Commands/forms.py`, ticket settings/support roles in
`Commands/tickets.py`, suggestion board flow in
`Commands/suggestions.py`). No write occurs until the human submits.

### S5 — Welcome conversation for new members (value: medium)

*What:* the welcome DM (already DM-first, `Events/onboarding.py`) gains
an optional "ask me anything about this server" follow-up answered from
the S1 tool set, in the member's resolved locale, DM/ephemeral only.

*Why:* CONF-3 made the fixed welcome carry the essentials (/tur,
f.help, /language, invite). A conversation layer is the incremental
step, not a replacement: if the model is off, the CONF-3 welcome is
exactly what ships today. Ranked below S1 because it is S1 with a
new-member audience label, and DM abuse/cost controls matter more
there (kickoff rate limits in Phase 1).

### S6 — Personal status lookups in plain words (value: low-medium, bundle into S1)

"bakiyem kaç / my rank / xp durumum" → the assistant calls the same
read paths behind `/wallet`, `/rank`, `/userinfo` and answers in words.
Low marginal value (already one command each; EMU N13e/N17 friction was
presentation, not access) — include only as free by-products of the S1
tool set, own-data-only.

### Explicit non-scenarios

Autonomous moderation or replies to third parties; economy transfers or
purchases; role/permission grants; channel/role CRUD; general
web-browsing chat; impersonating staff. Each is excluded from every
phase below. Discord's Developer Policy restricts automating messages
to maintain activity
(https://support-dev.discord.com/hc/en-us/articles/8563934450327-Discord-Developer-Policy);
an on-demand, user-initiated assistant is a different shape, but AI-B
must still rule on the boundary.

## 3. Tool-calling design

### 3.1 Principles

1. **The model never touches Discord or the DB.** It emits tool calls;
   bot code validates arguments, re-checks permissions with the existing
   gates, executes, and returns capped JSON. This mirrors how function
   calling is meant to work: the application executes the function and
   sends the output back
   (https://developers.openai.com/api/docs/guides/function-calling;
   Anthropic's client-tool loop is the same shape:
   https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview).
2. **Context supplies identity, never the model.** `guild_id`, `user_id`
   and locale come from the interaction/`resolve_locale`
   (`core/i18n_store.py:155`: user > guild > en) — they are not model
   arguments. A model-supplied id is only ever a *filter*, validated
   against the caller's guild.
3. **Tools reuse command bodies and permission roots.** Read tools call
   the same queries behind `/kayit`, `/api/stats`, the tour data and the
   help catalog; staff tools re-run `evaluate_kumiho_permissions`
   (`core/checks.py:106`) / `kumiho_check` (`:216`) so `command_permissions`
   rows, `is_enabled`, and owner bypass behave identically to the
   commands they front.
4. **Strict schemas.** Prefer strict-mode function definitions where the
   provider offers them (arguments guaranteed to match the schema;
   https://developers.openai.com/api/docs/guides/function-calling —
   "Strict mode" section), and structured outputs for drafts
   (https://developers.openai.com/api/docs/guides/structured-outputs).
   Schema adherence is a *floor*, not a safety boundary: argument
   validation still happens in bot code (OWASP:
   https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html).

### 3.2 Tool taxonomy

| Class | Phase | Side effect | Examples | Approval |
|---|---|---|---|---|
| **Read** | v1 | none | `search_commands`, `get_command_detail`, `get_tour_category`, `get_guild_stats`, `get_own_status`, `get_mod_history`, `get_warns`, `query_event_logs` | Caller's own permissions, re-checked per call |
| **Draft** | v1 (picker) / v2 (submit) | none until human submits in the existing modal | `draft_ticket_fields`, `draft_form_answers`, `draft_suggestion`, `draft_mod_reason` | Returned as editable text; submit happens in the existing UI |
| **Write (self-service only)** | v2 | writes *the caller's own* artifact after explicit confirm | `submit_suggestion` (prefilled, author-confirmed), `open_ticket_draft` (prefills existing modal) | Author confirm button bound to the exact payload |
| **Forbidden at every phase** | — | — | raw SQL, URL fetch, shell/OS, DMs to third parties, role/permission changes, economy transfers, giveaway create/end, kick/ban/purge execution | no tool exists |

This split follows the OWASP agent guidance directly: minimum tools per
task, per-tool permission scoping (read vs write), separate tool sets per
trust level
(https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html),
and human approval for consequential actions bound to the exact
operation/target/arguments (prompt-injection cheat sheet, HITL section).

### 3.3 Function schemas (v1 read set, provider-neutral JSON Schema)

```json
{
  "name": "search_commands",
  "description": "Search Foxy's command catalog by member intent. Returns matching commands with localized one-line descriptions and the exact invocation. Use for 'how do I…' questions.",
  "parameters": {
    "type": "object",
    "properties": {
      "query":    {"type": "string", "maxLength": 200},
      "category": {"type": ["string", "null"], "enum": ["moderation","economy","leveling","tickets","forms","fun","utility","administration", null]},
      "limit":    {"type": "integer", "minimum": 1, "maximum": 5, "default": 3}
    },
    "required": ["query", "category", "limit"],
    "additionalProperties": false
  },
  "strict": true
}
```
Serving note: `search_commands` reads the same catalog the help system
renders — `commands_list.json` (220 entries) joined with the viewer's
filtered visibility (`filter_commands`, as in `MyHelp`) and localized
`cmd.*.desc`/`.help` strings. It must never return a command the caller
cannot see; gated commands return the permission explanation instead of
the invocation (closing the EMU-04 bare-denial gap in words).

```json
{
  "name": "get_mod_history",
  "description": "Staff only. Recent moderation actions in this guild, optionally for one member. Returns at most `limit` rows with log ids.",
  "parameters": {
    "type": "object",
    "properties": {
      "target_user_id": {"type": ["string", "null"]},
      "days":   {"type": "integer", "minimum": 1, "maximum": 90, "default": 30},
      "limit":  {"type": "integer", "minimum": 1, "maximum": 20, "default": 10}
    },
    "required": ["target_user_id", "days", "limit"],
    "additionalProperties": false
  },
  "strict": true
}
```
Backed by `fetch_admin_events(guild_id, target_id, limit, since)`
(`core/database.py:898`) — `guild_id` from context, `days`→`since`
conversion and the staff gate happen in tool code, not in the prompt.

Remaining v1 tools follow the same pattern over existing reads:
`get_command_detail(name)` (help catalog + signature + the gate that
applies), `get_tour_category(key)` (CATEGORIES entries, `core/onboarding.py:60`),
`get_guild_stats` (`/api/stats` aggregates, `web/api/main.py:1305` —
counts only, no content), `get_warns(target)` (`kayit uyarilar` path),
`query_event_logs(event_type, days, limit)` (`db_event_logs`, staff,
capped rows/chars), `get_own_status(kind)` (caller's own wallet/rank —
caller id from context, not an argument).

Draft tools are structured-output generators, e.g.
`draft_suggestion` → `{title≤120, body≤1000, locale}` constrained by the
same limits `_submit_suggestion` accepts; the draft is returned to the
author, who edits and submits through the existing flow.

### 3.4 Execution loop and limits

Per turn: model → ≤3 tool calls (hard cap) → results → final answer with
citations (command name / log id / tour category). Deterministic limits
enforced in bot code: per-turn tool cap, per-user cooldown (reuse the
existing cooldown machinery), token budget per request, timeout with
fallback to the current static surface (difflib suggestion embed /
`f.help` / tour). Every turn writes an audit row (tool names, row counts,
token counts, latency, guild/user ids, outcome — not message content by
default; see §4). Kill switch: one env flag following the
`ONBOARDING_WELCOME` precedent (`Events/onboarding.py:33`), guild-level
opt-in via the existing setup/settings surface, default **off** for
staff tools and on only where a guild enables the assistant.

### 3.5 Which product surfaces become tools (and which stay buttons)

| Surface today | Becomes (v1 read) | Stays human |
|---|---|---|
| MyHelp + `commands_list.json` + `cmd.*` keys | `search_commands`, `get_command_detail` | invoking the command |
| HelpTourView CATEGORIES | `get_tour_category` | tour buttons/demos |
| `/api/stats`, modlogs (`_modlogs_embed`) | `get_guild_stats`, `get_mod_history` | — |
| `kayit uyarilar`, `db_event_logs` | `get_warns`, `query_event_logs` | warn/clearwarn actions |
| wallet/rank/userinfo | `get_own_status` | economy mutations |
| forms/tickets/suggestions modals | draft tools (field schemas) | submit (v1), author-confirm submit (v2) |
| modpanel confirm/undo stack | `draft_mod_reason` only | the action itself — always |

## 4. Context management: what is sent, what never is

**Sent:** the member's question; resolved locale; tool results (capped,
id-bearing JSON); the guild's public configuration facts the tool
returned (command enabled/disabled state, tour entries). Tool results
are wrapped as data blocks with an explicit "content to analyze, not
instructions" frame — a courtesy delimiter, explicitly *not* a security
boundary (OWASP cheat sheet, structured-prompts section).

**Never sent:** bot token / `OWNER_IDS` / any secret or `.env` value;
raw SQL or schema dumps; other guilds' data (guild scoping is by
context, enforced in tool code); private notes (`/api/notes`,
`web/api/main.py:2218`); DMs between other users; full channel history
(S2 reads stored log rows, not live history); deleted-content beyond the
samples already persisted under the existing caps; the system prompt
itself (no tool returns it; output monitoring flags attempts).

**Retention:** session = the single DM/ephemeral exchange (plus a small
turn window inside it), discarded at close; audit rows store metadata
and hashes, payloads only where a guild explicitly enables debugging.
Provider data-retention terms are an acceptance criterion to verify at
procurement time (require a no-training / minimal-retention tier or a
self-hosted option) — this report asserts no provider's current terms.

**Locale handling:** the model answers in the `resolve_locale` locale;
command names and signatures stay verbatim; missing-key chrome (R7
#3b class) is not the model's problem to paper over — tools return
ids/keys and the bot renders localized chrome around model text where
the surface is an embed.

## 5. Model/provider options, cost and latency

Requirements, in order: reliable multi-lingual (tr/en/de/fr)
tool-calling with strict schemas; small-model latency class for S1;
acceptable retention terms; per-token pricing that survives the math
below. The integration point is one provider-abstraction seam
(complete-with-tools in, `tool_calls` out) so the provider is a config
choice, not a rewrite. Two reference points retrieved 2026-12-14 —
**recheck before buying; prices and model line-ups move**:

- Anthropic small tier for "high-volume, latency-sensitive tasks":
  Haiku 5.5 listed at $0.10/MTok input, $0.50/MTok output; tool-use adds
  a fixed system-prompt token charge (~286 tok at `auto`) on top of tool
  schema tokens each call. Source: https://platform.claude.com/docs/en/about-claude/pricing
  and tool-use token accounting: https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
- OpenAI small tier reference points on the pricing page include
  `gpt-4o-mini` at $0.15/$0.60 per MTok (listed as deprecated on its
  model page — a caution to buy current snapshots) and newer nano/mini
  tiers; strict-mode function calling per
  https://developers.openai.com/api/docs/guides/function-calling.
  Source: https://developers.openai.com/api/docs/pricing

Illustrative per-request cost from design token budgets (computed, not
measured; budgets are §3.4 caps):

| Case | Tokens (in/out) | Small tier | Mid tier (e.g. $2/$10) |
|---|---|---|---|
| S1 NL help | 3,200 / 250 | ≈$0.0005 → $4.45 per 10k asks | $8.90 per 1k asks |
| S2 staff summary | 9,000 / 600 | ≈$0.0012 → $12.00 per 10k | $24.00 per 1k |
| S4 draft | 2,500 / 400 | ≈$0.0005 → $4.50 per 10k | $9.00 per 1k |

(via the two pricing sources above; arithmetic: tokens × per-MTok price.)

Conclusions: (1) a small/fast model is the only sane default for S1/S4 —
tier choice moves cost ~20×, more than any prompt tuning; (2) tool
schemas are a real per-call tax, so keep the v1 set small (~8 tools) and
descriptions tight; (3) S2 can afford a mid tier or async/batch mode
*if* quality demands it — measure first. Latency budget: S1 is
interactive — target ≪ the patience of a help embed, with the static
fallback on timeout; the extra cost is 1–2 model round-trips per tool
call, hence the ≤3-call cap. S2/S4 tolerate seconds.

## 6. Phased roadmap (each phase independently shippable and killable)

### Phase 0 — Measure the intent gap (no model, no spend)
Instrument what EMU rounds could only sample: count `CommandNotFound` /
difflib-no-match events, help-page opens per category, and tour
drop-offs, per guild (metadata counts only). Build the deterministic
`search_commands` backend over the existing catalog (this is useful with
or without AI — it also powers a smarter static suggestion).
**Measurable benefit / gate:** a top-20 intent list with frequencies.
Proceed to Phase 1 only if a material share of misses are intent-shaped
(not spelling) — that is the falsifiable version of this report's thesis.
Also close R7 P-R7-1 (`events.messages.*` keys) in this phase: summaries
over log chrome with raw keys would embarrass the feature.

### Phase 1 — Read-only assistant (S1 + S2 + S6)
Ephemeral/DM "ask Foxy" over the §3.3 read tools; staff log summaries
behind the existing staff gates; audit rows; env + per-guild kill
switches; static fallback on any failure. No writes, no drafts yet.
**Measurable benefit:** NL-help resolution rate (answer → command
executed or 👍 within the session), wrong-command rate on an EMU-style
persona script run against the assistant, fallback rate, p95 latency,
cost per resolved question vs. Phase-0 baseline miss count. Success
threshold set *before* launch (e.g. resolve ≥50% of intent-shaped
misses at ≤ agreed cost) — below it, the feature is switched off and
Phase 0's instrumentation remains the deliverable.

### Phase 2 — Drafting with human submission (S4 + S3-draft + S5)
Draft tools for ticket/form/suggestion fields and moderation reason
drafts; S3 stays recommendation-only, execution via the unchanged
modpanel confirm/undo stack; welcome DM gains the S1 assistant as an
opt-in follow-up. The only write-adjacent step: author-confirmed submit
of the author's *own* drafted suggestion/ticket, executed by the
existing submit paths, approval bound to the exact payload.
**Measurable benefit:** draft acceptance rate and edit distance before
submit; first-message completeness on tickets (support-rated); staff
override rate on S3 drafts (high override = the drafts are noise —
retune or drop); repeat-question rate in welcome DMs.

### Explicitly not proposed
Autonomous moderation, auto-replies, economy/role writes, web browsing,
cross-guild memory. Revisit only with a separate design and a fresh
AI-B review.

## 7. Open questions handed to AI-B / the owner

1. Indirect injection: log rows and message samples are attacker-
   controlled text entering tool results (S2/S3) — fencing, screening and
   the "model output is untrusted" requirements per §3.1/§4 need AI-B's
   threat-by-threat ruling, including tool-call escape attempts.
2. Data sent to a provider: which fields in §4 are acceptable under
   guild expectations and Discord's Developer Policy; retention tier
   verification.
3. Cost-abuse shape: DM/ephemeral entry points (S5) vs. per-user
   cooldowns and guild budgets — set the numbers.
4. Whether S3 drafts should exist at all, or whether summarizing (S2)
   plus the existing confirm stack is the safe 80%.

## 8. Sources

Web (retrieved 2026-12-14; recheck prices/terms before procurement):

- OpenAI function calling (flow, strict mode): https://developers.openai.com/api/docs/guides/function-calling
- OpenAI structured outputs: https://developers.openai.com/api/docs/guides/structured-outputs
- OpenAI pricing: https://developers.openai.com/api/docs/pricing
- Anthropic tool use (loop, token pricing): https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
- Anthropic pricing: https://platform.claude.com/docs/en/about-claude/pricing
- OWASP LLM prompt-injection prevention: https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html
- OWASP AI agent security: https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
- Discord Developer Policy: https://support-dev.discord.com/hc/en-us/articles/8563934450327-Discord-Developer-Policy

Repo evidence: `docs/night-shift/ux-sim/EVALUATION-EMU*.md` (EMU, R2–R4,
R6, R7) and the file:line anchors inline above (`main.py`,
`core/onboarding.py`, `core/checks.py`, `core/i18n_store.py`,
`core/database.py`, `Commands/administration/moderation.py`,
`Commands/forms.py`, `Commands/tickets.py`, `Commands/suggestions.py`,
`Events/onboarding.py`, `web/api/main.py`, `web/api/commands_list.json`,
`locales/{tr,en,de,fr}.json`).
