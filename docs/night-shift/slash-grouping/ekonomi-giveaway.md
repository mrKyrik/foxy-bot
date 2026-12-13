# GRUP-2: Economy + Giveaway slash grouping proposal

Scope: `Commands/economy.py` (2702 lines) + `Commands/giveaways.py` (528 lines).
This document is **research/a proposal**; no product code was changed. The numbers were
counted from the decorators with AST (not estimated); line references belong to the
files in this branch.

**Context (why slots are needed):** The Discord global slash limit is 100; live is full
and 22 commands have overflowed into guild scope (`main.py:505-535` FINAL-3
overflow logic; live log summary `docs/night-shift/WALKTHROUGH.md` FINAL-3
record: "Global slash sync tamamlandı: 100 komut", "Guild slash sync …
22 komut"). Subcommands do **not** consume a top-level slot (the limit applies to the
number of top-level commands; group limits are separate — a group can have at most
25 subcommands). This area alone eats **31 top-level slots**;
the gain calculation is in §5.

> `econpanel` note: For the task text's "including econpanel", a repo-wide search was
> run — there is **no** command or View named `econpanel`/`economy_panel` in
> `Commands/*.py`. The economy has no panel pattern; the existing
> patterns are: an ephemeral info embed at the top-group root (`/perk`, `/farm`,
> see §4). A single mega-panel (modpanel-style) is not proposed — frequent work should
> not wait for a panel (task warning + §2 rationale).

## 1. Current inventory (counted from code)

Counting rule: aliases do not consume a slash slot (hybrid `aliases` affect only
the prefix path), so the **slot count is alias-free**. "Leaf"
= an independently callable command (a top-level hybrid_command or a group sub-
command). Group roots (`invoke_without_command=True`) are additionally callable
prefix paths; they are shown separately in the inventory table.

### 1a. `Commands/economy.py` — 28 top-level `hybrid_command`s + 2 groups (6 subcommands)

| # | Command | Line | Type | Note |
|---|-------|-------|-----|-----|
| 1 | `balance` (alias `bal`,`wallet`) | :582 | top | member param optional |
| 2 | `deposit` (alias `dep`) | :622 | top | amount autocomplete `_ac_amount` |
| 3 | `withdraw` (alias `with`) | :690 | top | amount autocomplete |
| 4 | `daily` | :754 | top | zero params, 24 h cooldown (:776 `now+86400`) |
| 5 | `work` | :791 | top | zero params, 30 min cooldown (:833 `now+1800`) |
| 6 | `beg` | :849 | top | zero params, `@commands.cooldown(1,30)` |
| 7 | `fish` | :875 | top | zero params, DB cooldown 120 s (:916) |
| 8 | `hunt` | :930 | top | zero params, DB cooldown 180 s (:971) |
| 9 | `mine` | :985 | top | zero params, DB cooldown 180 s (:1027) |
| 10 | `shop` (alias `store`) | :1047 | top | lists items |
| 11 | `buy` | :1073 | top | item autocomplete `_ac_shop_item` |
| 12 | `sell` | :1141 | top | item autocomplete `_ac_sell_item` |
| 13 | `inventory` (alias `inv`) | :1218 | top | member param optional |
| 14 | `use` | :1247 | top | item autocomplete `_ac_usable_item` |
| 15 | `slots` | :1320 | top | bet autocomplete, cd 5 s |
| 16 | `gamble` (alias `cfg`) | :1427 | top | choice choices + bet ac, cd 5 s |
| 17 | `roulette` | :1509 | top | guess+bet ac, cd 5 s |
| 18 | `blackjack` (alias `bj`) | :1589 | top | bet ac, cd 5 s |
| 19 | `highlow` (alias `hl`) | :1779 | top | bet ac, cd 5 s |
| 20 | `crime` | :1868 | top | zero params, cd 2700 s (45 min) |
| 21 | `scratch` | :1915 | top | zero params, cd 5 s; requires a `scratch_card` item |
| 22 | `rob` (alias `steal`) | :1950 | top | member param required, deco cd 10 s + DB 600 s (:2010) |
| 23 | `pay` (alias `give`) | :2083 | top | member+amount params, cd 5 s |
| 24 | `marry` | :2147 | top | member param; requires a `ring` item |
| 25 | `divorce` | :2255 | top | zero params, one-time state change |
| 26 | `profile` (alias `prof`) | :2292 | top | member param optional |
| 27 | `leaderboard` (alias `lb`,`richest`) | :2341 | top | zero params, cd 5 s |
| 28 | `cooldowns` (alias `cd`) | :2383 | top | zero params, cd 5 s |
| G1 | `perk` group (root :433) | — | group | root = info embed (ephemeral) |
| G1.1 | `perk color` | :453 | sub | requires the `chat_color` perk (50,000c) |
| G1.2 | `perk title` | :531 | sub | requires the `custom_title` perk (100,000c) |
| G2 | `farm` group (root :2423) | — | group | root = info embed (ephemeral) |
| G2.1 | `farm plant` | :2446 | sub | crop autocomplete `_ac_crop` |
| G2.2 | `farm water` | :2511 | sub | zero params |
| G2.3 | `farm status` | :2555 | sub | zero params |
| G2.4 | `farm harvest` | :2599 | sub | zero params |

Economy subtotal: **30 top-level slash slots** (28 commands + 2 groups),
**34 leaf commands** (28 + 6 subs), +2 group-root callable paths.

Also: the `on_message` listener (:393, master_crown check — not a command,
consumes no slot); the `EPHEMERAL_COMMANDS` set (:99-104) keeps personal
replies hidden and lists group paths as strings
(`"perk color"`, `"farm plant"` …) — if grouping changes, this must also be
updated (implementation note, §6).

### 1b. `Commands/giveaways.py` — 1 group (4 subcommands)

| # | Command | Line | Type | Note |
|---|-------|-------|-----|-----|
| G3 | `giveaway` group (alias `gway`,`cekilis`, root :154) | — | group | root = `GiveawaySetupView` panel embed (`Commands/administration/setup.py`, ephemeral) |
| G3.1 | `giveaway start` | :189 | sub | duration+prize params; `@kumiho_check('owner')` |
| G3.2 | `giveaway end` | :289 | sub | message_id autocomplete `_active_giveaway_autocomplete` (:523) |
| G3.3 | `giveaway reroll` | :338 | sub | message_id autocomplete `_history_giveaway_autocomplete` (:524) |
| G3.4 | `giveaway list` | :440 | sub | **no check** — the group root is owner-checked but this subcommand's decorator shows no `kumiho_check` (behavior note, §6) |

There is **no** participation command: entering a giveaway is via the 🎉 reaction (`:247` add,
`:104/:119` winner calculation) — so no slash slot is spent on a "join"
at all. The only public action is the reaction; the commands belong only to
the administrator (start/end/reroll owner, list unchecked).

Giveaway subtotal: **1 top-level slot**, **4 leaves**, +1 group root.

### 1c. Area totals

| Measure | Economy | Giveaway | Total |
|------|---------|----------|--------|
| Top-level slash slots | 30 | 1 | **31** |
| Leaf commands | 34 | 4 | **38** |
| Group roots (extra callable path) | 2 (perk, farm) | 1 (giveaway) | 3 |
| Total callable paths | 36 | 5 | 41 |

## 2. Usage frequency / priority classification

**Evidence boundary (important):** Command-usage statistics **do not exist** in the DB.
The `bot_commands_registry` table holds only `command_name, category,
description, default_access` and is deleted on every `on_ready` and
rewritten with `walk_commands()` output (`main.py:667-691`) —
there is no usage-count column. The web panel's command management is also fed
from this registry. So "is it accessible from the panel / how many times was it
used" proxies **cannot be used** in this area; the classification below
rests on proven structural proxies, and none of them invents a usage
count:

- **Cooldown length/rhythm** — proof of the repeat loop: `daily`
  86400 s (daily ritual), `work` 1800 s, `crime` 2700 s,
  `fish` 120 s / `hunt`+`mine` 180 s (short-cycle grind),
  `rob` DB 600 s. The 5-second decorator cooldowns (slots, gamble,
  roulette, blackjack, highlow, scratch, pay, leaderboard,
  cooldowns) are anti-spam, not ritual — they do not count as frequency evidence.
- **Parameter cost** — zero-param commands (daily, work, beg,
  fish, hunt, mine, crime, scratch, divorce, leaderboard,
  farm water/status/harvest) carry no cost beyond choosing the subcommand;
  param+autocomplete commands (buy/sell/use/plant,
  bets, pay, rob) are jobs that already justify typing a choice.
- **Action vs. setting** — perk color/title, marry/divorce, which change a state
  once, are state/setting jobs; grind and betting are
  repeated actions. Setting jobs are candidates for RARE, actions with a proven repeat loop
  for FREQUENT/MEDIUM.
- **Item gate** — `scratch` (`scratch_card`), `use` (padlock/
  scratch_card), `perk *`, `marry` (`ring`) require a prerequisite item;
  an intermediate "go to the shop first" step arises in the main flow. This alone is
  not a reason for a panel (autocomplete resolves the item name) but it determines
  the semantics of the group (see the §4 gamble/scratch note).
- **Access** — all economy commands are `kumiho_check('public')`;
  in giveaway, root/start/end/reroll are `owner`, list is unchecked.
  The permission difference does not affect the grouping decision, it is only recorded
  as a §6 note.

### Classes

**FREQUENT — stays as a direct slash** (zero/low parameters, ritual or
main action loop):
- `daily` (24 h ritual, zero params), `work` (30 min loop, zero
  params; shop item descriptions also name `/work` as the showcase command
  — `Commands/economy.py:38-60`), `pay` (member+amount; social
  transfer, member-picker + amount autocomplete ready; the 5 s cd
  is only anti-spam, the job repeats during the day).

**MEDIUM — stays under a subcommand** (repeated but param'd or
cyclic-grind; subcommand choice is a marginal cost):
- While the `/wallet` root gives the balance view (FREQUENT's fast path
  is preserved thanks to the root): `deposit`, `withdraw`, `profile`,
  `leaderboard`, `cooldowns` (balance movement + read-only
  queries).
- `/earn`: `beg`, `crime`, `fish`, `hunt`, `mine` (zero-param grind
  cluster; cd evidence 30 s–45 min).
- `/gamble`: `slots`, `gamble`, `roulette`, `blackjack`, `highlow`,
  `scratch` (all with ready `_ac_bet` autocomplete; scratch is zero
  params but `scratch_card`-gated — kept in the cluster).
- While the `/market` root gives the shop list: `buy`, `sell`.
- While the `/inventory` root gives the inventory view: `use`.
- `/social`: `rob` (member param + 600 s DB cd → no fast-repeat evidence;
  MEDIUM is the right class).
- `/farm` subs (as they are): `plant`, `water`, `status`,
  `harvest` — already grouped, the change is in root behavior (§4).

**RARE — under a single entry, with a panel/embed** (one-time
state/setting):
- `/perk` root + `color`, `title` (existing; 50k/100k-gated, setting
  nature — stays as it is).
- `marry`, `divorce` inside `/social` (state change; marry is `ring`-
  gated).
- `/giveaway` root panel embed (existing; the setup wizard
  `GiveawaySetupView` — a working example of the RARE pattern).

## 3-4. Grouping design and per-group design decision

Principle (same as the task warning): **frequent jobs fill parameters
directly; a panel is only for rare settings/setup.** No group gets a
modpanel-style single-button panel. Each group's root behavior is
decided one by one below, with its rationale.

| Top command | Subcommands | Type / root behavior | Decision rationale |
|-----------|--------------|---------------------|-----------------|
| `/daily` | — | direct leaf (zero params) | 24 h ritual; even a subcommand choice is friction. FREQUENT. |
| `/work` | — | direct leaf (zero params) | 30 min main earning loop; shop texts write this name into the showcase. FREQUENT. |
| `/pay` | — | direct leaf (member + amount autocomplete) | Social transfer, the main action; the picker is ready, filling params is fast. Grouping it into MEDIUM would save a slot but slows this area's most "action" command — the FREQUENT class is preserved. |
| `/wallet` | `deposit`, `withdraw`, `profile`, `leaderboard`, `cooldowns` | group; **root = balance embed** (old `/balance` output) | Balance's FREQUENT fast path is preserved by the root (`/wallet` ≈ old `/balance`); movement/query subcommands need params, no panel needed. |
| `/earn` | `beg`, `crime`, `fish`, `hunt`, `mine` | group; root = short info/command-list embed | Five zero-param grinds, a single semantic cluster; the root is only a guide (not a panel). No cost beyond subcommand choice. Note: `crime` has a 45 min cd but the cluster is consistent. |
| `/gamble` | `slots`, `gamble`, `roulette`, `blackjack`, `highlow`, `scratch` | group; root = info embed (game list + min-bet reminder) | All have `_ac_bet` autocomplete, the same parameter schema. `scratch` also has a dual path via `/use scratch_card`; staying inside gamble does not break the "play right away" flow, both are preserved. |
| `/market` | `buy`, `sell` | group; **root = shop list** (old `/shop`) | `/shop` is already list-only; the root is its natural counterpart, buy/sell are param+autocomplete subcommands. No panel opens. |
| `/inventory` | `use` | group; **root = inventory embed** (old `/inventory`) | Looking at inventory is frequent, using is param'd. The root preserves the old behavior; `use` is an autocomplete subcommand. |
| `/social` | `rob`, `marry`, `divorce` | group; root = info embed | `rob` is MEDIUM (param'd, 600 s cd); `marry`/`divorce` are RARE state jobs under the same entry. The root is not a panel, it is a guide embed. |
| `/farm` (existing) | `plant`, `water`, `status`, `harvest` | group; **root-change proposal: status output instead of the info embed** | The current root gives only a help embed; in the farm loop the frequent job is "what is my status". If status moves to the root, `/farm` ≈ old `/farm status`, the other three stay subcommands. (A small UX decision; if not applied, the current root is also acceptable — the slot calculation does not change.) |
| `/perk` (existing) | `color`, `title` | group; root = info embed (existing) | RARE setting; 50k/100k-gated. Stays as it is — the RARE pattern taken as the example. |
| `/giveaway` (existing) | `start`, `end`, `reroll`, `list` | group; root = setup panel embed + `GiveawaySetupView` (existing) | Already the ideal split: rare setup from the panel, frequent/action jobs (start/end/reroll) from param+autocomplete subcommands, list is also mentioned in the root embed. **No change.** |

Note: the `/wallet`, `/market`, `/inventory` roots giving the balance/shop/
inventory output is the "root = most frequent leaf" pattern; all three are
ephemeral (the existing `EPHEMERAL_COMMANDS` behavior is preserved — string
keys must be updated to the new paths, §6). Discord's 25-subcommand limit per group:
the busiest group is `/gamble` (6) — well under the limit.

### Prefix (f.) effect

Hybrid commands follow the same path in prefix; this proposal also changes the path
for prefix users (`f.balance` → `f.wallet`,
`f.shop` → `f.market` etc.). Aliases (`bal`, `dep`, `inv`, `lb`…)
keep some of the old shortcuts alive but the top-level path change
must be announced to users; in the implementation PR the aliases must be moved to the new
subcommands (the design decision belongs to the implementation work;
this document does not change code).

## 5. Result table (slot calculation)

| Area | Previous top-level slots | Next top-level slots | Gain |
|------|----------------------|------------------------|---------|
| Economy | 30 (28 commands + perk + farm) | 11 (daily, work, pay, wallet, earn, gamble, market, inventory, social, farm, perk) | **−19** |
| Giveaway | 1 (giveaway) | 1 (giveaway) | 0 (already grouped) |
| **Total** | **31** | **12** | **−19 slots** |

The leaf count is preserved: 38 leaves → 38 leaves (3 direct: daily,
work, pay; wallet root/balance + 5 subs = 6; earn 5; gamble 6;
market root/shop + 2 subs = 3; inventory root + use = 2; social 3;
farm 4; perk 2; giveaway 4; total 3+6+5+6+3+2+3+4+2+4 = 38).
Callable paths (roots included) stay at 41; top-level slash
visibility drops 31 → 12.

Bot-wide context: live has global 100 full + 22 guild overflow.
This group's −19 alone nearly closes the overflow; but the other
GRUP cards must do the same calculation and the total must come under 100
— the final total comes from combining all grouping documents
(this document commits only to its own area).

## 6. Implementation notes (for later work, not done in this card)

1. **References that will break:** embedded `/work`, `/slots`, `/farm plant`,
   `/perk color`, `/marry` texts in the shop item descriptions in `Commands/economy.py`
   (:38-60) and the `EPHEMERAL_COMMANDS`
   string keys (:99-104) must be updated to the new paths. Places in tests
   that search for command names (e.g. the slash-economy test package) should be scanned.
2. **`giveaway list` permission gap:** G3.4 has no `kumiho_check`;
   the group root and the other subs are owner-checked. An observation outside
   grouping — it can be a separate card's subject (this document only flags it).
3. **Root behavior changes** (`/wallet`→balance, `/market`→
   shop, `/inventory`→inventory, `/farm`→status proposal) mean moving the existing callback bodies to the root in the implementation
   PR;
   the `invoke_without_command=True` pattern already works in perk/farm/giveaway,
   no new pattern needs inventing.
4. **Absence of usage statistics:** To later test the FREQUENT/MEDIUM decisions
   with data, adding a counter column to `bot_commands_registry` or
   a separate usage table requires a separate schema card
   (out of scope).

---
Method: `Commands/economy.py` + `Commands/giveaways.py` AST scan
(hybrid_command/hybrid_group/subcommand decorators), cooldown
values from decorator + DB UPDATE lines, registry schema
from `main.py`. No code changes.

**Final Plan approval (GRUP-2G, t_b85ade3f, 2026-12-12):** This document was marked as the final plan; the area slot did not change (31 → 12, −19 slots).
