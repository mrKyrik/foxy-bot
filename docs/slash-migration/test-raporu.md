# Slash Command Test Report (Independent Test Agent)

- **Date:** 2026-12-11 15:41 (TSS, UTC+03)
- **Branch / commit:** `night/slash-test` @ `f036a0e`
- **Worktree:** `.worktrees/t_0563a0cd`
- **Card:** t_0563a0cd — SLASH TEST (independent agent that writes no code)
- **Rule:** In this round **no production code was changed**; only this report was written. No push / deploy / SSH was used.

## 1. Scope and method

The scope is all Discord slash (application) commands in the codebase pointed to by the `night/slash-*` branches. The review was done in three layers:

1. **Running tree (runtime introspection):** the bot was loaded without connecting to Discord (`commands.Bot` + `load_extension`), and the `bot.tree` nodes and parameters were dumped. 26 extensions loaded; only `Commands.leveling` could not load in the offline run (reason: the connection pool is `None` because `bot.db.init()` was not called in the harness; in production `main()` calls `bot.db.init()` first — `main.py:823`, not a real defect, a harness limit). The `leveling` module has no slash commands anyway.
2. **Static AST audit:** every app command's decorators, first statement, `defer`/`Embed` usage and parameter descriptions were audited.
3. **Regression:** `python -m pytest -q` (full suite) and the slash/UX-focused subset.

> **Limit:** Since no live connection to the Discord API was made (no token; the card forbids push/deploy/SSH), the `tree.sync` result and visibility on the Discord side **could not be verified live**. The sync findings in this report are code-path analysis; live verification requires a separate deploy/acceptance step.

## 2. Summary

| Measurement | Result |
|---|---|
| Slash registration (tree node) | **13** (7 top-level + 6 subcommands) |
| Of these, real commands / groups | **11 commands + 2 groups** (`yetki`, `panel-yetki`) |
| Hybrid (prefix + slash) commands | **0** |
| Top-level prefix-only commands | **122** (214 command paths in total) |
| Name collision | **None** (0 duplicates, 0 slash↔prefix collisions) |
| Invalid name / description | **None** (names `^[-_\w]{1,32}$`, longest description 64 characters) |
| Automatic `tree.sync` | **None** (manual `f.sync` only) |
| defer (first line) | in **0 / 11** commands |
| Embed | in **7 / 11** commands |
| Parameter description | in **0 / 22** parameters (all `…`) |
| pytest | **159 passed, 7 skipped, 0 failed** (14.4 s) |

**Overall verdict:** The registrations themselves and the name/description texts are healthy; the breakage is not at the registration layer but in **runtime behavior**: the permission decorator is ineffective on slash, the error handler is dead code, there is no automatic sync, and no command defers.

## 3. Per-command checklist

Legend: ✓ OK · ✗ missing/wrong · — not applicable

| # | Registration path | Slash registration | Description (TR, clear) | Embed | defer first line | Permission | Param description |
|---|---|---|---|---|---|---|---|
| 1 | `/form_olustur` | ✓ | ✓ "Yeni bir özel form oluşturur" | ✗ plain text | ✗ (`sorular = [...]`) | ~ runtime owner ✓ / Discord `default_permissions` ✗ | ✗ |
| 2 | `/form_sil` | ✓ | ✓ "Bir formu veritabanından siler" | ✗ plain text | ✗ (DB `fetchone`) | ~ runtime owner ✓ / `default_permissions` ✗ | ✗ |
| 3 | `/form_mesaji_gonder` | ✓ | ✓ "Kullanıcıların formu doldurması için butonu veya menüyü gönderir" | ✓ | ✗ (DB `fetchone`) | ~ runtime owner ✓ / `default_permissions` ✗ | ✗ |
| 4 | `/yetki` (group) | ✓ | ✓ "Komut yetkilerini yönetin" | — | — | admin in subcommands | — |
| 5 | `/yetki ekle` | ✓ | ✓ "Bir komutu kullanabilmesi için belirli bir role yetki verir" | ✗ plain text | ✗ (DB `fetchone`) | administrator ✓ / owner+DB check ✗ (no-op) | ✗ |
| 6 | `/yetki kaldir` | ✓ | ✓ "Bir komutun yetkisini belirli bir rolden alır" | ✗ plain text | ✗ (DB `fetchone`) | administrator ✓ / owner+DB check ✗ | ✗ |
| 7 | `/yetki listele` | ✓ | ✓ "Sunucudaki özelleştirilmiş komut yetkilerini listeler" | ✓ | ✗ (DB `fetchall`) | administrator ✓ / owner+DB check ✗ | — |
| 8 | `/komut-kapat` | ✓ | ✓ "Belirtilen komutu sunucu genelinde kapatır." | ✓ | ✗ (DB `execute`) | administrator ✓ / owner+DB check ✗ | ✗ |
| 9 | `/komut-ac` | ✓ | ✓ "Kapatılmış bir komutu sunucu genelinde tekrar aktif eder." | ✓ | ✗ (DB `execute`) | administrator ✓ / owner+DB check ✗ | ✗ |
| 10 | `/panel-yetki` (group) | ✓ | ✓ "Web paneli erişim yetkilerini yönetin" | — | — | admin in subcommands | — |
| 11 | `/panel-yetki ekle` | ✓ | ✓ "Belirli bir role veya üyeye web panel yetkisi tanımlar." | ✓ | ✗ | administrator ✓ / owner+DB check ✗ | ✗ |
| 12 | `/panel-yetki sil` | ✓ | ✓ "Belirli bir rolün veya üyenin web panel yetkisini kaldırır." | ✓ | ✗ | administrator ✓ / owner+DB check ✗ | ✗ |
| 13 | `/panel-yetki listele` | ✓ | ✓ "Web panel yetkisi olan kişi ve rolleri listeler." | ✓ | ✗ | administrator ✓ / owner+DB check ✗ | — |

The "~" in the Permission column means the command is visible to everyone in the Discord UI but is rejected at runtime by `kumiho_app_check("owner")` (see K-04: the rejection message does not reach the user).

## 4. Broken list (no fixes made — must return to the code agents as cards)

### K-01 — HIGH: No automatic slash synchronization
- **Evidence:** No `tree.sync` call in `main.py:535-625` (`on_ready`). The only call in the repo is `Commands/owner.py:200` (`f.sync`, `copy_global_to` + `sync(guild=...)` to that server only).
- **Impact:** The bot does not sync commands to Discord on every startup. A new/changed/added slash command stays invisible on Discord until the owner manually runs `f.sync`; different (old) command sets remain on different servers.
- **Recommendation:** An `await bot.tree.sync()` (global) call in `setup_hook` or the first `on_ready`; if guild-scoped sync is preferred, a loop over all servers and a configuration key.

### K-02 — HIGH: `f.sync` open to unauthorized use
- **Evidence:** `Commands/owner.py:194` — `@commands.command(name="sync")`, with no `@commands.is_owner()` / `kumiho_check` on it.
- **Impact:** Any member on the server can run `f.sync` and trigger Discord command synchronization (uncontrolled effect on rate-limit / command visibility).
- **Recommendation:** Add `@commands.is_owner()` or `@kumiho_check("owner")`; if possible, sync only via the owner DM/console path.

### K-03 — HIGH: Permission decorator ineffective on slash commands (no-op)
- **Evidence:** `Commands/administration/permissions.py:25,60,86,114,135,158,182,196` — `@kumiho_check("owner")` used on app commands. `kumiho_check` produces `commands.check` (`core/checks.py:100-109`); `discord.app_commands.Command`, however, only reads `__discord_app_commands_checks__` (`discord/app_commands/commands.py`, `Command.__init__` → `self.checks = getattr(callback, '__discord_app_commands_checks__', [])`). The `__commands_checks__` written by `commands.check` is never read on the slash side.
- **Impact:** For `/yetki *`, `/komut-kapat`, `/komut-ac`, `/panel-yetki *`, the intended owner check and the DB authorization based on the `command_permissions` table **do not work via slash**. Only Discord's `default_permissions(administrator=True)` gate remains; a command closed with `command_permissions.is_enabled=0` does not close on slash.
- **Recommendation:** In these 8 commands, `@kumiho_check(...)` → `@kumiho_app_check(...)` must be changed (the correct pattern in forms.py: `Commands/forms.py:659,754,772`).

### K-04 — HIGH: `on_app_command_error` is dead code; slash errors do not return to the user
- **Evidence:** `main.py:751-763` — `@bot.event async def on_app_command_error(...)`. In discord.py 2.7.1 there is no such event/hook on `Bot` (`hasattr(commands.Bot, "on_app_command_error") == False`); slash errors go through `CommandTree.on_error` and the default implementation only logs (`discord/app_commands/tree.py:1133` and the `CommandTree.on_error` docstring).
- **Impact:** When `kumiho_app_check` raises a `CommandNotAllowed`/`CommandDisabled` (`CheckFailure`), the "you have no permission" message does not reach the user; Discord shows "Uygulama yanıt vermedi". Combined with K-06, this turns unauthorized use of the form commands into a silent failure.
- **Recommendation:** Use `@bot.tree.error` (or `bot.tree.on_error = handler`); an `ephemeral` response for `CheckFailure` in the handler.

### K-05 — MEDIUM: No `defer` in any slash command
- **Evidence:** The first statement of 11/11 commands is not `defer`; all of them first do DB/`fetchone`/`execute` and then call `interaction.response.send_message`. Example: `Commands/forms.py:665-737` (`/form_olustur`: 3 separate DB writes + 11 parameters), `permissions.py:26-57`, `115-131`.
- **Impact:** When Oracle calls exceed 3 seconds the interaction token expires; the user sees "Uygulama yanıt vermedi", and even if the write completed, the feedback is lost.
- **Recommendation:** First line `await interaction.response.defer(ephemeral=True)` in all slash callbacks that touch the DB; results via `interaction.followup.send(...)`. (Modal-opening paths are an exception.)

### K-06 — MEDIUM: No Discord-side permission visibility on the `/form_*` commands
- **Evidence:** `Commands/forms.py:658,753,771` — no `@app_commands.default_permissions(...)` or `guild_only`; only the runtime `@kumiho_app_check("owner")`.
- **Impact:** The commands are visible to all members; when a user runs one, they hit the silent failure from K-04. Also, the absence of `default_permissions` makes it harder for server admins to set channel/role-based visibility.
- **Recommendation:** Add `@app_commands.default_permissions(administrator=True)` (or a role fitting the product decision) to the form-management commands.

### K-07 — MEDIUM: Parameter descriptions empty (`…`)
- **Evidence:** All 22 parameters across 9 commands lack `@app_commands.describe`; `…` appears instead of a description on Discord. Most critical: `/form_olustur` 11 parameters (`form_id, baslik, form_turu, soru_1..5, hedef_kanal, hedef_roller, yayin_kanali`), `/yetki ekle|kaldir` (`komut_adi, rol`), `/panel-yetki ekle` (`hedef, seviye`).
- **Impact:** Especially on the many-parameter form command, the user cannot tell what to write where; rules like `hedef_roller` being a "comma-separated role ID" only surface in error messages.
- **Recommendation:** `@app_commands.describe(...)` for every parameter; the existing `choices` for `form_turu` must be kept, and a format example added to the `hedef_roller` description.

### K-08 — LOW: Inconsistent embed usage
- **Evidence:** Embed present: `/form_mesaji_gonder`, `/yetki listele`, `/komut-kapat`, `/komut-ac`, `/panel-yetki ekle|sil|listele`. Plain text: `/form_olustur`, `/form_sil`, `/yetki ekle`, `/yetki kaldir` (`forms.py:738`, `forms.py:769`, `permissions.py:56`, `permissions.py:82`).
- **Impact:** A different visual language within the same command family; weak success/error feedback.
- **Recommendation:** A standard success/error embed via `core/embed.EmbedBuilder` (the existing project pattern).

### K-09 — LOW: Naming inconsistency (not a collision)
- **Evidence:** `form_olustur` (snake_case) and `komut-kapat` / `panel-yetki` (kebab-case) in the same tree. Compliant with Discord's rules (`^[-_\w]{1,32}$`, lowercase), no collision.
- **Impact:** User experience and documentation consistency.
- **Recommendation:** One style (suggestion: the existing Turkish kebab-case) should be settled and applied to new commands; existing names must not be changed for backwards compatibility.

### K-10 — INFO: Slash scope is narrow; the `night/slash-*` branches contain no separate migration
- **Evidence:** The 11 slash commands are only in `forms.py` and `administration/permissions.py`. The `moderation`, `economy`, `leveling`, `fun`, `private_voice`, `tickets`, `suggestions`, `automod`, `giveaways`, `forums` modules have **0** slash/hybrid commands. All of the `night/slash-audit`, `-eglence`, `-ekonomi`, `-leveling`, `-moderasyon`, `-ozel-ses`, `-plan`, `-ticket-form`, `-test` branches point to the same commit (`f036a0e`); there is no slash-specific separate commit.
- **Impact:** The "slash migration" has effectively not happened; the existing app commands are the old (form/permission) commands. There are no slash equivalents of the prefix commands (0 hybrid, 122 top-level prefix).
- **Recommendation:** The scope decision must become clear on the product side: either the slash policy is abandoned and the existing app commands removed (if `.agents/AGENTS.md` says "slash will not be used"), or a module-by-module migration to hybrid must be planned. Both policies currently sit in the code at the same time.

### K-11 — LOW: No `guild_only` on any command
- **Evidence:** `guild_only=False` on 13/13 nodes; commands use `interaction.guild` / `interaction.guild_id` (`permissions.py:37,72,151,169,179,193`; `forms.py:679,760,777`).
- **Impact:** In a DM context, if `interaction.guild` is `None`, there is an `AttributeError` risk (although Discord's default contexts are mostly servers, there is no defense).
- **Recommendation:** `@app_commands.guild_only()` on server-bound commands.

## 5. `tree.sync` and name-collision check

- **Sync path:** Only `Commands/owner.py:195-205` — the `f.sync` prefix command: `copy_global_to(guild=ctx.guild)` + `tree.sync(guild=ctx.guild)`. No global sync, no automatic sync at startup (K-01), no permission check (K-02).
- **Code-path health:** The `copy_global_to` + `guild=` sync call is compatible with the discord.py 2.7.1 API; if called outside a guild context, it falls into the caught exception due to `ctx.guild=None` and returns the "Senkronizasyon hatası" message.
- **Live verification:** Could not be done (no token; push/deploy/SSH forbidden). How many commands `tree.sync` returns on the Discord side must be confirmed with the `f.sync` output after deploy.
- **Name collision:** **None.**
  - `(parent, name)` duplicates in the tree: 0.
  - Intersection of top-level slash names with prefix command names: 0 (although two separate namespaces, no confusion).
  - Name format: 13/13 valid (`^[-_\w]{1,32}$`, lowercase).
  - Description length: longest 64 characters (Discord limit 100), no empty descriptions.
  - Parameter names: 22/22 valid; parameter **descriptions** empty (K-07).

## 6. pytest regression results

```
$ python -m pytest -q
159 passed, 7 skipped, 735 warnings, 9 subtests passed in 14.44s
```

- **No broken tests (0 failed).**
- **7 skips:** Live DB tests were skipped because no Oracle wallet was found (`core/wallet/tnsnames.ora` missing → `DPY-4026`). These tests must also run in CI with a wallet/DB.
- **Slash/UX-focused subset:** `tests/test_moderation_defer_order.py`, `tests/test_discord_ux.py`, `tests/test_command_docstrings.py` → **13 passed**.
- **Coverage gap (a test gap, not a code defect):** The existing tests do not cover slash authorization, the `tree.sync` call, or the `on_app_command_error` path. That is why K-03/K-04 do not show up in regression. Recommendation: `tests/test_slash_permissions.py` (a static test verifying that app command decorators are `kumiho_app_check` and produce `__discord_app_commands_checks__`) + a code-path test for the sync call.

## 7. Recommended order for fix cards

1. **K-04** (error handler) — closes the silent errors returned to the user, makes the impact of the other findings visible.
2. **K-03** (permission decorator) — a security hole; `kumiho_check` → `kumiho_app_check`.
3. **K-01 + K-02** (sync) — so commands actually appear and sync cannot be abused.
4. **K-05** (defer) — user experience under DB latency.
5. **K-06 + K-07 + K-08** (visibility/parameter/embed) — UX consistency.
6. **K-10** — product decision: slash policy or prefix policy?

## 8. Reproduction

```bash
# Tree dump (without connecting to Discord)
python slash_introspect.py "<worktree-native-path>" > slash_tree.json

# Static audit
python slash_audit3.py "<worktree-native-path>" > slash_audit.json

# Regression
python -m pytest -q
python -m pytest -q -rs        # with skip reasons
```

> Note: Because the `slash_introspect.py` harness does not call `bot.db.init()`, `Commands.leveling` cannot load; since the production order is `main.py:823` (`bot.db.init()` → `load_cogs`), this is not a production bug.
