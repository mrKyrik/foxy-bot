# Kumiho — Run and Maintenance Developer Guide

**Date and Time:** 2026-12-11 12:10 (Asia/Istanbul, +03:00)  
**Scope:** Installation, `.env`, PM2, server/deploy flow, GitHub secrets, troubleshooting, git branches + file-by-file explanation of the code  
**Method:** This document was written by directly reading only the code files in this checkout; every technical claim is verifiable with `file:line`. No code was changed. No push/deploy/SSH was performed; the real `.env` was not read.  
**HEAD it is based on:** the `night/doc-isletme` branch, around `29a9585` (the branch inventory below is taken from this branch).

> ⚠️ **Important corrections (verified in the code):**
> 1. The example file name at the repo root is `.example-env` (**not** `.env.example`); the `cp .env.example .env` step in `README.md:52` therefore does not work. See §3.3.
> 2. In this checkout there are **only 3 workflows** under `.github/workflows/`: `deploy-dashboard.yml`, `deploy-docs.yml`, `deploy-landing.yml`. `ci.yml` **does not exist** in this branch.
> 3. There is **no** automated deploy workflow for the bot and the API; only static web outputs (dashboard/docs/landing builds) go to the server via SCP. See §5.

---

## Contents

1. [Architecture overview and data flow diagram](#1-architecture-overview-and-data-flow-diagram)
2. [Installation — step-by-step walkthrough](#2-installation--step-by-step-walkthrough)
3. [`.env` keys](#3-env-keys)
4. [Running with PM2](#4-running-with-pm2)
5. [Server (144.24.243.224) and deploy flow](#5-server-14424243224-and-deploy-flow)
6. [Git branches and merge rules](#6-git-branches-and-merge-rules)
7. [File-by-file explanation: Python bot](#7-file-by-file-explanation-python-bot)
8. [File-by-file explanation: Web API](#8-file-by-file-explanation-web-api)
9. [Data layer (Oracle)](#9-data-layer-oracle)
10. [File-by-file explanation: Frontends](#10-file-by-file-explanation-frontends)
11. [Tests](#11-tests)
12. [Step-by-step guide for common changes](#12-step-by-step-guide-for-common-changes)
13. [Troubleshooting](#13-troubleshooting)
14. [Known risks](#14-known-risks)
15. [Appendix A — Full file coverage inventory](#appendix-a--full-file-coverage-inventory)

---

## 1. Architecture overview and data flow diagram

Kumiho consists of four runnable pieces in a single repo:

|| Part | Technology | Entry point | Port / output |
||---|---|---|---|
|| Discord bot | Python, `discord.py` | `main.py:818` (`main()`) | Discord gateway (no port exposed outward) |
|| Web API | Python, FastAPI + Uvicorn | `web/api/main.py:2243-2245` (`uvicorn.run("main:app", host="0.0.0.0", port=3001)`) | `3001` |
|| Dashboard (panel) | React 19 + Vite | `web/dashboard/src/main.jsx:8-12` | In dev, Vite (5173 default applies in the example env); in prod, static `dist` |
|| Docs site / Landing | Docusaurus / React+Vite | `web/docs/docusaurus.config.js`, `web/landing/src/main.jsx:6-9` | Static build output |

The shared persistent data layer is **Oracle Autonomous Database**; the bot and the API share the same tables. On the bot side, all queries go through the thin async pool of the `Database` class at `core/database.py:162` (the `.agents/AGENTS.md:11-12` rule also mandates this). JSON files are used only as side persistence in three subsystems: automod (`Commands/automod.py:26`), giveaway (`Commands/giveaways.py:24`), fun answers (`Commands/fun.py:30` approx.).

### 1.1 Text data flow diagram

```
Discord user message (f. prefix)
  │
  ├─► main.py:769 on_message ──► bot_bans SQL check (fail-open, see §14)
  │        └─► process_commands
  │              └─► Cog command (Commands/*)
  │                     ├─► core/checks.py:106 kumiho_check predicate
  │                     │     └─► evaluate_kumiho_permissions (core/checks.py:20)
  │                     │           └─► bot_commands_registry + command_permissions (DB)
  │                     └─► bot.db.execute/fetch* (core/database.py)
  │                           └─► SQLite-dialect SQL is automatically translated to Oracle
  │                           └─► Oracle Autonomous DB (thin pool, min 2 / max 20)
  └─► Events/* listeners (message delete/edit, member, voice, invite, audit...)
        └─► log_settings / db_log_settings toggles + channel IDs (DB)
              ├─► an embed to the Discord log channel
              └─► db_event_logs / admin_events tables (visible in the panel)

Web panel (dashboard)
  │
  ├─► Discord OAuth ──► POST /api/auth/discord/callback (web/api/main.py:729)
  │        └─► JWT access (15 min) + refresh (7 days); Discord token in the in-memory vault (sid)
  ├─► REST requests: config.js:25-34 Authorization: Bearer <kumiho_token>
  │        └─► verify_token → verify_guild_access → verify_write/owner (web/api/main.py:290-358)
  ├─► Write operations to DB tables ──► the bot applies them with periodic loops:
  │        ├─► Commands/forms.py:590 web_actions_loop (5 sec)  — web form actions
  │        └─► Commands/leveling.py:949 rank_bg / webhook lifecycle
  └─► Banner upload: one-time upload_tokens (produced by Commands/leveling.py:504,
       consumed by web/api/main.py:2118)
```

### 1.2 Startup flow (bot)

`main.py:818` `main()` → a `handle_crash` exception handler is set up → `bot.db = Database()` → `bot.db.init()` (`core/database.py:181`, the Oracle pool is opened) → `load_cogs()` (`main.py:487`: `*.py` files not starting with `_` under `Commands/`, `Commands/administration/`, `Events/` are loaded as extensions; errors are only logged, the `_SKIP={"moderation"}` legacy exception is at `main.py:494`) → `bot.start(TOKEN)`; in the `finally` block, `db.close()` (`main.py:826-832`).

After the `on_ready` (`main.py:535`) reconnect guard (`_ready_done`), in the background it writes the full guild role/channel/member cache with `bg_sync_cache()`, sets up presence, DMs the owner, and rewrites `bot_commands_registry` from the command tree (`main.py:596-619`).

### 1.3 Persistent View registration (bot)

`KumihoBot.setup_hook()` (`main.py:446`) registers only these persistent (`timeout=None`) button/menu families: ticket (`:449-452`), private voice/AdminVoicePanel (`:458-460`), form (`AdminReviewView`, `DynamicFormTriggerButton`, `DynamicFormRoleSelect`, `:466-469`). Most Views in `Commands/administration/setup.py` are **not** registered → after a restart, the buttons on old setup messages do not respond (§14, Risk 6).

---

## 2. Installation — step-by-step walkthrough

### 2.1 Prerequisites

- Python 3.12 (the README and the workflows base this version; the `requirements.txt` pins are loose ranges).
- Node.js 20 (engine `>=20` in the docs `package.json`; `node-version: '20'` in the deploy workflows — `deploy-dashboard.yml:24`).
- Oracle Autonomous DB access + **wallet** (the contents of `Wallet_<db>.zip` under `core/wallet/`; especially `tnsnames.ora` and `ewallet.pem`) — `README.md:37,54-55`, `STATE.md:15`. Without the wallet and `.env`, the bot/API **will not run**.
- Bot-side startup must always be done from the **repo root** working directory (relative paths: `Data/*.json`, the log path `Data/discord.log` in `core/logger.py:20`, fonts in `Data/fonts/`).

### 2.2 Bot + API (Python)

```bash
git clone https://github.com/mrKyrik/foxy-bot.git   # README.md:41-42
cd foxy-bot
python -m venv venv                                  # README.md:45 (on Windows, venv\Scripts\activate)
source venv/bin/activate                             # or: venv\Scripts\activate
pip install -r requirements.txt                      # README.md:49
pip install -r requirements-dev.txt                  # for tests only, STATE.md:69
```

Then create `.env` at the root according to the table in §3 (beware the example-file-name trap: the file at the root is `.example-env`).

Dev startup:

```bash
python main.py            # bot, README.md:58
cd web/api && python main.py   # API (main.py:2243-2245, 0.0.0.0:3001)
```

### 2.3 Dashboard / Landing / Docs (Node)

Each has its own `package.json`; there is no single command from the root:

```bash
cd web/dashboard && npm ci && npm run dev     # panel (scripts: package.json:6-11)
cd web/landing   && npm ci && npm run dev     # landing (uses oxlint, not eslint)
cd web/docs      && npm ci && npm run start   # Docusaurus (package.json:5-15)
```

For the Dashboard, copy `web/dashboard/.env.example` as `.env` (`VITE_API_BASE_URL`, `VITE_DISCORD_REDIRECT_URI` — see §3.2). In dev, the API base becomes `http://<host>:3001/api` per `web/dashboard/src/config.js:19-22`.

### 2.4 Running the tests

```bash
pip install -r requirements.txt -r requirements-dev.txt   # STATE.md:69
python -m pytest tests/
```

Notes:

- Test fixtures write a fake `JWT_SECRET` (`tests/conftest.py:18-20`) — collection can still be done without the real `.env`; if `.env` is missing, the `RuntimeError: JWT_SECRET is not set` error is **an environment gap, not a test failure** (`STATE.md:33-37`, `docs/DEVELOPER_GUIDE.md:203`).
- Oracle tests connect **read-only** to the live prod DB (`tests/dbtools.py:28-52`, `ensure_schema=False`); while the DB is down these tests skip, the API tests (`GET /api/global_stats → 200 {0,0}`) keep passing (`STATE.md:13,41-45`).
- Running the tests before committing is a mandatory rule (`.agents/AGENTS.md:25`).

---

## 3. `.env` keys

> Only the keys the **code actually reads** are listed in this section. Real values are not written into this document.

### 3.1 Python side (`main.py`, `core/database.py`, `web/api/main.py`)

|| Key | Read at | Default | Required |
||---|---|---|---|
|| `DISCORD_TOKEN` (plus `TOKEN` fallback at `main.py:37-39`) | `main.py:37`; API live endpoints `web/api/main.py:222,676,1591,1606` | none | **Required** for the bot; otherwise `RuntimeError` |
|| `JWT_SECRET` | `web/api/main.py:226,228-229` | none | **Required** for the API; otherwise hard-fail `RuntimeError` |
|| `DB_USER` / `DB_PASSWORD` / `DB_DSN` | `core/database.py:199-201` (plus unused reads at `web/api/main.py:380-382`) | none | Required to open the pool |
|| `DISCORD_CLIENT_ID` / `DISCORD_CLIENT_SECRET` | `web/api/main.py:223-224,741-742` | none | Required for the OAuth callback |
|| `DISCORD_REDIRECT_URI` | `web/api/main.py:225`, this is used if there is no body value (`:733`) | none | Effectively required for OAuth |
|| `OWNER_ID` | `main.py:40-42`; `web/api/main.py:674`; `core/checks.py:18,44` | none | Bot-owner bypass; if missing, the comparison does not match |
|| `KUMIHO_WALLET_DIR` | `core/database.py:50` | `core/wallet` | No |
|| `CORS_ORIGINS` | `web/api/main.py:99` (`parse_cors_origins` `:91-107`) | List of 5 origins (`:82-88`): prod duckdns + `localhost:5173/3000` | No; if empty/not set, the default is used |
|| `TRUST_PROXY_HEADERS` | `web/api/main.py:154` | `""` (off) | No; `1/true/yes/on` means on |
|| `STATUS`, `MY_TWITCH_ACCOUNT` | appear only in `.example-env:3-4` | — | **Not read** in the inspected code paths (although presence at `main.py:40-42` reads these keys, usage was not verified) |
|| `EXTRA_ADMIN_IDS` | `Commands/owner.py:22` | — | Extra admin IDs alongside the bot owner (§7) |

`.env` loading: `web/api/main.py:113,221` (dotenv) and `core/database.py:44-46,196-197`.

### 3.2 Dashboard (Vite) side

|| Key | Read at | Note |
||---|---|---|
|| `VITE_API_BASE_URL` | `web/dashboard/src/config.js:19` | Example: `web/dashboard/.env.example:3` → `http://localhost:3001/api`; if missing, in dev `http://<host>:3001/api`, in prod same-origin `/api` (`config.js:19-22`) |
|| `VITE_DISCORD_REDIRECT_URI` | `web/dashboard/src/pages/LoginPage.jsx:57` | Example: `.env.example:6`; if missing, `<origin>/auth/callback` |
|| `VITE_DISCORD_CLIENT_ID` | `web/dashboard/src/pages/LoginPage.jsx:56` | **Not present** in the example file; if missing, an embedded fallback client id in the code is used |

### 3.3 Example files — known gaps

- Root example file: **`.example-env`** (only `DISCORD_TOKEN`, `OWNER_ID`, `STATUS`, `MY_TWITCH_ACCOUNT`, and `CORS_ORIGINS` in a comment — `.example-env:1-5`). `JWT_SECRET`, `DB_*`, `DISCORD_CLIENT_*`, `KUMIHO_WALLET_DIR`, `TRUST_PROXY_HEADERS` are **not in** this file; the `cp .env.example .env` in `README.md:52` therefore fails. A new developer must assemble `.env` manually from the table in §3.1.
- Dashboard example: `web/dashboard/.env.example:3,6` (the two keys above). `VITE_DISCORD_CLIENT_ID` is not in the example.
- `.gitignore` keeps `.env`, `*.pem`, wallet files, and `*.ovpn` out of the repo (`.gitignore:2,39-48,69`); cleaning secrets leaked in the past requires **human approval**; no automatic rotate/purge is done (`.gitignore:75-77`).

---

## 4. Running with PM2

Production process definition: `ecosystem.config.js:1-35`. The Python interpreter can be overridden with the `BOT_PYTHON` env; the default is `/home/ubuntu/prc/foxy/venv/bin/python3` (`:1`). Three apps, all with `watch: false`, `NODE_ENV: "production"`:

|| App | Script / cwd | Source |
||---|---|---|
|| `Kumiho-Bot` | `main.py`, `cwd: "."` (repo root) | `ecosystem.config.js:5-14` |
|| `Kumiho-API` | `main.py`, `cwd: "./web/api"` | `ecosystem.config.js:15-24` |
|| `Kumiho-Dashboard` | `./node_modules/vite/bin/vite.js --host 0.0.0.0`, `cwd: "./web/dashboard"` | `ecosystem.config.js:25-34` |

```bash
pm2 start ecosystem.config.js
pm2 status && pm2 logs Kumiho-Bot
```

Rules (`.agents/AGENTS.md:8-9`):

- Startup/management is done via **PM2** over WSL; raw `node`/`python` processes are not used.
- The alternative single commands in `README.md:60-63` (`pm2 start main.py --interpreter python3`, API and `pm2 start npm -- run dev --prefix web/dashboard`) are not exactly the same as the ecosystem definition; in production the ecosystem is authoritative.

**Caution:** **No build is done** on the server. If `npm run build` is run on the server, `dist` permissions break and `EACCES` crashes occur (`.agents/AGENTS.md:5`). Builds are done only in CI (§5).

---

## 5. Server (144.24.243.224) and deploy flow

### 5.1 Server identity (verified in the code)

- Server IP: `144.24.243.224` (Ubuntu) — `.agents/AGENTS.md:33`; SSH example `ssh ubuntu@144.24.243.224` in the same file at `:4`.
- Deploy target directory: `/home/ubuntu/prc/foxy` — the `target` in all three workflows (`deploy-dashboard.yml:40` and equivalent lines). The default Python venv path is also in this directory (`ecosystem.config.js:1`).
- **Rule:** No SSH/SCP to the VPS without explicit permission from the user for that operation (`.agents/AGENTS.md:4`). For this document too, SSH was **not** performed; the live state of the server was not verified in this document.

### 5.2 Workflows (the 3 files present in this checkout)

Common pattern (the same in all three workflows):

|| Step | Value | Source (dashboard example) |
||---|---|---|
|| Trigger | `push` → branch `main` or `fresh-main` + the relevant path | `deploy-dashboard.yml:3-10` |
|| Runner | `ubuntu-latest`, `timeout-minutes: 15` | `:14-15` |
|| Build | Node 20 → `npm ci` → `npm run build` | `:20-31` |
|| Delivery | `appleboy/scp-action@v1.0.0`, `overwrite: true`, target `/home/ubuntu/prc/foxy` | `:34-41` |

|| Workflow | Paths it watches | SCP source |
||---|---|---|
|| `deploy-dashboard.yml` | `web/dashboard/**` + the workflow itself | `web/dashboard/dist` (`:39`) |
|| `deploy-docs.yml` | `web/docs/**` + the workflow itself | `web/docs/build` (`:39`) |
|| `deploy-landing.yml` | `web/landing/**` + the workflow itself | `web/landing/dist` (`:39`) |

**Out of scope (important):** There is **no** workflow deploy for the bot (`main.py`, `Commands/`, `Events/`, `core/`) and the API (`web/api/`). How these changes reached the server (manual/user-controlled flow) cannot be verified from the files in this repo; this document makes no claim about that flow.

### 5.3 GitHub secrets (names only)

The same three secrets are used in all three workflows (`deploy-dashboard.yml:36-38`):

|| Secret | Used at | Meaning |
||---|---|---|
|| `VPS_IP` | `host:` | Target server address (the numeric value is not written in the repo; server context is in `.agents/AGENTS.md:33`) |
|| `VPS_USER` | `username:` | SSH user |
|| `VPS_SSH_KEY` | `key:` | Private key for SCP |

Secret values are **not found** in this document and must not be.

### 5.4 Pre-deploy checklist (derived from the files)

1. Does the changed path match the workflow's `paths:` filter? (e.g. `web/dashboard/**`)
2. Is the target branch `main` or `fresh-main`? A push to another branch does **not** trigger a deploy.
3. Were the relevant tests run locally? (`.agents/AGENTS.md:25` — the rule against committing without running tests)
4. Do not run a build on the server; the build is in CI (§4).

---

## 6. Git branches and merge rules

### 6.1 Rules written in the repo (only these are verifiable)

- **Deploy branches:** Only `main` and `fresh-main` pushes trigger a deploy (the workflows' `branches:` lists). This is a de facto branch rule; it is not a merge strategy.
- **Test gate:** The relevant tests must be run before committing (`.agents/AGENTS.md:25`, `docs/DEVELOPER_GUIDE.md:200`).
- **Backward compatibility:** Zero breaking changes (`.agents/AGENTS.md:26`).
- **Report naming:** `docs/<son_commit_hash>-<ozellik>_report.md`, date-time in the heading (`.agents/AGENTS.md:29-30`). The branch this document lives on (`night/doc-isletme`) is also part of this tradition.
- **No remote operations without permission:** No SSH without permission, no build on the server (`.agents/AGENTS.md:4-5`).

### 6.2 Branch inventory (this checkout, `git branch -a` summary)

- Main line: `main`, `fresh-main`, this task's branch `night/doc-isletme`.
- Working-branch pattern: `night/<topic>` (e.g. `night/ci-gate`, `night/dashboard-inline-errors`, `night/webapi-error-leak-b`, `night/doc-bot-cekirdek`, `night/doc-veri-katmani`, `night/doc-web-api`, `night/doc-web-panel`, `night/doc-komutlar`) — night-shift work proceeds with this pattern of branch + short commit + report.
- Others: `feature/db`, `analyze-project-architecture-documentation`, `document-gemini-feature-commands`, and worktree branches (`kumiho/t_<id>-...`).
- Note: the `night/health-check @ d101629` record in `STATE.md:3` is **not current** in this checkout (an old status note); branch facts must be taken from `git branch` output.

### 6.3 Rules **NOT present** in the repo (no fabrication)

No formal **PR/merge/branch-protection rule is defined** in the inspected files (README, STATE, AGENTS, DEVELOPER_GUIDE, workflows): squash or merge, who approves, whether direct push to `main` is allowed — none of this is written. This document therefore **declares** no merge rule; only the observed de facto pattern (above) is conveyed. If a written merge rule is wanted, a separate approved task is required.

---

## 7. File-by-file explanation: Python bot

**Common pattern (all cogs):** `async def __init__(self, bot)` → commands `@commands.command/group` + `@kumiho_check('public'|'owner')`, signature `(self, ctx, ...) -> None`; caller = discord.py dispatch → `core/checks.py:106` predicate. At the end of every module there is an `async def setup(bot)`; the caller is `load_cogs` at `main.py:487`. **Exceptions are marked separately.**

### 7.1 `main.py` (838 lines)

Purpose: entry point, help system, bot events, anti-crash. Prefix `f.` (`main.py:477`); intents message_content/members/presences/voice_states/invites (`:56-62`).

|| Item | What it does / parameters-return | Who calls it |
||---|---|---|
|| `main()` `:818` | Sets up the exception handler, opens the DB, loads the cogs, `bot.start(TOKEN)`; at the end, `db.close()` | `__main__` |
|| `load_cogs()` `:487` | Loads the `*.py` files under `Commands/`, `Commands/administration/`, `Events/`; logs the error, the bot continues with the missing cog (`:501-528`); `_SKIP={"moderation"}` (`:494`) | `main()` |
|| `KumihoBot` `:440`, `setup_hook()` `:446` | Registers the persistent Views (§1.3) | discord.py |
|| `HelpPagesView` `:68`, `MyHelp(DefaultHelpCommand)` `:247` | `f.help` pages; the owner category is hidden from unauthorized users (`send_bot_help:289`); 120 s timeout | discord.py `f.help` |
|| `on_ready()` `:535` | Reconnect guard (`:540-543`); `bg_sync_cache()` `:552`; presence `:571`; owner DM `:582`; rewrites `bot_commands_registry` `:596-619` | discord.py |
|| `on_guild_join/channel_create/delete/update` `:629-663` | Channel cache sync; delete is a soft-delete (`:644`) | discord.py |
|| `_handle_command_error` `:671`, `on_command_error` `:736`, `on_app_command_error` `:752` | Command error mapping; `CheckFailure` log-only (`:729`) | discord.py |
|| `on_message(message)` `:769` | Bot-ban SQL check; on a DB error, `pass` → **fail-open** (`:782-783`) | discord.py |
|| `handle_crash/handle_sys_crash/handle_thread_crash` `:791-803` | Only logs; no automatic recovery | event loop |

### 7.2 `core/` 

- **`core/__init__.py`** (2 lines): package marker, no functionality.
- **`core/logger.py`**: `setup_logging(log_file="Data/discord.log", level=INFO)` (`:20`); idempotent (`_CONFIGURED` `:29`), rotating file 5MB×3 DEBUG + INFO console (`:48-71`), `discord.*` WARNING (`:75-77`). Caller: `main.py:50` (at module load). Risk: the path is relative — if the CWD is not the root, the log goes to the wrong place.
- **`core/checks.py`** (122): Central authorization. `evaluate_kumiho_permissions(interaction_or_ctx, cmd_name, default_access) -> bool` (`:20`): DM rule (`:36`), bot owner (`OWNER_ID`) and guild owner bypass (`:44-50`), DB `command_permissions.is_enabled/allowed_roles` JSON role check (`:56-79`), admin bypass (`:89`), fallback owner-raise/public-True (`:93-98`); a DB error is **fail-closed** `CommandNotAllowed` (`:80-84`). Decorators: `kumiho_check(default_access="public")` (`:100`, prefix; marks `__kumiho_default_access__`, which the registry reads at `:105`) and `kumiho_app_check` (`:112`, slash). One SQL query per command; a broken `allowed_roles` JSON denies everyone (`:70-72`).
- **`core/embed.py`** (93): `EmbedBuilder(title, description, color=blurple)` (`:25`) fluent API: `set_author/set_thumbnail/set_image/set_footer/add_field/set_timestamp/set_color` (`:44-85`, all `self`), `build() -> discord.Embed` (`:91`). Caller: all cogs.
- **`core/utils.py`** (105): `json_load(file) -> dict` (`:24`, missing/broken → `{}`), `json_save(file, data)` (`:46`, not atomic), `parse_duration(str) -> int` in seconds (`:71`; `10m/2h30m/1d`, unitless = minutes), `CONFIRM_WORDS` (`:105`).

### 7.3 `Commands/administration/`

- **`moderation.py`** (1202): `Moderation` cog (`:31`). Helpers: `_can_use_panel(interaction) -> bool` (`:47`, fail-closed), `_panel_ctx` (`:59`, fake ctx), `_log(ctx, action_type, target_id, reason)` (`:65`; `bot.dispatch("mod_action", ...)` + `log_admin_event` `:74-82`), `can_moderate(ctx, user) -> bool` (`:84`). Command pattern (all owner + the relevant permission): `kick:122, ban:154, unban:186, softban:214, timeout:273, untimeout:316, purge:348, slowmode:377, warn:431, warns:470, clearwarn:506, vmute:541, vunmute:565, vdeafen:589, vundeafen:613, vdisconnect:637, vmove:663, create_channel:700, delete_channel:713, nuke:732, modlogs:757, modpanel:805`. Module level: `parse_timeout_duration:815`, `parse_purge_amount:832`, `_show_confirm:841`; UI: `ModConfirmView:854, ReasonModal:928, TimeoutModal:956, PurgeModal:992, UnbanModal:1018, SlowmodeModal:1052, MemberSelect:1074, ModPanelView(timeout=None):1111` (button/modal steps are re-authorized with `_can_use_panel`).
- **`settings.py`** (216): Discord log channels + switches (`log_settings`). `get_log_settings(guild_id)` (`:21`), `log` group (`:27`), `log_set(ctx, log_type, channel)` (`:39`), `_toggle_log(ctx, column_name, state, log_name)` (`:57`; `log_settings` + `db_log_settings` sync `:64-73`). Subgroups delegate in a single line: `log_text/delete/edit:80-88`, `log_voice/join/switch/stream:93-105`, `log_mod/role/channel/msg:110-122`, `log_server/update/emoji/role/perm:127-143`, `log_warn/add/remove:148-156`, `log_ticket/create/close:161-169`, `log_app/create/accept/reject:174-186`, `log_invite/create/use:191-199`, `log_role/add/remove:204-212`. **Critical exception:** this cog has no `@kumiho_check`/`cog_check` at all (verified: grep is empty) → any member can change the log channel / turn the switch off. See §14 Risk 1.
- **`db_settings.py`** (322): Web-panel DB log switches (`db_log_settings` + `db_event_logs`), a pattern symmetric with `settings.py`: `db` group (`:21`), `_toggle_db_log(ctx, column_name, state, log_name)` (`:121`), subgroups `text/voice/mod/server/warn/ticket/app/invite/role` (`:142-274`), `dblog(ctx, event_type, user, limit)` (`:279`). **The same critical exception:** no authorization check; anyone can flip switches and read the log history with `dblog` (`:20,278`).
- **`permissions.py`** (215): Slash permission management (`command_permissions`, `panel_access_controls`). `yetki` group: `ekle(interaction, komut_adi, rol):26, kaldir:61, listele:87`; `komut-kapat:115, komut-ac:136`; `panel_yetki` group: `ekle(interaction, hedef, seviye):163, sil:183, listele:197`. **Exception:** in slash commands, prefix `@kumiho_check("owner")` is used instead of `@kumiho_app_check` (`:26` etc.) — it must be verified that it works on the app side with the predicate's `ctx.command` expectation. `@app_commands.default_permissions(administrator=True)` is only Discord UI hiding, not a real check.
- **`setup.py`** (1523): `SetupSystem` (`:1499`) + `setup_cmd(ctx)` (`:1511`, owner) → `SetupMainView/SetupDropdown:1492,1398`. About 95% of the file consists of View/Select/Modal classes: log (`LogToggleView:22, LogDetailedSettingsDropdown:100, LogSetupView:140`; `LOG_CATEGORIES:9` column map), ticket (`TicketCategory/Log/SupportRoleSelect:230-258, TicketSetupView:271`), voice (`VoiceHub/CategorySelect:356,370, VoiceSetupView:384`), level (`LevelNotification/IgnoreSelect:443,457, LevelRewardModal:473, RewardRoleSelect/View:501,511, LevelMultiplierModal:521, MultiplierRoleSelect/View:549,559, XPManageModal:569, XPUserSelect:630, LevelSetupView:642, LevelDetailedSettingsDropdown:747`), form wizard (`FormWizardState:765, FormQuestionsModal:777, FormSummonView:840, FormStep3View:878, FormTypeSelectView:957, FormInitModal:982, FormSetupView:1004, FormDetailedSettingsDropdown:1049`), automod (`AutoModDetailedSettingsDropdown:1143` — reads/writes `Data/automod.json` `:1154-1163`), forum (`ForumSetupView:1320`), giveaway (`GiveawaySetupView:1359`). Common pattern: `save_setup/quick_setup/reset_setup` buttons write to the DB; channel selection is by f-string column (`:58,60,80-82`). Risk: most `timeout=None` Views are not registered in `setup_hook` → dead buttons after a restart; the bulk UPDATEs in `quick_setup` (`:179-196`) leave a half-install on partial failure.
- **`__init__.py`** (6 lines): package marker.

### 7.4 `Commands/` (top level)

- **`automod.py`** (369): `AutoMod` (`:37`), data `Data/automod.json` (`:26`, relative). `cog_load/unload:61,64`, `cleanup_spam_history` loop 5 min (`:68`), `on_message_edit` (`:79`), `on_message` (`:96`; antilink/antispam/antiprofanity/antizalgo → delete + timeout `:123-208`; spam history in memory in `self.spam_history`; whitelist role check). Commands owner: `automod_group:227, automod_antilink:250, _antispam:265, _antiprofanity:280, _antizalgo:295, whitelist_group:310, whitelist_add:322, whitelist_remove:346` (writes to JSON). Risk: the JSON is not atomic; on restart the spam history is reset; CWD-dependent.
- **`economy.py`** (1489): `Economy` (`:102`), tables `economy/inventory/economy_extras/eco_bans`. Helpers: `_get_lock(guild, user)` (`:117`, per-user `asyncio.Lock`), `cog_before/after_invoke:122,126`, `_ensure_economy/_ensure_extras:137,144`, `get/set/add_* :150-203`, `cog_check(ctx)` (`:204`, **exception:** an eco-ban SQL check in every command), `on_message` listener (`:224`, praise with a 3 h cooldown). Commands mostly public: core `balance:318, deposit:338, withdraw:363, daily:390, work:413, beg:457, fish:482, hunt:516, mine:550`; shop `shop:587, buy:605, sell:634, inventory:664, use:685`; gambling `slots:718, gamble:782, roulette:828, blackjack:880, highlow:998, crime:1051, scratch:1091, rob:1111`; social `pay:1178, marry:1201, divorce:1249, profile:1271, leaderboard:1305, cooldowns:1328`; subsystems `perk_group/color/title:259-317`, `farm_group/plant/water/status/harvest:1355-1456`. Risk: lock + transaction discipline is critical in every command that changes the balance; a race = double spending.
- **`forms.py`** (815): `FormsCog` (`:560`) + UI (`ReasonModal:17, FormAdminSettingsView:110, AdminReviewView(timeout=None):124, DynamicFormModal:257, DynamicFormRoleSelect:438, PublishModeView:485, DynamicFormTriggerButton:511`). The `web_actions_loop` at 5 s (`:590`) applies the web panel actions. Slash: `form_olustur:657, form_sil:748, form_mesaji_gonder:766` (`@kumiho_app_check('owner')`, autocomplete `:732`). Risk: modal state is decoded from the `custom_id` string (`_parse_state:229`) — if the format changes, the buttons die silently.
- **`forums.py`** (102): `Forums` (`:9`): `forum_group:24, forum_olustur(ctx, isim):36, forum_mesaj(ctx, forum, baslik, icerik):58, forum_sil(ctx, forum):81` (owner; `forum.delete()` `:88` is irreversible).
- **`fun.py`** (1023): `Fun` (`:81`). `get_reaction_gif(action)` (`:111`, external API, 5 s timeout `:149`). Fun commands public + cooldown: `8ball:169, joke:239, mock:254, love:267, howgay:432, iq:482, meme:510, cat:535, dog:559, coinflip:583, roll:597, rps:613, choose:646, fact:658, trivia:690`; reaction GIF family `slap:787 ... dance:1010` (all delegate to `_send_reaction:813`). **Exceptions:** `say(ctx, target, message):182` owner-only impersonation; **no authorization in the rage family** — `rage_group:339` has only a cooldown, anyone can write to the `ragepoints` table (`:365-430`). On an external API outage the commands degrade, the bot does not crash.
- **`giveaways.py`** (295): `Giveaways` (`:34`), data `Data/giveaways.json` (`:24`). `check_active_giveaways` loop 10 s (`:52`), `_end_giveaway(gw, data)` (`:74`). Owner commands: `giveaway_group:131, start(ctx, duration, prize):143, end(ctx, message_id):199, reroll:222`; the authorization mark for `list:266` was not verified. Risk: no file lock; the loop scans all records every 10 s.
- **`leveling.py`** (1441): `Leveling` (`:366`) + Pillow generation functions (synchronous; called with `asyncio.to_thread`): `_get_xp_needed(level):41, compute_xp_after:49, parse_hex_color:70, _generate_levelup_card_sync:112, _generate_leaderboard_image_sync:161, _render_rank_card_sync:265`. Cog: `_ensure_level_tables/_load_caches:415,418` (settings are cached in memory — if the DB is changed manually, a restart is required), `_apply_xp_delta(guild_id, user_id, delta):458`, `_create_rank_bg_token(user_id) -> str` (`:504`, 15-minute UUID, `upload_tokens`), `add_xp(member, xp_gain, is_voice, voice_minutes, fallback_channel):535`, listeners `on_message:636, on_voice_state_update:660`, `sync_voice_times` loop 60 min (`:691`). Commands: `rank(ctx, member):713`, `rankpanel:743` public; owner group `level_group:765, reward_*:778-824, multiplier_*:826-870, ignore_*:872-899, channel:900-925, xp_rate:927-947`; public exceptions `rank_bg:949` (upload link to DM `:956` — external dependency), `rank_color:975`; `leaderboard_xp:989, leaderboard_voice:1008`; **exception:** `add/remove XP:1026,1037` use `@has_permissions(administrator)` — turning a command off from the panel can bypass these. Risk: a dual XP source (messages + voice sessions + 60-minute sync) requires double-count auditing.
- **`nsfw.py`** (84): `Nsfw` (`:28`): `nsfw_group:50`, subcommands `bdsm:58, hentai:66, feet:72, rule34:78` — no content, `HORNY_DONKEY_QUOTES:13` troll replies. **Exception:** no `@kumiho_check`, only a cooldown; turning it off from the panel does not affect this cog.
- **`owner.py`** (219): `Owner` (`:26`), **exception:** its own `cog_check(ctx)` (`:45`) — `EXTRA_ADMIN_IDS` (`:22`) ∪ `OWNER_ID` ∪ `bot.is_owner`; if it rejects, `NotOwner`. `_resolve_user(ctx, target) -> (id|None, display)` (`:63`). Commands: `givemoney:84, takemoney:110, ecoban:133, ecounban:149, botban:163, botunban:179` (`bot_bans` — read at `main.py:776`), `sync(ctx):195` (slash tree sync — global sync rate-limit risk).
- **`private_voice.py`** (773): `PrivateVoice` (`:334`) + UI: `AdminActionView(timeout=None):15`, `AdminVoicePanelView(timeout=None):30`, `PrivateVoiceView(timeout=None):211` (lock/hide/rename/limit/bitrate/kick/transfer `:225-332`). Cog: `cleanup_empty_rooms` loop 5 min (`:397`), `oda_kurulum(ctx):450` owner, `on_voice_state_update(member, before, after):532`. **Verified risk:** inside `AdminActionView.force_delete` (`:21-25`) there is **no** authorization check (only `defer` + `channel.delete`) — the context in which the button is seen is assumed to imply authorization; this code path performs no authorization check.
- **`role_sync.py`** (70): `RoleSync` (`:9`): single command `sync_roles(ctx):22` owner — fully syncs all members' roles to the cache tables. Risk: if the full rewrite is interrupted halfway, the role cache empties (§9).
- **`suggestions.py`** (210): `Suggestions` (`:20`): `suggest(ctx, text)` group+command (`:35`, public with cooldown), `suggest_channel(ctx, channel):104` owner, `_update_status(ctx, suggestion_id, status, color, status_text, reason):117`, `suggest_approve:169, suggest_deny:181, suggest_consider:193` owner.
- **`tickets.py`** (682): `generate_html_transcript(channel, bot) -> str` (`:21`, last 1000 messages, images embedded as base64). UI: `TicketReasonModal:83, TicketCloseView(timeout=None):183, TicketConfirmCloseView:299, TicketOpenView:406`. `Tickets` cog (`:481`): `cleanup_task` loop 30 min (`:501`), owner commands `ticket_group:550, ticket_setup:562, ticket_add/remove:580,632`. The persistent Views are registered in `setup_hook`. **Verified risk:** transcript XSS — `channel.name`, `m.author.display_name`, and message content are embedded into HTML without `html.escape` (`:27,61,72` surroundings; lines verified visually).
- **`utils.py`** (319): `Utils` (`:25`): `ping:41, owners:55, banner:69, avatar:90, about:113, userinfo:228` — all `@cooldown(1,5,user)`, **no** `@kumiho_check` (open to everyone; `owners` exposes the owner list `:55-65`, `about` gives psutil system info `:113`, `banner` `fetch_user` `:72` rate-limit cost).

### 7.5 `Events/` (all listener cogs)

Common pattern: `get_log_channel(guild) -> TextChannel|None` — reads the channel ID from the DB, with a `fetch_channel` fallback; the switches are read from the `log_settings` / `db_log_settings` tables.

|| File | Class / main listeners | Note |
||---|---|---|
|| `applications.py` (90) | `ApplicationEvents:8`; `on_thread_update(before, after)` `:23` | Audit/DB on every thread update — rate-limit noise |
|| `invites.py` (121) | `InviteEvents:8`; `on_ready:31, on_guild_join:36, on_invite_create:40, on_invite_delete:47, on_member_join:54` | The invite cache is in memory (`:13`) — empty on restart, misattribution on first joins |
|| `members.py` (298) | `Members:17`; `on_member_remove:45, on_member_join:103` (saved_roles restore), `on_member_update(before, after):148`, `on_member_ban:261, on_member_unban:279` | Restoring roles on join is a privilege-escalation vector |
|| `messages.py` (189) | `Messages:8`; `on_message_delete:31, on_message_edit:115, on_bulk_message_delete:166` | The audit cache (`_audit_cache:13`) is not cleaned; bulk-delete flood risk |
|| `moderation_events.py` (92) | `ModerationEvents:8`; `on_audit_log_entry_create(entry):26` | Catches manually performed actions; possible double logging with bot commands |
|| `offline_forms.py` (102) | `OfflineForms:10`; `random_publish_loop` 30 s (`:19`), `on_presence_update:38`, `_publish_form(row):55` | Loop + presence double-publish race |
|| `server.py` (252) | `ServerEvents:8`; `on_guild_channel_create:51, _delete:75, _update:104, on_guild_role_create:147, _delete:165, on_guild_update:182, on_guild_emojis_update:211`, `_get_audit_user:39`, `_send_log:245` | Double processing with the channel cache events at `main.py:638-666` (idempotency note at `main.py:650-651`) |
|| `voice.py` (198) | `VoiceEvents:9`; `on_ready:17` (guarded session restore), `on_voice_state_update(member, before, after):69` | Session durations are in memory (`sessions:14`) — lost on restart; if the intent is off, events silently never arrive |

---

## 8. File-by-file explanation: Web API

### 8.1 `web/api/main.py` (2245 lines)

App: `FastAPI(title="Kumiho Log Dashboard API", lifespan=lifespan)` (`:75`); at startup, `shared_db.init()` + an attempt to ALTER `channel_cache.deleted_at`, at shutdown, pool close (`:42-72`). Startup: `uvicorn.run("main:app", host="0.0.0.0", port=3001)` (`:2243-2245`).

Core helpers/classes: `parse_cors_origins` (`:91`), rate-limit helpers (`:146-193`), Discord token vault (`:243-285`), `AsyncOracleCursor` (`:395`), `AsyncOracleConnection` (`:466`), `get_db_connection` (`:543`), `fetch_kumiho_db_data` (`:640`), `resolve_allowed_guilds` (`:666`).

**Auth chain:** `HTTPBearer` (`:288`) → `verify_token` (`:290`; 401 if `type != "access"` `:296-298`) → `verify_guild_access` (`:300`; 403 if not authorized; owner → `owner`, otherwise `write > read` in the order user→role in `panel_access_controls`, error/default `read` `:313-349`) → `verify_write_access` (`:353`) / `verify_owner_access` (`:358`).

- **JWT:** HS256; access token 15 min (`:806,855`), payload `type,user_id,username,allowed_guilds,owned_guilds,guilds_data,exp`. Refresh 7 days (`:231`), payload `type=refresh,user_id,sid,exp` — the Discord token is **not written** into the payload (`:266-272`); it is kept in the server-memory `_discord_token_store` via `sid` (`:240`) → **sessions are lost on restart**, there is a single-process assumption.
- **OAuth:** callback code→token exchange (`:739-762`), PKCE `code_verifier` optional (`:747-748`); `resolve_allowed_guilds` (`:666`) filters to the guilds the bot is a member of; authorization paths: bot owner / guild owner / `MANAGE_GUILD` (0x20) / `ADMINISTRATOR` (0x8) / mod role (`:706-719`).
- **CORS:** `CORSMiddleware` (`:117-123`), `allow_credentials=True`, methods/headers `*`; origins from `CORS_ORIGINS` (§3.1). If empty/not set, a copy of the default list (`parse_cors_origins:91-107`).
- **Rate limit:** 10 requests / 2 s, per IP (`:127-128`), middleware (`:196-213`) → 429. Exempt: OPTIONS + `/`, `/health`, `/docs`, `/redoc`, `/openapi.json`, `/api/global_stats` (`:134-141,170-173`). `X-Forwarded-For` is **ignored** by default (spoof protection, `:146-167`); `TRUST_PROXY_HEADERS=1` is required for a correct counter behind a proxy.
- **Banner upload:** not the JWT, but a one-time form `token` (`upload_tokens`); atomic delete (`:2170-2174`), 5 MB limit (`:2178`), magic-byte PNG/JPEG/WEBP/GIF (`:2182-2193`), 10 MP / 4000 px limit (`:2197-2201`).

### 8.2 Endpoint inventory (42 in total, all `/api/*`)

|| Group | Endpoints (@line) | Authorization |
||---|---|---|
|| Auth | `POST /api/auth/discord/callback` @729, `POST /api/auth/refresh` @816 | public |
|| General | `GET /api/global_stats` @871 | public |
|| Guild/list | `GET /api/guilds` @896 | token |
|| Statistics/log | `GET /api/stats/{guild_id}` @901, `GET /api/users/{guild_id}/{user_id}/roles` @1013, `GET /api/logs/{guild_id}` @1026 | guild (read+) |
|| Channels | `GET /api/channels/{guild_id}` @1182, `GET /api/discord-channels/{guild_id}` @1213 | guild |
|| Private voice | `GET /api/voice_rooms/{channel_id}` @1242, `DELETE ...` @1341, `POST .../kick/{user_id}` @1387 | token + room-owner check in the body |
|| Voice settings | `GET/PATCH /api/voice_settings/{user_id}` @1260/@1287 | token + own user_id |
|| Room setup | `POST/DELETE /api/settings/oda-kurulum/{guild_id}` @555/@602, `POST .../manual/...` @1443 | write |
|| Settings | `GET/POST /api/settings/{guild_id}` @1479/@1626, `POST /api/settings/tickets/{guild_id}` @1546, `POST /api/channel-setting/{guild_id}` @1663 | GET guild; POSTs write |
|| Discord lists | `GET /api/discord-roles/{guild_id}` @1589, `GET /api/discord-members/{guild_id}` @1604, `GET /api/roles/{guild_id}` @1916 | guild |
|| Notes | `GET /api/notes/{guild_id}/{user_id}` @1701; `POST /api/notes/{guild_id}` @1712, `DELETE /api/notes/{guild_id}/{note_id}` @1726 | GET guild; POST/DELETE write (+ adder/owner on delete) |
|| Commands | `GET/POST /api/commands/{guild_id}` @1755/@1783, `POST .../category/...` @1974, `POST .../roles` @1993, `POST .../roles/remove` @2023 | GET guild; POST write |
|| Forms | `GET/POST /api/forms/{guild_id}` @1819/@1838, `PUT/DELETE /api/forms/{guild_id}/{form_id}` @1863/@1891, `POST .../summon` @1901 | GET guild; the rest write |
|| Action/RBAC | `POST /api/actions/{guild_id}` @2060 (write); `GET/POST/DELETE /api/panel_auth/...` @2079/@2089/@2108 (owner) | write / owner |
|| Banner | `POST /api/upload-banner` @2118 | one-time token |

---

## 9. Data layer (Oracle)

### 9.1 `core/database.py` (646 lines)

Purpose: a thin wrapper on top of the Oracle thin-mode async pool that accepts SQLite-dialect SQL. All cogs and the API talk through `bot.db` / `shared_db`.

|| Item | Description |
||---|---|
|| `DBRow(cols, vals)` `:7` | Case-insensitive dict + index access (`__getitem__/get/__contains__` `:13-36`); the rowfactory for `fetchone/fetchall` |
|| `_split_sql_segments` `:76`, `_apply_outside_literals` `:124`, `_code_only` `:132`, `_split_top_level_commas` `:139` | Helpers that protect the inside of literals/comments from translation |
|| `TABLE_PRIMARY_KEYS` `:52-74` | PK map for 22 tables (used in MERGE generation); **when a new table is added, this must be updated** |
|| `Database.init(ensure_schema=True)` `:181` | Pool min 2 / max 20 / inc 2, wallet `KUMIHO_WALLET_DIR` (`:50`) |
|| `_translate_query(query) -> str` `:259` | `?` → `:1,:2`; `LIMIT n` → `FETCH FIRST`; `INSERT OR REPLACE/IGNORE` and `ON CONFLICT` → MERGE; `level` → `"LEVEL"` (`:275-354`) |
|| `execute/fetchone/fetchall/executemany` `:357-390` | Core API; `execute` commits |
|| `log_admin_event` `:402`, `log_db_event` `:423`, `log_db_events_bulk` `:474` | Log writes; `log_db_event` checks the `db_log_settings` switch + channel name snapshot (`:450-456`) |
|| `update_user_cache` `:508`, `update_channel_cache` `:526`, `bulk_sync_channel_cache` `:544`, `mark_channel_deleted` `:565` | Cache sync; delete is a **soft-delete** (`deleted_at`) |
|| `update_role_cache` `:574`, `sync_user_roles_bulk` `:583`, `add_user_role/remove_user_role/clear_user_roles` `:597-622` | `user_current_roles` sync |
|| `fetch_admin_events` `:624` | The limit is embedded with an f-string (`:633,642`) — the caller must never take the value from user input |

**Known traps:**
- The regex translator is fragile: q-escape is not supported (`:85`); `LIMIT`/`level`/`?` patterns inside literals are preserved, but callers using raw Oracle SQL outside the translation (MERGE/SYSTIMESTAMP) break the assumption.
- In a table not in the PK map, the MERGE fallback uses the first column (`:294`).
- `sync_user_roles_bulk` DELETE+INSERT is not atomic (`:589-593`) — if interrupted halfway, the role cache stays empty.
- `close()` pulls the pool to `None` (DPY-1002 protection, `:242`); `init()` is idempotent, `is_pool_open()` `:226`.

### 9.2 Channel name loss lesson (past bug, preserved in the code)

Log lines are resolved with a `channel_cache` JOIN; that is why channel rows are **not** hard-deleted (`deleted_at` soft-delete; the column is added idempotently at bot/API startup) and, on log insert, the channel name is embedded into `details` as a snapshot (`core/database.py:450-456`). The historical name loss came from the bulk-sync DELETE — do not break this pattern when writing new code.

---

## 10. File-by-file explanation: Frontends

### 10.1 Dashboard — `web/dashboard/`

- **Entry:** `index.html:27` → `/src/main.jsx`; title "Kumiho Panel" (`index.html:11`). `main.jsx:8-12`: `StrictMode > BrowserRouter > App`.
- **Routing (`src/App.jsx:22-50`):** if `localStorage.kumiho_token` is absent, the unauthenticated tree: `/upload/:token` → BannerUpload, `/auth/callback` → CallbackPage, `*` → LoginPage (`:27-29`). If present, the main tree under `GuildProvider` (`GuildContext.jsx:6,8`): `/` MainLayout (index=Overview, `commands`, `forms`, `auth` `:39-44`); `/logs/*` → LogSystemLayout (`:47`); fallback `/` (`:50`). Log sub-routes (`layouts/LogSystemLayout.jsx:186-198`): default `ses`, plus `mesaj, mod, sunucu, uyari, ticket, basvuru, davet, rol, oda, settings`.
- **Pages (`src/pages/`, 18 JSX):** main: `OverviewPage`, `CommandManagementPage`, `FormManagementPage`, `PanelAuthPage`, `SettingsPage`; auth/other: `LoginPage`, `CallbackPage`, `BannerUpload`; log (10): `Voice/Message/Mod/Server/Warn/Ticket/App/Invite/Role/OdaLogPage`.
- **Components (`src/components/*.jsx`, 17 first-party):** `MainSidebar`, `LogSidebar`; log visualization: `LogGanttChart` (its own implementation; it reimplements the Bklit visual language in the millisecond domain `LogGanttChart.jsx:83-84`), `TimelineMinimap`, `TimelineZoomArea`, `LogPageLayout`, `TailMark`, `UserLookPanel`; general: `DiscordMention`, `UserAvatar`, `DitherFox`, `EventCheckboxFilter`, `GlobalTagSelector`, `GlobalTimePicker`, `RoomAdminPanel`, `RoomSettingsModal`, `SettingsModal`.
- **Hooks/context/utils:** `hooks/useLogFilter.js:4` (single hook), `lib/utils.ts:4` `cn()`, `utils/time.js:1,13,21` (`parseTimestamp`, `formatTime`, `getPercent`), `utils/discord.js:11` `getDefaultDiscordAvatar`, `utils/channelLabel.js:4,7,19` + its test `channelLabel.test.mjs`.
- **API client (`src/config.js`):** `API_BASE_URL` (`:19-22`, §3.2); axios timeout 10 s (`:14`); `Authorization: Bearer` interceptor (`:25-34`); on 401, a one-time retry with `/auth/refresh`, on failure/403 clear the token + redirect to `/` (`:37-79`).
- **Vendored charts (`src/components/charts/`, ~75 files):** an embedded copy of the `@bklit` sources (`src/bklit.css:1-6`, Tailwind v4 utilities-only + `@source "./components/charts"`). Entry points: `gantt/index.ts:16` `GanttChart`, `tooltip/index.ts:1`, `patterns/index.ts:1-4` (@visx/pattern 4.0.0 port, MIT; `LICENSE-visx-pattern` present). First-party touch is narrow: log pages import only `TooltipHeader` from `charts/tooltip/tooltip-content` (e.g. `pages/MessageLogPage.jsx:5`); the rest of the library is not called directly — **leave this directory as-is instead of editing it file by file "to fix" it**.
- **Build:** `vite.config.js:11-16` `react() + tailwindcss()`, alias `@ → ./src`, `server.allowedHosts: true` (`:17-19`). Deps `package.json:12-41` (React 19, react-router-dom 7, axios, framer-motion, lucide-react, d3-*; dev: vite 5.4, tailwindcss 4, eslint 10).

### 10.2 Landing — `web/landing/`

No router. `index.html:34` → `src/main.jsx:6-9` → `App.jsx:34-55` single-page flow: Navbar → Hero → CommandTicker → Features → CommandsPreview → FAQ → Footer; the active section via `IntersectionObserver` (`App.jsx:15-31`). 9 components: `Navbar, Hero, Features, CommandsPreview, CommandTicker, TypedCommand, FAQ, Footer, ScrollProgress` — note: `TypedCommand` exists in the directory but is **not** in the import list at `App.jsx:2-9` (the component is not used in the tree). Build: only the `react()` plugin (`vite.config.js:5-7`); lint is **oxlint** (`package.json:6-11`), no router/axios/tailwind.

### 10.3 Docs site — `web/docs/`

Docusaurus 3.10.2 (`package.json:16-25`, Node ≥20 `:42-44`). Config: `docusaurus.config.js:6-22` title "Kumiho Bot", url `https://docs-foxy.duckdns.org`, single locale `tr`; preset-classic, docs at the root (`routeBasePath: '/'` `:24-39`), blog off; navbar panel + GitHub links (`:63,68,86`). Sidebar autogenerated (`sidebars.js:19`, `dirName: '.'`) — **the directory structure is the sidebar**, a new page = a `.mdx` file in the right folder. Content under `docs/` is 30 `.md/.mdx` + `intro.md`, 8 categories (`1-baslangic` 3, `2-yonetim` 7, `3-ekonomi` 4, `4-seviye` 2, `5-ozel-sistemler` 5, `6-eglence` 2, `7-nsfw` 1, `8-web-dashboard` 5), each with `_category_.json`. `src/`: `pages/index.js:31` Home, `components/{BotSimulator, DiscordEmbed, HomepageFeatures}`, `css/custom.css`; `blog/{authors,tags}.yml` present but the blog is off.

---

## 11. Tests

20 test files + `conftest.py`/`dbtools.py` under `tests/` (~133 test methods). Common setup: a fake test `JWT_SECRET` (`tests/conftest.py:18-20`, `tests/dbtools.py:22-23`); Oracle tests connect read-only to the live DB with `ensure_schema=False` (`tests/dbtools.py:28-52`).

|| Group | Files (class @line) |
||---|---|
|| API + DB wrapper | `test_api_endpoints.py:17` (4), `test_api_db_wrapper.py:74` (5) |
|| Oracle/SQLite translation + DBRow | `test_backend_oracle.py:18` (7) + `TestTranslateQueryLiteralProtection:180` (10) |
|| CORS / JWT / refresh / token type / rate limit / error leak | `test_cors_origins.py:52` (10), `test_jwt_exp_timezone.py:22` (3), `test_refresh_token_store.py:32` (6), `test_verify_token_type.py:37` (5), `test_rate_limit.py:20` (7), `test_webapi_error_leak.py:80` (7) |
|| Channel soft-delete / deleted channel name | `test_channel_soft_delete.py:33` (5), `test_deleted_channel_name.py:17` (6) |
|| Fail-closed checks | `test_checks_fail_closed.py:33` (13), `test_voice_owner_fail_closed.py:40` (2) |
|| Bot UX / panel / moderation | `test_discord_ux.py:37` (6), `test_modpanel_ux.py:71,146,218` (13), `test_moderation_defer_order.py:47` (1), `test_on_ready_guard.py:54` (1), `test_load_cogs_cwd.py:50` (2) |
|| Rank panel / XP | `test_rank_panel.py:48` (17) |
|| Command docstrings | `test_command_docstrings.py:34,76,93` (3) |

Dependencies: `requirements.txt:1-27` (discord.py, python-dotenv, oracledb, aiohttp, Pillow, psutil, PyJWT, fastapi, uvicorn, requests, pydantic); dev: `requirements-dev.txt:1-4` (pytest, httpx).

---

## 12. Step-by-step guide for common changes

### 12.1 Adding a new bot command

1. Open the command's cog; verify the signature pattern `(self, ctx, ...) -> None` and that there is a `setup()` at the end of the module.
2. Mark the command with `@commands.command(...)` + a **deliberate** `@kumiho_check('public'|'owner')`. Do not leave a new command without an authorization mark (the `nsfw`/`utils` exceptions in §7.4 are not a pattern).
3. Build the reply with `EmbedBuilder` at `core/embed.py:25`; in interactive flows, follow the `defer`-first rule (`.agents/AGENTS.md:21` — the 3-second rule).
4. If DB access is needed, write SQLite-dialect SQL (`?` placeholder, `LIMIT`); heed the traps in §9 in the translator. If you are adding a new table, add a row to `TABLE_PRIMARY_KEYS` (`core/database.py:52`).
5. Write a docstring — `tests/test_command_docstrings.py` audits consistency with the real signature.
6. `load_cogs` loads it automatically; however, a file whose name starts with `_` is skipped.

### 12.2 Adding a new API endpoint

1. Copy a similar existing handler in `web/api/main.py`; choose the authorization level: public / token / guild-read / write / owner (the chain in §8.1).
2. In error responses, do **not** return raw `str(e)` (systemic rule: generic message; see `test_webapi_error_leak.py`).
3. If it will be called from the Dashboard, use the axios instance in `web/dashboard/src/config.js` (§10.1); if a new page is needed, add it to the routing following the pattern in §10.1.

### 12.3 Adding a new table / column

1. Add the table to `TABLE_PRIMARY_KEYS` at `core/database.py:52` (MERGE generation depends on it).
2. Follow the idempotent column-addition pattern (example `_ensure_channel_cache_columns:230`: check at startup whether it exists + ALTER attempt).
3. Keep indexable guild channels and the soft-delete (`deleted_at`) pattern (§9.2).

### 12.4 Changing log channel behavior

1. Discord-side switches: `Commands/administration/settings.py` (`log_settings`) — **authorization-gap warning §14 Risk 1**.
2. Panel DB log switches: `Commands/administration/db_settings.py` (`db_log_settings`) — the same warning.
3. Listener side: `get_log_channel`/`get_log_settings` in the relevant `Events/*.py` file.

### 12.5 Adding a new `.env` key

1. Do the `os.getenv` read in the code; add it to the table in §3.1 (if applicable).
2. Update `.example-env` and `web/dashboard/.env.example` — both are already incomplete (§3.3); when adding a new key, also complete the example files.
3. If it is a required key, follow the hard-fail (`RuntimeError`) pattern (`JWT_SECRET` example at `web/api/main.py:226-229`); otherwise give it a safe default.

### 12.6 Post-deploy verification

1. Is the relevant workflow's Actions run green? Trigger branch/path matching is in §5.4.
2. Server-side process status via PM2 (§4) — SSH permission is subject to the user's rule (`.agents/AGENTS.md:4`); without permission, verification is requested from the user.
3. If the Dashboard changed, a login + relevant-page smoke test in the panel.

---

## 13. Troubleshooting

|| Symptom | Likely root cause (code reference) | First action |
||---|---|---|
|| `DPY-1002: connection pool is not open` | The pool was closed but `pool` was not cleared (`STATE.md:19-31`) | Keep the `pool=None` in `close()` + idempotent `init()` pattern; check with `is_pool_open()` (`core/database.py:226`) |
|| `RuntimeError: JWT_SECRET is not set` during test collection | No `.env`; an environment gap, not a code bug (`STATE.md:33-37`) | The fixture's fake default (`tests/conftest.py:18-20`) already exists; for a real run, set up `.env` according to the table in §3.1 |
|| Oracle tests skip, API tests pass | The DB is down but the API still returns 200 for `global_stats` (`STATE.md:13,41-45`) | Wallet/DSN check (§2.1); this is the expected behavior without a DB |
|| `test_06` timing threshold flaky | TLS/network handshake is being measured (`STATE.md:47-49`) | Follow the warm-up query + 2.0 s threshold pattern; do not count a threshold error as a code bug |
|| 403 in the panel | Guild access denial (`web/api/main.py:300`) or a `CORS_ORIGINS` mismatch (`:91-107`) | Check `allowed_guilds` in the token payload + the `CORS_ORIGINS` env |
|| 401 loop in the panel | Refresh failed (`config.js:37-79`) or a token with `type != access` (`:296-298`) | Check the refresh token lifetime (7 days) and the restart loss of the token vault (§8.1); the user must log in again |
|| 429 errors | The 10 requests/2 s IP limit (`:127-128`); behind a proxy the counter sticks to the IP | Check whether `TRUST_PROXY_HEADERS=1` is needed (`:146-167`) |
|| The bot silently does not run | No `TOKEN`/`DISCORD_TOKEN`, or the wrong CWD (relative `Data/*.json` paths) | Run it from the repo root; the log path is `Data/discord.log` (`core/logger.py:20`) |
|| Old buttons dead after a restart | The View is not registered in `setup_hook` (§1.3, §7.3 setup.py) | Known behavior; resend the persistent message or open a task to add it to the registration list |
|| A deleted channel is nameless in the log | The soft-delete pattern was broken (§9.2) | Keep the `deleted_at` + `details` snapshot pattern; do not do a hard DELETE |
|| `EACCES` / `dist` crash on the server | A manual build on the server (`.agents/AGENTS.md:5`) | Do not run the build on the server; only CI build + SCP (§5.2) |
|| PM2 bot/API cannot start at the same time | Wrong `BOT_PYTHON` or a different cwd (`ecosystem.config.js:1,5-24`) | Compare the venv path and `cwd` values with the table in §4 |

---

## 14. Known risks

In priority order; every item was verified by reading the code in this checkout.

1. **Critical — Authorization gaps (log settings):** there is no `@kumiho_check`/`cog_check` at all in `Commands/administration/settings.py` and `db_settings.py` (verified by grep) → any member can, with `f.log set/toggle`, change the log channel, turn logging off, and read the log history with `dblog`. Same class: rage writes in `Commands/fun.py` (`:339-430`, cooldown only), and turning a command off from the panel does not affect the cogs in `Commands/utils.py` and `Commands/nsfw.py`. Fix direction: add an owner check (a separate task; this document does not change code).
2. **High — Transcript XSS:** `generate_html_transcript` in `Commands/tickets.py:21-82` embeds the username/channel name/message content into HTML without `html.escape`. A script can run in the browser that opens the transcript. Also, `force_delete` at `Commands/private_voice.py:21-25` performs no authorization check at all.
3. **High — Suspected wrong decorator:** prefix `kumiho_check` is used in slash commands in `Commands/administration/permissions.py` (`:26` etc.); its functioning on the app side must be additionally verified.
4. **Medium — Fail-open / fail-closed inconsistency:** the bot-ban check at `main.py:782-783` lets the message through on a DB error (fail-open); `core/checks.py:80-84` rejects the command on a DB error (fail-closed). If both are intentional, they must be documented; at present it looks like a contradiction.
5. **Medium — Data durability:** `Data/*.json` (automod, giveaway, fun) is not atomic and is written via a relative path → concurrent-write race + CWD dependence. The Oracle pool max 20 (`core/database.py:210`) can be a bottleneck under multi-server load.
6. **Medium — Dead buttons after a restart:** most `setup.py` Views are not registered in `setup_hook` at `main.py:446`; only ticket/private-voice/forms are registered (§1.3). Old setup/panel messages may not work after a restart.
7. **Medium — DB translator fragility:** the regex translator at `core/database.py:259-355`; q-escape is not supported, in a table outside the PK map the fallback is the first column (`:294`), the `fetch_admin_events` limit is an f-string (`:633,642`). When writing new SQL, follow the steps in §12.1 and §12.3.
8. **Low-Medium — Slow startup:** `bg_sync_cache` at `main.py:552` does sequential await per member + registry DELETE/INSERT at `on_ready:611-619` — in a large guild the first READY takes long; it should be monitored from the logs.
9. **Low — External dependencies:** fun APIs (`fun.py:149-706`), the rank_bg upload host (`leveling.py:956`), the Twitch placeholder presence (`main.py:575`) — on an outage the commands degrade, the bot does not crash.
10. **Low — Log privacy:** logging message content and role changes (`Events/messages.py`, `Events/members.py`, owner DM `main.py:582`) — the authorization scope of log channels must enter the operations checklist.
11. **Medium — Tests connecting to the live DB:** Oracle tests connect read-only to the prod DB (`tests/dbtools.py:28-52`); while the DB is down every request retries reconnecting (timeout cost) and the deprecated `@app.on_event` pattern is noted (`STATE.md:59-63`).

---

## Appendix A — Full file coverage inventory

For this document's "all files are covered" claim, the repo inventory is listed by group (not line by line; files sharing the same pattern are on a single line).

|| Group | Files | Where in this document |
||---|---|---|
|| Root entry + config | `main.py`, `requirements.txt`, `requirements-dev.txt`, `ecosystem.config.js`, `.example-env`, `.gitignore`, `README.md`, `STATE.md`, `.agents/AGENTS.md`, `.openclaude/settings.local.json` | §2, §3, §4, §7.1 |
|| Bot core | `core/{__init__,checks,database,embed,logger,utils}.py` | §7.2, §9 |
|| Bot commands | `Commands/*.py` (automod, economy, forms, forums, fun, giveaways, leveling, nsfw, owner, private_voice, role_sync, suggestions, tickets, utils) + `Commands/administration/{__init__,db_settings,moderation,permissions,settings,setup}.py` | §7.3-7.4 |
|| Bot events | `Events/{applications,invites,members,messages,moderation_events,offline_forms,server,voice}.py` | §7.5 |
|| Web API | `web/api/main.py`, `web/api/commands_list.json` | §8 |
|| Dashboard | `web/dashboard/{package.json,vite.config.js,eslint.config.js,index.html,DESIGN.md,README.md,.env.example,.gitignore,skills-lock.json}`, `src/{main.jsx,App.jsx,config.js,GuildContext.jsx,index.css,bklit.css}`, `public/*`, `src/assets/*`, `src/pages/*` (18), `src/components/*` (17 first-party), `src/hooks/*`, `src/layouts/*`, `src/lib/utils.ts`, `src/utils/*` (+test), `src/components/charts/**` (vendored, ~75 files) | §10.1 |
|| Landing | `web/landing/{package.json,vite.config.js,index.html,DESIGN.md,README.md,.oxlintrc.json}`, `src/{main.jsx,App.jsx,index.css,App.css}`, `src/components/*` (9), `src/assets/*`, `public/*` | §10.2 |
|| Docs site | `web/docs/{package.json,docusaurus.config.js,sidebars.js,README.md,VISION.md}`, `docs/**/*.mdx` (30 + intro, 8 categories), `src/{pages,components,css}`, `blog/*.yml`, `static/*` | §10.3 |
|| Deploy | `.github/workflows/{deploy-dashboard,deploy-docs,deploy-landing}.yml` | §5 |
|| Tests | `tests/{conftest,dbtools}.py` + 20 `test_*.py` | §11 |
|| Data/assets | `Data/fonts/*.ttf` (binary), `Data/transcripts/*.txt` (example output), `Data/*.json` generated at runtime (not in the repo) | §2.1, §7.4 |
|| Historical reports | `docs/*_report.md`, `docs/DEVELOPER_GUIDE.md`, `docs/Project_Report.md`, `docs/Setup_Optimization_Report.md`, `docs/night-shift/**` (reports + PDF) | Reference material; this document is independent of them, the code is authoritative |

The `package-lock.json` files (dashboard/landing/docs) are generated lockfiles; they carry no content claim.

---

*Last verification: 2026-12-11 12:10 — no code was changed while this document was being written, no push/deploy/SSH was performed.*
