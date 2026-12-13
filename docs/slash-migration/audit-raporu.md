# Slash Command Audit Report (Independent Audit)

- **Date:** 2026-12-11 15:5x (UTC+03)
- **Branch / basis:** `night/slash-audit` @ `f036a0e` (worktree `t_be62b373`)
- **Scope:** all slash (`app_commands`) definitions under `Commands/**` + their prefix counterparts, the `core/checks.py` permission layer, `main.py` sync/error paths
- **Method:** Read-only source review (AST scan + manual reading), `discord.py 2.7.1` source verification. **No production code was changed.**
- **Reproduction:** `python docs/slash-migration/supervisor_check.py --repo .` (see `SUPERVISOR.md`)

## 0. Inventory (measured)

| Metric | Value | Note |
|---|---|---|
| `Commands/` Python files | 20 | Slash present in 2 files: `administration/permissions.py`, `forms.py` |
| Slash top-level commands | 11 | 5 single commands + 6 subcommands under 2 groups |
| Slash groups | 2 | `/yetki`, `/panel-yetki` |
| Prefix top-level commands | 109 | `@commands.command` |
| Prefix groups | 13 | `db`, `log`, `automod`, `perk`, `farm`, `form`, `forum`, `rage`, `giveaway`, `level`, `nsfw`, `suggest`, `ticket` |
| Prefix subcommands | 41 | **150** prefix command surfaces in total under the groups |
| `app_commands.describe` usage | **0** | No parameter description on 11/11 slash commands |
| Slash tests | **0** | No `app_commands` reference inside `tests/` |

Full slash surface list:

| Command | File:line | Permission (intended in code) |
|---|---|---|
| `/yetki ekle` | `Commands/administration/permissions.py:23` | owner |
| `/yetki kaldir` | `permissions.py:58` | owner |
| `/yetki listele` | `permissions.py:84` | owner |
| `/komut-kapat` | `permissions.py:112` | owner |
| `/komut-ac` | `permissions.py:133` | owner |
| `/panel-yetki ekle` | `permissions.py:156` | owner |
| `/panel-yetki sil` | `permissions.py:180` | owner |
| `/panel-yetki listele` | `permissions.py:194` | owner |
| `/form_olustur` | `Commands/forms.py:665` | owner (`kumiho_app_check`) |
| `/form_sil` | `forms.py:756` | owner (`kumiho_app_check`) |
| `/form_mesaji_gonder` | `forms.py:774` | owner (`kumiho_app_check`) |

## 1. Priority summary

| Priority | Count | Topic |
|---|---|---|
| **P0** | 2 | Slash permission checks never run; no `tree.sync()` at startup |
| **P1** | 5 | 3 s/defer risk, no `guild_only`, no parameter descriptions, permission-key collision, generic error unanswered |
| **P2** | 7 | Embed/ephemeral inconsistency, naming/docstrings, group permissions, dual maintenance, missing tests/cooldown/l10n |

Open items (the supervisor reads this list as a progress indicator):

- [ ] P0-1 Use of `@kumiho_check` (prefix check) in slash commands — permission check silently disabled
- [ ] P0-2 No `tree.sync()` at startup — slash commands are only published manually via `f.sync`
- [ ] P1-1 No `defer` in 11/11 slash commands; the `/form_mesaji_gonder` response may exceed 3 s
- [ ] P1-2 No `guild_only` in any slash command — wrong behavior in DM
- [ ] P1-3 `app_commands.describe` 0/11 — parameter descriptions missing
- [ ] P1-4 Permission key `interaction.command.name` (leaf) — `/yetki ekle` and `/panel-yetki ekle` collide
- [ ] P1-5 `on_app_command_error` does not respond to the user on generic errors
- [ ] P2-1 Response format (embed/plain text) inconsistent
- [ ] P2-2 `ephemeral` usage inconsistent (admin mutations are public)
- [ ] P2-3 Naming (hyphen/underscore) and slash docstrings wrong (says `{prefix}`)
- [ ] P2-4 No `default_permissions` at group level
- [ ] P2-5 Prefix/slash dual-maintenance risk (150 prefix surfaces, form-creation logic in two places)
- [ ] P2-6 No regression tests for slash commands
- [ ] P2-7 No cooldown/rate-limit on slash commands
- [ ] P2-8 No localization (locale); choices mix TR/EN

---

## 2. P0 — Critical

### P0-1. Permission checks never run on slash commands (dead decorator)

**Evidence:** All 8 slash commands in `Commands/administration/permissions.py` are marked with `@kumiho_check("owner")` (`:25, :60, :86, :114, :135, :158, :182, :196`). However:

- `core/checks.py:100-109` `kumiho_check` uses `commands.check(predicate)` and writes a `__commands_checks__` attribute on the function (the prefix command mechanism).
- `discord.py 2.7.1` `app_commands.Command.__init__` only reads the `__discord_app_commands_checks__` attribute (`discord/app_commands/commands.py`); `__commands_checks__` is **never read**.
- Result: `evaluate_kumiho_permissions` **does not run** on slash calls. The `is_enabled=0` in the `command_permissions` table and role assignments do not apply to slash commands; closing a slash command with `/komut-kapat` is also ineffective (the closing record is written, never checked).
- `permissions.py:2` `kumiho_app_check` is imported but not used (flake8: `F401`). In other words, the correct decorator was knowingly added but never applied.
- The only remaining protection is `@app_commands.default_permissions(administrator=True)`: this is a **default**; a server admin can change this permission via Server Settings → Integrations. There is no second gate on the bot side.

**Impact:** Permission management is cosmetic on the slash side. Roles granted with `/yetki ekle` do not work on slash; a command closed from the panel keeps working on slash; non-owner admins can use all permission commands.

**Recommendation:** Make the 8 decorators `@kumiho_app_check("owner")`; inside `kumiho_app_check`, use `interaction.command.qualified_name` for `cmd_name` (see P1-4). Regression test: verify with a fake `Interaction` that `CommandDisabled`/`CommandNotAllowed` is raised.

### P0-2. No slash synchronization at startup

**Evidence:** `grep -rn "tree.sync"` only returns `Commands/owner.py:199-200` (`f.sync`, Owner cog → owner-only via `cog_check`). There is no `tree.sync()` / `copy_global_to` inside `main.py` `setup_hook` (`:446`) and `on_ready` (`:535`).

**Impact:**
- Newly added/changed slash commands do not appear on Discord until an owner runs `f.sync` (stale command tree).
- Deleted/renamed commands remain on Discord.
- `f.sync` only syncs at **guild scope** (`copy_global_to(guild=...)` + `sync(guild=...)`); global commands are never synced, and in a multi-server setup it must be run manually for every server.

**Recommendation:** A single `await self.tree.sync()` call at the end of `setup_hook` (after the cogs load); if guild-scope sync is preferred because of the global sync rate-limit depending on restart frequency, limit it with the `GUILD_ID` env. The decision + implementation must be a separate work item (this task does not change code).

---

## 3. P1 — High

### P1-1. No `defer`; `/form_mesaji_gonder` may exceed the 3 s limit

**Evidence:** No `interaction.response.defer(` in any of the 11 slash commands (AST scan). The two riskiest paths:

- `forms.py:774-816` `/form_mesaji_gonder`: DB reads → `channel.send(embed=..., view=...)` or `ForumChannel.create_thread(...)` → **then** `interaction.response.send_message(...)`. Discord gives 3 s for the first response; channel/thread creation + API latency can exceed this budget → "This interaction failed", and the form message has already gone to the channel on top of that (half-completed operation).
- `forms.py:665-751` `/form_olustur`: 3 DB writes (form + questions + roles) + `add_view` + response.

**Recommendation:** `await interaction.response.defer(ephemeral=True)` on the first line; results via `interaction.followup.send(..., ephemeral=True)`.

### P1-2. No `guild_only` — wrong behavior in DM

**Evidence:** No `@app_commands.guild_only()` on any slash command; `allowed_contexts` is not used either.

- The `permissions.py` commands use `interaction.guild.id` (`:33, :68, :94, ...`) → `AttributeError` in DM (the generic error is caught, no response reaches the user; see P1-5).
- The `forms.py` commands go to the DB with `interaction.guild_id` (None) → a misleading message like "form bulunamadı".

**Recommendation:** `@app_commands.guild_only()` (or `allowed_contexts=AppCommandContext(guild=True, dm_channel=False)`) on all commands.

### P1-3. Missing parameter descriptions and autocomplete

**Evidence:** `app_commands.describe` usage is **0**. There are `choices` in only two places (`form_turu`, `seviye`). The heaviest example is `/form_olustur`: 11 parameters, `soru_1..soru_5`, `hedef_roller` (comma-separated ID list), `yayin_kanali` without descriptions; the user cannot see from the command which field is required for which form type (the rule exists only in code).

The `komut_adi` parameters (`/yetki ekle|kaldir`, `/komut-kapat|ac`) are free text; a typo silently leads to a wrong record. There is autocomplete for `form_id` (`forms.py:740`), none for `komut_adi`.

**Recommendation:** A `describe` for every parameter; for `komut_adi`, a qualified-name list via `bot.tree.walk_commands()` with `@app_commands.autocomplete`; instead of `hedef_roller`, a `discord.Role` parameter (fits Discord's max-5-roles limit) or separate `rol_2..5` fields.

### P1-4. Permission-key collision: `interaction.command.name` (leaf) is used

**Evidence:** `core/checks.py:119` → `cmd_name = interaction.command.name`. In subcommands this is the **leaf name** ("ekle", "sil", "listele"), not the qualified name.

- Both `/yetki ekle` and `/panel-yetki ekle` fall under the `"ekle"` key → a permission written for one affects the other too.
- Even if `/komut-kapat komut_adi: "yetki ekle"` is written, the comparison is made against `"ekle"`; no match. If `"ekle"` is written, it closes both groups together.
- The `yetki_listele` output (`permissions.py:102`) shows records as `/{cmd_name}`; it also prints a slash prefix for prefix records → misleading.

**Recommendation:** Use `interaction.command.qualified_name` (e.g. `"yetki ekle"`, `"form_sil"`) as the key; consider a one-off migration moving the `yetki ekle`/`komut-kapat` records to this format; in the list output, choose the `f.` / `/` prefix according to the command type.

### P1-5. No response to the user on generic slash errors

**Evidence:** `main.py:752-765`. The `CommandDisabled`, `CommandNotAllowed` and `app_commands.CheckFailure` branches send a response; in **all other errors** there is only `log.error`, `interaction.response` is not used. An unanswered interaction falls over after 3 s as "This interaction failed"; the user cannot learn what happened (not leaking the raw error is right, but silence is wrong too).

**Recommendation:** After the log, `if not interaction.response.is_done(): await interaction.response.send_message("❌ Beklenmeyen bir hata oluştu, kayıt altına alındı.", ephemeral=True)`. Keep the traceback in the log; do not leak content to the user.

---

## 4. P2 — Medium / consistency

### P2-1. Response format inconsistent (embed vs plain text)

| Command | Format |
|---|---|
| `/yetki ekle`, `/yetki kaldir` | plain text (`permissions.py:43, :78`) |
| `/komut-kapat`, `/komut-ac`, `/panel-yetki *` | embed |
| `/form_olustur`, `/form_sil` | plain text |
| `/form_mesaji_gonder` | plain-text response + form message with an embed |

**Recommendation:** One decision: embed for admin operations (title + color + fields), short embed-free message for errors. Use the `EmbedBuilder` helpers if they exist in the repo.

### P2-2. `ephemeral` inconsistent

- Mutation commands respond publicly: `/yetki ekle` (`:43`), `/yetki kaldir` (`:78`), `/komut-kapat` (`:124`), `/komut-ac` (`:145`), `/panel-yetki ekle` (`:177`), `/panel-yetki sil` (`:192`). Admin configuration landing in channel history is needless noise and an information leak.
- The `listele` commands are public, the form commands ephemeral.

**Recommendation:** Mutations `ephemeral=True`; clarify the product decision for lists (suggestion: `ephemeral=True`, since they contain role/user lists).

### P2-3. Naming and docstring rule

- Two styles in the same file: `komut-kapat` (hyphen) and `form_olustur` (underscore). Discord accepts both; for consistency, one style (suggestion: underscore matching the existing prefix names).
- The `permissions.py` docstrings are a template: `"Execute the yetki_ekle command.\n**Usage:** `{prefix}yetki_ekle`"` — the wrong usage path for a slash command. The repo's `tests/test_command_docstrings.py` qualified-path rule is not applied to slash commands.
- The `form_olustur` docstring also says `{prefix}form_olustur`; `form_sil`/`form_mesaji_gonder` are correct (`/form_sil <form_id>`).

**Recommendation:** Slash docstrings in the form `**Kullanım:** `/yetki ekle <komut_adi> <@rol>``; add a slash variant to `test_command_docstrings.py`.

### P2-4. No `default_permissions` at group level

The `app_commands.Group` definitions (`permissions.py:21, :154`) are permission-free; `default_permissions` exists only on subcommands. Group visibility/subcommand visibility may be inconsistent in the Discord client; permission management via the group object is also impossible. **Recommendation:** `app_commands.Group(..., default_permissions=discord.Permissions(administrator=True))` (if the API supports it) or move the groups to `GroupCog`.

### P2-5. Prefix/slash dual-maintenance risk

- The prefix surface is **150** commands (13 groups), the slash surface **11**. The migration policy (single source via hybrid_command) has not been decided; every new feature is written in two places.
- Concrete example: form-creation logic lives in two places — `Commands/administration/setup.py:809` (`FormSetupView` wizard) and `Commands/forms.py:716` (`/form_olustur`). The validation rules (role count, channel requirement, title shortening) are copied; when one changes, the other drifts.
- Name collision: the prefix `f.form` group and the `/form_*` commands manage the same area.

**Recommendation:** Extract the shared business logic into a single service function (`create_form(...)`), leaving prefix and slash as thin shells only; keep the migration roadmap under `docs/slash-migration/`.

### P2-6. No slash tests

There is no `app_commands` / `form_olustur` reference inside `tests/`. "Silently not working" bugs like P0-1 and P1-4 can only be caught by tests. **Recommendation:** `tests/test_slash_checks.py`: (a) is `kumiho_app_check` present in every app command's decorator list (AST), (b) is there a `describe` on every command, (c) is there a `guild_only`, (d) `qualified_name` key test.

### P2-7. No cooldown / rate-limit

`/yetki listele` and `/panel-yetki listele` scan the DB on every call; cooldown exists only on economy prefix commands (`Commands/economy.py:456`). **Recommendation:** At least `@app_commands.checks.cooldown(1, 5.0)` on the listing commands.

### P2-8. No localization

`name_localizations` / `description_localizations` are never used; all text is Turkish. Acceptable if a multilingual server is not targeted, but TR/EN is mixed inside `choices` (`"Okuma (Read)"`, `"Yazma/Düzenleme (Write)"`) — be consistent in one language.

---

## 5. Verified solid points (so as not to raise false alarms)

- **Group registration works:** `app_commands.Group` is defined as a class attribute; `discord.py 2.x` `CogMeta` + `Cog._inject` add these to `bot.tree` automatically (verified in source). Also, saying "the commands don't exist" because a `tree.add_command` call is missing would be wrong — the only issue is **sync** (P0-2).
- The `forms.py` commands use the correct decorator (`kumiho_app_check`); the problem is limited to `permissions.py`.
- The `form_id` autocomplete (`forms.py:740`) is guild-scoped and fits the 25-option limit.
- The CheckFailure error handler responds ephemerally for `CommandDisabled`/`CommandNotAllowed` (except the generic branch).
- `pytest`: 159 passed, 7 skipped (in this worktree, baseline before changes).

## 6. Recommended implementation order

1. P0-1 (decorator + qualified_name) → together with P1-4, a single small PR.
2. P0-2 (sync policy) → decision + `setup_hook`.
3. P1-1/P1-2/P1-5 (defer, guild_only, generic error) → a single PR.
4. P1-3 (describe/autocomplete) → a UX PR.
5. The P2s → a consistency PR + tests.

> Note: Due to this task's scope **no code was changed**; the above are implementation recommendations. Progress is tracked via `docs/slash-migration/SUPERVISOR.md`; the boxes above must be set to `[x]` as items are closed.
