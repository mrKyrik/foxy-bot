# Oracle Wallet Rotate + Remote History Cleanup — Execution Order (P0-1)

> Date: 2026-12-12 · Card: t_26a9a717 (URGENT P0-1)
> **This document is for the user. Order matters: FIRST rotate, THEN remote history rewrite.**
> Push/deploy/force-push were NOT done within this card and will not be done; the
> remote steps below are applied with the user's explicit approval, in the
> order in this document.

## 0. Status summary — why rotation is mandatory

- `Wallet_kumihodb.zip` (Oracle wallet archive) and the contents of `core/wallet/*`
  entered git history on 2026-07-22 with commit `4ea3147`; even if later
  untracked/removed, they **are still present in the history on GitHub**.
- On 2026-12-12 all history in the LOCAL clone was permanently cleaned with
  `git filter-repo` (186 branches, wallet log empty, fsck clean, tests green — evidence in WALKTHROUGH).
- **GitHub (remote) history still contains the wallet.** Removing that history
  alone without rotating is not enough: anyone who may have accessed the history
  can connect to the DB with the old wallet password. For that reason the old
  wallet + DB password are considered "compromised", and **remote history cleanup
  is not considered safe until both are changed**.
- Remotes were removed from the local clone (`origin`, `foxy-bot` →
  `https://github.com/mrKyrik/foxy-bot.git`). Step 5 in this document is applied
  after re-adding the remote and **without fetching** (fetching would bring the old history back).

## 1. Preparation (user)

1. Verify you can log in to the Oracle Cloud (OCI) console with the DB admin account.
2. Back up the current copy of `core/wallet/` on the server **off-server** securely
   (e.g. an encrypted archive). This backup is the way back if something goes
   wrong during rotation; never put it in the repo.
3. Note the connection variables (code truth): `core/database.py`
   `KUMIHO_WALLET_DIR` (or `core/wallet/` if absent), `DB_USER`, `DB_PASSWORD`,
   `DB_DSN`; `web/api/main.py` also uses `core/wallet/`. When downloading a new wallet
   the service name (DSN) in `tnsnames.ora` may change — compare the `tnsnames.ora` in the new
   zip with `DB_DSN` in the `.env` on the server.

## 2. Wallet renewal (user — OCI console)

1. On the Autonomous Database details page, download the new wallet with **Download wallet**
   (choose a strong, unique wallet password; this password is separate from the DB user
   password).
2. If an option to disable the old wallet is offered, use it; at minimum renew it so
   the old wallet password no longer works.
3. Unzip the downloaded zip: `cwallet.sso`, `ewallet.p12`, `keystore.jks`,
   `truststore.jks`, `tnsnames.ora`, `sqlnet.ora`, `ojdbc.properties` must be present.
   Do NOT put the zip itself in the repo/server working tree; extract its contents
   under `core/wallet/` (step 4).

## 3. DB user password rotation (user — OCI console)

1. Change the password of the DB user used by the application
   (whichever `DB_USER` is; including the admin user — the old one is considered compromised).
2. Enter the new password in the `.env` on the server: `DB_PASSWORD`. (This card did not
   touch `.env`; the user performing the rotation is also within that prohibition.)
3. If the service name changed, update `DB_DSN` to the service name in the new `tnsnames.ora`.

## 4. Updating the wallet on the server + pm2 restart (user / approved session)

Exact order:

1. On the server in the project: move old `core/wallet/` → a safe backup folder
   (before deleting, the backup from step 1.2 must be off-server).
2. Extract the new wallet contents under `core/wallet/`; permissions:
   directory `700`, files `600`, owner = the user running the application.
3. `.env`: `DB_PASSWORD` (and `DB_DSN` if needed) up to date; if `KUMIHO_WALLET_DIR`
   is defined, verify it points to the new path.
4. pm2 restart (order: API first, then bot, or stop-start):
   `pm2 restart Kumiho-API Kumiho-Bot` (`Kumiho-Dashboard` does not use the wallet,
   not needed).
5. Verification (do not move to the next step until all pass):
   - `pm2 logs Kumiho-Bot` / `pm2 logs Kumiho-API`: NO Oracle connection errors
     (ORA-, wallet, TNS errors); a ready message like "Oracle havuz OK" is present.
   - Panel/API live response (e.g. `https://kyrik.duckdns.org/` 200) and one of the bot
     commands works.
   - If wrong: put back the backup from step 1.2 + old `.env` values +
     `pm2 restart Kumiho-API Kumiho-Bot` to roll back, and note the error.

## 5. Remote history rewrite — SEPARATE STEP, after rotation approval

> **PRECONDITION: Steps 2+3+4 completed and verified.** This step includes force-push;
> autonomous cards do NOT do this. User approval or the user
> running it personally is required.

1. In the local clone: `git remote add origin https://github.com/mrKyrik/foxy-bot.git`
   — **do NOT run fetch** (the old wallet-bearing history returns to the local objects).
2. The new history is already ready locally (the 2026-12-12 rewrite). Overwrite remote branches
   with the new history: force push for each branch
   (e.g. `git push --force origin main` and other branches to keep;
   one by one instead of `--mirror`, to prevent accidental deletion).
   Old branches that exist on the remote but were deleted locally are deleted separately.
3. On GitHub: Settings → check that no old branch/PR references remain;
   verify old commits are not reachable via URL
   (`git log --all -- '*Wallet*'` must also be empty on the remote — check from a new clone).
   GitHub may keep unreachable objects for a while; if needed, open a purge request with GitHub
   Support.
4. **Sync all clones:** the clone on the server and clones on other machines
   contain the old history. Clean path on each clone: take a new clone or
   `git fetch origin` + `git reset --hard origin/main` + delete old local
   branches + `git reflog expire --expire=now --all && git gc --prune=now`.
   Otherwise a push from an old clone will bring the wallet back.

## 6. Destroying local backups (after rotate + remote rewrite)

- `<scratch>/wallet-purge/kumiho-pre-purge.git` (rollback mirror) **contains
  the old wallet**. It is deleted AFTER step 5 is verified; do not delete it before then
  (way back). Scratch may be subject to 24-hour idle pruning — if rotation
  is delayed, check that the backup is still there.
- Likewise `<scratch>/wallet-purge/kumiho-rewritten.git` is no longer needed;
  keeping it is harmless, but keep it in the inventory.
- commit-map: `<scratch>/wallet-purge/commit-map.txt` (old→new commit
  mapping, so FINAL-4's unmerged branches can be carried to the new history).
  `ref-map.txt` is in the same folder.

## 7. Closing checks

- [ ] New wallet on the server, old wallet backup encrypted off-server.
- [ ] DB password and wallet password changed, `.env` up to date.
- [ ] pm2 Bot+API error-free, panel/bot live verified.
- [ ] Remote force-push complete, `*Wallet*` log empty on the remote.
- [ ] Server + other clones synced to the new history.
- [ ] Pre-purge backup mirror deleted.
- [ ] Repo visibility (private/public) and access list reviewed;
      separate assessment for accounts that may have accessed the wallet in the past.
