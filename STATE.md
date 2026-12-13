# STATE — Repo Health Status

Last update: **2026-12-11 00:36 (UTC+03)** · Branch: `night/health-check` · Anchor commit: `d101629`

## 1. Test Status (summary)

| Command | Result |
|---|---|
| `python -m pytest tests/ -q` | **10 passed** (4.3 s) |
| `python -m unittest discover -s tests` | **10 passed / OK** |
| `python tests/test_api_endpoints.py` (direct) | **4 tests OK** |
| `python tests/test_backend_oracle.py` (direct) | **6 tests OK** |
| With no DB access (invalid `DB_DSN`) | API tests **pass**, Oracle tests **skip with a clear reason** |

The tests run against a live Oracle Autonomous DB (thin mode, `tcps`/1522 EZConnect + TNS alias). Two things are needed for the connection: `.env` (`DB_USER`/`DB_PASSWORD`/`DB_DSN`) and at least `tnsnames.ora` + `ewallet.pem` inside `core/wallet/` (the wallet path can be supplied externally via `KUMIHO_WALLET_DIR`). If these are absent, the Oracle tests are **skipped** and the API tests keep running. The tests are **read-only**: thanks to `Database.init(ensure_schema=False)`, no DDL (`ALTER TABLE ... ADD deleted_at`) runs on the test path.

## 2. Root Causes Found and Fixes Made

### 2.1 `DPY-1002: connection pool is not open` — the pool state was lying (ROOT CAUSE)

Symptom: when `pytest tests/` was run, the `test_api_endpoints.py` class passed, then the 4 tests inside `test_backend_oracle.py` blew up with `DPY-1002` / `AssertionError: unexpectedly None`. When the files were run one by one, everything passed.

Root cause: `Database.close()` closes the pool but did not clear the `self.pool` field. Since `shared_db` is a single global object, the first test class's `tearDownClass` closes the pool; the second class sees the *closed but truthy* pool object in the `if not shared_db.pool` check and does not restart it, so an `acquire()` was made on the closed pool.

Fix (`core/database.py`):
- `close()`: before closing the pool, `self.pool = None`, `self._pool_open = False`.
- `init()`: now **idempotent** — returns immediately if the pool is open, rebuilds from scratch if closed/failed; on error, `pool` and `_pool_open` are reset.
- `is_pool_open()` added. Note: `oracledb`'s `pool.opened` field is not "is the pool open" but the **number of open connections**; so the state is kept with the `_pool_open` flag (on the first attempt `pool.opened` was used and gave wrong results).
- `init(ensure_schema=True)` parameter: tests pass `False` so they do not touch the schema.

The same bug existed in application code: `web/api/main.py::get_db_connection` could, due to the `if not shared_db.pool` check, send a request to the closed pool (every request after shutdown / failed init would produce `DPY-1002`). It was switched to the `is_pool_open()` check; no DDL is attempted on the request path (`ensure_schema=False`), schema DDL happens only at startup.

### 2.2 Tests could not be collected without `.env`

In a clone without `.env` (gitignored), `pytest` died at the collection stage: `web/api/main.py` raised `RuntimeError: JWT_SECRET is not set in environment variables!` at import time.

Fix: an **explicitly fake** `JWT_SECRET` default valid **only for tests** (`os.environ.setdefault`) inside `tests/conftest.py` and `tests/dbtools.py` — no real secret is read or written. Since the default is also in `dbtools`, the tests run without pytest too (`python tests/test_x.py`).

### 2.3 Oracle tests looked "failed" when there was no DB

`tests/dbtools.py::ensure_pool(require=...)`:
- `require=True` (live DB integration tests): if a connection cannot be established, the class is skipped with `SkipTest` and the message states the real reason.
- `require=False` (API tests): endpoints already return `0`/empty when there is no DB, tests continue with shape and permission checks.

Verified: with an invalid DSN, `GET /api/global_stats` → `200 {"total_guilds": 0, "total_users": 0}`, Oracle class skipped.

### 2.4 The `test_06` time threshold was measuring network latency

The measurement also covered the TLS/network handshake of the pool's first query (a 1.0 s threshold is flaky on a remote cloud DB). A warm-up query was added, the measurement is done with `time.perf_counter()`, and the threshold is 2.0 s (an unindexed full scan on this table is far above that).

### 2.5 `.gitignore` hole: cache files under `tests/` were open to tracking

The `test_*.py` + `!tests/**` combination made `tests/__pycache__/*.pyc` files "not ignored" (they could accidentally be committed). `__pycache__/` and `*.py[cod]` were re-added after `!tests/**`.

Also, `requirements-dev.txt` was added (`pytest`, `httpx`) — the tests can now be reproduced with [`requirements.txt`](requirements.txt) + the dev file.

## 3. Known Risks / Open Issues

1. **The tests connect to the live (prod) Oracle.** Even though the queries are read-only, running the tests with a separate schema/user is preferred. Validation is currently done against the real data in the `d101629` table (e.g. `channel_cache` 171 rows).
2. **Most tests use `unittest` + a single global event loop**; there is no `pytest-asyncio`. This pattern must be preserved when adding new tests, otherwise pool binding (loop binding) errors come back.
3. **Reconnect attempt per request while the DB is down:** `get_db_connection` tries to open the pool on every request (existing behavior preserved). With no connection, every request pays a DNS/TCP timeout cost; adding a "retry cooldown" can be considered later.
4. `web/api/main.py` still uses `@app.on_event` (deprecated, FastAPI ≥0.100); the behavior is correct, it only produces a warning.
5. `tests/test_backend_oracle.py` contains unused `Database` and `datetime` imports (harmless).

## 4. Running the Tests

```bash
# bağımlılıklar
pip install -r requirements.txt -r requirements-dev.txt

# tercih edilen
python -m pytest tests/ -q

# pytest olmadan
python -m unittest discover -s tests

# canlı DB'ye erişim yoksa: API testleri geçer, Oracle testleri skip edilir
```


## 2026-12-12 — voice print->logger (t_532631cf)

In web/api/main.py, 3 prints in the delete/kick voice handlers became logger.exception (returns unchanged); new tests/test_voice_error_logging.py; 17 related tests passed. See the 2026-12-12 06:34 section of docs/night-shift/WALKTHROUGH.md.
