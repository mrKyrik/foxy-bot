# SLASH REPORT — Moderation slice — 2026-12-11

## 1. Summary

- **Slice:** `Commands/administration/moderation.py` (PLAN §4.2 rows 119–140, 22 nodes)
- **Status:** COMPLETE (local verification; no live Discord smoke — token/guild access is outside this card's scope)
- **Branch:** `night/slash-moderasyon` (no push/deploy)
- **Out of scope:** `Commands/moderation.py` does **not** exist in this repo; there is no work left for that path mentioned in the card text. `automod.py` and `permissions.py` are the subject of separate slice cards.

## 2. Numbers

| Measurement | Value |
|---|---:|
| Nodes in scope | 22 |
| Hybrid (`commands.hybrid_command`) | 22 |
| Remaining prefix-only | 0 |
| New commands registered in the slash tree | 22 |
| New regression tests | 28 |
| Full test suite | **187 passed, 7 skipped, 0 failed** |

## 3. Changed files

| File | Change |
|---|---|
| `Commands/administration/moderation.py` | 22 commands moved to `commands.hybrid_command`; Turkish `description` + `@app_commands.describe`; `ctx.defer(ephemeral=True)` on the first line; responses moved to the `core.embed` factories (palette §3.3); autocomplete for `slowmode`; panel/confirm/modal views preserved |
| `core/embed.py` | Slice-standard factories: `standard_embed`, `success_embed`, `error_embed`, `usage_embed`, `bot_thumbnail` (**bit-for-bit identical** content to the ticket/form slice — produces no conflict on merge) |
| `main.py` | `tree.sync()` block inside `KumihoBot.setup_hook` (so hybrid commands appear on Discord) |
| `tests/test_slash_moderation.py` | New regression suite (28 tests): runtime registration, defer order/ephemeral, embed standard, palette constants, `tree.sync`, handler execution with a fake ctx |
| `tests/test_warns_panel_modlog_alias.py` | `ctx.defer = AsyncMock()` added to the `make_ctx` helper (handlers now defer on the first line; assertions unchanged) |
| `docs/slash-migration/PLAN.md` | §4.2 moderation checklist 220/220 ☑ + slice note |

## 4. Applied contract (S1–S10)

- **S1 Registration:** 22/22 commands `commands.hybrid_command`; names preserved (`kick`, `ban`, …, `modpanel`). Underscored names like `create_channel`/`delete_channel` comply with Discord's naming rules.
- **S2 Description:** A Turkish `description` (12–60 characters) on every command and an `@app_commands.describe` text on every parameter; docstrings in the form `**Kullanım:** \`{prefix}…\` • \`\/…\``.
- **S3 Defer:** In all 22 handlers the first executable line is `await ctx.defer(ephemeral=True)`. On the prefix path `Context.defer` is a no-op (verified in the discord.py 2.7.1 source), so behavior does not change.
- **S4 Permission/autocomplete:** `@kumiho_check("owner")` and `@commands.bot_has_permissions(...)` preserved; `slowmode.seconds` autocomplete (`off`, `5`, `10`, `30`, `60`, `300` — the `night/slash-plan` §6.3 autocomplete requirement).
- **S5 Option contract:** No `*args`, `Greedy`, or custom converters; all parameters conform to Discord types (`discord.Member`, `discord.TextChannel`, `discord.VoiceChannel`, `int`, `str`).
- **S6 Response model:** `ctx.send` (routes to followup in an interaction); the ephemeral matrix conforms to §3.5 (error/confirm/panel/personal data → ephemeral).
- **S7 Embed:** All handler responses come from the `core.embed` factories; footer `Kumiho • /<command>`, automatic timestamp, bot avatar as thumbnail. Colors have a single source: five module-level palette constants (`#2ECC71`, `#E74C3C`, `#E67E22`, `#5865F2`, `#95A5A6`).
- **S8 Prefix parity:** Names and aliases preserved: `slowmode` → `yavasmod`, `slow`; `warns` → `warnlist`; `modlogs` → `history`, `modlog`; `modpanel` → `mod_panel`. The panel button/modal/confirm flow and the `ModConfirmView._execute` call signatures are unchanged (`cog.purge(ctx, amount)`, `cog.softban(ctx, member, days=…, reason=…)`).
- **S9 Tests:** `tests/test_slash_moderation.py` — 28 tests; full suite 187 passed.
- **S10 Registration:** PLAN §4.2 rows 119–140 checked; this report added.

## 5. Verification evidence

- [x] `python -m pytest -q` → **187 passed, 7 skipped, 119 subtests passed, 0 failed**
- [x] `python -m unittest tests.test_slash_moderation` → **28 tests OK**
- [x] Runtime registration (real `commands.Bot`): `/kick, /ban, /unban, /softban, /timeout, /untimeout, /purge, /slowmode, /warn, /warns, /clearwarn, /vmute, /vunmute, /vdeafen, /vundeafen, /vdisconnect, /vmove, /create_channel, /delete_channel, /nuke, /modlogs, /modpanel` — 22 commands, all descriptions and parameter descriptions filled
- [x] `rg "@commands\.(command|group)\(" Commands/administration/moderation.py` → **no match**
- [x] AST: in 22/22 handlers `defer` comes before the first response and is `ephemeral=True`
- [x] AST: 22/22 handlers use at least one `core.embed` factory; no `discord.Embed(` inside handlers
- [x] `tree.sync()` call present in `main.py` `setup_hook` (AST test)
- [ ] Live slash smoke (connecting to Discord + guild) — **not done**, outside the card's scope (no token, push/deploy forbidden)
- [ ] Global slash propagation time observation — must be done together with the live smoke

## 6. Risks and deviations

| # | Issue | Impact | Status |
|---|---|---|---|
| 1 | `Commands/moderation.py` does not exist in the repo | The card text's file scope narrowed | Reported; no work to do |
| 2 | Live smoke could not be run | The appearance of slash responses on real Discord was not verified | Must be done on a card with deploy/guild access |
| 3 | `nuke`/`delete_channel` channel-deletion order | After the channel is deleted, followup may return 404 | The response was moved before the deletion (`ctx.send` before the channel is deleted), then the deletion runs |
| 4 | Panel confirm flow + defer | The ctx produced via `_panel_ctx` is a prefix ctx; `defer` is a no-op | Behavior identical to before; panel tests green |
| 5 | Old test helper | `make_ctx` did not include defer | `ctx.defer = AsyncMock()` added; assertions not weakened |
| 6 | `core/embed.py` on two branches | The ticket/form slice also adds the same factories | Content taken bit-for-bit identical; no conflict expected on merge |

## 7. Decisions needed

- A card with a staging token + test guild is needed for the live smoke and `tree.sync` verification.
- Destructive commands other than `modpanel` (`kick`, `ban`, `nuke`, `purge`, `delete_channel`, `softban`) currently run directly; there is a confirm in the panel, none in slash. PLAN §3.5's "confirmation prompt" row recommends ephemeral confirmation for destructive operations — behavior was not changed on this card (plan §0.3: behavior is preserved during migration). Open a separate card if wanted.

## 8. Next step

- The `permissions.py` + `automod.py` slices (the remainder of F3) on separate cards.
- After all slices are merged, `tests/test_slash_contract.py` / `test_slash_tree.py` (F0 work package) and the live smoke matrix.
