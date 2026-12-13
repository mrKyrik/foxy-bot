# BOT DEPLOY Walkthrough — 2026-12-11

Card: `t_dc7b6d93` (BOT DEPLOY: update bot code on the server + pm2 restart + command verification)
Local branch/commit: `night/bot-deploy` @ `8a3d73c` (no push) + this document as a separate commit.
Server: `ubuntu@144.24.243.224:/home/ubuntu/prc/foxy`

## Problem (user live test)

- `f.rankpanel` → "Komut bulunamadı"
- `f.history` → "Komut bulunamadı"

Root cause: server `HEAD=e669bc6` is 169 commits behind `origin/main` (`29a9585`).
Bot code is not deployed via GH Actions (dashboard only); a manual pull + restart is required.

## Impact analysis (forward pull)

- Tracked local changes on the server: `permissions.py`, `forms.py`, `private_voice.py`,
  `core/database.py`, `update_oracle.py`, `web/api/main.py`, `package-lock.json` + log/db runtime files.
  All of them also changed upstream.
- For that reason a backup was taken before the pull (below), code files were put into `git stash`
  (stash message: `bot-deploy-2026-12-11 prepull backup`), runtime files were cleaned with checkout,
  and the live `kumiho.db` was restored from backup. The old local code changes were **not applied** —
  upstream versions were taken as the basis (the local differences remain in the backup and can be carried over one by one if needed).

## Server backup

`~/deploy-backups/bot-deploy-2026-12-11/`

- `local-code-changes.patch` (7946 lines) — pre-pull tracked code diff
- `files/<yol>` — pre-pull copies of 7 files
- `kumiho.db.prepull` — live DB copy
- `git-status-prepull.txt`

## What was done

1. Via SSH on the server, `git fetch` → HEAD `e669bc6`, origin/main `29a9585`, 169 commits behind.
2. Backup taken (above).
3. `pm2 stop Kumiho-Bot Kumiho-API` → runtime files cleaned → code stashed →
   `git pull origin main` → **HEAD = origin/main = `29a95855f73e4...`** (equal).
4. Live `kumiho.db` restored from backup.
5. Local code changes (this card):
   - `Commands/administration/moderation.py` — `modlog` alias for the `modlogs` command
     (`aliases=["history", "modlog"]`, alias line in the docstring, `f.help` lists aliases automatically).
   - With no arguments, `f.warns` now opens a member-select panel instead of the raw "Eksik arguman" error
     (`MemberSelectView("warns", ...)`, kick/ban pattern; shared `_warns_embed` helper).
   - New test: `tests/test_warns_panel_modlog_alias.py` (6 tests).
6. The two changed files were applied to the server working tree via `scp` (HEAD stayed the same;
   only the `moderation.py` diff is in the working tree). Since no push was made they could not
   arrive via pull; they were brought live this way.
7. `pm2 restart` (Bot + API; the ecosystem restart also restarted the Dashboard — see NOTE).

## Problems encountered and fixes (during live verification)

### 1) Oracle wallet had been deleted → bot crash-loop

On the first restart the bot entered an ANTICRASH loop with `DPY-4026: core/wallet/tnsnames.ora missing`.
Why: `4d3a46e` ("removed Oracle wallet files from Git tracking") removed the wallet files from the repo;
the pull deleted the tracked files from the working tree. Fix:

```bash
git archive e669bc6 core/wallet | tar -x   # index'e dokunmadan, dosyalar geri geldi
```

`core/wallet/` is now in `.gitignore` → later pulls will not delete it. **A fresh clone has no wallet**;
in a new environment setup the wallet files must be placed separately (this document is the evidence).

### 2) Dashboard vite crash-loop (`@tailwindcss/vite` missing)

When the ecosystem restart also restarted the Dashboard, the new `vite.config.js` did not match the old `node_modules`.
Fix: `pm2 stop Kumiho-Dashboard` → `npm install` under `web/dashboard` →
restart. Result: HTTP 200, restart counter stable.

## Verification (evidence)

| Check | Result |
|---|---|
| Server HEAD == origin/main | `29a95855f73e4d2328651bbb17cdbd78bcbbbeb5` (both) |
| Local tests | `tests.test_warns_panel_modlog_alias` + modpanel/defer/docstring/rank-panel subset: 40 OK; full suite: **132 tests OK (1 skipped)** |
| Server tests | `tests.test_warns_panel_modlog_alias`: 6/6 OK (venv python) |
| pm2 | Kumiho-Bot online (stable at ↺20), Kumiho-API online, Kumiho-Dashboard online (stable at ↺66, HTTP 200), API `/docs` 200 |
| Bot startup log | "Oracle Autonomous DB bağlantı havuzu başarıyla oluşturuldu!" → "Bot hazır: foxy" → "Sunucu sayısı: 2" → "Web API komut registry güncellendi." |
| Live registry (Oracle `bot_commands_registry`, the bot's `walk_commands()` output) | 236 commands; `rankpanel` ✓, `modlogs` ✓, `warns` ✓ (`history`/`modlog` alias — a single record under the canonical name; alias resolution verified by the server tests) |

The bot log has a single ERROR at startup: `[Commands.private_voice] Boş oda temizliği sırasında hata:
invalid literal for int(): 'channel123'` — a pre-existing data problem caused by an old row in the live DB, from before this card;
it does not affect bot startup. Out of scope, noted.

## User test (no command was typed into Discord)

The bot is live and ready. The following commands are expected to be tested by the user:

- `f.rankpanel` — the panel should open
- `f.history` — the mod log should open (alias)
- `f.modlog` — new alias, should open
- `f.warns` (no arguments) — the member-select panel should open; after selecting a member the warning list should appear
- `f.help modlog` — alias visibility

## Warning for the next pull

The card's patch is in the server working tree (`M Commands/administration/moderation.py`).
After this branch is pushed/merged to `main`, on the server before pulling:

```bash
git checkout -- Commands/administration/moderation.py   # content already exists in main
git pull origin main
```

Also, the `core/wallet/*` files are on the server (gitignored); they must not be deleted.
