# Slash Slice Report — Private Voice + AutoMod + Owner

- **Date:** 2026-12-11
- **Card:** t_61ea7a93 — SLASH private-voice: slash migration (embed+visual+description)
- **Branch:** `night/slash-ozel-ses` (worktree `t_61ea7a93`)
- **Scope:** `Commands/private_voice.py` (1), `Commands/automod.py` (8), `Commands/owner.py` (7) — **16 nodes** in total
- **Rule:** No push / deploy / SSH / `.env` / DB schema. Only this slice's files changed.

## 1. Result summary

| Measurement | Result |
|---|---|
| Nodes converted to hybrid | 16/16 (2 group roots `hybrid_group`, 14 `hybrid_command`) |
| Nodes visible in the slash tree | 16 (7 owner + 8 automod + 1 private_voice) |
| Turkish `description` | 16/16, 1–100 characters |
| `app_commands.describe` | On all commands with parameters (owner 6, automod 6) |
| `choices` | `Aç` / `Kapat` on the `automod` filter commands |
| First-line `ctx.defer(...)` | 16/16 (+ `ephemeral=True`) |
| Embed | `core/embed.py` factories: `standard_embed`, `success_embed`, `error_embed`, `usage_embed` |
| Prefix parity | Names and all aliases preserved; no command deleted |
| Regression tests | `tests/test_slash_ozel_ses.py` — 12 tests |
| Full suite | `py -3 -m pytest -q` → **171 passed, 7 skipped** |

## 2. Per command

### `Commands/automod.py` — 8 nodes

| Slash path | Change |
|---|---|
| `/automod` (group) | Hybrid group; panel embed + `AutoModSetupView`, ephemeral |
| `/automod antilink|antispam|antiprofanity|antizalgo` | Hybrid subcommand, `Aç/Kapat` choices, status embed (green/red) |
| `/automod whitelist` (subgroup) | Hybrid subgroup, usage embed |
| `/automod whitelist add|remove` | Hybrid subcommand, `domain` description, result embed |

Permission: `kumiho_check("owner")` preserved (works on the slash path via `Context` in hybrid commands).
Listeners (`on_message`, `on_message_edit`) and the JSON settings format are unchanged.

### `Commands/owner.py` — 7 nodes

| Slash path | Note |
|---|---|
| `/givemoney`, `/takemoney` | `target` + `amount`; on invalid input a `usage_embed`, on success a balance embed |
| `/ecoban`, `/ecounban`, `/botban`, `/botunban` | `target`; ban tables (bot_bans/eco_bans) preserved |
| `/sync` | Guild-scope sync; command count reported before/after |

Permission: the cog's `cog_check` is preserved. On the slash path the refusal response is an **ephemeral embed**, on the prefix path the old `NotOwner` behavior.
Aliases: `ecogive`, `mint`, `ecotake`, `economyban`, `economyunban`, `banbot`, `unbanbot`.

### `Commands/private_voice.py` — 1 node

| Slash path | Note |
|---|---|
| `/oda-kurulum` | Hybrid command; `VoiceSetupView` opens with an ephemeral embed (the `oda` alias is preserved) |

Views (`PrivateVoiceView`, modals, selections) were not changed.

## 3. Shared infrastructure

- `core/embed.py`: `standard_embed` / `success_embed` / `error_embed` / `usage_embed` / `bot_thumbnail`
  factories added (**bit-for-bit identical** content to the other slash slices; merges without conflict).
  Colors identical to the plan palette: green `#2ECC71`, red `#E74C3C`, orange `#E67E22`, blurple `#5865F2`.
- Footer standard `Kumiho • /<command>`, UTC timestamp on every status embed.
- Post-defer responses go through the in-module `_send()`: on slash `interaction.followup.send(ephemeral=...)`,
  on prefix `ctx.send(...)` — visibility is correct on both paths.
- `main.py` was **not** changed: the global `tree.sync` and the slash error response are the work of the
  `night/slash-*` fix slice (t_cb4b53eb) under K-01/K-04; this slice does not repeat it.

## 4. Tests

`tests/test_slash_ozel_ses.py` (12 tests):

1. **Registration:** the three cogs load into a real `commands.Bot`; 16 nodes, Turkish descriptions,
   and the `automod → whitelist → add/remove` hierarchy are verified.
2. **Parameter descriptions:** `describe` filled for every option in the tree.
3. **Hybrid + prefix parity:** the `HybridCommand` type and alias sets.
4. **AST contract:** every handler's first line is `defer`; no direct `discord.Embed` in bodies;
   responses go via `_send`/`_toggle`.
5. **Behavior:** invalid amount → usage embed + no DB write; valid amount → `UPDATE economy`
   + success embed; `ecoban` → ban table; automod toggle invalid/valid (temporary JSON directory).
6. **PLAN.md:** this slice's 16 rows are S1–S10 ☑.

Command: `py -3 -m pytest tests/test_slash_ozel_ses.py -q` → **12 passed**.
Full suite: `py -3 -m pytest -q` → **171 passed, 7 skipped** (no Oracle wallet).

## 5. Known limits

- **The group root cannot be invoked on slash:** Discord does not run the root of application command groups.
  The `/automod` and `/automod whitelist` panels open via the prefix (`f.automod`) path; on slash the subcommands
  are used. Inventing an extra subcommand with `fallback=` was not preferred because it would break the inventory (248 nodes);
  the `/level` group in the other slices behaves the same way.
- **No live Discord verification was done:** the card forbids push/deploy/SSH. Registration and behavior
  tests were verified offline on a `commands.Bot`; the `tree.sync` output must be confirmed after deploy
  with `f.sync`.
