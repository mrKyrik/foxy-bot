# P1-6 follow-up design — persistent `web_sessions` table + HttpOnly refresh cookie

Status: **IMPLEMENTED (2026-12-12, after schema approval)** — see the WALKTHROUGH entry.
None of the DDL proposed in this document was run in this card; the migration script is
run by a human/DBA (`web/api/migrations/001_web_sessions.sql`).
Basis: P1-6 commit `fcd866a` (`night/p1-discord-token` branch) — the implementation will be built on
top of this branch (in its merged form); this worktree's base is `d101629` and does not include P1-6.

## Current state (after fcd866a)

- The Discord access token is not in the refresh JWT payload; on the server it is kept in an in-memory vault
  `_discord_token_store[sid]` (`web/api/main.py`, P1-6). Constraints:
  lost on restart (401 → re-login), single-process.
- Legacy claim reading (the `discord_access_token`
  fallback inside `_resolve_discord_token`) **must be removed no later than 7 days after the P1-6 deploy**
  (exp of the last old token). This design's implementation timing also closes that.
- Callback (`POST /api/auth/discord/callback`) **drops** the `refresh_token` and `expires_in` fields in the Discord response
  — the Discord authorization_code grant always returns these (docs.discord.com/developers/topics/oauth2,
  Access Token Response: `expires_in: 604800`, `refresh_token` present; offline
  scope is not needed, the existing `identify guilds` scope suffices).
- Refresh token on the frontend in `localStorage['kumiho_refresh_token']`
  (`web/dashboard/src/config.js:42-70`, `pages/CallbackPage.jsx:42-43`) — can be stolen via XSS.
- CORS: `allow_credentials=True`, explicit origin list present (`web/api/main.py:38-52`) — suitable for a cookie.
- DB: Oracle Autonomous (`get_db_connection()` pool, `AsyncOracleConnection`).
  There is no migration framework in the repo; tables are created externally in the existing schema
  (e.g. `panel_access_controls`). `cryptography` is **not** in requirements.txt
  (may be installed locally, but not declared).

## Proposed schema (Oracle) — AWAITING APPROVAL

```sql
CREATE TABLE web_sessions (
    sid               VARCHAR2(64)  NOT NULL,           -- uuid4 hex (32); same value as the sid in the JWT
    user_id           VARCHAR2(32)  NOT NULL,           -- Discord snowflake (existing JWT user_id type)
    access_token_enc  VARCHAR2(1024) NOT NULL,          -- AES-256-GCM, base64(nonce||ct||tag), version-prefixed
    refresh_token_enc VARCHAR2(1024),                    -- same format; Discord refresh token
    access_expires_at TIMESTAMP     NOT NULL,           -- from expires_in in the callback/refresh response
    expires_at        TIMESTAMP     NOT NULL,           -- same as the refresh JWT exp (7 days)
    created_at        TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
    last_refreshed_at TIMESTAMP,
    CONSTRAINT pk_web_sessions PRIMARY KEY (sid)
);
CREATE INDEX ix_web_sessions_user ON web_sessions (user_id);
CREATE INDEX ix_web_sessions_exp  ON web_sessions (expires_at);
```

Notes / points open to human decision:

1. **Type confirmation:** `user_id` must match its type in existing tables (`panel_access_controls.target_id`
   etc.) — the approver must confirm from the existing schema.
2. **Size:** Discord tokens are ~65–500 characters; with GCM+base64 inflation 1024 is comfortable.
   It will be verified in the implementation without logging the actual length (without logging the value).
3. **No FK:** do not create a dependency on a canonical users table; the `user_id` index
   suffices for "close all sessions".
4. **Migration form:** idempotent script (`web/api/migrations/001_web_sessions.sql`),
   made runnable a second time by catching the `CREATE TABLE` error ORA-00955 (already exists).
   Because the script requires wallet/privileges, **it is run by a human/DBA**; the application code does not
   create the table itself (consistent with the existing pattern).
5. **Rollback:** `DROP TABLE web_sessions` — the application returns to the old in-memory-vault path,
   the data-loss impact is only active sessions dropping.

## Encryption

- AES-256-GCM (`cryptography` package added to requirements), random 96-bit nonce per record.
- Key decision (human): **(a)** new env `TOKEN_ENCRYPTION_KEY` (base64 32 bytes) —
  recommended; independent of JWT_SECRET rotation. **(b)** derivation from JWT_SECRET via HKDF —
  adds no env var but if JWT_SECRET changes all sessions drop and the two security domains become coupled.
- Storage format: `v1:` prefix + base64 — version field for future key rotation.
- If the DB leaks, tokens cannot be decrypted without the key; JWT_SECRET/key are outside the DB (in env).

## Flow design

1. **Callback:** `access_token`, `refresh_token`, `expires_in` are taken from the Discord response →
   MERGE into `web_sessions` (upsert; Oracle has no `ON CONFLICT`, the code already translates with _translate_query but
   using MERGE in new code is safer) → the refresh JWT (`{type,user_id,sid,exp}`)
   returns in an **HttpOnly cookie**, `refresh_token` **does not remain** in the response body
   (in the transition version it may return in the body for a while → see transition plan).
2. **Cookie:** `kumiho_refresh=…; HttpOnly; Secure; SameSite=Lax; Path=/api/auth; Max-Age=604800`.
   In dev, `http://localhost:5173 → :3001` is same-site (a port difference does not change the site);
   `Secure` is accepted on localhost in modern browsers. Prod is on the same origin under `/api`.
3. **Refresh (`POST /api/auth/refresh`):** the token is read from the cookie (also from the body during transition) →
   the JWT is verified → the row is fetched by `sid`, `expires_at` checked → if the Discord access token
   has expired/is approaching expiry, a new token pair is obtained with `grant_type=refresh_token` →
   the row is updated (Discord returns a new refresh_token, the old one becomes invalid;
   **atomic update on the same row**). Then the existing users/@me + guilds flow continues exactly as before.
   Two-tab race: if a second concurrent refresh with the same sid uses the old refresh_token,
   Discord may return 401 → the row is protected with a conditional UPDATE comparing `last_refreshed_at`/value;
   the losing side re-reads the current row and takes the access token from there
   (detail in the implementation test).
4. **Logout:** there is currently no endpoint (the frontend only clears localStorage).
   New `POST /api/auth/logout`: the row is deleted + the cookie is cleared with `Max-Age=0`.
5. **CSRF:** a cookie POST is blocked by SameSite=Lax for cross-site POSTs, but as a defence-in-depth suggestion for the subdomain
   scenario: a custom-header requirement on /auth/refresh and /logout (e.g. `X-Kumiho-Refresh: 1`) — it
   cannot be added to a cross-origin request without preflight.
   The decision is the human's (see open questions).
6. **Cleanup:** expired rows are opportunistically deleted on the refresh path; additionally
   an optional single-row periodic cleanup script keyed on the expires_at index.

## Frontend impact

- `config.js`: `localStorage` refresh read/write removed; `withCredentials: true` on axios
  (at least for refresh/callback requests); the 401 interceptor tries the cookie refresh,
  `refresh_token` in the body is no longer expected.
- `CallbackPage.jsx`: refresh_token localStorage write removed.
- Access token flow unchanged (short-lived, in localStorage — out of scope, separate work).
- Transition: if an old client (sending a body refresh from localStorage) is accepted for one more version,
  there is no interruption; recommendation: **for one release** keep the body path open as well,
  then remove it. Legacy **claim** reading is removed in the deploy where this table goes live
  (earlier than the 7-day upper bound — claim-bearing tokens will already have passed once through the cookie/body path
  and been carried into the DB; those that cannot be carried will re-login, acceptable).

## Impact analysis summary

- `web/api/main.py`: callback (2 new fields from the OAuth response), `/auth/refresh`
  (vault → DB lookup + Discord refresh grant if needed), new `/auth/logout`,
  `_discord_token_store` and the legacy fallback are removed. Other endpoints are unaffected
  (access JWT format the same; verify_token/guild flow untouched).
- `requirements.txt`: `cryptography` added. `.env`: (if approved) `TOKEN_ENCRYPTION_KEY`
  — **this card did not touch .env**, a human adds it.
- Dashboard: `config.js`, `CallbackPage.jsx` (no LoginPage scope change **required**).
- Tests: see plan. The existing `test_api_endpoints.py` already cannot run without an Oracle wallet (pre-existing).

## Implementation test plan (after approval)

1. Encryption roundtrip + wrong-key/version-prefix rejection (unit test).
2. DB repository functions instead of `_resolve_discord_token` — with a fake (mock) connection:
   upsert, expiry, conditional-update race, unknown sid → None.
3. Endpoint smoke (TestClient, DB layer monkeypatched): callback Set-Cookie
   `HttpOnly; Secure; SameSite=Lax` and no refresh_token in the body; refresh works cookie-only;
   logout deletes the row; expired row → 401.
4. Real Oracle integration test in a wallet-bearing environment (manual-run note if absent in CI).
5. py_compile + import smoke; P1-6's 6 tests adapted to the new interface.

## Open decisions (requiring human approval)

1. Is the schema as above? (especially the `user_id` type, column names, indexes)
2. Encryption key: (a) a new `TOKEN_ENCRYPTION_KEY` env var, or (b) HKDF derivation from JWT_SECRET?
3. Who runs the migration script, in which environment? (human/DBA; this card does no SSH/deploy)
4. Is a custom-header requirement wanted for CSRF, or is SameSite=Lax sufficient?
5. Should `refresh_token` in the body be kept backward-compatible for one release, or
   a sharp cookie-only transition? (sharp transition = old clients re-login once)
6. Is the logout endpoint in this card's scope? (recommendation: yes, same PR)
