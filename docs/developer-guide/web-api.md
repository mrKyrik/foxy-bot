# Web API Developer Guide — `web/api/main.py`

**Date and Time:** 2026-12-11 12:12 (Asia/Istanbul, TSS)
**Scope:** All routes in `web/api/main.py` (2245 lines), authentication
(JWT / Discord OAuth callback / refresh), CORS, rate-limit, error handling, and
the React dashboard's (`web/dashboard/src/`) contract with the API.
**Method note:** This document was written solely by reading the code in this
worktree directly. Every section has `file:line` references; line
numbers belong to this version and may shift as the code changes. For the run
entry point and connection details, see also `main.py:2243-2245` (`uvicorn.run("main:app",
host="0.0.0.0", port=3001)`).

> No code file was changed while producing this document; only this `.md`
> was added. No push / deploy / SSH / `.env` reading was done.

---

## 1. Architecture summary

A single-file FastAPI application: `app = FastAPI(title="Kumiho Log
Dashboard API", lifespan=lifespan)` (`web/api/main.py:75`). All API routes
are defined in the same module under the `/api/...` prefix; there are no separate router modules.

Components and their responsibilities:

| Layer | Location | Role |
| --- | --- | --- |
| Application object + lifespan | `web/api/main.py:42-75` | On startup opens the Oracle pool (`shared_db.init()`, `:48`), tries to idempotently add the `channel_cache.deleted_at` column (`:50-62`), closes the pool on shutdown (`:68-72`). Startup errors are only `print`ed, the process is not stopped (`:63-64`). |
| CORS | `web/api/main.py:82-123` | `parse_cors_origins()` and `CORSMiddleware` registration. |
| Rate-limit middleware | `web/api/main.py:127-213` | In-memory per-IP counter; `@app.middleware("http")` (`:196`). |
| Authentication | `web/api/main.py:222-361` | Environment variables, server-side Discord token vault, refresh token issuance/resolution, the `verify_token` → `verify_guild_access` → `verify_write_access` / `verify_owner_access` dependency chain. |
| DB access layer | `web/api/main.py:363-553` | `CHANNEL_COLUMNS` / `TOGGLE_COLUMNS` whitelists (`:364-376`), `Database` import (`core/database.py`, `:391`), `AsyncOracleCursor` / `AsyncOracleConnection` wrappers and `get_db_connection()`. |
| OAuth flow | `web/api/main.py:638-868` | `fetch_kumiho_db_data`, `resolve_allowed_guilds`, `POST /api/auth/discord/callback`, `POST /api/auth/refresh`. |
| Business routes | `web/api/main.py:555-630`, `:871-2240` | Statistics, logs, channels, private voice rooms, settings, notes, command permissions, forms, roles, actions, panel RBAC, and banner upload. |

External dependencies: Oracle database (`oracledb`, via
`core/database.Database` shared with the bot), Discord REST API (with the bot token and the user's
OAuth token), Pillow (in banner upload; if absent, via `:26-30` it falls back to `None`
and the upload endpoint returns 500).

### 1.1 Environment variables (read at module load)

| Variable | Location | Description |
| --- | --- | --- |
| `CORS_ORIGINS` | `web/api/main.py:98-99` (`.env` is loaded first: `:110-113`) | Comma-separated origin list; if empty/missing, the default list (`:82-88`). |
| `TRUST_PROXY_HEADERS` | `web/api/main.py:146-154` | If `1/true/yes/on`, trusts proxy headers (`x-forwarded-for`, `x-real-ip`); default off. |
| `DISCORD_TOKEN` | `web/api/main.py:222` | Bot token; used in most Discord REST calls. |
| `DISCORD_CLIENT_ID` / `DISCORD_CLIENT_SECRET` / `DISCORD_REDIRECT_URI` | `web/api/main.py:223-225` | Used in the OAuth token exchange. |
| `JWT_SECRET` | `web/api/main.py:226` | If undefined, a `RuntimeError` is raised at module load (`:228-229`). |
| `REFRESH_TOKEN_TTL` | `web/api/main.py:231` | Constant: `timedelta(days=7)`. |
| `DB_USER` / `DB_PASSWORD` / `DB_DSN` | `web/api/main.py:380-382` | Oracle connection details (values do not appear in this document). |
| `OWNER_ID` | `web/api/main.py:674-676` (at call time) | Read inside `resolve_allowed_guilds` for the bot-owner check. |

---

## 2. Authentication and authorization chain

The order is a strict dependency chain; each layer calls the one above it:

```
HTTPBearer (web/api/main.py:288)
  └─ verify_token          (:290-298)  verifies the access JWT, returns the payload
       └─ verify_guild_access  (:300-351)  determines guild membership + guild_permission
            ├─ verify_write_access (:353-356)  requires write/owner
            └─ verify_owner_access (:358-361)  requires owner only
```

### 2.1 `verify_token` (`web/api/main.py:290-298`)

- **What it does:** Takes the `Authorization: Bearer <access JWT>` header via `Depends(security)`
  and decodes it with `JWT_SECRET` + HS256 (`:293`).
- **Parameter / return:** `creds` (filled by the framework) → the decoded payload `dict`.
- **Errors:** If decoding fails, `401` "Giriş oturumu geçersiz veya süresi
  dolmuş." (`:292-295`); if the payload `type != "access"`, `401` "Geçersiz token
  tipi." (`:296-297`).
- **Who calls it:** The dependency chain of all protected routes; routes that use it directly
  include `GET /api/guilds` and the voice room/settings routes.

### 2.2 `verify_guild_access` (`web/api/main.py:300-351`)

- **What it does:** Verifies that the path parameter `guild_id` is in the payload's `allowed_guilds`
  list; if not, `403` and a console log (`:301-304`).
  - If the guild is in `owned_guilds`, it sets `guild_permission="owner"` and returns
    without consulting the DB (`:306-310`).
  - Otherwise it first looks for a user-scoped permission in the `panel_access_controls` table
    (`:318-320`); if none is found, it checks role-scoped permission via `user_current_roles`
    (`:322-324`); among role permissions, `write` takes priority over `read` (`:332-335`).
  - If none of these apply, the default is `"read"` (`:337-344`).
- **Error behavior (note):** If the DB query raises an exception or there is no connection,
  the function does not crash; it sets `"read"` and continues (`:345-349`). That is, on a DB problem
  authorization falls back to *read* level (fail-open read); write gates stay closed.
- **Side effect:** Mutates the payload dict in place (adds/updates the `guild_permission` field:
  `:310,344,347,349`). Route handlers read this field
  (e.g. it is echoed in the `get_guild_stats` response, `:902-903`).

### 2.3 Write and owner gates

- `verify_write_access` (`web/api/main.py:353-356`): `guild_permission`
  is not `"write"` or `"owner"` → `403`.
- `verify_owner_access` (`web/api/main.py:358-361`): accepts only `"owner"`;
  otherwise `403`. Used only by the panel RBAC routes
  (`:2080,2090,2109`).

### 2.4 Server-side Discord token vault (`web/api/main.py:233-285`)

Design decision (code comment, `:233-236`): the Discord access token is **not embedded** in the refresh JWT's
payload; it is held in the `_discord_token_store` dict in process memory as
`sid → (discord_token, expires_at)`. It is lost on restart, and a
single-process deployment is assumed.

| Function | Location | Behavior |
| --- | --- | --- |
| `_prune_discord_token_store(now=None)` | `:243-247` | Deletes expired `sid` entries. |
| `_store_discord_token(sid, discord_token, expires_at)` | `:250-252` | Prunes before writing, then writes the entry. |
| `_get_discord_token(sid)` | `:255-263` | If there is no entry or it has expired, `None` (and deletes the expired entry); otherwise the token. |
| `_issue_refresh_token(user_id, discord_token, sid=None)` | `:266-272` | If there is no `sid`, generates `uuid4().hex`; writes the Discord token to the vault with a new `exp`; the payload contains only `{type:"refresh", user_id, sid, exp}` (`:271-272`). Callers: callback (`:809`), refresh endpoint with the same `sid` (`:861`). |
| `_resolve_discord_token(payload)` | `:275-285` | First checks the vault by `sid`; if absent, reads the legacy `discord_access_token` claim (`:282-284`); if neither exists, `(None, sid)`. Caller: refresh endpoint (`:823`). |

### 2.5 Discord OAuth callback — `POST /api/auth/discord/callback` (`web/api/main.py:729-811`)

- **Input:** JSON body: `code` (required), `redirect_uri` (if absent, the module-level
  `DISCORD_REDIRECT_URI`, `:733`), `code_verifier` (`:731-734`).
- **Flow:**
  1. If there is no `code`, `400` "Code eksik" (`:736-737`).
  2. `POST https://discord.com/api/oauth2/token` (timeout 10, `:739-757`);
     a non-200 response or an exception → `400` (`:757-767`); if there is no `access_token`
     in the response, `400` (`:769-771`).
  3. `GET /users/@me` (timeout 10, `:780`); on failure, `400` (`:780-785`).
  4. `GET /users/@me/guilds` (timeout 10, `:789`); on failure, `400`
     (`:789-794`).
  5. `resolve_allowed_guilds(session, user_info, guilds_data)` (`:796`).
  6. Generates a 15-minute access JWT (`:799-808`); via `_issue_refresh_token`,
     a refresh JWT + vault entry (`:809`).
- **Return:** `{"status":"success","token":...,"refresh_token":...,"user":user_info}`
  (`:811`).
- **Who calls it:** The dashboard's `CallbackPage` (`web/dashboard/src/pages/CallbackPage.jsx:34-38`)
  — see Section 7.

### 2.6 `resolve_allowed_guilds(session, user_info, user_guilds)` (`web/api/main.py:666-726`)

- **Return:** `(allowed_guilds, owned_guilds, formatted_guilds)`.
- **Logic:** Access is granted if the user is the bot owner (`OWNER_ID`, `:674-676`) / owns the guild / has the `MANAGE_GUILD`
  bit (`0x20`) / has the `ADMINISTRATOR` bit (`0x8`) (`:703-707`); otherwise
  it looks for an intersection with the mod roles defined for the guild (`role_permissions`):
  it fetches the user's Discord roles with the bot token
  (`GET /guilds/{guild_id}/members/{user_id}`, `:710-712`), and grants access if there is an intersection
  (`:708-717`).
- **Candidate set (`eligible`):** If the bot's guild list could be obtained, that is it; if not,
  `kumiho_guilds` from the DB; if neither exists, `None` and no filtering is applied
  (`:690,701-702`). The bot owner also adds bot guilds they are not a member of to the candidates
  (`:693-695`).
- **Outputs:** `allowed_guilds` (access list), `owned_guilds` (owned),
  `formatted_guilds` (dicts `{id, name, icon}` with CDN URLs) — `:720-725`.
  This triple is embedded in the access JWT payload; that is why `GET /api/guilds` reads it from the payload
  without going to the DB (`:896-899`).
- **Callers:** callback (`:796`) and refresh (`:845`).

### 2.7 Refresh — `POST /api/auth/refresh` (`web/api/main.py:813-868`)

- **Input model:** `RefreshRequest { refresh_token: str }` (`:813-814`).
- **Flow:** Decodes the JWT with HS256 (`:819`); if `type != "refresh"`, `401`
  (`:820-821`); resolves the Discord token via `_resolve_discord_token` (`:823`),
  if none, `401` "Discord token eksik." (`:824-825`). Re-fetches Discord's `/users/@me` and
  `/users/@me/guilds` (timeout 10) (`:834-843`); if not 200,
  respectively `401` "Discord oturumu düşmüş." / `401` "Discord sunucuları
  alınamadı." (`:835-842`).
- **Return:** A new 15 min access JWT + a renewed refresh JWT with the same `sid`:
  `{"status":"success","token":...,"refresh_token":...,"user":user_info}`
  (`:848-863`). Other decode/connection exceptions → `401` "Refresh token
  geçersiz veya süresi dolmuş." (`:866-868`); an explicit `HTTPException` is re-raised as-is
  (`:864-865`).
- **Note:** Refresh re-fetches the guild list from Discord every time and
  runs `resolve_allowed_guilds`; that is, permission changes are reflected at the latest at refresh
  time (7 days, or at the first 401); in between, the old payload remains valid.

### 2.8 Token types (summary)

| Type | `type` field | Lifetime | Critical payload fields | Producer |
| --- | --- | --- | --- | --- |
| Access | `"access"` | 15 min | `user_id`, `username`, `allowed_guilds`, `owned_guilds`, `guilds_data` | callback `:799-808`, refresh `:848-860` |
| Refresh | `"refresh"` | 7 days (`:231`) | `user_id`, `sid`, `exp` (no Discord token) | `_issue_refresh_token` `:266-272` |

---

## 3. CORS and rate-limit

### 3.1 CORS (`web/api/main.py:77-123`)

- `parse_cors_origins(raw=None)` (`:91-107`): if `raw=None`, reads the `CORS_ORIGINS`
  environment variable; if the value is missing/empty/only commas and spaces, returns a copy of the default
  list; splits on commas, trims, drops empties, deduplicates while preserving first occurrence order
  (`:98-107`).
- Default origins (`:82-88`): prod `https://kyrik.duckdns.org` plus localhost
  dev origins (`:5173`, `:3000`).
- `.env` is loaded before origin resolution (`:110-113`, `override=False`:
  real environment variables take precedence).
- Middleware: `allow_origins=origins, allow_credentials=True,
  allow_methods=["*"], allow_headers=["*"]` (`:117-123`).

### 3.2 Rate-limit (`web/api/main.py:127-213`)

- Constants: `RATE_LIMIT = 10`, `RATE_LIMIT_PERIOD = 2` (10 requests in 2 seconds,
  `:127-128`). The counter lives in the `ip_request_counts` dict in process memory;
  `_evict_expired(now)` sweeps expired timestamps and emptied IP keys
  (`:176-193`).
- Exempt paths (`:134-141`): `/`, `/health`, `/docs`, `/redoc`, `/openapi.json`,
  `/api/global_stats`; also all `OPTIONS` requests (`:170-173`).
  **Note:** Although `/` and `/health` appear in the exempt list, this module defines no
  route for them; the list is only a defensive whitelist.
- IP determination (`_client_ip`, `:157-167`): if `_trust_proxy_headers()` is on, first the first value of
  `x-forwarded-for`, otherwise `x-real-ip`; if off,
  `request.client.host`, otherwise `"unknown"`.
- If the limit is reached, `429` + a Turkish `detail` (`:207-208`); otherwise the request is
  admitted and the timestamp is added to the counter (`:210-213`). Exempt requests are forwarded
  without passing through the counter (`:198-199`).

---

## 4. Database access layer (`web/api/main.py:363-553`, `core/database.py`)

The `core.database.Database` object shared with the bot is a module-level singleton
(`shared_db`, `:391-392`); lifespan opens/closes this pool (`:48,69`).
`Database._translate_query` (`core/database.py:259`) translates queries in the SQLite dialect
(`?` placeholder, `INSERT OR IGNORE`, `LIMIT ?`, etc.) into the Oracle
dialect; the web-side regexes are at `:385-388`.

### 4.1 `AsyncOracleCursor` (`web/api/main.py:395-464`)

- `description` / `rowcount`: proxied from the underlying cursor (`:400-406`).
- `execute(query, params=None)` (`:408-420`): if there is no cursor,
  `RuntimeError("Oracle cursor is not available.")`; `list` params are converted to a tuple;
  the query is translated via `shared_db._translate_query` (`:414`); errors are
  logged and **re-raised**.
- `fetchone()` / `fetchall()` (`:422-444`): column names are `lower()`ed,
  rows return `DBRow`; if there is no cursor or on error, **swallows** and returns `None` / `[]`.
  (This asymmetry matters: while an `execute` error propagates, a fetch error
  silently returns empty.)
- `close()` (`:446-458`): removes itself from the owning connection's `_open_cursors`
  list. Supports the async context manager (`:460-464`).

### 4.2 `AsyncOracleConnection` (`web/api/main.py:466-541`)

- `cursor()` (`:472-478`): `None` if there is no connection; otherwise registers the cursor in
  `_open_cursors`.
- `execute()` (`:484-493`): `RuntimeError` if there is no cursor; on error, closes the cursor and
  raises. `fetchone/fetchall(query, params)` (`:495-513`): opens its own
  cursor on each call, closes it via `finally`; if there is no connection, `None` / `[]`.
- `close()` (`:515-535`): first closes open cursors, then performs a **rollback**
  (so dirty work does not return to the pool, `:524-530`), `pool.release(conn)`
  (`:531-534`) and `conn=None`.

### 4.3 `get_db_connection()` (`web/api/main.py:543-553`)

- If the pool is closed, calls `shared_db.init(ensure_schema=False)` (`:547-548`;
  comment: schema DDL only at startup, not tried on the request path, `:545-546`),
  then `pool.acquire()` → returns `AsyncOracleConnection(conn, pool)`.
- **On error it does not raise an exception:** it `print`s and
  returns `AsyncOracleConnection(None, None)` (`:551-553`). As a result, callers'
  `if conn:` checks in practice never trigger (the object is always truthy);
  the meaningful checks are those made via `conn.conn` (stats/logs/global_stats
  use this).

### 4.4 Shared helpers

- `fetch_kumiho_db_data()` (`web/api/main.py:640-663`): takes no parameters,
  returns `(set[str] guild_id, dict[str,set[str]] guild→role_id)`;
  fed from the `log_settings.guild_id` (`:646`) and `role_permissions` (`:649`) tables.
  No connection/error → empty collections (`:643-644,658-660`).
  Caller: `resolve_allowed_guilds` (`:678`).
- Column whitelists (fixed lists for security, `:363-376`):
  `CHANNEL_COLUMNS` (10 channel columns) and `TOGGLE_COLUMNS` (27 `*_on` columns).
  Settings-writing routes reject column names outside these lists
  (`:1629-1630`, `:1669-1670`).

---

## 5. Route reference (complete list)

Method column: **Auth** abbreviations — `T` = `verify_token` (valid
access JWT only), `G` = `verify_guild_access`, `W` = `verify_write_access`,
`O` = `verify_owner_access`, `—` = no authentication (see the Section 5.4 note).
Line references are the line of the route decorator.

| # | Route | Auth | Handler (line) | Summary |
| --- | --- | --- | --- | --- |
| 1 | `POST /api/settings/oda-kurulum/{guild_id}` | W | `setup_private_voice` `:555` | Creates a category + hub channel in Discord, upserts into `private_voice_hubs`. |
| 2 | `DELETE /api/settings/oda-kurulum/{guild_id}` | W | `delete_private_voice` `:602` | Deletes the DB record, attempts to delete the Discord channels. |
| 3 | `POST /api/auth/discord/callback` | — | `discord_callback` `:729` | OAuth code → token pair (Section 2.5). |
| 4 | `POST /api/auth/refresh` | — | `refresh_token_endpoint` `:816` | Refresh → new token pair (Section 2.7). |
| 5 | `GET /api/global_stats` | — | `get_global_stats` `:871` | Total guild/user counts; exempt from rate-limit. |
| 6 | `GET /api/guilds` | T | `get_guilds` `:896` | Returns `guilds_data` from the JWT payload. |
| 7 | `GET /api/stats/{guild_id}` | G | `get_guild_stats` `:901` | Counters + the last 6 events. |
| 8 | `GET /api/users/{guild_id}/{user_id}/roles` | G | `get_user_current_roles` `:1013` | Returns the user's current roles from the DB. |
| 9 | `GET /api/logs/{guild_id}` | G | `get_guild_logs` `:1026` | General + admin events, combined list. |
| 10 | `GET /api/channels/{guild_id}` | G | `get_channels` `:1182` | Channels from the `channel_cache` list. |
| 11 | `GET /api/discord-channels/{guild_id}` | G | `get_discord_channels_live` `:1213` | Live channel tree from Discord REST (synchronous `def`). |
| 12 | `GET /api/voice_rooms/{channel_id}` | T | `get_voice_room_live` `:1242` | Parses and returns the room's `live_data` JSON. |
| 13 | `GET /api/voice_settings/{user_id}` | T + self | `get_user_voice_settings` `:1260` | Reads the user's own private room settings. |
| 14 | `PATCH /api/voice_settings/{user_id}` | T + self | `update_user_voice_settings` `:1287` | Settings upsert + double log record. |
| 15 | `DELETE /api/voice_rooms/{channel_id}` | T + owner | `delete_voice_room_force` `:1341` | If the user owns the room, deletes the Discord channel + the DB row. |
| 16 | `POST /api/voice_rooms/{channel_id}/kick/{user_id}` | T + owner | `kick_voice_room_user` `:1387` | Removes the user from the voice channel (member PATCH). |
| 17 | `POST /api/settings/oda-kurulum/manual/{guild_id}` | W | `setup_manual_private_voice` `:1443` | Saves the given category/hub IDs without verification. |
| 18 | `GET /api/settings/{guild_id}` | G | `get_log_settings` `:1479` | Toggles + channels + private voice + ticket settings. |
| 19 | `POST /api/settings/tickets/{guild_id}` | W | `update_ticket_settings` `:1546` | Partially updates the ticket settings. |
| 20 | `GET /api/discord-roles/{guild_id}` | G | `get_discord_roles` `:1589` | Lists Discord roles (synchronous `def`). |
| 21 | `GET /api/discord-members/{guild_id}` | G | `get_discord_members` `:1604` | Lists the first 1000 members (synchronous `def`). |
| 22 | `POST /api/settings/{guild_id}` | W | `update_log_setting` `:1626` | Turns a single toggle on/off. |
| 23 | `POST /api/channel-setting/{guild_id}` | W | `update_channel_setting` `:1663` | Assigns/clears a single channel column. |
| 24 | `GET /api/notes/{guild_id}/{user_id}` | G | `get_user_notes` `:1701` | Admin notes (guild + GLOBAL). |
| 25 | `POST /api/notes/{guild_id}` | W | `add_admin_note` `:1712` | Adds a note (body is a raw `dict`). |
| 26 | `DELETE /api/notes/{guild_id}/{note_id}` | W | `delete_admin_note` `:1726` | The note can be deleted by its owner / the guild owner. |
| 27 | `GET /api/commands/{guild_id}` | G | `get_commands` `:1755` | Command permissions + registry categories. |
| 28 | `POST /api/commands/{guild_id}` | W | `update_command` `:1783` | Upserts a single command permission. |
| 29 | `GET /api/forms/{guild_id}` | G | `get_forms` `:1819` | Form list + questions (+ roles for type 2). |
| 30 | `POST /api/forms/{guild_id}` | W | `create_form` `:1838` | Creates a form. |
| 31 | `PUT /api/forms/{guild_id}/{form_id}` | W | `update_form` `:1863` | Updates the form (questions/roles are rewritten from scratch). |
| 32 | `DELETE /api/forms/{guild_id}/{form_id}` | W | `delete_form` `:1891` | Deletes only the `custom_forms` row. |
| 33 | `POST /api/forms/{guild_id}/{form_id}/summon` | W | `summon_form` `:1901` | To `web_actions`, writes a `summon_form` action. |
| 34 | `GET /api/roles/{guild_id}?q=` | G | `search_roles` `:1916` | Role search (Discord first, DB fallback). |
| 35 | `POST /api/commands/category/{guild_id}` | W | `update_category_commands` `:1974` | Bulk upsert of `is_enabled` for category commands. |
| 36 | `POST /api/commands/category/{guild_id}/roles` | W | `add_role_to_category` `:1993` | Adds a role to the category commands. |
| 37 | `POST /api/commands/category/{guild_id}/roles/remove` | W | `remove_role_from_category` `:2023` | Removes a role from the category commands. |
| 38 | `POST /api/actions/{guild_id}` | W | `create_action` `:2060` | Writes an action to `pending_actions` (processed by the bot). |
| 39 | `GET /api/panel_auth/{guild_id}` | O | `get_panel_auth` `:2079` | Panel RBAC permission list. |
| 40 | `POST /api/panel_auth/{guild_id}` | O | `update_panel_auth` `:2089` | RBAC permission upsert (validated). |
| 41 | `DELETE /api/panel_auth/{guild_id}/{target_id}` | O | `delete_panel_auth` `:2108` | Deletes an RBAC permission. |
| 42 | `POST /api/upload-banner` | capability token | `upload_banner` `:2118` | Processes a rank card image + `global_profiles` upsert. |

### 5.1 Pydantic models

| Model | Line | Fields | Usage / note |
| --- | --- | --- | --- |
| `PrivateVoiceSettingsUpdate` | `:35-40` | `room_name, user_limit, bitrate, is_locked, is_hidden` (all `Optional=None`) | `PATCH /api/voice_settings` body. |
| `RefreshRequest` | `:813-814` | `refresh_token: str` | `POST /api/auth/refresh` body. |
| `ManualVoiceSetup` | `:1439-1441` | `category_id: str, hub_id: str` (required) | Manual setup body. |
| `LogSettingsUpdate` | `:1469-1471` | `setting_name: str, state: str` | Toggle POST body. |
| `ChannelSettingUpdate` | `:1474-1476` | `column: str, channel_id: Optional[str]=None` | Channel assignment body (`None` = clear). |
| `TicketSettingsUpdate` | `:1536-1544` | All 8 fields `Optional[str]=None`: `category_id, support_role_id, support_user_ids, admin_role_id, log_channel_id, panel_title, panel_desc, panel_channel_id` | Ticket settings; only non-`None` ones are written. |
| `NoteCreate` | `:1696-1699` | `user_id, note, added_by` | **Defined but unused**; the note POST takes a raw `dict` (`:1712-1721`). |
| `CommandPermUpdate` | `:1750-1753` | `command_name: str, is_enabled: int, allowed_roles: Union[str, List[str]]` | If a list arrives, it is converted to JSON (`:1785`). |
| `FormQuestion` | `:1803-1804` | `question_text` | **Unused**; questions are carried as `List[str]`. |
| `CustomFormCreate` | `:1806-1814` | `form_id, title, channel_id, form_type:int, action_target=None, auto_approve=1, questions=[], roles=[]` | Form create/update body. |
| `SummonFormReq` | `:1816-1817` | `target_channel_id: str` | Summon body. |
| `CategoryPermUpdate` | `:1970-1972` | `commands: List[str], is_enabled: int` | Category bulk permission body. |
| `CategoryRoleUpdate` | `:1989-1991` | `commands: List[str], role_id: str` | Role add/remove body. |
| `ActionCreate` | `:2055-2058` | `target_user_id, action_type, reason` (in a comment `'mute','ban','kick' vb.`) | `pending_actions` body. |
| `PanelAuthUpdate` | `:2074-2077` | `target_id, target_type ('user'|'role'), permission_level ('read'|'write')` | RBAC body; values are validated at `:2091-2094`. |

### 5.2 Details of the route groups

#### Setup (automatic / manual private voice)

- **`setup_private_voice`** (`POST /api/settings/oda-kurulum/{guild_id}`, `:555-600`):
  Order matters: (1) creates a category in Discord via synchronous `requests.post`
  (`🎙️ Özel Odalar`, type 4) (`:563-568`); `!=201` → `400` "Kategori
  oluşturulamadı..." (`:569-570`). (2) Creates a hub voice channel (type 2)
  (`:575-580`); on error → `400` (`:581-582`). (3) `private_voice_hubs` upsert +
  commit (`:587-598`). Return `{"status":"success","hub_id":...,"category_id":...}`
  (`:600`). There is no `except` in the DB block (`finally` close, `:597-598`); a DB error
  propagates up from the route.
- **`delete_private_voice`** (`DELETE .../oda-kurulum/{guild_id}`, `:602-630`):
  First reads + deletes + commits from the DB (`:611-616`), then deletes the Discord channels;
  on the Discord side the status is not checked, errors are swallowed and `print`ed
  (`:622-628`). Returns `{"status":"success"}` in every case (`:630`).
- **`setup_manual_private_voice`** (`POST .../oda-kurulum/manual/{guild_id}`,
  `:1443-1463`): Upserts the given `category_id`/`hub_id` into
  `private_voice_hubs` **without verifying them in Discord** (`:1452-1457`); error pattern
  `{"error": str(e)}` / `"DB_CONNECTION_FAILED"` (with HTTP 200).

#### Statistics, logs, channels

- **`get_global_stats`** (`GET /api/global_stats`, `:871-894`): The only data route with
  both an authentication and a rate-limit exemption. In `channel_cache`,
  `COUNT(DISTINCT guild_id)` (`:879`), and in `user_cache`, `COUNT(*)`
  (`:887`); each query has its own try/except, and on error the corresponding value stays `0`.
  With no connection, both values are `0` (`:873-875`).
- **`get_guilds`** (`GET /api/guilds`, `:896-899`): `{"guilds": payload.get("guilds_data", [])}`.
  There is no DB/Discord call; the value comes from the payload at token-issuance time
  (renewed on refresh).
- **`get_guild_stats`** (`GET /api/stats/{guild_id}`, `:901-1006`):
  `db_event_logs` + `admin_events` (total, `:932`) and `warns` counters
  (`:924,928,934`); the last 6 records are the combination of two SELECTs via `UNION ALL` + `FETCH FIRST 6`
  (`:938-972`); from the `details` JSON, missing `username/avatar_url` are completed,
  if `text` is present `details_text` is added, `raw_ts` is deleted
  (`:975-990`). Return: `{total_logs, total_warns, total_admin_actions,
  recent_logs, guild_permission}` (`:1000-1006`). With no connection, it returns early with zeros/empty
  (`:910-918`); a general exception is swallowed and partial data is returned
  (`:992-993`); no HTTP error is produced.
- **`get_user_current_roles`** (`GET /api/users/{guild_id}/{user_id}/roles`,
  `:1013-1024`): `user_current_roles` → `{roles:[{role_id, role_name},...]}`;
  with no connection `{roles:[]}`. There is no `except`; a DB error propagates.
- **`get_guild_logs`** (`GET /api/logs/{guild_id}`, `:1026-1174`):
  Query parameters `limit=2000, start_time=None, end_time=None` (ms epoch,
  `:1027`). If both dates are present, a `TO_TIMESTAMP(:2/:3)` filter, with a `limit` upper
  bound of 10000; otherwise 5000 (`:1040-1056`). Two separate queries (general events
  `db_event_logs` LEFT JOIN `user_cache/channel_cache/roles`, `:1066-1087`;
  admin events `admin_events` LEFT JOIN ..., `:1128-1151`) — **there is no UNION**;
  results are sorted in Python by timestamp descending and sliced with `[:limit]`
  (`:1173-1174`). Legacy fallback: if the `deleted_at` column does not exist, the query is
  retried with `0 as channel_deleted` (`:1088-1096`, `:1152-1160`).
  In general records, if `details` is JSON then `details_obj` is added, `text` takes the place of `details`,
  `channel_name` is completed from the snapshot; in admin records
  `details` is converted to the form `"Hedef: {target} | Sebep: {reason}"` and
  `details_obj=None` (`:1161-1169`). Each query's error is swallowed with a separate `print`;
  the other source is still returned (`:1123-1124,1170-1171`). Return:
  `{"guild_id":..., "logs":[...]}`.
- **`get_channels`** (`GET /api/channels/{guild_id}`, `:1182-1210`): From the DB,
  `channel_cache` (`deleted_at IS NULL`, the legacy query without the filter if the column is absent,
  `:1195-1204`). Return `{"guild_id":..., "channels":[...]}`; on error, `print` +
  an empty list (`:1206-1207`).
- **`get_discord_channels_live`** (`GET /api/discord-channels/{guild_id}`,
  `:1213-1240`): **Not an `async def` (synchronous `def`, `:1214`)** — FastAPI
  runs this in the threadpool. No DB; Discord `GET /guilds/{id}/channels`
  (bot token, timeout 5, `:1221-1223`). Note: if there is no token / on a parameter error, instead of an
  HTTP error it returns HTTP 200 + `{"error": ...}` (`:1218-1219,1225-1226`).
  Return: `guild_id, categories` (type 4), `voice_channels` (type 2),
  `text_channels` (type 0|5) and the backwards-compatibility alias `channels`
  (= `text_channels`, `:1234-1240`).

#### Private voice rooms and their settings (user-scoped, no guild dependency)

This group uses `verify_token`; permission is provided by function-specific self/owner checks,
and errors are mostly in the **HTTP 200 + `{"error": ...}`** pattern.

- **`get_voice_room_live`** (`GET /api/voice_rooms/{channel_id}`, `:1242-1258`):
  Parses the `private_voice_rooms.live_data` JSON and returns it **directly**
  (`:1248-1251`); the schema is not defined in this function (written by the bot). No record →
  `{"error":"Oda aktif değil veya silinmiş."}`; exception → `{"error": str(e)}`;
  with no connection `"DB_CONNECTION_FAILED"` (`:1253-1258`).
- **`get_user_voice_settings`** (`GET /api/voice_settings/{user_id}`,
  `:1260-1285`): If `payload.user_id != user_id`, `{"error":"Yetkisiz işlem."}`
  (`:1262-1263`). Reads 5 columns from `private_voice_settings`, casts bools
  (`:1272-1278`); no record → `{"error":"Ayarlar bulunamadı."}` (`:1280`).
- **`update_user_voice_settings`** (`PATCH /api/voice_settings/{user_id}`,
  `:1287-1339`): `None` fields are filled from the existing record, and if there is none, from defaults
  (`user_limit→0, bitrate→64000, is_locked/is_hidden→False`, `:1300-1304`).
  `private_voice_settings` upsert (bool→`1/0`, `:1306-1315`). If the `guild_id` query
  parameter is present, it writes a **double log**: `admin_events` (`UPDATE_VOICE_SETTINGS`)
  + `db_event_logs` (`oda_update`), with the same `details` text (`:1318-1331`).
  After commit, `{"success":True}` (`:1333-1334`). **No call is made to Discord** —
  the change is only DB + logs; if the bot does not process it separately, it will not be reflected in the room name.
- **`delete_voice_room_force`** (`DELETE /api/voice_rooms/{channel_id}`,
  `:1341-1385`): If there is no `user_id` in the payload, an unauthorized error (`:1343-1345`);
  ownership is `private_voice_rooms.owner_id == req_user_id` (`:1352-1355`). A DB
  exception is swallowed → `is_owner=False` → a "you do not have permission to delete" error
  (`:1356-1362`). Discord `DELETE /channels/{id}` (timeout 5, `:1369`);
  if `200|204`, deletes the DB row and returns `{"success":True,...}`
  (`:1371-1383`); otherwise an error (`:1385`).
- **`kick_voice_room_user`** (`POST /api/voice_rooms/{channel_id}/kick/{user_id}`,
  `:1387-1437`): Same ownership check (`:1398-1408`). First fetches the channel's `guild_id`
  (`GET /channels/{id}`, `:1419-1425`), then sets the member's `channel_id` to
  `None` (`PATCH /guilds/{gid}/members/{uid}`, `:1427-1428`). **Nothing is written to the DB**
  (live_data is not updated).

#### Settings (log / ticket / channel)

- **`get_log_settings`** (`GET /api/settings/{guild_id}`, `:1479-1534`):
  Returns `{guild_id, settings, channels, private_voice, ticket_settings}`.
  `settings[TOGGLE_COLUMNS]`: with no row, `"on"`, if the value is `0`, `"off"`
  (`:1496-1502`); `channels[CHANNEL_COLUMNS]`: `None` if there is no value
  (`:1507-1508`); `private_voice`: `{hub_id, category_id}` or `{}`
  (`:1511-1515`); `ticket_settings`: the row dict or `{}` (`:1522-1526`).
  DB read errors are swallowed (`:1517-1518,1527-1529`). **Risk:** with no connection,
  `private_voice`/`ticket_settings` stay undefined and are used in the return at `:1534`
  — see Section 8.
- **`update_ticket_settings`** (`POST /api/settings/tickets/{guild_id}`,
  `:1546-1587`): Only non-`None` fields are `UPDATE`d one by one
  (`:1564-1579`); if there is no row, an insert with only `guild_id` (`:1560-1562`);
  if the `support_user_ids` column does not exist, an `ALTER TABLE` is attempted, the error is swallowed
  (`:1554-1558`). No DB → `500`; exception → `500` (`:1549-1550,1582-1584`).
  Returns `{"status":"ok"}` (`:1587`) — unlike the `"success"` used by the other write routes.
- **`get_discord_roles`** (`GET /api/discord-roles/{guild_id}`, `:1589-1590`,
  synchronous `def`): Discord `GET /guilds/{id}/roles`; `@everyone` is filtered out; return
  `{roles:[{id:str, name, color}]}` (`:1599`). No token / non-200 / exception →
  HTTP 200 `{roles:[]}` (`:1592-1602`).
- **`get_discord_members`** (`GET /api/discord-members/{guild_id}`, `:1604-1623`,
  synchronous): Discord `GET /guilds/{id}/members?limit=1000`; returns a bare list
  `[{id:str, username, avatar}]`. On error → HTTP 200 `[]`.
- **`update_log_setting`** (`POST /api/settings/{guild_id}`, `:1626-1658`):
  `setting_name ∉ TOGGLE_COLUMNS` → `400` (`:1629-1630`). `state` is not validated:
  if `state.lower()=="on"` is false, `0/off` is written (`:1638`). Written to both
  `db_log_settings` and `log_settings` via `INSERT OR IGNORE` + `UPDATE`
  (`:1641-1652`), commit (`:1654`). Return `{status:"success", setting, state}`
  (the input value echoed as-is, `:1655`).
- **`update_channel_setting`** (`POST /api/channel-setting/{guild_id}`,
  `:1663-1688`): `column ∉ CHANNEL_COLUMNS` → `400` (`:1669-1670`);
  `channel_id=None` means clearing. `log_settings` UPDATE + commit
  (`:1679-1684`); return `{status:"success", column, channel_id}` (`:1685`).

#### Notes (Admin Notes V2)

- **`get_user_notes`** (`GET /api/notes/{guild_id}/{user_id}`, `:1701-1710`):
  `admin_notes WHERE user_id=? AND guild_id IN (?, 'GLOBAL') ORDER BY
  created_at DESC` (`:1706`). Return `{notes, current_admin_id, is_owner}`
  (`:1708-1709`). With no DB, not an HTTP error but `200 {error:"DB_CONNECTION_FAILED"}`.
- **`add_admin_note`** (`POST /api/notes/{guild_id}`, `:1712-1724`): The body is a raw
  `dict`; the required keys are `user_id, note` (`:1720-1721`) — a missing key raises
  `KeyError` → 500 (no validation). The `added_by` model is not used; `admin_name`
  and `admin_id` are written from the payload (`:1717-1718`). Return `{"success":true}`.
- **`delete_admin_note`** (`DELETE /api/notes/{guild_id}/{note_id}`, `:1726-1745`):
  No row → `{error:"Not bulunamadı."}`; not the owner and not the guild owner →
  `{error:"Bu notu sadece ekleyen veya sunucu sahibi silebilir."}` (`:1735-1740`).
  All of these are HTTP 200 body-dict errors.

#### Command permissions

- **`get_commands`** (`GET /api/commands/{guild_id}`, `:1755-1781`):
  `{permissions:[...], categories:{cat:[{name, desc, default_access}]}}` —
  permissions from `command_permissions` (`:1761`), categories from
  `bot_commands_registry` (`:1767`; on error, empty). No DB → an empty pair.
- **`update_command`** (`POST /api/commands/{guild_id}`, `:1783-1796`):
  `command_permissions` upsert `ON CONFLICT(guild_id, command_name)`; no DB →
  `500` (`:1787-1788`). Return `{"status":"success"}`.
- **`update_category_commands`** (`POST /api/commands/category/{guild_id}`,
  `:1974-1987`): Upsert for each command; on a new row `allowed_roles='[]'`,
  on conflict only `is_enabled` is updated (`:1980-1985`).
- **`add_role_to_category`** (`POST /api/commands/category/{guild_id}/roles`,
  `:1993-2021`): The existing `allowed_roles` JSON is parsed, the role is added if absent;
  the upsert updates only `allowed_roles`, and on a new row `is_enabled=1`
  is the default (`:2001-2019`).
- **`remove_role_from_category`** (`POST .../category/{guild_id}/roles/remove`,
  `:2023-2050`): If there is no row, the command is skipped (`:2034-2035`); if the role exists, it is removed.

#### Forms

- **`get_forms`** (`GET /api/forms/{guild_id}`, `:1819-1836`): `custom_forms`
  rows plus, for each form, the `form_questions.question_text` list (`:1829-1830`);
  if `form_type==2`, the `form_roles.role_id` list is added (`:1832-1834`).
  Returns a bare list; `[]` with no DB.
- **`create_form`** (`POST`, `:1838-1861`): If the same `form_id` exists, `400` "Bu Form
  ID zaten kullanımda." (`:1845-1847`). Inserts into `custom_forms` + questions (+ roles for type 2),
  commit (`:1849-1860`).
- **`update_form`** (`PUT /api/forms/{guild_id}/{form_id}`, `:1863-1889`):
  Uses the **path** `form_id` instead of the body's `form_id` (`:1874`).
  No form → `404` (`:1870-1872`). Questions/roles are deleted and re-inserted
  (`:1878-1886`).
- **`delete_form`** (`DELETE`, `:1891-1899`): Only the `custom_forms` row is
  deleted (`:1897`); question/role rows are **left as orphans**.
- **`summon_form`** (`POST .../{form_id}/summon`, `:1901-1914`): Does not send the form directly;
  inserts `web_actions(guild_id, "summon_form", json{form_id,
  target_channel_id})` (`:1908-1911`) — the bot processes this queue.
  Return `{status:"success", message:"Form tetiklendi"}`.

#### Roles, actions, panel RBAC, banner

- **`search_roles`** (`GET /api/roles/{guild_id}?q=`, `:1916-1968`): Priority is
  Discord REST (module-global `DISCORD_TOKEN`, `:1919-1922`); `@everyone` is skipped,
  a case-insensitive `q` filter on the name (`:1927-1930`). Returns at most 50 items; each
  item carries both `role_id/role_name/role_color` and the aliases `id/name/color`
  (`:1931-1939`). The Discord path falls back to the DB if there is no token / on non-200
  (`roles` table, `LOWER(role_name) LIKE`, `LIMIT 50`, `:1944-1968`);
  if there is no DB either, `{roles:[]}` with HTTP 200.
- **`create_action`** (`POST /api/actions/{guild_id}`, `:2060-2070`):
  Insert into `pending_actions` (`target_user_id, action_type, reason`) + commit;
  the bot processes the queue. Return `{"status":"success"}`; no DB → `500`.
- **Panel RBAC (`verify_owner_access`, `:2079-2116`)**:
  `GET` returns only the `target_id,target_type,permission_level` columns
  (`:2085`); `POST`: if `permission_level ∉ [read,write]` or `target_type ∉
  [user,role]`, `400` (`:2091-2094`), `panel_access_controls` upsert
  `ON CONFLICT(guild_id,target_id)` (`:2100-2104`); `DELETE` deletes the row
  (`:2114`). No DB → `500` (in GET, `{permissions:[]}`).
- **`upload_banner`** (`POST /api/upload-banner`, `:2118-2240`): **No JWT dependency
  exists**; the capability token is a form field.
  - Form: `token:str` (required), `file:UploadFile` (required), color/size
    fields (`bar_color="#10B981"`, `border_color="#00C8FF"`, `border_width=6`,
    `overlay_opacity=60`, `name_color="#FFFFFF"`, `blur_amount=0`,
    `:2118-2128`).
  - No Pillow → `500` (`:2129-2130`). Clamp: `border_width 2..16`,
    `overlay_opacity 0..85`, `blur_amount 0..20` (`:2133-2135`); a hex
    regex on colors, `422` if it does not match (`:2138-2142`).
  - The token is verified from the `upload_tokens` table; missing/expired → `401`
    (`:2156-2168`). The token is consumed by being atomically deleted **before** the file is verified
    (`:2170-2174`) — that is, on a rejected upload the token is still spent.
  - File: >5MB → `413` (`:2177-2179`); if not magic-byte PNG/JPEG/WEBP/GIF,
    `400` (`:2181-2193`); >4000px → `400` (`:2200-2201`);
    `Image.MAX_IMAGE_PIXELS=10_000_000` (`:2197`); `900x250` RGBA fit + blur
    (`:2203-2209`); saved as `foxy-bg/{user_id}.png` (`:2211-2214`). Image
    processing error → `400` (`:2215-2219`).
  - `global_profiles` MERGE upsert (color/size fields), commit (`:2221-2239`).
    Return `{status:"success", message:"Rank kartı başarıyla güncellendi."}` (`:2240`).

### 5.3 End of file

`upload_banner` is the last route in the file (`:2240`). The file
ends with `if __name__ == "__main__": uvicorn.run("main:app", host="0.0.0.0", port=3001)`
(`:2243-2245`). Also, `import requests`, together with its section heading,
is imported in the middle of the file (`:638`) — not a functional problem, a style note.

### 5.4 Error handling patterns (the inconsistency is here)

Three different error contracts live in the same file; when writing new code, follow the route's
existing pattern:

1. **`HTTPException(detail=...)`** — FastAPI's standard `{"detail": ...}` body.
   Auth (`401/403`), callback/refresh (`400/401`), settings writes (`400/500`),
   command/form/RBAC writes (`400/404/500`) follow this pattern.
2. **HTTP 200 + `{"error": ...}`** — voice room/settings/note routes and the Discord
   live-list routes (`discord-channels`, `discord-roles`,
   `discord-members`); here the HTTP status is always 200, and the error is read from the body.
   In some of them, raw exception text is returned to the client via `{"error": str(e)}`
   (e.g. `:1255`, `:1460`) — an information-leak risk, Section 8.
3. **Silent empty/partial data** — most read routes (`stats`, `logs`,
   `channels`, `commands` GET, `forms` GET): the error is swallowed and an empty list / zero
   counter is returned. The client cannot distinguish "no record" from "database error".

The dashboard side must handle all three of these patterns; see Section 7.

---

## 6. Data flow diagrams (text)

### 6.1 Startup (lifespan)

```
uvicorn main:app is loaded
  → module level: JWT_SECRET check (:226-229), .env loading (:113,
    :215-221), CORS origin resolution (:115), shared_db = Database() (:392)
  → lifespan: shared_db.init() (:48)  [core/database.py:181]
       └─ try adding deleted_at to channel_cache (:52-62, error is swallowed)
  → yield: accept requests
shutdown → shared_db.close() (:69)
```

### 6.2 Discord OAuth sign-in (callback → refresh loop)

```
Browser (CallbackPage)                         web/api/main.py
  code + redirect_uri + code_verifier
    ──POST /api/auth/discord/callback────────▶ discord_callback (:729)
                                                  │
            Discord token endpoint ◀── code ────  │
            /users/@me, /users/@me/guilds ◀────── │
            resolve_allowed_guilds (:666)         │
              ├─ fetch_kumiho_db_data (:640) ──DB (log_settings, role_permissions)
              ├─ GET bot guild list (DISCORD_TOKEN)
              └─ if needed, GET member roles (bot token)
                                                  │
            produce access JWT (15m) + refresh JWT (7d, sid) (:799-809)
            Discord token → _discord_token_store[sid] (:270)
  ◀── {token, refresh_token, user} ───────────────┘
  localStorage: kumiho_token, kumiho_refresh_token (CallbackPage.jsx:42-45)

On subsequent 401s (config.js response interceptor):
  POST /api/auth/refresh {refresh_token} ──────▶ refresh_token_endpoint (:816)
                                                  ├─ _resolve_discord_token → vault (:823)
                                                  ├─ Discord /users/@me + guilds (again)
                                                  ├─ resolve_allowed_guilds (again)
                                                  └─ new access + refresh with the same sid (:861)
  ◀── {token, refresh_token, user} ───────────────┘
```

### 6.3 Protected request (guild-scoped)

```
Request (Bearer) → rate_limit_middleware (:196)
                   [skip if exempt path/OPTIONS; otherwise per-IP counter, may return 429]
                → CORSMiddleware (preflight + origin check)
                → route handler
                    Depends(verify_guild_access)
                      ├─ verify_token: HS256 decode, type=="access"
                      ├─ in allowed_guilds? if not, 403
                      └─ determine guild_permission:
                           owner → if in owned_guilds, "owner"
                           otherwise panel_access_controls → user_current_roles → "read"
                → on write routes, additionally the verify_write_access/owner_access gate
                → get_db_connection() → AsyncOracleCursor.execute
                    └─ _translate_query (core/database.py:259): ? → :1, :2 ...
```

### 6.4 Write queue (actions / summon)

```
Panel (W permission) ──POST /api/actions/{gid}──▶ pending_actions insert (:2066)
                  ──POST /api/forms/.../summon▶ web_actions insert (:1908)
                                                    │
Bot (separate process) ── reads the queue, performs the Discord operation ──┘
```
These routes do **not call** Discord directly; the effect occurs when the bot processes the queue.

### 6.5 Banner upload

```
The rank command (bot) writes a time-limited token to upload_tokens (outside this module)
The user uploads a file from the /upload/:token page
  POST /api/upload-banner (no JWT, form token)
    → verify and consume the token (:2156-2174) → file/magic-size checks
    → process at 900x250 with Pillow → save to foxy-bg/{user_id}.png (:2211-2214)
    → global_profiles MERGE upsert (:2221-2239)
```

---

## 7. Dashboard contract (`web/dashboard/src/`)

Source: `web/dashboard/src/config.js` (79 lines) and the page components.

- **Base URL:** `API_BASE_URL` (`config.js:19-22`): if the `VITE_API_BASE_URL` env
  is absent, on localhost/127.0.0.1 `http://{hostname}:3001/api`, otherwise
  `{protocol}//{host}/api`. Pages append with template strings; e.g.
  `` `${API_BASE_URL}/settings/${id}` `` (`SettingsPage.jsx:193,309,325`),
  `` `${API_BASE_URL}/notes/...` `` (`UserLookPanel.jsx:66,100,114`),
  `` `${API_BASE_URL}/forms/...` `` (`FormManagementPage.jsx:37-39,72,74,102,122`),
  `` `${API_BASE_URL}/commands/...` `` (`CommandManagementPage.jsx:140-142,211,254,319`),
  `` `${API_BASE_URL}/panel_auth/...` `` (`PanelAuthPage.jsx:155-157,187,204,215`),
  `` `${API_BASE_URL}/actions/...` `` (`UserLookPanel.jsx:128`),
  `` `${API_BASE_URL}/roles/...` `` (`GuildContext.jsx:64`).
- **Timeout:** `axios.defaults.timeout = 10000` (`config.js:14`).
- **Request interceptor** (`config.js:25-34`): if `localStorage.kumiho_token`
  exists, adds `Authorization: Bearer ...` to every request. Exceptions use a manual
  header: `RoomAdminPanel.jsx:18,25,52,72` (fetch + manual Bearer),
  `UserLookPanel.jsx:50-52`.
- **Response interceptor / refresh** (`config.js:43-76`): Tries only once, only on `401` and
  when there is no `_retry`: `POST {API_BASE_URL}/auth/refresh` with body
  `{refresh_token}` (`:49`); the `token`/`refresh_token` in the response are written to localStorage
  (`:50-54`), and the original request is repeated with the new header (`:56-57`).
  If the refresh fails, or there is no refresh token / it is `401`/`403`, the three keys
  (`kumiho_token`, `kumiho_refresh_token`, `kumiho_active_guild`) are deleted and
  it redirects to `/` (`:59-76`).
- **Token writing:** Only the OAuth callback — after the `CallbackPage.jsx:34-38` POST,
  `kumiho_token` (`:42`) and, if present, the refresh token (`:43-45`), then a reload of
  `/` (`:47`).
- **Initial state:** `App.jsx:22` takes `kumiho_token` into state; if absent, outside the login
  routes (`/upload/:token`, `/auth/callback`), `LoginPage` is shown
  (`App.jsx:24-31`).
- **Banner exception:** `pages/BannerUpload.jsx:277`, when going to `/upload-banner` via fetch,
  does not send Authorization; the identity is the token inside FormData
  (`pages/BannerUpload.jsx:268`).
- **Logout inconsistency:** `MainSidebar.jsx:23-26`, on logout only
  `kumiho_token` is deleted; `kumiho_refresh_token` and `kumiho_active_guild`
  remain. On the next 401 the interceptor can silently sign back in with the old refresh token.
- Reading the error body (`error` vs `detail`) is per-component; there is no central
  error helper. Example: in `RoomAdminPanel.jsx:8`, the local `getApiError(data, fallback)` helper
  reads both `error` and `detail`
  bodies (`:29,60,80`). Since all three error patterns live on the API side
  (Section 5.4), the client must handle both.

---

## 8. Known risks and weak points

A list of findings verified in the code, not change recommendations:

1. **In-memory token vault (single-process assumption).** `_discord_token_store`
   (`:240`) vanishes on a process restart; in a multi-worker deployment, refresh finds the vault
   empty in a process other than the one that wrote the token, and since there is no legacy claim either,
   it returns `401` (`:275-285`). The code comment explicitly accepts this (`:233-236`).
2. **Guild list freshness.** `GET /api/guilds` and access decisions rely on the JWT
   payload's `allowed_guilds` (`:301-304,898-899`); even if permission changes on the Discord
   side, the old list stays valid until the access token is renewed (15 min) or refreshed
   (7 days).
3. **`verify_guild_access` fail-open (read).** On a DB error `"read"` is granted
   (`:345-349`): during a DB outage everyone can read the guilds they are authorized for,
   while writing stays closed. It appears to be a deliberate usability preference,
   but it opens an unauthorized-read window.
4. **Error pattern inconsistency.** In the same file, `{"detail":...}`, HTTP 200 +
   `{"error":...}` and silent empty data are all three used (Section 5.4).
   If the client skips one pattern, it mistakes an error for success. Also, some routes
   return raw exception text via `{"error": str(e)}` (`:1255`, `:1281`, around `:1460`)
   — internal structure/SQL details can leak.
5. **`GET /api/settings` NameError risk.** With no connection, the
   `private_voice`/`ticket_settings` variables can stay undefined, and the return
   (`:1534`) references them (`:1511-1529`). A 500 is expected during a DB outage.
6. **`get_db_connection` is always truthy.** Even on error it returns
   `AsyncOracleConnection(None, None)` (`:551-553`); `if conn:` checks
   are misleading, the meaningful check is `conn.conn`. If whoever writes a new route writes
   `if conn:`, they will miss the error.
7. **Synchronous requests on the event loop.** Inside `async def` handlers,
   `requests.post/get` (e.g. `setup_private_voice` `:563`, kick `:1419`) block the
   event loop; synchronous `def` routes (`discord-channels` `:1214`,
   `discord-roles` `:1590`, `discord-members` `:1605`), on the other hand, are run by FastAPI in
   the threadpool. The timeout is 5 s in all of them, but the synchronous path within async,
   delays concurrent requests.
8. **CORS breadth.** `allow_methods=["*"]`, `allow_headers=["*"]` +
   `allow_credentials=True` (`:117-123`); if `CORS_ORIGINS` is not set, the localhost
   origins stay active with the default (`:82-88`). Setting the env in prod
   is also recommended in the code comment (`:78-80`).
9. **Rate-limit is in-memory and IP-based.** The counter lives in process memory; in multiple
   processes each process counts separately. If `TRUST_PROXY_HEADERS` is off, all users
   share the proxy IP and can fill each other's limit (`:146-167`).
10. **Upload token consumed early.** The token is deleted before the file is verified
    (`:2170-2174`); with a corrupt/oversized file the user loses the token and must request
    a new token from the bot.
11. **Form deletion orphans.** `delete_form` does not delete question/role rows
    (`:1897`); when a `form_id` is reused, old questions can appear in the new form.
12. **Note POST lack of validation.** A raw `dict` body + unvalidated required
    keys (`:1712-1721`): a missing field → `KeyError` → a raw 500. The `NoteCreate`
    model is defined but is dead code (`:1696-1699`); likewise `FormQuestion`
    is unused (`:1803-1804`).
13. **Manual setup lack of validation.** It does not check the existence/type of the `ManualVoiceSetup` IDs
    (`:1452-1457`); if a wrong ID is saved, the bot silently does not work.
14. **Dashboard logout shortcoming.** Only the access token is deleted
    (`MainSidebar.jsx:23-26`); the refresh token remains, and the interceptor can silently
    reopen the session.
15. **Routes not in the exempt-path list.** `/` and `/health` are in the exempt list
    but no route is defined for them (`:134-141`); a deployment expecting a health check
    gets a 404 on these paths (it only means exempt from rate-limit).

---

## 9. Step-by-step guide for common changes

### 9.1 Adding a new read route (guild-scoped)

1. Write the handler under the relevant section; add to the signature
   `_: dict = Depends(verify_guild_access)` (put the `guild_id: str` path
   parameter first among the handler parameters — FastAPI resolves this
   from the path, e.g. `:902`).
2. Get `conn = await get_db_connection()` for the DB; check with
   **`if conn and conn.conn:`** (mind Section 8.6); in `finally`, call
   `await conn.close()`.
3. Use `?` placeholders in the query; the translation (`core/database.py:259`) converts to an Oracle
   bind (`:1`). If a new column table is shared with the bot, make the schema
   change on the `core/` side too.
4. Keep the return keys in the same pattern as the existing routes:
   `{"guild_id":..., "<veri>":[...]}` (the logs/channels pattern, `:1174,1210`).
   Choose the pattern deliberately on error: silent empty data (the read pattern), or
   an HTTP error? (Section 5.4)
5. Call it from the dashboard: `axios.get(\`${API_BASE_URL}/...\`)` — the interceptor
   adds the token automatically (`config.js:25-34`). On `401` the refresh chain
   runs; no extra work is needed on the handler side.

### 9.2 Adding a new write route

1. Repeat steps 1–3 of Section 9.1 with `verify_write_access`.
2. Define a Pydantic model for the body (`BaseModel`, e.g. `:1469-1471`); align the field
   names with the DB columns. If a column name comes from user input,
   be sure to whitelist it (the `TOGGLE_COLUMNS`/`CHANNEL_COLUMNS`
   pattern, `:364-376,1629-1630`).
3. Use the `ON CONFLICT(...) DO UPDATE SET ...` pattern in the upsert
   (`:1790-1794`, `:2100-2104`); do not forget to `commit` after every write.
4. If there is no DB, raise `500` with a generic message via `HTTPException` (e.g. `:1787-1788`);
   do not use the `{"error": str(e)}` pattern in new code (the remaining examples
   are in Section 8.4).
5. If it is an action the bot must process, have the route write to the queue instead of calling Discord directly
   (the `pending_actions` `:2066-2068`, `web_actions` `:1908-1911`
   patterns); add the handler on the bot side separately.

### 9.3 Adding a new toggle/setting column

1. Add the column name to the `TOGGLE_COLUMNS` (`:369-376`) or `CHANNEL_COLUMNS`
   (`:364-376`) list — these lists determine both the fields GET reads and the
   values POST accepts.
2. Verify that you updated the same column's table definition on the bot side (`db_log_settings` /
   `log_settings`); there is no DDL on the API side
   (the schema belongs to `shared_db.init` / the bot, `:545-546`).
3. Since the dashboard `SettingsPage` reads these lists dynamically from the API response,
   no client change is needed; if there is a hardcoded list, update it.

### 9.4 New panel permission / RBAC change

1. The read/write distinction lives in the `panel_access_controls` table; a user-based
   record takes precedence over a role-based one (`:318-335`). Adding a new level
   changes the `verify_write_access`/`verify_owner_access` gates and
   `PanelAuthUpdate` validation (`:2091-2094`) together.
2. When adding an owner-only route, use `verify_owner_access`
   (`:358-361`); `verify_guild_access` alone is not enough — the permission field
   is written into the payload inside `verify_guild_access`.

### 9.5 Adding a CORS origin / prod hardening

1. In prod, set the `CORS_ORIGINS` environment variable to a comma-separated origin list;
   if you leave it empty, the default list (including localhost) stays active
   (`:82-107`). Origin resolution happens once at module load (`:115`) —
   a process restart is required for the change to take effect.
2. Behind a reverse proxy, set `TRUST_PROXY_HEADERS=1`; otherwise
   rate-limit and the client IP see the proxy IP (`:146-167`). Only open the header
   if the client→proxy leg is trusted.

### 9.6 Changing the Discord OAuth configuration

1. Update the `DISCORD_CLIENT_ID/SECRET/REDIRECT_URI` values
   (`:223-225`). If there is no `redirect_uri` in the callback body, the module value
   is used (`:733`); the value the dashboard `CallbackPage` sends must match exactly
   what is registered in the Discord application.
2. If a new scope is needed, verify that it is permitted on the Discord side in the callback's
   `/users/@me` and `/users/@me/guilds` calls —
   if both fail, the callback returns `400` and the page shows an error
   (`:780-794`).

### 9.7 Changing token lifetime / refresh behavior

1. Access lifetime: callback `expires_delta` (`:799-808`) and refresh
   (`:848-860`) — change both at the same time.
2. Refresh lifetime: `REFRESH_TOKEN_TTL` is in a single place (`:231`); the vault entry is also
   pruned with this duration (`:250-252`). If you extend the duration, the Discord token's own
   lifetime must also suffice; the refresh endpoint re-queries Discord every time
   and drops to `401` (`:834-842`).
3. The dashboard side makes a single retry (`config.js:43-44`); on concurrent 401s the
   second refresh call can also race — if you want to add a lock,
   that is the place.

---

## 10. Quick reference: which file to look at?

| Topic | File |
| --- | --- |
| Routes, auth, CORS, rate-limit | `web/api/main.py` (this whole document) |
| SQL dialect translation, pool, schema | `core/database.py` (`Database:162`, `init:181`, `_translate_query:259`) |
| Dashboard base URL + token interceptors | `web/dashboard/src/config.js:14-79` |
| OAuth callback page | `web/dashboard/src/pages/CallbackPage.jsx:34-47` |
| Banner upload page | `web/dashboard/src/pages/BannerUpload.jsx:268-277` |
| Bot token issuance (upload token) | Bot side `core/` (outside this document's scope) |
