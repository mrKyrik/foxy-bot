# FLOW Voice-Time Persistence — Proposal (doc only)

**Status: PROPOSAL ONLY. No schema, no code, no DDL in this change.**
Base: `main @faa5d59e`. Slice branch: `night/flow10-voicepersist`.
Line references below are as of that base. This document asks the owner
to approve or reject a persistent successor to the in-memory
`VoiceTimeTracker`; nothing here authorizes implementing it.

## 0. Decision requested, in one paragraph

Approve a new per-day totals table
(`guild_id, user_id, day, voice_seconds, stream_seconds`), written by
single-statement additive upserts at segment close (`voice_leave`
flush, stream-stop/switch flush), and read back — for a pair's whole
history — only when a loaded `voice_leave` rule actually carries a
voice/stream-minutes condition, as
`ctx = DB day-sum + unflushed in-memory remainder + live open segment`.
Or reject it and keep the documented v1 behaviour (totals die on
restart). §12 is the checklist; open choices inside the design are
flagged **DECIDE** where they change semantics rather than mechanics.

---

## 1. Current state, data-mapped

### 1.1 `VoiceTimeTracker` (`Commands/flows.py:129-256`)

| Aspect | Today |
|---|---|
| Storage | Four `OrderedDict`s, all in-process: `_voice_start`, `_stream_start`, `_voice_seconds`, `_stream_seconds` (`:160-163`), keyed by `(str(guild_id), str(user_id))` (`:184-185`) |
| Values | Open-segment starts on an injectable monotonic clock (default `time.monotonic`, `:157-158`); completed totals as float seconds (`:206`) |
| Exposure | `snapshot()` floors **total** seconds to whole minutes (`:251-256`), so two 30 s segments make 1 minute. `include_live=True` adds elapsed open segments (`:243-249`) |
| Bounds | LRU-capped at `VOICE_TRACKER_MAX_PAIRS = 4096` pairs **per dict** (`:125`, `:165-175`). Eviction silently drops a pair's completed totals — a second, quieter loss channel besides restart |
| Edge rules | Duplicate opens keep the earliest start (`:190-196`); close without open is a no-op (`:201-202`); backwards clock clamps to zero, never negative (`:204`, `:248`) |
| Feed points | `voice_join`/`voice_leave` via `_track_voice_time` (`Commands/flows.py:1482-1537`, called from `handle_event` at `:1870`); stream via `note_voice_stream_transition` (`:1539-1552`, module hook `:4342-4354`) from `Events/voice.py:479-491` (self_stream toggle) and `:456-465` (channel switch closes then reopens stream). `voice_leave` closes **both** voice and stream (`:212-218`) |
| Consumption | `_track_voice_time` writes `event["voice_minutes"]`/`event["stream_minutes"]` (and `values.setdefault(...)`) before dispatch (`:1509-1535`). Core stays pure and reads no DB/clock: `condition_matches` (`core/flows.py:2474-2499`) requires `type == "voice_leave"`, not an internal hop, threshold 1–10080 (`VOICE_MINUTES_MAX`, `core/flows.py:145`), fail-closed on missing/bool totals. Gate: `FLOW_VOICE_TIME_CONDITIONS_ENABLED`, default OFF (`core/flows.py:479`) |
| Dry-run | Non-mutating snapshot; synthetic threshold values preserved via `max(...)` (`:1522-1528`) so create → test → enable order works. This parity must survive any redesign |

The class docstring already states the limit plainly (`:139-149`):
every dict lives only in this process; a restart resets all counters;
there is deliberately no DB write. FLOW-PHASE4-DESIGN §9 P1
(`docs/night-shift/flows/FLOW-PHASE4-DESIGN.md:851-855`) flagged
persistent voice sessions as approval-gated, and §13 records the
shipped residual: "Voicetime in-memory restart loss" (`:967-969`).

### 1.2 Leveling `voice_time` — and why flow6 rejected it

Leveling owns a separate, durable mechanism (`Commands/leveling.py`):

- `voice_sessions: dict[user_id, (guild_id, join_time)]` (`:602-603`),
  opened/closed on **eligibility transitions**. `is_eligible`
  (`:961-967`): channel present and not AFK; if self-deafened or
  server-deafened, eligible only while streaming/video.
- On session end (`:975-983`): `duration_mins = int(elapsed/60)`,
  and only if `> 0`, `add_xp(is_voice=True, voice_minutes=duration_mins)`.
- Hourly `sync_voice_times` (`:985-999`): every 60 min credits each
  open session's whole minutes so far and **resets its start to now**.
- `add_xp` (`:811-820`): `INSERT OR IGNORE INTO levels ...` then
  `UPDATE levels SET xp = xp + ?, voice_time = voice_time + ?`.
  `levels.voice_time` is thus lifetime, eligible-only, whole minutes.

Flow6 deliberately did **not** reuse it (tracker docstring
`:144-149`; PHASE4 §13 voicetime row, `:943`). The reasons, expanded:

1. **Eligibility filtering.** `levels.voice_time` counts only
   eligible presence (excludes AFK channel; excludes deafened
   unless streaming/video). The flow tracker counts all presence.
   Reading leveling totals would silently change the condition's
   meaning to leveling's reward policy. (PHASE4 D7 at `:772-777`
   *recommended* adopting leveling eligibility, but the shipped
   tracker did not — **DECIDE** in §12 which meaning persistence
   should freeze.)
2. **Per-segment / per-flush truncation.** Leveling floors each
   credited chunk (`int(elapsed/60)` at session end, and again at
   every hourly sync reset). Sub-minute remainders are discarded
   repeatedly: two 30 s segments credit 0 minutes to leveling but
   1 minute to the tracker (floor of total). A 59-minute session
   straddling hourly syncs loses its remainder at each reset.
3. **Flush-timing races.** Leveling credits on its own listener and
   hourly loop, independent of when `Events/voice.py` emits the
   flow `voice_leave` event. A flow evaluation could read
   `voice_time` before the session-end credit lands (undercount by
   the just-finished session) or after an hourly sync already
   reset the session start. There is no ordering guarantee between
   the leveling cog's `on_voice_state_update` and the flow
   emission path — the tracker avoids the race by closing its own
   segment synchronously inside `_track_voice_time` before snapshot.
4. **No stream counterpart.** There is no `stream_time` column;
   `stream_minutes_at_least` cannot be served from leveling at all.
5. **Lifetime, undated.** One cumulative minute counter: no day
   partition, so no retention/purge granularity and no way to ask
   "this month" later without a schema change anyway.

Conclusion carried into this proposal: a durable successor needs its
own store, counting presence (or eligibility — DECIDE) in seconds,
with an explicit stream column. Reusing `levels.voice_time` is
rejected again, for the same five reasons.

---

## 2. Proposed table (not created by this doc)

Name: **`flow_voice_day_totals`** (house `flow_` prefix, cf.
`flow_reward_ledger`, `flow_guard_state`).

| Column | Type (Oracle house style) | Notes |
|---|---|---|
| `guild_id` | `VARCHAR2(20) NOT NULL` | Snowflake as string, as everywhere in flow tables |
| `user_id` | `VARCHAR2(20) NOT NULL` | Snowflake as string |
| `day` | `VARCHAR2(10) NOT NULL` | `YYYY-MM-DD`, UTC calendar day of the flush (DECIDE, §12) |
| `voice_seconds` | `NUMBER NOT NULL DEFAULT 0` | Integer seconds credited |
| `stream_seconds` | `NUMBER NOT NULL DEFAULT 0` | Integer seconds credited |
| PK | `(guild_id, user_id, day)` | Also the read index: a pair's rows are a PK-prefix range |

Deliberately **no** channel id, no display name, no finer timestamp,
no `updated_at` (the day bucket plus day-granularity is the privacy
ceiling, §8). Exactly the five columns above.

Mechanics *if approved* (precedent, not authorization): add the DDL
to the `ddls` tuple in `_ensure_flow_tables`
(`core/database.py:2504-2675`, ORA-00955-swallow idempotence) and
register `"flow_voice_day_totals": ["guild_id", "user_id", "day"]` in
`TABLE_PRIMARY_KEYS` (`core/database.py:109-159`). The PK entry is
required for the `INSERT OR REPLACE` → MERGE translation path
(`:1179`); the `ON CONFLICT` path below parses its conflict columns
from the statement itself (`:1202-1207`), but registering the PK is
still recommended for consistency with every other flow table.

---

## 3. Write path — MERGE upsert at segment close

### 3.1 The existing xp pattern, accurately

Leveling's `add_xp` is **two** statements — `INSERT OR IGNORE`
(translated to a PL/SQL dup-swallow block, `core/database.py:1196-1198`)
followed by a separate additive `UPDATE` (`Commands/leveling.py:811-820`).
That is correct for XP but not atomic, and each statement is a pool
checkout (`core/database.py:1251-1257`).

The translator already supports the atomic form this proposal needs:
`INSERT ... ON CONFLICT(cols) DO UPDATE SET ...` is rewritten to an
Oracle `MERGE` (`core/database.py:1200-1224`, `excluded.` → `s.`),
and runs natively on SQLite. Mirroring the xp pattern's *additivity*
(increment, never set-to-value) in one statement:

```sql
INSERT INTO flow_voice_day_totals
  (guild_id, user_id, day, voice_seconds, stream_seconds)
VALUES (?, ?, ?, ?, ?)
ON CONFLICT (guild_id, user_id, day) DO UPDATE SET
  voice_seconds  = flow_voice_day_totals.voice_seconds  + excluded.voice_seconds,
  stream_seconds = flow_voice_day_totals.stream_seconds + excluded.stream_seconds
```

One round trip per flush, atomic under concurrency, no read-modify-write
in Python (a Python-side read-then-write would lose increments from
overlapping closes — the reason MERGE, not the leveling two-step, is
proposed here).

### 3.2 Flush points

| Point | Trigger today | Proposed write |
|---|---|---|
| `voice_leave` flush | `tracker.voice_leave(...)` closes voice + stream (`Commands/flows.py:1507-1508`, tracker `:212-218`) | Upsert both deltas (one statement; skip if both flushed ints are 0) **before** the ctx snapshot is built, so the just-ended session is counted exactly once (§4) |
| Stream transition | `note_voice_stream_transition(bot, guild, member, streaming)` (`Commands/flows.py:4342-4354`) from `Events/voice.py:479-491`; channel-switch close/reopen at `:456-465` | On `streaming=False`: upsert the stream delta (voice delta 0). On switch: the close flushes, the reopen starts a fresh segment — same totals, one extra write per switch-while-streaming |
| `voice_join` / stream start | Opens segment (`Commands/flows.py:1505-1506`, `:1547-1548`) | **No write.** Open segments stay memory-only (§6 restart semantics) |
| Periodic flush of open segments | Leveling has hourly sync (`Commands/leveling.py:985-999`) | **Not in v1 of this proposal.** Optional DECIDE (§12): bounds open-segment restart loss at the price of one write per open pair per interval |

Two plumbing notes for the implementer (not blockers):

- `_track_voice_time` is currently synchronous (`Commands/flows.py:1482`)
  and `note_voice_stream_transition` is a sync fire-and-forget hook
  called from `Events/voice.py`. The flush is async DB work. Either
  thread an `await` through `handle_event` before dispatch (the
  `_reward_context` prefetch at `:1934` is the existing async-prefetch
  precedent), or schedule the upsert as a tracked task. The `Events/voice.py`
  hook must remain never-raises regardless.
- The tracker must hand the flush an exact per-segment delta, not a
  cumulative snapshot: `_close` computes `delta` internally today
  (`Commands/flows.py:198-207`) and discards it. The proposal is for
  `_close` to return it; callers ignore it in the current code, so
  this is additive.

### 3.3 Seconds, remainders, and failed writes

- Flush credits `int(delta_seconds)` (floor). The sub-second
  remainder stays in an in-memory **unflushed-remainder** pool per
  pair (see §4), so minute flooring remains floor-of-total across
  segments, exactly as today — no truncation regression vs §1.2.
- Deltas clamp at 0 (backwards monotonic reads already do,
  `Commands/flows.py:204`); a 0/0 flush performs **no DB write**.
- If the upsert fails (pool exhaustion, Oracle down): the delta is
  **not** dropped and **not** marked flushed. It joins a bounded
  pending-flush retry set (same LRU discipline, DECIDE the bound;
  4096 pairs matches the tracker cap) retried at the pair's next
  close. Overflow policy (drop-oldest + log vs drop-newest) is a
  DECIDE item — dropping loses minutes silently either way, so it
  must at least log. A crash with pending retries loses them (§6).

---

## 4. Read path — ctx totals = DB day-sum + open segments

Core stays pure; the cog prefetches, exactly as `_reward_context`
prefetches reward-cap facts before sync dispatch
(`Commands/flows.py:2160-2196`, used at `:1934`).

**When to read (cost gate, §9):** only when (a) at least one loaded
rule carries a voice/stream-minutes leaf (`_rule_has_voice_time_condition`,
`core/flows.py:2385`), (b) the event is a live `voice_leave`, and
(c) `FLOW_VOICE_TIME_CONDITIONS_ENABLED` is on. All other events keep
today's harmless in-memory snapshot and pay zero queries.

**Query (one row, one aggregate):**

```sql
SELECT NVL(SUM(voice_seconds), 0)  AS voice_seconds,
       NVL(SUM(stream_seconds), 0) AS stream_seconds
FROM flow_voice_day_totals
WHERE guild_id = ? AND user_id = ?
```

PK-prefix range over just this pair's day rows (≈365 rows/year at
most per pair; no secondary index needed).

**Composition, avoiding double-count:**

```
ctx_voice_seconds(pair, now) =
      SUM_DB_all_days(voice_seconds)          -- flushed, survives restart
    + unflushed_remainder_voice(pair)          -- float seconds closed in
                                               -- memory but not yet credited
                                               -- as int seconds (includes
                                               -- <1 s tails and DB-failed
                                               -- deltas awaiting retry)
    + live_open_voice_seconds(pair, now)       -- elapsed open segment
ctx_voice_minutes = floor(ctx_voice_seconds / 60)
```

Same formula for stream. Each flushed integer second exists in
exactly one place: either still in the remainder pool (pre-flush) or
in the DB sum (post-flush) — the flush moves it atomically from the
caller's accounting perspective by advancing the baseline only after
the upsert succeeds.

Semantics preserved vs today: cumulative lifetime totals, floor of
total minutes, `voice_leave`-only matching, internal hops stripped
(core `:2486-2489`), dry-run non-mutating with synthetic-value `max`
parity (`Commands/flows.py:1522-1528` — dry-runs read the DB sum the
same way, write nothing).

**DECIDE — sum window.** `SUM over all days` preserves today's
lifetime-cumulative meaning. A trailing window (30/90 days) would be
a *different* condition meaning and additionally requires a deletion
policy (§8). This proposal defines the read as all-days; changing it
is an owner decision, not an implementation detail.

**DECIDE — DB read failure.** Options: (i) fall back to in-memory-only
totals (today's behaviour; undercounts after restart, never
overcounts), or (ii) fail closed — omit the ctx keys so core's
missing-value check denies the condition (mirrors reward-cap
`reward_cap_unknown` fail-closed, `:2163-2165`). For conditions that
*grant* roles, (i) can only delay a grant, (ii) can only deny one;
neither can grant early. Recommend (i) + loud log, but it is the
owner's call.

---

## 5. (Reserved — day attribution)

A segment spanning UTC midnight is credited whole to its **close
day** in this proposal (simplest; lifetime sum unaffected, daily
reporting skewed by ≤1 segment per pair). Splitting at midnight
needs a loop over day boundaries in the flush — feasible, but it is
a DECIDE item (§12), not silently assumed. Guild-local days are
likewise a DECIDE item; UTC is proposed because the bot has no
per-guild timezone store to consult today.

---

## 6. Restart semantics, stated plainly

| State at restart | After restart (proposed) |
|---|---|
| Flushed seconds (in DB) | **Survive.** The whole point of the proposal |
| Unflushed remainder (<1 s tails, normally) | Lost. Bounded by <1 s per segment per pair when writes succeed |
| Pending failed flushes (DB was down) | Lost unless retried before the crash |
| Open voice/stream segments | **Lost from segment start** (or from the last periodic flush, if that DECIDE option is adopted). Users still sitting in voice after restart have no open segment until they rejoin/switch/stream-toggle — no voice-state resync on ready is proposed. This is strictly better than today (only the open tail is lost, not all history) but it is *not* zero loss |
| LRU-evicted pairs (4096 cap) | Flushed history survives in DB; the in-memory remainder/baseline for an evicted pair is dropped (sub-second to one-segment scale, as above) |

Clock note: persisted values are accumulated *durations*, never
wall-clock timestamps, so the monotonic-clock reset across restart
cannot produce negative or inflated deltas; the day bucket is
derived from wall-clock UTC at close time only. Single-process
assumption (today's architecture): the process that opened a segment
is the only one that flushes it, so restarts/sharding-by-process
would need the resync question revisited — out of scope here.

---

## 7. Backfill: impossible, plainly

There is **no honest backfill**. Pre-launch voice/stream seconds per
day were never recorded anywhere:

- The in-memory tracker's history dies at the deploy restart.
- `levels.voice_time` cannot be converted faithfully (§1.2): it is
  eligible-only (no AFK, no deafened-without-stream), truncated per
  segment and per hourly sync, has no stream counterpart (stream
  backfill would be 0 forever), and has no day splits to distribute
  into. Seeding it into a synthetic day row would manufacture
  numbers with known, unquantifiable distortions.
- `flow_executions` audit rows record rule fires, not presence.

**Recommendation: start at zero on day one.** If the owner wants
continuity anyway, that is an explicit policy DECIDE (§12) to seed
from `levels.voice_time` with the distortions above documented in
the release notes — this proposal does not recommend it, and the
seed must never be presented as measured voice time.

---

## 8. Privacy

Stored per pair per day: two snowflakes and two integer second
counts. Nothing else — no channel, no name, no timestamp finer than
a day, no content, no message text (§2). This is presence history at
day granularity: it reveals that a user was in voice in a guild on a
given day, and roughly how long. That is more than today's
memory-only design retains, and it is also exactly what the
condition semantics require.

Requirements if approved (implementation must include them; they are
part of this proposal, not follow-ups):

- Never copied into `flow_executions` or any audit/export surface;
  audit rows stay metadata+hashes (`core/flows.py:34-35` precedent).
- Not exposed as a template variable beyond the existing
  `voice_minutes`/`stream_minutes` condition inputs.
- A purge path: rows for a pair must be deletable when the owner
  requires it (member leaves guild / guild removed), wired into the
  same removal handling as other per-user flow data — **DECIDE**
  whether purge is automatic on member-leave or on demand.
- Retention: all-days sums (§4) mean rows cannot be deleted without
  changing condition semantics. If the owner adopts a trailing
  window instead, retention and the read window must change together.

---

## 9. Query / write cost caps

| Operation | Cost | Bound |
|---|---|---|
| Write | 1 MERGE upsert per `voice_leave` with ≥1 s to credit; 1 per stream-stop/switch-close with ≥1 s; 0 on join/start; 0 when delta floors to 0 | Same order as leveling's per-session-end write today (`Commands/leveling.py:983`); join/leave churn is Discord-rate-bound per pair, and sub-second churn writes nothing |
| Read | 1 aggregate SELECT per live `voice_leave` **only when** a loaded rule has a voice-time leaf and the feature gate is on (§4); 0 otherwise | PK-prefix scan over ≤~365 rows/pair/year |
| Memory | Tracker unchanged (4096-pair LRUs) + remainder/baseline pools under the same cap + bounded pending-flush retry set (§3.3) | No unbounded growth; the §1.1 eviction behaviour is unchanged for in-memory state |
| Periodic work | None in v1 (no hourly scan) | If the optional periodic flush is adopted: ≤ open pairs (≤4096) writes per interval, replacing leveling-style hourly sync cost |

No per-message queries, no per-tick polling, no full-table scans on
any path. The heaviest realistic load — a large guild with many
voice-time rules — is one indexed aggregate per voice leave, which
is the same shape as the existing per-event `count_flow_executions_today`
read (`core/database.py:2874`).

---

## 10. Alternatives considered

| Option | Verdict |
|---|---|
| **A. Keep in-memory v1** | Zero schema, zero cost, documented restart loss (today). Correct choice if voice-time conditions stay niche/draft-gated |
| **B. Reuse/add columns on `levels`** (`voice_time` + new `stream_time`) | Rejected again (§1.2): mixes reward eligibility/truncation into flow semantics, lifetime-only, leveling cog owns the table |
| **C. Persistent open sessions** (PHASE4 P1 `flow_voice_sessions`) | Preserves open segments across restart, but still needs a totals store for cumulative minutes — strictly more moving parts (session cleanup, stale-session sweeps). Revisit only if open-segment loss (§6) is deemed unacceptable |
| **D. This proposal: per-day totals, flush at close** | Recommended **iff** durability is wanted: one table, one upsert shape, one aggregate read, bounded costs. Accepts open-tail loss and zero backfill |

---

## 11. If approved — implementation sketch (for the approval record only)

Nothing in this section is implemented by this doc.

1. `core/database.py`: DDL in `_ensure_flow_tables` + `TABLE_PRIMARY_KEYS`
   entry (§2); accessor for the additive upsert and the day-sum read,
   modelled on `sum_flow_rewards` (`:3780-3801`) / `upsert_flow_actor_stamp`
   (`:3826-3835`).
2. `Commands/flows.py`: `_close` returns its delta; async flush at the
   §3.2 points; remainder/baseline/pending-retry accounting (§3.3, §4);
   read prefetch gated as in §4, mirroring `_reward_context` (`:2160`).
   `Events/voice.py` hook shape unchanged (never-raises, sync signature;
   scheduling is the cog's problem).
3. Gate: propose a **separate** `FLOW_VOICE_PERSISTENCE_ENABLED`
   (default OFF) for writes/reads, independent of
   `FLOW_VOICE_TIME_CONDITIONS_ENABLED` — persistence can be rolled
   back without touching condition gating, and vice versa. With
   persistence OFF, behaviour is exactly today's in-memory v1.
4. Tests in the neighbouring suites' style: flush-then-restart
   (new tracker instance, DB sum survives), double-count absence
   (flush + snapshot at `voice_leave`), remainder carry (two 30 s
   segments → 1 minute after persistence), DB-down retry, dry-run
   writes nothing, hop stripping unchanged, member/guild purge (§8).

---

## 12. Owner decision checklist

Approve/reject the whole proposal first; then the DECIDE items.
Recommended defaults are marked ▸.

- [ ] **Approve schema at all** — D (per-day totals) vs A (stay
      in-memory). ▸ Approve D only if restart-surviving totals are
      actually wanted; else stop here.
- [ ] **Eligibility meaning** — persist all presence (tracker today)
      ▸, or adopt leveling eligibility (PHASE4 D7; excludes AFK and
      deafened-without-stream; requires eligibility-transition
      tracking on the write path — materially more work).
- [ ] **Sum window** — lifetime all-days ▸ (preserves current
      semantics), or trailing 30/90-day window (requires retention
      policy below and changes condition meaning).
- [ ] **Day bucket** — UTC day of segment close, whole segment ▸;
      or split segments at midnight; or guild-local day.
- [ ] **Open-segment loss** — accept loss of the currently-open
      segment on restart ▸; or add periodic flush (hourly, cf.
      leveling sync); or adopt PHASE4 P1 persistent sessions instead.
- [ ] **Backfill** — start at zero on day one ▸ (honest; §7); or
      seed from `levels.voice_time` accepting the documented
      distortions (eligibility-filtered, truncated, no stream, no days).
- [ ] **DB read failure** — fall back to in-memory totals + loud log ▸;
      or fail closed (no match) like reward caps.
- [ ] **Failed-write retries** — bounded pending set, drop the
      *oldest* with a log ▸ (bound: 4096 pairs to mirror the tracker),
      or drop newest; either way never block the dispatch path.
- [ ] **Kill-switch** — separate `FLOW_VOICE_PERSISTENCE_ENABLED`,
      default OFF ▸ (independent rollback), or reuse
      `FLOW_VOICE_TIME_CONDITIONS_ENABLED`.
- [ ] **Privacy purge + retention** — auto-delete a pair's rows on
      member-leave/guild-remove ▸; retention period if a trailing
      window was chosen above (lifetime sums ⇒ keep all rows).
- [ ] **Table name** — `flow_voice_day_totals` ▸ (or rename now;
      renaming after creation is a migration).

---

*End of proposal. No schema or code change is made or authorized by
this document; implementation begins only on owner approval of §12.*
