# SLASH FIX-1 Report (K-01..K-04)

Source: `docs/slash-migration/test-raporu.md` (t_0563a0cd, codebase f036a0e).
This round: current branch HEAD of the codebase (after `b97a827`); findings re-verified one by one.
No push/deploy/SSH was done.

## Changed files

| File | Change |
|---|---|
| `main.py` | K-01: `AUTO_SYNC_SLASH_COMMANDS` env key + global `bot.tree.sync()` in `on_ready` (errors logged via `log.exception`). K-04: log + a generic ephemeral Turkish message added to the "other errors" branch of the tree error handler; the broken `exc_info=error` usage fixed to `(type(error), error, error.__traceback__)`. |
| `Commands/owner.py` | K-02: `@commands.is_owner()` added to the `f.sync` command. |
| `Commands/administration/permissions.py` | K-03: in 8 app commands `@kumiho_check("owner")` → `@kumiho_app_check("owner")`; unused `kumiho_check` import removed. |
| `tests/test_slash_permissions.py` | New: 6 tests (5 static + 1 runtime check-list verification). |
| `docs/slash-migration/duzeltme-raporu.md` | This report. |

## K-01 — No automatic tree sync → FIXED

- `AUTO_SYNC_SLASH_COMMANDS` added to the env-variables section of `main.py`
  (on by default; can be turned off with `0`/`false`/`no`/`off`/empty).
- On the first `on_ready` (not repeated on reconnects thanks to the `_ready_done` guard):
  ```python
  if AUTO_SYNC_SLASH_COMMANDS:
      try:
          synced_commands = await bot.tree.sync()
          log.info("Global slash sync tamamlandı: %d komut.", len(synced_commands))
      except Exception:
          log.exception("Global slash sync başarısız oldu (K-01)")
  ```
- `f.sync` (guild-scoped, immediate) was kept as-is as the manual path.

## K-02 — f.sync unauthorized → FIXED

- `@commands.is_owner()` added on top of `sync_tree` at `Commands/owner.py:195`.
- Note: the Owner cog's `cog_check` (OWNER_ID env + `bot.is_owner`) already covered the whole cog;
  the explicit decorator was added for defense in depth + static verifiability.
  Since the bot is constructed with `owner_ids`, env owners continue to pass `is_owner()`.

## K-03 — Slash permission no-op → FIXED

- The 8 commands in `permissions.py` (`yetki ekle/kaldir/listele`, `komut-kapat`,
  `komut-ac`, `panel-yetki ekle/sil/listele`) now use `@kumiho_app_check("owner")`
  (same pattern as `forms.py`). This writes the `app_commands.check` predicate under
  `__discord_app_commands_checks__`, so the DB `command_permissions` (is_enabled / allowed_roles) check
  in `evaluate_kumiho_permissions` actually runs for slash.
- Runtime verification: in the cog instance, all 8/8 app commands have a non-empty `Command.checks` list (1 check each).

## K-04 — on_app_command_error dead code → FIXED (was partly wired before)

- At this branch's HEAD the handler was already wired via `@bot.tree.error` (there was no `@bot.event` form);
  the missing branch was completed:
  - `CommandDisabled` / `CommandNotAllowed`: `❌ {hata}` ephemeral message.
  - `app_commands.CheckFailure`: "Bu komutu kullanmak için yetkiniz yok." ephemeral message.
  - Other errors: `log.error` (with the fixed `exc_info` tuple) + a generic ephemeral Turkish message to the user;
    if the message cannot be sent, `log.exception`.
  - The `interaction.response.is_done()` check was kept in all branches.

## Test results

```
$ python -m py_compile main.py Commands/owner.py Commands/administration/permissions.py tests/test_slash_permissions.py
PY_COMPILE_OK

$ python -m pytest tests/test_slash_permissions.py
6 passed

$ python -m pytest tests/ -q
165 passed, 7 skipped, 0 failed
```

The previous baseline (159 passed / 7 skipped) was preserved; +6 new tests added.

## Closure status

| Finding | Status |
|---|---|
| K-01 Automatic tree sync | ✅ Fixed |
| K-02 f.sync unauthorized | ✅ Fixed |
| K-03 Slash permission no-op | ✅ Fixed |
| K-04 on_app_command_error dead code | ✅ Fixed (handler was wired; generic-error branch + exc_info completed) |

No push/deploy/SSH was done; the changes are ready for review on this worktree branch.
