# Deleted channel name stays permanent — walkthrough (2026-12-11)

User request: a deleted channel should appear in the panel as `Silinmis kanal (<kanal adi>)`;
even if the channel is deleted, its name should be kept in the DB.

## Impact analysis — channel_cache readers/writers

| Point | Status |
|---|---|
| `main.py` on_guild_channel_delete | BEFORE: hard `DELETE`. Taken via `night/channel-soft-delete` (4ee705d) cherry-pick (6ca5dc5): `deleted_at=SYSTIMESTAMP`, idempotent |
| `Events/server.py:75` listener | `mark_channel_deleted()` — already soft-delete |
| `core/database.py` bulk_sync (:395) | Already soft-delete; update_channel_cache restores it via MERGE with `deleted_at=NULL` (re-add) |
| `core/database.py:309` single log insert | Was embedding a `channel_name` snapshot in details |
| `core/database.py` bulk log (voice path) | Was EMPTY -> the same snapshot was added |
| API log JOIN (:906) | No `deleted_at` filter (correct), but returned empty when there was no name |
| API active channel list (:991) | `deleted_at IS NULL` — hides soft-deleted rows, preserved |
| API startup + bot init | The `deleted_at` column is added idempotentially (no schema change) |

## Changes

1. **Bot** (cherry-pick 6ca5dc5): on channel deletion the row is not deleted;
   `deleted_at` is marked; if the same channel returns, MERGE resets the column to NULL.
2. **API** (`web/api/main.py`, logs endpoint):
   - `channel_deleted` flag: `c.deleted_at IS NOT NULL` -> 1 (also in the admin_events
     column, via `t_c`).
   - COALESCE semantics: if the cache name is empty, the `channel_name` in the details snapshot
     is used; if the cache row really does not exist
     (`channel_cache_missing`) and a snapshot name exists, the channel counts as deleted.
     If the row exists but its name is empty, it counts as active (no wrong label).
   - In the old schema without a `deleted_at` column both queries fall back to the flagless
     legacy version (the existing get_channels pattern).
3. **Panel**: shared `web/dashboard/src/utils/channelLabel.js`
   (`channelDisplayLabel`, `resolveChannelName`). The Voice and Message
   pages propagate the flag; a deleted channel with a known name shows
   `Silinmis kanal (<ad>)`, and if the name exists nowhere, `Bilinmeyen Kanal`.
   On the Message page active channels keep the `# <ad>` prefix.

## Out of scope (known, not part of this work)

- `LogSystemLayout` filter labels and `TicketLogPage`/`InviteLogPage`
  grouping and `DiscordMention` resolution do not use the deleted-channel label
  (independent review note).
- The `global_stats` guild count has no `deleted_at` filter (it did not before either).

## Verification

- `pytest tests/test_channel_soft_delete.py tests/test_deleted_channel_name.py` — 11 passed
- `node --test web/dashboard/src/utils/channelLabel.test.mjs` — 4/4 passed
- `npm run build` (web/dashboard) — successful, labels present in the bundle
- `python -m py_compile main.py core/database.py web/api/main.py` — clean
- Full `pytest tests/` run: the `test_api_endpoints.py` collection
  cannot run without the `JWT_SECRET` env var, and `test_backend_oracle.py` cannot run since it requires a live Oracle
  (already so before this change).
- Independent sub-agent review: found 2 blockers (admin legacy fallback,
  the snapshot inference relying on row absence) — both fixed.
