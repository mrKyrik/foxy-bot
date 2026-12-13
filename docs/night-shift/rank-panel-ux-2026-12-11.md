# Rank/Leveling Panel UX — Research Report

**Date+Time:** 2026-12-11 10:25 (Asia/Istanbul)
**Card:** t_2098b2fb · **Branch:** `night/rank-panel-ux` · **Scope:** `Commands/leveling.py` (+ test/report). Moderation files (`Commands/administration/moderation.py`, `setup.py`) were not touched.

## 1. Current state (impact analysis)

### Command registration — `Commands/leveling.py`
| Command | Line | Permission | Note |
|---|---|---|---|
| `rank[@üye]` | 461 | `kumiho_check("public")`, 5s cd | Pillow rank card; embed fallback if absent (490-498) |
| `level` (group, no subcommand) | 614 | **no check** | Opens `LevelSetupView` (administration/setup.py:639, persistent `timeout=None`) |
| `level reward_add/remove/list` | 626/641/654 | `owner` | `level_rewards` table + `_load_caches()` |
| `level multiplier_add/remove/list` | 674/688/699 | `owner` | |
| `level ignore_add/remove` | 720/734 | `owner` | |
| `level channel set/remove` | 754/765 | `owner` | |
| `level xp_rate set` | 781 | `owner` | |
| `level rank_bg` | 796 | `public`, 10s cd | Single-use upload token + DM link |
| `level rank_color <hex>` | 834 | `public` | Only validates `#`+length (4/7); does not validate hex digits |
| `level add @üye <miktar>` | 888 | `administrator` | Manual XP addition (with level overflow) |
| `level remove @üye <miktar>` | 913 | `administrator` | Manual XP removal (lowers level when negative, 0 floor) |
| `leaderboard_xp` (alias: lb_xp, xplb, ranktop, toprank) | 850 | `public`, 5s cd | `LeaderboardView(ctx, rows, "xp")` |
| `leaderboard_voice` (alias: lb_vc, lbvc, sestop, ses_top, ses_rank) | 869 | `public`, 5s cd | `LeaderboardView(ctx, rows, "voice")` |

XP formula: `_get_xp_needed(level) = 100*level² + 100` (lines 39-40). Passive XP comes from `on_message` (60s cd) + voice listeners; the panel does not touch these.

### Callers
- `main.py:486-496,808` loads `Commands.leveling` via a generic scan; there is no explicit reference. `setup()` → `Leveling(bot)` (leveling.py:1064).
- The only callers of `LeaderboardView` are the two leaderboard commands above (866, 885). There is no other `.py` caller; there is no `rank`/`level` call via `get_command`/`invoke`.
- Callers of `LevelSetupView`: the `level` group (leveling.py:617,623) and the setup dropdown (setup.py:1443). The SetupView cog does not call the cog, it writes directly to the tables and does not call `_load_caches()` (stale-cache risk until restart — existing behaviour, out of scope).
- Outside code: `web/api/commands_list.json:258-308` has `rank`+`level` subcommands in the static list (`leaderboard_voice` is absent); on `on_ready`, `walk_commands()` writes to the DB registry (main.py:593-601) — a new command enters the registry automatically.

### Moderation panel pattern (to copy / to avoid)
- `ModPanelView` (moderation.py:955) is persistent; its opening command `modpanel` has `@kumiho_check("owner")`.
- Modal `on_submit` pattern: validation first, then `response.defer(ephemeral=True)` (829, 918), work, `followup.send(ephemeral=True)`. Buttons that open a modal directly use `send_modal` (993-994, 1022-1023) — they cannot be deferred.
- **Pitfall:** Moderation has NO `interaction_check`; on a persistent panel anyone can press buttons, protection is left to the cog decorators alone, and a direct cog-method call from inside a modal can bypass the checks. The rank panel will add `interaction_check` (owner id) + per-button admin control.
- **Pitfall:** The synthetic-ctx (`get_context` + overriding `ctx.author`) hack will not be copied; the panel calls the cog helpers directly.

### Breakage evidence (before the change)
- `python -c "import Commands.leveling"` → OK, Pillow present (discord.py 2.7.1 in the environment).
- The existing tests (`tests/test_api_endpoints.py`, `test_backend_oracle.py`) do not import `Commands.*`; they use the unittest + `sys.path.insert(PROJECT_ROOT)` idiom. There is no cog test — the new panel tests will be written with stub guild/db/member.
- Change strategy: the SQL/formulas in the old command bodies are preserved exactly and pulled into a shared helper; the `LeaderboardView` signature stays backward compatible (new parameters optional). Thus there is no behaviour change.

## 2. Target pattern (implemented)

Single entry: `f.rankpanel` (alias `f.rank_panel`) — guild-only, `kumiho_check("public")`, 5s cd.

Buttons (non-owner interaction is rejected via `interaction_check`; in those that do not open a modal, the first line is `defer(ephemeral=True)`):
1. 🎖️ **Rank Kartım** — the same card render as the `rank` command (shared `_render_rank_card`), ephemeral.
2. 📊 **XP Durumum** — level/xp/rank embed (EmbedBuilder).
3. 🏆 **Liderlik Tablosu** — the same SQL + `LeaderboardView` (pagination unchanged).
4. 🎨 **Renk Değiştir** — modal (hex text-input) → `global_profiles.color_hex` (existing SQL).
5. 🖼️ **Arkaplan Yükle** — exactly the existing `rank_bg` token flow, link in an ephemeral message.
6. 🎁 **Rol Ödülü Ekle** *(admin)* — modal: level + role (mention/ID/name); after the confirmation button, `INSERT OR REPLACE level_rewards` + cache refresh.
7. ⚡ **XP Ekle** / ➖ **XP Çıkar** *(admin)* — modal: user (mention/ID) + amount; after confirmation, the existing `add/remove` arithmetic (`compute_xp_after`/`_apply_xp_delta`).

For a non-admin user the admin buttons are disabled.

## 3. Verification
- `tests/test_rank_panel.py` (unittest, stub): pure helpers (hex/role/member parsing, XP arithmetic — equivalence with the old add/remove loops), `_apply_xp_delta` with a fake DB, `RankPanelView.interaction_check` + admin-button disabled state, `LeaderboardView` backward compatibility, continued presence of the old command registrations (rank/level/leaderboard_xp/voice).
- `python -m py_compile Commands/leveling.py`, test run, `git diff` review.

## 4. Walkthrough
Type `f.rankpanel` on the server → the panel embed opens.
- "Rank Kartım": ephemeral rank-card PNG (XP embed if Pillow is absent).
- "XP Durumum": level/rank/XP embed. "Liderlik Tablosu": ephemeral paginated table (⬅️/➡️/🔍 unchanged).
- "Renk Değiştir": modal → HEX is asked, invalid → error, valid → applied immediately. "Arkaplan Yükle": the same 15-minute single-use link, in an ephemeral message.
- (Admin) "Rol Ödülü Ekle": modal (level + role) → confirmation embed → if ✅ is written the reward is saved and the cache refreshed. "XP Ekle/Çıkar": modal (user + amount) → confirmation → applied.
- If someone else presses a panel button, interaction_check rejects it; for non-admins the admin buttons are closed.
Old paths: `f.rank`, `f.level ...`, `f.leaderboard_xp/voice` work exactly as before. Commit: this branch's HEAD. No push/deploy was done.
