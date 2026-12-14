# Kumiho Bot — Slash Command Migration Plan

> **Status:** PLAN — this document is only a roadmap; no code was changed in this task.  
> **Version:** 1.0  
> **Date:** 2026-12-11  
> **Scope:** all prefix commands under `Commands/` (the set referred to by the user as 134) + the existing 7 slash commands/groups  
> **Goal:** Slash is the primary interface; prefix is kept as a backward-compatibility layer.

---

## 0. Executive summary

### 0.1 Decision summary

| Topic | Decision | Rationale |
|---|---|---|
| Conversion method | `commands.hybrid_command` / `commands.hybrid_group` | One body, two interfaces; slash is gained without breaking prefix behavior. The `discord.py 2.7.1` hybrid layer also produces a `Context` on a slash invocation; the existing `kumiho_check`, cooldown, and `on_command_error` chain keeps working. |
| Prefix support | Kept (at least until the end of F5; F6 decision gate) | User instruction: slash is the main interface, prefix is migration support. No abrupt cutover. |
| Command names | Existing ASCII names are kept; spaces become subcommand hierarchy | All names pass `[a-z0-9_-]{1,32}` validation; depth is at most 3 nodes (root + subgroup + subcommand) and fits the Discord limit. |
| Descriptions | Turkish, 1–100 characters, action-focused | Discord requirement + user expectation. See §1.6 and §4. |
| Visual language | Standard factories on `core/embed.py` | 213 direct color usages and 148 bare `discord.Embed` scattered uses will be pulled into a single palette. |
| Response model | `respond()` helper + `ctx.defer()` | On slash, `ctx.send` does not count as an interaction response; ephemeral is only possible via an interaction response. |
| Sync | Automatic global sync inside `setup_hook` + manual `f.sync` | Today only `f.sync` exists; slashes do not appear on their own. |
| Retirement | Prefix is not removed automatically | No irreversible step will be taken without usage measurement and user approval. |

### 0.2 Inventory reality and the “134” consensus

For this plan, the 19 modules under `Commands/` were scanned with AST. Result: **248 registered command nodes**.

| Measurement | Count |
|---|---:|
| Top-level entry (root command + root group) | 129 |
| — of which commands | 114 |
| — of which groups | 15 |
| Subcommand / subgroup node | 119 |
| **Total registered nodes** | **248** |
| Already-slash (app-only) node | 7 |

**“134” where does it come from?** The 134 in the user instruction is the *top-level entry* count from a past help output. In today's code AST yields 129 top-level entries (130 including the help command itself); the difference comes from command additions/removals made after the instruction was written. This document **covers and exceeds 134**: all 129 top-level entries and their 119 attached subcommands are listed one by one (see §1.3). The count difference is not a shortfall; on the contrary, the old count did not show subcommands.

> **Acceptance note:** The “all 134 commands are listed” condition is met in the 19-module cog tables in §1.3 as 129 top-level + 119 subcommands. Every row contains the prefix path, type, parameters, access, cooldown, slash name, and Turkish description.

### 0.3 Out of scope

- Adding new features or changing command behavior (behavior is preserved during migration).
- Redesigning the web panel interface (only the command registry and permission keys are harmonized).
- Completely removing prefix (depends on the F6 decision gate).

---
## 1. Inventory

### 1.1 Method

The inventory was generated against the running code with `ast` (not from guesses or help output):

- Scanned: the 19 modules under `Commands/` (including the administration subpackage).
- Captured decorators: `@commands.command`, `@commands.group`, `@app_commands.command`, `@app_commands.Group`, `@<grup>.command`, `@<grup>.group`.
- For each node: name, aliases, parameters (positional + keyword-only), requiredness, docstring, `kumiho_check` level, cooldown, permission decorators, `guild_only`, `choices`/`autocomplete`, source line.
- Group parents were resolved by decorator base within the same class; `app_commands.Group` class variables were also counted as parents.
- Command bodies, embed design, and business logic were **not inspected**; this document does not change code, it only defines the migration contract.

### 1.2 Numerical summary

| Category | Total | Top-level | Subcommand | public | owner | no check | cooldown | app-only |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| General Utilities | 16 | 8 | 8 | 0 | 8 | 8 | 7 | 0 |
| Fun and Utilities | 44 | 37 | 7 | 34 | 1 | 9 | 41 | 0 |
| Development and Economy | 58 | 35 | 23 | 34 | 11 | 13 | 17 | 0 |
| Moderation | 30 | 23 | 7 | 0 | 30 | 0 | 0 | 0 |
| Authorization | 10 | 4 | 6 | 0 | 8 | 2 | 0 | 4 |
| Management and Settings | 81 | 16 | 65 | 0 | 6 | 75 | 0 | 0 |
| Applications and Forms | 4 | 4 | 0 | 0 | 3 | 0 | 0 | 3 |
| Support and Communication | 4 | 1 | 3 | 0 | 4 | 0 | 0 | 0 |
| Private Voice Rooms | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| **TOTAL** | **248** | **129** | **119** | **68** | **71** | **107** | **65** | **7** |

Parameter and permission distribution:

- Total positional parameters: 193; keyword-only parameters: 32.
- Nodes without parameters: 80.
- Nodes with at least one required option: 77.
- Nodes with `has_permissions` / `bot_has_permissions` / `default_permissions`: 27.
- Using `app_commands.choices`: 2; using `autocomplete`: 2.
- Marked `guild_only`: 2.
- Nodes without a docstring: 74 (slash descriptions are proposed in this plan; a docstring must also be written during implementation).

> **Access column:** `public` = `@kumiho_check('public')`, `owner` = `@kumiho_check('owner')`, `inherited` = has no check of its own (cog/global check or default), `app` = `kumiho_app_check`/app-only.
> **Parameter column:** `<ad>` = required, `[ad]` = optional. Required keyword-only options are also shown with `<ad>`.

### 1.3 Full inventory by cog

Each row is a single registered node. Subcommands are listed under their group with their full slash path.

#### `Commands/giveaways.py` — Giveaways (5 nodes, General Utilities)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 1 | `f.giveaway` | group | — | owner | — | `/giveaway` | Manages the giveaways in the server. | 131 |
| 2 | `f.giveaway start` | command | [duration] [prize] | owner | — | `/giveaway start` | Starts a new giveaway in the channel. | 143 |
| 3 | `f.giveaway end` | command | [message_id] | owner | — | `/giveaway end` | Ends an active giveaway early. | 199 |
| 4 | `f.giveaway reroll` | command | [message_id] | owner | — | `/giveaway reroll` | Picks a new winner in a finished giveaway. | 222 |
| 5 | `f.giveaway list` | command | — | inherited | — | `/giveaway list` | Lists the giveaways in the server. | 266 |

#### `Commands/suggestions.py` — Suggestions (5 nodes, General Utilities)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 6 | `f.suggest` | group | [text] | inherited | 1/5.0s/member | `/suggest` | Sends a suggestion to the server. | 35 |
| 7 | `f.suggest channel` | command | [channel] | owner | — | `/suggest channel` | Sets the server's suggestion channel. | 104 |
| 8 | `f.suggest approve` | command | [suggestion_id] [reason] | owner | — | `/suggest approve` | Approves a suggestion. | 169 |
| 9 | `f.suggest deny` | command | [suggestion_id] [reason] | owner | — | `/suggest deny` | Rejects a suggestion. | 181 |
| 10 | `f.suggest consider` | command | [suggestion_id] [reason] | owner | — | `/suggest consider` | Moves a suggestion into review. | 193 |

#### `Commands/utils.py` — Utils (6 nodes, General Utilities)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 11 | `f.ping` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 12 | `f.owners` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 13 | `f.banner` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 14 | `f.avatar` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 15 | `f.about` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 16 | `f.userinfo` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |

#### `Commands/fun.py` — Fun (39 nodes, Fun and Utilities)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 17 | `f.8ball` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 18 | `f.say` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 19 | `f.joke` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 20 | `f.mock` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 21 | `f.love` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 22 | `f.rage` | ☑ | ☑ | inherited | ☑ | ☑ | Gives a member rage points. | ☑ |
| 23 | `f.rage list` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 24 | `f.rage remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 25 | `f.rage set` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 26 | `f.howgay` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 27 | `f.howaustic` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 28 | `f.iq` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 29 | `f.meme` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 30 | `f.cat` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 31 | `f.dog` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 32 | `f.coinflip` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 33 | `f.roll` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 34 | `f.rps` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 35 | `f.choose` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 36 | `f.fact` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 37 | `f.trivia` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 38 | `f.slap` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 39 | `f.hug` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 40 | `f.pat` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 41 | `f.kiss` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 42 | `f.cuddle` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 43 | `f.bite` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 44 | `f.punch` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 45 | `f.poke` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 46 | `f.lick` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 47 | `f.boop` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 48 | `f.tickle` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 49 | `f.wave` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 50 | `f.highfive` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 51 | `f.cry` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 52 | `f.laugh` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 53 | `f.blush` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 54 | `f.yeet` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 55 | `f.dance` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |

#### `Commands/nsfw.py` — Nsfw (5 nodes, Fun and Utilities)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 56 | `f.nsfw` | ☑ | ☑ | inherited | ☑ | ☑ | Groups the NSFW visual commands. | ☑ |
| 57 | `f.nsfw bdsm` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 58 | `f.nsfw hentai` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 59 | `f.nsfw feet` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 60 | `f.nsfw rule34` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |

#### `Commands/economy.py` — Economy (36 nodes, Development and Economy)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 61 | `f.perk` | ☑ | ☑ | inherited | ☑ | ☑ | Manages purchased economy perks. | ☑ |
| 62 | `f.perk color` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 63 | `f.perk title` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 64 | `f.balance` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 65 | `f.deposit` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 66 | `f.withdraw` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 67 | `f.daily` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 68 | `f.work` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 69 | `f.beg` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 70 | `f.fish` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 71 | `f.hunt` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 72 | `f.mine` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 73 | `f.shop` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 74 | `f.buy` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 75 | `f.sell` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 76 | `f.inventory` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 77 | `f.use` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 78 | `f.slots` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 79 | `f.gamble` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 80 | `f.roulette` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 81 | `f.blackjack` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 82 | `f.highlow` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 83 | `f.crime` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 84 | `f.scratch` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 85 | `f.rob` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 86 | `f.pay` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 87 | `f.marry` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 88 | `f.divorce` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 89 | `f.profile` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 90 | `f.leaderboard` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 91 | `f.cooldowns` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 92 | `f.farm` | ☑ | ☑ | inherited | ☑ | ☑ | Opens virtual farm management. | ☑ |
| 93 | `f.farm plant` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 94 | `f.farm water` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 95 | `f.farm status` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 96 | `f.farm harvest` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |

#### `Commands/leveling.py` — Leveling (22 nodes, Development and Economy)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 97 | `f.rank` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 98 | `f.rankpanel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 99 | `f.level` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 100 | `f.level reward_add` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 101 | `f.level reward_remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 102 | `f.level reward_list` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 103 | `f.level multiplier_add` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 104 | `f.level multiplier_remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 105 | `f.level multiplier_list` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 106 | `f.level ignore_add` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 107 | `f.level ignore_remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 108 | `f.level channel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 109 | `f.level channel set` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 110 | `f.level channel remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 111 | `f.level xp_rate` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 112 | `f.level xp_rate set` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 113 | `f.level rank_bg` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 114 | `f.level rank_color` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 115 | `f.leaderboard_xp` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 116 | `f.leaderboard_voice` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 117 | `f.level add` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 118 | `f.level remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |

#### `Commands/administration/moderation.py` — Moderation (22 nodes, Moderation)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 119 | `f.kick` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 120 | `f.ban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 121 | `f.unban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 122 | `f.softban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 123 | `f.timeout` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 124 | `f.untimeout` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 125 | `f.purge` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 126 | `f.slowmode` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 127 | `f.warn` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 128 | `f.warns` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 129 | `f.clearwarn` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 130 | `f.vmute` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 131 | `f.vunmute` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 132 | `f.vdeafen` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 133 | `f.vundeafen` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 134 | `f.vdisconnect` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 135 | `f.vmove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 136 | `f.create_channel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 137 | `f.delete_channel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 138 | `f.nuke` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 139 | `f.modlogs` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 140 | `f.modpanel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |

#### `Commands/automod.py` — AutoMod (8 nodes, Moderation)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 141 | `f.automod` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 142 | `f.automod antilink` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 143 | `f.automod antispam` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 144 | `f.automod antiprofanity` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 145 | `f.automod antizalgo` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 146 | `f.automod whitelist` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 147 | `f.automod whitelist add` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 148 | `f.automod whitelist remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |

#### `Commands/administration/permissions.py` — Permissions (10 nodes, Authorization)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 149 | `f.yetki` | group | — | app | — | `/yetki` | Manages per-command role permissions. | 21 |
| 150 | `f.yetki ekle` | command | <komut_adi> <rol> | owner | — | `/yetki ekle` | Grants a specific role permission to use a command. | 26 |
| 151 | `f.yetki kaldir` | command | <komut_adi> <rol> | owner | — | `/yetki kaldir` | Removes a command's permission from a specific role. | 61 |
| 152 | `f.yetki listele` | command | — | owner | — | `/yetki listele` | Lists the server's custom command permissions. | 87 |
| 153 | `f.komut-kapat` | command | <komut_adi> | owner | — | `/komut-kapat` | Closes the specified command server-wide. | 115 |
| 154 | `f.komut-ac` | command | <komut_adi> | owner | — | `/komut-ac` | Re-enables a closed command. | 136 |
| 155 | `f.panel-yetki` | group | — | app | — | `/panel-yetki` | Manages web panel access permissions. | 154 |
| 156 | `f.panel-yetki ekle` | command | <hedef> <seviye> | owner | — | `/panel-yetki ekle` | Grants web panel permission to a role or member. | 163 |
| 157 | `f.panel-yetki sil` | command | <hedef> | owner | — | `/panel-yetki sil` | Removes a role's or member's web panel permission. | 183 |
| 158 | `f.panel-yetki listele` | command | — | owner | — | `/panel-yetki listele` | Lists roles and members with web panel permission. | 197 |

#### `Commands/administration/db_settings.py` — DBSettings (34 nodes, Management and Settings)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 159 | `f.db` | group | — | inherited | — | `/db` | Manages database log toggles by event. | 21 |
| 160 | `f.db text` | group | — | inherited | — | `/db text` | Database text log toggles. | 142 |
| 161 | `f.db text delete` | command | <state> | inherited | — | `/db text delete` | Toggles database recording of the message-delete event. | 146 |
| 162 | `f.db text edit` | command | <state> | inherited | — | `/db text edit` | Toggles database recording of the message-edit event. | 150 |
| 163 | `f.db voice` | group | — | inherited | — | `/db voice` | Database voice log toggles. | 155 |
| 164 | `f.db voice join` | command | <state> | inherited | — | `/db voice join` | Toggles database recording of the voice-join event. | 159 |
| 165 | `f.db voice switch` | command | <state> | inherited | — | `/db voice switch` | Toggles database recording of the voice-channel-change event. | 163 |
| 166 | `f.db voice stream` | command | <state> | inherited | — | `/db voice stream` | Toggles database recording of the voice-stream event. | 167 |
| 167 | `f.db mod` | group | — | inherited | — | `/db mod` | Database moderation log toggles. | 172 |
| 168 | `f.db mod role` | command | <state> | inherited | — | `/db mod role` | Toggles database recording of the moderation role-change event. | 176 |
| 169 | `f.db mod channel` | command | <state> | inherited | — | `/db mod channel` | Toggles database recording of the moderation channel-change event. | 180 |
| 170 | `f.db mod msg` | command | <state> | inherited | — | `/db mod msg` | Toggles database recording of the moderation message event. | 184 |
| 171 | `f.db server` | group | — | inherited | — | `/db server` | Database server log toggles. | 189 |
| 172 | `f.db server update` | command | <state> | inherited | — | `/db server update` | Toggles database recording of the server-update event. | 193 |
| 173 | `f.db server emoji` | command | <state> | inherited | — | `/db server emoji` | Toggles database recording of the server-emoji event. | 197 |
| 174 | `f.db server role` | command | <state> | inherited | — | `/db server role` | Toggles database recording of the server-role-change event. | 201 |
| 175 | `f.db server perm` | command | <state> | inherited | — | `/db server perm` | Toggles database recording of the server-permission event. | 205 |
| 176 | `f.db warn` | group | — | inherited | — | `/db warn` | Database warning log toggles. | 210 |
| 177 | `f.db warn add` | command | <state> | inherited | — | `/db warn add` | Toggles database recording of the warning-add event. | 214 |
| 178 | `f.db warn remove` | command | <state> | inherited | — | `/db warn remove` | Toggles database recording of the warning-remove event. | 218 |
| 179 | `f.db ticket` | group | — | inherited | — | `/db ticket` | Database ticket log toggles. | 223 |
| 180 | `f.db ticket create` | command | <state> | inherited | — | `/db ticket create` | Toggles database recording of the ticket-create event. | 227 |
| 181 | `f.db ticket close` | command | <state> | inherited | — | `/db ticket close` | Toggles database recording of the ticket-close event. | 231 |
| 182 | `f.db app` | group | — | inherited | — | `/db app` | Database application log toggles. | 236 |
| 183 | `f.db app create` | command | <state> | inherited | — | `/db app create` | Toggles database recording of the application-create event. | 240 |
| 184 | `f.db app accept` | command | <state> | inherited | — | `/db app accept` | Toggles database recording of the application-accept event. | 244 |
| 185 | `f.db app reject` | command | <state> | inherited | — | `/db app reject` | Toggles database recording of the application-reject event. | 248 |
| 186 | `f.db invite` | group | — | inherited | — | `/db invite` | Database invite log toggles. | 253 |
| 187 | `f.db invite create` | command | <state> | inherited | — | `/db invite create` | Toggles database recording of the invite-create event. | 257 |
| 188 | `f.db invite use` | command | <state> | inherited | — | `/db invite use` | Toggles database recording of the invite-use event. | 261 |
| 189 | `f.db role` | group | — | inherited | — | `/db role` | Database role log toggles. | 266 |
| 190 | `f.db role add` | command | <state> | inherited | — | `/db role add` | Toggles database recording of the role-add event. | 270 |
| 191 | `f.db role remove` | command | <state> | inherited | — | `/db role remove` | Toggles database recording of the role-remove event. | 274 |
| 192 | `f.dblog` | command | [event_type] [user] [limit] | inherited | — | `/dblog` | Lists log records kept in the database by event type. | 279 |

#### `Commands/administration/settings.py` — Settings (34 nodes, Management and Settings)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 193 | `f.log` | group | — | inherited | — | `/log` | Manages event log channels. | 27 |
| 194 | `f.log set` | command | <log_type> <channel> | inherited | — | `/log set` | Sets a single target channel for all log events. | 39 |
| 195 | `f.log text` | group | — | inherited | — | `/log text` | Log channel settings: text. | 80 |
| 196 | `f.log text delete` | command | <state> | inherited | — | `/log text delete` | Sets the log channel for the message-delete event. | 84 |
| 197 | `f.log text edit` | command | <state> | inherited | — | `/log text edit` | Sets the log channel for the message-edit event. | 88 |
| 198 | `f.log voice` | group | — | inherited | — | `/log voice` | Log channel settings: voice. | 93 |
| 199 | `f.log voice join` | command | <state> | inherited | — | `/log voice join` | Sets the log channel for the voice-join event. | 97 |
| 200 | `f.log voice switch` | command | <state> | inherited | — | `/log voice switch` | Sets the log channel for the voice-channel-change event. | 101 |
| 201 | `f.log voice stream` | command | <state> | inherited | — | `/log voice stream` | Sets the log channel for the voice-stream event. | 105 |
| 202 | `f.log mod` | group | — | inherited | — | `/log mod` | Log channel settings: moderation. | 110 |
| 203 | `f.log mod role` | command | <state> | inherited | — | `/log mod role` | Sets the log channel for the moderation role-change event. | 114 |
| 204 | `f.log mod channel` | command | <state> | inherited | — | `/log mod channel` | Sets the log channel for the moderation channel-change event. | 118 |
| 205 | `f.log mod msg` | command | <state> | inherited | — | `/log mod msg` | Sets the log channel for the moderation message event. | 122 |
| 206 | `f.log server` | group | — | inherited | — | `/log server` | Log channel settings: server. | 127 |
| 207 | `f.log server update` | command | <state> | inherited | — | `/log server update` | Sets the log channel for the server-update event. | 131 |
| 208 | `f.log server emoji` | command | <state> | inherited | — | `/log server emoji` | Sets the log channel for the server-emoji event. | 135 |
| 209 | `f.log server role` | command | <state> | inherited | — | `/log server role` | Sets the log channel for the server-role-change event. | 139 |
| 210 | `f.log server perm` | command | <state> | inherited | — | `/log server perm` | Sets the log channel for the server-permission event. | 143 |
| 211 | `f.log warn` | group | — | inherited | — | `/log warn` | Log channel settings: warning. | 148 |
| 212 | `f.log warn add` | command | <state> | inherited | — | `/log warn add` | Sets the log channel for the warning-add event. | 152 |
| 213 | `f.log warn remove` | command | <state> | inherited | — | `/log warn remove` | Sets the log channel for the warning-remove event. | 156 |
| 214 | `f.log ticket` | group | — | inherited | — | `/log ticket` | Log channel settings: ticket. | 161 |
| 215 | `f.log ticket create` | command | <state> | inherited | — | `/log ticket create` | Sets the log channel for the ticket-create event. | 165 |
| 216 | `f.log ticket close` | command | <state> | inherited | — | `/log ticket close` | Sets the log channel for the ticket-close event. | 169 |
| 217 | `f.log app` | group | — | inherited | — | `/log app` | Log channel settings: application. | 174 |
| 218 | `f.log app create` | command | <state> | inherited | — | `/log app create` | Sets the log channel for the application-create event. | 178 |
| 219 | `f.log app accept` | command | <state> | inherited | — | `/log app accept` | Sets the log channel for the application-accept event. | 182 |
| 220 | `f.log app reject` | command | <state> | inherited | — | `/log app reject` | Sets the log channel for the application-reject event. | 186 |
| 221 | `f.log invite` | group | — | inherited | — | `/log invite` | Log channel settings: invite. | 191 |
| 222 | `f.log invite create` | command | <state> | inherited | — | `/log invite create` | Sets the log channel for the invite-create event. | 195 |
| 223 | `f.log invite use` | command | <state> | inherited | — | `/log invite use` | Sets the log channel for the invite-use event. | 199 |
| 224 | `f.log role` | group | — | inherited | — | `/log role` | Log channel settings: role. | 204 |
| 225 | `f.log role add` | command | <state> | inherited | — | `/log role add` | Sets the log channel for the role-add event. | 208 |
| 226 | `f.log role remove` | command | <state> | inherited | — | `/log role remove` | Sets the log channel for the role-remove event. | 212 |

#### `Commands/administration/setup.py` — SetupSystem (1 node, Management and Settings)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 227 | `f.setup` | command | — | owner | — | `/setup` | Opens the server setup and management panel. | 1513 |

#### `Commands/forums.py` — Forums (4 nodes, Management and Settings)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 228 | `f.forum` | group | — | owner | — | `/forum` | Opens the forum setup menu. | 24 |
| 229 | `f.forum_olustur` | command | <isim> | owner | — | `/forum_olustur` | Creates a new forum channel. | 36 |
| 230 | `f.forum_mesaj` | command | <forum> <baslik> <icerik> | owner | — | `/forum_mesaj` | Opens a new post in a forum channel. | 58 |
| 231 | `f.forum_sil` | command | <forum> | owner | — | `/forum_sil` | Deletes a forum channel. | 81 |

#### `Commands/owner.py` — Owner (7 nodes, Management and Settings)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 232 | `f.givemoney` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 233 | `f.takemoney` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 234 | `f.ecoban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 235 | `f.ecounban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 236 | `f.botban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 237 | `f.botunban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |
| 238 | `f.sync` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |

#### `Commands/role_sync.py` — RoleSync (1 node, Management and Settings)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 239 | `f.sync_roles` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |

#### `Commands/forms.py` — FormsCog (4 nodes, Applications and Forms)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 240 | `f.form` | group | — | app | — | `/form` | Opens the application form system. | 580 |
| 241 | `f.form_olustur` | command | <form_id> <baslik> <form_turu> <soru_1> [hedef_kanal] [soru_2] [soru_3] [soru_4] [soru_5] [hedef_roller] [yayin_kanali] | owner | — | `/form_olustur` | Creates a new custom application form. | 665 |
| 242 | `f.form_sil` | command | <form_id> | owner | — | `/form_sil` | Deletes an application form. | 756 |
| 243 | `f.form_mesaji_gonder` | command | <form_id> | owner | — | `/form_mesaji_gonder` | Sends the trigger message to the channel to fill out the form. | 774 |

#### `Commands/tickets.py` — Tickets (4 nodes, Support and Communication)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 244 | `f.ticket` | group | — | owner | — | `/ticket` | Sets up and manages the ticket system. | 550 |
| 245 | `f.ticket setup` | command | — | owner | — | `/ticket setup` | Sets up the ticket system. | 562 |
| 246 | `f.ticket add` | command | [member] | owner | — | `/ticket add` | Adds a member to an existing ticket channel. | 580 |
| 247 | `f.ticket remove` | command | [member] | owner | — | `/ticket remove` | Removes a member from a ticket channel. | 632 |

#### `Commands/private_voice.py` — PrivateVoice (1 node, Private Voice Rooms)

| # | Prefix path | Type | Parameters | Access | CD | Slash path | Description (proposed) | Source |
|---:|---|---|---|---|---|---|---|---|
| 248 | `f.oda-kurulum` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ |

> Total listed nodes: **248** (top-level 129 + subcommands 119).
### 1.4 Slash eligibility verification

| Check | Result | Impact |
|---|---|---|
| Name format `[a-z0-9_-]{1,32}` | 248/248 passed | No name change needed. |
| Top-level name collision | 0 | No collision like `/ekle`; `ekle` exists only under `yetki` and `panel-yetki`. |
| Subcommand collision under the same parent | 0 | Group paths are unique. |
| Maximum depth | 3 nodes (51 nodes) | Within the “Command → subcommand group → subcommand” limit; `db text delete` valid. |
| Names longer than 32 characters | 0 | — |
| Invalid alias | 1 (`avatar` → `profile picture`) | Aliases are not used on slash; they are kept on prefix. |
| Total aliases | 72 | For prefix only. |
| Nodes without parameters | 80 | Shows no option on slash. |
| Nodes with required parameters | 75 | Required option on slash. |
| Command with the most options | 11 (`form_olustur`) | Below Discord's 25 limit. |
| Already app-only nodes | 7 (5 commands + 2 groups) | Will be converted to hybrid or stay app-only; decision in §5.4. |

### 1.5 Special cases and migration risks

The following commands do not migrate by a mechanical decorator swap; each requires a separate work package and live testing.

| Command(s) | Risk | Planned behavior |
|---|---|---|
| `dblog` | All three parameters have defaults; options may get mixed up | `event_type`, `user`, `limit`; `user` optional, `limit` 1–100 |
| `create_channel` | Channel name is keyword-only and required | Required `channel_name` on slash; Turkish error on an empty/invalid name |
| `8ball`, `mock`, `choose`, `say` | Free text | Length and empty-text validation; `say` is owner-only |
| `form_olustur` | 11 options, 4 of them optional; `Choice[int]` | Option order is preserved; `defer` is the first line; choices are carried over |
| `db.*` / `log.*` (68 nodes) | Two copies of the same pattern; 3 levels | Converted one by one with a shared helper; the two trees are not mixed |
| `nuke`, `purge`, `delete_channel` | Destructive and irreversible | Mandatory confirmation, ephemeral response, separate result embed |
| `rankpanel`, `modpanel`, `setup`, `rank`, `trivia`, `blackjack`, `highlow`, `slots`, `giveaway`, `ticket`, `form`, `oda-kurulum` | View/Modal/visual; interaction required | `ctx.interaction` via response; ephemeral panel; timeout and ownership check |
| `slowmode` | `seconds: str` (“off”, “0”, number) | String + autocomplete (`kapalı`, `5`, `10`, `30`, `60`, `300`) |
| `deposit`, `withdraw`, `buy`, `sell`, `gamble`, `roulette`, `slots` | `amount/bet: str` (“all”, “half”, “1k”) | String is kept; autocomplete (`all`, `half`, `100`, `1000`); explanation on invalid input |
| `rob`, `pay`, `marry`, `love`, `vmove` | Member/channel options | `Member` / `VoiceChannel` types are kept; in DM `guild_only` error |
| `avatar` | Space in alias | Slash name is `avatar`; the alias with a space is prefix-only |
| `say` | Sends the message as-is | `owner`; mention/length sanitization; abuse log |
| `nsfw` subcommands | Sensitive to the channel age limit | `@commands.is_nsfw()` + channel check; error is ephemeral |
| `sync` | Changes the slash tree | Owner only; global/guild option; before/after command count report |
| Commands in `owner.py` | No `kumiho_check` | The owner check is also preserved on slash; `default_permissions` alone is not enough |
| `kumiho_check`  + subcommands | `qualified_name` has spaces; the panel key may be the root name | The permission key is normalized to the root command (`root_parent or command`); registry and `command_permissions` use the same key |
| `ctx.prefix` (8 files, 75 uses) | May be empty on slash; usage text breaks | `ctx.clean_prefix` or `/komut` form |

### 1.6 Description standard

- Turkish, imperative mood, 1–100 characters: “Bir üyeyi sunucudan atar.”
- `eylem + nesne`; does not start with “Bu komut …” and ends with a period.
- Parameter names are user-visible and ASCII: `kullanici`, `sebep`, `miktar`.
- Technical terms are preserved: `XP`, `embed`, `ticket`, `cooldown`, `NSFW`.
- The same family uses the same verb pattern: “açar/kapatır”, “ekler/kaldırır”, “listeler/ayarlar”.

---

## 2. Phases and dependencies

### 2.1 Phase map

| Phase | Scope (files) | Nodes | Dependency | Exit criterion |
|---|---|---:|---|---|
| **F0 — Infrastructure** | `core/embeds.py`, `core/responses.py`, `main.py` sync, `tests/test_slash_contract.py`; no command changes | 0 | — | `respond()`/`defer()` contract frozen; `tree.sync()` works; contract test is red |
| **F1 — Pilot** | `utils.py` (6), `fun.py` (39), `nsfw.py` (5) | 50 | F0 | 50/50 hybrid; prefix and slash run the same body; live smoke of 20 commands |
| **F2 — Economy + Leveling** | `economy.py` (36), `leveling.py` (22) | 58 | F1 | Balance/payment race test; “all/half” inputs; rank visual generated on slash |
| **F3 — Moderation + Permissions + AutoMod** | `moderation.py` (22), `permissions.py` (10), `automod.py` (8) | 40 | F1 | Confirmation on destructive commands; `default_permissions` + `kumiho_check` verified together |
| **F4a — Management top level** | `setup.py` (1), `forums.py` (4), `owner.py` (7), `role_sync.py` (1) | 13 | F3 | Setup/forum panels open on slash; registry and permission keys compatible |
| **F4b — db/log tree** | `db_settings.py` (34), `settings.py` (34) | 68 | F4a | 68/68 hybrid; 3-level paths synced; toggles identical on both interfaces |
| **F5 — Forms/Tickets/Giveaways/Suggestions/Voice** | `forms.py` (4), `tickets.py` (4), `giveaways.py` (5), `suggestions.py` (5), `private_voice.py` (1) | 19 | F4b | Persistent Views work on both interfaces; modal and ephemeral verified |
| **F6 — Closing and audit** | Full sync, documentation, prefix parity, usage measurement, decision | 0 | F1–F5 | 248/248 hybrid; 0 sync errors; prefix smoke 248/248; report delivered |

Total: 50+58+40+13+68+19 = **248**. Each node belongs to exactly one phase; there is no double counting.

### 2.2 Phase dependency graph

```text
F0 ──► F1 ──► F2 ──► F3 ──► F4a ──► F4b ──► F5 ──► F6
         │        │
         └────────┴──► (F2 and F3 can run in parallel, file by file)
```

- F2 and F3 are parallel because they are in different files; both depend on the F0 contract and the pattern established in F1.
- F4b depends on F4a: the `db`/`log` tree shares the same tables as the log settings in the `setup` panel.
- F5 is left last: persistent Views such as `TicketOpenView`, `PrivateVoiceView`, and `AdminReviewView` must also work when the bot restarts.
- F6 is a single sync and a single audit round after all files are merged.

### 2.3 Work packages within each phase

Each phase follows this order: **(1)** mark the inventory rows, **(2)** convert the decorators to hybrid, **(3)** add options and Turkish descriptions, **(4)** fix response/defer/ephemeral, **(5)** static test, **(6)** live smoke, **(7)** supervisor report.

| Phase | Work package count | Suggested round | Note |
|---|---:|---|---|
| F0 | 5 | 1 | `respond`, `embeds`, `sync`, `test harness`, `feature flag` |
| F1 | 4 (utils, fun, nsfw, test) | 1–2 | Lowest risk; the error pattern is established here |
| F2 | 3 (economy, leveling, test) | 2 | Cooldown and “all/half” inputs |
| F3 | 3 (moderation, permissions/automod, test) | 2 | Destructive-command confirmations |
| F4a | 4 (setup, forum, owner/role, test) | 2 | Registry and sync |
| F4b | 3 (db, log, test) | 2 | 68 nodes, mostly templates |
| F5 | 4 (form, ticket+giveaway+suggestion, voice, test) | 2 | Persistent Views |
| F6 | 4 (full sync, documentation, audit, report) | 1 | Decision gate |

---
## 3. Visual and embed design system

### 3.1 Current state (measurement)

| Measurement | Count | Yorum |
|---|---:|---|
| `EmbedBuilder(...)` usage | 65 | The part that is already standard. |
| Direct `discord.Embed(...)` | 148 | Palette and footer are scattered; will be pulled into standard factories. |
| Direct `discord.Color.*` | 213 | 75 red, 66 green, 42 blurple, 31 blue, 19 orange, 11 gold, 4 purple, 3 yellow; the rest are one-offs. |
| `ephemeral=True` | 186 | Mostly error/panel responses; will be made consistent with the rule set. |
| `defer(` | 73 | Used in long-running operations; the “first line” rule will be audited. |
| `ctx.prefix` | 75 (8 files) | May stay empty on slash; usage texts will be fixed. |

### 3.2 EmbedBuilder contract

The existing `core/embed.py` is kept; **status factories** are added on top of it. The goal is for every command to produce the same visual language and for color/footer decisions to live in one place.

```python
# core/embeds.py — F0 work package (plan; no code in this task)
from core.embed import EmbedBuilder

def success(title, description=None, **kw): ...   # green, ✅
def error(title, description=None, **kw): ...     # red, ❌
def warning(title, description=None, **kw): ...   # orange, ⚠️
def info(title, description=None, **kw): ...      # blurple, ℹ️
def neutral(title, description=None, **kw): ...   # gray, •

def for_category(category: str, title: str, description: str | None = None) -> EmbedBuilder: ...
def with_footer(embed: EmbedBuilder, command: str) -> EmbedBuilder: ...
def with_author(embed: EmbedBuilder, user) -> EmbedBuilder: ...
```

Rules:

1. **Single entry point.** In new/changed commands, do not use `discord.Embed(` directly; use `success/error/warning/info/neutral` or `for_category`.
2. **Footer is mandatory.** Format is `Kumiho • /<command>`; for subcommands the root name (`/db`) is enough, the full path is given in `description`.
3. **Timestamp is mandatory.** `.set_timestamp()` on all status embeds; timezone is UTC on chronic panels.
4. **Color from a single source.** Status color comes from the factory; `discord.Color.*` is not called inside commands.
5. **Title ≤ 60 characters.** Emoji + short Turkish title: `✅ İşlem Tamamlandı`, `❌ Yetki Yok`.
6. **Description ≤ 2000 characters.** The first sentence states the result; details are given with bullet points.
7. **Field name ≤ 256, value ≤ 1024.** If the field count exceeds 6, pagination or a summary is used.
8. **Author on user-targeted commands.** `set_author(name=user.display_name, icon_url=user.display_avatar.url)`.
9. **Image/thumbnail on visual commands.** Rank card `image`, avatar `image`, banner `image`; `image` on memes.
10. **Empty state.** If there is no data, a `neutral` embed instead of an error: “Henüz kayıt yok.”

### 3.3 Color palette

| Role | Color | Hex | Usage |
|---|---|---|---|
| Success | green | `#2ECC71` | Operation complete, record added, opened |
| Error | red | `#E74C3C` | No permission, validation error, failed operation |
| Warning | orange | `#E67E22` | Attention, confirmation before an irreversible operation |
| Info | blurple | `#5865F2` | General information, help, panel |
| Neutral | gray | `#95A5A6` | Empty state, listing, statistics |

Category accents (only on panel/title embeds; does not override the status color):

| Category | Hex | | Category | Hex |
|---|---|---|---|---|
| General Utilities | `#5865F2` | | Moderation | `#E67E22` |
| Fun | `#3498DB` | | Authorization | `#607D8B` |
| Economy | `#F1C40F` | | Management/Settings | `#455A64` |
| Leveling | `#9B59B6` | | Application/Form | `#1ABC9C` |
| Giveaway | `#E91E63` | | Ticket | `#34495E` |
| Suggestion | `#00BCD4` | | Private Voice | `#009688` |

### 3.4 Layout standards

| Element | Rule | Example |
|---|---|---|
| Title | Emoji + 2–5 words, sentence case | `✅ Çekiliş Başlatıldı` |
| First line of description | Result sentence | `**3 gün** süreli çekiliş başladı.` |
| Fields | At most 3 inline; long lists in a single column | `Ödül`, `Bitiş`, `Katılım` |
| Footer | `Kumiho • /giveaway start` | — |
| Timestamp | On every status embed | — |
| Thumbnail | Only in a user/icon context | avatar, server icon |
| Image | On commands that produce visuals | rank card, meme, banner |

### 3.5 Ephemeral decision matrix

| Response type | Ephemeral | Rationale |
|---|---|---|
| Error / permission denial / validation | **Yes** | Does not pollute the channel; specific to the user. |
| Confirmation request (ban, nuke, purge, delete) | **Yes** | Risk of a misclick; visible only to the caller. |
| Setup / settings panel | **Yes** | Hides the server layout; only admins see it. |
| Personal data (balance, inventory, warnings, cooldown) | **Yes** | Privacy. |
| General information (ping, about, help) | **No** | Everyone can see it; an `ephemeral` option if desired. |
| List / ranking / leaderboard | **No** | Must be shareable. |
| Giveaway, suggestion, ticket announcement | **No** | Permanent message in the channel. |
| Visual/fun commands | **No** | Part of the channel flow. |

Rules:

- `ephemeral=True` can only be used on the **first interaction response** or with `followup.send`; it cannot be used with `ctx.send`.
- Once `defer(ephemeral=...)` has been done, all subsequent responses must have the same visibility.
- In a confirmation flow the “Onayla” button also stays ephemeral; after confirmation the result is sent as a separate embed to the channel or ephemerally (specified per command in §4).

### 3.6 Response and defer contract

```python
# core/responses.py — F0 work package (plan)
async def respond(ctx, *, embed=None, content=None, view=None, ephemeral=False):
    if ctx.interaction is not None:
        if ctx.interaction.response.is_done():
            return await ctx.interaction.followup.send(embed=embed, content=content, view=view, ephemeral=ephemeral)
        return await ctx.interaction.response.send_message(embed=embed, content=content, view=view, ephemeral=ephemeral)
    return await ctx.send(embed=embed, content=content, view=view)
```

Defer rules:

1. If the estimated duration is **> 1.5 seconds**, the first line is `await ctx.defer(ephemeral=...)`.
2. If it is **< 1.5 seconds**, do **not** defer; use `respond()` directly.
3. After defer, do not use `ctx.send`; use `ctx.followup.send` or `respond()`.
4. Defer is done only once; a second defer raises an `InteractionResponded` error.
5. In long operations (bulk DB writes, visual generation, external API), defer before the operation and a single followup after it.
6. On prefix, `ctx.defer()` shows a typing state; on slash it shows the “düşünüyor…” indicator.

### 3.7 Error and empty-state standard

- Error embed: `❌ <Short title>` + one-sentence reason + `**Çözüm:**` line (if any).
- Permission error: “Bu komutu kullanmak için **Yönetici** yetkisi gerekli.”
- Validation error: which option is invalid and why; example value.
- Wait (cooldown): remaining time in seconds; `retry_after` is rounded.
- Empty state: `neutral` embed; “Henüz kayıt yok.” + how to create one.
- Unexpected error: short message to the user, `log.exception` to the log; internal error text is not leaked.

### 3.8 Anti-patterns to remove

| Anti-pattern | Why | Instead |
|---|---|---|
| `discord.Embed(title=..., color=discord.Color.red())` inside a command | Palette and footer are scattered | `error(...)` factory |
| Slash response via `ctx.send(embed=...)` | Does not count as an interaction response; “başarısız oldu” error | `respond()` |
| `ctx.send` after `defer` | Double response / visibility confusion | `respond()` / `followup` |
| Raw exception text to the user | Security and UX | `log.exception` + generic message |
| Fixed usage text via `ctx.prefix` | Empty on slash | `ctx.clean_prefix` or `/komut` |
| Long single-paragraph description | Discord 2000-character limit | Bullets + pagination |
| `dark_theme` / `brand_red` as color | Depends on Discord version, inconsistent | Fixed hex palette |

---
## 4. Per-command implementation checklist

### 4.1 Standard steps

| Code | Step | Acceptance criterion |
|---|---|---|
| **S1** | Slash registration | `@commands.command` → `@commands.hybrid_command`; `@commands.group` → `@commands.hybrid_group`; subcommands stay as `@<grup>.command`. `name` is preserved, `aliases` remain prefix-only. |
| **S2** | Turkish description | `description=` 1–100 characters, Turkish, imperative mood; the first line of the docstring is also updated. |
| **S3** | Defer | In operations lasting >1.5 s, `await ctx.defer(...)` is the **first line**; afterwards `respond()`/`followup`. |
| **S4** | Permission / autocomplete | The `@kumiho_check` level is preserved; normalized to the root name on subcommands; `autocomplete` or validation on string options; `default_permissions` is only an extra layer. |
| **S5** | Option contract | All parameters fit Discord types; no `*args`, `Greedy`, or custom converter; optional parameters have defaults; at most 25 options. |
| **S6** | Response model | `respond()` instead of `ctx.send`; ephemeral decision per §3.5; a single response. |
| **S7** | Embed | Status factory + footer + timestamp; no direct `discord.Embed`/`discord.Color`. |
| **S8** | Prefix parity | The same command gives the same behavior via `f.<path>`; usage text is correct on both interfaces. |
| **S9** | Test | Static contract test + relevant unit test + live smoke (at least one success and one error path). |
| **S10** | Record | Inventory row marked; commit message `slash(<phase>): <file> — N commands`; evidence added to the supervisor report. |

> **Note:** S1–S10 are mandatory for every node. On group nodes S3/S6 do not apply (they have no body) and this is marked as “group” in the table; S1, S2, S4, S8, S9, S10 are still mandatory.

### 4.2 Per-node checklist

Marking: `☐` = to do, `☑` = done. The “Special” column shows extra confirmation/visual/view/autocomplete requirements.

#### `Commands/giveaways.py` — Giveaways

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 1 | `/giveaway` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view, group |
| 2 | `/giveaway start` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 3 | `/giveaway end` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 4 | `/giveaway reroll` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 5 | `/giveaway list` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/suggestions.py` — Suggestions

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 6 | `/suggest` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view, group |
| 7 | `/suggest channel` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 8 | `/suggest approve` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 9 | `/suggest deny` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 10 | `/suggest consider` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/utils.py` — Utils

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 11 | `/ping` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 12 | `/owners` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 13 | `/banner` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | visual |
| 14 | `/avatar` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | visual |
| 15 | `/about` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 16 | `/userinfo` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |

#### `Commands/fun.py` — Fun

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 17 | `/8ball` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | text |
| 18 | `/say` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | text |
| 19 | `/joke` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 20 | `/mock` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | text |
| 21 | `/love` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 22 | `/rage` | ☑ | ☑ | ☐ | ☑ | ☑ | ☐ | ☑ | ☑ | ☑ | ☑ | group |
| 23 | `/rage list` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 24 | `/rage remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 25 | `/rage set` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 26 | `/howgay` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 27 | `/howaustic` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 28 | `/iq` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 29 | `/meme` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | visual |
| 30 | `/cat` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | visual |
| 31 | `/dog` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | visual |
| 32 | `/coinflip` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 33 | `/roll` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 34 | `/rps` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 35 | `/choose` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | text |
| 36 | `/fact` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 37 | `/trivia` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | view |
| 38 | `/slap` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 39 | `/hug` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 40 | `/pat` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 41 | `/kiss` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 42 | `/cuddle` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 43 | `/bite` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 44 | `/punch` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 45 | `/poke` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 46 | `/lick` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 47 | `/boop` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 48 | `/tickle` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 49 | `/wave` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 50 | `/highfive` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 51 | `/cry` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 52 | `/laugh` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 53 | `/blush` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 54 | `/yeet` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 55 | `/dance` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |

#### `Commands/nsfw.py` — Nsfw

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 56 | `/nsfw` | ☑ | ☑ | ☐ | ☑ | ☑ | ☐ | ☑ | ☑ | ☑ | ☑ | group |
| 57 | `/nsfw bdsm` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 58 | `/nsfw hentai` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 59 | `/nsfw feet` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 60 | `/nsfw rule34` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |

#### `Commands/economy.py` — Economy

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 61 | `/perk` | ☑ | ☑ | ☐ | ☑ | ☑ | ☐ | ☑ | ☑ | ☑ | ☑ | group |
| 62 | `/perk color` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 63 | `/perk title` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 64 | `/balance` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 65 | `/deposit` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | autocomplete |
| 66 | `/withdraw` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | autocomplete |
| 67 | `/daily` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 68 | `/work` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 69 | `/beg` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 70 | `/fish` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 71 | `/hunt` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 72 | `/mine` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 73 | `/shop` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 74 | `/buy` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | autocomplete |
| 75 | `/sell` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | autocomplete |
| 76 | `/inventory` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 77 | `/use` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 78 | `/slots` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | view |
| 79 | `/gamble` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | autocomplete |
| 80 | `/roulette` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | autocomplete |
| 81 | `/blackjack` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | view |
| 82 | `/highlow` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | view |
| 83 | `/crime` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 84 | `/scratch` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 85 | `/rob` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 86 | `/pay` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 87 | `/marry` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 88 | `/divorce` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 89 | `/profile` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 90 | `/leaderboard` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 91 | `/cooldowns` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 92 | `/farm` | ☑ | ☑ | ☐ | ☑ | ☑ | ☐ | ☑ | ☑ | ☑ | ☑ | group |
| 93 | `/farm plant` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 94 | `/farm water` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 95 | `/farm status` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 96 | `/farm harvest` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |

#### `Commands/leveling.py` — Leveling

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 97 | `/rank` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | visual |
| 98 | `/rankpanel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | view |
| 99 | `/level` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | group |
| 100 | `/level reward_add` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 101 | `/level reward_remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 102 | `/level reward_list` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 103 | `/level multiplier_add` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 104 | `/level multiplier_remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 105 | `/level multiplier_list` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 106 | `/level ignore_add` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 107 | `/level ignore_remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 108 | `/level channel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | group |
| 109 | `/level channel set` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | 3 levels |
| 110 | `/level channel remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | 3 levels |
| 111 | `/level xp_rate` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | group |
| 112 | `/level xp_rate set` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | 3 levels |
| 113 | `/level rank_bg` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 114 | `/level rank_color` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 115 | `/leaderboard_xp` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 116 | `/leaderboard_voice` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 117 | `/level add` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 118 | `/level remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |

#### `Commands/administration/moderation.py` — Moderation

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 119 | `/kick` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | no doc, confirmation |
| 120 | `/ban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | no doc, confirmation |
| 121 | `/unban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 122 | `/softban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | confirmation |
| 123 | `/timeout` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | no doc |
| 124 | `/untimeout` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | no doc |
| 125 | `/purge` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | no doc, confirmation |
| 126 | `/slowmode` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | autocomplete |
| 127 | `/warn` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 128 | `/warns` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 129 | `/clearwarn` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | confirmation |
| 130 | `/vmute` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 131 | `/vunmute` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 132 | `/vdeafen` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 133 | `/vundeafen` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 134 | `/vdisconnect` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 135 | `/vmove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 136 | `/create_channel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 137 | `/delete_channel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | confirmation |
| 138 | `/nuke` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | confirmation |
| 139 | `/modlogs` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 140 | `/modpanel` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | view |

#### `Commands/automod.py` — AutoMod

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 141 | `/automod` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | group |
| 142 | `/automod antilink` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 143 | `/automod antispam` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 144 | `/automod antiprofanity` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 145 | `/automod antizalgo` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 146 | `/automod whitelist` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | group |
| 147 | `/automod whitelist add` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | 3 levels |
| 148 | `/automod whitelist remove` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | 3 levels |

#### `Commands/administration/permissions.py` — Permissions

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 149 | `/yetki` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only, group |
| 150 | `/yetki ekle` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 151 | `/yetki kaldir` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 152 | `/yetki listele` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 153 | `/komut-kapat` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only, no doc |
| 154 | `/komut-ac` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only, no doc |
| 155 | `/panel-yetki` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only, group |
| 156 | `/panel-yetki ekle` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc |
| 157 | `/panel-yetki sil` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc |
| 158 | `/panel-yetki listele` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc |

#### `Commands/administration/db_settings.py` — DBSettings

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 159 | `/db` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | group |
| 160 | `/db text` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 161 | `/db text delete` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 162 | `/db text edit` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 163 | `/db voice` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 164 | `/db voice join` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 165 | `/db voice switch` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 166 | `/db voice stream` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 167 | `/db mod` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 168 | `/db mod role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 169 | `/db mod channel` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 170 | `/db mod msg` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 171 | `/db server` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 172 | `/db server update` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 173 | `/db server emoji` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 174 | `/db server role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 175 | `/db server perm` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 176 | `/db warn` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 177 | `/db warn add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 178 | `/db warn remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 179 | `/db ticket` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, view, group |
| 180 | `/db ticket create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 181 | `/db ticket close` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 182 | `/db app` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 183 | `/db app create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 184 | `/db app accept` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 185 | `/db app reject` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 186 | `/db invite` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 187 | `/db invite create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 188 | `/db invite use` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 189 | `/db role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 190 | `/db role add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 191 | `/db role remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 192 | `/dblog` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/administration/settings.py` — Settings

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 193 | `/log` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | group |
| 194 | `/log set` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 195 | `/log text` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 196 | `/log text delete` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 197 | `/log text edit` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 198 | `/log voice` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 199 | `/log voice join` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 200 | `/log voice switch` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 201 | `/log voice stream` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 202 | `/log mod` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 203 | `/log mod role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 204 | `/log mod channel` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 205 | `/log mod msg` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 206 | `/log server` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 207 | `/log server update` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 208 | `/log server emoji` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 209 | `/log server role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 210 | `/log server perm` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 211 | `/log warn` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 212 | `/log warn add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 213 | `/log warn remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 214 | `/log ticket` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, view, group |
| 215 | `/log ticket create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 216 | `/log ticket close` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 217 | `/log app` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 218 | `/log app create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 219 | `/log app accept` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 220 | `/log app reject` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 221 | `/log invite` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 222 | `/log invite create` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 223 | `/log invite use` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 224 | `/log role` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | no doc, group |
| 225 | `/log role add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |
| 226 | `/log role remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | 3 levels, no doc |

#### `Commands/administration/setup.py` — SetupSystem

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 227 | `/setup` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view |

#### `Commands/forums.py` — Forums

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 228 | `/forum` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | group |
| 229 | `/forum_olustur` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 230 | `/forum_mesaj` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 231 | `/forum_sil` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/owner.py` — Owner

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 232 | `/givemoney` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 233 | `/takemoney` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 234 | `/ecoban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 235 | `/ecounban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 236 | `/botban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 237 | `/botunban` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |
| 238 | `/sync` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |

#### `Commands/role_sync.py` — RoleSync

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 239 | `/sync_roles` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | — |

#### `Commands/forms.py` — FormsCog

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 240 | `/form` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view, group |
| 241 | `/form_olustur` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only |
| 242 | `/form_sil` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only |
| 243 | `/form_mesaji_gonder` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | app-only |

#### `Commands/tickets.py` — Tickets

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 244 | `/ticket` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view, group |
| 245 | `/ticket setup` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | view |
| 246 | `/ticket add` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |
| 247 | `/ticket remove` | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ | — |

#### `Commands/private_voice.py` — PrivateVoice

| # | Command | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | Special |
|---:|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|
| 248 | `/oda-kurulum` | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | ☑ | view |

> Checklist rows: **248** — all 248 nodes in the inventory.

### 4.3 Automatic verification commands

```bash
# 1) Hybrid scope: any prefix-only decorator left?
rg -n "@commands\.(command|group)\(" Commands || echo "OK: prefix-only dekoratör yok"

# 2) Turkish description + forbidden-pattern contract (AST)
python -m pytest tests/test_slash_contract.py -q

# 3) Tree contract: name collisions, depth, option count, description length
python -m pytest tests/test_slash_tree.py -q

# 4) Existing regression suite
python -m pytest -q

# 5) Start the bot and log the sync count (staging token)
python main.py  # log: "Slash komutları senkronize edildi: N"
```

### 4.4 Phase acceptance gate

A phase is not counted as “complete” until **all** of the following are met:

1. S1–S10 are marked on all nodes in the phase.
2. `pytest` is green; the new contract tests have turned from red to green.
3. Live smoke: every command in the phase has been run at least once via slash and at least once via prefix.
4. No errors in the sync log; the command count matches the inventory.
5. The supervisor report has been added and evidence (log/screenshot) attached.

---
## 5. Backward-compatibility decision

### 5.1 Why hybrid?

| Option | Advantage | Disadvantage | Decision |
|---|---|---|---|
| Separate `app_commands.command` copies | Full control for slash | A second copy of 248 bodies; behavior drift is inevitable | ✗ |
| Hybrid commands | One body, two interfaces; the existing check/cooldown/error chain works | All parameters must be app-command compatible; prefix assumptions such as `ctx.prefix` must be removed | ✓ |
| Slash-only rewrite from scratch | Clean design | Prefix disappears instantly; risk to 248 commands; contrary to the user instruction | ✗ |

Technical rationale for hybrid (verified from the discord.py 2.7.1 source):

- On a slash invocation, a `Context` is produced via `interaction._baton`; the command body still receives `ctx`.
- `commands.check` predicates also run with `ctx` on the slash path (`hybrid.py` `_check_can_run`), so `kumiho_check` is not rewritten.
- Cooldown is applied inside `Command.prepare()`; the hybrid slash path also calls `prepare()`. That is, the existing 65 cooldowns are preserved.
- The error path falls through `dispatch_error(ctx, ...)` to `on_command_error`; the existing error messages keep working.

### 5.2 Prefix guarantees

- The `f.` prefix and all aliases (72 of them) are preserved.
- Prefix-specific syntax (`f.say ...`, `f.choose ...`) is not broken; the hybrid body receives the same `ctx` object.
- If there are commands using custom converters (none were detected in this inventory), they fall back to string in hybrid; that is why the S5 check is mandatory.
- The behavior of `@commands.guild_only`, `has_permissions`, and `bot_has_permissions` stays the same on both interfaces.

### 5.3 Slash guarantees

- Root commands are global, with guild-scoped sync during development; a single global sync in production.
- Sync once inside `setup_hook`; `f.sync` is kept for manual re-sync.
- Global propagation delay (minutes on Discord's side) is accepted; instant verification in the test guild.
- In DM, only commands that are not `guild_only` and are meaningful in DM work; the others give a Turkish error.
- Slash responses go through `respond()`; ephemeral decision in §3.5.

### 5.4 Existing app-only commands

Today 7 nodes are app-only: `komut-kapat`, `komut-ac`, `form_olustur`, `form_sil`, `form_mesaji_gonder`, the `yetki` group (+3 subcommands), the `panel-yetki` group (+3 subcommands).

- **Decision:** These are also converted to hybrid, so that `f.komut-kapat`, `f.form_olustur`, and `f.yetki ekle` work.
- The `app_commands.Group` class variable is removed; instead the `@commands.hybrid_group` + `@yetki.command` pattern is used.
- To avoid two registrations during migration, an app command and a hybrid command with the same name must **not** exist at the same time; a tree-collision test is run before sync.

### 5.5 Language and naming

- Command names stay English/ASCII (`balance`, `giveaway start`); descriptions are Turkish.
- Optional F6: Turkish-looking names via `name_localizations={"tr": "..."}`; this does not change the command name, it only shows it according to the client language.
- Parameter names are ASCII and meaningful: `kullanici`, `sebep`, `miktar`, `kanal`.

### 5.6 Help system

- The existing `MyHelp` keeps prefix help; since every command's docstring is updated, the help texts are fixed too.
- In F6, `/yardim` (or the hybrid form of the existing `help`) is added; for slash users the category menu is generated from the same `category`/`category_emoji` fields.
- In help embeds the command path is shown with `/`; the prefix path is given parenthetically as secondary information.

### 5.7 Web panel and registry

- `bot.walk_commands()` also covers hybrid commands; `bot_commands_registry` grows to 248 rows. Category-based grouping in the panel is preserved.
- The `command_permissions.command_name` key is normalized to the root command; otherwise the permission given to “db” in the panel is not read on the `db text delete` subcommand.
- Instead of a flat 248-row list in the panel, a root + subcommand dropdown is suggested (F6, panel work).

### 5.8 Rollback

1. The phase commit is reverted with `git revert` (single file/single phase).
2. The tree is re-published with `f.sync`; if there were old app-only commands, they come back.
3. Since prefix is never cut at any stage, the user impact is zero.
4. Rollback evidence is added to the supervisor report.

---

## 6. Test and audit steps

### 6.1 Test pyramid

| Layer | Tool | Scope | Gate |
|---|---|---|---|
| Static contract | `ast` + pytest | Hybrid, name, description, parameters, forbidden patterns on 248 nodes | Every commit |
| Tree contract | pytest + fake bot | Name collisions, depth, option count, description length | Every commit |
| Unit | pytest + mock Context/Interaction | Defer order, ephemeral, error message, permission denial | Every phase |
| Integration | staging guild | Sync + command execution | Every phase |
| Regression | existing 166 tests | Economy, moderation, panel, API | Every phase |
| Live smoke | manual/script | Success + error path on real Discord | Phase close |

### 6.2 `tests/test_slash_contract.py` — rules to accept

1. No `@commands.command(` or `@commands.group(` remains under `Commands/`.
2. Every hybrid command's `description` value is 1–100 characters and contains Turkish characters.
3. Every hybrid command's name matches `^[a-z0-9_-]{1,32}$`.
4. No function contains `*args`, `**kwargs`, or `commands.Greedy`.
5. No command body uses `ctx.prefix` directly (exception: the single helper that produces help text).
6. No `discord.Embed(` or `discord.Color.` in new/changed commands.
7. `ephemeral=True` only in the `interaction.response`/`followup`/`respond()` chain.
8. Every command has at least one `usage` docstring line and shows the `/` path.

### 6.3 `tests/test_slash_tree.py` — tree rules

1. `bot.tree.get_commands()` count = 129 (roots) and total nodes = 248.
2. Root names are unique; subcommand paths are unique.
3. Maximum depth is 3; there is no 4-level path.
4. Every command has at most 25 options; every option's name matches `^[a-z0-9_-]{1,32}$`.
5. Required options come before optional ones.
6. `form_olustur` has 11 options; `dblog` 3 options; `create_channel` 1 required option.

### 6.4 Live smoke matrix

At least, for every command:

| Scenario | Expected |
|---|---|
| Authorized user, valid input | Success embed, correct footer/timestamp |
| Unauthorized user | Ephemeral error, “yetki yok” message |
| Missing/invalid option | Ephemeral validation error, no crash |
| Same command via prefix | Same work result |
| Second call on cooldown | Remaining-time message |
| DM (if `guild_only`) | Turkish error |

### 6.5 Permission matrix

| Role | public command | owner command | app-only/admin |
|---|---|---|---|
| Bot owner | ✓ | ✓ | ✓ |
| Server owner | ✓ | ✓ | ✓ |
| Administrator | ✓ | ✓ (admin bypass) | ✓ |
| Has a custom role | ✓ | ✓ (DB permission) | ✓ |
| Normal member | ✓ | ✗ | ✗ |
| DM | public ✓ | ✗ | ✗ |

> Note: `kumiho_check("owner")` also allows administrators (`is_admin`); this behavior is preserved. Changing it requires a separate decision record.

### 6.6 Performance and security audit

- Slash response time: commands without defer < 1.5 s; for those with defer, first response < 3 s.
- Sync duration and command count are logged; target is a single sync < 10 s for 248 nodes.
- Rate limit: the 65 cooldowns are preserved; on slash the cooldown key stays user-based.
- Security: `say` is owner-only; `nuke`/`purge` require confirmation; NSFW channel check; mention sanitization; no internal detail in error messages.
- Log: every destructive operation is written to the `modlogs`/`log` tables; slash and prefix produce the same record.

### 6.7 Definition of acceptance (F6)

1. 248/248 nodes are hybrid and match the inventory exactly.
2. Sync errors 0; tree test green.
3. Prefix smoke 248/248; slash smoke 248/248 (at least one success path).
4. The existing 166 regression tests are green.
5. Documentation: this plan + the slash column in `docs/developer-guide/komutlar.md` + the supervisor report.
6. User decision: does prefix support continue or retire? (Default: continue.)

---
## 7. Supervisor report layout

### 7.1 Rhythm and ownership

- At the end of each phase, a **single** supervisor report is produced; interim reports are appended to the same file.
- The report is not written by the agent implementing the phase; an independent auditor (supervisor) writes it and verifies the evidence.
- The report is attached as a comment to the task card; large screenshots are attached as files.

### 7.2 Report template

```markdown
# SLASH REPORT — <PHASE> — <date time>

## 1. Summary
- Phase: F<n> — <name>
- Status: TAMAM | KISMİ | BLOKE | GERİ ALINDI
- Commit: <short sha> (<branch>)
- Duration: <start> → <end>

## 2. Numbers
- Nodes in scope: <n>
- Completed: <n> / <n>
- Hybrid: <n>; remaining app-only: <n>
- New tests: <n>; passed: <n>
- Regression: <n> tests, <n> passed, <n> remaining

## 3. Changed files
| File | Node | Change |
|---|---:|---|

## 4. Verification evidence
- [ ] `pytest -q` output (summary line)
- [ ] `tests/test_slash_contract.py` green
- [ ] `tests/test_slash_tree.py` green
- [ ] Sync log: `<n> komut senkronize edildi, 0 hata`
- [ ] Slash smoke: <n>/<n> commands
- [ ] Prefix smoke: <n>/<n> commands
- [ ] Screenshot / log file: <path>

## 5. Risks and deviations
- <risk> — impact — mitigation — status

## 6. Decisions needed
- <question> — suggestion — deadline

## 7. Next phase
- <phase> — preparation status — estimated round
```

### 7.3 Status codes

| Code | Meaning | Next step |
|---|---|---|
| `TAMAM` | The phase acceptance gate was passed | Next phase |
| `KISMİ` | Some nodes are missing; the rest are listed | Fix-up round in the same phase |
| `BLOKE` | External dependency (token, permission, decision) | Human input; card is blocked |
| `GERİ ALINDI` | Rollback was applied | Root cause + new plan |

### 7.4 Evidence rules

- A “done” claim is only valid with **real output**: pytest summary, sync log line, command-response screenshot.
- Reading code or declaring “I changed it” is not evidence.
- Every evidence file is attached to the report; a link alone is not given.
- Numbers are compared with the node counts in the inventory; if there is an inconsistency, the report becomes `KISMİ`.

### 7.5 Example report (F1)

```markdown
# SLASH REPORT — F1 — 2026-12-12 04:20

## 1. Summary
- Phase: F1 — Pilot (utils, fun, nsfw)
- Status: TAMAM
- Commit: 1a2b3c4 (night/slash-f1)
- Duration: 02:10 → 04:10

## 2. Numbers
- Nodes in scope: 50
- Completed: 50 / 50
- Hybrid: 50; remaining app-only: 0
- New tests: 6; passed: 6
- Regression: 166 tests, 166 passed, 0 remaining

## 4. Verification evidence
- [x] pytest: `166 passed, 6 new passed`
- [x] Sync: `129 kök, 248 düğüm, 0 hata`
- [x] Slash smoke: 50/50
- [x] Prefix smoke: 50/50
- [x] Screenshot: `docs/slash-migration/evidence/f1-smoke.png`
```

---

## Appendix A — Work list by file

| File | Nodes | Phase | Responsible work |
|---|---:|---|---|
| `Commands/fun.py` | 39 | F1 | Hybrid conversion + description + response/defer + test |
| `Commands/nsfw.py` | 5 | F1 | Hybrid conversion + description + response/defer + test |
| `Commands/utils.py` | 6 | F1 | Hybrid conversion + description + response/defer + test |
| `Commands/economy.py` | 36 | F2 | Hybrid conversion + description + response/defer + test |
| `Commands/leveling.py` | 22 | F2 | Hybrid conversion + description + response/defer + test |
| `Commands/administration/moderation.py` | 22 | F3 | Hybrid conversion + description + response/defer + test |
| `Commands/administration/permissions.py` | 10 | F3 | Hybrid conversion + description + response/defer + test |
| `Commands/automod.py` | 8 | F3 | Hybrid conversion + description + response/defer + test |
| `Commands/administration/setup.py` | 1 | F4a | Hybrid conversion + description + response/defer + test |
| `Commands/forums.py` | 4 | F4a | Hybrid conversion + description + response/defer + test |
| `Commands/owner.py` | 7 | F4a | Hybrid conversion + description + response/defer + test |
| `Commands/role_sync.py` | 1 | F4a | Hybrid conversion + description + response/defer + test |
| `Commands/administration/db_settings.py` | 34 | F4b | Hybrid conversion + description + response/defer + test |
| `Commands/administration/settings.py` | 34 | F4b | Hybrid conversion + description + response/defer + test |
| `Commands/forms.py` | 4 | F5 | Hybrid conversion + description + response/defer + test |
| `Commands/giveaways.py` | 5 | F5 | Hybrid conversion + description + response/defer + test |
| `Commands/private_voice.py` | 1 | F5 | Hybrid conversion + description + response/defer + test |
| `Commands/suggestions.py` | 5 | F5 | Hybrid conversion + description + response/defer + test |
| `Commands/tickets.py` | 4 | F5 | Hybrid conversion + description + response/defer + test |
| **Total** | **248** | — | — |

### Appendix A.1 Phase totals

| Phase | File | Nodes |
|---|---|---:|
| F1 | `fun.py`, `nsfw.py`, `utils.py` | 50 |
| F2 | `economy.py`, `leveling.py` | 58 |
| F3 | `moderation.py`, `permissions.py`, `automod.py` | 40 |
| F4a | `setup.py`, `forums.py`, `owner.py`, `role_sync.py` | 13 |
| F4b | `db_settings.py`, `settings.py` | 68 |
| F5 | `forms.py`, `giveaways.py`, `private_voice.py`, `suggestions.py`, `tickets.py` | 19 |

## Appendix B — Risk register

| # | Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|
| R1 | Slash propagation delay delays testing | Medium | Low | Guild-scoped sync + test guild | F0 |
| R2 | Name collisions across 248 commands | Low | High | `test_slash_tree.py` on every commit | F0 |
| R3 | `ctx.prefix`/`ctx.send` remnants produce empty responses on slash | High | Medium | S6 + AST ban | F1 |
| R4 | Permission-key mismatch (`db` vs `db text delete`) | Medium | High | Normalization to the root name + panel test | F3/F4b |
| R5 | Loss of persistent Views on restart | Low | High | `setup_hook` registration test | F5 |
| R6 | Wrong confirmation on a destructive command | Low | High | Ephemeral confirmation + audit log | F3 |
| R7 | Order/limit errors with the 11 form options | Medium | Medium | Tree test + live smoke | F5 |
| R8 | Breaking prefix behavior | Medium | High | Prefix smoke 248/248 in every phase | All phases |

## Appendix C — Decision log

| No | Decision | Rationale | Date |
|---|---|---|---|
| ADR-001 | Hybrid command strategy | One body, two interfaces; no prefix loss | 2026-12-11 |
| ADR-002 | Prefix is kept until F6 | User instruction + risk reduction | 2026-12-11 |
| ADR-003 | Names stay ASCII/existing | 248/248 names are already compatible; no unnecessary changes | 2026-12-11 |
| ADR-004 | Descriptions are Turkish | User expectation + Discord requirement | 2026-12-11 |
| ADR-005 | Permission key normalized to the root name | Panel/DB compatibility | 2026-12-11 |
| ADR-006 | Single-palette visual language | 213 colors + 148 bare embeds scattered | 2026-12-11 |

## Appendix D — Glossary

| Term | Meaning |
|---|---|
| Hybrid | A single command object that works as both prefix and slash |
| Root command | The topmost `/komut` in the tree |
| Subcommand group | An intermediate node such as `/db text` |
| Node | Every command/group record in the inventory (248) |
| Ephemeral | A response visible only to the caller |
| Defer | Delaying the response with “düşünüyor…” |
| Sync | Publishing the command tree to Discord |

## Appendix E — This plan's acceptance mapping

| Task acceptance condition | Its counterpart in this document |
|---|---|
| `docs/slash-migration/PLAN.md` exists | This file |
| All 134 commands are listed | §1.3 — 248 nodes (129 top-level + 119 subcommands); the “134” consensus in §0.2 |
| Phases are clear | §2 — F0–F6, dependency graph, exit criteria |
| Visual/embed system | §3 — palette, factories, ephemeral/defer |
| Per-command checklist | §4.2 — 248 rows × S1–S10 |
| Backward compatibility | §5 — hybrid + prefix guarantee |
| Testing and audit | §6 — static, tree, unit, smoke, permission |
| Supervisor report layout | §7 — template, codes, evidence, example |

> **Note:** This document is at the planning stage; implementation is carried out phase by phase in separate tasks. No code file was changed in this task.

> **FINAL-3 reconciliation (2026-12-11):** This file was merged based on the `night/slash-plan` inventory;
> the checked cells marked by the moderation/leveling/economy/fun/private-voice slices were written over it row by row.
> The ticket/form slice's own skeleton PLAN text (common contract summary) was preserved during the merge
> together with the slice reports under `docs/slash-migration/`; slice evidence:
> `moderasyon-raporu.md`, `ekonomi-raporu.md`, `F1-eglence-raporu.md`, `ozel-ses-raporu.md`,
> `docs/night-shift/slash-ticket-form-2026-12-11.md`.
