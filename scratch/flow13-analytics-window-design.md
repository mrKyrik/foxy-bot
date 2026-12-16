# FLOW13 analytics time-window buckets — DESIGN ONLY (not implemented)

Date: 2026-12-16 · Branch context: `night/flow13-retention2` (retention prunes landed here; buckets deliberately did not)
Inputs: P06-F5 (unbounded `channel_message_stats`/`db_event_logs`), P27-3 (`last_active` fetched but discarded; "most active" is all-time).
Status: proposal. No schema, writer, API, or UI change in this task beyond the all-time caption + `last_active` rendering.

## 1. Problem in one paragraph

`channel_message_stats(guild_id, channel_id, user_id, message_count, updated_at)` is a single cumulative counter per triple. `updated_at` is only the *last* counted message. From this shape, "messages in the last 30 days" is mathematically uncomputable — the per-day distribution of `message_count` was never recorded. Any true period ranking (P27's "is this member active *now*?") requires a new daily-bucket table written from deploy day forward. History before deploy cannot be backfilled (§4).

## 2. Writer hot-path cost (the deciding constraint)

Current writer, per non-bot guild message (`Commands/analytics.py:296-306` → `Database.increment_channel_message_stat`, core/database.py):

1. `INSERT OR IGNORE ... (..., 0)` — 1 round trip
2. `UPDATE ... SET message_count = message_count + 1, updated_at = SYSTIMESTAMP` — 1 round trip

That is already 2 writes on the hottest path in the bot (every guild message). A naive bucket writer adds a third per-message upsert:

3. MERGE/upsert into `channel_message_daily_stats` on `(guild, channel, user, day)` incrementing that day's count.

Options:

| Option | Extra cost per message | Loss/duplication risk |
|---|---|---|
| A. Per-message bucket MERGE | +1 round trip (+~50% writer queries); key includes day so mostly appends to today's partition | None beyond existing |
| B. In-memory aggregation, flush every 60s (`executemany` MERGE per dirty triple-day) | ~0 amortized; one batched round trip per minute regardless of volume | Crash/restart loses ≤60s of counts (counters are advisory stats, not billing — acceptable, must be documented) |
| C. Update bucket row inside the existing UPDATE (same statement, second table can't be joined in an UPDATE) | Not possible in one SQL statement on Oracle/SQLite dialect here | — |

**Recommendation: B.** Keep the existing cumulative UPDATE untouched (all-time totals and activity roles keep working exactly as today), accumulate bucket deltas in a dict keyed `(guild, channel, user, day)` in the analytics cog, flush via `executemany` MERGE every 60s and on cog unload. Day rollover is free (key contains the date). Flush failure: log-and-keep (retry next tick) rather than drop, bounded by dict size = distinct triple-days per minute. This keeps the hot path at today's 2 queries and removes per-message latency sensitivity.

Note the flush writes to Oracle semantics: MERGE … WHEN MATCHED UPDATE / NOT MATCHED INSERT (pattern already used by `update_user_cache`), translated for the SQLite test dialect the same way other MERGEs are handled (or an INSERT … ON CONFLICT path guarded by dialect flag — the retention tests' fake-pool translator is the precedent to extend).

## 3. Table shape

```sql
CREATE TABLE channel_message_daily_stats (
    guild_id     VARCHAR2(20) NOT NULL,
    channel_id   VARCHAR2(20) NOT NULL,
    user_id      VARCHAR2(20) NOT NULL,
    activity_day DATE         NOT NULL,          -- TRUNC(message time)… see tz note
    message_count NUMBER(10)  DEFAULT 0 NOT NULL,
    PRIMARY KEY (guild_id, channel_id, user_id, activity_day)
)
```

- Cardinality: one row per active triple per day. A 10k-member guild with 50 active channels is bounded by messages/day distinct triples — in practice far below the cumulative table's lifetime size, and daily rows are prunable (below).
- Index beyond PK: `(guild_id, activity_day, user_id)` for windowed member sums; PK prefix already serves channel sums by guild. Add only if EXPLAIN shows the need (YAGNI until measured).
- Timezone: bucket by **UTC day** (`TRUNC(SYSTIMESTAMP)` is DB-local; state the choice explicitly). Per-guild local-day bucketing needs a guild tz source that does not exist today — do not invent one in this feature. Window queries use `activity_day >= TRUNC(SYSTIMESTAMP) - ?`.
- Retention: prune buckets older than the largest offered window (e.g. 365d) via the same `_prune_older_than` helper as `prune_old_channel_stats`, column `activity_day`, same `FLOW_STATS_RETENTION_DAYS` knob or a dedicated `FLOW_STATS_BUCKET_RETENTION_DAYS`. Cumulative table keeps its own prune (§retention2) unchanged.
- `last_active` derivation improves for free: `MAX(activity_day)` per user once buckets exist, but keep cumulative `MAX(updated_at)` until then (already rendered in UI from this task).

## 4. Backfill: impossible for history (state this in UI/API)

The cumulative table stores only the lifetime sum and last-touch time. For a row with `message_count = 5000, updated_at = yesterday`, the honest statement is "5,000 messages at some point up to yesterday" — no algorithm recovers the daily split. Consequences:

- Windows are only honest from bucket-deploy date. A "last 30 days" query run before 30 days of buckets exist must say so (see §5 `window_complete` flag), not silently return partial sums dressed as a full window.
- Optional opening-balance snapshot: at deploy, write one synthetic bucket row per triple? **Rejected** — injecting `message_count` into day-0 would fabricate a spike on deploy day and poison every window containing it. Instead, windowed totals simply exclude pre-deploy history; the UI labels the window's start date. All-time view continues to use the cumulative table, so no information is lost on the default screen.
- Deleted-channel/departed-member rows (P27-2) stay in both tables by design (historical record); buckets do not change that semantics.

## 5. API shape

`GET /api/analytics/{guild_id}?limit=10&window_days=30`

- `window_days` absent or `0` → today's behaviour exactly (cumulative table, all-time). This is the default; existing clients/tests unchanged.
- `window_days > 0` (clamp 1..365, same clamp helper style as `clamp_top_limit`) → sums over buckets:
  - `top_channels`: `SELECT channel_id, SUM(message_count) FROM channel_message_daily_stats WHERE guild_id=? AND activity_day >= TRUNC(SYSTIMESTAMP)-? GROUP BY channel_id`
  - `top_members`: same grouped by `user_id`, plus existing `last_active` from the cumulative summaries (unchanged field).
- Response gains two fields (additive, backward-compatible):
  ```json
  {"window_days": 30, "window_complete": true, "window_from": "2026-11-16", ...}
  ```
  `window_complete=false` when `window_from` precedes the earliest bucket day present for that guild (or a recorded deploy epoch). UI then shows "data from <date>" instead of implying a full window.
- Errors degrade like today: members query failure ⇒ `[]` (existing swallow); do not 500 the endpoint for a missing bucket table pre-migration — `_ensure_*` creates it at startup like `_ensure_analytics_tables`.

## 6. UI shape

- Period selector on AnalyticsPage: `All time | 7d | 30d | 90d` (segmented control, `?window_days=`), default **All time** (current behaviour + the new "All-time totals" caption from this task).
- When a window is selected: caption switches from "All-time totals" to e.g. "Last 30 days"; if `window_complete=false`, append "(since <date>)" — honesty is the whole feature.
- `last_active` relative rendering (landed in this task) stays in all modes; under a window it doubles as the "still active?" check.
- OverviewPage top-channels keeps all-time (no selector) — it is a summary card, not the analysis surface.

## 7. Interaction with this task's retention prunes

- `prune_old_channel_stats` (by `updated_at`) and a future bucket prune are independent: a triple silent >365d loses its cumulative row *and* its buckets age out on the same horizon. If bucket window max (365) equals stats retention (365), both expire coherently. If an operator sets `FLOW_STATS_RETENTION_DAYS=0` (off), buckets should also default to keeping — tie bucket retention to the same knob unless §3's dedicated knob is chosen.
- Caption honesty caveat to keep in mind when implementing windows: with retention on (default), "all-time" cumulative totals already exclude triples silent >365d. The windowed view inherits the same caveat for pre-deploy history (§4). Both are bounded-history views; the labels in this task ("All-time totals" + per-member `last_active`) remain the truthful minimum.

## 8. Verdict

**GO, with option B (batched flush) — but as its own task, not folded into retention.** Cost is one small table, one buffered writer path, one optional query param. The value (true "active now" ranking, P27's core question) is real and the cumulative table cannot ever answer it. The hard limits are equally clear: per-message upsert (option A) should be rejected on hot-path grounds; pre-deploy history is unrecoverable and must be labelled, not faked. Estimated scope: `core/database.py` (ensure + flush + prune + windowed getters), `Commands/analytics.py` (buffer/flush task), `web/api/main.py` (param + fields), `AnalyticsPage.jsx` (selector) + locale keys x5, tests mirroring `test_stats_log_retention.py` / `test_analytics_g17.py`. No migration of existing rows.
