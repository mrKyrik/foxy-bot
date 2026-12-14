# Data Layer — Developer Guide

**Date + Time:** 2026-12-11 12:12 (Asia/Istanbul)
**Scope:** `core/database.py`, Oracle Autonomous Database connection pool, `channel_cache` / `user_cache` / `roles` / `user_current_roles` caches, soft-delete (`deleted_at`), log name snapshot, all tables queried in the repo and their observed columns.
**Method:** This document was written by reading code only; every claim has been verified with a `file:line` reference. No code was changed (only this `.md` was added). Column lists were derived from `INSERT` / `UPDATE` / `MERGE` statements — **not** from `CREATE TABLE` definitions — because there is no schema-building `CREATE TABLE` / migration infrastructure in the repo (see §3 and §9). The full set of columns in the DB for tables read with `SELECT *` cannot be known from this repo.

---

## 1. Architecture summary

The single real database is **Oracle Autonomous Database**; the driver is `oracledb` (thin mode) (`core/database.py:5`, `requirements.txt:8`). SQLite is not actively used: there is no `import sqlite3` / `aiosqlite` in any `.py` file (the only match is a docstring, `core/database.py:366`). Nevertheless, the entire query layer is **written in the SQLite dialect** (`?` bind parameters, `LIMIT n`, `INSERT OR REPLACE`, `ON CONFLICT ... DO UPDATE`), and `Database._translate_query` (`core/database.py:259-355`) translates these to Oracle syntax at runtime (§5).

Two processes share the same Oracle pool but through different objects:

1. **Discord bot** — `bot.db = Database()` (`main.py:823`), `await bot.db.init()` (`main.py:824`). Commands (`Commands/`) and event listeners (`Events/`) call `bot.db.execute/fetchone/fetchall/executemany` and the specific cache/log methods.
2. **Web API** — `shared_db = Database()` (`web/api/main.py:391-392`). The API does **not use** the `Database.execute/fetchone/...` methods directly; it borrows the pool (`shared_db.pool.acquire()`, `web/api/main.py:549`) and the translator (`shared_db._translate_query(...)`, `web/api/main.py:414`) and works with its own `AsyncOracleCursor` / `AsyncOracleConnection` wrappers (§4.2).

Schema evolution is not a migration framework: there are three scattered, idempotent DDL points (`channel_cache.deleted_at` ALTER at bot and API startup, `bot_commands_registry` CREATE/ALTER in the `on_ready` flow, `ticket_settings.support_user_ids` ALTER attempt in the API) (§3.2).

Core design decisions:

- **Errors are sometimes swallowed, sometimes raised — inconsistently.** The generic `execute/fetchone/fetchall/executemany` raise errors (no try/except, `core/database.py:357-396`); the specific cache/role methods log and swallow errors (`core/database.py:508-622`); `log_db_event` swallows insert errors but also logs setting-check errors (`core/database.py:445-446,471-472`). When writing new code, choose knowing this distinction (§9).
- **Soft-delete exists only in `channel_cache`.** Rows are not deleted; `deleted_at` is marked, so historical log rows can continue to resolve channel names via JOIN (`core/database.py:544-546` comment, `main.py:644-659`).
- **The log snapshot is two-layered:** when a log is written, the channel name is embedded in the `details` JSON (`core/database.py:449-456`); when reading, the web API first looks at the live JOIN, and if not found, at the snapshot (`web/api/main.py:1110-1117`).

---

## 2. Data flow diagram (text)

```
STARTUP
  bot:  main.py:823-824  Database() -> init(ensure_schema=True)
                            -> create_pool_async(min=2,max=20,increment=2, ...)   core/database.py:205-215
                            -> _ensure_channel_cache_columns()  (deleted_at ALTER, idempotent)  :218-219,230-240
  api:  web/api/main.py:48 (lifespan) shared_db.init()  -> the same ALTER is attempted a second time  :52-56
  shutdown: bot main.py:832 / api web/api/main.py:69  -> Database.close()  core/database.py:242-257

BOT WRITE PATH (commands + events)
  Commands/*, Events/*, main.py
    -> bot.db.execute/fetchone/fetchall/executemany(query, *args)     core/database.py:357-396
         -> _translate_query(query)                                  :259-355  (?->:n, LIMIT->FETCH FIRST, MERGE/PLSQL)
         -> pool.acquire() -> cursor.execute -> conn.commit()        (commit present in execute/executemany)
    -> bot.db.update_*_cache(...) / log_*_event(...)                  :402-622  (specific SQL, errors mostly swallowed)

CACHE SYNC
  on_ready -> bg_sync_cache()  main.py:554-569
      every guild: update_role_cache (roles) -> bulk_sync_channel_cache (channels)
                 -> update_user_cache (members: name+avatar)
  at event time: channel create/delete/rename  main.py:640,655,666 ; Events/server.py:78,151
               member join/leave/role change   Events/members.py:202,245 ; Events/voice.py:37-38,73,86,132-133
               role sync command                  Commands/role_sync.py:50,54,65

SOFT-DELETE LIFECYCLE
  channel deleted -> mark_channel_deleted() or a direct UPDATE in main.py:655
                   SET deleted_at=SYSTIMESTAMP ... AND deleted_at IS NULL   (idempotent)
  bulk sync    -> bulk_sync_channel_cache: the same UPDATE for channels not in the list  core/database.py:550-561
  channel comes back (same ID) -> the update_channel_cache MERGE sets deleted_at=NULL  :533  (resurrection)
  a row is never hard-deleted

LOG FLOW (db_event_logs)
  event -> log_db_event(guild, event, setting_key, user, details, channel_id=None)  :423-472
            1) if there is no db_log_settings row, create it with INSERT OR IGNORE; if there is one and setting_key!=1, RETURN EARLY
            2) if there is no channel_id + dict details + channel_name: fetch the name from channel_cache, embed it in details (snapshot)  :450-454
            3) if details is a dict, json.dumps; otherwise str()  :457
            4) INSERT INTO db_event_logs ... SYSTIMESTAMP  (errors are logged and swallowed)  :460-472
  bulk path: log_db_events_bulk(events)  :474-506  (same snapshot, a single INSERT with executemany)
  read: web/api/main.py:1077-1117  LEFT JOIN channel_cache/user_cache/roles
            if the JOIN is empty, the details["channel_name"] snapshot; if neither exists, channel_deleted=1

WEB API READ PATH
  endpoint -> get_db_connection()  web/api/main.py:543-553
                if the pool is closed, shared_db.init(ensure_schema=False) (no DDL), then pool.acquire()
                error -> returns AsyncOracleConnection(None, None) (the caller must check for None)
            -> AsyncOracleCursor.execute: shared_db._translate_query + cursor.execute  :408-420
            -> fetchone/fetchall -> DBRow(cols, row)  :422-444 (error -> None/[] + print)
```

---

## 3. Connection pool, configuration, and schema evolution

### 3.1 Pool (`core/database.py:167-257`)

| Item | Line | Behavior |
|---|---|---|
| `Database.__init__` | 167-171 | `self.pool=None`, `self._pool_open=False`. `pool.opened` is tracked manually because in oracledb it means "number of open connections" (comment at 169-170). |
| `user_db` / `admin_db` (property) | 173-179 | Both return `self` (legacy alias for compatibility with the old SQLite API). ⚠️ There are places that call `user_db.executescript(...)` / `.commit()`, but these methods do **not exist** in the class (§9.1). |
| `init(ensure_schema=True)` | 181-224 | Idempotent: early return if `_pool_open and pool is not None` (188-189). `.env` is loaded twice (44-46 at module load, 196-197 here). `DB_USER`, `DB_PASSWORD`, `DB_DSN` are read from env (199-201). `oracledb.create_pool_async(min=2, max=20, increment=2, config_dir=WALLET_DIR, wallet_location=WALLET_DIR, wallet_password=DB_PASSWORD)` (205-215). On success `_pool_open=True`; if `ensure_schema`, `_ensure_channel_cache_columns()` is awaited (218-219). Error: the pool is reset, logged, and **raised** (220-224). Callers: `main.py:823-824`, `web/api/main.py:48` (lifespan), `:548` (lazy, `ensure_schema=False`), `tests/dbtools.py:37` (`ensure_schema=False`). |
| `is_pool_open()` | 226-228 | `pool is not None and _pool_open`. Sole caller: `web/api/main.py:547`. |
| `_ensure_channel_cache_columns()` | 230-240 | The single "migration". `ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)` (233). On error, if the message contains `00955` (ORA-00955) or `already exists`, it is silent; other errors are logged but **not raised**. |
| `close()` | 242-257 | First `self.pool=None`, `_pool_open=False` (prevents a closed pool from being mistaken as still "open" and raising DPY-1002), then `await pool.close()` on the old pool; error is warning only. Callers: `main.py:832`, `web/api/main.py:69`, `tests/dbtools.py:58`. |

Configuration notes:

- `WALLET_DIR` defaults to `core/wallet/` if the `KUMIHO_WALLET_DIR` env var is absent (`core/database.py:50`). The Web API hard-pins its own `WALLET_DIR` to `core/wallet` and ignores this env var (`web/api/main.py:383`) — but since the connection is already established via `core/database.py`, this is a dead constant.
- Pool sizes (2/20/2) are hardcoded in code; they cannot be set via env.
- `DATABASE_URL` is not used anywhere in the repo (0 matches). None of the DB variables exist in `.example-env`; the `WALLET_LOCATION`/`WALLET_PASSWORD` names in `README.md` are never read in code. ⚠️ Literal DB credentials were also found in `docs/Project_Report.md:21-23` — no values were written into this document; rotation and cleanup are required (§9.9).

### 3.2 Schema: there is no CREATE TABLE

There are **zero** `CREATE TABLE` statements in `core/database.py`. The DDL found across the repo:

| DDL | Location | Status in Oracle |
|---|---|---|
| `CREATE TABLE IF NOT EXISTS bot_commands_registry (command_name VARCHAR2(255) PK, category, description VARCHAR2(4000), default_access)` | `main.py:596-601` | `IF NOT EXISTS` is not Oracle syntax; `_translate_query` does not translate it → it errors, logged/swallowed at `main.py:621-622`. |
| `ALTER TABLE bot_commands_registry ADD default_access VARCHAR2(50) DEFAULT 'public'` | `main.py:605` | The column already exists in the CREATE; a separate ALTER is unnecessary, the error is swallowed. |
| `CREATE TABLE IF NOT EXISTS bot_bans / eco_bans (user_id TEXT PRIMARY KEY)` | `Commands/owner.py:208-213` | `TEXT` type + `IF NOT EXISTS` is SQLite syntax; moreover, since there is no `executescript` method, the call blows up with `AttributeError` (§9.1). |
| `ALTER TABLE channel_cache ADD (deleted_at TIMESTAMP)` | `core/database.py:233`, `web/api/main.py:56` | **The only working persistent DDL.** Attempted at both startups, ORA-00955 is swallowed. |
| `ALTER TABLE ticket_settings ADD COLUMN support_user_ids TEXT DEFAULT '[]'` | `web/api/main.py:1556` | `ADD COLUMN` + `TEXT` is SQLite syntax; it errors in Oracle and is silently swallowed. |

Conclusion: the remaining tables are assumed to be **created manually/externally** in Oracle; there is no version table, ordered migration script, or `.sql` file. See §8.2 for the pattern for adding a new column.

---

## 4. File-by-file description

### 4.1 `core/database.py` (646 lines)

**Module level (1-74)**

| Item | Line | Description |
|---|---|---|
| imports | 1-5, 42 | `logging, os, re, itertools, oracledb`. `from dotenv import load_dotenv` comes **after** the class definition (42) — odd but it works; at import time it has the side effect of calling `load_dotenv` twice (44-46). |
| `log` | 48 | `logging.getLogger(__name__)`. |
| `WALLET_DIR` | 50 | See §3.1. |
| `TABLE_PRIMARY_KEYS` | 52-74 | 21 tables → PK column lists (full list in §6.1). **Not a schema definition**; used only in `_translate_query`'s `INSERT OR REPLACE → MERGE` generation (`core/database.py:294`). |

**`DBRow(dict)` (7-36)** — converts oracledb rows into an `aiosqlite.Row`-like dict.

- `__init__(cols, vals)` (8-11): lowercases the column names and `zip`s them; raw `vals` is also stored in `self.vals`.
- `__getitem__(key)` (13-20): `int` → `vals[key]`; `str` → lowercase lookup; otherwise `KeyError` with the original key.
- `get(key, default=None)` (22-31): the same flexibility; otherwise `default`.
- `__contains__` (33-36): lowercase check for a `str` key.
- `__iter__` is deliberately not overridden (comment at 38-40): iteration is over dict keys; values are reached via `row.values()` / index / key.
- Callers: `core/database.py:374,386` (rowfactory), `web/api/main.py:429,441`, tests `tests/test_backend_oracle.py:15,37,57,82`.

**SQL segment helpers (76-159)** — protects text inside literals from transformation.

- `_split_sql_segments(query: str) -> list[(metin, korumali_mi)]` (76-121): marks single/double-quoted literals and identifiers (with `''`/`""` escaping), `--` and `/* */` comments as protected. **Unsupported:** Oracle q-escape `q'[...]'` (85; not used in the repo).
- `_apply_outside_literals(query, func)` (124-129): applies `func` only to unprotected segments.
- `_code_only(query)` (132-136): concatenation of code segments only; used in MERGE branch triggers.
- `_split_top_level_commas(text)` (139-159): splits on commas outside parentheses/literals (for separating MERGE column/value lists).
- Side effects: none (pure Python). No external callers; only inside this file.

**`Database._translate_query(query: str) -> str` (259-355)** — see §5.

**Generic CRUD (357-396)** — all apply `_translate_query` first:

| Method | Line | Parameter / Return | Side effect |
|---|---|---|---|
| `execute(query, *args)` | 357-363 | `query: str, *args` → `None` | `pool.acquire()` → `cursor.execute` → **`conn.commit()`**. No try/except; the error propagates to the caller. |
| `fetchone(query, *args)` | 365-376 | → `DBRow \| None` | **No** commit. Sets `conn.autocommit=False` (369) — risk of persistent side effect on a pooled connection (§9.4). `rowfactory` is assigned **after** execute (374). |
| `fetchall(query, *args)` | 378-388 | → `list[DBRow]` | No commit; **no** `autocommit` setting (inconsistent with fetchone, §9.4). rowfactory again after execute (386). |
| `executemany(query, data: list)` | 390-396 | `data` = parameter tuples → `None` | `cursor.executemany` → **commit**. |

**Specific methods (402-646):**

| Method | Line | What it does / SQL | Who calls it |
|---|---|---|---|
| `log_admin_event(guild_id, admin_id, action_type, target_id, reason="Belirtilmedi")` | 402-421 | First `log.info`, then `INSERT INTO admin_events (...) VALUES (..., SYSTIMESTAMP)`; ids are converted to `str()`. **No** try/except → the error propagates. | `Events/members.py:53,192,235,267,285`; `Events/moderation_events.py:66`; `Commands/administration/moderation.py:76` |
| `log_db_event(guild_id, event_type, setting_key, user_id, details, channel_id=None)` | 423-472 | (a) If `setting_key` exists, fetches the row from `db_log_settings`; if a row exists and `row[setting_key] != 1`, **early return (no insert)** (438-439); if no row, tries `INSERT OR IGNORE`, error swallowed (442-444). (b) Snapshot: if `channel_id` + dict `details` + no `channel_name`, fetches the name from `channel_cache` and embeds it in the JSON (450-454). (c) If dict, `json.dumps(ensure_ascii=False)`, else `str()` (457). (d) `INSERT INTO db_event_logs ... SYSTIMESTAMP`; error logged/swallowed (471-472). | 34 calls: `Events/messages.py:69,136`, `Events/server.py:62-234` (multiple), `Events/voice.py:94-188`, `Commands/tickets.py:150,263,376`, `Commands/private_voice.py:368,529,576`, `Events/applications.py:43,67`, `Events/invites.py:44,51,90,104`, `Events/members.py:176,219`, etc. |
| `log_db_events_bulk(events: list)` | 474-506 | Unpacks each element as a 5-tuple `(guild_id, event_type, user_id, details, channel_id)` (478); same snapshot as the single path (482-484); bulk INSERT via `executemany` (498-504); error logged/swallowed. On an empty list, `executemany` is called with empty data (oracledb behavior unclear). | `Events/voice.py:53-54` (with a `hasattr` check) |
| `update_user_cache(user_id: str, username: str, avatar_url: str\|None)` | 508-524 | Ready-made Oracle `MERGE INTO user_cache` (`:1..:3` binds, does not go through the translator); on match, updates `username/avatar_url/updated_at`; commit (522). All errors swallowed/logged. | `main.py:563` (startup bulk sync); `Commands/role_sync.py:50`; `Events/voice.py:37,73` |
| `update_channel_cache(guild_id: str, channel_id: str, channel_name: str)` | 526-542 | Ready-made `MERGE INTO channel_cache`; on match, `guild_id/channel_name/updated_at` + **`deleted_at=NULL`** (533 — resurrection); commit; error swallowed. | `main.py:640` (creation), `:666` (rename); `Events/voice.py:38,86,132-133`; internal call `core/database.py:548` |
| `bulk_sync_channel_cache(guild_id: str, channels: list[tuple[str,str]])` | 544-563 | First `update_channel_cache` for each channel (548); then **soft-delete**: `deleted_at=SYSTIMESTAMP` for channels not in the list (554); on an empty list, **all** of the guild's channels are marked (559). Error logged/swallowed. ⚠️ Each channel gets a separate acquire+commit → N+1 writes (§9.6). | `main.py:560` (startup background sync), `:633` (`on_guild_join`) |
| `mark_channel_deleted(channel_id: str)` | 565-572 | `UPDATE channel_cache SET deleted_at=SYSTIMESTAMP WHERE channel_id=? AND deleted_at IS NULL`; idempotent; error swallowed. | `Events/server.py:78` (also `main.py:655` does the same UPDATE directly) |
| `update_role_cache(guild_id, role_id, role_name)` | 574-581 | `INSERT OR IGNORE INTO roles` (translator → PL/SQL block); error swallowed. ⚠️ **The role name is never updated** (`INSERT OR IGNORE` semantics): if a role is renamed, the old name remains (§9.5). | `main.py:557`; `Commands/role_sync.py:54`; `Events/server.py:151` |
| `sync_user_roles_bulk(guild_id: str, data: list)` | 583-595 | `DELETE FROM user_current_roles WHERE guild_id=?` (589) + `executemany INSERT` (590-593). `data` format in the docstring: `(guild_id, user_id, role_id, role_name)`. ⚠️ Two separate commits → **not atomic**; if an error occurs in between, roles remain deleted. Error swallowed. | `Commands/role_sync.py:64-65` |
| `add_user_role(guild_id, user_id, role_id, role_name)` | 597-604 | `INSERT OR IGNORE INTO user_current_roles`; error swallowed. | `Events/members.py:202` |
| `remove_user_role(guild_id, user_id, role_id)` | 606-613 | `DELETE FROM user_current_roles WHERE guild_id=? AND user_id=? AND role_id=?`; error swallowed. | `Events/members.py:245` |
| `clear_user_roles(guild_id, user_id)` | 615-622 | `DELETE ... WHERE guild_id=? AND user_id=?`; error swallowed. ⚠️ **No external callers** — dead-code candidate. | — |
| `fetch_admin_events(guild_id: int, target_id: int\|None=None, limit: int=10) -> list[dict]` | 624-646 | Reads `admin_events` via `fetchall`; `ORDER BY timestamp DESC FETCH FIRST {limit} ROWS ONLY`. ⚠️ `limit` is embedded into the SQL via f-string, not a bind (633, 642). Truthy check on `target_id`: if `0` is passed, the filter is not applied (628). | `Commands/administration/moderation.py:767` |

Tables this file touches directly: `channel_cache, user_cache, roles, user_current_roles, admin_events, db_log_settings, db_event_logs`.

### 4.2 `web/api/main.py` — API-side wrapper (395-553)

`AsyncOracleCursor` / `AsyncOracleConnection` are defined here, **not** in `core/database.py`. The API layer borrows only the pool and the translator from `Database`.

| Item | Line | Description |
|---|---|---|
| `shared_db = Database()` | 391-392 | The single pool object shared by the API. |
| `AsyncOracleCursor.__init__(cursor)` | 396-398 | `_owner` starts as `None`. |
| `description` / `rowcount` (property) | 400-406 | `None` / `0` if there is no cursor. |
| `execute(query, params=())` | 408-420 | Converts `params` from list to tuple; **applies `shared_db._translate_query` (414)** — the API can also write in SQLite syntax. `RuntimeError` if there is no cursor. Error is logged and **raised**. Returns `self`. |
| `fetchone()` / `fetchall()` | 422-444 | Produces `DBRow(cols, row)` (429, 441). On error returns `None` / `[]`, does **not** raise (reports via `print`). |
| `close()` | 446-458 | Sets the cursor to `None`, removes itself from its owner's `_open_cursors` list. |
| `__aenter__` / `__aexit__` | 460-464 | `async with` support. |
| `AsyncOracleConnection` | 466-541 | `cursor()` (472-478, assigns `_owner` + registers in the list), `commit` (480-482), shortcut `execute/fetchone/fetchall` (484-514). |
| `get_db_connection()` | 543-553 | If not `is_pool_open()`, calls `shared_db.init(ensure_schema=False)` (547-548; no DDL on the request path); `pool.acquire()` (549). On error returns `AsyncOracleConnection(None, None)` — callers must perform a None check. |

The API's direct SQL on the cache tables (write paths are on the bot side; these are reads):

- `channel_cache`: lifespan ALTER (`:56`), guild count (`:879`), log JOIN (`:1083`), `admin_events` target-name JOIN (`:1147`), active channel list (`:1196,1202`).
- `user_cache`: user count (`:887`), log JOINs (`:951,967,1082,1145,1146`). **No** direct INSERT/UPDATE.
- `roles`: log JOINs (`:1084,1148`); `search_roles` fallback (`:1948`, role search from DB if there is no Discord API).
- `user_current_roles`: panel access check (`:323`); `/api/users/{guild}/{user}/roles` endpoint (`:1019-1023`).
- Log reading + snapshot consumption: `:1077-1117` (detail in the worked walkthrough in §7).

### 4.3 `main.py` — bot lifecycle and channel events

- `bot.db = Database(); await bot.db.init()` (`main.py:823-824`), `await bot.db.close()` on shutdown (`main.py:830-832`, inside `finally`).
- `bg_sync_cache()` (554-569): at startup, in the background, for each guild runs `update_role_cache` (all roles), `bulk_sync_channel_cache` (all channels), `update_user_cache` (all members: name+avatar).
- `on_guild_join` (633): immediately caches the new server's channels via `bulk_sync_channel_cache`.
- `on_guild_channel_create` (640): `update_channel_cache`. `on_guild_channel_update` (666): `update_channel_cache` if the name changed.
- `on_guild_channel_delete` (644-659): soft-delete UPDATE directly via `execute` (`:655`). The listener at `Events/server.py:78` does the same job via `mark_channel_deleted`; both are idempotent copies conditioned on `deleted_at IS NULL` (comment at 650-651).
- `bot_commands_registry` table: CREATE attempt (`:596-601`), `default_access` ALTER (`:605`), delete-and-refill on every startup (`:609-619`) — see the warnings in §3.2. Registry query with a `user_db` truthiness check at `:774-776`.

### 4.4 `Commands/` and `Events/` — consumers

Generic `execute/fetchone/fetchall` are used heavily on the bot side; `executemany` appears in only 3 places (`Commands/forms.py:714` form questions, `:719` form roles; `Events/members.py:81` bulk-saving the departed member's roles into `saved_roles`). Purposes by file:

| File | DB usage (representative) |
|---|---|
| `Commands/economy.py` | Balance/transfer/ban, `economy`/`economy_extras`/`eco_bans` CRUD (execute common; e.g. lines 139-1446) |
| `Commands/leveling.py` | XP/level/reward/setting; `levels, level_rewards, level_settings, level_ignores, level_multipliers` |
| `Commands/forms.py`, `Events/offline_forms.py`, `Events/applications.py` | `custom_forms, form_questions, form_roles, form_admin_roles, pending_offline_forms` |
| `Commands/tickets.py` | `ticket_settings, active_tickets`; `log_db_event` calls (150, 263, 376 — passes `channel_id`, snapshot is created) |
| `Commands/private_voice.py` | `private_voice_hubs, private_voice_rooms, private_voice_settings`; snapshotted logs (368, 529, 576) |
| `Commands/suggestions.py` | `suggestion_config, suggestions` |
| `Commands/administration/setup.py` | Server setup wizard; 42 `execute` calls (58-1133) |
| `Commands/administration/settings.py`, `db_settings.py` | `log_settings` / `db_log_settings` toggles; `db_settings.py:300` fetchall |
| `Commands/administration/permissions.py` | `command_permissions` CRUD |
| `Commands/administration/moderation.py` | `log_admin_event` (76), `fetch_admin_events` (767), `warns` |
| `Commands/role_sync.py` | `update_user_cache` (50), `update_role_cache` (54), `sync_user_roles_bulk` (65) |
| `Commands/owner.py` | Ban commands; ⚠️ `_ensure_ban_tables` (207-215) calls nonexistent `executescript/commit` (§9.1) |
| `Events/members.py` | Join/leave/role events: `log_admin_event` ×5, `add_user_role` (202), `remove_user_role` (245), `saved_roles` executemany (81) |
| `Events/moderation_events.py` | `log_admin_event` (66) |
| `Events/messages.py` | `log_db_event` (69, 136 — both pass `channel_id`, snapshot is created) |
| `Events/voice.py` | `update_user_cache` (37, 73), `update_channel_cache` (38, 86, 132-133), snapshotted logs (94-188), `log_db_events_bulk` (53-54) |
| `Events/server.py` | Channel/role events: `mark_channel_deleted` (78), `update_role_cache` (151), channel-less `log_db_event` calls (62-234 — snapshot is **not** created, name resolution falls back to the JOIN) |
| `Events/invites.py` | `log_db_event` (44, 51, 90, 104 — channel-less); ⚠️ the 7th positional argument at 44 lands in `channel_id` in the signature, semantics unclear (§9.7) |
| `core/checks.py` | `fetchone` (56) — command permission check; the sole DB consumer inside `core/`. `core/logger.py`, `core/embed.py`, `core/utils.py` do not touch the DB. |

### 4.5 Tests

- `tests/dbtools.py:28-52` — **not** a fake DB, live Oracle: `shared_db.init(ensure_schema=False)` (`:37`), `SELECT 1 FROM DUAL` verification. If `ensure_pool(require=True)` is unreachable, `SkipTest`; if `False`, continues silently. `close_pool()` `:55-60`. Users: `tests/test_backend_oracle.py:26,31`, `tests/test_api_endpoints.py:29,37`. Policy: `STATE.md:15` — tests are read-only against live Oracle; if there is no connection, Oracle tests skip.
- `tests/test_backend_oracle.py` — `_translate_query` and `DBRow` contract tests (translation table at lines 92-250).
- `tests/test_channel_soft_delete.py:18-19,49-60,64-74` — absence of hard-delete + resurrection.
- `tests/test_deleted_channel_name.py:25,37-40` — snapshot writing + bulk path.
- `tests/test_api_db_wrapper.py:25,48,64,82` — `FakeCursor/FakeConn/FakePool` and fake `get_db_connection`.
- `tests/test_rank_panel.py:94` `FakeDB`; `tests/test_webapi_error_leak.py:262-269` fake connection patch; `tests/test_voice_owner_fail_closed.py:43` `AsyncMock`; `tests/test_cors_origins.py:25-27` fake module injection if `oracledb` is absent.

---

## 5. `_translate_query` contract (`core/database.py:259-355`)

Queries are written in the SQLite dialect; the translator touches only **code segments** (literals/identifiers/comments are preserved, §4.1 segment helpers). Order:

1. **LIMIT → FETCH FIRST** (275-282): `LIMIT <number>` → `FETCH FIRST <number> ROWS ONLY`; `LIMIT ?` → `FETCH FIRST ? ROWS ONLY`.
2. **`elif` chain** (287, 312, 316) — only one of the three branches is entered:
   - `INSERT OR REPLACE INTO t (cols) VALUES (vals)` → `MERGE INTO` (288-309). If the PK is not in `TABLE_PRIMARY_KEYS`, the **first column** is assumed (294). In WHEN MATCHED, columns other than the PK are updated; if there is no column to update, the matched_clause stays empty.
   - `INSERT OR IGNORE INTO ...` → `BEGIN INSERT ...; EXCEPTION WHEN DUP_VAL_ON_INDEX THEN NULL; END;` (313).
   - `INSERT ... ON CONFLICT(cols) DO UPDATE SET ...` → `MERGE INTO` (317-339); the `excluded.` → `s.` transformation protects literals (331).
3. **`level` → `"LEVEL"`** (344-347): because `LEVEL` is a reserved word in Oracle. Thanks to the `\blevel\b` boundary, `levels`, `level_rewards`, `permission_level` are unaffected.
4. **`?` → `:1, :2, ...`** (350-354): with a counter; a `?` inside a literal does not consume the counter.

Limitations (from the code): branch triggers are checked via `_code_only`, but the regexes run over the entire `query` (288, 313, 317); in the `ON CONFLICT` branch, `updates` is the whole remainder of the query (323) — risk of covering a trailing `;` or a second statement. Callers: `execute/fetchone/fetchall/executemany` (359, 367, 380, 392) and on the web side the sole consumer `web/api/main.py:414`. When writing a new query, see §8.3.

---

## 6. Tables and columns

⚠️ **Warning:** The column lists below were derived not from `CREATE TABLE` but from `INSERT` / `UPDATE` / `MERGE` statements in the repo (there is no schema definition in the repo, §3.2). Columns read via `SELECT *` and columns that exist in the DB but never appear in code do not show up in this list. Type information (VARCHAR2/number/timestamp) cannot be known from this repo; PK composition is from `TABLE_PRIMARY_KEYS` (`core/database.py:52-74`), the rest is observation.

### 6.1 PK map (`TABLE_PRIMARY_KEYS`, `core/database.py:52-74`) — 21 tables

| Table | PK columns |
|---|---|
| `private_voice_hubs` | guild_id |
| `custom_forms` | guild_id, form_id |
| `form_admin_roles` | guild_id |
| `ragepoints` | guild_id, user_id |
| `level_rewards` | guild_id, level |
| `suggestion_config` | guild_id |
| `private_voice_settings` | user_id |
| `command_permissions` | guild_id, command_name |
| `roles` | guild_id, role_id |
| `user_cache` | user_id |
| `channel_cache` | channel_id |
| `ticket_settings` | guild_id |
| `log_settings` | guild_id |
| `db_log_settings` | guild_id |
| `level_settings` | guild_id |
| `levels` | user_id, guild_id |
| `saved_roles` | user_id, guild_id, role_id |
| `temp_bans` | guild_id, user_id |
| `eco_bans` | user_id, guild_id |
| `level_ignores` | guild_id, channel_id |
| `user_current_roles` | guild_id, user_id, role_id |

Note: `conflict` target columns are **guessed** from `TABLE_PRIMARY_KEYS`; if they don't match the actual PK in the DB, MERGE updates the wrong row (especially `eco_bans`: the PK map says `(user_id, guild_id)` while the definition at `Commands/owner.py:212` says only `user_id` — §9.3).

### 6.2 Observed columns (from INSERT/UPDATE/MERGE)

| Table | Observed columns | Note |
|---|---|---|
| `active_tickets` | ticket_id, guild_id, channel_id, owner_id, claimed_by, status, reason | |
| `admin_events` | guild_id, admin_id, action_type, target_id, reason, timestamp | `core/database.py:417-418` |
| `admin_notes` | guild_id, user_id, admin_id, added_by, note | |
| `bot_bans` | user_id | Definition `Commands/owner.py:208-210` (SQLite syntax, doesn't work) |
| `bot_commands_registry` | command_name, category, description, default_access | `main.py:596-601,605` |
| `channel_cache` | channel_id, guild_id, channel_name, updated_at, deleted_at | MERGE `core/database.py:528-535`; `deleted_at` later via ALTER (§3.2) |
| `command_permissions` | guild_id, command_name, is_enabled, allowed_roles | Web docs also mention `allowed_channels` — not verified in code |
| `custom_forms` | guild_id, form_id, title, form_type, channel_id, action_target, auto_approve | |
| `db_event_logs` | guild_id, event_type, user_id, details, channel_id, timestamp | `core/database.py:462-463`; `details` is JSON or plain text |
| `db_log_settings` | guild_id + per-event setting columns (`row[setting_key]`) | Setting column names are dynamic in code; the full set is known only from the DB |
| `eco_bans` | user_id (+ guild_id according to the PK map) | See the warning in §6.1 |
| `economy` | guild_id, user_id, wallet, bank, daily_cooldown, work_cooldown, hunt_cooldown, fish_cooldown, mine_cooldown, rob_cooldown, padlock_active | |
| `economy_extras` | guild_id, user_id, married_to, farm_crop, farm_time, farm_watered, custom_title_text, last_message_time | |
| `form_admin_roles` | guild_id, role_id | |
| `form_questions` | guild_id, form_id, question_text | |
| `form_roles` | guild_id, form_id, role_id | |
| `global_profiles` | user_id, color_hex | |
| `inventory` | guild_id, user_id, item_id, quantity | |
| `level_ignores` | guild_id, channel_id | |
| `level_multipliers` | guild_id, role_id, multiplier | |
| `level_rewards` | guild_id, level, role_id | `level` becomes `"LEVEL"` in the translator (§5) |
| `level_settings` | guild_id, min_xp, max_xp, level_channel_id | |
| `levels` | user_id, guild_id, xp, level, message_count, voice_time | |
| `log_settings` | guild_id (+ dynamic setting columns) | Do not confuse with `db_log_settings` |
| `panel_access_controls` | guild_id, target_type, target_id, permission_level | Appears only in web docs + API queries |
| `pending_actions` | guild_id, action_type, target_user_id, reason | |
| `pending_offline_forms` | guild_id, submitter_id, channel_id, embed_json, publish_at, publish_mode | |
| `private_voice_hubs` | guild_id, hub_id, category_id | |
| `private_voice_rooms` | channel_id, owner_id, live_data, log_message_id | |
| `private_voice_settings` | user_id, room_name, user_limit, bitrate, is_hidden, is_locked | |
| `ragepoints` | guild_id, user_id, points | |
| `roles` | guild_id, role_id, role_name | `core/database.py:577`; name is never updated (§9.5) |
| `saved_roles` | user_id, guild_id, role_id | `Events/members.py:81` |
| `suggestion_config` | guild_id, channel_id | |
| `suggestions` | guild_id, author_id, message_id, text, status, reason | |
| `ticket_settings` | guild_id, admin_role_id, support_role_id, category_id, log_channel_id, panel_channel_id, panel_title, panel_desc, ticket_counter, support_user_ids | The `support_user_ids` ALTER doesn't work (§3.2) — if the column isn't in the DB, the code path errors |
| `upload_tokens` | token, user_id, expires_at | |
| `user_cache` | user_id, username, avatar_url, updated_at | `core/database.py:510-517` |
| `user_current_roles` | guild_id, user_id, role_id, role_name | `core/database.py:591` |
| `warns` | guild_id, user_id, mod_id, reason | |
| `web_actions` | action_id, guild_id, action_type, payload, status | |

Tables that appear in queries but are not in the PK map: `admin_events`, `db_event_logs`, `active_tickets`, `admin_notes`, `economy`, `economy_extras`, `inventory`, `form_questions`, `form_roles`, `global_profiles`, `level_multipliers`, `panel_access_controls`, `pending_actions`, `pending_offline_forms`, `private_voice_rooms`, `suggestions`, `upload_tokens`, `warns`, `web_actions`, `bot_bans`, `bot_commands_registry`.

---

## 7. Worked walkthrough (worked examples)

### 7.1 Channel deletion → name resolution in logs

1. A channel is deleted in Discord. Two listeners fire at the same time:
   - `main.py:644-659` `on_guild_channel_delete` → `bot.db.execute("UPDATE channel_cache SET deleted_at = SYSTIMESTAMP WHERE channel_id = ? AND deleted_at IS NULL", ...)` (`:655`). The translator turns `?` into `:1`; `execute` commits.
   - `Events/server.py:76-78` → `bot.db.mark_channel_deleted(channel_id)` (`core/database.py:565-572`) — the same UPDATE, an idempotent copy.
2. The row is **not deleted**; `deleted_at` is marked. Log rows can keep JOINing on `channel_id`.
3. If a channel with the same ID is later created: the channel creation event calls `update_channel_cache` (`main.py:640`); the MERGE matched branch sets `deleted_at = NULL` (`core/database.py:533`) → the row is resurrected. Test: `tests/test_channel_soft_delete.py:64-74`.
4. Bulk sync applies the same semantics: `bulk_sync_channel_cache` (`core/database.py:544-563`) marks the `deleted_at` of channels not in the list; an empty list = mark all of the guild's channels (careful, §9.6).

### 7.2 Writing an event to the log (including snapshot)

1. `Events/messages.py:69` calls `log_db_event(guild_id, ..., setting_key, user_id, details_dict, channel_id)`.
2. `core/database.py:432-447`: if there is no guild row in `db_log_settings`, creates it via `INSERT OR IGNORE`; if a row exists and `row[setting_key] != 1`, returns early — **nothing is written**.
3. `core/database.py:450-456`: if `details` is a dict without `channel_name` inside, fetches the name via `SELECT channel_name FROM channel_cache WHERE channel_id = ?` and sets `details = {**details, "channel_name": _row[0]}`. This snapshot ensures the name remains in the log even if the channel is later deleted.
4. `details` is converted to JSON (457) and `INSERT INTO db_event_logs ... SYSTIMESTAMP` runs (460-470). On error only the error is logged (471-472) — the event itself is unaffected.

### 7.3 Reading logs in the Dashboard

1. The API endpoint takes the pool via `get_db_connection()` (`web/api/main.py:543-553`).
2. The query LEFT JOINs `db_event_logs` with `channel_cache`, `user_cache`, `roles` (`:1077-1084`).
3. `web/api/main.py:1110-1117`: if `channel_name` came from the JOIN it uses that; otherwise it uses the snapshot `channel_name` in the `details` JSON; if neither exists, it marks `channel_deleted=1`.
4. The Dashboard side shows this label via `web/dashboard/src/utils/channelLabel.js:8` and its callers (`layouts/LogSystemLayout.jsx:103`, `components/UserLookPanel.jsx:158`, `pages/InviteLogPage.jsx:29`, `pages/TicketLogPage.jsx:44`).

Channel-less `log_db_event` calls (e.g. `Events/server.py:62-234`, `Events/invites.py:44-104`) produce no snapshot; for these events name resolution depends solely on the JOIN, and if the channel row is missing (if the row doesn't exist at all — even a soft-deleted row is still found by the JOIN) the name is lost.

---

## 8. Step-by-step guide for frequent changes

### 8.1 Adding a new table

1. Create the table externally in Oracle (there is no migration in the repo, §3.2). Do not write `CREATE TABLE IF NOT EXISTS` — it doesn't work in Oracle and the translator doesn't translate it either.
2. If you will use `INSERT OR REPLACE`, add the table to `TABLE_PRIMARY_KEYS` (`core/database.py:52-74`) with its **real PK**; if you don't, the PK is assumed to be the first column (294) and MERGE may match incorrectly.
3. If you prefer the `ON CONFLICT(cols)` pattern, verify that the conflict target is the real unique constraint/PK (the translator does not compare it against DB constraints).
4. Test: a translation test in the style of `tests/test_backend_oracle.py` + live, read-only verification via `tests/dbtools.py`.

### 8.2 Adding a new column (idempotent ALTER pattern)

The only working example is `core/database.py:230-240`; copy the pattern:

1. Add it to the `Database.init(ensure_schema=True)` path so it is attempted once at startup (or on the web side in lifespan, `web/api/main.py:48-56`).
2. SQL: `ALTER TABLE <table> ADD (<column> <type>)` — Oracle parenthesized form; do not use the `ADD COLUMN` / `TEXT` SQLite forms (the faulty example at `web/api/main.py:1556`).
3. Swallow the error, but only for ORA-00955 / `already exists`; log other errors, do not raise them (so the rest of init continues). Remember that tests use `ensure_schema=False` — column tests require a live DB.
4. While something reads the column, first consider the no-write path (fallback): the legacy fallbacks in the web API (`web/api/main.py:1091-1096`, `:1155-1160`, `:1199-1204`) are examples of this pattern.

### 8.3 Writing a new SQL query

1. Write in the SQLite dialect: `?` binds, `LIMIT n`, and if needed `INSERT OR REPLACE/IGNORE` or `ON CONFLICT`. The translator (§5) handles it.
2. You may use `?`, `LIMIT 10`, `level` inside literals — segment protection won't touch them. But do not use q-escape (`q'[...]'`), it is unsupported (85).
3. Because of the `elif` chain, do not use multiple branches in a single query (e.g. both `INSERT OR REPLACE` and `ON CONFLICT`); do not write `;` / a second statement after the `SET` part of `ON CONFLICT` (323).
4. If you use a column named `level`, know that the translator will turn it into `"LEVEL"`; in other table/column names the `\blevel\b` boundary protects them.
5. Never embed values via f-string (see the `limit` flaw in `fetch_admin_events`, §9.2); use binds.
6. On the bot side use `await bot.db.execute/fetchone/...`; on the web side do not invent a new method — follow the `get_db_connection()` pattern via `AsyncOracleCursor.execute` (`web/api/main.py:543-553`).

### 8.4 Adding a new log event

1. Call `log_db_event(guild_id, event_type, setting_key, user_id, details, channel_id=...)` (`core/database.py:423-472`).
2. Make sure `@setting_key` uses the corresponding 1/0 column in `db_log_settings`; if there is no row, the key is silently treated as on (`:440-444` — an insert is attempted on the first call, then the default is on).
3. If you need the channel name, pass `channel_id` and make `details` a dict; the snapshot is embedded automatically (450-456). If you don't pass `channel_id`, the snapshot is **not** created.
4. If writing in bulk, use `log_db_events_bulk` (`:474-506`): elements are 5-tuples; the same snapshot exists on the bulk path too (§7.2).
5. For an admin/moderation action use `log_admin_event` (`:402-421`) — know that it does not swallow errors; catch them on the caller side if needed.

### 8.5 Adding/changing data in cache fields

- Writes to `user_cache` / `channel_cache` follow the MERGE pattern (`core/database.py:510-535`, binds `:1..:n`). For a new field, update all three branches of the MERGE: `USING`/`WHEN MATCHED`/`WHEN NOT MATCHED`.
- When adding a new field to `channel_cache`, do not break the soft-delete resurrection semantics (`deleted_at=NULL`, 533).
- There is **no** name update in `roles` (`INSERT OR IGNORE`, 577): if you want to reflect role name changes, you must consciously change this semantics and test it (§9.5).
- Bulk sync of `user_current_roles` is not atomic (589-593): for security-critical use, account for the DELETE+INSERT separate commits first (§9.6). For instantaneous updates use `add_user_role`/`remove_user_role` (597-613).
- Caller-less `clear_user_roles` (615-622) and `admin_db` (178-179) are dead API; do not base new code on them.

### 8.6 Changing soft-delete semantics

1. There are three write paths, update all three: `mark_channel_deleted` (`core/database.py:565-572`), the direct UPDATE at `main.py:655`, `bulk_sync_channel_cache` (544-563).
2. Read sides: active channel list `web/api/main.py:1196` (`deleted_at IS NULL`), deleted flag `:1079,1142`, resurrection `core/database.py:533`.
3. Do not hard-delete rows: historical log names rely on JOIN/snapshot, and the rule in memory is the same (rows must not be `hard-delete`d, `deleted_at` is the soft-delete).
4. Tests: `tests/test_channel_soft_delete.py`, `tests/test_deleted_channel_name.py`.

---

## 9. Known risks (verified from code)

1. **Broken call at `Commands/owner.py:207,215`:** `_ensure_ban_tables` calls `self.db.user_db.executescript(...)` and `.commit()`; `user_db` returns `self` but `Database` has no such methods → `AttributeError` at call time. The ban tables (`bot_bans`, `eco_bans`) are additionally defined with SQLite `TEXT` + `CREATE TABLE IF NOT EXISTS` syntax; they don't work in Oracle. `_ensure_ban_tables` is called before the ban commands (`owner.py:141,157,171,187`).
2. **`limit` f-string embedding in `fetch_admin_events`** (`core/database.py:633,642`): safe if the caller passes an int; there is no type enforcement. In the same file, `target_id=0` gets caught by the truthy check (628).
3. **PK map assumption:** in a table not in `TABLE_PRIMARY_KEYS`, `INSERT OR REPLACE` → PK = first column (294). The `eco_bans` PK contradiction is in §6.1.
4. **`conn.autocommit=False` in `fetchone`** (`core/database.py:369`): may have a persistent side effect on a pooled connection; absent in `fetchall` — an inconsistency. Also, assigning `rowfactory` after execute (374, 386) works in practice because it happens before fetch, but it is a fragile ordering.
5. **`update_role_cache` does not update the role name** (`core/database.py:577`, `INSERT OR IGNORE`): if a role is renamed, `roles.role_name` stays old; log JOINs show the old name.
6. **Non-atomic bulk operations:** `sync_user_roles_bulk` DELETE+INSERT, two commits (589-593) — if an error occurs in between, the guild's roles remain partially/completely deleted. `bulk_sync_channel_cache` does a separate acquire+commit per channel (N+1); an empty list soft-deletes all of the guild's channels (559) — callers at `main.py:560,633` must ensure the list is really non-empty.
7. **`log_db_event` signature drift:** some callers pass a 7th positional argument (e.g. `Events/invites.py:44` `invite.inviter`); according to the signature this lands in `channel_id` — the semantic ambiguity must be verified on the caller side.
8. **Swallowed errors / silent failures:** specific cache methods swallow errors (508-622); `log_db_event` swallows setting-check and insert errors (445-446, 471-472). If a cache silently empties, symptoms (unnamed channels in logs) are noticed late. The ALTER at `web/api/main.py:1556` and the CREATE at `main.py:596` also fail silently.
9. **No schema versioning + secret risk:** apart from the scattered DDL in §3.2, the schema is maintained manually in the DB; there is a drift risk between code and DB (e.g. `ticket_settings.support_user_ids`). Also, literal DB credentials were found in `docs/Project_Report.md:21-23` and in the web docs (`web/docs/docs/1-baslangic/kurulum.mdx:38-40`, `hakkinda.mdx:166-168`) — rotation/cleanup recommended (no values were written into this document).
10. **`create_pool_async` return in `init`:** the return is assigned to `self.pool` without awaiting (205-215). Depends on oracledb version behavior; cannot be verified from this file — this is the first place to check when upgrading the version.
11. **Translator regex limits:** branch regexes run over the whole query, the `updates` part of `ON CONFLICT` runs to the end of the query (323). Risk of mistranslation in multi-statement / trailing-syntax queries (§5).
12. **Web-side error asymmetry:** `AsyncOracleCursor.execute` raises errors while `fetchone/fetchall` return `None`/`[]` (`web/api/main.py:408-444`); `get_db_connection` returns `AsyncOracleConnection(None, None)` on error (553) — if the caller doesn't perform a None check, secondary errors occur.

---

## 10. Verification note

While writing this document, `core/database.py` (646 lines) was read in full; the claims in §4.2-4.5 and §6 were verified with a repo-wide `CREATE TABLE` / `ALTER TABLE` scan, `TABLE_PRIMARY_KEYS` usage, and a grep inventory of specific-method callers. No code file was changed; `.env` content was not read, and no secret value was written into this document. Ambiguous points (§3.1 pool return, §9.7 signature drift) are explicitly marked instead of guessed.
