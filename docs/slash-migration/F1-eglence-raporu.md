# SLASH REPORT — F1 (Fun/Tools) — 2026-12-11

## 1. Summary

- **Phase:** F1 — `Commands/fun.py`, `Commands/nsfw.py`, `Commands/utils.py`
- **Status:** COMPLETE (except live Discord smoke — token/push/deploy forbidden on this card)
- **Branch:** `night/slash-eglence`
- **Scope:** PLAN.md §1.3 rows 11–60 (50 nodes) + the `ver` action of the `/rage` group as a separate subcommand (51 tree nodes)

## 2. Numbers

| Measurement | Value |
|---|---:|
| Nodes in inventory (PLAN) | 50 |
| Registered slash nodes | **51** (43 roots + 8 subcommands) |
| Slash callbacks (commands with a body) | **49** |
| Preserved prefix command surface | **50** (43 top-level + 7 subcommands) |
| New regression tests | **14** |
| Full suite | **173 passed, 7 skipped, 0 failed** |

## 3. Changed files

| File | Change |
|---|---|
| `Commands/fun.py` | 35 root slash commands + `/rage` group (ver, listele, sil, ayarla); `build_fun_embed` factory; `guild_only` (rage subcommands, trivia) |
| `Commands/nsfw.py` | `/nsfw` group (nsfw=True) + bdsm/hentai/feet/rule34 subcommands; `build_nsfw_embed`; all ephemeral |
| `Commands/utils.py` | `/ping`, `/owners`, `/banner`, `/avatar`, `/about`, `/userinfo`; `build_utils_embed`; `guild_only` (banner/avatar/userinfo) |
| `tests/test_slash_eglence.py` | 14 tests: parity, description, defer, embed, permission, guild_only/nsfw, collision, behavior smoke |
| `docs/slash-migration/PLAN.md` | F1 rows 11–60 checked (50 rows) |
| `docs/slash-migration/F1-eglence-raporu.md` | This report |

## 4. Verification evidence

- [x] `python -m pytest -q` → `173 passed, 7 skipped` (start: 159 passed)
- [x] `python -m pytest tests/test_slash_eglence.py -q` → `14 passed`
- [x] Tree introspection (`commands.Bot` + `load_extension`, no network): 43 roots, 51 nodes, 0 name collisions
- [x] Defer: the first executable line of 49/49 callbacks is `interaction.response.defer(...)`
- [x] Option descriptions: `app_commands.describe` filled for all options (0 empty)
- [x] `py_compile` clean on all three files
- [ ] Live Discord smoke — not done due to the token/deploy ban; after deploy, `f.sync` + one manual pass is needed

Reproduction:

```bash
python -m pytest tests/test_slash_eglence.py -q
python -m pytest -q
```

## 5. Risks and deviations

| # | Issue | Impact | Status |
|---|---|---|---|
| 1 | PLAN §5.1 envisages hybrid commands; the card instructs a separate `app_commands` registration | The two registrations (prefix + slash) do not share behavior; the maintenance cost continues as P2-5 | Accepted — user instruction takes priority; a note was added at the top of PLAN.md |
| 2 | In the `/rage` group, `ver` is a separate subcommand; on the prefix side it is the group itself | Node count 50 → 51 | Documented deviation |
| 3 | `core/checks.py` `kumiho_app_check` uses the leaf name as the permission key (audit P1-4) | Names like `/rage sil` may collide with other groups; no collision at present | Not changed in this slice (core file out of scope) |
| 4 | No `tree.sync()` at startup (audit P0-2), no `tree.on_error` (P0-1/P1-5) | New slash commands stay invisible until `f.sync` is run; a permission denial may stay silent | Out of scope — main.py work; to be tracked in the card comment |
| 5 | NSFW responses are ephemeral | No troll replies accumulate in channel history; only the user sees them | Deliberate decision |

## 6. Decisions needed

- **Live smoke:** after deploy, who runs the single `f.sync` + sample commands pass over the 51 slash nodes? (Suggestion: the bot-deploy card.)
- **Prefix retirement:** the F6 gate; this report keeps the prefix.

## 7. Next phase

- F2 (`economy.py`, `leveling.py`) — same pattern: `app_commands` + `build_*_embed` + defer + tests.
