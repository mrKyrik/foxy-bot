# F2 — Economy Slash Migration Report

> Date: 2026-12-11
> Scope: `Commands/economy.py` (PLAN §2.1 F2, nodes 61–96)
> Branch: `night/slash-ekonomi`

## Result

| Criterion | Result |
|---|---|
| Nodes | 36/36 (2 groups + 34 commands) |
| Slash registration | 36/36 `hybrid_group` / `hybrid_command`; 30 roots + 6 subcommands |
| Turkish description | 36/36 (10–100 characters, ends with a period) |
| Parameter description | Filled for all options (`app_commands.describe`) |
| First-line defer | 36/36 (first executable line after the docstring) |
| Embed | 36/36 `core/embeds` factories; no direct `discord.Embed` / embed color |
| Autocomplete | deposit, withdraw, buy, sell, use, slots, gamble, roulette, blackjack, highlow, farm plant |
| Prefix parity | Names and 20 aliases preserved (`f.balance`, `f.dep`, `f.bj`, `f.farm plant`, …) |
| Permission | `kumiho_check` on all nodes; subcommands normalized to the root key |
| Regression | `tests/test_slash_economy.py` (18 tests) + existing suite: 177 passed, 7 skipped |

## Files added/changed

- `Commands/economy.py` — slash + embed + defer + autocomplete + Turkish texts.
- `core/responses.py` — `respond()` / `defer()` contract (PLAN §3.6).
- `core/embeds.py` — status factories, palette, footer, timestamp (PLAN §3.2–3.4).
- `core/checks.py` — root normalization `perk color` → `perk` via `_permission_key()`.
- `main.py` — `tree.sync()` block at the end of `setup_hook` (so hybrid commands appear on Discord).
- `tests/test_slash_economy.py` — contract and helper regression tests.
- `tests/test_discord_ux.py` — match updated because the highlow refund message was Turkified.
- `docs/slash-migration/PLAN.md` — F2 checklist rows checked off.

## Ephemeral decisions (PLAN §3.5)

| Visibility | Commands |
|---|---|
| Ephemeral | balance, deposit, withdraw, inventory, use, buy, sell, pay, profile, cooldowns, perk*, farm* |
| Public | daily, work, beg, fish, hunt, mine, shop, slots, gamble, roulette, blackjack, highlow, crime, scratch, rob, marry, divorce, leaderboard |

Error responses are ephemeral in all cases.

## Behavior notes

- `all` / `half` / `1k` / `1,250` amount parsing added; the old `all` behavior is preserved.
- `balance`, `inventory`, `profile`, `cooldowns` are ephemeral because they contain personal data.
- Games (slots/blackjack/highlow/marry) are public to keep the channel flowing.
- F5 commands such as `say`/`form_olustur` are outside this slice.

## Verification command

```bash
python -m pytest -q
# 177 passed, 7 skipped
```

No live Discord smoke test was run in this environment (token/deployment are outside this task's scope).
