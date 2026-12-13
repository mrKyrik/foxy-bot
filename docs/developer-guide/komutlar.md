# Commands (Commands/) — Developer Guide

**Date:** 2026-12-11 12:36 (Asia/Istanbul)

> Scope: all cogs under `Commands/` — primary (`economy`, `leveling`, `fun`, `nsfw`, `utils`, `owner`, `role_sync`, `automod`, `tickets`, `forms`, `private_voice`, `giveaways`, `suggestions`, `forums`) and the `Commands/administration/` subpackage (`moderation`, `permissions`, `settings`, `db_settings`, `setup`, `__init__`). Every claim has been verified from the code and is given with a `file:line` reference. The code has not been changed; this file is the sole output.

## 1. Architecture summary

- **Loading:** In `main.py` in `load_cogs()`, every `BASE_DIR / "Commands"` file under `_` that does not start with `.py` is loaded first as a `Commands.<module>` extension; `moderation` is skipped because of a legacy conflict (`main.py:487-505`, skip line `main.py:494`). Then the files under `Commands/administration/` are loaded as `Commands.administration.<module>` (`main.py:508-518`). If an extension cannot be loaded, the error is logged and loading of the other cogs continues (`main.py:504-505`, `main.py:517-518`).
- **Prefix and bot class:** The bot is of the `KumihoBot(commands.Bot)` class with `command_prefix="f."` (`main.py:440-445`, `main.py:474-481`).
- **Persistent views:** Button views that must keep working after the bot restarts are registered in `setup_hook` with `add_view`: ticket views (`main.py:449-455`), private voice views (`main.py:457-463`), and form views + dynamic items (`main.py:465-471`). Therefore, if the `custom_id` values of the `View` classes in these files change, the buttons on old messages stop working.
- **Permission model (summary):** Most commands are marked with the `kumiho_check(...)` / `kumiho_app_check(...)` checkers in `core.checks` (definitions in `core/checks.py:100` and `core/checks.py:112`). `public` is the default access for everyone, `owner` only for the authorised role/owner; details are given on the command line in each file. Per-server customisation (`yetki`, `panel-yetki`, `komut-kapat`/`komut-ac`) is in `Commands/administration/permissions.py` (Section 6).
- **Data layer:** Cogs mostly read/write persistent data via `bot.db` (SQLite); some use JSON (`automod`, Section 12; `giveaways`/`suggestions` helpers, Section 11). Which tables/files each file uses is written separately in its own section.
- **Setup wizard:** The `f.setup` command (`Commands/administration/setup.py:1511`) opens the panels; each feature module calls its own `*SetupView` class from here (e.g. ticket: `Commands/tickets.py:552`, form: `Commands/forms.py:574`, automod: `Commands/automod.py:229`). Buttons with a fixed `custom_id` keep working even if the bot restarts.

### File map

| File | Lines | Main class(es) | Section |
|---|---|---|---|
| `Commands/economy.py` | 1489 | Economy | 3 |
| `Commands/leveling.py` | 1441 | Leveling, LeaderboardView, RankConfirmView, RankColorModal, RankRewardModal, RankXpModal, RankPanelView | 4 |
| `Commands/fun.py` | 1023 | Fun, FunMemberSelectView | 5 |
| `Commands/administration/moderation.py` | 1202 | Moderation, ModConfirmView, ModPanelView, modal classes | 6 |
| `Commands/administration/permissions.py` | 215 | Permissions | 6 |
| `Commands/administration/setup.py` | 1523 | SetupSystem and all *SetupView classes | 7 |
| `Commands/administration/settings.py` | 216 | Settings | 7 |
| `Commands/administration/db_settings.py` | 322 | DBSettings | 7 |
| `Commands/administration/__init__.py` | 6 | (nothing — package docstring only) | 7 / 13 |
| `Commands/tickets.py` | 682 | Tickets, TicketOpenView, TicketCloseView, TicketConfirmCloseView, TicketReasonModal | 8 |
| `Commands/forms.py` | 815 | FormsCog, DynamicFormModal, AdminReviewView, DynamicFormTriggerButton, DynamicFormRoleSelect | 9 |
| `Commands/private_voice.py` | 773 | PrivateVoice, PrivateVoiceView, AdminVoicePanelView | 10 |
| `Commands/giveaways.py` | 295 | Giveaways | 11.1 |
| `Commands/suggestions.py` | 210 | Suggestions | 11.2 |
| `Commands/forums.py` | 102 | Forums | 11.3 |
| `Commands/automod.py` | 369 | AutoMod | 12.1 |
| `Commands/utils.py` | 319 | Utils | 12.2 |
| `Commands/owner.py` | 219 | Owner | 13.1 |
| `Commands/nsfw.py` | 84 | Nsfw | 13.2 |
| `Commands/role_sync.py` | 70 | RoleSync | 13.3 |

Total 20 files, 11,375 lines.

### Reading order

Each file section follows this order: purpose → architectural role → class/function table → each command's purpose, usage (example), parameters, check/cooldown, flow and return → views/event listeners → risks. Command examples use the `f.` prefix (`main.py:477`).

## 2. General data flow diagram

```
Command invocation (Discord message, "f." prefix — main.py:477)
        │
        ▼
discord.py command parsing → cog command
        │
        ├── kumiho_check / kumiho_app_check (core/checks.py:100,112)
        │     if rejected: cog_command_error / bot error handler
        ├── cooldown (if any) and bot_has_permissions / has_permissions
        ▼
Command body (Commands/<file>.py:<line>)
        │
        ├── bot.db (SQLite): fetchone/fetchall/execute → update table
        ├── JSON file (automod/giveaways/suggestions helpers)
        ├── Discord API: message/embed/channel/role/voice operations
        └── View/Modal: interaction → callback → same steps
        ▼
Reply to user (embed/message) + log to log channel if needed
        │
        └── Long-running jobs: tasks.loop loops
              (economy cooldowns in the DB, leveling voice time,
               private_voice empty-room cleanup, tickets/forms,
               giveaways end check, automod spam cleanup)
```

Event flow (button/modal/slash):

```
setup command (administration/setup.py:1511) → *SetupView → save DB setting
        │
User clicks the button in the panel message (custom_id)
        │
View registered in setup_hook (main.py:446-471) → callback
        │
Modal opens / select is asked → on_submit → DB + Discord update
```

> Details are in each module's own section (economy §3, leveling §4, automations §11-13).

## Contents

3. Economy
4. Level / XP
5. Fun
6. Moderation and authorisation
7. Administration setup and log settings
8. Support tickets
9. Forms and applications
10. Private voice rooms
11. Giveaways, suggestions and forums
12. AutoMod and general utilities
13. Owner commands, NSFW and role synchronisation
14. Step-by-step guide for common changes
15. Known risks (summary)
16. Coverage and verification note

---


---

### Economy — `Commands/economy.py`

> Scope: This part documents only the `Commands/economy.py` file. Line references are in the form `Commands/economy.py:<line>`. The `bot.db` schema outside this file, the definition of `core.checks.kumiho_check`, and the bot prefix are not defined in this file; therefore no inference about those behaviours is made in this part (`Commands/economy.py:15`, `Commands/economy.py:131-133`).

#### Architectural role

- This module is a comprehensive, SQLite-backed Discord economy system; the file header defines the data layer as `economy` (wallet, bank, cooldowns, padlock), `inventory` (inventory items) and `economy_extras` (marriage, farming, custom title, master_crown timer) (`Commands/economy.py:2-12`).
- The same header states that no JSON file is used and that all access is via `bot.db` (`Commands/economy.py:12`).
- The single class is `Economy(commands.Cog)`; the category name and emoji are given as `Gelişim ve Ekonomi` / `💰` in class attributes and reassigned in `__init__` (`Commands/economy.py:102-114`).
- The module's loading point is the `setup(bot)` function, which adds the `Economy(bot)` cog (`Commands/economy.py:1488-1489`).
- `bot.db` access is centralised through the `db` property: `return self.bot.db` (`Commands/economy.py:131-133`).
- Every command invocation is serialised with an `asyncio.Lock` per author: `cog_before_invoke` acquires the lock, `cog_after_invoke` releases it (`Commands/economy.py:114`, `Commands/economy.py:117-129`).
- All commands run `cog_check` before being invoked, which rejects a user with a row in the `eco_bans` table with a permanent ban message (`Commands/economy.py:204-212`).
- Command errors are handled in `cog_command_error`: `CommandOnCooldown` produces a dedicated message, other errors are logged and a generic error message is sent (`Commands/economy.py:214-219`).
- There is also an `on_message` listener; after 3 hours (10800 s) of silence from a user who owns the `master_crown` item, it sends a praise message (`Commands/economy.py:223-254`).
- Isolated dictionaries in the file: `SHOP_ITEMS` (15 purchasable items, `Commands/economy.py:28-44`), `NON_STACKABLE` (8 non-stackable items, `Commands/economy.py:46-49`), `SELLABLE_ITEMS` (32 sellable items, `Commands/economy.py:51-83`), `CROP_GROW_TIMES` (wheat 300 s, carrot 600 s, melon 1200 s, `Commands/economy.py:85`).

#### DB tables and referenced columns

The schema is not defined in this file; the columns below are read only from the SQL statements in this file:

| Table | Columns (read from the file) | Reference |
|---|---|---|
| `economy` | `user_id`, `guild_id`, `wallet`, `bank`, `daily_cooldown`, `work_cooldown`, `fish_cooldown`, `hunt_cooldown`, `mine_cooldown`, `rob_cooldown`, `padlock_active` | `Commands/economy.py:139-142`, `Commands/economy.py:152-155`, `Commands/economy.py:353-354`, `Commands/economy.py:401-402`, `Commands/economy.py:444-445`, `Commands/economy.py:503-505`, `Commands/economy.py:537-539`, `Commands/economy.py:572-574`, `Commands/economy.py:698-700`, `Commands/economy.py:1131-1133` |
| `economy_extras` | `user_id`, `guild_id`, `custom_title_text`, `last_message_time`, `married_to`, `farm_crop`, `farm_time`, `farm_watered` | `Commands/economy.py:144-148`, `Commands/economy.py:159-162`, `Commands/economy.py:251-254`, `Commands/economy.py:308-311`, `Commands/economy.py:1232-1239`, `Commands/economy.py:1382-1387`, `Commands/economy.py:1401-1404`, `Commands/economy.py:1446-1451` |
| `inventory` | `user_id`, `guild_id`, `item_id`, `quantity` (used as the primary conflict key as `(user_id, guild_id, item_id)`) | `Commands/economy.py:164-183`, `Commands/economy.py:187-192` |
| `eco_bans` | `user_id` (only its existence is queried) | `Commands/economy.py:205-208` |

#### Helper layer: every class/function

There are 63 function definitions in total (57 top-level/methods + 6 nested functions); all are covered below. In the "Who calls" column only callers visible in this file are listed; notes such as the `Fun.trivia` example in the file header are noted separately for callers outside this file (`Commands/economy.py:194-195`).

| Function | What it does / parameters / return | Who calls | Ref |
|---|---|---|---|
| `_fmt_cd(seconds: float) -> str` | Splits the duration into `h/m/s` parts; if there are hours returns `Xh Ym Zs`, if minutes/hours `Ym Zs`, otherwise `Zs` | `daily`, `work`, `fish`, `hunt`, `mine`, `rob`, `cooldowns` commands | `Commands/economy.py:90-99` |
| `Economy.__init__(bot: commands.Bot) -> None` | Assigns the category/emoji, initialises `self.bot` and the empty `_locks` dict | `setup` | `Commands/economy.py:110-114` |
| `_get_lock(user_id: int) -> asyncio.Lock` | Creates a new `asyncio.Lock` for the user if absent, stores it in the dict, returns the lock | `cog_before_invoke`, `cog_after_invoke` | `Commands/economy.py:117-120` |
| `cog_before_invoke(ctx) -> None` | Acquires the author's lock before every cog command | discord.py cog lifecycle | `Commands/economy.py:122-124` |
| `cog_after_invoke(ctx) -> None` | Releases the lock if it is locked | discord.py cog lifecycle | `Commands/economy.py:126-129` |
| `db` (property) | Returns `self.bot.db`; the return type is not stated in this file | All in-class DB helpers and commands | `Commands/economy.py:131-133` |
| `_ensure_economy(guild_id, user_id) -> None` | Creates the `economy` row with its default state if absent, with `INSERT OR IGNORE`; IDs are written with `str(...)` | `get_economy`, `add_wallet` | `Commands/economy.py:137-142` |
| `_ensure_extras(guild_id, user_id) -> None` | Creates the `economy_extras` row if absent, with `INSERT OR IGNORE` | `get_extras`, `perk_title` | `Commands/economy.py:144-148` |
| `get_economy(guild_id, user_id)` | First `_ensure_economy`, then returns the `SELECT * FROM economy WHERE user_id=? AND guild_id=?` row | Most economy commands (`balance`, `daily`, `fish`, …) | `Commands/economy.py:150-155` |
| `get_extras(guild_id, user_id)` | First `_ensure_extras`, then returns the `economy_extras` row | `balance`, `profile`, `marry`, `divorce`, farm commands, `on_message`, `perk_title` | `Commands/economy.py:157-162` |
| `get_inventory(guild_id, user_id) -> dict[str, int]` | Returns rows from `inventory` with `quantity > 0` as the `{item_id: quantity}` dict | Almost all item-using commands and `on_message` | `Commands/economy.py:164-169` |
| `set_inventory_item(guild_id, user_id, item_id, quantity) -> None` | If `quantity <= 0` deletes the row; otherwise writes the absolute amount with `INSERT ... ON CONFLICT ... DO UPDATE SET quantity=excluded.quantity` | `buy`, `fish`, `hunt`, `mine`, `use`, `farm_plant`, `farm_harvest`, `marry` | `Commands/economy.py:171-183` |
| `add_inventory_item(guild_id, user_id, item_id, amount=1) -> None` | If `amount <= 0` does nothing; otherwise upserts, increasing the amount on conflict | `buy` (for stackable items) | `Commands/economy.py:185-192` |
| `add_wallet(guild_id, user_id, amount) -> None` | After `_ensure_economy`, updates `wallet = wallet + amount`; its docstring says it is a "public helper" for other cogs (e.g. `Fun.trivia`) to award coins | `beg`, `sell`, `use` (scratch_card path), `blackjack`, `highlow`, `crime`, `scratch`, `rob`, `pay` | `Commands/economy.py:194-200` |
| `cog_check(ctx) -> bool` | If the author's row is in `eco_bans`, sends the ban message and returns `False`, otherwise returns `True` | discord.py cog lifecycle (before every command) | `Commands/economy.py:204-212` |
| `cog_command_error(ctx, error) -> None` | If `CommandOnCooldown`, states the remaining time; otherwise logs with `log.exception` and sends a generic error message | discord.py cog lifecycle | `Commands/economy.py:214-219` |
| `on_message(message) -> None` (listener) | Ignores bot/DM messages; returns if there is no `master_crown`; if ≥10800 s have passed via `last_message_time`, sends a random praise with `message.reply` (swallows the error); in all cases updates `last_message_time` | discord.py `Cog.listener` event | `Commands/economy.py:223-254` |
| `_parse_int(value: str) -> int \| None` (static) | Tries `int(value)`; on `ValueError`/`TypeError` returns `None` (rejection of negative/zero is left to the caller) | `deposit`, `withdraw`, `sell`, gambling commands | `Commands/economy.py:1456-1461` |
| `_weighted_choice(items) -> tuple[str, str]` (static) | Compares the rounded `[0,1)` random number against cumulative weights; returns the first matching `(key, name)` pair, or the first element if none match | `fish`, `hunt`, `mine` | `Commands/economy.py:1463-1472` |
| `_scratch_roll() -> tuple[int, str]` (static) | `(payout, mesaj)` by set odds: 30% → 0; 40% → 100–500; 25% → 800–2000; 5% → 5000 jackpot | `use` (scratch_card), `scratch` | `Commands/economy.py:1474-1485` |
| `setup(bot: commands.Bot) -> None` | Does `await bot.add_cog(Economy(bot))` | discord.py extension loader | `Commands/economy.py:1488-1489` |

##### Nested functions

| Function | What it does | Scope | Ref |
|---|---|---|---|
| `make_deck()` | Builds a 52-card deck from 4 suits × 13 values | `blackjack` body | `Commands/economy.py:901-902` |
| `get_value(hand)` | Computes the hand value; J/Q/K=10, A=11 (if the total is >21, drops each A by 10) | `blackjack` body | `Commands/economy.py:904-915` |
| `fmt(hand, hide=False)` | Joins the hand in the form `` `[ val suit ]` ``; if `hide=True` hides the first card | `blackjack` body | `Commands/economy.py:917-920` |
| `check(m)` (blackjack) | `True` if the message author+channel match and the content is `hit/h/stand/s` | `blackjack` `wait_for` filter | `Commands/economy.py:940-942` |
| `check(m)` (highlow) | `True` if the message author+channel match and the content is `higher/h/lower/l` | `highlow` `wait_for` filter | `Commands/economy.py:1022-1024` |
| `check(m)` (marry) | `True` if the message author is the target member, the channel is the same, and the content is `yes/no/evet/hayır` | `marry` `wait_for` filter | `Commands/economy.py:1225-1227` |

#### Permission model

- The `@kumiho_check("public")` decorator is imported from `core.checks` and appears as the second decorator on most commands (`Commands/economy.py:15`, e.g. `Commands/economy.py:317-318`). The decorator's internal behaviour is not defined in this file; only its presence is reported here.
- `@kumiho_check` is **absent** on the `perk` group and its subcommands (`perk`, `perk color`, `perk title`) (`Commands/economy.py:258-268`, `Commands/economy.py:297-298`).
- `@kumiho_check` is also **absent** on the `farm` group and its subcommands (`farm`, `farm plant`, `farm water`, `farm status`, `farm harvest`) (`Commands/economy.py:1354-1366`, `Commands/economy.py:1390-1391`, `Commands/economy.py:1407-1408`, `Commands/economy.py:1430-1431`).
- By contrast, since `cog_check` covers all cog commands, the eco-ban check also applies to these commands (`Commands/economy.py:204-212`); the `on_message` listener, however, does not go through the `cog_check` path (`Commands/economy.py:223-225`).

#### Commands

Usage forms are taken from the `Usage:` messages in the command bodies and from the decorator names. A few commands' docstrings show incorrect/incomplete usage; e.g. the `perk_color` docstring says `` f.color [parameters] `` while the real command is `perk color` (`Commands/economy.py:267-271`), the `perk_title` docstring says `` f.title `` (`Commands/economy.py:297-301`), the farm subcommand docstrings say `f.plant`/`f.water`/`f.status`/`f.harvest` (`Commands/economy.py:1366-1367`, `Commands/economy.py:1391-1392`, `Commands/economy.py:1408-1409`, `Commands/economy.py:1431-1432`). In this part the decorator names are taken as authoritative.

##### Perk group

| Command | Usage / parameters | Flow | Permission | DB | Cooldown/limit | Error paths |
|---|---|---|---|---|---|---|
| `perk` (group, `invoke_without_command=True`; function: `perk_group`) | No parameters; lists its two subcommands | Sends the help text | No `@kumiho_check` | — | — | — (`Commands/economy.py:258-265`) |
| `perk color` | `perk color <hex>`; `color_hex: str = None` | Item ownership (`chat_color`) → first role below the bot → hex parse → `target_role.edit(color=...)` | No `@kumiho_check` | `inventory` read | — | No hex: usage; no perk: rejection; role not found: rejection; invalid hex (`ValueError`) message; `discord.Forbidden` message (`Commands/economy.py:267-295`) |
| `perk title` | `perk title <text>`; `text: str = None` (the whole remaining text) | Item ownership (`custom_title`) → `_ensure_extras` → `custom_title_text` update, text limited to 50 characters | No `@kumiho_check` | `inventory` read, `economy_extras` write | Text is truncated to `text[:50]` | No text: usage; no perk: rejection (`Commands/economy.py:297-312`) |

##### Balance / bank

| Command | Usage / parameters | Flow | Permission | DB | Cooldown/limit | Error paths |
|---|---|---|---|---|---|---|
| `balance` (alias `bal`, `wallet`) | `balance [@user]`; `member: discord.Member = None` (the author if absent) | `get_economy` + `get_extras`; wallet/bank/total embed; if `custom_title_text` exists it is added to the title | `@kumiho_check("public")` | `economy`, `economy_extras` read | — | No error branch in this body; if the member/cooldown column is missing it falls through to `cog_command_error` (`Commands/economy.py:315-334`) |
| `deposit` (alias `dep`) | `deposit <amount\|all>`; `amount: str = None` | If `all`, the whole wallet, otherwise `_parse_int`; conditional `wallet-=dep, bank+=dep` update | `@kumiho_check("public")` | `economy` read/write | — | No parameter/invalid number/`dep <= 0`/`rowcount == 0` (insufficient wallet) messages (`Commands/economy.py:335-359`) |
| `withdraw` (alias `with`) | `withdraw <amount\|all>`; `amount: str = None` | If `all`, the whole bank, otherwise `_parse_int`; conditional `bank-=amt, wallet+=amt` update | `@kumiho_check("public")` | `economy` read/write | — | Same pattern as `deposit`: usage/invalid/`amt <= 0`/insufficient bank (`Commands/economy.py:360-384`) |

##### Income commands

| Command | Usage / parameters | Flow | Permission | DB | Cooldown/limit | Error paths |
|---|---|---|---|---|---|---|
| `daily` | `daily`; no parameters | If `daily_cooldown` is in the future, states the remaining time; otherwise adds a random 500–1000 reward and sets the cooldown to `now + 86400` | `@kumiho_check("public")` | `economy` read/write | 24 hours (DB epoch column) | If the cooldown has not expired, `_fmt_cd(cd-now)` message (`Commands/economy.py:387-409`) |
| `work` | `work`; no parameters | Cooldown check → one of 7 jobs + in-range payment → ×1.25 with `lucky_gem`, ×1.15 with `bank_card` (in order, truncated with `int()`) → cooldown `now + 1800` | `@kumiho_check("public")` | `economy`, `inventory` | 30 minutes (DB epoch column) | Cooldown message (`Commands/economy.py:410-452`) |
| `beg` | `beg`; no parameters | With 60% probability 15–80 coins (`add_wallet`), otherwise a rejection ("flay") message | `@kumiho_check("public")` | `economy` (via add_wallet) | `@commands.cooldown(1, 30.0, BucketType.user)` | The Discord cooldown is reported via `cog_command_error` (`Commands/economy.py:453-476`, `Commands/economy.py:214-216`) |

##### Gathering

| Command | Usage / requirement | Flow | Permission | DB | Cooldown/limit | Error paths |
|---|---|---|---|---|---|---|
| `fish` | `fish`; `fishing_rod > 0` | Weighted choice (junk 15%, common 55%, salmon 22%, golden_bass 8%) → +1 to inventory → `fish_cooldown = now + 120` | `@kumiho_check("public")` | `inventory`, `economy` | 120 s (DB) | No rod: purchase prompt; cooldown message (`Commands/economy.py:479-512`) |
| `hunt` | `hunt`; `hunting_rifle > 0` | Weighted choice (rabbit 50%, deer 30%, wild_boar 17%, golden_dragon 3%) → +1 to inventory → `hunt_cooldown = now + 180` | `@kumiho_check("public")` | `inventory`, `economy` | 180 s (DB) | No rifle: prompt; cooldown message (`Commands/economy.py:513-546`) |
| `mine` | `mine`; `pickaxe > 0` | Weighted choice (coal 45%, iron 30%, gold 15%, diamond 8%, emerald 2%) → +1 to inventory → `mine_cooldown = now + 180` | `@kumiho_check("public")` | `inventory`, `economy` | 180 s (DB) | No pickaxe: prompt; cooldown message (`Commands/economy.py:547-581`) |

##### Shop / inventory

| Command | Usage / parameters | Flow | Permission | DB | Cooldown/limit | Error paths |
|---|---|---|---|---|---|---|
| `shop` (alias `store`) | `shop`; no parameters | Writes the whole `SHOP_ITEMS` dict to an embed with price/search-ID | `@kumiho_check("public")` | — (constant dict only) | — | No error branch (`Commands/economy.py:584-601`) |
| `buy` | `buy <item_id>`; `item_id: str = None` | `SHOP_ITEMS` membership → `NON_STACKABLE` ownership check → conditional wallet deduction (`wallet >= price`) → inventory: absolute 1 if non-stackable, otherwise +1 | `@kumiho_check("public")` | `economy`, `inventory` | Ownership limit of 1 for non-stackable items | Invalid ID; already owned; insufficient wallet (`rowcount == 0`) (`Commands/economy.py:602-630`) |
| `sell` | `sell <item_id> [amount\|all]`; `amount: str = "1"` | Ownership → amount parse (`all` = everything owned) → conditional inventory deduction (`quantity >= qty`) → `add_wallet(value × qty)` | `@kumiho_check("public")` | `inventory`, `economy` | Sale amount limited to what is owned | Usage on invalid ID; not owned; invalid amount; if the conditional deduction `rowcount == 0`, a Turkish insufficient-amount message (`Commands/economy.py:631-660`) |
| `inventory` (alias `inv`) | `inventory [@user]`; `member = None` means the author | Lists the inventory items found in `SELLABLE_ITEMS`; only items in `SELLABLE_ITEMS` are shown | `@kumiho_check("public")` | `inventory` read | — | On an empty inventory `*Backpack is empty!*` (`Commands/economy.py:661-681`) |
| `use` | `use <item_id>`; `item_id: str = None` | Ownership → `padlock`: if not active, `padlock_active=1` + deduct 1 from inventory; `scratch_card`: deduct 1 from inventory + `_scratch_roll` + `add_wallet`; others are rejected | `@kumiho_check("public")` | `inventory`, `economy` | A second use is blocked if `padlock` is already active | No parameter; not owned; padlock already active; unsupported item message (`Commands/economy.py:682-711`) |

##### Gambling

Common pattern: the bet is deducted first with the conditional `wallet >= bet` deduction; winnings are added after the result animation (`sleep` + message editing). `slots`, `gamble`, `roulette`, `blackjack`, `highlow` all have `@commands.cooldown(1, 5.0, BucketType.user)`.

| Command | Usage / parameters | Flow / payout | Permission | DB | Cooldown/limit | Error paths |
|---|---|---|---|---|---|---|
| `slots` | `slots <bet\|all>` | Bet deduction → 0.7 s animation ×3 steps → 3 reels; triple: 👑 ×5, 💎 ×4, other ×3; pair match ×1.5; if `clover` exists winnings ×1.10; if `lucky_gem` exists the symbol pool widens (💎/👑 twice each) | `@kumiho_check("public")` | `economy`, `inventory` | 5 s | No bet/invalid/insufficient (`rowcount == 0`) (`Commands/economy.py:714-777`) |
| `gamble` (alias `cfg`) | `gamble <heads\|tails> <bet\|all>` | Bet deduction → 1.0 s → heads/tails; on a correct guess `bet × 2` is added | `@kumiho_check("public")` | `economy` | 5 s | No choice/bet; invalid choice; invalid/insufficient bet (`Commands/economy.py:778-823`) |
| `roulette` | `roulette <red\|black\|green\|0-36> <bet\|all>` | Bet deduction → 1.0 s → `0-36` roll; 0=green, even=black, odd=red; on a colour match green ×3 / other ×2, on a number match ×35 | `@kumiho_check("public")` | `economy` | 5 s | Usage if no bet; invalid/insufficient bet. The `bet_on` value range is not validated; a non-matching guess always counts as a loss (`Commands/economy.py:824-875`) |
| `blackjack` (alias `bj`) | `blackjack <bet\|all>` | Bet deduction → shuffle → if the player has 21 an immediate result (refund if the dealer also has 21, otherwise ×2.5); otherwise a `hit/stand` loop (30 s `wait_for`); busting loses; the dealer draws up to 17; winnings ×2, refund on a tie | `@kumiho_check("public")` | `economy` (deduction + `add_wallet`) | 5 s; 30 s timeout per move | No bet/invalid/insufficient; auto-stand message on timeout (`Commands/economy.py:876-993`) |
| `highlow` (alias `hl`) | `highlow <bet\|all>` | Bet deduction → starting number 10–90 → `higher/lower` answer (20 s `wait_for`) → new unequal number 1–100; ×2 on a correct guess | `@kumiho_check("public")` | `economy` | 5 s; refund on a 20 s timeout for the guess | No bet/invalid/insufficient; the bet is refunded on timeout (`Commands/economy.py:994-1046`) |
| `crime` | `crime`; no parameters | One of 4 crimes; on 60% success an in-range payment (`lucky_gem` ×1.25, `bank_card` ×1.15); on failure a `min(wallet, 200-600)` penalty | `@kumiho_check("public")` | `economy`, `inventory`, add_wallet | `@commands.cooldown(1, 2700, BucketType.user)` (45 min) | No error branch; the penalty is deducted with an unconditional `UPDATE` (`Commands/economy.py:1047-1086`) |
| `scratch` | `scratch`; no parameters | If there is no `scratch_card` in the inventory, tries to deduct 200 coins (`wallet >= 200`); if there is one, adds the `_scratch_roll` result without deducting | `@kumiho_check("public")` | `inventory`, `economy` | 5 s | Rejection message if neither a card nor 200 coins (`Commands/economy.py:1087-1104`) |

##### Robbery / transfer

| Command | Usage / parameters | Flow | Permission | DB | Cooldown/limit | Error paths |
|---|---|---|---|---|---|---|
| `rob` (alias `steal`) | `rob @user`; `member: discord.Member = None` | Target checks → author and target wallet ≥100 → the author's `rob_cooldown` is checked and `now + 600` is written → if `padlock_active` on the target, the shield blocks it and a 100–500 penalty is paid to the target as compensation; otherwise on 50% success 10–40% of the target's wallet (at least 50) is stolen, on failure 10% of the author's wallet (at least 100) is paid to the target as a penalty | `@kumiho_check("public")` | `economy` (both users) | Discord 10 s + DB 600 s | No target/self/bot; cooldown; author/target <100 coins; padlock path; "cepler boştu" message if the conditional deduction fails (`Commands/economy.py:1107-1173`) |
| `pay` (alias `give`) | `pay @user <amount>`; `amount: int = None` | Target checks → conditional wallet deduction → `add_wallet(amount)` to the target | `@kumiho_check("public")` | `economy` | 5 s | No target/amount or `amount <= 0`; paying oneself; paying a bot; insufficient balance (`Commands/economy.py:1174-1195`) |

##### Marriage

| Command | Usage / parameters | Flow | Permission | DB | Cooldown/limit | Error paths |
|---|---|---|---|---|---|---|
| `marry` | `marry @user`; `member = None` | Is the target valid → are neither side married → the author's `ring` ownership → the target is asked `yes/no/evet/hayır` with a 30 s `wait_for`; on acceptance both sides' `economy_extras.married_to` are written mutually and the author's ring is reduced by 1 | `@kumiho_check("public")` | `economy_extras`, `inventory` | 30 s for the proposal answer | No/invalid target; marital status for both sides; no ring; rejection message; timeout ("expired") (`Commands/economy.py:1198-1245`) |
| `divorce` | `divorce`; no parameters | If there is no `married_to`, rejection; otherwise `married_to=NULL` is written for the author and the partner; if the partner is not in the guild, the ID is shown | `@kumiho_check("public")` | `economy_extras` | — | Not-married message (`Commands/economy.py:1246-1265`) |

##### Profile / leaderboard / cooldown view

| Command | Usage / parameters | Flow | Permission | DB | Cooldown/limit | Error paths |
|---|---|---|---|---|---|---|
| `profile` (alias `prof`) | `profile [@user]`; `member = None` means the author | Wallet/bank/net worth, relationship status (partner mention or single), shield status; the inventory is listed with the `SELLABLE_ITEMS` filter | `@kumiho_check("public")` | `economy`, `economy_extras`, `inventory` | — | No error branch (`Commands/economy.py:1268-1300`) |
| `leaderboard` (alias `lb`, `richest`) | `leaderboard`; no parameters | `ORDER BY (wallet+bank) DESC LIMIT 10` query; if a member cannot be found, the raw ID is shown | `@kumiho_check("public")` | `economy` read | 5 s; first 10 rows | "No economy profiles" message if there are no records (`Commands/economy.py:1301-1323`) |
| `cooldowns` (alias `cd`) | `cooldowns`; no parameters | Lists the 6 DB cooldown columns (daily, work, fish, hunt, mine, rob) as remaining time or "Ready!" | `@kumiho_check("public")` | `economy` read | 5 s | No error branch (`Commands/economy.py:1324-1350`) |

##### Farm group (`farm`)

| Command | Usage / parameters | Flow | Permission | DB | Cooldown/limit | Error paths |
|---|---|---|---|---|---|---|
| `farm` (group, `invoke_without_command=True`; function: `farm_group`) | No parameters | Lists the four subcommands | No `@kumiho_check` | — | — | — (`Commands/economy.py:1354-1363`) |
| `farm plant` | `farm plant <wheat\|carrot\|melon>`; `crop: str = None` | Is the crop in `CROP_GROW_TIMES` → is the plot empty → seed (`<crop>_seeds`) ownership → the seed is reduced by 1, `farm_crop/farm_time/farm_watered=0` are written | No `@kumiho_check` | `economy_extras`, `inventory` | One crop per plot (planting is blocked if `farm_crop` is filled) | Invalid crop; plot full; no seed (`Commands/economy.py:1365-1388`) |
| `farm water` | `farm water`; no parameters | Is there a crop + unwatered → `farm_time -= grow_needed // 2`, `farm_watered=1` | No `@kumiho_check` | `economy_extras` | One watering per cycle | No crop; already watered (`Commands/economy.py:1390-1405`) |
| `farm status` (function: `farm_status`) | `farm status`; no parameters | If the elapsed time ≥ the growth time, "Fully Grown"; otherwise shows the remaining time as `Xm Ys` and the watering status | No `@kumiho_check` | `economy_extras` | — | Planting prompt if the plot is empty (`Commands/economy.py:1407-1428`) |
| `farm harvest` | `farm harvest`; no parameters | Is there a crop + fully grown → 1 crop to the inventory, the plot fields are reset | No `@kumiho_check` | `economy_extras`, `inventory` | Growth time `CROP_GROW_TIMES` (300/600/1200 s) | No crop; not grown yet – remaining-time message (`Commands/economy.py:1430-1452`) |

#### Cooldown and limit summary

| Type | Commands | Duration / limit | Ref |
|---|---|---|---|
| Discord `@commands.cooldown(1, …, BucketType.user)` | `beg` 30 s | `Commands/economy.py:456` |
| Discord cooldown | `slots`, `gamble`, `roulette`, `blackjack`, `highlow`, `scratch`, `pay`, `leaderboard`, `cooldowns` 5 s | `Commands/economy.py:717`, `Commands/economy.py:781`, `Commands/economy.py:827`, `Commands/economy.py:879`, `Commands/economy.py:997`, `Commands/economy.py:1090`, `Commands/economy.py:1177`, `Commands/economy.py:1304`, `Commands/economy.py:1327` |
| Discord cooldown | `rob` 10 s | `Commands/economy.py:1110` |
| Discord cooldown | `crime` 2700 s (45 min) | `Commands/economy.py:1050` |
| DB epoch column | `daily` 86400 s (24 hours) | `Commands/economy.py:401-402` |
| DB epoch column | `work` 1800 s (30 min) | `Commands/economy.py:444-445` |
| DB epoch column | `fish` 120 s, `hunt` 180 s, `mine` 180 s | `Commands/economy.py:503-505`, `Commands/economy.py:537-539`, `Commands/economy.py:572-574` |
| DB epoch column | `rob` 600 s | `Commands/economy.py:1131-1133` |
| Interaction timeout | `blackjack` move 30 s, `highlow` guess 20 s, `marry` answer 30 s | `Commands/economy.py:947`, `Commands/economy.py:1027`, `Commands/economy.py:1230` |
| Amount limits | `perk_title` 50 characters; `leaderboard` 10 rows; `buy` 1 item for non-stackables; `rob` ≥100 coins for both sides; `scratch` 200 coins if no card | `Commands/economy.py:310`, `Commands/economy.py:1307-1309`, `Commands/economy.py:615-616`, `Commands/economy.py:1126-1129`, `Commands/economy.py:1095-1100` |

#### Error paths (general)

- `cog_command_error` only distinguishes `CommandOnCooldown`; all other exceptions are logged with `log.exception` and a generic message is shown to the user (`Commands/economy.py:214-219`).
- Most commands access `ctx.guild.id` and row-dict keys directly (e.g. `eco["wallet"]`, `extras["married_to"]`); a DM context or a missing column is not separately guarded against in this file, and the error falls through to `cog_command_error` (`Commands/economy.py:321-325`, `Commands/economy.py:1208-1214`).
- For money movements such as betting/selling/depositing, a conditional `UPDATE ... AND wallet >= ?` + `res.rowcount == 0` check is used to close the insufficient-balance race (`Commands/economy.py:352-357`, `Commands/economy.py:618-623`, `Commands/economy.py:652-657`).
- In cases where `_parse_int` returns `None`, each command rejects with its own message (`Commands/economy.py:346-350`, `Commands/economy.py:645-647`, `Commands/economy.py:725-727`).
- In `perk_color`, a hex-parsing error is handled with `ValueError` and a role-editing permission error with `discord.Forbidden` (`Commands/economy.py:286-295`).
- A `message.reply` error in `on_message` is swallowed with an empty `except Exception: pass` (`Commands/economy.py:246-249`).
- Timeout paths in interactive commands: `blackjack` auto-stand, `highlow` bet refund, the `marry` proposal expiring (`Commands/economy.py:965-967`, `Commands/economy.py:1041-1044`, `Commands/economy.py:1244-1245`).

#### Known risks (observed from the file)

1. **The `scratch` command does not consume an owned card:** While a `scratch_card` is in the inventory, the 200-coin deduction branch is not taken and the card count is not reduced; 200 coins are only taken when there is no card. Thus with 1 card the command can repeatedly do a free `_scratch_roll` (`Commands/economy.py:1093-1104`). (The `use` path does consume the card: `Commands/economy.py:705-709`.)
2. **Multi-step money movements are not a single transaction:** E.g. `buy` first deducts the wallet and then writes the inventory (`Commands/economy.py:618-628`); `pay` first deducts then adds (`Commands/economy.py:1187-1194`); `sell` first deducts the inventory then adds to the wallet (`Commands/economy.py:652-659`). An interruption in between can create an inconsistent state.
3. **In gambling commands the bet is deducted first and winnings are added after the animation:** In `slots`/`gamble`/`roulette`, if the process stops during `sleep`, the bet stays deducted and the winnings unadded (`Commands/economy.py:729-742`, `Commands/economy.py:796-809`, `Commands/economy.py:839-852`).
4. **The `wallet >= bet` condition is missing from the `highlow` deduction UPDATE:** The pre-check is done with `wallet < bet_amount` but the deduction is unconditional; in a race between reading and writing, a negative balance can be written while the balance is insufficient (`Commands/economy.py:1003-1012`). The other gambling commands use a conditional UPDATE (`Commands/economy.py:729-734`).
5. **The `crime` penalty is an unconditional UPDATE:** The penalty is computed from a `min(wallet, ...)` snapshot and deducted unconditionally; under a concurrent change the balance can go negative (`Commands/economy.py:1075-1080`).
6. **The `rob` penalty message reports the fine amount even if the conditional deduction does not hold:** On the padlock and caught paths, if `rowcount > 0` is false no payment is made while the message still states the `fine` amount (`Commands/economy.py:1141-1151`, `Commands/economy.py:1166-1173`).
7. **The author lock is held for the whole interaction:** `cog_before_invoke` does not release the lock for the duration of the command; during the `wait_for` waits (20–30 s) in `blackjack`/`highlow`/`marry`, the same author's other economy commands wait on the lock (`Commands/economy.py:122-129`, `Commands/economy.py:947`, `Commands/economy.py:1027`, `Commands/economy.py:1230`).
8. **The `_locks` dict is never cleaned up:** A persistent `asyncio.Lock` is kept for each new author; in a long-lived process this grows memory (`Commands/economy.py:114`, `Commands/economy.py:117-120`).
9. **`roulette` guesses are not validated:** `bet_on` only enters a colour/number comparison; out-of-range (0–36) or invalid entries silently count as losses, and the bet is still deducted (`Commands/economy.py:854-862`).
10. **The `inventory` and `profile` views hide items outside `SELLABLE_ITEMS`:** Items not in `SELLABLE_ITEMS` (e.g. added in the future) do not appear in the list (`Commands/economy.py:676-679`, `Commands/economy.py:1294-1298`).
11. **`cog_check` sends a message on every banned attempt:** With no rate limit, when a banned user spams commands a message is posted to the channel every time (`Commands/economy.py:209-211`).
12. **Concurrent inventory writes rely on the held snapshot:** `set_inventory_item` writes an absolute amount; `use`, `marry`, `farm_plant`, `farm_harvest` derive the amount from the `inv` dict read earlier (`Commands/economy.py:501-502`, `Commands/economy.py:702`, `Commands/economy.py:1240`, `Commands/economy.py:1381`, `Commands/economy.py:1445`). Since the author lock serialises the same user's commands, the main protection in this file is the lock (`Commands/economy.py:122-124`).
13. **`on_message` does not pass through the eco-ban check:** The listener is not subject to `cog_check`; a banned user who owns `master_crown` can trigger the praise and the timestamp is updated (`Commands/economy.py:223-254`).
14. **Docstring/usage mismatches:** Some command docstrings do not show the real command path (`` f.color `` for `perk color`, `` f.plant `` etc. for the farm subcommands); since the help texts come from the body rather than the decorator, the inconsistency can reach the user (`Commands/economy.py:268-271`, `Commands/economy.py:1366-1369`).

---

## 02 — `Commands/leveling.py`: Level (XP) System

> Source and sole criterion of truth: `Commands/leveling.py` (1441 lines). Every claim in this part is referenced with its relevant line range; the reference format is `Commands/leveling.py:<line>`. The code was not changed in this task.
> Scope count: the file contains 7 classes (`Leveling`, `LeaderboardView`, `RankConfirmView`, `RankColorModal`, `RankRewardModal`, `RankXpModal`, `RankPanelView`) and 85 `def`/`async def` definitions (including nested helpers); this section covers all of them. `setup()` registers the cog: `Commands/leveling.py:1440-1441`.

### 1. The module's role and architecture

- This module is the server (guild) scoped XP/level system, and its file header states that it is SQLite-backed: `Commands/leveling.py:3-13`.
- The header lists the core data tables as `levels` (`user_id, guild_id, xp, level, message_count`), `level_rewards` (`guild_id, level, role_id`), `level_ignores` (`guild_id, channel_id`) and `level_settings` (`guild_id, level_channel_id, min_xp, max_xp`): `Commands/leveling.py:7-11`. However, the code also uses the `level_multipliers`, `global_profiles` and `upload_tokens` tables; the header does not list these three: `Commands/leveling.py:443`, `Commands/leveling.py:500`, `Commands/leveling.py:509-514`.
- If Pillow is absent, the `rank` command returns a text embed instead of an image: `Commands/leveling.py:13`, `Commands/leveling.py:34-38`, `Commands/leveling.py:725-733`.
- External dependencies: the permission checks `kumiho_check` and `kumiho_app_check` in `core.checks` (only the first is used in this file), and `core.embed.EmbedBuilder` is imported for embed message generation: `Commands/leveling.py:16-17`. Although `kumiho_app_check` is imported, it is not used in any decorator in the file: `Commands/leveling.py:16`.
- The cog is a subclass of `commands.Cog`; its category is assigned twice, both as a class attribute and inside `__init__`, as `"Gelişim ve Ekonomi"` / `"⭐"`: `Commands/leveling.py:366-377`.

#### 1.1 Layers

1. **Pure helpers** (independent of DB/Discord, shared by panel modals and commands): XP arithmetic, HEX and snowflake parsing: `Commands/leveling.py:45-110`.
2. **Synchronous Pillow drawing helpers** (`*_sync`): level-up card, leaderboard image, rank card; because this is CPU work, callers run them with `asyncio.to_thread`: `Commands/leveling.py:531-533`, `Commands/leveling.py:602-608`, `Commands/leveling.py:1125-1130`.
3. **The `Leveling` cog**: RAM caches, DB helpers, the XP-gain core (`add_xp`), listeners, text commands: `Commands/leveling.py:366-1046`.
4. **Interaction layer**: `LeaderboardView` (paginated table), `RankPanelView` (button panel), three modals and the confirmation view: `Commands/leveling.py:1048-1437`.

#### 1.2 Cog state (RAM)

`__init__` sets up the following state: not `Uzaklaştırma` but the XP cooldown dictionary `_xp_cd: dict[str,float]` (documented as key `user_id_str` but actually uses `guild_id:user_id` — see §6), `voice_sessions: dict[int, tuple[int,float]]` (`user_id -> (guild_id, join_time)`), `ignored_channels: set[str]` (`"guild_id:channel_id"`), `level_rewards` (`guild_id -> {level: role_id}`), `level_settings` (`guild_id -> {"channel_id", "min_xp", "max_xp"}`), `level_multipliers` (`guild_id -> {role_id: multiplier}`): `Commands/leveling.py:374-389`.

- `cog_load`: starts two background tasks, calls the table setup, and loads the caches: `Commands/leveling.py:391-396`.
- `cog_unload`: cancels both tasks: `Commands/leveling.py:398-400`.
- The `db` property returns `self.bot.db`; all DB access in the file goes through it: `Commands/leveling.py:409-411`.

#### 1.3 Cache synchronization

- The body of `_ensure_level_tables()` is `pass`; this means the tables are not created in this file but are assumed to exist: `Commands/leveling.py:415-416`.
- `_load_caches()` reloads all caches from scratch with four queries: `level_ignores` → `ignored_channels`, `level_rewards` → `level_rewards`, `level_settings` → `level_settings` (`None` if `level_channel_id` is empty), `level_multipliers` → `level_multipliers`: `Commands/leveling.py:418-449`.
- Almost every write command calls `_load_caches()` at the end to refresh the caches: `Commands/leveling.py:788`, `Commands/leveling.py:801`, `Commands/leveling.py:835`, `Commands/leveling.py:846`, `Commands/leveling.py:881`, `Commands/leveling.py:895`, `Commands/leveling.py:912`, `Commands/leveling.py:923`, `Commands/leveling.py:942`, `Commands/leveling.py:1282`. This is a full reload; there is no incremental update: `Commands/leveling.py:418-449`.
- If there is no row on the DB side, the cache defaults are used: the message XP range defaults `min_xp=15`, `max_xp=25` are given in the `_get_setting` call: `Commands/leveling.py:451-456`, `Commands/leveling.py:651-652`. `_get_setting(guild_id, key, default)` returns the cached value if present and not `None`, otherwise the default: `Commands/leveling.py:451-456`.

### 2. XP formulas (verbatim from the code)

#### 2.1 XP required per level

```python
def _get_xp_needed(level: int) -> int:
    return 100 * (level ** 2) + 100
```

Source: `Commands/leveling.py:41-42`. That is, to go from level `L` to `L+1`, the XP at that level must be `100*L² + 100` (e.g. level 0 → 100, level 1 → 200, level 2 → 500).

#### 2.2 Manual XP add/remove arithmetic — `compute_xp_after`

```python
def compute_xp_after(xp: int, level: int, delta: int) -> tuple[int, int]:
    """XP ekle/çıkar aritmetiği: (yeni_xp, yeni_level)."""
    new_xp = xp + delta
    new_level = level
    if delta > 0:
        while new_xp >= _get_xp_needed(new_level):
            new_xp -= _get_xp_needed(new_level)
            new_level += 1
    elif delta < 0:
        while new_xp < 0:
            if new_level == 0:
                new_xp = 0
                break
            new_level -= 1
            new_xp += _get_xp_needed(new_level)
    return new_xp, new_level
```

Source: `Commands/leveling.py:49-64`. Properties:

- With a positive delta, multi-level ups are handled with a loop (leftover XP is carried over): `Commands/leveling.py:53-56`.
- With a negative delta, if XP drops negative the level is lowered and the lowered level's `needed` value is added back to XP; at level 0 XP is pinned to 0: `Commands/leveling.py:57-63`.
- The comment at the top of the file says this function is the copy shared with the panel of the old `level add`/`level remove` loops: `Commands/leveling.py:45-47`.

#### 2.3 Message and voice XP gain

- Message XP: `base_xp = random.randint(min_xp, max_xp)`; if `max_xp < min_xp`, `max_xp` is set to `min_xp`: `Commands/leveling.py:651-654`.
- Voice XP: the session duration is converted to minutes; the comment reads "1 min = 1 XP" and `add_xp(member, duration_mins, is_voice=True, voice_minutes=duration_mins)` is called: `Commands/leveling.py:685-688`. The same formula is used in periodic synchronization: `Commands/leveling.py:696-702`.
- Role multipliers: the multipliers of the member's roles that are defined in `level_multipliers` are **multiplied** on top of each other and the result is truncated with `int()`: `Commands/leveling.py:539-546`.
- Automatic level-up (inside `add_xp`) handles a single level: if `new_xp >= needed`, `new_level = level + 1` and `leftover_xp = new_xp - needed` are written; there is no loop, so a large XP gain in a single call does not skip multiple levels: `Commands/leveling.py:575-583`. This differs from `compute_xp_after`'s looping behavior: `Commands/leveling.py:54-56`.

#### 2.4 Ranking and progress ratios

- Rank position: the result of the query `SELECT COUNT(*) ... WHERE guild_id=? AND (level > ? OR (level = ? AND xp > ?))` plus 1: `Commands/leveling.py:492-496`.
- Rank card bar ratio: `ratio = xp / needed`, clamped to the `0.0–1.0` range: `Commands/leveling.py:351-353`.
- XP leaderboard ratio: `xp / needed` (clamping is done in the drawing with `min(row["ratio"], 1.0)`): `Commands/leveling.py:1120`, `Commands/leveling.py:253-256`.
- Voice leaderboard ratio (arbitrary scale): `min(mins / 600, 1.0)`; the comment says "arbitrary max scale": `Commands/leveling.py:1113`.
- Voice duration in hours display: `h = mins // 60`: `Commands/leveling.py:1110-1112`.

### 3. Module-level functions

| Function | What it does | Who calls it | Input → Output |
|---|---|---|---|
| `_get_xp_needed(level)` | XP required to level up: `100*level²+100` | `compute_xp_after`, `add_xp`, `rank`, leaderboard/rank drawings, XP commands: `Commands/leveling.py:54`, `Commands/leveling.py:573`, `Commands/leveling.py:720`, `Commands/leveling.py:1033`, `Commands/leveling.py:1118`, `Commands/leveling.py:1363` | `int` → `int` (`Commands/leveling.py:41-42`) |
| `compute_xp_after(xp, level, delta)` | After add/remove, `(new_xp, new_level)`; multi-level up/down loop | `_apply_xp_delta`, hence `level add/remove` and `RankXpModal`: `Commands/leveling.py:474`, `Commands/leveling.py:1323` | `(int,int,int)` → `tuple[int,int]` (`Commands/leveling.py:49-64`) |
| `parse_hex_color(raw)` | Validates with the `#RGB`/`#RRGGBB` regex, returns as-is (the first form after strip) if valid, otherwise `None` | `RankColorModal.on_submit`: `Commands/leveling.py:1236` | `str` → `str\|None` (`Commands/leveling.py:67-75`) |
| `_parse_snowflake_ref(raw)` | Extracts a snowflake from a `<@&123>`, `<@!123>`, `<@123>` mention or from plain ID text; for a plain ID, the text after removing non-digits must be the same as the original | `parse_role_ref`, `parse_member_ref`: `Commands/leveling.py:93`, `Commands/leveling.py:107` | `str` → `int\|None` (`Commands/leveling.py:78-86`) |
| `parse_role_ref(raw, guild)` | Tries a snowflake first (`guild.get_role`); if not found, looks for an exact name match in `guild.roles` (leading `@` is trimmed) | `RankRewardModal.on_submit`: `Commands/leveling.py:1271` | `(str, Guild)` → `Role\|None` (`Commands/leveling.py:89-100`) |
| `parse_member_ref(raw, guild)` | Resolves the snowflake and finds the member with `guild.get_member`; `None` if there is no snowflake (no lookup by name) | `RankXpModal.on_submit`: `Commands/leveling.py:1309` | `(str, Guild)` → `Member\|None` (`Commands/leveling.py:103-110`) |
| `_generate_levelup_card_sync(member_name, avatar_bytes, new_level, user_id)` | Produces an 800×250 level-up card PNG `BytesIO`; `None` if Pillow is missing | Via `add_xp`, with `asyncio.to_thread`: `Commands/leveling.py:602-608` | `(str, bytes, int, str)` → `BytesIO\|None` (`Commands/leveling.py:112-159`) |
| `_generate_leaderboard_image_sync(lb_data, guild_name, lb_type)` | Produces the leaderboard PNG; `None` if Pillow is missing | `LeaderboardView.get_page_content`: `Commands/leveling.py:1125-1130` | `(list, str, str)` → `BytesIO\|None` (`Commands/leveling.py:161-263`) |
| `_render_rank_card_sync(member, guild_id, xp, level, rank_pos, avatar_bytes, global_prof)` | Draws a 900×250 rank card | Via `_render_rank_card`, with `asyncio.to_thread`: `Commands/leveling.py:531-533` | Output `BytesIO`; if Pillow is missing, the guard is in the caller: `Commands/leveling.py:265-363`, `Commands/leveling.py:520-521` |

Nested helpers:

- `_hex_to_rgb(h, fallback)` exists as two separate definitions, in the leaderboard drawing and in the rank card drawing; it trims `#` and converts a 6-digit HEX to an RGBA/RGB tuple, returning the fallback on error: `Commands/leveling.py:198-204`, `Commands/leveling.py:280-285`.
- `is_eligible(vs)` is the voice eligibility predicate: `Commands/leveling.py:666-672` (see §6.2).
- `_do_confirm(_interaction)` is defined in two places: the role reward write (`Commands/leveling.py:1277-1283`) and the XP delta application (`Commands/leveling.py:1322-1331`); both are passed as a callback to `RankConfirmView`: `Commands/leveling.py:1291`, `Commands/leveling.py:1339`.

### 4. The `Leveling` cog — methods

#### 4.1 Lifecycle and tasks

| Method | What it does | Caller / trigger |
|---|---|---|
| `__init__(bot)` | Sets up the cooldown dictionary, voice sessions, and the four caches: `Commands/leveling.py:374-389` | `setup()`: `Commands/leveling.py:1440-1441` |
| `cog_load()` | Starts the `cleanup_xp_cd` and `sync_voice_times` tasks; runs `_ensure_level_tables` + `_load_caches`: `Commands/leveling.py:391-396` | discord.py |
| `cog_unload()` | Cancels the two tasks: `Commands/leveling.py:398-400` | discord.py |
| `cleanup_xp_cd` (`@tasks.loop(minutes=10)`) | Deletes `_xp_cd` entries older than 60 seconds: `Commands/leveling.py:402-407` | Task loop; started by `cog_load`: `Commands/leveling.py:392` |
| `db` (property) | Returns `self.bot.db`: `Commands/leveling.py:409-411` | All DB calls inside the cog |
| `sync_voice_times` (`@tasks.loop(minutes=60)`) | Writes the elapsed minutes of open voice sessions as XP and resets the session start to now: `Commands/leveling.py:690-704` | Task loop; started by `cog_load`: `Commands/leveling.py:393` |

#### 4.2 DB and cache helpers

| Method | What it does | Parameters → Return | Who calls it |
|---|---|---|---|
| `_ensure_level_tables()` | Empty body (`pass`); creates no tables: `Commands/leveling.py:415-416` | `()` → `None` | `cog_load`: `Commands/leveling.py:395` |
| `_load_caches()` | Fills the caches from the four tables: `Commands/leveling.py:418-449` | `()` → `None` | `cog_load` and every write command/modal: `Commands/leveling.py:396`, `Commands/leveling.py:1282` |
| `_get_setting(guild_id, key, default)` | Returns the non-`None` cached value, otherwise the default: `Commands/leveling.py:451-456` | `(str,str,any)` → value | `add_xp` (channel), `on_message` (`min_xp`/`max_xp`): `Commands/leveling.py:585`, `Commands/leveling.py:651-652` |
| `_apply_xp_delta(guild_id, user_id, delta)` | Manual XP: if `delta>0` the profile is created with `INSERT OR IGNORE`; `None` if there is no profile; the result of `compute_xp_after` is `UPDATE`d. Return `(new_xp, new_level)`: `Commands/leveling.py:458-479` | `(str,str,int)` → `tuple\|None` | `level add/remove` commands and `RankXpModal._do_confirm`: `Commands/leveling.py:1031`, `Commands/leveling.py:1042`, `Commands/leveling.py:1323` |
| `_fetch_rank_data(user_id, guild_id)` | Creates the profile with `INSERT OR IGNORE` if missing, reads `(xp, level)`, computes the rank with `COUNT(*)`, returns `(xp, level, rank+1)`: `Commands/leveling.py:481-496` | `(str,str)` → `tuple[int,int,int]` | `rank` command and panel buttons: `Commands/leveling.py:719`, `Commands/leveling.py:1371`, `Commands/leveling.py:1382` |
| `_set_rank_color(user_id, hex_code)` | `INSERT ... ON CONFLICT(user_id) DO UPDATE SET color_hex=...` into `global_profiles`: `Commands/leveling.py:498-502` | `(str,str)` → `None` | `rank_color` command and `RankColorModal`: `Commands/leveling.py:980`, `Commands/leveling.py:1242` |
| `_create_rank_bg_token(user_id)` | Generates a UUID token, deletes expired **or** old tokens belonging to the same user, adds a new 15-minute (`+900`) token: `Commands/leveling.py:504-516` | `(str)` → `str` (token) | `level rank_bg` command and panel `btn_bg`: `Commands/leveling.py:952`, `Commands/leveling.py:1413` |
| `_render_rank_card(member, guild_id, xp, level, rank_pos)` | `None` if Pillow is missing; fetches the `global_profiles` row and the 256px avatar bytes and runs `_render_rank_card_sync` in a thread: `Commands/leveling.py:518-533` | → `BytesIO\|None` | `rank` command, panel `btn_card`: `Commands/leveling.py:723`, `Commands/leveling.py:1372` |
| `add_xp(member, xp_gain, is_voice=False, voice_minutes=0, fallback_channel=None)` | Core XP gain; see §5 | → `None` | `on_message`, voice listener, `sync_voice_times`: `Commands/leveling.py:657`, `Commands/leveling.py:688`, `Commands/leveling.py:702` |

### 5. The `add_xp` core flow

1. Role multipliers are applied on top of each other and `xp_gain` is truncated to an integer: `Commands/leveling.py:539-546`.
2. If the profile is missing, it is created with `INSERT OR IGNORE INTO levels (user_id, guild_id, xp, level, message_count) VALUES (?, ?, 0, 0, 0)`: `Commands/leveling.py:548-552`.
3. If voice, `xp = xp + ?`, `voice_time = voice_time + voice_minutes`; otherwise `xp = xp + ?`, `message_count = message_count + 1`: `Commands/leveling.py:554-563`.
4. The profile is read; if missing, it silently returns: `Commands/leveling.py:565-569`.
5. If `new_xp >= _get_xp_needed(level)`, a single level is skipped and the remaining XP is written: `Commands/leveling.py:573-583`.
6. Announcement channel priority: if `level_settings.channel_id` exists, that channel; otherwise, and if not voice, `fallback_channel` (the channel the message came from): `Commands/leveling.py:585-591`.
7. If there is a channel, the level-up card is generated in a thread; if there is a card, file+text is sent, otherwise (no Pillow) a green embed is sent: `Commands/leveling.py:596-622`. A sending error is logged and the flow does not stop: `Commands/leveling.py:623-624`.
8. If the new level is defined in `level_rewards`, the role is given to the member with `add_roles(role, reason="Level role reward")`; if the role cannot be found or an error occurs, it is silently skipped: `Commands/leveling.py:626-633`.

Notes: A level reward is given only if it corresponds **exactly to the new level**; rewards for previous levels are not revoked: `Commands/leveling.py:626-633`. The reward block runs **after** the announcement `try/except`, so the role attempt is made even if the announcement fails: `Commands/leveling.py:623-633`.

### 6. Listeners and tasks

#### 6.1 `on_message` — message XP

- Bot authors and non-guild (DM) messages are excluded: `Commands/leveling.py:637-638`.
- If the channel is in the `ignored_channels` set (`"guild:channel"`), no XP is given: `Commands/leveling.py:642-643`.
- Per-user 60-second cooldown: key `"{guild_id}:{author.id}"`; if the time has not elapsed, return; if it has, write now: `Commands/leveling.py:645-649`. (That is, the cooldown is **guild-scoped**, not just `user_id`.)
- `min_xp`/`max_xp` are taken from the cache (defaults 15/25), the range is fixed, base XP is produced with `random.randint`, and `add_xp(..., fallback_channel=message.channel)` is called: `Commands/leveling.py:651-657`.

#### 6.2 `on_voice_state_update` — voice eligibility and session

- Bots and non-guild states are excluded: `Commands/leveling.py:661-662`.
- `is_eligible(vs)`: not eligible if there is no channel or if in the AFK channel; if self-deafened (`self_deaf`) or server-deafened (`deaf`), eligible only if streaming (`self_stream`) or video (`self_video`) is on: `Commands/leveling.py:666-672`.
- If eligibility **started**, the session is opened as `voice_sessions[member.id] = (guild.id, time.time())`; **if it ended**, the session is pulled, the duration is converted to minutes, and if `> 0`, XP is written: `Commands/leveling.py:677-688`. The key is only `member.id`; the guild is not part of the key: `Commands/leveling.py:383`, `Commands/leveling.py:679`.
- In states such as a channel change where `before_elig and after_elig`, the session stays as it is (not reset, not closed): `Commands/leveling.py:677-688`.

#### 6.3 Tasks

- `cleanup_xp_cd`: every 10 minutes, deletes cooldown keys older than 60 seconds: `Commands/leveling.py:402-407`.
- `sync_voice_times`: every 60 minutes, finds members in voice, writes the elapsed minutes as XP and resets the start; thus in long sessions XP is processed piecemeal: `Commands/leveling.py:690-704`. If the member/guild cannot be found, that session is left without being reset (retried in the next loop): `Commands/leveling.py:698-704`.

### 7. Commands

Permission note: the internal logic of the `kumiho_check("public")` and `kumiho_check("owner")` decorators is not in this file: `Commands/leveling.py:16`. Below, the "public/owner" label is based only on the decorator argument. `rank` and `rankpanel` also carry `@commands.guild_only()`: `Commands/leveling.py:710`, `Commands/leveling.py:740`. In the other commands there is no explicit `guild_only`; commands that assume a guild (`leaderboard_*`, `level *` subcommands) try to work via `ctx.guild` in a DM: `Commands/leveling.py:997`, `Commands/leveling.py:784-787`.

| Command | Usage | Parameters | Permission / limitation | Flow and DB |
|---|---|---|---|---|
| `rank` | `{prefix}rank [@kullanıcı]` (`Commands/leveling.py:709-714`) | `member: Member = None` (the author if empty) | `guild_only`, cooldown 1/5s/user, `kumiho_check("public")`: `Commands/leveling.py:710-712` | If the target is a bot, "Bots do not earn XP!" is returned: `Commands/leveling.py:716-717` (since this check is before `_fetch_rank_data`, no profile is created for a bot). `(xp, level, rank_pos)` is fetched with `_fetch_rank_data`: `Commands/leveling.py:719`. The card is generated inside `ctx.typing()`: `Commands/leveling.py:722-723`. If the card is `None`, a text embed (Level/Rank/XP Progress + avatar thumbnail) is sent, otherwise the `rank-{member.id}.png` file is sent: `Commands/leveling.py:725-735` |
| `rankpanel` (alias `rank_panel`) | `{prefix}rankpanel` (`Commands/leveling.py:739-744`) | None | `guild_only`, cooldown 1/5s/user, `public`: `Commands/leveling.py:740-742` | The panel embed + `RankPanelView(self, ctx.author.id, is_admin)` is sent; `is_admin` is the author's `guild_permissions.administrator` permission: `Commands/leveling.py:759-760` |
| `level` (group, `invoke_without_command=True`) | `{prefix}level` (`Commands/leveling.py:764-766`) | None | There is **no** check at the group root | `Commands.administration.setup.LevelSetupView` is imported and sent with the setup embed: `Commands/leveling.py:767-773` |
| `level reward_add` (alias `add_reward`, `reward`) | `{prefix}level reward_add <level> <@role>` (`Commands/leveling.py:776-781`) | `level: int=None`, `role: Role=None`; usage text if missing | `kumiho_check("owner")`: `Commands/leveling.py:777` | `INSERT OR REPLACE INTO level_rewards` + `_load_caches` + confirmation message: `Commands/leveling.py:782-789` |
| `level reward_remove` (alias `remove_reward`) | `{prefix}level reward_remove <level>` (`Commands/leveling.py:791-794`) | `level: int=None` | `owner`: `Commands/leveling.py:792` | `DELETE FROM level_rewards WHERE guild_id=? AND level=?` + cache + confirmation: `Commands/leveling.py:795-802` |
| `level reward_list` (alias `rewards`) | `{prefix}level reward_list` (`Commands/leveling.py:804-807`) | None | `owner`: `Commands/leveling.py:805` | `level_rewards` is listed; if there is no role, `ID: ...` is written; if there are no rows, an error text: `Commands/leveling.py:808-821` |
| `level multiplier_add` | `{prefix}level multiplier_add <@role> <multiplier>` (`Commands/leveling.py:824-827`) | `role: Role`, `multiplier: float`; `<=0` is rejected | `owner`: `Commands/leveling.py:825` | `INSERT ... ON CONFLICT(guild_id, role_id) DO UPDATE` + cache: `Commands/leveling.py:828-836` |
| `level multiplier_remove` | `{prefix}level multiplier_remove <@role>` (`Commands/leveling.py:838-841`) | `role: Role` | `owner`: `Commands/leveling.py:839` | `DELETE FROM level_multipliers` + cache: `Commands/leveling.py:842-847` |
| `level multiplier_list` | `{prefix}level multiplier_list` (`Commands/leveling.py:849-852`) | None | `owner`: `Commands/leveling.py:850` | Listing with `ORDER BY multiplier DESC`; if none, an error text: `Commands/leveling.py:853-867` |
| `level ignore_add` (alias `ignore`) | `{prefix}level ignore_add [<#kanal>]` (`Commands/leveling.py:870-875`) | `channel: TextChannel=None` (the current channel if empty) | `owner`: `Commands/leveling.py:871` | `INSERT OR IGNORE INTO level_ignores` + cache: `Commands/leveling.py:876-882` |
| `level ignore_remove` (alias `unignore`) | `{prefix}level ignore_remove [<#kanal>]` (`Commands/leveling.py:884-889`) | `channel=None` → current channel | `owner`: `Commands/leveling.py:885` | `DELETE FROM level_ignores` + cache: `Commands/leveling.py:890-896` |
| `level channel` (group) | `{prefix}level channel` (`Commands/leveling.py:899-901`) | None | No check in the group; usage text only: `Commands/leveling.py:902` | No DB write: `Commands/leveling.py:900-902` |
| `level channel set` | `{prefix}level channel set <#kanal>` (`Commands/leveling.py:904-907`) | `channel: TextChannel` | `owner`: `Commands/leveling.py:905` | Upsert into `level_settings` (`level_channel_id`) + cache: `Commands/leveling.py:908-913` |
| `level channel remove` | `{prefix}level channel remove` (`Commands/leveling.py:915-918`) | None | `owner`: `Commands/leveling.py:916` | `level_channel_id = NULL` UPDATE + cache; if there is no row, the UPDATE changes nothing but the success message is still sent: `Commands/leveling.py:919-924` |
| `level xp_rate` (group) | `{prefix}level xp_rate` (`Commands/leveling.py:926-928`) | None | No check in the group; usage text only: `Commands/leveling.py:929` | No DB write: `Commands/leveling.py:927-929` |
| `level xp_rate set` | `{prefix}level xp_rate set <min> <max>` (`Commands/leveling.py:931-934`) | `min_xp: int`, `max_xp: int`; condition `min>=0, max>=min` | `owner`: `Commands/leveling.py:932` | `level_settings` upsert (`min_xp`, `max_xp`) + cache: `Commands/leveling.py:935-943` |
| `level rank_bg` | Usage is not specified in help (the docstring is a descriptive sentence) (`Commands/leveling.py:946-950`) | None | `public`, cooldown 1/10s/user: `Commands/leveling.py:947-948` | A token is generated; on error, log + error message; the link `https://kyrik.duckdns.org/upload/{token}` is sent by DM, and if DMs are closed (`Forbidden`) it is dropped as a message visible in the channel for 60 seconds: `Commands/leveling.py:951-971` |
| `level rank_color` | `{prefix}... #FF0000` example in the docstring (`Commands/leveling.py:973-976`) | `hex_code: str` required | `public`: `Commands/leveling.py:974` | Validation is only `startswith("#")` and length 4/7: `Commands/leveling.py:977-978`. `global_profiles.color_hex` is updated with `_set_rank_color`: `Commands/leveling.py:980-981` |
| `leaderboard_xp` (alias `lb_xp`, `xplb`, `ranktop`, `toprank`) | `{prefix}leaderboard_xp` (`Commands/leveling.py:986-990`) | None | Cooldown 1/5s/user, `public`: `Commands/leveling.py:987-988` | `levels LEFT JOIN global_profiles`, `ORDER BY level DESC, xp DESC`; error if there are no rows; `LeaderboardView.start()` is called: `Commands/leveling.py:991-1003` |
| `leaderboard_voice` (alias `lb_vc`, `lbvc`, `sestop`, `ses_top`, `ses_rank`) | `{prefix}leaderboard_voice` (`Commands/leveling.py:1005-1009`) | None | Cooldown 1/5s/user, `public`: `Commands/leveling.py:1006-1007` | With the `voice_time > 0` filter, `ORDER BY voice_time DESC`; error if there are no rows; the view is started: `Commands/leveling.py:1010-1022` |
| `level add` | `{prefix}level add @kullanıcı <miktar>` (`Commands/leveling.py:1024-1027`) | `member: Member`, `amount: int`; `<=0` is rejected | `@commands.has_permissions(administrator=True)` (different from the `owner` check in the other management commands): `Commands/leveling.py:1025` | `_apply_xp_delta(..., +amount)`; the result is unpacked as `(new_xp, current_level)` (no `None` check — since a positive delta creates the profile): `Commands/leveling.py:1028-1033` |
| `level remove` | `{prefix}level remove @kullanıcı <miktar>` (`Commands/leveling.py:1035-1038`) | `member`, `amount`; `<=0` is rejected | `has_permissions(administrator=True)`: `Commands/leveling.py:1036` | `_apply_xp_delta(..., -amount)`; if `None`, the "sistemde hiç XP'si yok" message: `Commands/leveling.py:1039-1046` |

Number of covered command callbacks: 22 (`rank`, `rankpanel`, `level` group root, 3 rewards, 3 multipliers, 2 ignores, `channel` group + `set`/`remove`, `xp_rate` group + `set`, `rank_bg`, `rank_color`, `leaderboard_xp`, `leaderboard_voice`, `level add`, `level remove`): `Commands/leveling.py:709-1046`.

Important permission inconsistency: while role reward/XP operations via text require `owner` (or the `administrator` permission), the panel path determines admin with `guild_permissions.administrator` and can perform the same DB writes with modal confirmation (see §9): `Commands/leveling.py:759`, `Commands/leveling.py:1031-1042`, `Commands/leveling.py:1277-1283`, `Commands/leveling.py:1322-1331`.

### 8. Rank card and image generation

#### 8.1 `_render_rank_card` (async wrapper) → `_render_rank_card_sync`

- The wrapper returns `None` if Pillow is missing; reads `color_hex, bar_color, border_color, border_width, overlay_opacity, name_color, blur_amount` from `global_profiles`; tries to read the avatar as a 256px PNG (error swallowed); hands the synchronous drawing to a thread: `Commands/leveling.py:518-533`.
- The color/visual settings chain: `bar_hex = bar_color or color_hex or "#10B981"`; `border_hex` default `"#00C8FF"`; `border_width` default 6; `overlay_opacity` default 60; `name_color` default `"#FFFFFF"`; `blur_amount` default 0: `Commands/leveling.py:267-278`. Values fall back to the default if `global_prof` is missing or the field is falsy (e.g. `border_width=0` also becomes 6): `Commands/leveling.py:274-276`.
- The size is 900×250: `Commands/leveling.py:291`. The background file is looked up under `<workspace>/../foxy-bg/{member.id}.png`; if present, it is fitted to 900×250 with `ImageOps.fit` and, if `blur_amount>0`, a Gaussian blur is applied; if missing or cannot be opened, a `(15,23,42,255)` navy canvas is built: `Commands/leveling.py:293-307`.
- A black overlay with alpha value `int(ov_opacity * 2.55)` is placed on top: `Commands/leveling.py:311-313`.
- The avatar is 180px, with a circular mask, pasted at `(35, (250-180)//2)`; around it an ellipse of thickness `bwidth` in `border_color` is drawn: `Commands/leveling.py:316-332`.
- Fonts `Data/fonts/Roboto-Bold.ttf` (57 name, 45 level) and `Roboto-Medium.ttf` (24 XP) are tried; on error it is logged and falls back to `ImageFont.load_default()`: `Commands/leveling.py:334-342`.
- Name at `(250,40)`, top-right `Lvl {level} | #{rank_pos}`, bar `(250,150)` 600×30 rounded rectangle; fill with the `xp/needed` ratio: `Commands/leveling.py:344-358`.

#### 8.2 `_generate_levelup_card_sync`

- 800×250 canvas; background again `../foxy-bg/{user_id}.png` (the same navy if missing), `(0,0,0,150)` overlay: `Commands/leveling.py:116-130`.
- Avatar 180px circular, green `(16,185,129)` ring (width=6); fonts `Data/fonts/Roboto-Black.ttf` 65 and `Roboto-Bold.ttf` 40, error log + default font: `Commands/leveling.py:133-151`.
- Texts: `"LEVEL UP!"` and `"{member_name} \nSeviye {new_level} ulaştı!"`: `Commands/leveling.py:153-154`.
- Returns `None` if Pillow is missing (even though the type hint says `BytesIO`): `Commands/leveling.py:112-114`.

#### 8.3 `_generate_leaderboard_image_sync` and `LeaderboardView.get_page_content`

- Canvas width 800; height `80 + satır*70 + 20`; background `(24,24,27)`: `Commands/leveling.py:165-173`.
- Fonts are tried from OS-specific fixed paths: on Windows `C:\Windows\Fonts\segoeuib.ttf`/`segoeui.ttf`, otherwise DejaVu paths; on error, the default font: `Commands/leveling.py:175-189`.
- Title `"{guild_name} - {'XP'|'Ses'} Sıralaması"`: `Commands/leveling.py:191-192`.
- Per row: `#rank` (in the bar color), 46px circular avatar, name (name_color), on the right `Lvl X` or, for voice, `"N Saat"`, below it the progress text and an 8px bar (ratio above): `Commands/leveling.py:194-258`. The in-row `_hex_to_rgb` fallbacks are `(180,180,180)`/`(255,255,255)`: `Commands/leveling.py:198-208`.
- `get_page_content` resolves member/avatar (64px PNG) for each row, writes `"Bilinmeyen (ID: ...)"` if there is no member, swallows avatar errors: `Commands/leveling.py:1089-1099`. For an XP row, `level/ratio/progress_text` are prepared, for a voice row `voice_hrs/ratio/progress_text` (`"{mins} Dakika"`): `Commands/leveling.py:1109-1121`. Then the image is generated in a thread; returns `None` if there is no `buf`: `Commands/leveling.py:1125-1134`.

### 9. Interaction layer (Views and Modals)

#### 9.1 `LeaderboardView` (`timeout=180`)

Constructor inputs: `ctx, rows, lb_type="xp", per_page=10, sender=None, guild=None, author_id=None, ephemeral=False`; `sender/guild/author_id` exist so that on the panel (interaction) path `interaction.followup.send` can be used instead of `ctx.send`: `Commands/leveling.py:1049-1064`. `total_pages = max(1, (len(rows)-1)//per_page + 1)`: `Commands/leveling.py:1058`.

| Method | Behavior |
|---|---|
| `on_timeout()` | Disables all buttons and tries to edit the message; `HTTPException` is swallowed: `Commands/leveling.py:1066-1073` |
| `_send(**kwargs)` | Calls `sender` if present; otherwise drops `ephemeral` and uses `ctx.send`: `Commands/leveling.py:1074-1078` |
| `update_buttons()` | `prev` disabled on the first page, `next` disabled on the last page: `Commands/leveling.py:1080-1082` |
| `get_page_content()` | see §8.3: `Commands/leveling.py:1084-1134` |
| `start()` | First a "Tablo yükleniyor..." message deleted after 10 seconds; if there is an image, a message with the view and page info, otherwise an ephemeral "Pillow kurulu mu?" error: `Commands/leveling.py:1136-1146` |
| `prev_btn` / `next_btn` | Only the opener (author_id) can use them; otherwise an ephemeral refusal. Changes the page and edits the image: `Commands/leveling.py:1148-1156`, `Commands/leveling.py:1178-1186` |
| `find_me_btn` ("Beni Bul") | Searches for the author in `rows`; if absent, "Henüz sıralamada değilsin"; if present, goes to their page: `Commands/leveling.py:1158-1176` |

#### 9.2 `RankPanelView` (`timeout=180`)

- `interaction_check` accepts only the panel owner's interaction (no message is sent to anyone else, silent refusal): `Commands/leveling.py:1354-1355`. Note: the modal-opening buttons work because they pass this `interaction_check` **after** it; for non-admins the reward/XP buttons are disabled at the constructor stage: `Commands/leveling.py:1346-1352`.
- `_xp_embed(member, xp, level, rank_pos)`: produces a text embed with Level/Rank/XP Progress fields: `Commands/leveling.py:1357-1365`.

| Button | Flow |
|---|---|
| `btn_card` "Rank Kartım" | `defer(ephemeral=True)` → `_fetch_rank_data` → `_render_rank_card`; if there is no card, a text embed, otherwise a PNG file (ephemeral followup): `Commands/leveling.py:1367-1376` |
| `btn_xp` "XP Durumum" | `defer` → `_fetch_rank_data` → `_xp_embed` ephemeral: `Commands/leveling.py:1378-1383` |
| `btn_lb` "Liderlik Tablosu" | `defer` → XP ranking query (the same SQL as the text command); error if there are no rows; starts `LeaderboardView(ctx=None, sender=lambda followup ephemeral, guild, author_id, ephemeral=True)`: `Commands/leveling.py:1385-1403` |
| `btn_color` "Renk Değiştir" | `send_modal(RankColorModal)`: `Commands/leveling.py:1405-1407` |
| `btn_bg` "Arkaplan Yükle" | `defer` → token generation (error log+ephemeral error) → ephemeral embed+URL button with the same upload link (no DM path): `Commands/leveling.py:1409-1425` |
| `btn_reward` "Rol Ödülü Ekle" | `send_modal(RankRewardModal)`: `Commands/leveling.py:1427-1429` |
| `btn_xp_add` "XP Ekle" | `send_modal(RankXpModal(cog, "add"))`: `Commands/leveling.py:1431-1433` |
| `btn_xp_remove` "XP Çıkar" | `send_modal(RankXpModal(cog, "remove"))`: `Commands/leveling.py:1435-1437` |

#### 9.3 Modals and confirmation

- `RankColorModal`: single field `hex_input` (required, max 7). If `parse_hex_color` fails, an ephemeral error; if it succeeds, `defer` + `_set_rank_color` + a confirmation embed: `Commands/leveling.py:1223-1248`.
- `RankRewardModal`: fields `level_input` (max 6) and `role_input` (max 100). A level of `int<0` or a parse error is rejected; the role is resolved with `parse_role_ref`. `_do_confirm` does the same `INSERT OR REPLACE INTO level_rewards` + `_load_caches` as the text command; `RankConfirmView` asks for confirmation first: `Commands/leveling.py:1251-1291`.
- `RankXpModal`: fields `user_input` (max 100, `parse_member_ref`) and `amount_input` (max 12, `>0` required). `delta = +amount` (`add`) or `-amount` (`remove`); `_do_confirm` calls `_apply_xp_delta`, a `None` result becomes text; confirmation again via `RankConfirmView`: `Commands/leveling.py:1294-1339`.
- `RankConfirmView(owner_id, on_confirm)` (`timeout=60`): `interaction_check` refuses if not the owner; the ✅ button closes the buttons, sends the result of `on_confirm(interaction)` as an ephemeral embed and stops the view; ❌ sends "iptal edildi" without any DB write: `Commands/leveling.py:1190-1220`.

### 10. DB schema usage (summary table)

| Table | Reading | Writing |
|---|---|---|
| `levels` | profile/rank/leaderboard: `Commands/leveling.py:469-471`, `Commands/leveling.py:487-495`, `Commands/leveling.py:565-568`, `Commands/leveling.py:991-998`, `Commands/leveling.py:1010-1017` | Automatic XP increase and level: `Commands/leveling.py:549-563`, `Commands/leveling.py:580-583`; manual delta: `Commands/leveling.py:465-478` |
| `level_rewards` | cache: `Commands/leveling.py:424-430`; list: `Commands/leveling.py:808-811` | `INSERT OR REPLACE` / `DELETE`: `Commands/leveling.py:784-787`, `Commands/leveling.py:797-800`, `Commands/leveling.py:1278-1281` |
| `level_ignores` | cache: `Commands/leveling.py:420-421` | `INSERT OR IGNORE` / `DELETE`: `Commands/leveling.py:877-880`, `Commands/leveling.py:891-894` |
| `level_settings` | cache (channel + min/max): `Commands/leveling.py:433-440` | channel upsert, channel NULL, xp_rate upsert: `Commands/leveling.py:908-911`, `Commands/leveling.py:919-922`, `Commands/leveling.py:938-941` |
| `level_multipliers` | cache: `Commands/leveling.py:443-449`; list: `Commands/leveling.py:853-856` | upsert / delete: `Commands/leveling.py:831-834`, `Commands/leveling.py:842-845` |
| `global_profiles` | rank profile and leaderboard colors: `Commands/leveling.py:522-525`, `Commands/leveling.py:992-994`, `Commands/leveling.py:1011-1013` | `color_hex` upsert: `Commands/leveling.py:499-502` |
| `upload_tokens` | — (no order check; there is cleanup) | delete old token + add new one: `Commands/leveling.py:508-515` |

### 11. Error paths

- If Pillow is missing: rank/level-up falls back to a text embed; the leaderboard image cannot be produced and the command path says "Pillow kurulu mu?": `Commands/leveling.py:34-38`, `Commands/leveling.py:615-622`, `Commands/leveling.py:725-733`, `Commands/leveling.py:1146`.
- Avatar read errors are swallowed everywhere and the card is drawn with a plain-color avatar: `Commands/leveling.py:527-530`, `Commands/leveling.py:597-600`, `Commands/leveling.py:1096-1099`, `Commands/leveling.py:221-227`.
- Font loading errors are logged and fall back to the default Pillow font: `Commands/leveling.py:149-151`, `Commands/leveling.py:188-189`, `Commands/leveling.py:340-342`.
- If the background file is corrupt, it is logged and the navy canvas is used (on the level-up path there is not even a log, a silent `except`): `Commands/leveling.py:120-125`, `Commands/leveling.py:303-305`.
- If token generation fails, the command and the panel button return log + an error message to the user: `Commands/leveling.py:951-955`, `Commands/leveling.py:1412-1416`.
- If the level-up announcement cannot be sent, the error is logged and the role reward is still attempted: `Commands/leveling.py:594-633`.
- Role-granting errors are silently swallowed: `Commands/leveling.py:630-633`.
- For users with DMs closed, `rank_bg` drops a 60-second message in the channel: `Commands/leveling.py:967-971`.
- On view timeouts, message edit errors (`HTTPException`) are swallowed: `Commands/leveling.py:1070-1073`.
- Profile not found: `_apply_xp_delta` returns `None` for a negative delta and the callers handle this: `Commands/leveling.py:469-474`, `Commands/leveling.py:1042-1044`, `Commands/leveling.py:1324-1325`. By contrast `add_xp`/`_fetch_rank_data` assume the profile exists after the `INSERT OR IGNORE`; if the row is still missing, the `profile["xp"]` access raises an error: `Commands/leveling.py:491`, `Commands/leveling.py:565-572` (this occurs in case of a DB error).

### 12. Risks and points of attention

1. **Table setup is not in this file.** `_ensure_level_tables` is empty; if the tables do not come from elsewhere, the first cache load and all queries fail: `Commands/leveling.py:415-416`, `Commands/leveling.py:420`, `Commands/leveling.py:424`, `Commands/leveling.py:433`, `Commands/leveling.py:443`.
2. **Automatic level-up is single-level.** Even if message/voice XP suffices for multiple levels at once, only one level is gained; the remaining XP stays above the new level's `needed`: `Commands/leveling.py:575-583`. (The manual path loops: `Commands/leveling.py:54-56`.)
3. **The voice session key does not include the guild.** If the same user is in voice in two servers, a single session record overwrites the other: `Commands/leveling.py:383`, `Commands/leveling.py:679`, `Commands/leveling.py:685`.
4. **Permission inconsistency.** While management writes require `owner`/`administrator` in the text command, on the panel only the guild `administrator` permission suffices and the buttons perform the same writes with modal confirmation: `Commands/leveling.py:777`, `Commands/leveling.py:1025`, `Commands/leveling.py:759`, `Commands/leveling.py:1351-1352`, `Commands/leveling.py:1278-1283`, `Commands/leveling.py:1322-1331`.
5. **The `rank_color` command performs no HEX validation.** Only the `#` prefix and length are checked; while the modal path uses a regex, the command path also writes invalid colors to the DB (falls back in the drawing): `Commands/leveling.py:977-980`, `Commands/leveling.py:70-75`, `Commands/leveling.py:280-285`.
6. **Guild assumption in DM calls.** `leaderboard_xp`, `leaderboard_voice`, and the `level ...` subcommands have no `guild_only`; in a DM, `ctx.guild.id` access raises an error: `Commands/leveling.py:986-988`, `Commands/leveling.py:1005-1007`, `Commands/leveling.py:997`, `Commands/leveling.py:719` (compare: `rank` has `guild_only`: `Commands/leveling.py:710`).
7. **The `level add` result is unpacked without a `None` check.** It is safe in practice because a positive delta creates the profile, but the `_apply_xp_delta` contract can also return `None`: `Commands/leveling.py:461-473`, `Commands/leveling.py:1031-1032`.
8. **Imageless editing in page buttons.** `prev_btn`/`next_btn`/`find_me_btn` try to edit with `attachments=[None]` if `get_page_content` returns `None`; the protection in `start()` does not exist on these paths: `Commands/leveling.py:1156`, `Commands/leveling.py:1176`, `Commands/leveling.py:1186`, `Commands/leveling.py:1139-1146`.
9. **Fixed paths.** The background root is the `../foxy-bg` of the file's parent directory and fonts are expected under `Data/fonts`; moving/renaming silently falls back to the backup view: `Commands/leveling.py:117`, `Commands/leveling.py:146`, `Commands/leveling.py:294`, `Commands/leveling.py:336`. The upload link is also repeated in two places as a fixed domain: `Commands/leveling.py:957`, `Commands/leveling.py:1417`.
10. **Full cache reload cost.** Every write re-reads all four tables; chained management operations cause repeated full loads: `Commands/leveling.py:418-449`.
11. **`level channel remove` reports success for a nonexistent row.** Even if the UPDATE updates no row, a confirmation is sent: `Commands/leveling.py:919-924`.
12. **The token's single-use claim cannot be fully verified from the code.** The user is told it is "tek kullanımlık"; in this file there is no token consumption, only cleanup of expired/old tokens and adding a 15-minute token; consumption is probably on the web side: `Commands/leveling.py:504-515`, `Commands/leveling.py:960`.

### 13. Quick function index

- Module: `_get_xp_needed` (`Commands/leveling.py:41`), `compute_xp_after` (`Commands/leveling.py:49`), `parse_hex_color` (`Commands/leveling.py:70`), `_parse_snowflake_ref` (`Commands/leveling.py:78`), `parse_role_ref` (`Commands/leveling.py:89`), `parse_member_ref` (`Commands/leveling.py:103`), `_generate_levelup_card_sync` (`Commands/leveling.py:112`), `_generate_leaderboard_image_sync` (`Commands/leveling.py:161`), `_render_rank_card_sync` (`Commands/leveling.py:265`).
- `Leveling`: `__init__` (`Commands/leveling.py:374`), `cog_load` (`Commands/leveling.py:391`), `cog_unload` (`Commands/leveling.py:398`), `cleanup_xp_cd` (`Commands/leveling.py:403`), `db` (`Commands/leveling.py:410`), `_ensure_level_tables` (`Commands/leveling.py:415`), `_load_caches` (`Commands/leveling.py:418`), `_get_setting` (`Commands/leveling.py:451`), `_apply_xp_delta` (`Commands/leveling.py:458`), `_fetch_rank_data` (`Commands/leveling.py:481`), `_set_rank_color` (`Commands/leveling.py:498`), `_create_rank_bg_token` (`Commands/leveling.py:504`), `_render_rank_card` (`Commands/leveling.py:518`), `add_xp` (`Commands/leveling.py:535`), `on_message` (`Commands/leveling.py:636`), `on_voice_state_update` (`Commands/leveling.py:660`), `sync_voice_times` (`Commands/leveling.py:691`), commands in §7.
- View/Modal: `LeaderboardView` methods (`Commands/leveling.py:1049-1186`), `RankConfirmView` (`Commands/leveling.py:1193-1220`), `RankColorModal` (`Commands/leveling.py:1231-1248`), `RankRewardModal` (`Commands/leveling.py:1260-1291`), `RankXpModal` (`Commands/leveling.py:1303-1339`), `RankPanelView` (`Commands/leveling.py:1346-1437`), `setup` (`Commands/leveling.py:1440`).

---

## 03 — `Commands/fun.py`: The Fun Cog

> Scope: This part documents only the `Commands/fun.py` file. No code was changed. All technical claims are referenced to the same file in the form `Commands/fun.py:<line>`; claims about behavior outside the file (e.g. the internal workings of `core/checks.py`, `core/utils.py`, the `Economy` cog, and the `bot.db` interface) are limited to what can be seen at the call/import level in this file (Commands/fun.py:10, Commands/fun.py:24, Commands/fun.py:350, Commands/fun.py:753).

### 1. Overview

- The file's own description defines its contents as "tepki GIF'leri, oyunlar, istatistikler, anket vs.": (Commands/fun.py:3-8).
- The file description also says the trivia reward is linked to the economy system via SQL (Commands/fun.py:7).
- The cog class is defined as `Fun(commands.Cog)` and fixes the category name `"Eğlence ve Araçlar"` and the category emoji `"🎮"` (Commands/fun.py:81-83).
- The same category information is also reassigned when the cog instance is created (`__init__`) (Commands/fun.py:88-91).
- The module defines the `Data/answers.json` and `Data/ragepoints.json` paths with the constants `ANSWERS_FILE` and `RAGE_FILE` (Commands/fun.py:30-31); however, in this part only `ANSWERS_FILE` is read, and there is no line using `RAGE_FILE` (Commands/fun.py:94-95).
- `json_load, json_save` are imported from `core.utils` (Commands/fun.py:24); in this part there is no other line using these two names (Commands/fun.py:24).
- `kumiho_check` is imported from `core.checks`, and command permissions are expressed with this decorator's `"public"` / `"owner"` strings (Commands/fun.py:10, Commands/fun.py:167, Commands/fun.py:180).

### 2. Classes

| Class | Line range | What it does | Who creates/calls it |
|---|---|---|---|
| `FunMemberSelectView(discord.ui.View)` | Commands/fun.py:34-78 | A `UserSelect` menu for member selection (60-second timeout); triggers `slap` or another reaction action with the selected member (Commands/fun.py:35-41, Commands/fun.py:52-57) | `Fun.slap` (Commands/fun.py:795) and `Fun._send_reaction` (Commands/fun.py:820) |
| `Fun(commands.Cog)` | Commands/fun.py:81-1019 | The cog housing all of the file's fun commands, helpers, and error handler (Commands/fun.py:81-86) | Module-level `setup(bot)` (Commands/fun.py:1022-1023) |

#### 2.1 `FunMemberSelectView`

| Function | Line | Parameters / return | Description and caller |
|---|---|---|---|
| `__init__(action, cog, ctx, reason=None)` | Commands/fun.py:35-41 | `action: str`, `cog`, `ctx`, `reason: str = None`; no return | Passes the 60-second view timeout to the superclass; stores the `action`, `cog`, `ctx`, `reason`, and initially `None` `message` fields (Commands/fun.py:35-41). Constructed with `reason` in the `slap` context and without `reason` in the `_send_reaction` context (Commands/fun.py:795, Commands/fun.py:820). |
| `on_timeout()` | Commands/fun.py:43-50 | No parameter/return (`async`) | Disables all subcomponents and, if there is a `message`, re-edits the view; `discord.HTTPException` is swallowed (Commands/fun.py:44-50). Called by the discord.py framework on view timeout (Commands/fun.py:43). |
| `select_user(interaction, select)` | Commands/fun.py:58-78 | `interaction: discord.Interaction`, `select: discord.ui.UserSelect`; no return (`async`) | The `UserSelect` callback (Commands/fun.py:52-58). First defers the interaction ephemerally (Commands/fun.py:59); if the interacting user is not the command author, sends an ephemeral refusal message (Commands/fun.py:60-61); if the selected user is not a `discord.Member`, sends a refusal message if there is no server membership (Commands/fun.py:63-67); deletes the menu message (Commands/fun.py:69); if `action == "slap"`, calls `Fun.slap.callback` with `reason`, otherwise calls the relevant cog method's callback via `getattr(cog, action)` and, if the method does not exist, sends a "Bilinmeyen eylem" message to the channel (Commands/fun.py:71-78). |

#### 2.2 `Fun` — helper/lifecycle methods

| Function | Line | Parameters / return | What it does; who calls it |
|---|---|---|---|
| `__init__(bot)` | Commands/fun.py:88-98 | `bot: commands.Bot`; no return | Sets up the category/label fields and `self.bot` (Commands/fun.py:89-91); reads the `Data/answers.json` file with `json.load` and fills the `self.answers` list (Commands/fun.py:94-95); if the file is missing (`FileNotFoundError`), uses the default `["Yes", "No", "Maybe", "Ask again later"]` list and logs a warning (Commands/fun.py:96-98). Called by `setup` as `Fun(bot)` (Commands/fun.py:1023). |
| `cog_command_error(ctx, error)` | Commands/fun.py:100-105 | `ctx: commands.Context`, `error: Exception`; no return (`async`) | The cog-level error handler. If `CommandOnCooldown`, it reports the remaining time to the user in seconds with one decimal; otherwise it logs the error with `log.exception` and sends a generic error message (Commands/fun.py:101-105). Called by the discord.py framework on command errors in this cog (Commands/fun.py:100). |
| `get_reaction_gif(action)` | Commands/fun.py:111-160 | `action: str`; return `str` (GIF URL) (`async`) | Produces the action GIF URL. Selects the otakugifs.xyz path for `lick`/`boop` and the nekos.best path for `hug` and others (Commands/fun.py:141-146), makes a GET with a 5-second timeout (Commands/fun.py:149-150), on a successful response returns `data["url"]` for otakugifs and `results[0]["url"]` for nekos.best (Commands/fun.py:151-157); defines action-based Giphy backup URLs (Commands/fun.py:120-139); if the request/response error is swallowed, returns the action-specific backup, or if that does not exist, the generic Giphy backup (Commands/fun.py:158-160). Callers: `slap` (Commands/fun.py:806), `_send_reaction` (Commands/fun.py:823), `cry` (Commands/fun.py:954), `laugh` (Commands/fun.py:968), `blush` (Commands/fun.py:982), `yeet` (Commands/fun.py:998), `dance` (Commands/fun.py:1012). |
| `_reaction_embed(desc, color)` | Commands/fun.py:779-782 | `desc: str`, `color: tuple`; return `discord.Embed` | Creates an embed with only a description from the given text and RGB triple (Commands/fun.py:779-782). Callers: `slap` (Commands/fun.py:807), `_send_reaction` (Commands/fun.py:825), `cry` (Commands/fun.py:959), `laugh` (Commands/fun.py:973), `blush` (Commands/fun.py:986), `yeet` (Commands/fun.py:1003), `dance` (Commands/fun.py:1017). |
| `_send_reaction(ctx, action, member, self_msg, other_msg, color)` | Commands/fun.py:813-827 | `ctx`, `action`, `member`, `self_msg`, `other_msg`, `color`; return: the view message if there is no member, `None` otherwise (`async`) | The common reaction flow. If there is no `member`, sends the member selection menu (`FunMemberSelectView`) and returns (Commands/fun.py:814-822); otherwise fetches the GIF and, if the target is self, sends an embed with the `self_msg` text, otherwise with the `other_msg` text (Commands/fun.py:823-827). Callers: `hug` (Commands/fun.py:834), `pat` (Commands/fun.py:844), `kiss` (Commands/fun.py:854), `cuddle` (Commands/fun.py:864), `bite` (Commands/fun.py:874), `punch` (Commands/fun.py:884), `poke` (Commands/fun.py:894), `lick` (Commands/fun.py:904), `boop` (Commands/fun.py:914), `tickle` (Commands/fun.py:924), `wave` (Commands/fun.py:934), `highfive` (Commands/fun.py:944). |
| `check(m)` (nested, inside `trivia`) | Commands/fun.py:737-742 | `m: discord.Message`; return `bool` | The trivia answer filter: requires the author to be the command author, the channel to be the same channel, and the content (`upper`) to be `"A"`, `"B"`, `"C"`, or `"D"` (Commands/fun.py:737-742). Called from inside `trivia` with `bot.wait_for("message", check=check, timeout=15.0)` (Commands/fun.py:745). |
| `setup(bot)` (module-level) | Commands/fun.py:1022-1023 | `bot: commands.Bot`; no return (`async`) | Registers the `Fun(bot)` instance with `bot.add_cog` (Commands/fun.py:1022-1023). It is the entry point of the discord.py extension loading contract (Commands/fun.py:1022-1023). |

### 3. Command patterns: permissions, cooldown, and error path

- Most commands in this file carry the `@kumiho_check("public")` and `@commands.cooldown(1, 5.0, commands.BucketType.user)` pair; e.g. `8ball` (Commands/fun.py:165-169), `joke` (Commands/fun.py:235-239), `meme` (Commands/fun.py:506-510) use the same pattern.
- Deviations: `choose` uses a 3-second cooldown (Commands/fun.py:642-646); `trivia` uses a 10-second cooldown (Commands/fun.py:686-690); `say` uses `"owner"` as the permission (Commands/fun.py:179-182); the `rage` group and its subcommands carry no `kumiho_check` decorator in the file (Commands/fun.py:337-338, Commands/fun.py:364, Commands/fun.py:386, Commands/fun.py:412).
- Errors that enter cooldown fall to the cog handler: in the `CommandOnCooldown` case, the remaining time is reported to the user (Commands/fun.py:100-102).
- The cog handler logs errors outside cooldown and sends a general message (Commands/fun.py:103-105); therefore, unexpected errors in commands that do not carry their own `try/except` also turn into this general message (Commands/fun.py:100-105).

### 4. Text commands

#### 4.1 `8ball` — magic 8-ball

- Name/registration: `@commands.command(name="8ball")`; internal function name `_8ball` (Commands/fun.py:165-169).
- Usage/flow: If there is no `question`, it sends a usage message; if there is, it picks a random answer from the `self.answers` list and sends an embed with question/answer fields (Commands/fun.py:169-178).
- Parameters: `ctx`, `*, question: str = None` (Commands/fun.py:169).
- Permission/cooldown: `kumiho_check("public")`, 1 command / 5 seconds / user bucket (Commands/fun.py:167-168).
- External API: None; answers come from a local file or the default list (Commands/fun.py:94-98).
- Error paths: If `self.answers` is empty, `random.choice` raises an error and it falls to the cog general error message; there is no protection specific to this case in the file (Commands/fun.py:173, Commands/fun.py:103-105).

#### 4.2 `say` — making the bot speak / webhook impersonation

- Name/registration: `@commands.command()`; the command name is derived from the function name (`say`) (Commands/fun.py:179-182).
- Usage: `{prefix}say <mesaj>` or `{prefix}say @kullanıcı <mesaj>` (Commands/fun.py:183-185).
- Parameters: `ctx`, `target: str = None`, `*, message: str = None` (Commands/fun.py:182).
- Permission/cooldown: At decorator level there is `@kumiho_check("owner")` and a 1/5 sec/user cooldown (Commands/fun.py:180-181). In addition, inside the body it makes a second authorization calculation with the `OWNER_ID` environment variable, `ctx.bot.is_owner`, and a server owner/admin check (Commands/fun.py:193-196).
- Flow (impersonation path): If `target` can be converted to a member, the user is authorized (`is_authorized`), and `message` is filled, the command deletes the command message (Commands/fun.py:188-202), attempts to read the user's avatar as PNG/256 bytes (Commands/fun.py:204-210), creates the channel webhook with the user's name, sends the message, and deletes the webhook in a `finally` block (Commands/fun.py:212-221).
- Flow (plain path): If the condition is not met, `target` and `message` are combined and sent by the bot itself; deletion of the command message is attempted (Commands/fun.py:228-234).
- External interface: The Discord webhook API (`create_webhook`/`webhook.send`/`webhook.delete`) is used, and an in-file comment states that WebP will produce a 415 error (Commands/fun.py:206-221).
- Error paths: Message deletion errors (`Forbidden`/`NotFound`/`HTTPException`) are swallowed (Commands/fun.py:200-202, Commands/fun.py:231-233); an avatar read error is logged and execution continues with a `None` avatar (Commands/fun.py:208-210); on webhook `Forbidden` or a general exception, the user falls back to a plain bot message (Commands/fun.py:222-227).
- Risk: The authorization condition of the plain path differs from that of the impersonation path; reading the file, the plain path sends a message on behalf of the bot even in an unauthorized call (if there is no `message` or the target is not a member) (Commands/fun.py:198, Commands/fun.py:228-234). Because the outer gate is `kumiho_check("owner")`, who this path is actually open to depends on the semantics of the check outside this file (Commands/fun.py:180).

#### 4.3 `joke` — random joke

- Name/registration: `@commands.command()` (Commands/fun.py:235-239).
- Usage/flow: No parameters; it fetches an `Any?safe-mode` joke from JokeAPI, sends the one-liner if `type == "single"`, otherwise sends the `setup`/`delivery` pair (Commands/fun.py:239-249).
- Parameters: only `ctx` (Commands/fun.py:239).
- Permission/cooldown: `public`, 1/5 sec/user (Commands/fun.py:237-238).
- External API: `https://v2.jokeapi.dev/joke/Any?safe-mode`, 5 sec timeout (Commands/fun.py:241-244).
- Error paths: `resp.raise_for_status()` and JSON access are unprotected; HTTP/JSON errors fall to the cog general error message (Commands/fun.py:243-249, Commands/fun.py:103-105).

#### 4.4 `mock` — mocking alternating case

- Name/registration: `@commands.command()` (Commands/fun.py:250-254).
- Usage/flow: If there is no `message` and no replied-to message, it sends a usage message (Commands/fun.py:256-257); if there is a reply, it takes the replied-to message's content (Commands/fun.py:258-260); it converts the text to alternating upper/lower case and sends it as a reply with `mention_author=False` (Commands/fun.py:261-262).
- Parameters: `ctx`, `*, message: str = None` (Commands/fun.py:254).
- Permission/cooldown: `public`, 1/5 sec/user (Commands/fun.py:252-253).
- External API: None; only Discord message fetching (`fetch_message`) is used (Commands/fun.py:259).
- Error paths: `fetch_message` is called unprotected; if the replied-to message was deleted, the error falls to the cog general message (Commands/fun.py:259, Commands/fun.py:103-105).

#### 4.5 `love` — love meter

- Name/registration: `@commands.command()` (Commands/fun.py:263-267).
- Usage/flow: `f.love <user> [user2]`; if the first user is absent, a usage message; if the second user is absent, it assumes itself (`ctx.author`) (Commands/fun.py:273-280).
- Parameters: `ctx`, `user: discord.Member = None`, `user2: discord.Member = None` (Commands/fun.py:267-272).
- Permission/cooldown: `public`, 1/5 sec/user (Commands/fun.py:265-266).
- Flow detail: If user ID pairs in a fixed `lovers` dictionary match mutually, or both sides are the same person, 100 percent is written; otherwise a random 0-100 percent is generated (Commands/fun.py:282-310). Color/verdict is chosen according to percentage bands and an embed is sent (Commands/fun.py:312-328); if it is the same person, a self-love note is sent, and if 100 percent, an additional marriage-joke message is sent (Commands/fun.py:330-333).
- External API: None (Commands/fun.py:267-333).
- Risk: The match dictionary embeds personal user IDs in the source code (Commands/fun.py:282-287); although this may be an intentional "easter egg", it carries the risk that the IDs remain in version control (Commands/fun.py:282-287).

### 5. `rage` group — ragebait points (SQL)

- Registration: `@commands.group(name="rage", aliases=["ragebait", "rb"], invoke_without_command=True)`; when the group body is called without parameters, it runs the point-adding flow (Commands/fun.py:337-341). The group has only a cooldown as a decorator; there is no `kumiho_check` (Commands/fun.py:337-338).
- Persistence: Points are kept via `bot.db` in the `ragepoints(guild_id, user_id, points)` table; IDs are parameterized as text (Commands/fun.py:349-357).

| Command | Usage | Parameters | Flow | Permission / cooldown | Error and risk |
|---|---|---|---|---|---|
| `rage` (group, `rage_group`) | `f.rage @user [amount]` (Commands/fun.py:343-347) | `member=None`, `amount=5` (kwonly) (Commands/fun.py:339-341) | If there is no member, usage; otherwise it reads the current points, adds `amount`, writes with `INSERT OR REPLACE`, and announces the new total (Commands/fun.py:346-362) | No `kumiho_check`; group has 1/5 sec/user (Commands/fun.py:337-338) | `ctx.guild` is assumed; in a DM context `ctx.guild.id` raises an error (Commands/fun.py:349). There is no lower-bound/upper-bound check for `amount`, and a negative value can reduce points (Commands/fun.py:352). The read-add-write flow is done without a concurrency lock (Commands/fun.py:350-357). |
| `rage list` (`rage_list`) | `{prefix}list` (docstring; real trigger `rage list`) (Commands/fun.py:364-366) | only `ctx` (Commands/fun.py:365) | Fetches the top 10 records; if there are none, an info message, otherwise a sorted leaderboard embed; IDs not in the server are shown as `Unknown (<id>)` (Commands/fun.py:367-384) | The subcommand has no `kumiho_check`/cooldown decorator (Commands/fun.py:364) | The `int(uid)` conversion is unprotected; a corrupt ID row raises an error (Commands/fun.py:378-381). |
| `rage remove` (`rage_remove`) | `f.rage remove @user <amount>` (Commands/fun.py:390-392) | `member=None`, `amount=None` (Commands/fun.py:387-389) | If member/amount is absent, usage; if there is no record, a "has no points" message; if there is, it updates by flooring to 0 with `max(0, current - amount)` (Commands/fun.py:391-410) | The subcommand has no `kumiho_check`/cooldown decorator (Commands/fun.py:386) | A negative `amount` adds points instead of removing them (Commands/fun.py:400). The `ctx.guild.id` assumption carries the same risk in a DM context (Commands/fun.py:393). |
| `rage set` (`rage_set`) | `f.rage set @user <amount>` (Commands/fun.py:416-418) | `member=None`, `amount=None` (Commands/fun.py:413-415) | If member/amount is absent, usage; otherwise it writes the value directly with `INSERT OR REPLACE` and announces it (Commands/fun.py:417-425) | The subcommand has no `kumiho_check`/cooldown decorator (Commands/fun.py:412) | There is no negative/extremely large value check (Commands/fun.py:421-424); because the authorization gate is not visible in the file, who can write points cannot be verified from this file (Commands/fun.py:386-425). |

### 6. Counter commands (`howgay`, `howaustic`, `iq`)

| Command | Usage/flow | Parameters | Permission/cooldown | Notes |
|---|---|---|---|---|
| `howgay` | With no parameters it targets itself, and if a member is given, that member; it sends a rainbow-toned embed with a random 0-100 percent and a band-dependent verdict sentence (Commands/fun.py:428-452) | `user: discord.Member = None` (Commands/fun.py:432) | `public`, 1/5 sec/user (Commands/fun.py:430-431) | No external API; the color is also generated randomly (Commands/fun.py:439-441). |
| `howaustic` (alias `howautistic`) | Follows the same pattern as `howgay`; it uses an autism-rate and hyperfocus-themed verdict sentences (Commands/fun.py:453-477) | `user: discord.Member = None` (Commands/fun.py:457) | `public`, 1/5 sec/user (Commands/fun.py:455-456) | Mocking labeling related to disability may be found offensive outside a joke context; the file hard-codes these texts (Commands/fun.py:462-473). |
| `iq` | With `random` seeded by the target member's ID and the day count, it produces a value fixed throughout the same day between 50-150; it sends an embed with a verdict sentence according to the ranges (Commands/fun.py:482-503) | `member: discord.Member = None` (Commands/fun.py:482) | `public`, 1/5 sec/user (Commands/fun.py:480-481) | `random.seed(member.id + gün)` changes the global random state and then resets it with `random.seed()`; it carries a global side effect that can affect concurrent other random uses (Commands/fun.py:485-487). |

### 7. Games and API commands

#### 7.1 `meme` (Reddit meme)

- Name/permission/cooldown: `name="meme"`, `public`, 1/5 sec/user (Commands/fun.py:506-510).
- Flow: Fetches a random meme JSON from meme-api.com; sends an embed with title, post link, image URL, upvote count, and subreddit information (Commands/fun.py:512-527).
- Parameters: only `ctx` (Commands/fun.py:510).
- External API: `https://meme-api.com/gimme`, 5 sec timeout (Commands/fun.py:514).
- Error paths: On a non-HTTP-200 response, an early "Failed to fetch meme" message; general exceptions are logged and the same message is sent (Commands/fun.py:515-530).

#### 7.2 `cat` (alias `meow`) and `dog` (alias `woof`)

- Name/permission/cooldown: `cat`/`meow` and `dog`/`woof`, `public`, 1/5 sec/user (Commands/fun.py:531-535, Commands/fun.py:555-559).
- Flow: `cat` sends the first image URL from TheCatAPI; `dog` sends the `data["message"]` image URL from dog.ceo as the embed image (Commands/fun.py:538-551, Commands/fun.py:562-575).
- Parameters: only `ctx` (Commands/fun.py:535, Commands/fun.py:559).
- External API: `https://api.thecatapi.com/v1/images/search` (Commands/fun.py:539) and `https://dog.ceo/api/breeds/image/random` (Commands/fun.py:563); both have a 5 sec timeout (Commands/fun.py:539, Commands/fun.py:563).
- Error paths: A non-HTTP-200 response ends with an early message, general exceptions are logged: `cat` (Commands/fun.py:540-554), `dog` (Commands/fun.py:564-578).

#### 7.3 `coinflip` (alias `cf`), `roll` (alias `dice`), `rps`, `choose` (alias `choice`)

| Command | Usage and parameters | Flow | Permission/cooldown | Error paths |
|---|---|---|---|---|
| `coinflip` / `cf` | No parameters (Commands/fun.py:583-584) | Picks randomly from the `["Heads 🪙", "Tails 🪙"]` list and sends a gold-colored embed (Commands/fun.py:585-592) | `public`, 1/5 sec/user (Commands/fun.py:581-582) | No special error path; an unexpected error falls to the cog message (Commands/fun.py:100-105). |
| `roll` / `dice` | `sides: int = 6` (Commands/fun.py:597) | Rejects if `sides < 2`; otherwise sends an embed with a result between 1-`sides` (Commands/fun.py:599-608) | `public`, 1/5 sec/user (Commands/fun.py:595-596) | There is no upper-bound check; a very large `sides` is accepted (Commands/fun.py:599-601). |
| `rps` | `choice: str = None` (Commands/fun.py:613) | If there is no choice, usage; if it is other than `rock/paper/scissors`, rejects; determines the bot's choice randomly and sends a result embed according to the winning rules (Commands/fun.py:615-641) | `public`, 1/5 sec/user (Commands/fun.py:611-612) | There is a user message for an invalid choice; there is no additional exception path (Commands/fun.py:617-620). |
| `choose` / `choice` | `*, choices: str = None` (Commands/fun.py:646) | Requires at least two comma-separated choices, announces one randomly chosen from the `strip`ped choices (Commands/fun.py:648-653) | `public`, 1/3 sec/user (Commands/fun.py:644-645) | Rejects if the choice count is less than 2 (Commands/fun.py:650-652). |

#### 7.4 `fact` — random useless fact

- Name/permission/cooldown: `name="fact"`, `public`, 1/5 sec/user (Commands/fun.py:654-658).
- Flow: Tries to fetch an English random fact from the uselessfacts API; if it fails, it picks one of the five built-in fallback facts and sends an embed (Commands/fun.py:659-685).
- Parameters: only `ctx` (Commands/fun.py:658).
- External API: `https://uselessfacts.jsph.pl/api/v2/facts/random?language=en`, 5 sec timeout (Commands/fun.py:670-673).
- Error paths: A request exception and missing text fall back to a fallback fact (Commands/fun.py:677-680).

#### 7.5 `trivia` — multiple-choice trivia game and economy reward

- Name/permission/cooldown: `name="trivia"`, `public`, 1/10 sec/user (Commands/fun.py:686-690).
- Flow:
  1. Tries to fetch a single multiple-choice question from the Open Trivia Database; if `response_code == 0` is not true or the request fails, it uses one of three built-in fallback questions (Commands/fun.py:692-716).
  2. Resolves HTML escapes in the question and choices, shuffles the choices, and computes the `A`-`D` letter of the correct answer (Commands/fun.py:718-729).
  3. Sends the question embed and waits for an `A`-`D` message from the same author/channel within 15 seconds (Commands/fun.py:731-745).
  4. On a correct answer, tries to award 100 coins with the `Economy` cog's `add_wallet(guild_id, user_id, 100)` method; if wrong, only the result embed is updated (Commands/fun.py:748-767).
  5. On timeout, the message is edited with a red embed showing the correct answer (Commands/fun.py:769-775).
- Parameters: only `ctx` (Commands/fun.py:690).
- External API/interfaces: `https://opentdb.com/api.php?amount=1&type=multiple`, 5 sec timeout (Commands/fun.py:704-707); `bot.wait_for("message", ...)` (Commands/fun.py:745); `Economy.add_wallet` call (Commands/fun.py:750-753).
- Error paths: An API error/request exception falls back to a fallback question (Commands/fun.py:702-716); a reward-giving exception is logged as a warning (Commands/fun.py:752-755); an answer timeout is handled separately (Commands/fun.py:769-773).
- Risks: While the cooldown is 10 seconds, the waiting period is 15 seconds, so the same user can start trivia back-to-back and overlap two waits (Commands/fun.py:689, Commands/fun.py:745). Even if the reward call fails, the embed says "You won 100 coins!"; the user is not informed that the reward was rejected (Commands/fun.py:752-761). The answer filter is limited to author+channel+single letter, so single-letter messages from the same user in the same channel intervening can be counted as answers (Commands/fun.py:737-745).

### 8. Reaction commands

#### 8.1 Common flow and external GIF services

- Common GIF path: `get_reaction_gif(action)`; `lick`/`boop` are requested from otakugifs.xyz, the others from nekos.best, and Giphy fallbacks are used (Commands/fun.py:120-160).
- Menu path (`_send_reaction`): If there is no member, selection is requested with `FunMemberSelectView`; on selection, `_send_reaction` calls the callback of the cog method corresponding to the `action` name (Commands/fun.py:814-822, Commands/fun.py:73-78).
- Menu safety: Only the person who wrote the command can use the menu; this check is done after the selection is `defer`red, and an unauthorized interaction is rejected with an ephemeral message (Commands/fun.py:58-61). The menu message is deleted after selection with `interaction.message.delete()` (Commands/fun.py:69).
- The `slap` menu path additionally carries the `reason` parameter to the callback via the view (Commands/fun.py:71-72, Commands/fun.py:795).
- All reaction commands are `public` and carry a 1/5 sec/user cooldown; e.g. `slap` (Commands/fun.py:785-786), `hug` (Commands/fun.py:830-831), `dance` (Commands/fun.py:1008-1009).
- The GIF request is made with a 5 second timeout and a browser-like `User-Agent` header is sent (Commands/fun.py:113-119, Commands/fun.py:149-150); a request error is swallowed and the Giphy fallback is returned (Commands/fun.py:158-160).

#### 8.2 `slap` — menu/special flow

- Name/permission/cooldown: `name="slap"`, `public`, 1/5 sec/user (Commands/fun.py:783-787).
- Parameters: `member: discord.Member = None`, `*, reason: str = None` (Commands/fun.py:787).
- Flow: If there is no member, it sends the `"Kimi tokatlayacaksın?"` menu and returns the view message (Commands/fun.py:789-797); if there is a member, it sends one of the random slap sentences, a `Reason:` line if present, and the slap GIF in an embed (Commands/fun.py:798-811).
- External API: The nekos.best/Giphy path via `get_reaction_gif("slap")` (Commands/fun.py:806, Commands/fun.py:143-146).

#### 8.3 Commands using `_send_reaction`

Common body: Each calls `_send_reaction` with a `member` parameter; if there is no member, a menu, if the member is itself, a self-action text, if someone else, a targeted text is produced (Commands/fun.py:813-827). The lines below are each command's own text/color choice.

| Command (no alias) | Line | Action key | Parameter | Self / target text essence | Embed color (RGB) |
|---|---|---|---|---|---|
| `hug` | Commands/fun.py:828-837 | `hug` | `member=None` (Commands/fun.py:832) | "hugged themselves" / "super warm hug" (Commands/fun.py:834-837) | (255, 100, 203) (Commands/fun.py:837) |
| `pat` | Commands/fun.py:838-847 | `pat` | `member=None` (Commands/fun.py:842) | "patted their own head" / "gently patted" (Commands/fun.py:844-847) | (255, 203, 100) (Commands/fun.py:847) |
| `kiss` | Commands/fun.py:848-857 | `kiss` | `member=None` (Commands/fun.py:852) | "kissed the mirror" / "kissed ... lovingly" (Commands/fun.py:854-857) | (255, 100, 203) (Commands/fun.py:857) |
| `cuddle` | Commands/fun.py:858-867 | `cuddle` | `member=None` (Commands/fun.py:862) | "cuddles a soft teddy bear" / "cuddles ... tightly" (Commands/fun.py:864-867) | (255, 150, 150) (Commands/fun.py:867) |
| `bite` | Commands/fun.py:868-877 | `bite` | `member=None` (Commands/fun.py:872) | "bit their own tongue" / "bit ... Ouch!" (Commands/fun.py:874-877) | (200, 50, 50) (Commands/fun.py:877) |
| `punch` | Commands/fun.py:878-887 | `punch` | `member=None` (Commands/fun.py:882) | "punched the air" / "punched ...!" (Commands/fun.py:884-887) | (180, 50, 50) (Commands/fun.py:887) |
| `poke` | Commands/fun.py:888-897 | `poke` | `member=None` (Commands/fun.py:892) | "poked their own cheek" / "poked ... Pay attention!" (Commands/fun.py:894-897) | (150, 200, 255) (Commands/fun.py:897) |
| `lick` | Commands/fun.py:898-907 | `lick` | `member=None` (Commands/fun.py:902) | "licks a strawberry ice cream" / "licked ...!" (Commands/fun.py:904-907) | (255, 100, 150) (Commands/fun.py:907) |
| `boop` | Commands/fun.py:908-917 | `boop` | `member=None` (Commands/fun.py:912) | "booped their own nose" / "booped ...'s nose" (Commands/fun.py:914-917) | (255, 180, 180) (Commands/fun.py:917) |
| `tickle` | Commands/fun.py:918-927 | `tickle` | `member=None` (Commands/fun.py:922) | "tried to tickle themselves" / "tickled ...!" (Commands/fun.py:924-927) | (255, 220, 100) (Commands/fun.py:927) |
| `wave` | Commands/fun.py:928-937 | `wave` | `member=None` (Commands/fun.py:932) | "waved to the crowd" / "waved at ...!" (Commands/fun.py:934-937) | (100, 255, 150) (Commands/fun.py:937) |
| `highfive` | Commands/fun.py:938-947 | `highfive` | `member=None` (Commands/fun.py:942) | "high-fived the wall" / "high-fived ...!" (Commands/fun.py:944-947) | (255, 200, 100) (Commands/fun.py:947) |

#### 8.4 Commands producing GIF + text directly (those not using `_send_reaction`)

| Command | Line | Parameter | Flow | Permission/cooldown | External API |
|---|---|---|---|---|---|
| `cry` | Commands/fun.py:948-961 | `member=None` (Commands/fun.py:952) | Fetches the GIF directly; if there is no member/self, crying-in-the-corner text, if someone else, crying-because-of-that-person text is produced (Commands/fun.py:954-961) | `public`, 1/5 sec (Commands/fun.py:950-951) | `get_reaction_gif("cry")` → nekos.best/Giphy (Commands/fun.py:954, Commands/fun.py:131) |
| `laugh` | Commands/fun.py:962-975 | `member=None` (Commands/fun.py:966) | Fetches the GIF directly; if self/none, laughter, if someone else, laughing-at-them text is produced (Commands/fun.py:968-975) | `public`, 1/5 sec (Commands/fun.py:964-965) | `get_reaction_gif("laugh")` → nekos.best/Giphy (Commands/fun.py:968, Commands/fun.py:132) |
| `blush` | Commands/fun.py:976-989 | `member=None` (Commands/fun.py:980) | Fetches the GIF directly; if self/none, warming up, if someone else, blushing-because-of-them text is produced (Commands/fun.py:982-989) | `public`, 1/5 sec (Commands/fun.py:978-979) | `get_reaction_gif("blush")` → nekos.best/Giphy (Commands/fun.py:982, Commands/fun.py:133) |
| `yeet` | Commands/fun.py:990-1005 | `member=None` (Commands/fun.py:994) | If there is no member, it sends a usage message (unlike other reaction commands, it does not open a menu); if self, homework-throwing, if someone else, throwing-into-orbit text is produced (Commands/fun.py:996-1005) | `public`, 1/5 sec (Commands/fun.py:992-993) | `get_reaction_gif("yeet")` → nekos.best/Giphy (Commands/fun.py:998, Commands/fun.py:134) |
| `dance` | Commands/fun.py:1006-1019 | `member=None` (Commands/fun.py:1010) | Fetches the GIF directly; if self/none, solo dance, if someone else, dancing-with-them text is produced (Commands/fun.py:1012-1019) | `public`, 1/5 sec (Commands/fun.py:1008-1009) | `get_reaction_gif("dance")` → nekos.best/Giphy (Commands/fun.py:1012, Commands/fun.py:135) |

### 9. External API and service inventory

| Service / endpoint | Who uses it | Timeout / success criterion | Fields verified in file |
|---|---|---|---|
| `https://api.otakugifs.xyz/gif?reaction={action}` | `get_reaction_gif`, only `lick`/`boop` (Commands/fun.py:141-142) | 5 sec; HTTP 200 (Commands/fun.py:150-151) | `data["url"]` (Commands/fun.py:154) |
| `https://nekos.best/api/v2/{action}` and `https://nekos.best/api/v2/hug` | `get_reaction_gif`, `hug` and other reaction actions (Commands/fun.py:143-146) | 5 sec; HTTP 200, `results` filled (Commands/fun.py:150-157) | `results[0]["url"]` (Commands/fun.py:155-157) |
| `https://media.giphy.com/media/.../giphy.gif` fixed fallbacks | `get_reaction_gif` (Commands/fun.py:120-139) | If the request fails or the URL field is empty (Commands/fun.py:153-160) | Action-based fixed URL table (Commands/fun.py:120-139) |
| `https://v2.jokeapi.dev/joke/Any?safe-mode` | `joke` (Commands/fun.py:241) | 5 sec; `raise_for_status` (Commands/fun.py:243-245) | `type`, `joke`, `setup`, `delivery` (Commands/fun.py:246-249) |
| `https://meme-api.com/gimme` | `meme` (Commands/fun.py:514) | 5 sec; HTTP 200 (Commands/fun.py:514-516) | `title`, `postLink`, `url`, `ups`, `subreddit` (Commands/fun.py:518-527) |
| `https://api.thecatapi.com/v1/images/search` | `cat` (Commands/fun.py:539) | 5 sec; HTTP 200 (Commands/fun.py:539-542) | `data[0]["url"]` (Commands/fun.py:549) |
| `https://dog.ceo/api/breeds/image/random` | `dog` (Commands/fun.py:563) | 5 sec; HTTP 200 (Commands/fun.py:563-566) | `data["message"]` (Commands/fun.py:573) |
| `https://uselessfacts.jsph.pl/api/v2/facts/random?language=en` | `fact` (Commands/fun.py:670-672) | 5 sec; HTTP 200 and `text` filled (Commands/fun.py:674-676) | `text` (Commands/fun.py:676) |
| `https://opentdb.com/api.php?amount=1&type=multiple` | `trivia` (Commands/fun.py:704-706) | 5 sec; HTTP 200 and `response_code == 0` (Commands/fun.py:708-711) | `question`, `correct_answer`, `incorrect_answers` (Commands/fun.py:718-720) |
| Discord webhook API | `say` (Commands/fun.py:213-221) | — | `create_webhook`, `send`, `delete` (Commands/fun.py:213-221) |
| `Economy.add_wallet(guild_id, user_id, 100)` | `trivia` (Commands/fun.py:750-753) | The error is logged, the flow continues (Commands/fun.py:752-755) | Claim of a 100 coin reward (Commands/fun.py:759-761) |

### 10. Persistence and SQL

- `answers.json` is read inside `Fun.__init__` via the relative path `Data/answers.json`, with UTF-8 (Commands/fun.py:30, Commands/fun.py:94-95); the path depends on the working directory.
- The `ragepoints.json` constant is defined, but in this file rage points are read and written from the `bot.db` SQL layer, not from a file (Commands/fun.py:31, Commands/fun.py:350-357).
- Rage queries are parameterized: `SELECT points ... WHERE guild_id=? AND user_id=?` (Commands/fun.py:350, Commands/fun.py:395), `INSERT OR REPLACE ... VALUES (?, ?, ?)` (Commands/fun.py:354-357, Commands/fun.py:421-424) and `UPDATE ragepoints SET points=? WHERE guild_id=? AND user_id=?` (Commands/fun.py:402-405).
- The leaderboard query fetches the top 10 records with `ORDER BY points DESC LIMIT 10` (Commands/fun.py:368).

### 11. Summary of error paths

| Path | Where | Behavior |
|---|---|---|
| Cooldown | Cog handler (Commands/fun.py:100-102) | The remaining time is reported to the user. |
| General error outside cooldown | Cog handler (Commands/fun.py:103-105) | `log.exception` + general error message. |
| `answers.json` missing | `Fun.__init__` (Commands/fun.py:96-98) | Four default answers and a warning log. |
| `answers.json` corrupt JSON | `Fun.__init__` (Commands/fun.py:94-95) | Only `FileNotFoundError` is caught; a JSON error propagates to cog setup (Commands/fun.py:96-98). |
| GIF service error | `get_reaction_gif` (Commands/fun.py:158-160) | The exception is swallowed, the Giphy fallback is returned. |
| Webhook/avatar error (`say`) | Commands/fun.py:200-227 | A deletion error is swallowed; an avatar error is logged; on a webhook error it falls back to a plain bot message. |
| JokeAPI HTTP/JSON error | Commands/fun.py:243-249 | Unprotected; falls to the cog general message. |
| Meme/cat/dog HTTP or general error | Commands/fun.py:515-530, Commands/fun.py:540-554, Commands/fun.py:564-578 | Log + failure message to the user. |
| Fact API error | Commands/fun.py:677-680 | The exception is swallowed, a fallback fact is used. |
| Trivia API error | Commands/fun.py:702-716 | The exception is swallowed, a fallback question is used. |
| Trivia timeout | Commands/fun.py:769-775 | The message is edited with a timeout embed showing the correct answer. |
| Trivia reward error | Commands/fun.py:752-755 | A warning log; the embed still says a reward was won (Commands/fun.py:759-761). |
| View timeout edit error | Commands/fun.py:47-50 | `discord.HTTPException` is swallowed. |
| Unknown reaction action | `select_user` (Commands/fun.py:77-78) | A "Bilinmeyen eylem" message is sent to the channel. |

### 12. Risks and points of attention

1. In the `rage` subcommands there is no `kumiho_check` or subcommand cooldown visible in the file; the authorization gate cannot be verified from this file (Commands/fun.py:337-338, Commands/fun.py:364, Commands/fun.py:386, Commands/fun.py:412).
2. The rage point-writing flows do not validate the amount range; negative values can increase points in `remove` and write a negative total in `set` (Commands/fun.py:352, Commands/fun.py:400, Commands/fun.py:421-424).
3. The rage and list flows assume `ctx.guild` exists; calls without a guild context raise errors (Commands/fun.py:349, Commands/fun.py:367, Commands/fun.py:393, Commands/fun.py:419).
4. In the `say` command, the authorization conditions of the impersonation path and the plain path differ; the plain path does not use the integrated authorization calculation (Commands/fun.py:198, Commands/fun.py:228-234).
5. `say` attempts to delete the command message and creates the webhook with the user's name/avatar; this depends on the authorization design also being applied correctly outside the bot (Commands/fun.py:198-221).
6. The `love` command embeds personal user IDs in the source code (Commands/fun.py:282-287).
7. `iq` seeds and resets the global `random` state; this side effect can affect concurrent random selections (Commands/fun.py:485-487).
8. The `trivia` answer window (15 sec) is longer than its cooldown (10 sec); the waiting filter accepts single-letter messages from the same user in the same channel as answers (Commands/fun.py:689, Commands/fun.py:737-745).
9. Even if the trivia reward call fails, the user is shown an embed saying "100 coins kazandın" (Commands/fun.py:752-761).
10. External GIF/meme image URLs are embedded without content moderation; only the status code and field presence are checked (Commands/fun.py:525, Commands/fun.py:549, Commands/fun.py:573, Commands/fun.py:810).
11. `get_reaction_gif` sends a generic browser `User-Agent` header and silently turns request errors into the fallback; service outages are invisible to the user (Commands/fun.py:113-119, Commands/fun.py:158-160).
12. `FunMemberSelectView.select_user` dynamically turns a cog attribute into a callback with `getattr(cog, action)`; because `action` comes from internal constants in the file, the risk is limited in current calls, but it is a generic attribute resolution (Commands/fun.py:73-78, Commands/fun.py:820).
13. Because `Fun.__init__` catches only `FileNotFoundError` on corrupt JSON, cog loading can fail (Commands/fun.py:94-98).
14. `Data/answers.json` is a relative path; if the bot's working directory changes, a different file is read or it falls back to the defaults (Commands/fun.py:30, Commands/fun.py:94-98).

### 13. Function inventory (verification)

- Classes: `FunMemberSelectView` (Commands/fun.py:34-78), `Fun` (Commands/fun.py:81-1019) — 2 classes.
- Function/method count (including the nested `trivia.check`): 49. This count is the total of view methods (3), cog setup/handler/helper methods, all command bodies, the nested `check`, and the module-level `setup` (Commands/fun.py:34-1023).
- Command/group entry count: 39 (including 1 group + 3 rage subcommands) (Commands/fun.py:165-1019).
- In this part, all 49 functions are documented with their parameters and callers in sections 2.2, 4, 5, 6, 7, and 8 (Commands/fun.py:34-1023).

---

## 04 — `Commands/administration/moderation.py` and `Commands/administration/permissions.py`: Moderation and Authorization

> Scope: This part documents only the `Commands/administration/moderation.py` (1202 lines) and `Commands/administration/permissions.py` (215 lines) files. No code was changed. All technical claims are referenced in the form `moderation.py:<line>` or `permissions.py:<line>`; claims about behavior outside these files (`core/checks.py`/`kumiho_check`/`kumiho_app_check` inside `evaluate_kumiho_permissions`, the internal workings of `bot.db` methods, `core.embed.EmbedBuilder`) are limited to what can be seen at call/import level in these two files (moderation.py:17, moderation.py:26, permissions.py:2).

### 1. Overview

- The `moderation.py` file description states that all actions are recorded both to Python `logging` and to `ADMIN-EVENTS.db`, and lists the command sets (member, message, warning, voice, channel, history) (moderation.py:2-15).
- The main cog is the `Moderation(commands.Cog)` class; the category `"Moderasyon"`, the category emoji `"🔨"` are constants, and the same values are reassigned in `__init__` (moderation.py:31-41).
- The main cog of `permissions.py` is the `Permissions(commands.Cog)` class; the category `"Yetkilendirme"`, the category emoji `"🛡️"` are constants, and the same values are reassigned in `__init__` (permissions.py:11-18).
- In neither file is there a `@commands.cooldown` decorator: all moderator commands are cooldown-free; decorator blocks contain only `@commands.command`/`@app_commands.command`, `@kumiho_check("owner")` and —in moderation— `@commands.bot_has_permissions(...)` (moderation.py:119-121, permissions.py:23-25). See the command tables in Section 4 and Section 8.
- In neither file is a `@commands.Cog.listener` or `on_*` event listener defined; there is no code reacting to events other than View/Modal callbacks (moderation.py:1-1202, permissions.py:1-215).
- In this part, 11 classes and 72 functions/methods are documented (moderation.py:31-1202, permissions.py:11-215).

### 2. Classes

| Class | Line range | What it does | Who creates/calls it |
|---|---|---|---|
| `Moderation(commands.Cog)` | moderation.py:31-812 | All of the prefix moderation commands and panel helpers (moderation.py:31-36) | `setup(bot)` (moderation.py:1201-1202) |
| `ModConfirmView(discord.ui.View)` | moderation.py:854-925 | The single confirmation view for destructive operations; no destructive operation runs without confirmation (moderation.py:855-859) | `_show_confirm` (moderation.py:848-850) |
| `ReasonModal(discord.ui.Modal)` | moderation.py:928-953 | Reason entry for kick/ban/softban; defers to the confirmation step (moderation.py:944-953) | `MemberSelect.callback` (moderation.py:1091-1093) |
| `TimeoutModal(discord.ui.Modal)` | moderation.py:956-989 | `w-d-h-m` duration and reason entry; defers to the confirmation step (moderation.py:977-989) | `MemberSelect.callback` (moderation.py:1100-1102) |
| `PurgeModal(discord.ui.Modal)` | moderation.py:992-1015 | Entry of a count of messages to delete between 1-500; defers to the confirmation step (moderation.py:1005-1015) | `ModPanelView.btn_purge` (moderation.py:1160-1162) |
| `UnbanModal(discord.ui.Modal)` | moderation.py:1018-1049 | User ID and reason entry; defers to the confirmation step (moderation.py:1038-1049) | `ModPanelView.btn_unban` (moderation.py:1156-1158) |
| `SlowmodeModal(discord.ui.Modal)` | moderation.py:1052-1071 | Slow mode seconds/`off` entry; calls the `slowmode` command without a confirmation step (moderation.py:1065-1071) | `ModPanelView.btn_slowmode` (moderation.py:1196-1198) |
| `MemberSelect(discord.ui.UserSelect)` | moderation.py:1074-1102 | Member selection; opens a Reason/Timeout modal or an untimeout confirmation depending on the action (moderation.py:1081-1102) | `MemberSelectView.__init__` (moderation.py:1106-1108) |
| `MemberSelectView(discord.ui.View)` | moderation.py:1105-1108 | The view with a 120 sec timeout carrying a single `MemberSelect` component (moderation.py:1105-1108) | `kick`/`ban`/`softban`/`timeout`/`untimeout` (moderation.py:126, moderation.py:158, moderation.py:227, moderation.py:282, moderation.py:320) and `ModPanelView._open_member_select` (moderation.py:1130) |
| `ModPanelView(discord.ui.View)` | moderation.py:1111-1198 | `f.modpanel` single entry point: button → (member selection/modal) → confirmation → action (moderation.py:1112) | `modpanel` (moderation.py:812) and argument-less `purge` (moderation.py:350) |
| `Permissions(commands.Cog)` | permissions.py:11-212 | The cog managing command/panel permissions with slash commands (permissions.py:11-14) | `setup(bot)` (permissions.py:214-215) |

### 3. `Moderation` helpers and module-level functions

| Function | Line | Parameters / return | What it does; who calls it |
|---|---|---|---|
| `Moderation.__init__(bot)` | moderation.py:38-41 | `bot: commands.Bot`; no return | Sets the category fields and `self.bot` (moderation.py:39-41). Called by `setup` as `Moderation(bot)` (moderation.py:1202). |
| `Moderation._can_use_panel(interaction)` | moderation.py:47-57 | `interaction: discord.Interaction`; returns `bool` (`async`) | Re-evaluates permission at every step of the panel; because `@kumiho_check` does not run when cog methods are called directly, button/modal/confirmation steps use this helper (moderation.py:48-52). Returns the bool of the `evaluate_kumiho_permissions(interaction, "modpanel", "owner")` result; on error it returns fail-closed (`False`) and does not log (moderation.py:54-57). Callers: `ModConfirmView.btn_confirm` (moderation.py:904), `ReasonModal.on_submit` (moderation.py:949), `TimeoutModal.on_submit` (moderation.py:985), `PurgeModal.on_submit` (moderation.py:1010), `UnbanModal.on_submit` (moderation.py:1043), `SlowmodeModal.on_submit` (moderation.py:1067), `MemberSelect.callback` (moderation.py:1086), `ModPanelView._open_member_select` (moderation.py:1128), `ModPanelView._open_modal_checked` (moderation.py:1136), `ModPanelView.btn_nuke` (moderation.py:1169), `ModPanelView.btn_lock` (moderation.py:1181). |
| `Moderation._panel_ctx(interaction)` | moderation.py:59-63 | `interaction: discord.Interaction`; return: a fake `commands.Context` (`async`) | After `defer`, produces a fake ctx via `bot.get_context(...)` over `interaction.message` and replaces its author with the interacting user (moderation.py:59-63). Callers: `ModConfirmView.btn_confirm` (moderation.py:909), `SlowmodeModal.on_submit` (moderation.py:1069), `ModPanelView.btn_lock` (moderation.py:1183). |
| `Moderation._log(ctx, action_type, target_id, reason)` | moderation.py:65-82 | `ctx: commands.Context`, `action_type: str`, `target_id: int`, `reason: str`; no return (`async`) | First runs the Master Log Architecture trigger with `bot.dispatch("mod_action", ctx, action_type.lower(), target_id, reason)`, then calls `ctx.bot.db.log_admin_event(guild_id=ctx.guild.id, admin_id=ctx.author.id, action_type=..., target_id=..., reason=...)` (moderation.py:73-82). Called at the end of every moderation command; e.g. `kick` (moderation.py:142), `purge` (moderation.py:357), `nuke` (moderation.py:749). A DB write failure is not caught in this file (moderation.py:76-82). |
| `Moderation.can_moderate(ctx, user)` | moderation.py:84-113 | `ctx: commands.Context`, `user: discord.Member`; returns `bool` (`async`) | Performs a two-layer hierarchy check and reports rejections to the channel with an embed (moderation.py:85-113): if the author is the server owner, the first layer is skipped (`pass`); if the target is the server owner, rejection; if the target role position is equal to/higher than the author's, rejection (moderation.py:87-102). In the second layer, if the bot's role position is lower than/equal to the target's and the target is not the server owner, rejection (moderation.py:105-111); otherwise `True` (moderation.py:113). Callers: `kick` (moderation.py:138), `ban` (moderation.py:170), `softban` (moderation.py:236), `timeout` (moderation.py:292), `untimeout` (moderation.py:328), `warn` (moderation.py:441), `vmute` (moderation.py:547), `vunmute` (moderation.py:571), `vdeafen` (moderation.py:595), `vundeafen` (moderation.py:619), `vdisconnect` (moderation.py:643), `vmove` (moderation.py:674). `warns` (moderation.py:470), `clearwarn` (moderation.py:506), `create_channel` (moderation.py:700), `delete_channel` (moderation.py:713), `nuke` (moderation.py:732), `slowmode` (moderation.py:377) and `purge` (moderation.py:348) do not call this check. |
| `parse_timeout_duration(time_str)` | moderation.py:815-830 | `time_str: str`; returns `int` (total minutes) | Parses the `w-d-h-m` string with regex and computes total minutes with the pattern `(?:(\d+)w)?\s*(?:(\d+)d)?\s*(?:(\d+)h)?\s*(?:(\d+)m)?`: week ×10080, day ×1440, hour ×60, minute ×1 (moderation.py:820-830). Returns 0 on empty input; returns 0 on non-matching input (moderation.py:817-823). Caller: `TimeoutModal.on_submit` (moderation.py:980). |
| `parse_purge_amount(value)` | moderation.py:832-838 | `value: str`; returns `Optional[int]` | Tries `int(str(value).strip())`; on `TypeError`/`ValueError`, `None`; outside the 1-500 range `None`, inside it returns the value (moderation.py:834-838). Caller: `PurgeModal.on_submit` (moderation.py:1007). |
| `_show_confirm(interaction, moderation_cog, action, payload, summary)` | moderation.py:841-851 | `interaction`, `moderation_cog`, `action: str`, `payload`, `summary: str`; returns `ModConfirmView` (`async`) | Sends an ephemeral followup with a "⚠️ İşlem Onayı" embed and `ModConfirmView`; the caller must have called `defer()` beforehand (moderation.py:842-851). Callers: `ReasonModal.on_submit` (moderation.py:952), `TimeoutModal.on_submit` (moderation.py:988), `PurgeModal.on_submit` (moderation.py:1015), `UnbanModal.on_submit` (moderation.py:1048), `MemberSelect.callback` (moderation.py:1098), `ModPanelView.btn_nuke` (moderation.py:1173). |
| `setup(bot)` (moderation) | moderation.py:1201-1202 | `bot: commands.Bot`; no return (`async`) | Registers the `Moderation(bot)` instance with `bot.add_cog` (moderation.py:1201-1202). It is the entry point of the Discord.py extension loading contract. |

### 4. `Moderation` prefix commands

Common pattern: all commands carry `@kumiho_check("owner")` (moderation.py:120, moderation.py:152, moderation.py:184, moderation.py:212, moderation.py:271, moderation.py:346, moderation.py:375, moderation.py:430, moderation.py:469, moderation.py:505, moderation.py:539, moderation.py:563, moderation.py:587, moderation.py:611, moderation.py:635, moderation.py:661, moderation.py:698, moderation.py:711, moderation.py:730, moderation.py:756, moderation.py:804). The meaning of the `"owner"` string in `core/checks.py` is outside the scope of this file (moderation.py:17). None of them has a cooldown (moderation.py:119-121 and the following decorator blocks).

In many commands the `if user is None:` block appears **before** the function body's docstring; in that case the triple-quote block is not a function docstring, it remains a non-executing expression (moderation.py:125-130, moderation.py:157-162, moderation.py:281-288, moderation.py:319-324). To close off the argument-less path, a member selection view is sent.

#### 4.1 Member commands

- **`kick`** — Name: `kick`; usage `f.kick @kullanıcı [sebep]` (moderation.py:129). Parameters: `user: Optional[Member] = None`, `*, reason: str = "Belirtilmedi"` (moderation.py:123). Flow: if there is no user, sends `MemberSelectView("kick", ...)` (moderation.py:125-126); if the target is the author themselves or the bot, rejection (moderation.py:131-136); if `can_moderate` fails, returns silently (moderation.py:138-139); applies `user.kick(reason=reason)`, writes `_log(ctx, "KICK", ...)`, and sends a success embed (moderation.py:141-149). Permissions: `kumiho_check("owner")` + `bot_has_permissions(kick_members=True)` (moderation.py:120-121). DB: an admin-event record via `_log` (moderation.py:142). Cooldown: none (moderation.py:119-121).
- **`ban`** — Name: `ban`; usage `f.ban @kullanıcı [sebep]` (moderation.py:161). Same pattern as `kick`: with no argument `MemberSelectView("ban", ...)` (moderation.py:157-158), self/bot rejection (moderation.py:163-168), `can_moderate` (moderation.py:170-171), `user.ban(reason=reason)` + `_log(ctx, "BAN", ...)` (moderation.py:173-174). Permissions: `bot_has_permissions(ban_members=True)` (moderation.py:153).
- **`unban`** — Name: `unban`; usage `f.unban <kullanıcı_id> [sebep]` (moderation.py:191). Parameters: `user_id: int`, `*, reason: str = "Belirtilmedi"` (moderation.py:187). Flow: `bot.fetch_user(user_id)` + `ctx.guild.unban(user, reason=reason)` + `_log(ctx, "UNBAN", user_id, reason)` (moderation.py:193-196). Permissions: `bot_has_permissions(ban_members=True)` (moderation.py:185). Error path: only `discord.NotFound` is caught; a "not in the ban list" message is sent (moderation.py:204-209). `Forbidden`/`HTTPException` are not caught (moderation.py:193-209).
- **`softban`** — Name: `@commands.command(name="softban")`; usage `f.softban @kullanıcı [gün] [sebep]` (moderation.py:211, moderation.py:224). Parameters: `user: Optional[Member] = None`, `days: Optional[int] = 7`, `*, reason: str = "Softban uygulandı (Mesajlar temizlendi)"` (moderation.py:217-220). Flow: with no argument `MemberSelectView("softban", ...)` (moderation.py:226-227); self/bot rejection (moderation.py:229-234); `can_moderate` (moderation.py:236-237); the day count is clamped between 1-7 with `max(1, min(days or 7, 7))` and `user.id`/`user.mention` are stored for use after the attack (moderation.py:239-241); after `ctx.guild.ban(user, reason=f"Softban: {reason}", delete_message_days=delete_days)`, `ctx.guild.unban(discord.Object(id=user_id), reason="Softban: Otomatik ban kaldırma")` is called and `_log(ctx, "SOFTBAN", user_id, f"{delete_days} günlük mesaj temizliği | {reason}")` is written (moderation.py:243-246). Permissions: `bot_has_permissions(ban_members=True)` (moderation.py:213). Error path: `discord.HTTPException` is logged with `log.exception` and a general error embed is sent (moderation.py:262-268). If the ban succeeds but the unban fails, a half-finished softban (permanent ban) state arises; there is no compensating code in this file (moderation.py:243-245).
- **`timeout`** — Name: `timeout`; usage `f.timeout @kullanıcı <dakika> [sebep]` (moderation.py:287) but if the `minutes` default is `None` it is completed to 10 (moderation.py:283-284). Parameters: `user: Optional[Member]`, `minutes: Optional[int]`, `*, reason` (moderation.py:276-279). Flow: with no argument `MemberSelectView("timeout", ...)` (moderation.py:281-282); self/bot rejection (moderation.py:289-290); `can_moderate` (moderation.py:292-293); rejection if `minutes > 40320` — there is no lower-bound check (moderation.py:295-300); `user.timeout(duration, reason=reason)` with `timedelta(minutes=minutes)` + `_log(ctx, "TIMEOUT", user.id, f"{minutes}dk | {reason}")` (moderation.py:302-304). Permissions: `bot_has_permissions(moderate_members=True)` (moderation.py:272).
- **`untimeout`** — Name: `untimeout`; usage `f.untimeout @kullanıcı [sebep]` (moderation.py:323). Parameters: `user: Optional[Member]`, `*, reason` (moderation.py:317). Flow: with no argument `MemberSelectView("timeout", ...)` — note, it opens with the `"timeout"` action, not `"untimeout"` (moderation.py:319-320); self/bot rejection and `can_moderate` follow the same pattern (moderation.py:325-329); `user.timeout(None, reason=reason)` + `_log(ctx, "UNTIMEOUT", ...)` (moderation.py:331-332). Permissions: `bot_has_permissions(moderate_members=True)` (moderation.py:315).

#### 4.2 Message commands

- **`purge`** — Name: `purge`; the usage docstring only says `f.purge [parametreler]` (moderation.py:351). Parameters: `amount: Optional[int] = None` (moderation.py:348). Flow: with no argument it sends `ModPanelView` (moderation.py:349-350); if not in the 1-500 range, a plain-text rejection (moderation.py:352-353); `ctx.channel.purge(limit=amount + 1)` — +1 to also delete the command message itself — then `_log(ctx, "PURGE", ctx.channel.id, f"{len(deleted)-1} mesaj silindi")` and the success embed is deleted after 5 seconds (moderation.py:355-365). Permissions: `bot_has_permissions(manage_messages=True)` (moderation.py:347). Error path: `discord.HTTPException` is caught, an error message pointing to messages older than 14 days is sent (moderation.py:366-372). `can_moderate` is not called (moderation.py:348-372).
- **`slowmode`** — Name: `@commands.command(name="slowmode", aliases=["yavasmod", "slow"])` (moderation.py:374); usage `f.slowmode <saniye/off> [#kanal]` (moderation.py:385). Parameters: `seconds: str = "0"`, `channel: Optional[TextChannel] = None` (moderation.py:379-381). Flow: if no target channel is given, `ctx.channel` (moderation.py:387); the duration string is lowercased and `"s"` and `"sn"` are removed; `off`/`kapat`/`0`/`none` → 0, `isdigit()` → `int`, otherwise rejection (moderation.py:388-394); a 0-21600 second range check (moderation.py:396-397); `target_channel.edit(slowmode_delay=delay, reason=f"Yavaş Mod: {ctx.author}")` + `_log(ctx, "SLOWMODE", target_channel.id, ...)` and enable/disable embeds (moderation.py:400-416). Permissions: `bot_has_permissions(manage_channels=True)` (moderation.py:376). Error path: `HTTPException` is caught and a "kanal yavaş modu güncellenemedi" embed is sent (moderation.py:417-423). Note: because the `"s"` removal is done before the `"sn"` removal, `"5sn"` input becomes `"5n"` and is considered invalid; the `"sn"` branch is practically unreachable (moderation.py:388-392).

#### 4.3 Warning system

- **`warn`** — Name: `warn`; usage `f.warn @kullanıcı [sebep]` (moderation.py:436). Parameters: `user: discord.Member` (required), `*, reason: str = "Belirtilmedi"` (moderation.py:432). Flow: there is only a check that it is not the author themselves — there is no check for warning the bot like in other commands (moderation.py:438-439); `can_moderate` (moderation.py:441-442); the reason is written truncated to `reason[:1000]` with `INSERT INTO warns (guild_id, user_id, mod_id, reason) VALUES (?, ?, ?, ?)` (moderation.py:444-451); `_log(ctx, "WARN", user.id, reason[:1000])` (moderation.py:452); the total warning count is fetched with `SELECT warn_id FROM warns WHERE guild_id=? AND user_id=?` and shown in the embed — the embed text prints the untruncated `reason` (moderation.py:454-466). Permissions: only `@kumiho_check("owner")`; there is no `@bot_has_permissions` (moderation.py:429-430). DB: INSERT into the `warns` table (moderation.py:445-451).
- **`warns`** — Name: `warns`, alias `warnlist` (moderation.py:468); usage docstring `f.warns [parametreler]` (moderation.py:471). Parameters: `user: discord.Member` (required) (moderation.py:470). Flow: fetches the `warn_id, reason, mod_id, timestamp` fields from the `warns` table with a `guild_id`/`user_id` filter and in descending order by timestamp (moderation.py:472-480); if there are no records, an info embed (moderation.py:482-487); lists at most the first 10 records, falls back to a `<@id>` mention if the authorized member cannot be found, and prints `timestamp[:10]` (the date part) (moderation.py:489-502). Permissions: only `@kumiho_check("owner")` (moderation.py:468-469). `can_moderate` is not called; there is no hierarchy check (moderation.py:470-502).
- **`clearwarn`** — Name: `clearwarn`; the usage docstring contains no missing-argument information: `f.clearwarn` (moderation.py:507). Parameters: `warn_id: int` (+ required) (moderation.py:506). Flow: first an existence check scoped to the server with `SELECT user_id FROM warns WHERE warn_id=? AND guild_id=?` (moderation.py:508-511); if absent, a "bu sunucuda yok" rejection (moderation.py:513-518); `DELETE FROM warns WHERE warn_id=?` — there is no `guild_id` condition in the delete query (moderation.py:520-522); then, conditional on `hasattr(self.bot, "db")`, `log_db_event(ctx.guild.id, "warn_remove", "warn_remove_on", None, "Uyarı Silindi (ID: ...)\nYetkili: <@...>", None, ctx.author)` is called (moderation.py:523-524); finally `_log(ctx, "CLEARWARN", int(row["user_id"]), f"warn#{warn_id}")` (moderation.py:525). Permissions: only `@kumiho_check("owner")` (moderation.py:504-505).

#### 4.4 Voice commands

Common pattern (all six commands): self/bot rejection → `can_moderate` → `user.voice` check → action → `_log` → success embed. None of them has `try/except`; Discord errors propagate upward (moderation.py:541-560 and the following blocks).

- **`vmute`** — Parameters: `user: Member`, `*, reason` (moderation.py:542). Usage `f.vmute @kullanıcı [sebep]` (moderation.py:544). Flow: rejection if not in a voice channel (moderation.py:549-553); `user.edit(mute=True, reason=reason)` + `_log(ctx, "VOICE_MUTE", ...)` (moderation.py:554-555). Permissions: `@kumiho_check("owner")` + `@bot_has_permissions(mute_members=True)` (moderation.py:539-540).
- **`vunmute`** — `user.edit(mute=False, ...)` + `_log(ctx, "VOICE_UNMUTE", ...)`; the rest of the pattern is the same as `vmute` (moderation.py:565-584). Permissions: `bot_has_permissions(mute_members=True)` (moderation.py:564).
- **`vdeafen`** — `user.edit(deafen=True, ...)` + `_log(ctx, "VOICE_DEAFEN", ...)` (moderation.py:589-608). Permissions: `bot_has_permissions(deafen_members=True)` (moderation.py:588).
- **`vundeafen`** — `user.edit(deafen=False, ...)` + `_log(ctx, "VOICE_UNDEAFEN", ...)` (moderation.py:613-632). Permissions: `bot_has_permissions(deafen_members=True)` (moderation.py:612).
- **`vdisconnect`** — Parameters: `user: Member`, `*, reason` (moderation.py:638). Usage `f.vdisconnect @kullanıcı [sebep]` (moderation.py:640). Additional checks: existence of `user.voice.channel` (moderation.py:645-649) and the author's `move_members` permission in that channel (moderation.py:650-651); then `user.move_to(None, reason=reason)` + `_log(ctx, "VOICE_DISCONNECT", ...)` (moderation.py:652-653). Permissions: `bot_has_permissions(move_members=True)` (moderation.py:636).
- **`vmove`** — Parameters: `user: Member`, `channel: VoiceChannel`, `*, reason` (moderation.py:666-669). Usage `f.vmove @kullanıcı #kanal [sebep]` (moderation.py:671). Additional checks: the author's `move_members` in the source channel (moderation.py:681-682) and `connect` in the target channel (moderation.py:683-684) permissions; `user.move_to(channel, reason=reason)` + `_log(ctx, "VOICE_MOVE", user.id, f"→ #{channel.name} | {reason}")` (moderation.py:685-686). Permissions: `bot_has_permissions(move_members=True)` (moderation.py:662).

#### 4.5 Channel commands

- **`create_channel`** — Parameters: `*, channel_name: str` (all taken as the reason) (moderation.py:700). Flow: `ctx.guild.create_text_channel(name=channel_name)` + `_log(ctx, "CREATE_CHANNEL", channel.id, channel_name)` (moderation.py:702-703). Permissions: `bot_has_permissions(manage_channels=True)` (moderation.py:699). There is no name validation, length limit, or `try/except` (moderation.py:700-708).
- **`delete_channel`** — Parameters: `channel: discord.TextChannel` (moderation.py:714). Usage `f.delete_channel #kanal` (moderation.py:716). Flow: the author's `manage_channels` permission in the channel is required (moderation.py:717-718); `channel_id`/`channel_name` are copied before deletion (moderation.py:719-720); `channel.delete()` + `_log(ctx, "DELETE_CHANNEL", channel_id, channel_name)` (moderation.py:721-722). Permissions: `bot_has_permissions(manage_channels=True)` (moderation.py:712). There is no `try/except` (moderation.py:713-727).
- **`nuke`** — Parameters: `channel: discord.TextChannel = None` (moderation.py:732). Flow: if no target channel is given, `ctx.channel` (moderation.py:734); the author's `manage_channels` permission in the channel is required (moderation.py:735-736); the old position is stored, a clone is taken with `target_channel.clone(reason=f"Nuke by {ctx.author}")`, the old channel is deleted, and the new channel is moved to the old position (moderation.py:737-741); a notification embed is sent to the new channel and `_log(ctx, "NUKE", new_channel.id, ...)` is written (moderation.py:743-749). If an error occurs between cloning and deletion, an orphan clone/channel state is not compensated for in the file (moderation.py:739-740). Permissions: `bot_has_permissions(manage_channels=True)` (moderation.py:731).

#### 4.6 History and panel

- **`modlogs`** — Name: `modlogs`, alias `history` (moderation.py:755); usage `f.modlogs [@kullanıcı] [limit]` (moderation.py:765). Parameters: `user: Optional[Member] = None`, `limit: int = 10` (moderation.py:760-761). Flow: `bot.db.fetch_admin_events(guild_id=ctx.guild.id, target_id=user.id if user else None, limit=min(limit, 25))` — the limit is capped at 25 from above, there is no lower cap (moderation.py:767-771); if there are no records, an info embed (moderation.py:773-778); for each record it prints the action, `timestamp[:16]` (minute precision), the authorized user (`<@id>` if not a member), and the reason (moderation.py:780-795). Permissions: only `@kumiho_check("owner")` (moderation.py:756-757). DB: admin-event records are read; this file produces the written records with `_log` (moderation.py:76-82).
- **`modpanel`** — Name: `modpanel`, alias `mod_panel` (moderation.py:803); usage `f.modpanel` (moderation.py:806). Parameters: only `ctx` (moderation.py:805). Flow: sends an ephemeral message with a panel embed and `ModPanelView(self, owner_id=ctx.author.id)` (moderation.py:807-812). Permissions: only `@kumiho_check("owner")` (moderation.py:804-805). The panel flow is described in Section 5.

### 5. Panel flow: View, Modal, and Select components

The panel chain is: button → member selection and/or modal → confirmation view → direct call of the cog command (moderation.py:1112, moderation.py:879-893). Because the `@kumiho_check` and `@bot_has_permissions` decorators do not run when cog methods are called directly, each step re-validates permission with `_can_use_panel` (moderation.py:50-52).

#### 5.1 `ModPanelView`

| Function | Line | Parameters / return | What it does; who calls it |
|---|---|---|---|
| `__init__(moderation_cog, owner_id=None)` | moderation.py:1114-1117 | `moderation_cog`, `owner_id`; no return | Sets up the superclass with `timeout=None` (never times out); stores the cog and its owner (moderation.py:1115-1117). Callers: `modpanel` (moderation.py:812), argument-less `purge` (moderation.py:350). Because no `custom_id` is given on the buttons, when the bot is restarted this view's buttons are not re-registered in the file (moderation.py:1140-1198). |
| `interaction_check(interaction)` | moderation.py:1119-1122 | `interaction: discord.Interaction`; returns `bool` (`async`) | If `owner_id is None`, `True`; otherwise only allows the panel owner (moderation.py:1119-1122). The Discord.py framework calls it on every interaction. |
| `_open_member_select(interaction, action, prompt)` | moderation.py:1124-1130 | `interaction`, `action: str`, `prompt: str`; no return (`async`) | Ephemerally `defer`s the interaction (moderation.py:1125); performs the owner and `_can_use_panel` checks (moderation.py:1126-1129); sends an ephemeral followup containing `MemberSelectView(action, ...)` (moderation.py:1130). Callers: `btn_kick`/`btn_ban`/`btn_softban`/`btn_mute` (moderation.py:1141-1154). |
| `_open_modal_checked(interaction, modal)` | moderation.py:1132-1138 | `interaction`, `modal: discord.ui.Modal`; no return (`async`) | Since the Modal must be the first response, it performs the owner and permission checks before `defer`, then calls `send_modal` (moderation.py:1133-1138). Callers: `btn_unban` (moderation.py:1157-1158), `btn_purge` (moderation.py:1161-1162), `btn_slowmode` (moderation.py:1197-1198). |
| `btn_kick` / `btn_ban` / `btn_softban` / `btn_mute` | moderation.py:1140-1154 | No return (`async`) | Calls `_open_member_select` with the `"kick"`/`"ban"`/`"softban"`/`"timeout"` actions respectively (moderation.py:1141-1154). |
| `btn_unban` | moderation.py:1156-1158 | — | Opens `UnbanModal` with `_open_modal_checked` (moderation.py:1157-1158). |
| `btn_purge` | moderation.py:1160-1162 | — | Opens `PurgeModal` with `_open_modal_checked` (moderation.py:1161-1162). |
| `btn_nuke` | moderation.py:1164-1174 | — | After `defer`, performs the owner/permission check and calls `_show_confirm(..., "nuke", {"channel": channel}, ...)` with the interaction channel (moderation.py:1166-1174). |
| `btn_lock` | moderation.py:1176-1194 | — | After `defer`, performs the owner/permission check; via `channel.overwrites_for(ctx.guild.default_role)`, if `send_messages is False` it unlocks (`None`), otherwise it locks (`False`) and applies `set_permissions(...)` (moderation.py:1178-1194). This path does not call `_log`; lock/unlock is not recorded in the admin-event log (moderation.py:1176-1194). |
| `btn_slowmode` | moderation.py:1196-1198 | — | Opens `SlowmodeModal` with `_open_modal_checked` (moderation.py:1197-1198). |

#### 5.2 `MemberSelect` and `MemberSelectView`

| Function | Line | Parameters / return | What it does; who calls it |
|---|---|---|---|
| `MemberSelect.__init__(action, moderation_cog, owner_id=None)` | moderation.py:1075-1079 | `action: str`, `moderation_cog`, `owner_id`; no return | Builds a single-select (min=max=1) `UserSelect`; stores the action as `action_type` (moderation.py:1075-1079). Called by `MemberSelectView.__init__` (moderation.py:1108). |
| `MemberSelect.callback(interaction)` | moderation.py:1081-1102 | `interaction: discord.Interaction`; no return (`async`) | Works with the selected member `self.values[0]` (moderation.py:1082). Since the modal path cannot `defer`, it first performs the owner check and `_can_use_panel` (moderation.py:1083-1087); if the selected value is not a `discord.Member`, rejection (moderation.py:1088-1089). For `kick`/`ban`/`softban` it opens `ReasonModal` (moderation.py:1091-1093). For the `timeout` action, if the member is already timed out it shows the `untimeout` confirmation (with the reason `"ModPanel üzerinden kaldırıldı"`), otherwise it opens `TimeoutModal` (moderation.py:1094-1102). For action values other than these, no response is given to the interaction at all (moderation.py:1091-1102). |
| `MemberSelectView.__init__(action, moderation_cog, owner_id=None)` | moderation.py:1106-1108 | `action: str`, `moderation_cog`, `owner_id`; no return | Builds the view with a 120 s timeout and adds the single `MemberSelect` item (moderation.py:1107-1108). Callers: the member commands in Section 2 and `_open_member_select` (moderation.py:126, moderation.py:1130). |

#### 5.3 Modals

- **`ReasonModal`** — Field: `reason`, an optional paragraph-style text input, `max_length=300` (moderation.py:928-935). `__init__(action, member, moderation_cog)` stores the field and sets the title to `f"{action.capitalize()} - {member.display_name}"` (moderation.py:937-942). `on_submit` (moderation.py:944-953): performs `defer(ephemeral=True)`; makes an empty reason `"Belirtilmedi"`; if the action is not one of `("kick", "ban", "softban")`, rejection (moderation.py:946-948); after the `_can_use_panel` check, calls `_show_confirm` with the `{member, reason}` payload (moderation.py:949-953).
- **`TimeoutModal`** — Fields: `duration` (required, short, `max_length=50`, `w-d-h-m`) and `reason` (optional, paragraph, `max_length=300`) (moderation.py:957-970). `__init__(member, moderation_cog)` stores the member and cog (moderation.py:972-975). `on_submit` (moderation.py:977-989): performs `defer`; computes the minutes with `parse_timeout_duration` (moderation.py:980); if `minutes <= 0`, format rejection, if `minutes > 40320`, limit rejection (moderation.py:981-984); after the permission check, calls `_show_confirm(..., "timeout", ...)` with `{"member", "minutes", "reason"}` (moderation.py:985-989). Validation is performed before the permission check (moderation.py:980-986).
- **`PurgeModal`** — Field: `amount` (required, short, `max_length=4`, "a number between 1-500") (moderation.py:993-999). `__init__(moderation_cog)` (moderation.py:1001-1003). `on_submit` (moderation.py:1005-1015): performs `defer`; if `parse_purge_amount` returns `None`, rejection (moderation.py:1007-1009); after the permission check, takes the interaction channel name and calls `_show_confirm(..., "purge", ...)` with `{"amount": amt}` (moderation.py:1010-1015).
- **`UnbanModal`** — Fields: `user_id_input` (required, short, `max_length=20`) and `reason` (optional, paragraph, `max_length=300`) (moderation.py:1019-1032). `__init__(moderation_cog)` (moderation.py:1034-1036). `on_submit` (moderation.py:1038-1049): performs `defer`; if the trimmed input does not consist only of digits, rejection (`raw.isdigit()`) (moderation.py:1040-1042); after the permission check, calls `_show_confirm(..., "unban", ...)` with `{"user_id": int(raw), "reason": reason_val}` (moderation.py:1043-1049).
- **`SlowmodeModal`** — Field: `seconds` (required, short, `max_length=10`) (moderation.py:1053-1059). `__init__(moderation_cog)` (moderation.py:1061-1063). `on_submit` (moderation.py:1065-1071): performs `defer` and the permission check (moderation.py:1066-1068); **without** going to the confirmation step, calls `moderation_cog.slowmode(ctx, seconds=..., channel=interaction.channel)` with `_panel_ctx` and unconditionally sends the "✅ Yavaş mod güncellendi." followup (moderation.py:1069-1071). Even when `slowmode` swallows its own `HTTPException` and sends an error embed to the user, this line sends a success message (moderation.py:417-423, moderation.py:1071).

#### 5.4 `ModConfirmView` — the confirmation gate

| Function | Line | Parameters / return | What it does; who calls it |
|---|---|---|---|
| `__init__(moderation_cog, owner_id=None, action="", payload=None, summary="")` | moderation.py:861-868 | Cog, owner, action name, payload dict, summary text; no return | Builds the view with a 120 s timeout; stores it as `payload or {}`; `done=False` (moderation.py:861-868). Created by `_show_confirm` (moderation.py:848-850). |
| `interaction_check(interaction)` | moderation.py:870-873 | `interaction: discord.Interaction`; returns `bool` (`async`) | If `owner_id is None`, allows everyone; otherwise only the owner (moderation.py:870-873). |
| `_execute(ctx)` | moderation.py:875-895 | `ctx: commands.Context`; no return (`async`) | Calls the cog command directly according to the action name: `purge`→`cog.purge(ctx, pl["amount"])`, `kick`/`ban`→`cog.<x>(ctx, pl["member"], reason=...)`, `softban`→ with `days`, `timeout`→ with `minutes`, `untimeout`, `unban`→ with `pl["user_id"]`, `nuke`→ with `pl["channel"]`; raises `ValueError` for an unknown action (moderation.py:877-895). Called by `btn_confirm` (moderation.py:911). Because of the direct call, the command decorators (`@kumiho_check`, `@bot_has_permissions`) do not run on this path; permission is checked only with `_can_use_panel` in `btn_confirm` (moderation.py:50-52, moderation.py:904). |
| `btn_confirm(interaction, button)` | moderation.py:897-915 | `interaction: discord.Interaction`, `button: discord.ui.Button`; no return (`async`) | Performs `defer(ephemeral=True)` (moderation.py:899); if not the owner, rejection (moderation.py:900-901); if `done`, "already used" rejection (moderation.py:902-903); if no `_can_use_panel`, rejection (moderation.py:904-905); sets `done=True` and disables all child components (moderation.py:906-908); takes a fake ctx with `_panel_ctx` and runs `_execute(ctx)` (moderation.py:909-911); on exception, `log.exception` + error message, otherwise a success followup (moderation.py:912-915). |
| `btn_cancel(interaction, button)` | moderation.py:917-925 | `interaction: discord.Interaction`, `button: discord.ui.Button`; no return (`async`) | Performs `defer`; if not the owner, rejection (moderation.py:919-921); **without** checking `done`, sets `done=True`, disables the components and sends a cancellation followup (moderation.py:922-925). |

Fake ctx note: `_panel_ctx` produces the ctx via `interaction.message` (moderation.py:61). On the confirmation/panel paths, while the message source is the command message (purge's +1 logic deletes the command message, moderation.py:356), for different interaction types `interaction.message` may be `None`; the file has no protection specific to this case (moderation.py:59-63).

### 6. Database interactions (moderation)

| Table / interface | Operation | Line |
|---|---|---|
| Admin-event record (`bot.db.log_admin_event`) | Every moderation action is written via `_log` with `guild_id`, `admin_id`, `action_type`, `target_id`, `reason` | moderation.py:76-82 |
| Admin-event record (`bot.dispatch("mod_action", ...)`) | The Master Log trigger is fired before the DB write; if the DB write explodes, the dispatch has already gone out | moderation.py:74-82 |
| `warns` | INSERT (`guild_id`, `user_id`, `mod_id`, `reason`; the reason is trimmed to 1000 characters), SELECT (total and listing), DELETE (single warning) | moderation.py:445-451 |
| `warns` SELECT/DELETE detail | The `warns` list is descending by timestamp; `clearwarn` existence check is a guild-scoped SELECT, the deletion is a DELETE conditioned only on `warn_id` | moderation.py:472-480, moderation.py:508-522 |
| `log_db_event` | A `warn_remove` record inside `clearwarn`; called with the `hasattr(self.bot, "db")` condition and before `_log` | moderation.py:523-525 |
| `fetch_admin_events` | `modlogs`: `guild_id`, optional `target_id`, `limit=min(limit, 25)` | moderation.py:767-771 |

### 7. Error paths (moderation)

- **Caught errors:** `unban` catches only `discord.NotFound` (moderation.py:204-209); `softban` catches only `discord.HTTPException` and logs it (moderation.py:262-268); `purge` also catches only `discord.HTTPException` (moderation.py:366-372); `slowmode` also catches only `discord.HTTPException` (moderation.py:417-423).
- **Uncaught errors:** `kick` (moderation.py:141), `ban` (moderation.py:173), `timeout` (moderation.py:303), `untimeout` (moderation.py:331), voice commands (moderation.py:554, moderation.py:578, moderation.py:602, moderation.py:626, moderation.py:652, moderation.py:685), `create_channel` (moderation.py:702), `delete_channel` (moderation.py:721) and `nuke` (moderation.py:739-740) carry no `try/except` around their Discord calls; errors propagate to the general handler outside the cog. This file has no cog-level error handler (moderation.py:31-812).
- **Early rejection paths (not exceptions, return with embed/text):** self/bot action rejections (moderation.py:131-136 and similar), `can_moderate` hierarchy rejections — these are sent inside `can_moderate`, the caller silently returns (moderation.py:90-111, moderation.py:138-139) — voice-channel-absence rejections (moderation.py:549-553), `vdisconnect`/`vmove`/`delete_channel`/`nuke` channel-permission rejections (moderation.py:650-651, moderation.py:681-684, moderation.py:717-718, moderation.py:735-736), range rejections (moderation.py:295-300, moderation.py:352-353, moderation.py:389-394), data-absence rejections (moderation.py:482-487, moderation.py:513-518, moderation.py:773-778).
- **Panel error paths:** rejection if not the owner (moderation.py:900-901), rejection if the confirmation has already been used (moderation.py:902-903), rejection if no permission (moderation.py:904-905, moderation.py:949-950), if the confirmed action explodes, `log.exception("ModPanel onayli islem basarisiz: %s", self.action)` + error message (moderation.py:912-914), unknown modal action rejection (moderation.py:947-948), invalid duration/number/ID rejections (moderation.py:981-984, moderation.py:1008-1009, moderation.py:1041-1042).

### 8. The `Permissions` cog: helper and slash commands

All of the commands carry `@app_commands.default_permissions(administrator=True)` and `@kumiho_check("owner")` (permissions.py:24-25, permissions.py:59-60, permissions.py:85-86, permissions.py:113-114, permissions.py:134-135, permissions.py:157-158, permissions.py:181-182, permissions.py:195-196). None of them has a cooldown. `kumiho_app_check` is imported but is not used in the file (permissions.py:2).

| Command | Line | Parameters / return | Flow |
|---|---|---|---|
| `Permissions.__init__(bot)` | permissions.py:15-18 | `bot`; no return | The category fields (`"Yetkilendirme"`, `"🛡️"`) and `self.bot` are assigned (permissions.py:16-18). Called by `setup` (permissions.py:214-215). |
| `yetki` group | permissions.py:21 | — | `app_commands.Group(name="yetki", description="Komut yetkilerini yönetin")` (permissions.py:21). |
| `/yetki ekle` (`yetki_ekle`) | permissions.py:23-56 | `komut_adi: str`, `rol: discord.Role`; no return (`async`) | First tries the prefix (`bot.get_command`) then the slash (`bot.tree.get_commands()`) command existence; if not found, ephemeral rejection (permissions.py:29-33). Reads the existing `allowed_roles` JSON; on broken JSON, logs a warning and uses a `[]` fallback (permissions.py:35-43). Adds the role ID if it is not in the list (permissions.py:45-46). Writes with `INSERT ... INTO command_permissions (guild_id, command_name, is_enabled, allowed_roles) VALUES (?, ?, 1, ?) ON CONFLICT(guild_id, command_name) DO UPDATE SET allowed_roles=excluded.allowed_roles` — on conflict only `allowed_roles` is updated, the existing `is_enabled` is preserved (permissions.py:50-54). The success message is not ephemeral (permissions.py:56). |
| `/yetki kaldir` (`yetki_kaldir`) | permissions.py:58-82 | `komut_adi: str`, `rol: discord.Role`; no return (`async`) | Does **not** check command existence (permissions.py:61-63). If there is no record or `allowed_roles` is empty, ephemeral rejection (permissions.py:65-66). On broken JSON, warning + `[]` fallback (permissions.py:68-72). Removes the role if it is in the list; if not, the list stays exactly as it is but an UPDATE + success message is still sent (permissions.py:74-82). DB: `UPDATE command_permissions SET allowed_roles = ? WHERE guild_id = ? AND command_name = ?` (permissions.py:79-80). |
| `/yetki listele` (`yetki_listele`) | permissions.py:84-110 | No parameters; no return (`async`) | Fetches all of the guild's `command_permissions` rows (permissions.py:89); if no record, an info message (permissions.py:91-92). Skips rows with empty/`'[]'` roles (permissions.py:97-98); skips a row with broken JSON after logging a warning (permissions.py:99-105); adds each command to the embed with a `/<ad>` heading and role mentions (permissions.py:101-102); if no field was created, an info message (permissions.py:107-108). |
| `/komut-kapat` (`komut_kapat`) | permissions.py:112-131 | `komut_adi: str`; no return (`async`) | The command-existence check is the same as in `yetki_ekle` (permissions.py:116-120). `INSERT ... VALUES (?, ?, 0, '[]') ON CONFLICT(...) DO UPDATE SET is_enabled=0` — on conflict only `is_enabled` is reset to zero, the existing `allowed_roles` is preserved (permissions.py:122-125). |
| `/komut-ac` (`komut_ac`) | permissions.py:133-152 | `komut_adi: str`; no return (`async`) | The command-existence check is the same (permissions.py:137-141). `INSERT ... VALUES (?, ?, 1, '[]') ON CONFLICT(...) DO UPDATE SET is_enabled=1` — while `allowed_roles='[]'` is written on a new row, roles are preserved on a conflicting row (permissions.py:143-146). |
| `panel_yetki_group` group `panel-yetki` | permissions.py:154 | — | `app_commands.Group(name="panel-yetki", description="Web paneli erişim yetkilerini yönetin")` (permissions.py:154). |
| `/panel-yetki ekle` (`panel_yetki_ekle`) | permissions.py:156-178 | `hedef: Role \| Member \| User`, `seviye: Choice[str]` (`read`/`write`) (permissions.py:159-163); no return (`async`) | Determines the target type as `role`/`user` with `isinstance(hedef, discord.Role)` (permissions.py:164-165). `INSERT ... INTO panel_access_controls (guild_id, target_id, target_type, permission_level) ... ON CONFLICT(guild_id, target_id) DO UPDATE SET permission_level = excluded.permission_level, target_type = excluded.target_type` (permissions.py:167-171). |
| `/panel-yetki sil` (`panel_yetki_sil`) | permissions.py:180-192 | `hedef: Role \| Member \| User`; no return (`async`) | Runs `DELETE FROM panel_access_controls WHERE guild_id = ? AND target_id = ?`; row existence is not queried, a success embed is sent in every case (permissions.py:184-192). |
| `/panel-yetki listele` (`panel_yetki_listele`) | permissions.py:194-212 | No parameters; no return (`async`) | Fetches the guild's `panel_access_controls` rows (permissions.py:198); if none, an info embed (permissions.py:199-204); on each row, prints a role mention (`<@&id>`) or a user mention (`<@id>`) under a `perm_level.capitalize()` heading (permissions.py:207-210). If `permission_level` is `None`, `.capitalize()` explodes; there is no protection in the file (permissions.py:210). |
| `setup(bot)` (authorization) | permissions.py:214-215 | `bot`; no return (`async`) | Registers the `Permissions(bot)` instance with `bot.add_cog` (permissions.py:214-215). |

### 9. Database interactions (authorization)

| Table | Operation | Line |
|---|---|---|
| `command_permissions` | SELECT `allowed_roles` (add/remove), SELECT all rows (list), INSERT/UPSERT (add/close/open), UPDATE (remove) | permissions.py:35, permissions.py:50-54, permissions.py:63, permissions.py:79-80, permissions.py:89, permissions.py:122-125, permissions.py:143-146 |
| `panel_access_controls` | UPSERT (add), DELETE (delete), SELECT (list) | permissions.py:167-171, permissions.py:184-185, permissions.py:198 |

### 10. Error paths (authorization)

- **Command not found:** `yetki_ekle`, `komut_kapat` and `komut_ac` search the prefix and slash trees; if it is in neither, they send an ephemeral rejection (permissions.py:29-33, permissions.py:116-120, permissions.py:137-141). `yetki_kaldir` does not perform this check; for a non-existent command, if there is no record it produces a "özel rol bulunamadı" rejection, if there is a record a silent UPDATE + success message (permissions.py:63-82). Since `yetki_listele`, `panel_yetki_ekle`, `panel_yetki_sil` and `panel_yetki_listele` take no command parameter, they do not carry this path (permissions.py:87, permissions.py:163, permissions.py:183, permissions.py:197).
- **Broken JSON:** all three `allowed_roles` readers catch the `json.loads` error — `yetki_ekle` (permissions.py:40-43) and `yetki_kaldir` (permissions.py:68-72) use a `[]` fallback, `yetki_listele` skips the row (permissions.py:103-105). All three record it with `log.warning` (permissions.py:42, permissions.py:71, permissions.py:104).
- **Record absence:** `yetki_kaldir` ephemeral rejection for a command with no assigned role (permissions.py:65-66); `yetki_listele` and `panel_yetki_listele` info embed/message (permissions.py:91-92, permissions.py:107-108, permissions.py:199-204); `panel_yetki_sil` sends a success message even when there is no record (permissions.py:184-192).
- **Uncaught errors:** there is no `try/except` around the DB calls; with out-of-rule data (e.g. if `permission_level` is `None` in `panel_yetki_listele`, permissions.py:210) errors propagate upward.

### 11. Risks and points of attention

1. **Command decorators do not run on the panel path.** An action from the panel is applied by calling the cog method directly (moderation.py:879-893); `@kumiho_check` and `@bot_has_permissions` are not checked. The only permission check is the `_can_use_panel` call at confirmation time (moderation.py:904-905). Bot permissions are not re-verified at confirmation time (moderation.py:875-895).
2. **`_can_use_panel` is fail-closed but silent.** The exception is swallowed and nothing is logged (moderation.py:56-57); if the permission system breaks, the panel silently rejects, and the reason cannot be traced.
3. **`interaction_check` is open to everyone when there is no owner.** If `owner_id=None`, `ModConfirmView` (moderation.py:870-873) and `ModPanelView` (moderation.py:1119-1122) allow everyone's interaction; `_show_confirm` fills the owner with the interaction user (moderation.py:848) but if a setup without `owner_id` is added on the code path, the confirmation gate falls.
4. **`ModConfirmView` leaves the confirmation message un-updated.** The success/cancellation followup is sent as a new message; even though the buttons on the original confirmation message are visually disabled, the message is not edited (moderation.py:906-915). `btn_cancel` disables the components without a `done` check and sends a cancellation message (moderation.py:922-925).
5. **`btn_lock` and `SlowmodeModal` are without confirmation and partly without logging.** `btn_lock` directly changes channel permissions and does not call `_log` (moderation.py:1185-1194). `SlowmodeModal` runs the command without going to confirmation and unconditionally sends a success message even if there is an internal error (moderation.py:1069-1071, moderation.py:417-423). The claim that destructive operations "do not run without confirmation" does not hold for these two paths (moderation.py:855-859).
6. **`timeout` has no lower bound.** On the prefix path only the upper bound is checked (moderation.py:295); a negative `minutes` goes to Discord via `timedelta` and the error is not caught (moderation.py:302-303). The lower bound exists only in `TimeoutModal` on the panel path (moderation.py:981).
7. **`slowmode` parser error.** `"s"` deletion is done before `"sn"` deletion; inputs such as `"5sn"` become `"5n"` and count as invalid (moderation.py:388-394). Also, the `delay < 0` check is unreachable after the `isdigit()` branch, because a negative number cannot be `isdigit()` (moderation.py:391-397).
8. **The `purge` +1 assumption is fragile on the panel path.** The amount is incremented by +1 to also delete the command message, and the deleted count is reported with `-1` (moderation.py:356-357). When called via the panel with a fake ctx (moderation.py:879, moderation.py:909), the first deleted message may not be the command message; the reported count and the deleted content shift accordingly.
9. **`ctx.send(..., ephemeral=True)` is used on the prefix path.** Argument-less member selection and `modpanel` messages are sent to prefix `Context.send` with `ephemeral=True` (moderation.py:126, moderation.py:158, moderation.py:227, moderation.py:282, moderation.py:320, moderation.py:812). This file contains no protection or explanation specific to this argument's behavior on a prefix ctx.
10. **Docstring positions.** In `kick`, `ban`, `timeout` and `untimeout`, the argument-less member selection block comes before the docstring; the help system does not see these blocks as the command description (moderation.py:125-130, moderation.py:157-162, moderation.py:281-288, moderation.py:319-324).
11. **`warns` and `modlogs` assume the timestamp is a string.** The `timestamp[:10]` (moderation.py:494) and `timestamp[:16]` (moderation.py:785) slices rely on the DB returning the timestamp as text; `None`/numeric values explode and there is no protection in the file.
12. **The `clearwarn` deletion query is not guild-conditioned.** The existence check is done with `guild_id` but the DELETE is conditioned only on `warn_id` (moderation.py:508-522). If `warn_id` is assumed to be a unique key there is no problem; this assumption is not documented in the file.
13. **`nuke` is not atomic.** The clone → delete → set position sequence leaves a half channel state if an error occurs in between; there is no `try/except` (moderation.py:739-741).
14. **`_log` dispatches first, then writes to the DB.** If the DB write fails, the `mod_action` event has already been published; the inconsistency is not compensated for in the file (moderation.py:74-82). `_log` assumes `ctx.guild.id` and `ctx.author.id` (moderation.py:77-78); a DM ctx explodes at these lines.
15. **`MemberSelect` does not respond to an unknown action.** For an action value other than `kick`/`ban`/`softban`/`timeout`, the callback silently returns and the interaction is not answered (moderation.py:1091-1102).
16. **Silent successes in the `Permissions` permission commands.** `yetki_kaldir` sends an UPDATE + success message even if the role is not in the list (permissions.py:74-82); `panel_yetki_sil` sends a success embed even if there is no record (permissions.py:184-192); `yetki_ekle` preserving `is_enabled` on conflict means adding a role while the command is closed will not open the command (permissions.py:50-54).
17. **`komut_kapat`/`komut_ac` UPSERT asymmetry.** The INSERT branch writes `allowed_roles` but the ON CONFLICT branch does not; that is, `komut-ac` does not delete existing roles, it only sets `is_enabled=1` (permissions.py:143-146). The behavior differs from the `'[]'` default on a new row.
18. **Unused import.** In `permissions.py`, `kumiho_app_check` is imported but never used (permissions.py:2); the slash commands use `@kumiho_check("owner")` instead (permissions.py:25, permissions.py:114, permissions.py:135).

### 12. Unknowns (outside the file)

- Which roles/members the `@kumiho_check("owner")` string permits is inside `core/checks.py`; in this file only the presence of the decorator can be verified (moderation.py:17, permissions.py:2).
- The meaning of the `modpanel` key in the `evaluate_kumiho_permissions(interaction, "modpanel", "owner")` call and the side effects it produces in rejection cases are in `core/checks.py` (moderation.py:55).
- The `bot.db` methods (`log_admin_event`, `fetch_admin_events`, `log_db_event`, `execute`, `fetchone`, `fetchall`) and the schemas of the `warns`/`command_permissions`/`panel_access_controls` tables are not defined in these two files (moderation.py:76-82, permissions.py:50-54, permissions.py:167-171).
- Who listens to the `dispatch("mod_action", ...)` event is not in these two files (moderation.py:74).

---

## 05 — Administration: Setup (`setup.py`), Channel Log Settings (`settings.py`), DB Log Settings (`db_settings.py`)

> Scope: `Commands/administration/setup.py` (1523 lines), `Commands/administration/settings.py` (216 lines), `Commands/administration/db_settings.py` (322 lines), `Commands/administration/__init__.py` (6 lines). This part documents only these four files; references to other files are given only for "who calls it" information. All claims are in `file:line` form. No code has been changed.
>
> Line counts have been verified with `wc -l`: `setup.py:1523`, `settings.py:216`, `db_settings.py:322`, `__init__.py:6` (total 2067).

### 1. General architecture

| File | Cog / class | Exposed command root | Loading (`setup(bot)`) |
|---|---|---|---|
| `setup.py` | `SetupSystem` (`setup.py:1499`) | `setup` (`setup.py:1509`) | `setup.py:1522-1523` |
| `settings.py` | `Settings` (`settings.py:10`) | `log` group (`settings.py:26`) | `settings.py:215-216` |
| `db_settings.py` | `DBSettings` (`db_settings.py:9`) | `db` group (`db_settings.py:20`), `dblog` (`db_settings.py:278`) | `db_settings.py:321-322` |
| `__init__.py` | — (no class/function) | — | — |

- All three cogs carry the same category metadata: the class-level `category = "Yönetim ve Ayarlar"`, `category_emoji = "⚙️"` (`setup.py:1500-1501`, `settings.py:11-12`, `db_settings.py:10-11`) and it is repeated as instance-level inside `__init__` (`setup.py:1504-1505`, `settings.py:16-17`, `db_settings.py:15-16`); the `self.bot = bot` assignment exists in all three (`setup.py:1506`, `settings.py:18`, `db_settings.py:17`). The category is read by `main.py:98-99` for cog help grouping.
- Loading: `main.py:508-514` loads the files in the `Commands/administration/` directory as `Commands.administration.<module>` extensions; each module's `setup(bot)` function adds the cog (`setup.py:1522`, `settings.py:215`, `db_settings.py:321`).
- `settings.py` and `db_settings.py` work on the same 23 toggle columns and try to synchronize each other: `settings.py:67-73` (`db_log_settings` inside `_toggle_log`), `db_settings.py:130-135` (`log_settings` inside `_toggle_db_log`). The canonical definition of the column list is in `LOG_CATEGORIES` (`setup.py:10-20`).
- `setup.py` is much more a **View/Modal setup wizard** than a command cog: its single prefix command `f.setup` (`setup.py:1509-1519`) sends a `SetupMainView`; everything else is `discord.ui` callbacks (class inventory §7).

#### 1.1 Permission model (critical summary)

- **Only `f.setup` is authorized**: the `@kumiho_check("owner")` decorator is at `setup.py:1510`. `core/checks.py:100-110` (`kumiho_check`) delegates to the `core/checks.py:20` (`evaluate_kumiho_permissions`) function; the bot owner always passes (`core/checks.py:44-45`), the guild owner passes (`core/checks.py:49`), if there is a special role record in the `command_permissions` table that role is required (`core/checks.py:56-88` vicinity; record line `core/checks.py:56`), an administrator passes (`core/checks.py:52`, `core/checks.py:89`), if none of these apply, the `"owner"` default rejects (`core/checks.py:93`).
- **`f.log`, `f.db`, `f.dblog` and their subcommands have no permission decorator**: in the `settings.py` and `db_settings.py` files, neither a `kumiho_check` import nor `@commands.check` is used (`settings.py:2-6` imports only `logging`, `discord`, `commands`, `EmbedBuilder`; `db_settings.py:2-4` imports only `logging`, `discord`, `commands`). As a result, **anyone on the guild** can call these commands (see Risk R1, §11).
- **There is no permission check in the View/Modal callbacks either**: no `callback`, `quick_setup`, `save_setup`, `reset_*` or `on_submit` method inside `setup.py` performs an `interaction.user` permission check (e.g. `setup.py:147`, `setup.py:291`, `setup.py:323`, `setup.py:486`). Anyone who can see the panel message can use the buttons (see Risk R2).

#### 1.2 Database tables and files

| Target | Where it is used |
|---|---|
| `log_settings` (1 row per guild; channel columns + `*_on` toggles) | `settings.py:23-24`, `settings.py:52-53`, `settings.py:64-65`; `setup.py:58`, `setup.py:64`, `setup.py:80`, `setup.py:120-122`, `setup.py:176-191`, `setup.py:210`; `db_settings.py:132-133` |
| `db_log_settings` (dashboard archive toggles) | `db_settings.py:23-24`, `db_settings.py:127-128`; sync: `settings.py:69-70`, `setup.py:60`, `setup.py:82`, `setup.py:195-196`; deletion: `setup.py:211` |
| `db_event_logs` (record archive; read) | `db_settings.py:294`, `db_settings.py:297` |
| `ticket_settings` (`category_id`, `log_channel_id`, `support_role_id`, `panel_title`, `panel_desc`) | `setup.py:293-295`, `setup.py:312-314`, `setup.py:326`, `setup.py:338` |
| `private_voice_hubs` (`hub_id`, `category_id`) | `setup.py:404-405`, `setup.py:421-422`, `setup.py:434` |
| `level_settings`, `level_rewards`, `level_multipliers`, `level_ignores`, `levels` | `setup.py:494-497`, `setup.py:542-545`, `setup.py:607-608`, `setup.py:617`, `setup.py:627`, `setup.py:663-670`, `setup.py:686-689`, `setup.py:701-703`, `setup.py:725-727` |
| `custom_forms`, `form_questions` | `setup.py:808-822`, `setup.py:829`, `setup.py:1019-1022`, `setup.py:1039` |
| `web_actions` (`action_type="summon_form"`, `status="pending"`) | `setup.py:865-868` |
| `suggestion_config` | `setup.py:1100-1103`, `setup.py:1118-1121`, `setup.py:1133` |
| `Data/automod.json` (not DB, a JSON file) | `setup.py:1156`, `setup.py:1172`, `setup.py:1249`, `setup.py:1279`, `setup.py:1303` |

Most of the SQL is parameterized; however, because the column name is generated dynamically, an f-string is used (e.g. `settings.py:53`, `settings.py:65`, `setup.py:58`, `db_settings.py:128`). Since column names always come from fixed in-code lists, there is in practice no injection surface; details in Risk R6 (§11).

---

### 2. `Commands/administration/__init__.py` (6 lines)

The file was read in full; its contents are `from __future__ import annotations` (`__init__.py:1`) and the package docstring (`__init__.py:2-6`). It contains no class or function; there is no export (`__all__`). Its only function is to mark the `Commands.administration` package as an importable package; cog loading is additionally done by `main.py:508-514` with `load_extension(f"Commands.administration.{module}")`.

---

### 3. `settings.py` — Channel (Discord embed) log settings

Class: `Settings(commands.Cog)` (`settings.py:10`), docstring "Sunucu ayarları ve sistem yapılandırmaları." (`settings.py:13`). Module level: `log = logging.getLogger(__name__)` (`settings.py:8`), the unused `EmbedBuilder` import (`settings.py:6`).

#### 3.1 Function inventory

| Function | Line | What it does | Who calls it | Parameters → Return |
|---|---|---|---|---|
| `Settings.__init__(self, bot)` | `settings.py:15-18` | Sets the category metadata and `self.bot` | `setup(bot)` (`settings.py:215-216`) | `bot: commands.Bot` → `None` |
| `Settings.get_log_settings(self, guild_id)` | `settings.py:21-24` | Guarantees the row with `INSERT OR IGNORE`, then returns `SELECT *` | **No caller in this file**; other cogs define their own versions (e.g. `Events/messages.py:16`) | `guild_id: int` → `log_settings` row (`sqlite3.Row`/`dict`-like) |
| `Settings.log(self, ctx)` | `settings.py:27-35` | `f.log` root: sends the setup embed with `LogSetupView` | Discord command call (`f.log`) | `ctx` → `None` (`ctx.send` side effect) |
| `Settings.log_set(self, ctx, log_type, channel)` | `settings.py:39-55` | `f.log set <tür> <#kanal>`: saves the channel with the type→column mapping | `f.log set ...` | `log_type: str`, `channel: discord.TextChannel` → `None` |
| `Settings._toggle_log(self, ctx, column_name, state, log_name)` | `settings.py:57-76` | Toggle-writing core (§3.3) | All `log_*` subcommands | `column_name: str`, `state: str`, `log_name: str` → `None` |
| Every `log_<grup>` / `log_<grup>_<olay>` method | `settings.py:80-213` | One-line wrappers (§3.4 table) | The relevant `f.log ...` call | `ctx`, (`state: str` only in subcommands) → `None` |
| `setup(bot)` | `settings.py:215-216` | `bot.add_cog(Settings(bot))` | `main.py:514` | `bot` → `None` |

#### 3.2 Command tree: `f.log`

```
f.log                                   settings.py:26-35   (invoke_without_command=True)
├── f.log set <tür> <#kanal>           settings.py:38-55
├── f.log text    delete|edit  <on|off> settings.py:79-89
├── f.log voice   join|switch|stream <on|off>  settings.py:92-106
├── f.log mod     role|channel|msg <on|off>    settings.py:109-123
├── f.log server  update|emoji|role|perm <on|off> settings.py:126-144
├── f.log warn    add|remove <on|off>  settings.py:147-157
├── f.log ticket  create|close <on|off> settings.py:160-170
├── f.log app     create|accept|reject <on|off> settings.py:173-187
├── f.log invite  create|use <on|off>  settings.py:190-200
└── f.log role    add|remove <on|off>  settings.py:203-213
```

- **Root command `log`** (`settings.py:26-35`): because it is `invoke_without_command=True`, on a call without a subcommand it sends the embed + `LogSetupView(self.bot)` (`settings.py:29-35`). `LogSetupView` is imported inside the function (late) (`settings.py:29`) — this prevents a possible circular import with `setup.py`. The docstring erroneously says "Kullanım: `f.log`" (`settings.py:28`).
- **Group roots** (`log_text`, etc., e.g. `settings.py:80-81`): if no subcommand is given, they send the usage text as plain text; they do not touch the DB.
- **`log set`** (`settings.py:38-55`): the `types` dict maps nine Turkish types to columns: `mesaj→msg_channel`, `ses→ses_channel`, `uyari→uyari_channel`, `ticket→ticket_channel`, `mod→mod_channel`, `basvuru→basvuru_channel`, `davet→davet_channel`, `sunucu→sunucu_channel`, `rol→rol_channel` (`settings.py:41-45`). After `log_type.lower()`, for an unknown type an early return + valid-list message (`settings.py:46-49`). Flow: guarantee the row (`settings.py:52`) → `UPDATE log_settings SET <kolon>=?` (`settings.py:53`) → confirmation message (`settings.py:55`). **There is no permission check** (§1.1). The `channel` parameter is resolved with the `discord.TextChannel` converter (`settings.py:39`); a category/voice channel cannot be passed.
- **`get_log_settings`** (`settings.py:21-24`): `guild_id` is bound in SQL as `str(guild_id)` (`settings.py:23-24`). The return value is the `fetchone` result; if there is no row, the second query after `INSERT OR IGNORE` finds the row. It has no caller in the file; it remains as API surface.

#### 3.3 `_toggle_log` core (`settings.py:57-76`)

1. `state.lower()`; if not one of `["on","off"]`, error message + early return (`settings.py:58-60`).
2. `val = 1 if on else 0` (`settings.py:61`).
3. Guarantees the `log_settings` row and updates the column (`settings.py:64-65`) — **this step is outside try/except; the error propagates**.
4. Tries the same update on `db_log_settings`; swallows the error with `try/except Exception: pass` (`settings.py:68-73`). Comment: "Sütun henüz `db_log_settings`'de yoksa ... göz ardı edebiliriz" (`settings.py:72`).
5. Sends `✅ <log_name> kanal logları ve veritabanı olay kaydı senkronize olarak **açıldı/kapatıldı**.` (`settings.py:75-76`). **Even if the `db_log_settings` update fails, the message says "synchronized"** (Risk R4).

#### 3.4 Subcommand table (23 toggles)

Each row: group root (usage text only) + the command for the event; all of them call `_toggle_log(ctx, kolon, state, görünen_ad)`. Parameter: `state: str` (`on|off`, verified at `settings.py:58`).

| Command | Line | Column | Display name |
|---|---|---|---|
| `f.log text delete` | `settings.py:83-85` | `msg_delete_on` | Deleted message |
| `f.log text edit` | `settings.py:87-89` | `msg_edit_on` | Edited message |
| `f.log voice join` | `settings.py:96-98` | `ses_join_on` | Voice join/leave |
| `f.log voice switch` | `settings.py:100-102` | `ses_switch_on` | Channel switching |
| `f.log voice stream` | `settings.py:104-106` | `ses_stream_on` | Camera/Stream |
| `f.log mod role` | `settings.py:113-115` | `mod_role_on` | Moderator role grant/revoke |
| `f.log mod channel` | `settings.py:117-119` | `mod_channel_on` | Moderator channel creation/deletion |
| `f.log mod msg` | `settings.py:121-123` | `mod_msg_on` | Moderator deleting another's message |
| `f.log server update` | `settings.py:130-132` | `srv_update_on` | Server settings |
| `f.log server emoji` | `settings.py:134-136` | `srv_emoji_on` | Emoji add/remove |
| `f.log server role` | `settings.py:138-140` | `srv_role_on` | Creating/deleting a new role on the server |
| `f.log server perm` | `settings.py:142-144` | `srv_perm_on` | Updating channel permissions |
| `f.log warn add` | `settings.py:151-153` | `warn_add_on` | Warning addition |
| `f.log warn remove` | `settings.py:155-157` | `warn_remove_on` | Warning deletion |
| `f.log ticket create` | `settings.py:164-166` | `ticket_create_on` | Ticket creation |
| `f.log ticket close` | `settings.py:168-170` | `ticket_close_on` | Ticket closing |
| `f.log app create` | `settings.py:177-179` | `app_create_on` | Application creation |
| `f.log app accept` | `settings.py:181-183` | `app_accept_on` | Application acceptance |
| `f.log app reject` | `settings.py:185-187` | `app_reject_on` | Application rejection |
| `f.log invite create` | `settings.py:194-196` | `invite_create_on` | Invite creation |
| `f.log invite use` | `settings.py:198-200` | `invite_use_on` | Invite use |
| `f.log role add` | `settings.py:207-209` | `role_add_on` | Role granted |
| `f.log role remove` | `settings.py:211-213` | `role_remove_on` | Role revoked |

Group root lines: `text` `settings.py:79-81`, `voice` `settings.py:92-94`, `mod` `settings.py:109-111`, `server` `settings.py:126-128`, `warn` `settings.py:147-149`, `ticket` `settings.py:160-162`, `app` `settings.py:173-175`, `invite` `settings.py:190-192`, `role` `settings.py:203-205`.

---

### 4. `db_settings.py` — DB (dashboard) log settings and `dblog`

Class: `DBSettings(commands.Cog)` (`db_settings.py:9`). Presents the exact same 23 toggle commands as `settings.py`, under `f.db`; the difference is that the primary table is `db_log_settings` and, additionally, the panel + `dblog` query command exist.

#### 4.1 Function inventory

| Function | Line | What it does | Who calls it | Parameters → Return |
|---|---|---|---|---|
| `DBSettings.__init__(self, bot)` | `db_settings.py:14-17` | Category + `self.bot` | `setup(bot)` (`db_settings.py:321-322`) | `bot` → `None` |
| `DBSettings.db(self, ctx)` | `db_settings.py:21-118` | `f.db` panel: shows all toggle states as an embed | `f.db` | `ctx` → `None` |
| inner function `sw(col)` | `db_settings.py:27-28` | Produces the `🟢 Açık` / `🔴 Kapalı` text | the fields inside the `db` method | `col: str` → `str` |
| `DBSettings._toggle_db_log(self, ctx, column_name, state, log_name)` | `db_settings.py:121-138` | Toggle-writing core (§4.3) | All `db_*` subcommands | see §4.3 → `None` |
| `db_<grup>` / `db_<grup>_<olay>` | `db_settings.py:142-275` | The same 23 wrappers as `settings.py` | `f.db ...` | `ctx`, `state: str` → `None` |
| `DBSettings.dblog(self, ctx, event_type=None, user=None, limit=10)` | `db_settings.py:279-319` | Lists the `db_event_logs` records (§4.4) | `f.dblog` | see §4.4 → `None` |
| `setup(bot)` | `db_settings.py:321-322` | Cog registration | `main.py:514` | `bot` → `None` |

#### 4.2 `f.db` panel (`db_settings.py:21-118`)

Flow: the `db_log_settings` row is guaranteed (`db_settings.py:23`), `SELECT *` is fetched and converted to `dict(row)` (`db_settings.py:24-25`). The inner `sw(col)` helper produces the status text via `row.get(col, 0)` (`db_settings.py:27-28`) — **if the column is not in the table, it shows `🔴 Kapalı`, it does not error**. Embed fields: Message (`db_settings.py:43-47`), Voice (`db_settings.py:48-57`), Moderator (`db_settings.py:58-66`), Server (`db_settings.py:67-76`), Warning & Ticket (`db_settings.py:77-86`), Application & Invite & Role (`db_settings.py:87-97`), Command Reference (`db_settings.py:98-116`). Footer: "Discord embed logları için: f.log | Sistem: DB Arşiv Log" (`db_settings.py:117`).

Note: the `ses_camera_on` column is also shown in the Voice field (`db_settings.py:54`) but there is no open/close command defined for this column under either `f.db` or `f.log` (the only `ses_camera_on` in the files is here) — it is a dead indicator that will constantly show `🔴 Kapalı` in the panel (Risk R7).

#### 4.3 `_toggle_db_log` core (`db_settings.py:121-138`)

It is symmetric with `settings.py:57-76`, with the primary target reversed:

1. `state` validation (`db_settings.py:122-124`), `val` computation (`db_settings.py:125`).
2. Primary: `db_log_settings` update — outside try/except (`db_settings.py:127-128`).
3. Secondary sync: `log_settings` update inside `try/except Exception: pass` (`db_settings.py:131-135`).
4. The confirmation message is again sent with the phrase "synchronized" (`db_settings.py:137-138`).

The column/display-name mapping of the subcommands is the same as the `settings.py` table; lines: `text` group `db_settings.py:141-151`, `voice` `db_settings.py:154-168`, `mod` `db_settings.py:171-185`, `server` `db_settings.py:188-206`, `warn` `db_settings.py:209-219`, `ticket` `db_settings.py:222-232`, `app` `db_settings.py:235-249`, `invite` `db_settings.py:252-262`, `role` `db_settings.py:265-275`. E.g. `db_text_delete` → `_toggle_db_log(ctx, "msg_delete_on", state, "Silinen mesaj")` (`db_settings.py:146-147`).

#### 4.4 `f.dblog [tür] [@kullanıcı] [limit]` (`db_settings.py:278-319`)

- Signature: `dblog(ctx, event_type: str = None, user: discord.Member = None, limit: int = 10)` (`db_settings.py:279`).
- If there is no `event_type`, it lists the 23 valid types (`db_settings.py:282-291`). Although the type list looks like it validates fixed valid values, **user input is not validated**; it is only bound as a parameter in the query (`db_settings.py:294-298`) — there is no injection but an unknown type gives an empty result.
- Query: if a user is given, a `user_id` filter is added (`db_settings.py:293-295`), otherwise it is not added (`db_settings.py:296-298`). Ordering is `timestamp DESC LIMIT ?` (`db_settings.py:294`).
- If there is no result, `❌ Bu kritere uygun log bulunamadı.` (`db_settings.py:302-303`).
- Embed construction: for each row, `log_id/user_id/details/timestamp` are taken (`db_settings.py:310`), user mention `<@{u_id}>` (`db_settings.py:311`), `details` is truncated at 800 characters (`db_settings.py:314-315`). **If `details` is `None`, `len(details)` raises `TypeError` and the command falls into the error path** (Risk R8). There is no upper bound on `limit`; if the Discord embed field limits (25 fields) are exceeded, an API error occurs (Risk R8). Return: `ctx.send(embed=...)` (`db_settings.py:319`).

---

### 5. `setup.py` — Entry point of the setup wizard

#### 5.1 Module-level constants and imports

- Imports: `discord`, `commands`, `logging`, `asyncio`, `kumiho_check` (`setup.py:2-6`); `log = logging.getLogger(__name__)` (`setup.py:8`).
- `LOG_CATEGORIES` (`setup.py:10-20`): 9 category keys (`text`, `voice`, `mod`, `server`, `warn`, `ticket`, `app`, `invite`, `role`); each contains `title`, `channel_col`, `toggles` (column→label). All 23 toggles are defined here (e.g. `text`: `msg_delete_on`, `msg_edit_on`, `setup.py:11`). This dict is read by `LogToggleView` button production (`setup.py:37-47`), `LogDetailedSettingsDropdown.callback` channel column resolution (`setup.py:127`). It is not modified from outside.

#### 5.2 `SetupSystem` cog and the `f.setup` command

| Item | Line |
|---|---|
| `class SetupSystem(commands.Cog)` | `setup.py:1499` |
| `SetupSystem.__init__` | `setup.py:1503-1506` |
| `setup_cmd` (`@commands.command(name="setup")` + `@kumiho_check("owner")`) | `setup.py:1509-1519` |
| module `setup(bot)` | `setup.py:1522-1523` |

`setup_cmd(self, ctx)` flow (`setup.py:1511-1519`): if the permission decorator blocks it, the command does not run (§1.1); otherwise a single argument-less setup menu embed + `SetupMainView(self.bot)` is sent. It takes no parameter and its return is `None` (side effect `ctx.send`). Caller: the Discord prefix call `f.setup`; additionally, the "Ana Menüye Dön" path in the `f.log` panel returns to the same View (`setup.py:221-227`).

#### 5.3 Main menu: `SetupMainView` → `SetupDropdown` (`setup.py:1398-1496`)

- `SetupMainView.__init__(bot)` (`setup.py:1493-1496`): a `timeout=None` View; single item `SetupDropdown(bot)`.
- `SetupDropdown.__init__(bot)` (`setup.py:1399-1412`): 9 options — `log`, `ticket`, `voice`, `level`, `app`, `suggestion`, `automod`, `forum`, `giveaway` (`setup.py:1401-1409`).
- `SetupDropdown.callback(interaction)` (`setup.py:1414-1489`): switches to the relevant `*SetupView` with `edit_message` according to the selected value. Mappings: `log→LogSetupView` (`setup.py:1417-1423`), `ticket→TicketSetupView` (`setup.py:1424-1431`), `voice→VoiceSetupView` (`setup.py:1432-1439`), `level→LevelSetupView` (`setup.py:1440-1447`), `suggestion→SuggestionSetupView` (`setup.py:1456-1463`), `automod→AutoModSetupView` (`setup.py:1464-1471`), `forum→ForumSetupView` (`setup.py:1472-1479`), `giveaway→GiveawaySetupView` (`setup.py:1480-1487`).
- **Known flaw**: when the option value is `"app"` (`setup.py:1405`), the branch check is in the form `elif sys_type == "form"` (`setup.py:1448`); `"app"` enters no branch and falls through to the `else` path: the ephemeral message "Bu modül (app) henüz yüklenmedi!" (`setup.py:1488-1489`). That is, the Application/Form wizard **cannot be reached** from the main menu; `FormSetupView` is accessed only via `Commands/forms.py:574` (from inside the form command) and through the class's own internal flow (Risk R3, §11).

---

### 6. Setup wizard flow (step by step)

```
[1] f.setup  (owner permission, setup.py:1510)
      └─ SetupMainView + SetupDropdown                       setup.py:1492-1496, 1398-1412
[2] User selects system → SetupDropdown.callback             setup.py:1414-1489
      ├─ log       → LogSetupView                            setup.py:140-227
      ├─ ticket    → TicketSetupView                         setup.py:271-353
      ├─ voice     → VoiceSetupView                          setup.py:384-440
      ├─ level     → LevelSetupView                          setup.py:642-745
      ├─ app       → (unreachable; "form" branch incompatible) setup.py:1405 vs 1448  ⚠
      ├─ suggestion→ SuggestionSetupView                     setup.py:1081-1140
      ├─ automod   → AutoModSetupView                        setup.py:1224-1317
      ├─ forum     → ForumSetupView                          setup.py:1320-1338
      └─ giveaway  → GiveawaySetupView                       setup.py:1359-1377
[3] Three paths inside the system View: Hızlı Kurulum / Özel (Kaydet) / Sıfırla
[4] (Form-specific) Step 1→2→3→4 multi-stage wizard         setup.py:982-1064
```

Common pattern (the same in almost every `*SetupView`): the single-select `ChannelSelect`/`RoleSelect` items write to fields on the parent class (`self.channel_id`, etc.), `update_save_button` enables the Save button when all three are filled, the "✨ Hızlı Kurulum" button creates channels/categories and writes to the DB, the "🗑️" button deletes the DB row. Each subsystem is documented below.

#### 6.1 Log system (`setup.py:22-227`)

- **`LogSetupView(bot)`** (`setup.py:140-144`): `timeout=None`; single item `LogDetailedSettingsDropdown(bot)`. Callers: `SetupDropdown.callback` (`setup.py:1423`), the `f.log` root (`settings.py:29-35`), the `LogToggleView.back_callback` return (`setup.py:91-97`).
- **`LogSetupView.quick_setup`** (`setup.py:146-205`, "✨ Hızlı Kurulum"): `guild.create_category("Kumiho Loglar")` (`setup.py:152`) → `view_channel=False` for `@everyone` (`guild.default_role`) (`setup.py:154`) → 9 channels are created (`setup.py:157-173`, `asyncio.sleep(0.5)` rate-limit protection between each channel, `setup.py:173`) → IDs are written to `log_settings` (`setup.py:176-179`) → 23 toggles are set to `1` and, for each one, a `db_log_settings` sync is also attempted (`setup.py:181-198`; errors are swallowed with `log.warning`, `setup.py:197-198`) → success embed, `view=None` (`setup.py:200-205`). Parameters: `interaction`, `button` (injected by discord.py); return `None`.
- **`LogSetupView.reset_settings`** (`setup.py:207-218`, "🗑️ Fabrika Ayarları"): deletes the `log_settings` and `db_log_settings` rows (`setup.py:210-211`); **the Discord channel/category is not deleted**. The view is removed (`setup.py:218`).
- **`LogSetupView.back_button`** (`setup.py:220-227`): returns to `SetupMainView`.
- **`LogDetailedSettingsDropdown(bot)`** (`setup.py:100-136`): 9 options (`setup.py:102-112`), placeholder "⚙️ Hangi log şalterini yönetmek istersiniz?" (`setup.py:113`). `callback` (`setup.py:116-136`): `defer` → fetches the `log_settings` row; creates it if missing (`setup.py:120-123`) → builds `LogToggleView(bot, val, dict(row))` (`setup.py:125`) → edits the embed with the active-channel text (`setup.py:127-136`).
- **`LogToggleView(bot, category_key, current_row)`** (`setup.py:22-51`): `ChannelSelect` (text, row 0, `setup.py:29-35`) + one button per toggle of the category (row 1, `custom_id=col_name`, with status label, `setup.py:37-47`) + "🔙 Log Paneline Dön" (row 4, `setup.py:49-51`). `timeout=None` (`setup.py:24`) — buttons on old messages do not work after a restart (Risk R5).
  - `channel_callback` (`setup.py:53-74`): writes the selected channel ID to `log_settings.<channel_col>` (`setup.py:55-58`); `db_log_settings` sync with try/except + `log.warning` (`setup.py:59-62`); re-fetches the row and builds a new View, updates the "Aktif Kanal" line in the embed (`setup.py:64-74`).
  - `make_callback(button, col_name, state)` (`setup.py:76-89`): produces a nested `callback`; writes the new state (`setup.py:79-80`), attempts the sync (`setup.py:81-84`), refreshes the View (`setup.py:86-88`). `state` is the value at capture time; concurrent clicks can race (Risk R9).
  - `back_callback` (`setup.py:91-97`): returns to `LogSetupView`.

#### 6.2 Ticket system (`setup.py:230-353`)

- Selection items: `TicketCategorySelect(parent_view)` (`setup.py:230-241`, category channels), `TicketLogSelect(parent_view)` (`setup.py:244-255`, text channels), `TicketSupportRoleSelect(parent_view)` (`setup.py:258-268`, role). All three fill the `parent_view` field in the callback and call `update_save_button` (`setup.py:240-241`, `setup.py:254-255`, `setup.py:267-268`).
- **`TicketSetupView(bot)`** (`setup.py:271-281`): the initial values of `category_id`, `log_channel_id`, `support_role_id` are `None` (`setup.py:275-277`); adds the three items.
- `update_save_button(interaction)` (`setup.py:283-288`): if all three are filled, enables Save and makes it `success`; in every case `edit_message(view=self)`.
- `save_setup` (`setup.py:290-301`): ensures the `ticket_settings` row and writes the three columns (`setup.py:293-295`).
- `quick_setup` (`setup.py:303-321`): "🎫 Ticket Sistemi" category + `@everyone` hidden (`setup.py:308-309`), `📁・ticket-log` channel (`setup.py:310`), **only** `category_id` and `log_channel_id` are written to the DB — `support_role_id` is not written (`setup.py:312-314`) (Risk R10).
- `reset_setup` (`setup.py:323-332`): deletes the `ticket_settings` row; the message says the Discord channels were not deleted (`setup.py:329`).
- `send_panel` (`setup.py:334-353`, "📩 Destek Paneli Gönder"): reads `ticket_settings.panel_title/panel_desc`, defaults otherwise (`setup.py:338-340`); builds `Commands.tickets.TicketOpenView` via the `Tickets` cog and sends it **to the channel it is in** (`setup.py:347-351`); error message if there is no cog (`setup.py:352-353`). Caller: its own button. Note: this path does not check whether `support_role_id` is filled.

#### 6.3 Private voice rooms (`setup.py:356-440`)

- `VoiceHubSelect(parent_view)` (`setup.py:356-367`, voice channel), `VoiceCategorySelect(parent_view)` (`setup.py:370-381`, category) → fill `hub_id`/`category_id`.
- `VoiceSetupView(bot)` (`setup.py:384-392`); `update_save_button` enables Save once both fields are filled (`setup.py:394-399`).
- `save_setup` (`setup.py:401-411`): `INSERT OR REPLACE INTO private_voice_hubs` (`setup.py:404-405`).
- `quick_setup` (`setup.py:413-429`): "🎙️ Özel Odalar" category + "➕ Oda Oluştur" voice channel (`setup.py:418-419`) → written to the same table (`setup.py:421-422`). **Category permissions are not changed** (there is no counterpart here to the `@everyone` hiding in the log/ticket quick setups, `setup.py:418-422`).
- `reset_setup` (`setup.py:431-440`): deletes the `private_voice_hubs` row; existing private rooms/channels are not deleted.

#### 6.4 Leveling system (`setup.py:443-762`)

- Selection items: `LevelNotificationSelect(parent_view)` (`setup.py:443-454`, text; `channel_id`), `LevelIgnoreSelect(parent_view)` (`setup.py:457-468`, text+category, 1–10 selections; `ignored_channels` list).
- `XPUserSelect(bot)` (`setup.py:630-640`): member selection; if the selection is not a `discord.Member`, an ephemeral error (`setup.py:637-640`), otherwise opens `XPManageModal` (`setup.py:638`).
- **`XPManageModal(bot, target_user)`** (`setup.py:569-588`): two `TextInput`s — `amount` (max 10, `setup.py:575-580`) and `operation` (`setup.py:581-586`). `on_submit` (`setup.py:590-628`): `amount_str.isdigit()` and `>0` check (`setup.py:594-595`); operation set `["ekle","cikar","çıkar","sil"]` (`setup.py:597-598`) — `çıkar`/`sil` inputs are also accepted but fall into the `else` branch. Inner `_get_xp_needed(lvl) = 100*lvl² + 100` (`setup.py:604-605`). The `levels` row is ensured (`setup.py:607`), the profile is fetched (`setup.py:608-610`); in the add branch a level-overflow loop (`setup.py:612-617`), in the subtract branch a drop-down loop that stops at level 0 (`setup.py:619-627`). Messages are ephemeral (`setup.py:618`, `setup.py:628`). Caller: `XPUserSelect.callback` (`setup.py:638`).
- **Role reward**: `RewardRoleSelect(bot)` (`setup.py:501-508`, role selection) → `LevelRewardModal(bot, role)` (`setup.py:473-498`): `level_input` is required; `on_submit` validates a positive `int` (`setup.py:486-492`), writes to `level_rewards` with `ON CONFLICT(guild_id, level) DO UPDATE` (`setup.py:494-497`). Carrier: `RewardRoleSelectView(bot, parent_view)` (`setup.py:511-519`) — "Geri Dön" returns to `parent_view` (`setup.py:518-519`).
- **XP multiplier**: `MultiplierRoleSelect(bot)` (`setup.py:549-556`) → `LevelMultiplierModal(bot, role)` (`setup.py:521-546`): comma is converted to a dot and `float` is validated (`setup.py:534-540`), upsert into `level_multipliers` (`setup.py:542-545`). Carrier `MultiplierRoleSelectView(bot, parent_view)` (`setup.py:559-567`).
- `LevelSetupView(bot)` (`setup.py:642-651`): adds the three selection items. `update_save_button` enables Save only if `channel_id` is filled (`setup.py:653-658`) — the ignore list is optional.
  - `save_setup` (`setup.py:660-677`): `level_settings` upsert (`setup.py:663-666`); if `ignored_channels` is filled, first deletes the old records and re-adds them (`setup.py:667-670`) — if an empty list is sent, the old ignore records are **not deleted**.
  - `quick_setup` (`setup.py:679-696`): `🎉・seviye-atlama` channel (`setup.py:684`) + `level_settings` upsert (`setup.py:686-689`).
  - `reset_setup` (`setup.py:698-710`): `level_settings`, `level_rewards`, `level_ignores` are deleted (`setup.py:701-703`); the message says member XPs were not deleted (`setup.py:707`). **`level_multipliers` is not deleted** — the reset is incomplete (Risk R11).
  - `btn_reward` (`setup.py:714-716`) → `RewardRoleSelectView`; `btn_mult` (`setup.py:718-720`) → `MultiplierRoleSelectView`; `btn_view_settings` (`setup.py:722-745`): dumps the ignore/reward/multiplier queries (all three, `setup.py:725-727`) into an embed and sends it ephemerally (`setup.py:744-745`).
- `LevelDetailedSettingsDropdown(bot)` (`setup.py:747-762`): single option `web` (`setup.py:750`); the callback only shows a "Web Dashboard'a gidin" embed and removes the View (`setup.py:755-762`). (This class is **not added** to `LevelSetupView`; the `LevelSetupView.__init__` additions are limited to `setup.py:649-651` — dead code, Risk R12.)

#### 6.5 Form (application) wizard — step by step (`setup.py:765-1064`)

State carrier `FormWizardState(guild_id)` (`setup.py:765-775`): `form_id`, `title`, `form_type` (default 1), `channel_id`, `action_target`, `auto_approve` (0), `roles` ([]), `questions` ([]).

```
Step 0  FormSetupView                                  setup.py:1004-1046
          ├─ ✨ Hızlı Kurulum (button)                 setup.py:1010-1029
          ├─ 🛠️ Özel Form Oluştur (button)             setup.py:1031-1034
          ├─ 🗑️ Fabrika Ayarlarına Dön (button)         setup.py:1036-1046
          └─ FormDetailedSettingsDropdown (web)         setup.py:1049-1064
Step 1  FormInitModal.on_submit                        setup.py:982-1002
          → creates FormWizardState; form_id spaces
            become "-" and are lowercased               setup.py:993-995
Step 2  FormTypeSelectView.select_callback             setup.py:957-980
          type: 1=Normal Application, 2=Role Selection,
               4=Automatic Publish (Confession)        setup.py:963-967
Step 3  FormStep3View                                  setup.py:878-955
          for every type: log channel selection        setup.py:888-894
          type 4: + publish channel, + auto-approve button setup.py:896-909
          type 2: + role selection (1-25), + auto-role button setup.py:911-923
          ➡️ Devam: Soruları Belirle (row 4)           setup.py:925-927
Step 4  FormQuestionsModal.on_submit                   setup.py:777-838
          → writing to custom_forms + form_questions,
            in type 2, roles as JSON to action_target  setup.py:828-829
Final   FormSummonView.summon_callback                 setup.py:840-876
          → "summon_form"/"pending" record in web_actions setup.py:865-868
```

- **`FormSetupView(bot)`** (`setup.py:1004-1008`): adds `FormDetailedSettingsDropdown`.
  - `quick_setup` (`setup.py:1010-1029`): "📋 Başvurular" category + `gizli-başvuru-log` channel (`setup.py:1015-1016`); writes a fixed `form_id="yetkili-alim-1"`, title "Yetkili Alım Formu", `form_type=1`, `auto_approve=1` to `custom_forms` (`setup.py:1018-1022`) — **the same form is overwritten on every click** (query `INSERT OR REPLACE`).
  - `custom_form_setup` (`setup.py:1031-1034`): opens `FormInitModal`.
  - `reset_setup` (`setup.py:1036-1046`): only `custom_forms` is deleted (`setup.py:1039`); `form_questions` rows are orphaned (Risk R13).
- **`FormInitModal(bot)`** (`setup.py:982-1002`): fields `form_id` (max 50) + `title_input` (max 100) (`setup.py:986-990`). `on_submit` (`setup.py:992-1002`): builds `FormWizardState(str(guild.id))`, applies `form_id.value.replace(" ", "-").lower()` (`setup.py:994`); sends `FormTypeSelectView` with an ephemeral message (`setup.py:1002`). **Non-space characters or an empty ID are not validated** (Risk R14).
- **`FormTypeSelectView(state, bot)`** (`setup.py:957-970`, `timeout=300`): three options (`setup.py:963-967`). `select_callback` (`setup.py:972-980`): `state.form_type = int(...)` and moves to `FormStep3View`.
- **`FormStep3View(state, bot)`** (`setup.py:878-955`, `timeout=300`): `update_components()` (`setup.py:885-927`) rebuilds the items by type: always a log-channel ChannelSelect (row 0); for type 4 a publish channel (row 1) + auto-approve button (row 3); for type 2 a RoleSelect 1–25 (row 1) + auto-role button (row 3); in any case a "➡️ Devam" button (row 4). Callbacks: `log_channel_callback` (`setup.py:929-931`), `pub_channel_callback` (`setup.py:933-935`), `role_callback` (`setup.py:937-939`) — all three only do `defer()` + a write to the state field; `toggle_auto_approve` (`setup.py:941-944`) rebuilds the component and does `edit_message`.
- **`next_step`** (`setup.py:946-955`): checks in order — log channel required (`setup.py:947-948`), publish channel for type 4 (`setup.py:949-950`), ≥1 role for type 2 (`setup.py:951-952`) — if any fails, an ephemeral error; if it passes, `FormQuestionsModal` opens.
- **`FormQuestionsModal(state, bot)`** (`setup.py:777-838`): `q1` required, `q2..q5` optional, all max 100 (`setup.py:783-792`). `on_submit` (`setup.py:794-838`): skips empty optional questions (`setup.py:796-800`); `custom_forms` upsert (`setup.py:808-817`); old `form_questions` are deleted and new ones added (`setup.py:820-822`) — **these two writes are not a single transaction**; for type 2 the roles are written as `roles_json` to `action_target` (`setup.py:828-829`, the comments also document this design decision: `setup.py:824-827`); on success `FormSummonView` is shown (`setup.py:831-836`); `except Exception as e` returns the raw error to the user (ephemeral) (`setup.py:837-838`).
- **`FormSummonView(form_id, title, bot)`** (`setup.py:840-876`, `timeout=120`): text-channel selection (`setup.py:847-853`). `summon_callback` (`setup.py:855-876`): `uuid4` action_id (`setup.py:861`), payload `{"form_id", "target_channel_id"}` JSON (`setup.py:862`), `summon_form`/`pending` record in `web_actions` (`setup.py:865-868`); on error, `edit_original_response(content=f"❌ Hata oluştu: {e}")` — **not ephemeral**, the error is visible to everyone (`setup.py:875-876`).
- `FormDetailedSettingsDropdown(bot)` (`setup.py:1049-1064`): single `web` option; the callback shows the dashboard embed and removes the View. Access: because it cannot be reached from the main menu (§5.3), the wizard in practice opens via the `FormSetupView` import at `Commands/forms.py:574`.

#### 6.6 Suggestion system (`setup.py:1067-1140`)

- `SuggestionChannelSelect(parent_view)` (`setup.py:1067-1078`): text channel → `parent_view.channel_id`.
- `SuggestionSetupView(bot)` (`setup.py:1081-1087`); `update_save_button` enables Save once a channel is selected (`setup.py:1089-1094`).
- `save_setup` (`setup.py:1096-1109`): if `channel_id` exists, `suggestion_config` upsert (`setup.py:1100-1103`); otherwise finishes silently doing nothing (unreachable in practice because the button is disabled).
- `quick_setup` (`setup.py:1111-1128`): `💡・öneriler` channel (`setup.py:1116`) + upsert (`setup.py:1118-1121`).
- `reset_setup` (`setup.py:1130-1140`): deletes the `suggestion_config` row; the channel is not deleted.

#### 6.7 Automoderation (`setup.py:1143-1317`) — JSON file instead of DB

- `AutoModDetailedSettingsDropdown(bot)` (`setup.py:1143-1195`): options `profanity`/`link`/`spam` (`setup.py:1146-1148`). `_update_automod_status(guild_id, key, status)` (`setup.py:1153-1163`): reads/writes `Path("Data/automod.json")` (`setup.py:1156-1163`) — **relative path, depends on the CWD** (Risk R15). `callback` (`setup.py:1165-1195`): converts the selection to a key (`profanity→antiprofanity`, `link→antilink`, `spam→antispam`, `setup.py:1177-1179`), inverts the current state (`setup.py:1181-1186`), writes to the file, notifies with an embed and removes the View (`setup.py:1188-1195`). So this "detailed setting" is an on/off toggle, not a persistent settings panel.
- `AutoModLogSelect(parent_view)` (`setup.py:1198-1209`, text channel, optional) and `AutoModWhitelistRoleSelect(parent_view)` (`setup.py:1211-1221`, role).
- `AutoModSetupView(bot)` (`setup.py:1224-1233`); `update_save_button` enables once one of the two fields is filled (`setup.py:1235-1240`).
  - `save_setup` (`setup.py:1242-1270`): `log_channels[guild_id]` and `ignored_roles[guild_id]` are written to JSON (`setup.py:1252-1257`).
  - `quick_setup` ("✨ Max Güvenlik", `setup.py:1272-1294`): sets the three protection keys to `True` (`setup.py:1282-1287`).
  - `reset_setup` (`setup.py:1296-1317`): deletes this guild's records from the five keys (`setup.py:1306-1310`).
- Callers: the main menu (`setup.py:1470`) and `Commands/automod.py:229`.

#### 6.8 Forum and Giveaway (`setup.py:1320-1395`)

- `ForumSetupView(bot)` (`setup.py:1320-1324`): adds `ForumDetailedSettingsDropdown`. `quick_setup` (`setup.py:1326-1338`): creates the `💬・sunucu-forumu` forum channel (`setup.py:1331`); **nothing is written to the DB** — the channel ID is not stored. Callers: the main menu (`setup.py:1478`), `Commands/forums.py:26`.
- `ForumDetailedSettingsDropdown(bot)` (`setup.py:1341-1356`): single `web` option, dashboard embed (`setup.py:1349-1356`).
- `GiveawaySetupView(bot)` (`setup.py:1359-1363`): adds `GiveawayDetailedSettingsDropdown`. `quick_setup` (`setup.py:1365-1377`): `🎉・çekilişler` text channel (`setup.py:1370`); again no DB write; the message points to the `f.giveaway` commands (`setup.py:1374`). Callers: the main menu (`setup.py:1486`), `Commands/giveaways.py:133`.
- `GiveawayDetailedSettingsDropdown(bot)` (`setup.py:1380-1395`): single `web` option, dashboard embed.

---

### 7. View / Modal / Select inventory (43 classes, `setup.py`)

| Class | Line | Type | Timeout | Constructor / caller |
|---|---|---|---|---|
| `LogToggleView` | `setup.py:22` | View | `None` (`setup.py:24`) | `LogDetailedSettingsDropdown.callback` `setup.py:125`; its own callbacks `setup.py:65`, `setup.py:87` |
| `LogDetailedSettingsDropdown` | `setup.py:100` | Select | — (inside a View) | `LogSetupView` `setup.py:144` |
| `LogSetupView` | `setup.py:140` | View | `None` (`setup.py:142`) | `SetupDropdown` `setup.py:1423`; `settings.py:35`; `setup.py:97` |
| `TicketCategorySelect` | `setup.py:230` | ChannelSelect | — | `TicketSetupView` `setup.py:279` |
| `TicketLogSelect` | `setup.py:244` | ChannelSelect | — | `TicketSetupView` `setup.py:280` |
| `TicketSupportRoleSelect` | `setup.py:258` | RoleSelect | — | `TicketSetupView` `setup.py:281` |
| `TicketSetupView` | `setup.py:271` | View | `None` (`setup.py:273`) | `setup.py:1431`; `Commands/tickets.py:552` |
| `VoiceHubSelect` | `setup.py:356` | ChannelSelect | — | `VoiceSetupView` `setup.py:391` |
| `VoiceCategorySelect` | `setup.py:370` | ChannelSelect | — | `VoiceSetupView` `setup.py:392` |
| `VoiceSetupView` | `setup.py:384` | View | `None` (`setup.py:386`) | `setup.py:1439`; `Commands/private_voice.py:452` |
| `LevelNotificationSelect` | `setup.py:443` | ChannelSelect | — | `LevelSetupView` `setup.py:649` |
| `LevelIgnoreSelect` | `setup.py:457` | ChannelSelect (1–10) | — | `LevelSetupView` `setup.py:650` |
| `LevelRewardModal` | `setup.py:473` | Modal | — | `RewardRoleSelect.callback` `setup.py:508` |
| `RewardRoleSelect` | `setup.py:501` | RoleSelect | — | `RewardRoleSelectView` `setup.py:514` |
| `RewardRoleSelectView` | `setup.py:511` | View | `None` (`setup.py:513`) | `LevelSetupView.btn_reward` `setup.py:716` |
| `LevelMultiplierModal` | `setup.py:521` | Modal | — | `MultiplierRoleSelect.callback` `setup.py:556` |
| `MultiplierRoleSelect` | `setup.py:549` | RoleSelect | — | `MultiplierRoleSelectView` `setup.py:562` |
| `MultiplierRoleSelectView` | `setup.py:559` | View | `None` (`setup.py:561`) | `LevelSetupView.btn_mult` `setup.py:720` |
| `XPManageModal` | `setup.py:569` | Modal | — | `XPUserSelect.callback` `setup.py:638` |
| `XPUserSelect` | `setup.py:630` | UserSelect | — | `LevelSetupView` `setup.py:651` |
| `LevelSetupView` | `setup.py:642` | View | `None` (`setup.py:644`) | `setup.py:1447`; `Commands/leveling.py:767` |
| `LevelDetailedSettingsDropdown` | `setup.py:747` | Select | — | **Not added to any View** (`setup.py:649-651`) ⚠ |
| `FormWizardState` | `setup.py:765` | state class (not UI) | — | `FormInitModal.on_submit` `setup.py:993` |
| `FormQuestionsModal` | `setup.py:777` | Modal | — | `FormStep3View.next_step` `setup.py:954` |
| `FormSummonView` | `setup.py:840` | View | 120 s (`setup.py:842`) | `FormQuestionsModal.on_submit` `setup.py:836` |
| `FormStep3View` | `setup.py:878` | View | 300 s (`setup.py:880`) | `FormTypeSelectView.select_callback` `setup.py:980` |
| `FormTypeSelectView` | `setup.py:957` | View | 300 s (`setup.py:959`) | `FormInitModal.on_submit` `setup.py:1002` |
| `FormInitModal` | `setup.py:982` | Modal | — | `FormSetupView.custom_form_setup` `setup.py:1033-1034` |
| `FormSetupView` | `setup.py:1004` | View | `None` (`setup.py:1006`) | `Commands/forms.py:574` (unreachable from the main menu, §5.3) |
| `FormDetailedSettingsDropdown` | `setup.py:1049` | Select | — | `FormSetupView` `setup.py:1008` |
| `SuggestionChannelSelect` | `setup.py:1067` | ChannelSelect | — | `SuggestionSetupView` `setup.py:1087` |
| `SuggestionSetupView` | `setup.py:1081` | View | `None` (`setup.py:1083`) | `setup.py:1463`; `Commands/suggestions.py:41` |
| `AutoModDetailedSettingsDropdown` | `setup.py:1143` | Select | — | `AutoModSetupView` `setup.py:1233`; also its method `setup.py:1153` |
| `AutoModLogSelect` | `setup.py:1198` | ChannelSelect | — | `AutoModSetupView` `setup.py:1231` |
| `AutoModWhitelistRoleSelect` | `setup.py:1211` | RoleSelect | — | `AutoModSetupView` `setup.py:1232` |
| `AutoModSetupView` | `setup.py:1224` | View | `None` (`setup.py:1226`) | `setup.py:1471`; `Commands/automod.py:229` |
| `ForumSetupView` | `setup.py:1320` | View | `None` (`setup.py:1322`) | `setup.py:1479`; `Commands/forums.py:26` |
| `ForumDetailedSettingsDropdown` | `setup.py:1341` | Select | — | `ForumSetupView` `setup.py:1324` |
| `GiveawaySetupView` | `setup.py:1359` | View | `None` (`setup.py:1361`) | `setup.py:1487`; `Commands/giveaways.py:133` |
| `GiveawayDetailedSettingsDropdown` | `setup.py:1380` | Select | — | `GiveawaySetupView` `setup.py:1363` |
| `SetupDropdown` | `setup.py:1398` | Select | — | `SetupMainView` `setup.py:1496` |
| `SetupMainView` | `setup.py:1492` | View | `None` (`setup.py:1494`) | `setup_cmd` `setup.py:1518`; return `setup.py:227` |
| `SetupSystem` | `setup.py:1499` | Cog | — | `setup(bot)` `setup.py:1523` |

Notes:
- The only Views with timeouts are those in the form wizard (`FormSummonView` 120 s, `FormStep3View`/`FormTypeSelectView` 300 s; `setup.py:842`, `setup.py:880`, `setup.py:959`). All remaining Views have `timeout=None` — messages look like they "work" forever but, because there is no `bot.add_view` registration on bot restart, old buttons become non-functional (Risk R5).
- Selection items in the `parent_view` pattern (`Ticket*Select`, `Voice*Select`, `Level*Select`, `SuggestionChannelSelect`, `AutoMod*Select`) write the state to the parent in their `callback` and call `update_save_button`; e.g. `setup.py:239-241`, `setup.py:365-367`, `setup.py:452-454`, `setup.py:1076-1078`, `setup.py:1207-1209`.
- `update_save_button` implementations find the button by label and throw `IndexError` if not found: `[c for c in self.children if ...label == "💾 Kaydet"][0]` — `setup.py:284`, `setup.py:395`, `setup.py:654`, `setup.py:1090`, `setup.py:1236`.

---

### 8. Error paths

| # | Path | Behavior | Reference |
|---|---|---|---|
| E1 | unknown type in `f.log set` | Early return, message listing valid types | `settings.py:47-49` |
| E2 | `state ∉ {on, off}` (both `_toggle_*`) | Early return, error message; DB untouched | `settings.py:59-60`; `db_settings.py:123-124` |
| E3 | `f.dblog` called without a type | Type list + usage message | `db_settings.py:281-291` |
| E4 | empty `f.dblog` result | "log bulunamadı" message | `db_settings.py:302-303` |
| E5 | secondary-table sync error | Silently swallowed (`settings.py`) / swallowed (`db_settings.py`); `log.warning` on the `setup.py` side | `settings.py:71-73`; `db_settings.py:134-135`; `setup.py:61-62`, `setup.py:83-84`, `setup.py:197-198` |
| E6 | Modal numeric validation (level/multiplier/XP) | Ephemeral correction message, no DB write | `setup.py:491-492`, `setup.py:539-540`, `setup.py:594-598` |
| E7 | XP user is not a guild member | Ephemeral error | `setup.py:639-640` |
| E8 | missing selections at Form Step 3 | Ephemeral error, stay in the wizard | `setup.py:947-952` |
| E9 | DB error saving the form | Raw error text shown ephemerally | `setup.py:837-838` |
| E10 | DB error on summon record | Raw error text shown **to everyone** | `setup.py:875-876` |
| E11 | sending the panel when there is no Tickets cog | "Tickets modülü yüklenmemiş!" | `setup.py:352-353` |
| E12 | unknown system value in the main menu | "henüz yüklenmedi" ephemeral message (the app flaw triggers this) | `setup.py:1488-1489` |
| E13 | primary-table write error (`_toggle_*` step 3, channel callback, the `save_setup`s) | **Not caught**; falls to the discord.py command/interaction error path, a generic error goes to the user | `settings.py:64-65` (outside try); `setup.py:58`, `setup.py:293-295` |
| E14 | channel-creation error during quick setup (permission/rate-limit) | Half-finished category/channels may remain + nothing written to `log_settings`; no rollback (channel creation precedes the DB write) | `setup.py:152-179`, `setup.py:308-314`, `setup.py:1015-1022` |

---

### 9. Function count

Count with AST (`ast.walk`, nested functions included): `setup.py` 118 functions + 43 classes; `settings.py` 38 functions + 1 class; `db_settings.py` 38 functions (inner `sw` included, `db_settings.py:27`) + 1 class; `__init__.py` 0. Total **194 functions, 45 classes**. Nested functions: `callback` inside `LogToggleView.make_callback` (`setup.py:77`), `_get_xp_needed` inside `XPManageModal.on_submit` (`setup.py:604`), `sw` inside `DBSettings.db` (`db_settings.py:27`).

---

### 10. Repeated patterns (maintenance note)

- Toggle shortcuts are copied three times: `settings.py` (`f.log`), `db_settings.py` (`f.db`) and the `setup.py` View callbacks (`setup.py:80-88`, `setup.py:181-198`). Column names are hand-written in all three files; adding a new toggle requires changing all three places (see `LOG_CATEGORIES`, `setup.py:10-20`).
- Every `*SetupView` repeats the same three-button pattern: Save (disabled at start), Quick Setup, 🗑️ reset. The `update_save_button` logic is copied in five classes (`setup.py:283`, `setup.py:394`, `setup.py:653`, `setup.py:1089`, `setup.py:1235`).

---

### 11. Risks

- **R1 — `f.log` / `f.db` / `f.dblog` are unauthorized.** These commands have no `@kumiho_check` or permission decorator (`settings.py:2-6`, `db_settings.py:2-4`); any member can toggle log switches, change log channels (`settings.py:53`) and read the DB archive (`db_settings.py:294-298`). The only authorized path is `f.setup` (`setup.py:1510`).
- **R2 — No interaction authorization on View buttons.** Anyone who can see the panel message can use the Quick Setup, Save and especially the **Factory Reset/reset** buttons (`setup.py:208`, `setup.py:324`, `setup.py:432`, `setup.py:699`, `setup.py:1037`, `setup.py:1131`, `setup.py:1297`); no callback performs an `interaction.user` check. This is a second authorization hole, independent of R1.
- **R3 — The form wizard cannot be reached from the main menu.** The option value is `"app"` (`setup.py:1405`), the branch condition is `"form"` (`setup.py:1448`); the result is the E12 path (`setup.py:1488-1489`). Form setup is in practice only accessible from the `Commands/forms.py:574` entry point.
- **R4 — "synchronized" message while sync fails.** While the secondary-table update is swallowed, the confirmation message claims full sync (`settings.py:71-76`, `db_settings.py:134-138`); `log_settings` and `db_log_settings` can silently diverge.
- **R5 — `timeout=None` Views die on restart.** Almost all Views are defined without a timeout (e.g. `setup.py:24`, `setup.py:142`, `setup.py:273`); when the bot restarts, buttons/selections in old messages do not respond — no persistence registration (`bot.add_view`) exists anywhere. Form Views are on the safe side (timed, `setup.py:842`, `setup.py:880`, `setup.py:959`).
- **R6 — F-string column names.** SQL columns are embedded as `f"...SET {col}=?..."` (`settings.py:53`, `setup.py:58`, `db_settings.py:128`). Because the columns come from constants in the code they cannot be injected; but a hole would open if user input ever became a column in the future. Values are always parameter-bound.
- **R7 — Dead indicator `ses_camera_on`.** Shown on the panel (`db_settings.py:54`) but no command/View writes this column; the user sees a "Kapalı" they cannot turn off.
- **R8 — `dblog` robustness problems.** `len()` crash if `details=None` (`db_settings.py:314-315`); `limit` is unbounded and negative values can also be passed (`db_settings.py:279`, `db_settings.py:294`); more than 25 records exceed the embed field limit and cause an API error (`db_settings.py:309-317`).
- **R9 — Toggle race.** `make_callback` uses the `state` from capture time (`setup.py:46`, `setup.py:79`); two simultaneous clicks can flip the same old value and let the last writer win (the toggle becomes ineffective). Similarly, `FormStep3View.toggle_auto_approve` flips the state on the instance (`setup.py:942`).
- **R10 — Ticket quick-setup write gap.** Because `support_role_id` is not written, panel/permission flows can break on the side expecting a role (`setup.py:312-314`; the full-setup path writes it: `setup.py:294-295`).
- **R11 — Incomplete level reset.** `level_multipliers` is not deleted (`setup.py:701-703`); also, if the ignore list is saved empty, the old records remain (the `setup.py:667-670` condition).
- **R12 — Dead code.** `LevelDetailedSettingsDropdown` is defined but not added to any View (`setup.py:747`, compare `setup.py:649-651`); the `settings.py:6` `EmbedBuilder` import and the `settings.py:8`/`db_settings.py:7`/`setup.py:8` logger variables (in setup genuinely used for `log.warning`, `setup.py:62`) — the logger is never used on the settings/db_settings side.
- **R13 — Orphaned form questions.** Form reset does not clean `form_questions` (`setup.py:1039`); the `FormQuestionsModal` write is also not atomic, with two separate `execute`s (`setup.py:820-822`).
- **R14 — Unvalidated form ID.** Only space→`-` conversion and lowercasing exist (`setup.py:994`); an empty/invalid ID silently overwrites with a conflicting upsert (`setup.py:812`).
- **R15 — AutoMod JSON path depends on the CWD.** `Path("Data/automod.json")` is relative in four places (`setup.py:1156`, `setup.py:1172`, `setup.py:1249`, `setup.py:1279`, `setup.py:1303`); if the bot is started from a different directory it writes to / creates a different file. File read/write errors are not caught in the callbacks.
- **R16 — Quick-setup repetition.** No quick setup checks for existing categories/channels; clicking again creates a second category and nine more channels (`setup.py:152`, `setup.py:170-173`) and replaces the DB IDs with the new ones — the old channels are left ownerless.
- **R17 — Privacy inconsistency.** Log/Ticket quick setup hides the category from `@everyone` (`setup.py:154`, `setup.py:309`) but the Voice (`setup.py:418-419`), Form (`setup.py:1015-1016`) and Level (`setup.py:684`) quick setups do not hide it; the "gizli-başvuru-log" name (`setup.py:1016`) is not backed by permissions.
- **R18 — Error-message leak.** Form-save and summon errors show the raw exception text (`setup.py:838`, `setup.py:876`); the summon message is not even ephemeral.

---

### Support Tickets — `Commands/tickets.py`

> Scope: This section documents only the `Commands/tickets.py` file. Line references are in the form `Commands/tickets.py:<line>`. The `bot.db` schema/`fetchone`/`fetchall`/`execute`/`log_db_event` implementation outside this file, the definition of `core.checks.kumiho_check`, the bot prefix and `Commands.administration.setup.TicketSetupView` are not defined in this file; no inference about those behaviors is made in this section (`Commands/tickets.py:8`, `Commands/tickets.py:149-160`, `Commands/tickets.py:552`, `Commands/tickets.py:681-682`).

#### Architectural role

- Per the file header, this module is a server-based, database-integrated, modal-based modern support ticket system (`Commands/tickets.py:2-6`).
- The file has 5 classes: `TicketReasonModal`, `TicketCloseView`, `TicketConfirmCloseView`, `TicketOpenView` and the cog `Tickets(commands.Cog)` (`Commands/tickets.py:83`, `Commands/tickets.py:183`, `Commands/tickets.py:299`, `Commands/tickets.py:406`, `Commands/tickets.py:481`).
- The file has 21 function/method definitions (including 5 `__init__`s); all are covered below (`Commands/tickets.py:21`, `Commands/tickets.py:92`, `Commands/tickets.py:102`, `Commands/tickets.py:184`, `Commands/tickets.py:194`, `Commands/tickets.py:288`, `Commands/tickets.py:300`, `Commands/tickets.py:309`, `Commands/tickets.py:400`, `Commands/tickets.py:407`, `Commands/tickets.py:417`, `Commands/tickets.py:488`, `Commands/tickets.py:494`, `Commands/tickets.py:497`, `Commands/tickets.py:501`, `Commands/tickets.py:545`, `Commands/tickets.py:550`, `Commands/tickets.py:562`, `Commands/tickets.py:580`, `Commands/tickets.py:632`, `Commands/tickets.py:681`).
- The module's loading point is the `setup(bot)` function, which adds the `Tickets(bot)` cog (`Commands/tickets.py:681-682`).
- The `Tickets` cog's category name and emoji are given in the class attributes as `Destek ve İletişim` / `🎫` and reassigned inside `__init__` (`Commands/tickets.py:481-491`).
- `Tickets.__init__` only assigns the category/emoji and `self.bot`; starting `cleanup_task` is in `cog_load`, cancelling it is in `cog_unload` (`Commands/tickets.py:488-498`).
- All DB access in this file goes through `self.bot.db` / `self.cog.bot.db`; e.g. `fetchone`, `fetchall`, `execute` and conditional `log_db_event` calls (`Commands/tickets.py:108`, `Commands/tickets.py:116`, `Commands/tickets.py:144-147`, `Commands/tickets.py:149-160`, `Commands/tickets.py:505`, `Commands/tickets.py:521`).
- The file has no listener marked with `@commands.Cog.listener`; event-based entry points are `discord.ui` button callbacks, modal `on_submit`, commands and the `tasks.loop` cleanup task (`Commands/tickets.py:102`, `Commands/tickets.py:189-196`, `Commands/tickets.py:282-290`, `Commands/tickets.py:304-311`, `Commands/tickets.py:395-402`, `Commands/tickets.py:411-419`, `Commands/tickets.py:500-501`).
- The three main Views (`TicketCloseView`, `TicketConfirmCloseView`, `TicketOpenView`) are built to be persistent with `timeout=None` (`Commands/tickets.py:184-185`, `Commands/tickets.py:300-301`, `Commands/tickets.py:407-408`).
- This file contains no call re-registering persistent Views with `bot.add_view(...)`; the only registration is the `bot.add_cog(Tickets(bot))` line (`Commands/tickets.py:681-682`).

#### DB tables and referenced columns

The schema is not defined in this file; the columns below are read only from the SQL statements and row accesses in this file:

| Table | Columns (read from the file) | Reference |
|---|---|---|
| `ticket_settings` | `guild_id`, `ticket_counter`, `category_id`, `support_role_id`, `support_user_ids`, `admin_role_id`, `log_channel_id`, `panel_title`, `panel_desc` | `Commands/tickets.py:116`, `Commands/tickets.py:210`, `Commands/tickets.py:349`, `Commands/tickets.py:423`, `Commands/tickets.py:427`, `Commands/tickets.py:431`, `Commands/tickets.py:447`, `Commands/tickets.py:460`, `Commands/tickets.py:475`, `Commands/tickets.py:565-568`, `Commands/tickets.py:595`, `Commands/tickets.py:647` |
| `active_tickets` | `ticket_id`, `guild_id`, `channel_id`, `owner_id`, `reason`, `status`, `claimed_by` | `Commands/tickets.py:108`, `Commands/tickets.py:144-147`, `Commands/tickets.py:203`, `Commands/tickets.py:207`, `Commands/tickets.py:260`, `Commands/tickets.py:318`, `Commands/tickets.py:325-326`, `Commands/tickets.py:373`, `Commands/tickets.py:505`, `Commands/tickets.py:521`, `Commands/tickets.py:589-590`, `Commands/tickets.py:641-642` |

- The values `ticket_settings.support_role_id`, `support_user_ids` and `admin_role_id` are parsed in this file both as a JSON list and as a single value; a value not in a list is resolved as a single role with `guild.get_role(int(...))` (`Commands/tickets.py:216-242`, `Commands/tickets.py:430-473`, `Commands/tickets.py:598-620`, `Commands/tickets.py:650-672`).
- The `active_tickets.status` value is written as `'open'` at opening, updated to `'closed'` on close confirmation, and the cleanup task queries these two values separately (`Commands/tickets.py:144-147`, `Commands/tickets.py:372-373`, `Commands/tickets.py:505`, `Commands/tickets.py:521`).
- `active_tickets.claimed_by` is written with the ID of the claiming staffer on claim, and whether it is filled is checked on a second claim attempt (`Commands/tickets.py:207-208`, `Commands/tickets.py:260`).

#### Each class/function: what it does, who calls it, parameters/return

The "Who calls it" column lists only callers visible in this file; callers belonging to the discord.py lifecycle are not explicitly visible in this file.

| Function | What it does / parameters / return | Who calls it | Ref |
|---|---|---|---|
| `generate_html_transcript(channel, bot) -> str` (async) | Reads the channel's last 1000 messages with `history(limit=1000, oldest_first=True)` and produces a single HTML text; image attachments are embedded in a base64 `data:` URI, other attachments are written as links; the `bot` parameter is not used in the body; on error returns partial HTML | `TicketConfirmCloseView.confirm_close` | `Commands/tickets.py:21`, `Commands/tickets.py:46-80`, `Commands/tickets.py:320` |
| `TicketReasonModal.__init__(cog, guild, category, support_roles, support_users, admin_roles, ticket_counter)` | Stores the modal fields and the cog, guild, category, support roles/users, admin roles and counter value needed to open the ticket as attributes | `TicketOpenView.open_ticket` | `Commands/tickets.py:92-100`, `Commands/tickets.py:477-478` |
| `TicketReasonModal.on_submit(interaction: discord.Interaction)` (async) | First does `defer(ephemeral=True)`; rejects if the user's open-ticket count has reached 3; produces a `ticket_id` with counter+1 and updates the counter row; sets up channel permissions and creates a text channel; `INSERT`s into `active_tickets`; writes `log_db_event("ticket_create", ...)` if present; sends the user a confirmation and an embedded `TicketCloseView` to the channel; on a channel-creation error returns with an error message | Discord modal submission (when the user submits the form) | `Commands/tickets.py:102-180` |
| `TicketCloseView.__init__(cog: "Tickets", ticket_id: str = None) -> None` | Builds the View with `timeout=None`; stores `cog` and the optional `ticket_id` | `TicketReasonModal.on_submit` (`TicketCloseView(self.cog, ticket_id)`) | `Commands/tickets.py:184-187`, `Commands/tickets.py:179-180` |
| `TicketCloseView.claim_ticket(interaction, button) -> None` (async, button callback) | Does `defer()`; finds the ticket by `channel_id`, rejects if missing / `claimed_by` is filled; if a support user/role or `administrator`, sets the support roles'/users' channel permissions to `None`, grants permission to the clicker; updates `claimed_by`; writes `log_db_event("ticket_claim", setting_key="ticket_create_on", ...)`; makes the button `Sahiplenildi` and disables it and sends an announcement to the channel | "🙋‍♂️ Sahiplen" button (`custom_id="claim_ticket_btn"`) | `Commands/tickets.py:189-280` |
| `TicketCloseView.close_ticket(interaction, button) -> None` (async, button callback) | Without an authorization check, only sends the "kapatmak istediğinize emin misiniz?" message with `TicketConfirmCloseView(self.cog)` as `ephemeral=False` | "Ticketi Kapat" button (`custom_id="close_ticket_btn"`) | `Commands/tickets.py:282-296` |
| `TicketConfirmCloseView.__init__(cog: "Tickets") -> None` | Builds the View with `timeout=None`; stores only `cog`, does not take a `ticket_id` | `TicketCloseView.close_ticket` | `Commands/tickets.py:300-302`, `Commands/tickets.py:291-296` |
| `TicketConfirmCloseView.confirm_close(interaction, button) -> None` (async, button callback) | Does `defer()`; produces the transcript; finds the owner from the DB record or the numeric ID in the channel `topic`; tries to send the transcript to the owner by DM; if `log_channel_id` exists sends the transcript to the log channel; sets `status='closed'` in the DB; writes `log_db_event("ticket_close", setting_key="ticket_close_on", ...)`; waits 5 seconds and tries to delete the channel | "Evet, Kapat" button (`custom_id="confirm_close_btn"`) | `Commands/tickets.py:304-393` |
| `TicketConfirmCloseView.cancel_close(interaction, button) -> None` (async, button callback) | Only deletes the interaction message | "İptal" button (`custom_id="cancel_close_btn"`) | `Commands/tickets.py:395-403` |
| `TicketOpenView.__init__(cog: "Tickets") -> None` | Builds the View with `timeout=None`; stores only `cog` | `Tickets.ticket_setup` | `Commands/tickets.py:407-409`, `Commands/tickets.py:575-576` |
| `TicketOpenView.open_ticket(interaction, button) -> None` (async, button callback) | If there is no `ticket_settings` row, sends an ephemeral error; resolves category, support roles/users and admin roles from the DB, builds `TicketReasonModal` and shows it with `send_modal` | "Ticket Aç" button (`custom_id="open_ticket_btn"`) | `Commands/tickets.py:411-478` |
| `Tickets.__init__(bot: commands.Bot) -> None` | Assigns the category/emoji attributes and `self.bot` | Module `setup(bot)` | `Commands/tickets.py:488-491`, `Commands/tickets.py:681-682` |
| `Tickets.cog_load() -> None` (async) | Calls `cleanup_task.start()` | discord.py cog lifecycle | `Commands/tickets.py:494-495` |
| `Tickets.cog_unload() -> None` | Calls `cleanup_task.cancel()` | discord.py cog lifecycle | `Commands/tickets.py:497-498` |
| `Tickets.cleanup_task()` (async, `@tasks.loop(minutes=30)`) | First tries to delete the channels of `status='closed'` records and deletes the DB rows; then for `status='open'` records, if there is no channel, verifies with `fetch_channel` and deletes the DB row if really gone; swallows the general error with `log.error` | Scheduler loop started by `cog_load` | `Commands/tickets.py:500-542` |
| `Tickets.before_cleanup()` (async) | Waits `await self.bot.wait_until_ready()` | `cleanup_task.before_loop` hook | `Commands/tickets.py:544-546` |
| `Tickets.ticket_group(ctx: commands.Context) -> None` (async, command group) | Body of the `ticket` group's `invoke_without_command=True`; lazy-imports `Commands.administration.setup.TicketSetupView` and sends a setup message with embed + view; does not read the DB | `{prefix}ticket` (without subcommand) | `Commands/tickets.py:548-558` |
| `Tickets.ticket_setup(ctx: commands.Context) -> None` (async, command) | Reads the `ticket_settings` row for `panel_title`/`panel_desc`, uses default title/description if missing; sends embed + `TicketOpenView(self)` | `{prefix}ticket setup` | `Commands/tickets.py:560-576` |
| `Tickets.ticket_add(ctx, member: discord.Member = None) -> None` (async, command) | If no member is given sends a usage message, if the channel name does not start with `ticket-` sends an error; checks the owner from DB/`topic`, authorization via owner/admin (`administrator` or `manage_channels`)/support; grants `member` channel permissions and sends confirmation | `{prefix}ticket add <@user>` | `Commands/tickets.py:578-628` |
| `Tickets.ticket_remove(ctx, member: discord.Member = None) -> None` (async, command) | Does the same pre-checks and authorization check as `ticket_add`; removes the target member's channel permissions with `overwrite=None` and sends confirmation | `{prefix}ticket remove <@user>` | `Commands/tickets.py:630-678` |
| `setup(bot: commands.Bot) -> None` (async) | Does `await bot.add_cog(Tickets(bot))` | discord.py extension loader | `Commands/tickets.py:681-682` |

##### Modal field

- `TicketReasonModal.reason` is a required `TextInput` with label `Lütfen iletişime geçme sebebinizi belirtin`, paragraph style, and `max_length=1000` (`Commands/tickets.py:83-90`).
- The modal's title is given in the class decoration as `Destek Talebi Aç` (`Commands/tickets.py:83`).

#### Each command: name / usage / flow / parameters / permissions / DB

| Command | Usage | Flow | Parameters | Permissions | DB |
|---|---|---|---|---|---|
| `ticket` (group, without subcommand) | `{prefix}ticket` (`Commands/tickets.py:548-551`) | `TicketSetupView` is imported, the setup embed + view are sent to that channel (`Commands/tickets.py:552-558`) | Only `ctx` (`Commands/tickets.py:550`) | `@kumiho_check("owner")` (`Commands/tickets.py:549`) | No DB read/write (`Commands/tickets.py:550-558`) |
| `ticket setup` | The docstring body writes `{prefix}setup`; the real registration is group name `ticket` + command name `setup` (`Commands/tickets.py:548`, `Commands/tickets.py:560-563`) | `panel_title`/`panel_desc` are read from the DB, defaults are chosen if missing; embed + `TicketOpenView` are sent (`Commands/tickets.py:564-576`) | Only `ctx` (`Commands/tickets.py:562`) | `@kumiho_check("owner")` (`Commands/tickets.py:561`) | `ticket_settings` SELECT: `panel_title, panel_desc` (`Commands/tickets.py:565`) |
| `ticket add` | `{prefix}ticket add <@user>` (`Commands/tickets.py:583-585`) | If no member, rejected with usage; if the channel name does not start with `ticket-`, rejected; owner found from DB/`topic`; owner/admin/support checked; permission granted to the target and confirmation sent (`Commands/tickets.py:584-628`) | `ctx`, `member: discord.Member = None` (`Commands/tickets.py:580-582`) | Decorator `@kumiho_check("owner")` (`Commands/tickets.py:579`); additionally, in-function owner or `administrator`/`manage_channels` or support user/role (`Commands/tickets.py:592-593`, `Commands/tickets.py:595-623`) | `active_tickets.owner_id` SELECT (`Commands/tickets.py:589`); `ticket_settings.support_role_id, support_user_ids` SELECT (`Commands/tickets.py:595`) |
| `ticket remove` | `{prefix}ticket remove <@user>` (`Commands/tickets.py:635-637`) | Same pre-checks and authorization check as `ticket add`; the target member's channel permission is set to `None` (`Commands/tickets.py:636-678`) | `ctx`, `member: discord.Member = None` (`Commands/tickets.py:632-634`) | Decorator `@kumiho_check("owner")` (`Commands/tickets.py:631`); additionally, in-function owner or `administrator`/`manage_channels` or support user/role (`Commands/tickets.py:644-645`, `Commands/tickets.py:647-675`) | `active_tickets.owner_id` SELECT (`Commands/tickets.py:641`); `ticket_settings.support_role_id, support_user_ids` SELECT (`Commands/tickets.py:647`) |

- `kumiho_check` is imported from `core.checks` in this file and its definition is not in this file; from this file it is only seen applied with the `"owner"` argument on every command (`Commands/tickets.py:8`, `Commands/tickets.py:549`, `Commands/tickets.py:561`, `Commands/tickets.py:579`, `Commands/tickets.py:631`).
- The `ticket` group is defined with `invoke_without_command=True`; a call without a subcommand runs the body (`Commands/tickets.py:548-550`).

#### Ticket opening flow

1. The "Ticket Aç" button in the panel message calls the `TicketOpenView.open_ticket` callback (`Commands/tickets.py:411-419`).
2. The callback fetches the `ticket_settings` row by `guild_id`; if there is no row it returns with an ephemeral error (`Commands/tickets.py:423-425`).
3. The category ID is resolved with `guild.get_channel(int(category_id))`; if the ID is empty the category becomes `None` (`Commands/tickets.py:427-428`).
4. If `support_role_id` is a JSON list each role is resolved, otherwise a single role is resolved; on a resolution error the raw value is re-resolved as a single role (`Commands/tickets.py:430-444`).
5. If `support_user_ids` is a JSON list each member is resolved with `guild.get_member(int(u_id))`; on error the list is left empty (`Commands/tickets.py:446-456`).
6. `admin_role_id` is also resolved with the same list/single-value logic as `support_role_id` (`Commands/tickets.py:458-473`).
7. `ticket_counter` is taken from the row (`None` falls back to 0) and `TicketReasonModal(self.cog, guild, category, support_roles, support_users, admin_roles, ticket_counter)` is shown with `send_modal` (`Commands/tickets.py:475-478`).
8. When the user submits the form, `TicketReasonModal.on_submit` does `defer(ephemeral=True)` (`Commands/tickets.py:102-104`).
9. The user's count of `status='open'` tickets is queried; if the count is 3 or more it returns with an ephemeral error (`Commands/tickets.py:108-110`).
10. `ticket_num = ticket_counter + 1` and `ticket_id = f"{ticket_num:03d}-{user.name}"` are produced (`Commands/tickets.py:112-113`).
11. `ticket_settings.ticket_counter` is updated with the new number (`Commands/tickets.py:115-116`).
12. Channel permissions are set up: `view_channel=False` for `@everyone` (`guild.default_role`); `view_channel=True, send_messages=True, read_message_history=True` for the owner, the bot itself, each support role, each support user and each admin role (`Commands/tickets.py:118-131`).
13. `guild.create_text_channel(name=ticket_id, category=self.category, overwrites=overwrites, topic=str(user.id), reason=...)` is attempted; if it errors, it returns to the user with an error notification (`Commands/tickets.py:133-142`).
14. If the channel is opened successfully, a row `(ticket_id, guild_id, channel_id, owner_id, reason=self.reason.value, status='open')` is added to `active_tickets` (`Commands/tickets.py:144-147`).
15. If there is a `db` on `bot`, `log_db_event(event_type="ticket_create", setting_key="ticket_create_on", ...)` is written (`Commands/tickets.py:149-160`).
16. An ephemeral confirmation mentioning the channel is sent to the user (`Commands/tickets.py:162`).
17. Support role/user mentions are combined; if empty the text becomes `Yetkililer` (`Commands/tickets.py:164-166`).
18. An embed mentioning the owner and containing the reason text, plus `TicketCloseView(self.cog, ticket_id)`, is sent to the channel (`Commands/tickets.py:168-180`).

#### Ticket claiming flow

1. The "🙋‍♂️ Sahiplen" button calls the `TicketCloseView.claim_ticket` callback (`Commands/tickets.py:189-196`).
2. The callback does `defer()`, fetches the ticket by `channel_id`; if there is no record it sends an ephemeral error (`Commands/tickets.py:197-205`).
3. If `claimed_by` is filled, a second claim is rejected and the first claimer's mention is shown (`Commands/tickets.py:207-208`).
4. `support_user_ids` and `support_role_id` are resolved from the `ticket_settings` row with the JSON list/single-value logic; JSON errors are swallowed with `pass`, on a role error the raw value is re-resolved as a single role (`Commands/tickets.py:210-242`).
5. `is_admin` is the interaction user's `guild_permissions.administrator` permission (`Commands/tickets.py:244`).
6. If the user is neither support nor admin, it returns with an ephemeral error (`Commands/tickets.py:246-247`).
7. The support roles' and support users' channel permissions are removed with `overwrite=None` (`Commands/tickets.py:249-255`).
8. The claiming user is granted `view_channel/send_messages/read_message_history=True` permissions (`Commands/tickets.py:257`).
9. `active_tickets.claimed_by` is updated with the clicker's ID (`Commands/tickets.py:259-260`).
10. If `db` exists, `log_db_event(event_type="ticket_claim", setting_key="ticket_create_on", ...)` is written; the comment in the code says this key is reused for convenience (`Commands/tickets.py:262-273`).
11. The button is made `disabled=True`, style `secondary` and label `Sahiplenildi`; the existing message is updated with `view=self` (`Commands/tickets.py:275-278`).
12. A claiming announcement is sent to the channel (`Commands/tickets.py:280`).

#### Ticket closing and transcript flow

1. The "Ticketi Kapat" button calls the `TicketCloseView.close_ticket` callback (`Commands/tickets.py:282-290`).
2. The callback sends the confirmation message with `TicketConfirmCloseView(self.cog)` visibly to everyone in the channel (`ephemeral=False`) (`Commands/tickets.py:291-296`).
3. The "İptal" button in the `TicketConfirmCloseView.cancel_close` callback only deletes the interaction message (`Commands/tickets.py:395-403`).
4. The "Evet, Kapat" button calls the `confirm_close` callback, the callback does `defer()` (`Commands/tickets.py:304-312`).
5. The active ticket record is fetched by `channel_id` (`Commands/tickets.py:318`).
6. The transcript HTML is produced with `generate_html_transcript(channel, self.cog.bot)` (`Commands/tickets.py:320`).
7. The owner is found via the `owner_id` in the DB record first, or, if the channel `topic` is numeric, via that value; `ticket_id` is the value in the DB, or the channel name if there is none (`Commands/tickets.py:322-330`).
8. If the owner member is found, an attempt is made to send a red embed and the `transcript-{ticket_id}.html` file to their DM; errors are swallowed (`Commands/tickets.py:332-346`).
9. If `ticket_settings.log_channel_id` exists, the log channel is found and the same transcript file is sent with an embed; errors are swallowed (`Commands/tickets.py:349-369`).
10. If a ticket record exists, `status='closed'` is updated (`Commands/tickets.py:371-373`).
11. If `db` exists, `log_db_event(event_type="ticket_close", setting_key="ticket_close_on", ...)` is written (`Commands/tickets.py:375-386`).
12. The channel is sent the "5 saniye içinde siliniyor" message, `asyncio.sleep(5)` is awaited and the channel is attempted to be deleted; deletion errors are swallowed (`Commands/tickets.py:388-393`).

##### Transcript generation (`generate_html_transcript`)

- In the template head, the channel name is written raw inside `<title>` and `<h2>` (`Commands/tickets.py:23-44`).
- Messages are fetched from oldest to newest with `channel.history(limit=1000, oldest_first=True)` (`Commands/tickets.py:46-47`).
- For each message, the time is in `%Y-%m-%d %H:%M:%S` format, the content is via `clean_content`, and line breaks are written with `<br>` (`Commands/tickets.py:48-49`).
- Image attachments (if `content_type` starts with `image/`) are read with `a.read()` and embedded as a base64 `data:` URI; on a read error, a could-not-download link is written (`Commands/tickets.py:53-60`).
- For non-image attachments, the file name and URL are written as a link (`Commands/tickets.py:61-62`).
- The message body is added to the template with the avatar URL, the author's `display_name`, the time, and the text (`Commands/tickets.py:64-75`).
- There is a `try/except Exception: pass` wrapping the entire history-reading loop; if an error occurs, the partial HTML up to that point is returned with `</body></html>` appended (`Commands/tickets.py:46`, `Commands/tickets.py:76-80`).

#### View / Modal / button callbacks and listeners

| Item | Type / `custom_id` | Bound flow | Ref |
|---|---|---|---|
| `TicketReasonModal.reason` | `TextInput` (paragraph, required, max 1000) | Collects the opening reason; its value is written to the DB `reason` column and the opening embed | `Commands/tickets.py:83-90`, `Commands/tickets.py:146`, `Commands/tickets.py:173` |
| `TicketReasonModal.on_submit` | Modal submit | Ticket limit check, counter, channel creation, DB insert, log and welcome message | `Commands/tickets.py:102-180` |
| `TicketCloseView.claim_ticket` | Button, `claim_ticket_btn`, primary | Claiming: permission check, moving permissions from support to the claimer, DB `claimed_by` | `Commands/tickets.py:189-280` |
| `TicketCloseView.close_ticket` | Button, `close_ticket_btn`, danger (`🔒`) | Only sends the confirmation View; does not close by itself | `Commands/tickets.py:282-296` |
| `TicketConfirmCloseView.confirm_close` | Button, `confirm_close_btn`, danger | Transcript + DM + log channel + DB `closed` + channel deletion | `Commands/tickets.py:304-393` |
| `TicketConfirmCloseView.cancel_close` | Button, `cancel_close_btn`, secondary | Deletes the confirmation message | `Commands/tickets.py:395-403` |
| `TicketOpenView.open_ticket` | Button, `open_ticket_btn`, blurple (`🎟️`) | Reads the settings and shows `TicketReasonModal` | `Commands/tickets.py:411-478` |
| `Tickets.cleanup_task` | `tasks.loop(minutes=30)` (not a listener) | Cleans up closed and ghost open ticket channels/DB rows | `Commands/tickets.py:500-542` |
| `Tickets.before_cleanup` | `cleanup_task.before_loop` hook | Waits for `wait_until_ready()` | `Commands/tickets.py:544-546` |

- There is no `@commands.Cog.listener` in the file; therefore the only event listeners visible from this file are the callbacks above and the scheduled cleanup task (`Commands/tickets.py:102`, `Commands/tickets.py:189-196`, `Commands/tickets.py:500-501`, `Commands/tickets.py:544-546`).

#### Cleanup task (`cleanup_task`) flow

1. The task is started in `cog_load` with `cleanup_task.start()`, and cancelled in `cog_unload` with `cancel()` (`Commands/tickets.py:494-498`).
2. Before the loop, `before_cleanup` waits until the bot is ready (`Commands/tickets.py:544-546`).
3. The task runs every 30 minutes (`Commands/tickets.py:500-501`).
4. Closed tickets are fetched with `status='closed'`; if the guild and channel are found, the channel is attempted to be deleted with the reason `Cleanup of ghost ticket channel` (`Commands/tickets.py:504-514`).
5. If channel deletion raises `discord.NotFound` it is swallowed, other errors are written with `log.error` (`Commands/tickets.py:510-516`).
6. The closed ticket row is deleted from the DB at the end of the loop regardless of whether the guild/channel was found (`Commands/tickets.py:517-518`).
7. Open tickets are fetched; if the guild is found and the channel is not in cache, it is verified with `guild.fetch_channel` (`Commands/tickets.py:521-529`).
8. If `fetch_channel` raises `discord.NotFound`, the channel is treated as really gone and the DB row is deleted, with an info log written (`Commands/tickets.py:528-539`).
9. If `fetch_channel` raises `discord.Forbidden` or another error occurs, the channel is assumed to exist and the row is not deleted (`Commands/tickets.py:532-535`).
10. A general `except Exception` wrapping the whole loop swallows the error with `log.error` (`Commands/tickets.py:503`, `Commands/tickets.py:541-542`).

#### Error paths

- On opening, if there is no `ticket_settings` row, `TicketOpenView.open_ticket` sends an ephemeral error and does not show the modal (`Commands/tickets.py:423-425`).
- On opening, if the user has 3 or more open tickets, `on_submit` returns with an ephemeral error before updating the counter (`Commands/tickets.py:108-110`).
- If channel creation (`create_text_channel`) errors, an error text is sent to the user; at this point the counter has already been updated, but the `active_tickets` row has not yet been added (`Commands/tickets.py:112-116`, `Commands/tickets.py:133-142`, `Commands/tickets.py:144-147`).
- On claiming, if the ticket is not in the DB, an ephemeral error is sent (`Commands/tickets.py:203-205`).
- On claiming, if `claimed_by` is filled, a second claim is rejected (`Commands/tickets.py:207-208`).
- On claiming, JSON parsing errors are handled with `pass` in the support user list, and by treating the raw value as a single role in the support role list (`Commands/tickets.py:216-242`).
- On claiming, if there is no permission, an ephemeral error is sent (`Commands/tickets.py:244-247`).
- On opening, a JSON error in support role resolution falls back to resolving the raw value as a single role; the error paths in support user and admin role resolution differ (`Commands/tickets.py:432-456`, `Commands/tickets.py:461-473`).
- On closing, a DM-to-owner sending error is swallowed (`Commands/tickets.py:334-346`).
- On closing, a sending error to the log channel is swallowed (`Commands/tickets.py:352-369`).
- On closing, a channel deletion error is swallowed (`Commands/tickets.py:390-393`).
- On transcript history reading, a general error is swallowed and partial HTML is returned (`Commands/tickets.py:46`, `Commands/tickets.py:76-80`).
- On transcript image attachment reading, if an error occurs, a could-not-download link is written instead of the base64 embed (`Commands/tickets.py:54-60`).
- In the `ticket add` / `ticket remove` commands, if no member is given, a usage message is sent (`Commands/tickets.py:584-585`, `Commands/tickets.py:636-637`).
- The `ticket add` / `ticket remove` commands are rejected if the channel name does not start with `ticket-` (`Commands/tickets.py:586-587`, `Commands/tickets.py:638-639`).
- In the `ticket add` / `ticket remove` commands, an author who is not owner/admin/support is rejected (`Commands/tickets.py:622-623`, `Commands/tickets.py:674-675`).
- In the cleanup task, if channel deletion errors other than `NotFound`, `log.error` is written; the task's general error is also swallowed with `log.error` (`Commands/tickets.py:510-516`, `Commands/tickets.py:541-542`).
- In the cleanup task, if an open ticket's channel cannot be verified due to `Forbidden` or a general error, it is assumed to exist and the row is kept (`Commands/tickets.py:528-538`).

#### Risks

The following are risks arising from the code, tied to the evidence lines in this file:

1. **There is no permission check on the close buttons.** `close_ticket` only sends the confirmation View, and `confirm_close` does not check whether the clicker is owner/support/admin; any click by someone who can see the channel can close the ticket and have the channel deleted (`Commands/tickets.py:288-296`, `Commands/tickets.py:309-393`).
2. **The `ticket add`/`ticket remove` channel-name condition may not match the opened channel name.** The opened channel name is generated in the form `{sıra:03d}-{kullanıcı adı}`, whereas the commands require the channel name to start with `ticket-`; unless the channel is renamed, the commands are rejected under this condition (`Commands/tickets.py:112-113`, `Commands/tickets.py:134-135`, `Commands/tickets.py:586-587`, `Commands/tickets.py:638-639`).
3. **There is a counter race condition and gap risk.** The counter is derived from the instantaneous value read when the modal is opened and is written before the channel is created; two concurrent openings can get the same number, and on a channel creation error the number is consumed (`Commands/tickets.py:112-116`, `Commands/tickets.py:141-142`, `Commands/tickets.py:475-478`).
4. **The DB insert after the channel is opened is unprotected.** While channel creation is in a `try`, the subsequent `active_tickets` INSERT is not in the same `try`; if the insert errors, a DB record corresponding to the channel may not be created (`Commands/tickets.py:133-147`).
5. **The transcript HTML carries an unescaped generation risk.** The channel name, `display_name`, `clean_content`, file name, and URL are embedded into the template without escaping; these values can contain HTML/JS (`Commands/tickets.py:28`, `Commands/tickets.py:42`, `Commands/tickets.py:49`, `Commands/tickets.py:58`, `Commands/tickets.py:62`, `Commands/tickets.py:69-72`).
6. **The transcript carries a memory/size risk.** The last 1000 messages are read and each image attachment is loaded into memory with `await a.read()` and converted to base64 text; large/image-heavy histories can grow the transcript size (`Commands/tickets.py:47`, `Commands/tickets.py:54-58`).
7. **`ticket_id` is stored but not used in the claiming flow.** `TicketCloseView.ticket_id` is stored, but `claim_ticket` finds the record with `channel_id`; in a wrong/mixed message context, identity is tied to the channel record (`Commands/tickets.py:184-187`, `Commands/tickets.py:203`, `Commands/tickets.py:260`).
8. **Admin roles are not included in permission cleanup on claiming.** Cleanup only sets support roles and support users to `None`; there is no similar cleanup for admin roles allowed on opening (`Commands/tickets.py:124-131`, `Commands/tickets.py:249-255`).
9. **On claiming, the visible text and the permission result may not be the same.** The announcement text says "sadece bilet sahibi, işlemi üstlenen yetkili ve üst düzey yöneticiler" can see it, but the code does not reset admin roles' permissions (`Commands/tickets.py:249-257`, `Commands/tickets.py:280`).
10. **`ticket remove` makes no role distinction for the target.** The code does not check whether the member to be removed protects the owner, the bot, or itself (`ctx.author`); permission removal is done directly with `overwrite=None` (`Commands/tickets.py:677-678`).
11. **DM/log transcript sending can fail silently.** On owner DM and log channel sending errors there is no feedback to the user/log, and the flow continues with DB closing and channel deletion (`Commands/tickets.py:334-369`, `Commands/tickets.py:371-393`).
12. **If channel deletion fails silently, DB state and channel state can diverge.** The DB is made `closed` first, the deletion error is swallowed; the fix depends on the next cleanup loop finding the closed record again (`Commands/tickets.py:371-393`, `Commands/tickets.py:504-518`).
13. **The `ticket_setup` docstring contains a wrong usage indicator.** While the docstring says `{prefix}setup`, the record is, under the `ticket` group, the `setup` command (`Commands/tickets.py:548`, `Commands/tickets.py:560-563`).
14. **The command decorator and in-function permission check can conflict.** While every command has `@kumiho_check("owner")`, `ticket_add`/`ticket_remove` additionally perform owner/admin/support checks; the width of the `"owner"` gate cannot be seen from this file (`Commands/tickets.py:8`, `Commands/tickets.py:579`, `Commands/tickets.py:592-593`, `Commands/tickets.py:622-623`, `Commands/tickets.py:631`, `Commands/tickets.py:644-645`, `Commands/tickets.py:674-675`).
15. **Registration of persistent Views on bot restart is absent in this file.** Views are set up with `timeout=None` and `custom_id`s point to persistent buttons, but there is no `bot.add_view` call in this file; if registration is not done in another file, old message buttons can be left unanswered (`Commands/tickets.py:184-185`, `Commands/tickets.py:189-193`, `Commands/tickets.py:282-287`, `Commands/tickets.py:304-308`, `Commands/tickets.py:395-399`, `Commands/tickets.py:407-416`, `Commands/tickets.py:681-682`).
16. **JSON role/user parsing is repeated in three places and error behaviours differ.** The same list/single-value resolution is written separately on claiming and on opening; on error, one path treats the raw value as a single role while the other leaves an empty list (`Commands/tickets.py:216-242`, `Commands/tickets.py:430-473`).
17. **The `topic` fallback is weak as an identity source.** If there is no DB record, the owner ID is accepted if the whole channel `topic` is a number; if `topic` is changed manually, owner resolution changes (`Commands/tickets.py:138`, `Commands/tickets.py:327-328`, `Commands/tickets.py:590`, `Commands/tickets.py:642`).

---

### Forms and Applications — `Commands/forms.py`

> Scope: This section documents only the `Commands/forms.py` file. Line references are in the form `Commands/forms.py:<line>`. The `core.checks.kumiho_check` / `kumiho_app_check` definitions outside the file, the `bot.db` schema and the `fetchone`/`fetchall`/`execute`/`executemany`/`log_db_event` implementations, the prefix, `Commands.administration.setup.FormSetupView` and `Commands.tickets.TicketCloseView` are not defined in this file; no inference is made about those behaviours in this section (`Commands/forms.py:2`, `Commands/forms.py:574`, `Commands/forms.py:206`, `Commands/forms.py:423`).

#### Architectural role

- This module manages the creation of per-guild custom forms, filling them via a trigger message, the auto/manual approval flow, role applications, and scheduled confession publishing (`Commands/forms.py:650-730`, `Commands/forms.py:537-543`, `Commands/forms.py:331-420`).
- There are 10 classes in the file: `ReasonModal`, `FormAdminSettingsView`, `AdminReviewView`, `DynamicFormModal`, `DynamicFormRoleSelect`, `PublishModeView`, `DynamicFormTriggerButton`, `FormTriggerViewSelect`, `FormTriggerViewButton`, and the cog `FormsCog(commands.Cog)` (`Commands/forms.py:17`, `Commands/forms.py:110`, `Commands/forms.py:124`, `Commands/forms.py:257`, `Commands/forms.py:438`, `Commands/forms.py:485`, `Commands/forms.py:511`, `Commands/forms.py:546`, `Commands/forms.py:551`, `Commands/forms.py:560`).
- There are 36 function/method definitions in the file (including 10 `__init__` and the module-level `setup`); all are covered below (`Commands/forms.py:18`, `Commands/forms.py:35`, `Commands/forms.py:111`, `Commands/forms.py:116`, `Commands/forms.py:125`, `Commands/forms.py:129`, `Commands/forms.py:140`, `Commands/forms.py:152`, `Commands/forms.py:164`, `Commands/forms.py:222`, `Commands/forms.py:229`, `Commands/forms.py:258`, `Commands/forms.py:279`, `Commands/forms.py:439`, `Commands/forms.py:457`, `Commands/forms.py:479`, `Commands/forms.py:486`, `Commands/forms.py:493`, `Commands/forms.py:498`, `Commands/forms.py:503`, `Commands/forms.py:507`, `Commands/forms.py:512`, `Commands/forms.py:524`, `Commands/forms.py:537`, `Commands/forms.py:547`, `Commands/forms.py:552`, `Commands/forms.py:563`, `Commands/forms.py:572`, `Commands/forms.py:582`, `Commands/forms.py:586`, `Commands/forms.py:590`, `Commands/forms.py:657`, `Commands/forms.py:732`, `Commands/forms.py:748`, `Commands/forms.py:766`, `Commands/forms.py:814`).
- The module's loading point is the `setup(bot)` function, which adds the `FormsCog(bot)` cog (`Commands/forms.py:814-815`).
- The `FormsCog` category name and emoji are given in the class attributes as `Başvuru ve Formlar` / `📝`, and the same values are reassigned as instance attributes in `__init__` (`Commands/forms.py:561-566`).
- `FormsCog.__init__` only assigns the category/emoji and `self.bot`, and calls `web_actions_loop.start()` (`Commands/forms.py:563-567`).
- Form types are represented in this file with three values: `1` normal/only log, `2` form with role selection, `4` automatic publishing (confession etc.); the value `3` is not defined (`Commands/forms.py:652-656`).
- The only file-level shared state is the in-memory `_form_cooldowns` dictionary holding the last submission time per user (`Commands/forms.py:11`).
- `import re` is redone in the middle of the file, right before the `DynamicFormRoleSelect` class (`Commands/forms.py:436-438`); there are also local `import re` statements inside functions (`Commands/forms.py:230`, `Commands/forms.py:689`).
- There is no listener marked with `@commands.Cog.listener` in this file; event-based entries are `discord.ui` button/select/modal callbacks, prefix and slash commands, `DynamicItem.from_custom_id` reconstructions, and the `tasks.loop` task (`Commands/forms.py:115-116`, `Commands/forms.py:139-140`, `Commands/forms.py:279`, `Commands/forms.py:456-457`, `Commands/forms.py:523-524`, `Commands/forms.py:589-590`).

#### DB tables and referenced columns

The schema is not defined in this file; the columns below are read only from the SQL statements and row accesses in this file:

| Table | Columns (read from the file) | Reference |
|---|---|---|
| `custom_forms` | `form_id`, `guild_id`, `title`, `channel_id`, `form_type`, `action_target`, and the read `auto_approve` | `Commands/forms.py:679`, `Commands/forms.py:707-710`, `Commands/forms.py:239`, `Commands/forms.py:331`, `Commands/forms.py:383` |
| `form_questions` | `form_id`, `guild_id`, `question_text` | `Commands/forms.py:713-714`, `Commands/forms.py:465`, `Commands/forms.py:532`, `Commands/forms.py:614`, `Commands/forms.py:785` |
| `form_roles` | `form_id`, `guild_id`, `role_id` | `Commands/forms.py:717-719`, `Commands/forms.py:468`, `Commands/forms.py:624`, `Commands/forms.py:795` |
| `form_admin_roles` | `guild_id`, `role_id` | `Commands/forms.py:119`, `Commands/forms.py:132` |
| `ticket_settings` | `guild_id`, `ticket_counter` | `Commands/forms.py:192-198` |
| `pending_offline_forms` | `guild_id`, `submitter_id`, `channel_id`, `embed_json`, `publish_mode`, `publish_at` | `Commands/forms.py:376-379` |
| `web_actions` | `action_id`, `guild_id`, `status`, `action_type`, `payload` | `Commands/forms.py:593-600`, `Commands/forms.py:646` |

- `custom_forms.auto_approve` is never written in this file by any `INSERT`/`UPDATE`; it is only read in `DynamicFormModal.on_submit` via the comparison `.get("auto_approve", 1) == 1` (`Commands/forms.py:331`, `Commands/forms.py:383`, `Commands/forms.py:707-710`).
- No `INSERT` is made into a separate answers table in this file for submitted form answers; answers are sent to the log channel as an embed message and recorded as text with `log_db_event(event_type="app_create", ...)` (`Commands/forms.py:418-420`, `Commands/forms.py:422-433`).
- In the `log_db_event` call, the user ID is written instead of the username into the `details.username` field, and the `details.text` field carries the question-answer text (`Commands/forms.py:427-431`).
- `pending_offline_forms` rows are only written in this file; there is no loop in this file that reads and publishes this table (`Commands/forms.py:367-379`, `Commands/forms.py:589-648`).

#### Each class/function: what it does, who calls it, parameters/return

The "Who calls it" column lists only callers visible in this file; callers belonging to the discord.py lifecycle (button click, modal submission, cog loading) are not written explicitly in this file.

| Function | What it does / parameters / return | Who calls it | Ref |
|---|---|---|---|
| `ReasonModal.__init__(action: str, submitter_id: int, original_message: discord.Message, form_data: dict, selected_role_id: str = None, bot=None)` | If `action == 'approve'`, builds a modal titled with the `Onay` prefix, otherwise the `Red` prefix; stores the `action`, `submitter_id`, `original_message`, `form_data`, `selected_role_id`, `bot` attributes; adds an optional, paragraph-style `Sebep (Opsiyonel)` `TextInput`; return: a new modal instance | `AdminReviewView.approve_button`, `AdminReviewView.reject_button` | `Commands/forms.py:18-33`, `Commands/forms.py:148`, `Commands/forms.py:160` |
| `ReasonModal.on_submit(interaction: discord.Interaction)` (async) | Calls `defer()`; reads the reason text (if empty, `Belirtilmedi`); takes the first embed of the original message; if `approve`, attempts a green decision + optional role granting (`form_type == 2`) and optional confession publishing (`form_type == 4`), otherwise builds a red rejection decision; adds `Karar` and `Sebep` fields to the embed and edits the message with `view=None`; attempts to DM the decision and reason to the applicant; return: `None` | Discord modal submission (when the user submits `ReasonModal`) | `Commands/forms.py:35-107` |
| `FormAdminSettingsView.__init__(bot)` | Builds a View with `timeout=300`; only stores `bot` | `AdminReviewView.settings_button` | `Commands/forms.py:110-113`, `Commands/forms.py:226` |
| `FormAdminSettingsView.select_role(interaction, select: discord.ui.RoleSelect)` (async, select callback) | Calls `defer(ephemeral=True)`; writes the first selected role to the `form_admin_roles` table with `INSERT OR REPLACE` keyed by guild; edits the original ephemeral reply with a confirmation text containing the role mention; return: `None` | When a selection is made in the `RoleSelect` menu | `Commands/forms.py:115-120` |
| `AdminReviewView.__init__(bot)` | Builds a persistent View with `timeout=None`; only stores `bot` | `DynamicFormModal.on_submit` (manual approval branch) | `Commands/forms.py:124-127`, `Commands/forms.py:419` |
| `AdminReviewView._check_permissions(interaction) -> bool` (async) | If the user is `administrator`, `True`; otherwise reads the single role in the `form_admin_roles` row and returns `True` if that ID is among the user's roles; otherwise returns `False` | `approve_button`, `reject_button`, `ticket_button` | `Commands/forms.py:129-137`, `Commands/forms.py:141`, `Commands/forms.py:153`, `Commands/forms.py:165` |
| `AdminReviewView.approve_button(interaction, button)` (async, button callback, `form_approve_adv`) | Ephemeral rejection if no permission; resolves state with `_parse_state`, ephemeral error if there is no `form_data`; builds `ReasonModal("approve", ..., publish_mode=publish_mode)` and shows it with `send_modal`; return: `None` | "Onayla" button click | `Commands/forms.py:139-149` |
| `AdminReviewView.reject_button(interaction, button)` (async, button callback, `form_reject_adv`) | Ephemeral rejection if no permission; resolves state with `_parse_state`, ephemeral error if there is no `form_data`; builds `ReasonModal("reject", ...)` and shows it with `send_modal`; return: `None` | "Reddet" button click | `Commands/forms.py:151-161` |
| `AdminReviewView.ticket_button(interaction, button)` (async, button callback, `form_ticket_adv`) | Ephemeral rejection if no permission; resolves state; calls `defer(ephemeral=True)`; followup error if the applicant is not in the guild; finds or creates the `TICKETLAR` category; reads and increments `ticket_settings.ticket_counter`; creates a text channel with permissions set up; if possible adds `TicketCloseView` and sends a message to the channel with the original embed; disables the button; sends an ephemeral confirmation; return: `None` | "🎫 Ticket Aç" button click | `Commands/forms.py:163-219` |
| `AdminReviewView.settings_button(interaction, button)` (async, button callback, `form_settings_adv`) | Only if `administrator`, sends the role selection message ephemerally with `FormAdminSettingsView(bot)`; otherwise an ephemeral rejection; return: `None` | "⚙️ Ayarlar" button click | `Commands/forms.py:221-227` |
| `AdminReviewView._parse_state(interaction) -> tuple` (async) | Resolves, via regex from the message embed, the applicant's ID from the first `(<rakamlar>)` match and the `form_id` from the `Form ID: ...` expression in the footer; fetches the `custom_forms` row; if there is no row, a 3-element `(submitter_id, None, None)`; if `form_type == 2`, resolves the selected role ID from the first `<@&...>` mention in the description; resolves the `Mode: ...` expression in the footer as `publish_mode` (if absent, `"now"`); on success returns a 4-element `(submitter_id, form_data, selected_role_id, publish_mode)` | `approve_button`, `reject_button`, `ticket_button` | `Commands/forms.py:229-254` |
| `DynamicFormModal.__init__(form_data: dict, questions: list, bot_db, bot, selected_role_id: str = None, publish_mode: str = "now")` | Makes the modal title `form_data["title"]`; stores the parameters as attributes; for each question creates and adds a paragraph-style, required, `max_length=1000` `TextInput` whose label is truncated to the first 45 characters; return: a new modal instance | `DynamicFormRoleSelect.callback`, `PublishModeView.btn_now`, `btn_offline`, `btn_random`, `DynamicFormTriggerButton.callback` | `Commands/forms.py:258-277`, `Commands/forms.py:481-482`, `Commands/forms.py:493-505`, `Commands/forms.py:542` |
| `DynamicFormModal.on_submit(interaction: discord.Interaction)` (async) | Checks the 20-second in-memory per-user cooldown; converts answers to embed fields; goes to the auto-approve confession publishing (`4`), auto-approve role granting (`2`), or manual review branch according to the form type; in every case writes `log_db_event("app_create", ...)`; return: `None` | Discord modal submission (when the user submits the form) | `Commands/forms.py:279-433` |
| `DynamicFormRoleSelect.__init__(form_id: str, form_data: dict, questions: list, roles: list[discord.Role], bot)` | Builds a `SelectOption` list from the given roles (label is the role name, value is the role ID); builds `discord.ui.Select` with `custom_id=f"select_form_{form_id}"` and wraps it as `DynamicItem`; return: a new instance | `from_custom_id` (in-class), `FormTriggerViewSelect.__init__` | `Commands/forms.py:439-454`, `Commands/forms.py:477`, `Commands/forms.py:549` |
| `DynamicFormRoleSelect.from_custom_id(interaction, item, match)` (async, classmethod) | Fetches the form and questions from the DB with `match['id']`; resolves `form_roles` rows to guild roles; `None` if there is no form or no valid role remains; otherwise returns a `cls(form_id, form_data, qs, roles, bot)` instance | discord.py (persistent `DynamicItem` reconstruction; `custom_id` template `select_form_...`) | `Commands/forms.py:456-477` |
| `DynamicFormRoleSelect.callback(interaction)` (async) | Makes the first selected value `selected_role_id`, builds `DynamicFormModal(..., selected_role_id=...)`, and shows it with `send_modal`; return: `None` | When a selection is made in the role selection menu | `Commands/forms.py:479-482` |
| `PublishModeView.__init__(form_data: dict, questions: list, bot)` | Builds a View with `timeout=300`; stores `form_data`, `questions`, `bot` | `DynamicFormTriggerButton.callback` (`form_type == 4` branch) | `Commands/forms.py:485-490`, `Commands/forms.py:538-540` |
| `PublishModeView.btn_now(interaction, button)` (async, button callback, `pub_now`) | With `publish_mode="now"`, builds and shows `DynamicFormModal`; return: `None` | "Hemen Paylaş" button click | `Commands/forms.py:492-495` |
| `PublishModeView.btn_offline(interaction, button)` (async, button callback, `pub_offline`) | With `publish_mode="offline"`, builds and shows `DynamicFormModal`; return: `None` | "Çevrimdışı Olunca" button click | `Commands/forms.py:497-500` |
| `PublishModeView.btn_random(interaction, button)` (async, button callback, `pub_random`) | With `publish_mode="random"`, builds and shows `DynamicFormModal`; return: `None` | "1 Saat İçinde Rastgele" button click | `Commands/forms.py:502-505` |
| `PublishModeView.callback(interaction)` (async) | The body is `pass`; it is not used as a callback bound to the View; return: `None` | No caller in this file | `Commands/forms.py:507-508` |
| `DynamicFormTriggerButton.__init__(form_id: str, form_data: dict, questions: list, bot)` | If `form_type == 4`, labelled `İtiraf Et`, otherwise `Formu Doldur`, builds, with `custom_id=f"trigger_btn_{form_id}"`, a primary-style `Button`, and wraps it as `DynamicItem`; return: a new instance | `from_custom_id` (in-class), `FormTriggerViewButton.__init__` | `Commands/forms.py:511-521`, `Commands/forms.py:535`, `Commands/forms.py:554` |
| `DynamicFormTriggerButton.from_custom_id(interaction, item, match)` (async, classmethod) | Fetches the form and questions from the DB with `match['id']`; `None` if there is no form; otherwise returns a `cls(form_id, form_data, qs, bot)` instance | discord.py (persistent `DynamicItem` reconstruction; `custom_id` template `trigger_btn_...`) | `Commands/forms.py:523-535` |
| `DynamicFormTriggerButton.callback(interaction)` (async) | If `form_type == 4`, an ephemeral publish-time selection message with `PublishModeView`; otherwise directly `DynamicFormModal`; return: `None` | "Formu Doldur" / "İtiraf Et" button click | `Commands/forms.py:537-543` |
| `FormTriggerViewSelect.__init__(form_data: dict, questions: list, roles: list[discord.Role], bot)` | Builds a View with `timeout=None` and adds the single `DynamicFormRoleSelect` item | `web_actions_loop`, `form_mesaji_gonder` (both in the `form_type == 2` branch) | `Commands/forms.py:546-549`, `Commands/forms.py:634`, `Commands/forms.py:804` |
| `FormTriggerViewButton.__init__(form_data: dict, questions: list, bot)` | Builds a View with `timeout=None` and adds the single `DynamicFormTriggerButton` item | `web_actions_loop`, `form_mesaji_gonder` (other types), `form_olustur` (`bot.add_view` registration, types 1 and 4) | `Commands/forms.py:551-554`, `Commands/forms.py:636`, `Commands/forms.py:727-728`, `Commands/forms.py:806` |
| `FormsCog.__init__(bot)` | Assigns the category/emoji attributes and `self.bot`; calls `web_actions_loop.start()` | Module `setup(bot)` | `Commands/forms.py:563-567`, `Commands/forms.py:814-815` |
| `FormsCog.form_group(ctx: commands.Context)` (async, prefix command group) | Lazily imports `Commands.administration.setup.FormSetupView`; does `ctx.send` with the setup embed + view; return: `None` | `{prefix}form` (without arguments) | `Commands/forms.py:570-580` |
| `FormsCog.cog_load()` (async) | Starts `web_actions_loop` if it is not running; return: `None` | discord.py cog lifecycle | `Commands/forms.py:582-584` |
| `FormsCog.cog_unload()` | Calls `web_actions_loop.cancel()`; return: `None` | discord.py cog lifecycle | `Commands/forms.py:586-587` |
| `FormsCog.web_actions_loop()` (async, `@tasks.loop(seconds=5, reconnect=True)`) | Fetches actions in the `web_actions` table with `status='pending'` and `action_type='summon_form'`; for each action reads `form_id`/`target_channel_id` from the payload, resolves guild/channel/form, and sends the trigger embed + view; makes every processed action `status='completed'`; return: `None` | The timer loop started by `__init__` and `cog_load` | `Commands/forms.py:589-648` |
| `FormsCog.form_olustur(interaction, form_id, baslik, form_turu, soru_1, hedef_kanal=None, soru_2=None, soru_3=None, soru_4=None, soru_5=None, hedef_roller=None, yayin_kanali=None)` (async, slash command) | Collects the questions; validates the existence of the same `form_id`, the role ID list for type 2 (at most 5), the target channel for types 1/2, and the publishing channel for type 4; writes the `custom_forms`/`form_questions`/`form_roles` rows; registers `bot.add_view(FormTriggerViewButton(...))` for types 1 and 4; sends an ephemeral confirmation; return: `None` | `/form_olustur` slash command | `Commands/forms.py:650-730` |
| `FormsCog.form_id_autocompletion(interaction, current: str) -> list[Choice[str]]` (async) | An empty list in DMs; fetches the guild's forms; converts those whose `"{form_id} - {title}"` text matches `current` (case-insensitive), truncated to 100 characters, into a `Choice` list; returns at most 25 items | The `form_sil` and `form_mesaji_gonder` commands' `@app_commands.autocomplete(form_id=...)` hook | `Commands/forms.py:732-743`, `Commands/forms.py:747`, `Commands/forms.py:765` |
| `FormsCog.form_sil(interaction, form_id: str)` (async, slash command) | Ephemeral error if there is no form; otherwise deletes only the `custom_forms` row and sends an ephemeral confirmation; return: `None` | `/form_sil` slash command | `Commands/forms.py:745-761` |
| `FormsCog.form_mesaji_gonder(interaction, form_id: str)` (async, slash command) | Fetches the form and questions; for type 2 resolves the roles (ephemeral error if no valid role); builds `FormTriggerViewSelect`/`FormTriggerViewButton` according to type; if the interaction's channel is a forum, creates a thread, otherwise sends embed+view to the channel; sends an ephemeral confirmation; return: `None` | `/form_mesaji_gonder` slash command | `Commands/forms.py:763-812` |
| `setup(bot)` (async) | Does `await bot.add_cog(FormsCog(bot))`; return: `None` | discord.py extension loader | `Commands/forms.py:814-815` |

#### Each command: name / usage / flow / parameters / permissions / DB

| Command | Usage | Flow | Parameters | Permissions | DB |
|---|---|---|---|---|---|
| `form` (group, `basvuru`/`app` alias, no subcommand) | `{prefix}form` (`Commands/forms.py:570-573`) | `FormSetupView` is lazily imported; the setup embed + view are sent to the same channel (`Commands/forms.py:574-580`) | Only `ctx` (`Commands/forms.py:572`) | `@kumiho_check(default_access="owner")` (`Commands/forms.py:571`) | No DB read/write (`Commands/forms.py:572-580`) |
| `form_olustur` | `/form_olustur` (`Commands/forms.py:650`) | Questions are collected; an existing `form_id` is rejected; type validations are made; written to three tables; a persistent view is registered for types 1/4; an ephemeral confirmation is sent (`Commands/forms.py:673-730`) | `form_id: str`, `baslik: str`, `form_turu: Choice[int]` only with values 1/2/4, `soru_1: str` required, `hedef_kanal: TextChannel = None`, `soru_2`..`soru_5: str = None`, `hedef_roller: str = None`, `yayin_kanali: TextChannel = None` (`Commands/forms.py:652-671`) | `@kumiho_app_check("owner")` (`Commands/forms.py:651`) | `custom_forms` SELECT+INSERT (`Commands/forms.py:679`, `Commands/forms.py:707-710`); `form_questions` `executemany` INSERT (`Commands/forms.py:713-714`); `form_roles` `executemany` INSERT only for type 2 (`Commands/forms.py:717-719`) |
| `form_sil` | The docstring writes this usage: `/form_sil <form_id>` (`Commands/forms.py:753`) | Existence check; only the `custom_forms` row is deleted; an ephemeral confirmation is sent (`Commands/forms.py:756-761`) | `form_id: str` (with autocomplete) (`Commands/forms.py:747-748`) | `@kumiho_app_check("owner")` (`Commands/forms.py:746`); the docstring also writes "Server Owner or Administrator", but the decorator argument visible in this file is only `"owner"` (`Commands/forms.py:749-755`) | `custom_forms` SELECT + DELETE (`Commands/forms.py:756-760`) |
| `form_mesaji_gonder` | The docstring writes this usage: `/form_mesaji_gonder <form_id>` (`Commands/forms.py:771`) | Form+questions are fetched; if type 2, roles are resolved, ephemeral error without sending if no valid role; a trigger message with the appropriate View is sent to the interaction channel (or to a thread in a forum); ephemeral confirmation (`Commands/forms.py:774-812`) | `form_id: str` (with autocomplete) (`Commands/forms.py:765-766`) | `@kumiho_app_check("owner")` (`Commands/forms.py:764`); the docstring also writes "Server Owner or Administrator", but the decorator argument is only `"owner"` (`Commands/forms.py:767-773`) | `custom_forms` SELECT (`Commands/forms.py:774-777`); `form_questions` SELECT (`Commands/forms.py:785`); `form_roles` SELECT only for type 2 (`Commands/forms.py:795`) |

- `kumiho_check` and `kumiho_app_check` are imported from `core.checks` in this file and their definitions are not in this file; from this file only their application with the `"owner"` argument on every command (as `default_access="owner"` in the form group) is seen (`Commands/forms.py:2`, `Commands/forms.py:571`, `Commands/forms.py:651`, `Commands/forms.py:746`, `Commands/forms.py:764`).
- There is no additional in-function Discord permission check inside `form_olustur`; the check is read only from the decorators above (`Commands/forms.py:650-730`).
- In `form_olustur`, the `baslik` value is truncated to 45 characters and written both to the DB and the local `form_data` dictionary; there is no length validation for question texts (`Commands/forms.py:709`, `Commands/forms.py:713-714`, `Commands/forms.py:723-725`).
- In `form_olustur`, for type 2 all digit sequences are extracted from `hedef_roller` by regex, no existence check or deduplication is done, and it is rejected if there are more than 5 (`Commands/forms.py:686-694`).

#### Form creation flow

1. The user calls the `/form_olustur` command; `form_turu` can only be `1`, `2`, or `4` (`Commands/forms.py:650-671`).
2. The command adds the non-empty `soru_2`..`soru_5` values to the question list (`Commands/forms.py:673-677`).
3. If a record with the same `form_id` and guild exists, it returns with an ephemeral error (`Commands/forms.py:679-681`).
4. If type 2, `hedef_roller` is required, role IDs are extracted from it, and at most 5 IDs are accepted (`Commands/forms.py:686-694`).
5. If type 1 or 2, `hedef_kanal` is required; if type 4, `yayin_kanali` is required and the publishing channel's ID is stored as `action_target` (`Commands/forms.py:696-702`).
6. If there is no `hedef_kanal`, the `channel_id` value is written as `"0"` (meaning there is no log channel in type 4) (`Commands/forms.py:704`).
7. The `custom_forms` row, then the `form_questions` rows, and if type 2 the `form_roles` rows are written (`Commands/forms.py:707-719`).
8. For types 1 and 4, the trigger button is permanently registered with `bot.add_view(FormTriggerViewButton(...))`; for type 2 this call is not made, the selection menu is reconstructed via the `DynamicItem` template (`Commands/forms.py:721-728`, `Commands/forms.py:438`, `Commands/forms.py:456-477`).
9. The user is told to use `/form_mesaji_gonder` to send the form (`Commands/forms.py:730`).

#### Trigger message sending flow (command and web action)

1. `/form_mesaji_gonder <form_id>` fetches the form and questions from the DB; if there is no form, it returns with an ephemeral error (`Commands/forms.py:774-781`).
2. If type 2, `form_roles` rows are resolved to guild roles; if no valid role remains, an ephemeral error without sending a message (`Commands/forms.py:794-803`).
3. `FormTriggerViewSelect` is built for type 2, `FormTriggerViewButton` for other types (`Commands/forms.py:788-806`).
4. If the interaction channel is a `ForumChannel`, a thread is created with the title name, otherwise embed+view is sent to the channel and the command ends with an ephemeral confirmation (`Commands/forms.py:808-812`).
5. Triggering from the web panel is a separate path: `web_actions_loop` fetches actions with `status='pending'` and `action_type='summon_form'` every 5 seconds (`Commands/forms.py:589-593`).
6. `form_id` and `target_channel_id` are read from the action payload, guild and channel are resolved; if there is no guild or channel, the action is skipped (`Commands/forms.py:598-608`).
7. If the form is found, questions are fetched, roles are resolved if type 2 (if there is no role, a warning message goes to the channel), the appropriate View is built, and if the channel is a forum a thread is created, otherwise a message is sent (`Commands/forms.py:610-641`).
8. In the `finally` block, every processed action is made `status='completed'`, whether it succeeded or not (`Commands/forms.py:644-646`).

#### Form filling flow (from trigger to modal)

1. In the normal type (1) and other types without role selection, the user clicks the "Formu Doldur" button; `DynamicFormTriggerButton.callback` directly opens `DynamicFormModal` (`Commands/forms.py:511-521`, `Commands/forms.py:541-543`).
2. In the confession type (4), the button's label is "İtiraf Et" and the click first asks for the publish-time selection with `PublishModeView` ephemerally (`Commands/forms.py:517-521`, `Commands/forms.py:538-540`).
3. The publish-time buttons open `DynamicFormModal` with `publish_mode="now"`, `"offline"`, or `"random"` respectively (`Commands/forms.py:492-505`).
4. In the role-selection type (2), the user first selects a role from the `DynamicFormRoleSelect` menu; `callback` passes the selection as `selected_role_id` to `DynamicFormModal` (`Commands/forms.py:479-482`).
5. `DynamicFormModal.__init__` creates a paragraph-style, required, `max_length=1000` `TextInput` for each question; the question label is truncated to 45 characters (`Commands/forms.py:268-277`).
6. Persistent button/selection items are reconstructed from the DB with `from_custom_id` when the bot restarts; if there is no form or (in type 2) no valid role remains, it returns `None` (`Commands/forms.py:456-477`, `Commands/forms.py:523-535`).

#### Form submission and reading flow (`DynamicFormModal.on_submit`)

1. On submission, the 20-second per-user cooldown is checked; if the time has not elapsed, the remaining seconds are reported with an ephemeral message and `_form_cooldowns[user_id]` is updated only if the cooldown has passed (`Commands/forms.py:279-288`).
2. The log target channel is resolved via `form_data["channel_id"]`; the sender mention+ID and the selected role (if any) are written to the answer embed's description, each question-answer becomes an embed field, and `Form ID: ... • tarih` is written to the footer (`Commands/forms.py:290-310`).
3. The question-answer text is also poured into plain text as `answers_text`, and `log_text` is built according to the type label (`Commands/forms.py:315-329`).
4. If type 4 and `auto_approve == 1`, the user is given an ephemeral reply according to the mode: "çevrimdışı bekliyor", "rastgele zaman bekliyor", or "otomatik onaylandı ve paylaşıldı" (`Commands/forms.py:331-343`).
5. In type 4 auto-approval, if there is a publishing channel: if the mode is `now`, the publishing embed is sent immediately with the "İtiraf Et" button; otherwise the embed is converted to JSON and written to the `pending_offline_forms` table, and in `random` mode `publish_at` is computed 60-3600 seconds later (`Commands/forms.py:345-379`).
6. In type 4 auto-approval, if there is a log channel, only the automation log message is sent, without adding `AdminReviewView` (`Commands/forms.py:381-382`).
7. If type 2 and `auto_approve == 1`, the selected role is attempted to be given to the user; on success, a role confirmation to the user and a log to the log channel, on error a red error embed and an error log are sent (`Commands/forms.py:383-406`).
8. In the type 2 auto-approval flow, if no role was selected or the role cannot be found in the guild, ephemeral info to the user and (if any) an error log to the log channel go out (`Commands/forms.py:407-412`).
9. In other cases (manual approval), the user is given the ephemeral reply "admin onayı bekliyor", and if there is a log channel the answer embed is sent with `AdminReviewView` (`Commands/forms.py:413-420`).
10. Finally, if `hasattr(self.bot, "db")`, `log_db_event(event_type="app_create", details={username: <kullanıcı ID>, text: log_text})` is written for all types (`Commands/forms.py:422-433`).
11. There is no command in this file that lists/queries submitted answers; reading is done via the embed message in the log channel and the `log_db_event` text, and additionally the admin review state is read by parsing that embed's description/footer text back (`Commands/forms.py:229-254`).

#### Admin review flow (View/Modal/callbacks)

1. In the manual approval branch, an embed is sent to the log channel with `AdminReviewView(bot=self.bot)`; since the View has `timeout=None`, it is persistent (`Commands/forms.py:124-127`, `Commands/forms.py:418-420`).
2. The "Onayla"/"Reddet" buttons check permission with `_check_permissions`: the guild `administrator` permission or the single role in the `form_admin_roles` table suffices (`Commands/forms.py:129-137`, `Commands/forms.py:141-149`, `Commands/forms.py:153-161`).
3. The buttons resolve back from the embed, with `_parse_state`, the applicant ID, form ID, selected role, and publish mode; these values are read by regex from the format in which the answer embed was written (`Commands/forms.py:229-254`, `Commands/forms.py:297-310`).
4. Approval/rejection opens `ReasonModal`; the modal has an optional reason field (`Commands/forms.py:27-33`, `Commands/forms.py:148-149`, `Commands/forms.py:160-161`).
5. `ReasonModal.on_submit` marks approval green and rejection red; on approval it attempts role granting if type 2, confession publishing to the `action_target` channel if type 4; in any case it adds `Karar` and `Sebep` fields to the embed and edits the message without buttons (`Commands/forms.py:35-98`).
6. After the decision, sending a DM containing the reason to the applicant is attempted; `Forbidden` is swallowed (`Commands/forms.py:100-107`).
7. After the same permission check, the "🎫 Ticket Aç" button opens a channel permitted for the applicant and the clicker under the `TICKETLAR` category, the counter value is read from `ticket_settings` and incremented, the original embed is reused in the channel message, and the button is disabled (`Commands/forms.py:163-219`).
8. If possible, `Commands.tickets.TicketCloseView` is added to the ticket channel message; if the cog cannot be found or the import raises `ImportError`, the view stays `None` (`Commands/forms.py:205-212`).
9. The "⚙️ Ayarlar" button only to a guild `administrator` user sends an ephemeral `FormAdminSettingsView` message; the role selection callback writes the `form_admin_roles` row (`Commands/forms.py:221-227`, `Commands/forms.py:115-120`).

#### Error paths

| Case | Behaviour | Ref |
|---|---|---|
| In `form_olustur`, the same `form_id` already exists | Ephemeral error, no writing | `Commands/forms.py:679-681` |
| In type 2, `hedef_roller` is empty/digitless/more than 5 | Rejected with an ephemeral error | `Commands/forms.py:686-694` |
| In types 1/2 there is no `hedef_kanal`; in type 4 there is no `yayin_kanali` | Rejected with an ephemeral error | `Commands/forms.py:696-702` |
| In `form_sil` / `form_mesaji_gonder`, if there is no form | Ephemeral "bulunamadı" error | `Commands/forms.py:756-758`, `Commands/forms.py:779-780` |
| In a type 2 trigger message, if the roles in the DB are not in the guild | Ephemeral error on the command path; warning message to the channel on the web path | `Commands/forms.py:794-803`, `Commands/forms.py:624-632` |
| If the user submits a form again within 20 seconds | Ephemeral cooldown message, the submission is not processed | `Commands/forms.py:284-286` |
| If the role cannot be given in type 2 auto-approval | Error field on the embed, red error embed to the user, error log to the log channel | `Commands/forms.py:400-406` |
| In type 2 auto-approval, no role selected / role not in the guild | Ephemeral info and (if any) error log; no role is given | `Commands/forms.py:407-412` |
| In manual approval, if the log channel cannot be resolved | The user is told "onay bekliyor" but the `AdminReviewView` message is sent to no channel; only `log_db_event` is written | `Commands/forms.py:413-433` |
| If there is no permission on the admin buttons | Ephemeral rejection message | `Commands/forms.py:141-142`, `Commands/forms.py:153-154`, `Commands/forms.py:165-166` |
| If `form_data` cannot be found on the admin buttons | Ephemeral "veritabanında bulunamadı" (see also risks: the 3-tuple return conflicts with the 4-element unpack) | `Commands/forms.py:144-146`, `Commands/forms.py:239-241` |
| On ticket opening, if the applicant has left the guild | Ephemeral followup error | `Commands/forms.py:172-175` |
| On ticket opening, if the category/channel cannot be created | Ephemeral followup error; the counter may already have been incremented | `Commands/forms.py:177-182`, `Commands/forms.py:190-198`, `Commands/forms.py:218-219` |
| If role granting / confession publishing fails on approval | A `Sistem` error field is written to the embed but the decision DM still goes out under the "onaylandı" heading | `Commands/forms.py:54-58`, `Commands/forms.py:83-87`, `Commands/forms.py:100-107` |
| If a DM cannot be sent to the applicant (`Forbidden`) | Swallowed silently | `Commands/forms.py:104-107` |
| In a web action, if there is no guild/channel or the form cannot be found | The action is skipped or passed over silently; it is marked `completed` at the end | `Commands/forms.py:602-611`, `Commands/forms.py:644-646` |
| Unexpected error while processing a web action | The error is written with `print` and the action is still marked `completed` | `Commands/forms.py:642-646` |
| Error in the whole web loop | The outer `except` swallows the error (`pass`); the loop retries after 5 seconds | `Commands/forms.py:647-648` |
| If `DynamicItem.from_custom_id` cannot find the form/role | Returns `None`; there is no feedback path to the user in this file | `Commands/forms.py:461-462`, `Commands/forms.py:474-475`, `Commands/forms.py:528-529` |

#### Risks

- **Approval modal signature mismatch:** `AdminReviewView.approve_button` attempts to build `ReasonModal` with the `publish_mode=publish_mode` argument; however, `ReasonModal.__init__` does not define this parameter, so the approval button is expected to produce a `TypeError` when opening the modal (`Commands/forms.py:18`, `Commands/forms.py:148`).
- **`_parse_state` return length mismatch:** While `_parse_state` returns a 3-element tuple when the form row cannot be found, all three button callbacks unpack 4 elements; the "form bulunamadı" path produces a `ValueError` before reaching the ephemeral message (`Commands/forms.py:144`, `Commands/forms.py:156`, `Commands/forms.py:168`, `Commands/forms.py:241`, `Commands/forms.py:254`).
- **State transfer dependent on embed text:** The applicant, form ID, role, and publish mode are read back by regex from the message embed's description/footer text, not from a DB answer record; if the embed is edited or the text format changes, the state is resolved incorrectly (`Commands/forms.py:229-254`).
- **`form_sil` leaves orphan records:** Deletion only affects the `custom_forms` row; `form_questions`, `form_roles`, and `pending_offline_forms` records and old trigger messages in channels are not cleaned up, and the items of these messages return `None` on reconstruction (`Commands/forms.py:760-761`, `Commands/forms.py:461-475`, `Commands/forms.py:528-529`).
- **The `form_id` format is not validated:** On creation only uniqueness is checked; however, the persistent item templates after `trigger_btn_` and `select_form_` accept only `[a-zA-Z0-9_-]`, so the buttons of forms with IDs outside these characters cannot be reconstructed (`Commands/forms.py:438`, `Commands/forms.py:511`, `Commands/forms.py:679-681`).
- **Web action loss:** `web_actions_loop` marks the action `completed` even in error and skip cases; a failed triggering is not retried (`Commands/forms.py:642-646`).
- **Web action loop breakage:** The `action_id` assignment is made outside the inner `try`; if an error occurs in this field, the outer `except` swallows the whole batch and subsequent pending actions are not processed in that round (`Commands/forms.py:593-597`, `Commands/forms.py:647-648`).
- **Counter race and gap:** The ticket number relies on a read-increment-write form and an incremented counter is not rolled back even if channel creation fails; number skips occur (`Commands/forms.py:190-201`, `Commands/forms.py:218-219`).
- **Cooldown is in-memory and cross-guild:** `_form_cooldowns` is kept in-process, resets when the bot restarts, and makes no guild distinction; moreover it is only checked on submission, modal opening is not checked (`Commands/forms.py:11`, `Commands/forms.py:279-288`).
- **Type 4 auto-approval reply order:** The publishing confirmation is sent to the user before the existence of the publishing channel is checked; if there is no publishing channel, the user thinks it was published (`Commands/forms.py:332-366`).
- **Unguarded sending in type 4 `now` publishing:** The `publish_channel.send` call in the auto-approval branch is not inside a `try`; if an error occurs, the target log and `log_db_event` writing can be skipped (`Commands/forms.py:359-366`, `Commands/forms.py:381-382`, `Commands/forms.py:422-433`).
- **Absence of question count/length validation:** While `form_olustur` has at most 5 question parameters, the modal attempts to turn all questions coming from the DB (including 0) into items, and question texts are made into embed field names without truncation (`Commands/forms.py:657-677`, `Commands/forms.py:268-277`, `Commands/forms.py:304-307`).
- **No permission re-check on settings selection:** `FormAdminSettingsView.select_role` does not re-check that the clicker is still an `administrator`; the check was made only on the settings button, and the View has a 300-second timeout (`Commands/forms.py:111-120`, `Commands/forms.py:221-227`).
- **Scheduled publishing is not completed in this file:** The `offline` and `random` modes only write to the `pending_offline_forms` table; there is no scheduler/subscription publisher in this file, publishing responsibility is outside the file (`Commands/forms.py:332-379`).
- **`auto_approve` cannot be controlled from this file:** The read `auto_approve` value is never written by any command; the value depends on the schema default (and DB type), and the comparison is made exactly with `== 1` (`Commands/forms.py:331`, `Commands/forms.py:383`, `Commands/forms.py:707-710`).
- **The startup loop does not wait for readiness:** `FormsCog.__init__` and `cog_load` start the loop but there is no `wait_until_ready`-waiting `before_loop` in this file; first-round actions whose guild/channel cannot be resolved can be lost by being marked `completed` (`Commands/forms.py:563-567`, `Commands/forms.py:582-587`, `Commands/forms.py:589-608`, `Commands/forms.py:644-646`).

---

### Private Voice Rooms — `Commands/private_voice.py`

> Scope: This section documents only the `Commands/private_voice.py` file. Line references are in the form `Commands/private_voice.py:<line>`. The `bot.db` schema/`fetchone`/`fetchall`/`execute`/`log_db_event` implementation outside the file, the `core.checks.kumiho_check` definition, the bot prefix, and `Commands.administration.setup.VoiceSetupView` are not defined in this file; no inference is made about those behaviours in this section (`Commands/private_voice.py:6`, `Commands/private_voice.py:452`, `Commands/private_voice.py:484`, `Commands/private_voice.py:529`).

#### Architectural role

- This module, a `commands.Cog` named `PrivateVoice`, takes on opening a private room for a member entering the Discord voice channel hub, managing it from the room panel, writing a "master embed" timeline to the log channel, and cleaning up empty rooms (`Commands/private_voice.py:334`, `Commands/private_voice.py:598-667`, `Commands/private_voice.py:709-734`).
- There are 10 classes in the file: `AdminActionView`, `AdminVoicePanelView`, `RenameModal`, `LimitModal`, `MemberKickSelect`, `MemberTransferSelect`, `WhitelistSelect`, `BanlistSelect`, `PrivateVoiceView`, and `PrivateVoice(commands.Cog)` (`Commands/private_voice.py:15`, `Commands/private_voice.py:30`, `Commands/private_voice.py:66`, `Commands/private_voice.py:104`, `Commands/private_voice.py:135`, `Commands/private_voice.py:150`, `Commands/private_voice.py:171`, `Commands/private_voice.py:186`, `Commands/private_voice.py:211`, `Commands/private_voice.py:334`).
- There are 36 function/method definitions in the file (including 10 `__init__`); all are covered below (`Commands/private_voice.py:16`, `Commands/private_voice.py:21`, `Commands/private_voice.py:31`, `Commands/private_voice.py:35`, `Commands/private_voice.py:75`, `Commands/private_voice.py:113`, `Commands/private_voice.py:136`, `Commands/private_voice.py:141`, `Commands/private_voice.py:151`, `Commands/private_voice.py:155`, `Commands/private_voice.py:172`, `Commands/private_voice.py:175`, `Commands/private_voice.py:187`, `Commands/private_voice.py:190`, `Commands/private_voice.py:212`, `Commands/private_voice.py:217`, `Commands/private_voice.py:225`, `Commands/private_voice.py:257`, `Commands/private_voice.py:289`, `Commands/private_voice.py:293`, `Commands/private_voice.py:297`, `Commands/private_voice.py:314`, `Commands/private_voice.py:324`, `Commands/private_voice.py:338`, `Commands/private_voice.py:346`, `Commands/private_voice.py:349`, `Commands/private_voice.py:352`, `Commands/private_voice.py:361`, `Commands/private_voice.py:397`, `Commands/private_voice.py:445`, `Commands/private_voice.py:450`, `Commands/private_voice.py:460`, `Commands/private_voice.py:486`, `Commands/private_voice.py:522`, `Commands/private_voice.py:532`, `Commands/private_voice.py:771`).
- The module's loading point is the `setup(bot)` function, which adds the `PrivateVoice(bot)` cog (`Commands/private_voice.py:771-772`).
- The `PrivateVoice` cog's category name and emoji are given in the class attributes as `Özel Ses Odaları` / `🎙️`, and reassigned with the same values in `__init__` (`Commands/private_voice.py:334-340`).
- `PrivateVoice.__init__` starts the cleanup loop immediately and sets up the per-member room creation lock set; `cog_load` is empty, `cog_unload` cancels the loop (`Commands/private_voice.py:338-350`).
- All DB access in this file is via `bot.db` / `self.bot.db` / `interaction.client.db`; `fetchone`, `fetchall`, `execute`, and `log_db_event` calls are seen via these paths (`Commands/private_voice.py:39`, `Commands/private_voice.py:94`, `Commands/private_voice.py:353`, `Commands/private_voice.py:368`, `Commands/private_voice.py:401`, `Commands/private_voice.py:422`).
- Module-level state: `_rename_history`, the rename cooldown dictionary holding `time.monotonic()` timestamps by channel ID (`Commands/private_voice.py:12-13`); the file logger is set up under the name `Commands.private_voice` (`Commands/private_voice.py:8`).
- There is no call in this file re-registering persistent Views with `bot.add_view(...)`; the only registration is the `bot.add_cog(PrivateVoice(bot))` line (`Commands/private_voice.py:771-772`). Even though the Views are built with `timeout=None` (`Commands/private_voice.py:17`, `Commands/private_voice.py:32`, `Commands/private_voice.py:213`), re-registration is not visible from this file.

#### DB tables and referenced columns

The schema is not defined in this file; the columns below are read only from the SQL statements and row accesses in this file:

| Table | Columns (read from the file) | Reference |
|---|---|---|
| `private_voice_rooms` | `channel_id`, `owner_id`, `log_message_id`, `live_data` | `Commands/private_voice.py:39`, `Commands/private_voice.py:160`, `Commands/private_voice.py:218`, `Commands/private_voice.py:371`, `Commands/private_voice.py:401`, `Commands/private_voice.py:484`, `Commands/private_voice.py:535`, `Commands/private_voice.py:549`, `Commands/private_voice.py:586`, `Commands/private_voice.py:607`, `Commands/private_voice.py:669`, `Commands/private_voice.py:689`, `Commands/private_voice.py:706` |
| `private_voice_settings` | `user_id`, `room_name`, `user_limit`, `bitrate`, `is_locked`, `is_hidden` | `Commands/private_voice.py:94`, `Commands/private_voice.py:124`, `Commands/private_voice.py:244`, `Commands/private_voice.py:276`, `Commands/private_voice.py:309`, `Commands/private_voice.py:622`, `Commands/private_voice.py:631-635` |
| `private_voice_hubs` | `guild_id`, `category_id`, `hub_id` | `Commands/private_voice.py:422`, `Commands/private_voice.py:592-597` |
| `log_settings` | `guild_id`, `oda_channel`, `oda_create_on`, `oda_delete_on`, `oda_update_on` | `Commands/private_voice.py:353`, `Commands/private_voice.py:368`, `Commands/private_voice.py:529`, `Commands/private_voice.py:576` |

- `private_voice_settings` rows are per-user: rename `room_name`, limit `user_limit`, lock `is_locked`, privacy `is_hidden`, and bitrate `bitrate` columns are upserted separately with `ON CONFLICT(user_id) DO UPDATE` (`Commands/private_voice.py:94`, `Commands/private_voice.py:124`, `Commands/private_voice.py:244`, `Commands/private_voice.py:276`, `Commands/private_voice.py:309`).
- When a room is created, this settings row is read with `SELECT *`; if it is not a dict, columns are resolved by position: `room_name` index 1, `user_limit` index 2, `bitrate` index 3, `is_locked` index 4, `is_hidden` index 5 (`Commands/private_voice.py:622`, `Commands/private_voice.py:631-635`).
- The `log_settings` read is made from inside `get_log_settings`; `oda_delete_on` is seen in this file only in the SELECT list, the room deletion branch passes the `log_db_event(..., "oda_delete", "oda_delete_on", ...)` key (`Commands/private_voice.py:353`, `Commands/private_voice.py:576`).
- `private_voice_rooms.live_data` is written only as JSON from inside `update_live_data`; there is no caller of this function in this file (`Commands/private_voice.py:460-484`).

#### Each class/function: what it does, who calls it, parameters/return

The "Who calls it" column lists only callers visible in this file; callers belonging to the discord.py lifecycle are not explicitly visible in this file.

| Function | What it does / parameters / return | Who calls it | Ref |
|---|---|---|---|
| `AdminActionView.__init__(channel_id: int)` | Builds a View with `timeout=None`; stores `self.channel_id` | `AdminVoicePanelView.open_panel` (`AdminActionView(channel.id)`) | `Commands/private_voice.py:15-18`, `Commands/private_voice.py:63-64` |
| `AdminActionView.force_delete(interaction, button)` (async, button callback) | Does an `ephemeral=True` defer; if it finds the channel with `guild.get_channel(self.channel_id)`, deletes the channel with a reason and sends a followup confirmation, otherwise sends "zaten silinmiş"; there is also no user permission check inside the function | "Odayı Zorla Sil" button (no `custom_id` is given in this file) | `Commands/private_voice.py:20-28` |
| `AdminVoicePanelView.__init__()` | Builds a View with `timeout=None` | Master embed on room creation (`AdminVoicePanelView()`) and `append_master_embed_timeline` | `Commands/private_voice.py:30-32`, `Commands/private_voice.py:513`, `Commands/private_voice.py:688` |
| `AdminVoicePanelView.open_panel(interaction, button)` (async, button callback) | Ephemerally rejects if there is no `manage_channels`; fetches the room row with `log_message_id = interaction.message.id`, otherwise sends a DB error; if there is no channel, sends a no-longer-exists message; writes the members' video/stream/mute/deaf states and the channel member limit/bitrate values to the embed; adds `AdminActionView(channel.id)` to the ephemeral analysis message | "📊 Oda Durumunu Çek" button (`custom_id="admin_voice_panel_btn"`) | `Commands/private_voice.py:34-64` |
| `RenameModal.on_submit(interaction)` (async) | Checks at most 2 rename records in a channel-based 600-second window; if the limit is full, sends the remaining time ephemerally; otherwise adds the record, does `interaction.channel.edit(name=...)`, upserts `private_voice_settings.room_name`, sends an ephemeral confirmation, and if a cog exists calls `log_oda_update`; on `discord.HTTPException`, rolls back the record and sends an error | Discord modal submission; the modal is opened from inside `PrivateVoiceView.rename_room` | `Commands/private_voice.py:75-102`, `Commands/private_voice.py:288-290` |
| `LimitModal.on_submit(interaction)` (async) | Converts the value to `int` and checks the 0-99 range, sends an ephemeral error if invalid; after `defer(ephemeral=True)` does `channel.edit(user_limit=limit)`, upserts `private_voice_settings.user_limit`, sends a followup, and if a cog exists calls `log_oda_update`; on a general error, if 429 an API limit message, otherwise a warning log + general error | Discord modal submission; the modal is opened from inside `PrivateVoiceView.limit_room` | `Commands/private_voice.py:113-133`, `Commands/private_voice.py:292-294` |
| `MemberKickSelect.__init__(members)` | Produces `SelectOption(label=display_name, value=str(id))` for the first 25 members; gives a placeholder and `custom_id="pv_kick_select"` | `PrivateVoiceView.kick_member` | `Commands/private_voice.py:135-138`, `Commands/private_voice.py:313-321` |
| `MemberKickSelect.callback(interaction)` (async) | Gets the member ID with `self.values[0]`; if the member is in the guild and the interaction channel, does `member.move_to(None)` and sends an ephemeral confirmation, otherwise sends "odada bulunamadı" | Selection menu submission | `Commands/private_voice.py:141-148` |
| `MemberTransferSelect.__init__(members)` | Produces options for the first 25 members; gives a placeholder and `custom_id="pv_transfer_select"` | `PrivateVoiceView.transfer_room` | `Commands/private_voice.py:150-153`, `Commands/private_voice.py:323-331` |
| `MemberTransferSelect.callback(interaction)` (async) | Resolves the new owner with `self.values[0]`; first updates `owner_id` in the DB; sets `connect` and `view_channel` to `None` in the old owner's channel overwrite and applies the permissions; if there is a new owner, gives them `connect=True, view_channel=True`; sends an ephemeral transfer message | Selection menu submission | `Commands/private_voice.py:155-169` |
| `WhitelistSelect.__init__()` | Builds `UserSelect`: placeholder, `min_values=1`, `max_values=10`, `row=3`, `custom_id="pv_whitelist"` | `PrivateVoiceView.__init__` | `Commands/private_voice.py:171-173`, `Commands/private_voice.py:212-215` |
| `WhitelistSelect.callback(interaction)` (async) | Takes a copy of the channel overwrites; writes `connect=True, view_channel=True` for each selected user; applies in bulk with a single `channel.edit(overwrites=...)`; sends an ephemeral confirmation | User selection menu submission | `Commands/private_voice.py:175-184` |
| `BanlistSelect.__init__()` | Builds `UserSelect`: placeholder, `min_values=1`, `max_values=10`, `row=4`, `custom_id="pv_banlist"` | `PrivateVoiceView.__init__` | `Commands/private_voice.py:186-188`, `Commands/private_voice.py:212-215` |
| `BanlistSelect.callback(interaction)` (async) | Writes `connect=False, view_channel=False` for each selected user into a copy of the channel overwrites; does a single `channel.edit(overwrites=...)`; attempts to remove users who are `discord.Member` and in the channel one by one with `move_to(None)` and swallows errors; sends an ephemeral confirmation | User selection menu submission | `Commands/private_voice.py:190-208` |
| `PrivateVoiceView.__init__()` | Builds a View with `timeout=None`; adds `WhitelistSelect` and `BanlistSelect`; buttons are defined with decorators | Control panel sending after room creation | `Commands/private_voice.py:211-215`, `Commands/private_voice.py:710-732` |
| `PrivateVoiceView.interaction_check(interaction) -> bool` (async) | Fetches the `private_voice_rooms.owner_id` row with the interaction channel; if the clicker is the owner in the row, returns `True`; otherwise sends ephemeral "yönetme yetkiniz yok" and returns `False` | The panel View's interaction check (defined as a View method in the file) | `Commands/private_voice.py:217-222` |
| `PrivateVoiceView.lock_room(interaction, button)` (async, button callback) | Calls `defer()`; if, in the `@everyone` overwrite, `connect == False`, unlocks (`connect=None`, button danger/"Odayı Kilitle"), otherwise locks (`connect=False`, button success/"Kilidi Aç"); applies to the channel, updates the original reply, sends an ephemeral followup; upserts `is_locked` to the DB and calls `log_oda_update`; on error, a 429-specific message or a general error | "Odayı Kilitle" button (`custom_id="pv_lock"`, row 0) | `Commands/private_voice.py:224-254` |
| `PrivateVoiceView.hide_room(interaction, button)` (async, button callback) | In the same pattern as `lock_room`, toggles, in the `@everyone` overwrite, the `view_channel` field; if hidden, shows (`None`, secondary/"Odayı Gizle"), otherwise hides (`False`, success/"Odayı Göster"); upserts `is_hidden` to the DB and calls `log_oda_update`; on error, a 429-specific or general error | "Odayı Gizle" button (`custom_id="pv_hide"`, row 0) | `Commands/private_voice.py:256-286` |
| `PrivateVoiceView.rename_room(interaction, button)` (async, button callback) | Does directly `send_modal(RenameModal())` | "İsim Değiştir" button (`custom_id="pv_rename"`, row 1) | `Commands/private_voice.py:288-290` |
| `PrivateVoiceView.limit_room(interaction, button)` (async, button callback) | Does directly `send_modal(LimitModal())` | "Kişi Limiti" button (`custom_id="pv_limit"`, row 1) | `Commands/private_voice.py:292-294` |
| `PrivateVoiceView.bitrate_room(interaction, button)` (async, button callback) | Calls `defer()`; adds 32000 to the current bitrate, wraps to 64000 if `guild.bitrate_limit` is exceeded; does `channel.edit(bitrate=...)`, updates the button label and the original reply, sends an ephemeral followup; upserts `bitrate` to the DB and calls `log_oda_update` | "Ses Kalitesi (64kbps)" button (`custom_id="pv_bitrate"`, row 1) | `Commands/private_voice.py:296-311` |
| `PrivateVoiceView.kick_member(interaction, button)` (async, button callback) | Collects channel members other than itself; if none, sends ephemeral "çıkarılacak üye yok"; if any, inside a temporary `discord.ui.View`, adds `MemberKickSelect` and sends an ephemeral question | "Üye Çıkar" button (`custom_id="pv_kick"`, row 2) | `Commands/private_voice.py:313-321` |
| `PrivateVoiceView.transfer_room(interaction, button)` (async, button callback) | Collects channel members other than itself; if none, sends ephemeral "devredecek üye yok"; if any, adds `MemberTransferSelect` inside a temporary View and sends an ephemeral question | "Odayı Devret" button (`custom_id="pv_transfer"`, row 2) | `Commands/private_voice.py:323-331` |
| `PrivateVoice.__init__(bot)` | Assigns the `category`/`category_emoji` attributes and `self.bot`; calls `cleanup_empty_rooms.start()`; sets up `self.creation_locks = set()` | Module `setup(bot)` | `Commands/private_voice.py:338-343`, `Commands/private_voice.py:771-772` |
| `PrivateVoice.cog_load()` (async) | Empty body (`pass`) | discord.py cog lifecycle | `Commands/private_voice.py:346-347` |
| `PrivateVoice.cog_unload()` | Calls `cleanup_empty_rooms.cancel()` | discord.py cog lifecycle | `Commands/private_voice.py:349-350` |
| `PrivateVoice.get_log_settings(guild) -> tuple[TextChannel \| None, dict \| None]` (async) | Fetches the `log_settings` row with `guild_id`; if there is no row or `oda_channel` is empty, returns `(None, None)`; resolves the channel with `guild.get_channel` or `guild.fetch_channel`; on `NotFound`/`Forbidden`/`HTTPException` returns `(None, None)` | `log_oda_update`, `cleanup_empty_rooms`, `append_master_embed_timeline`, `on_voice_state_update` | `Commands/private_voice.py:352-359`, `Commands/private_voice.py:362`, `Commands/private_voice.py:411`, `Commands/private_voice.py:434`, `Commands/private_voice.py:493`, `Commands/private_voice.py:672`, `Commands/private_voice.py:757` |
| `PrivateVoice.log_oda_update(interaction, action: str)` (async) | First fetches the log settings; writes `bot.db.log_db_event(..., "oda_update", "oda_update_on", ...)`; if there is a log channel and `oda_update_on`, adds a timestamped `action` line to field 0 of the master embed, keeps the last 10 lines, and edits the message; `NotFound` is swallowed, other errors are written with `log.error` | `RenameModal.on_submit`, `LimitModal.on_submit`, `lock_room`, `hide_room`, `bitrate_room` | `Commands/private_voice.py:361-394`, `Commands/private_voice.py:97`, `Commands/private_voice.py:127`, `Commands/private_voice.py:245-246`, `Commands/private_voice.py:277-278`, `Commands/private_voice.py:310-311` |
| `PrivateVoice.cleanup_empty_rooms()` (async, `@tasks.loop(minutes=5)`) | Returns if there is no `bot.db`; audits the rooms in the DB: if the channel exists and is empty, deletes it + deletes the row, if there is no channel, deletes the row; then deletes empty orphan channels in hub categories not recorded in the DB; on `Forbidden`, sends a critical warning to the log channel; swallows the outer error with `log.error` | The timer started in `__init__` with `start()` | `Commands/private_voice.py:342`, `Commands/private_voice.py:396-442` |
| `PrivateVoice.before_cleanup()` (async) | Awaits `await self.bot.wait_until_ready()` | `cleanup_empty_rooms.before_loop` hook | `Commands/private_voice.py:444-446` |
| `PrivateVoice.oda_kurulum(ctx)` (async, command) | Lazily imports `Commands.administration.setup.VoiceSetupView`; with the setup description embed + `VoiceSetupView(self.bot)` does `ctx.send`; there is no DB read/write | `{prefix}oda-kurulum` or `{prefix}oda` | `Commands/private_voice.py:448-458` |
| `PrivateVoice.update_live_data(channel_id: int)` (async) | Returns if there is no channel; collects the ID/name/avatar/video/stream/mute/deaf data of members with `m.voice` state; writes the JSON containing `user_limit`, `bitrate`, `members` to the `private_voice_rooms.live_data` field | No caller in this file | `Commands/private_voice.py:460-484` |
| `PrivateVoice.append_master_embed_timeline(channel_id: int, action_type: str, text: str)` (async) | Resolves the room's `log_message_id` row, the channel, and the log channel; selects field 0 if `action_type == "settings"`, otherwise field 1; adds the timestamped `text` line and keeps the last 10 lines; if `delete`, makes the embed red and removes the View, otherwise adds `AdminVoicePanelView`; edits the message; `NotFound`/`Forbidden`/`HTTPException`/`IndexError` are swallowed | The exit, entry, camera/stream, and deletion branches inside `on_voice_state_update` | `Commands/private_voice.py:486-520`, `Commands/private_voice.py:539-544`, `Commands/private_voice.py:556-565`, `Commands/private_voice.py:589` |
| `PrivateVoice.log_participant_event(guild_id: int, user, channel_id: int, action_text: str)` (async) | Builds the `username`, `avatar_url`, `text`-containing `db_details`; writes `bot.db.log_db_event(guild_id, "oda_participant", "oda_update_on", str(user.id), ...)` | The participant movement branches inside `on_voice_state_update` | `Commands/private_voice.py:522-529`, `Commands/private_voice.py:540`, `Commands/private_voice.py:544`, `Commands/private_voice.py:557`, `Commands/private_voice.py:590` |
| `PrivateVoice.on_voice_state_update(member, before, after)` (async, listener) | Logs and returns on a camera/stream change within the same channel; on exit, if the last person left, deletes the room; logs entry/joining; on hub entry, runs the move-to-existing-room or new-room creation flow; removes the membership lock with `finally` | discord.py `on_voice_state_update` event (`@commands.Cog.listener()`) | `Commands/private_voice.py:531-769` |
| `setup(bot)` (async) | Does `await bot.add_cog(PrivateVoice(bot))` | discord.py extension loader | `Commands/private_voice.py:771-772` |

##### Modal and selection components

- The `RenameModal` title is given in the class decoration as `Oda İsmini Değiştir`; the `name_input` label is `Yeni Oda İsmi`, its style is short text, its placeholder is `Örn: Sohbet Odası`, and it is a required, `max_length=100` `TextInput` (`Commands/private_voice.py:66-73`).
- `RenameModal.on_submit` calculates the remaining time in minutes/seconds after 2 renames in a 10-minute window in the same channel and ephemerally rejects; records outside the window are filtered on every submission (`Commands/private_voice.py:77-91`).
- The `LimitModal` title is given as `Oda Kişi Limiti`; the `limit_input` label is `Kişi Limiti (0-99)`, its placeholder is `Sınırsız için 0 yazın`, and it is a required, `max_length=2` `TextInput` (`Commands/private_voice.py:104-111`).
- `MemberKickSelect` and `MemberTransferSelect` limit members to the first 25; this limit is applied on the same line as the `discord.ui.Select` option upper limit (`Commands/private_voice.py:137`, `Commands/private_voice.py:152`).
- `WhitelistSelect` and `BanlistSelect` make the bulk overwrite update with a single `channel.edit(overwrites=...)` call; the comment line explains this as rate limit protection (`Commands/private_voice.py:175-184`, `Commands/private_voice.py:190-202`).

#### Each command: name / usage / flow / parameters / permissions / DB

| Command | Usage | Flow | Parameters | Permissions | DB |
|---|---|---|---|---|---|
| `oda-kurulum` (alias `oda`) | `{prefix}oda-kurulum` or `{prefix}oda`; the usage in the docstring body is written as `{prefix}oda` (`Commands/private_voice.py:448-451`) | `VoiceSetupView` is lazily imported; `ctx.send` is made with the setup embed + view (`Commands/private_voice.py:452-458`) | Only `ctx` (`Commands/private_voice.py:450`) | `@kumiho_check(default_access="owner")` (`Commands/private_voice.py:449`); `kumiho_check` is imported from `core.checks` in this file (`Commands/private_voice.py:6`) | No DB read/write (`Commands/private_voice.py:450-458`) |

- The only prefix command defined in this file is the `oda-kurulum` command; room management is done not by command but by the `PrivateVoiceView` button/selection/modal interactions sent to the voice channel (`Commands/private_voice.py:448-458`, `Commands/private_voice.py:211-331`).
- `oda_kurulum` does not itself perform the setup in this file; it is limited to sending the message with `Commands.administration.setup.VoiceSetupView(self.bot)` (`Commands/private_voice.py:452-458`).

#### Voice room create / move / lock flow

##### 1. Staying in the same channel branch

1. If `before.channel` and `after.channel` point to the same channel, the listener only checks the camera (`self_video`) and screen share (`self_stream`) differences (`Commands/private_voice.py:534-544`).
2. If the camera changed, a `📹/📵` line is added to the master embed participant field and `log_participant_event` is called (`Commands/private_voice.py:537-540`).
3. If streaming changed, a `📺/🚫` line is added to the master embed participant field and `log_participant_event` is called (`Commands/private_voice.py:541-544`).
4. This branch always ends with `return`; mute/deaf changes within the same channel are not logged in this branch and `update_live_data` is not called (`Commands/private_voice.py:534-545`, `Commands/private_voice.py:460-484`).

##### 2. Leaving the room and deleting the empty room

1. If `before.channel` exists, the room row is fetched with `owner_id`; if there is no row, the exit block is skipped (`Commands/private_voice.py:548-550`).
2. The members in the channel excluding the departing member are computed (`Commands/private_voice.py:551`).
3. If the member really left (the next channel is absent or different), a `🚪 ... odadan ayrıldı.` line is added to the participant field and `log_participant_event` is called (`Commands/private_voice.py:554-557`).
4. If nobody remains in the channel, first a timeline line of type `delete` is written, then the channel is deleted with the reason `Oda boşaldı` and the `private_voice_rooms` row is deleted (`Commands/private_voice.py:559-568`).
5. After deletion, a dashboard log is written with `log_db_event(..., "oda_delete", "oda_delete_on", ...)` (`Commands/private_voice.py:570-576`).
6. If the channel is already gone (`NotFound`), the row is deleted; on a Discord HTTP error, only a warning is logged and the row is not deleted inside this branch (`Commands/private_voice.py:577-580`).

##### 3. Entry log to an existing room

1. If `after.channel` exists and the previous channel is different, the entered channel's room row is fetched with `owner_id` (`Commands/private_voice.py:583-586`).
2. If there is a row and its owner is not the entering member, joining the room is written to the master embed and `log_participant_event`; the owner is not written, so the founder's entry is not logged twice (`Commands/private_voice.py:585-590`).

##### 4. Entry to the hub: existing room or new room

1. The channel the member entered is compared with the `private_voice_hubs` table's `hub_id`; if there is no match, the creation block does not run (`Commands/private_voice.py:592-598`).
2. The member lock (`creation_locks`) is checked: if the member is in the set, the listener returns, otherwise the member is added; the lock is removed with `finally` on every exit path (`Commands/private_voice.py:338-343`, `Commands/private_voice.py:599-603`, `Commands/private_voice.py:768-769`).
3. If the member already has a record, the existing room is found and the member is moved to the room; a move error is swallowed and `return` is still done, no new room is opened (`Commands/private_voice.py:607-616`).
4. If the recorded room does not exist in Discord, its record is deleted and the creation flow continues (`Commands/private_voice.py:609-619`).
5. User settings are fetched; the defaults start as `{display_name}'in Odası`, unlimited limit `0`, bitrate `64000`, lock and privacy `False` (`Commands/private_voice.py:621-628`).
6. If there is a settings row, the defaults above are replaced with `room_name`, `user_limit`, `bitrate`, `is_locked`, `is_hidden` (`Commands/private_voice.py:630-635`).
7. Category overwrites are taken as the base; if there is no category, an empty dictionary is used (`Commands/private_voice.py:638-641`).
8. For the bot itself (`guild.me`) and the room owner, `view_channel=True, connect=True` overwrites are written (`Commands/private_voice.py:643-651`).
9. According to the recorded setting, in the `@everyone` overwrite, lock `connect=False` and privacy `view_channel=False` are written (`Commands/private_voice.py:653-658`).
10. The voice channel is created with `name`, `category`, `user_limit`, `min(bitrate, guild.bitrate_limit)`, `overwrites`, and a reason (`Commands/private_voice.py:660-667`).
11. The `private_voice_rooms` row is added with `(channel_id, owner_id)` (`Commands/private_voice.py:669`).
12. If the log setting is active, a green master embed is sent: two timeline fields (`Oda Ayarları Geçmişi`, `Katılımcı Hareketleri`) are built with starting lines, the room ID is written to the footer, the message is sent with `AdminVoicePanelView()`, and the incoming message ID is written as `log_message_id` (`Commands/private_voice.py:671-691`).
13. The founder is moved to the new room; on `Forbidden`, a warning is logged and a permission warning is attempted to be sent to the log channel, the room and row are left; on a general error, a warning is logged, the new channel and row are immediately deleted, and the function returns (`Commands/private_voice.py:693-707`).
14. The panel is set up: the `pv_bitrate` button label is updated with the real bitrate; if the recorded lock/privacy is on, the relevant buttons are built with success style and unlock/show labels (`Commands/private_voice.py:709-721`).
15. The `🎛️ Oda Kontrol Paneli` embed is sent after a 0.5-second delay to the new channel's text chat with `PrivateVoiceView()`; a sending error is swallowed with `log.error` (`Commands/private_voice.py:723-734`).

##### 5. Move paths

- Setup move: On opening a new room from the hub, the founder is moved with `member.move_to(new_channel)`; if there is an old room in the hub, they are moved with `member.move_to(old_room)` (`Commands/private_voice.py:693-694`, `Commands/private_voice.py:612-613`).
- Removal from the hub: If the category is full (HTTP 400, code 50024) or there is no channel creation permission (403), the user is attempted to be removed from the hub with `member.move_to(None)` (`Commands/private_voice.py:736-756`).
- Member kick: `MemberKickSelect.callback` removes the selected member from the room with `move_to(None)` (`Commands/private_voice.py:141-148`).
- It is not a transfer move: transfer only updates the DB owner and channel overwrites, it does not move members (`Commands/private_voice.py:155-169`).
- Banlist move: `BanlistSelect.callback` removes banned members in the channel with `move_to(None)` (`Commands/private_voice.py:199-207`).

##### 6. Locking / hiding / bitrate flow

1. Panel interactions first pass through `PrivateVoiceView.interaction_check`: if the `owner_id` in the DB is not the clicking user, no button/select body enters the flow in this file and an ephemeral rejection is sent (`Commands/private_voice.py:217-222`).
2. The lock state is not read from the DB; it is toggled according to the current `connect` value of the `@everyone` overwrite: if `False` it is unlocked, otherwise it is locked (`Commands/private_voice.py:228-243`).
3. The hiding state is likewise toggled according to the `view_channel` value of the `@everyone` overwrite: if `False` it is shown, otherwise it is hidden (`Commands/private_voice.py:260-275`).
4. After the Discord permission is applied, the result is upserted into the `private_voice_settings` row as `is_locked` / `is_hidden` and `log_oda_update` is called (`Commands/private_voice.py:234-246`, `Commands/private_voice.py:266-278`).
5. On click, 32000 is added to the current bitrate value; if the guild limit is exceeded the value wraps to 64000, the channel is updated, and the button label and DB setting are written (`Commands/private_voice.py:298-311`).
6. At the next room opening, the saved `is_locked` and `is_hidden` values are reflected in the new channel's `@everyone` overwrites and in the panel button labels/styles (`Commands/private_voice.py:653-658`, `Commands/private_voice.py:716-721`).

#### Listeners

- There is a single listener, the `PrivateVoice.on_voice_state_update(member, before, after)` method, marked with `@commands.Cog.listener()` (`Commands/private_voice.py:531-532`).
- The listener parameters are unannotated: `member`, `before`, `after` are used directly with object attributes (`Commands/private_voice.py:532`, `Commands/private_voice.py:534`).
- The same-channel branch returns early with `return`; therefore a same-channel camera/screen change does not fall into the leave/join/hub checks (`Commands/private_voice.py:534-545`).
- The leave branch and the join/hub branch run sequentially within the same event call: first leaving/empty-room deletion is checked, then joining/new-room creation is checked (`Commands/private_voice.py:547-580`, `Commands/private_voice.py:582-769`).
- A hub match produces three debug-purpose `log.info` lines (join channel/guild, category/hub ID match, lock state) (`Commands/private_voice.py:593`, `Commands/private_voice.py:597`, `Commands/private_voice.py:600`).

#### View / button / modal / select callbacks

| Component | Type / location label | callback | Duty summary | Ref |
|---|---|---|---|---|
| `AdminActionView.force_delete` | Button "Odayı Zorla Sil" (danger, 🗑️) | `force_delete` | Deletes the channel by force or sends an already-deleted notice | `Commands/private_voice.py:20-28` |
| `AdminVoicePanelView.open_panel` | Button "📊 Oda Durumunu Çek" (primary, `custom_id="admin_voice_panel_btn"`) | `open_panel` | After a permission check, sends ephemeral room analysis + force-delete button | `Commands/private_voice.py:34-64` |
| `PrivateVoiceView.lock_room` | Button "Odayı Kilitle" (danger, 🔒, row 0, `custom_id="pv_lock"`) | `lock_room` | `@everyone` connect toggle; DB `is_locked` upsert; log | `Commands/private_voice.py:224-254` |
| `PrivateVoiceView.hide_room` | Button "Odayı Gizle" (secondary, 👻, row 0, `custom_id="pv_hide"`) | `hide_room` | `@everyone` view_channel toggle; DB `is_hidden` upsert; log | `Commands/private_voice.py:256-286` |
| `PrivateVoiceView.rename_room` | Button "İsim Değiştir" (primary, ✏️, row 1, `custom_id="pv_rename"`) | `rename_room` | Opens `RenameModal` | `Commands/private_voice.py:288-290` |
| `PrivateVoiceView.limit_room` | Button "Kişi Limiti" (secondary, 👥, row 1, `custom_id="pv_limit"`) | `limit_room` | Opens `LimitModal` | `Commands/private_voice.py:292-294` |
| `PrivateVoiceView.bitrate_room` | Button "Ses Kalitesi (64kbps)" (secondary, 📊, row 1, `custom_id="pv_bitrate"`) | `bitrate_room` | Increases/wraps the bitrate by one step; DB `bitrate` upsert; log | `Commands/private_voice.py:296-311` |
| `PrivateVoiceView.kick_member` | Button "Üye Çıkar" (danger, 👢, row 2, `custom_id="pv_kick"`) | `kick_member` | Sends an ephemeral `MemberKickSelect` prompt | `Commands/private_voice.py:313-321` |
| `PrivateVoiceView.transfer_room` | Button "Odayı Devret" (primary, 👑, row 2, `custom_id="pv_transfer"`) | `transfer_room` | Sends an ephemeral `MemberTransferSelect` prompt | `Commands/private_voice.py:323-331` |
| `MemberKickSelect.callback` | Select (`custom_id="pv_kick_select"`) | `callback` | Removes the selected member from the channel | `Commands/private_voice.py:135-148` |
| `MemberTransferSelect.callback` | Select (`custom_id="pv_transfer_select"`) | `callback` | Performs the DB owner + overwrite transfer | `Commands/private_voice.py:150-169` |
| `WhitelistSelect.callback` | UserSelect (row 3, `custom_id="pv_whitelist"`) | `callback` | Grants the selected users connect/view permission | `Commands/private_voice.py:171-184` |
| `BanlistSelect.callback` | UserSelect (row 4, `custom_id="pv_banlist"`) | `callback` | Revokes the selected users' connect/view permission and removes those in the channel | `Commands/private_voice.py:186-208` |
| `RenameModal.on_submit` | Modal `Oda İsmini Değiştir` | `on_submit` | Cooldown check + rename + DB `room_name` upsert + log | `Commands/private_voice.py:66-102` |
| `LimitModal.on_submit` | Modal `Oda Kişi Limiti` | `on_submit` | 0-99 check + limit edit + DB `user_limit` upsert + log | `Commands/private_voice.py:104-133` |

- The `PrivateVoiceView` message is sent only when the room is created, to the new channel's text chat; at panel creation time the bitrate/lock/hiding labels are aligned with the saved settings (`Commands/private_voice.py:709-732`).
- The temporary Views opened for kick and transfer are built with `discord.ui.View()` without a timeout argument; the components are sent with an ephemeral message (`Commands/private_voice.py:319-321`, `Commands/private_voice.py:329-331`).
- The panel buttons' `custom_id` values are fixed and the label alignment at room creation is also done by comparing `child.custom_id` against these IDs (`Commands/private_voice.py:714-721`).

#### Master embed and log flow

- At room creation, if the log channel and `oda_create_on` are on, the master embed is sent and the message ID is written to the room; this message also carries the `AdminVoicePanelView` button (`Commands/private_voice.py:672-691`).
- On setting changes (rename, limit, lock, hiding, bitrate), `log_oda_update` is called; this function first writes `log_db_event(..., "oda_update", "oda_update_on", ...)`, then adds a timestamped line to field 0 of the master embed (`Oda Ayarları Geçmişi`) (`Commands/private_voice.py:361-390`).
- On participant movements (camera, screen, join, leave), `append_master_embed_timeline(..., "participants", ...)` updates field 1 (`Katılımcı Hareketleri`) and also writes an `oda_participant` DB event with `log_participant_event` (`Commands/private_voice.py:501-511`, `Commands/private_voice.py:522-529`).
- On room deletion, `append_master_embed_timeline(..., "delete", ...)` turns the embed colour red and removes the View; at the same time an `oda_delete` DB event is written (`Commands/private_voice.py:514-518`, `Commands/private_voice.py:565-576`).
- Both timeline fields keep the last 10 lines; the timezone display is written with a Discord `<t:...:t>` timestamp (`Commands/private_voice.py:382-389`, `Commands/private_voice.py:505-511`).

#### Error paths

| Scenario | Behaviour | Ref |
|---|---|---|
| Admin panel: no `manage_channels` | Ephemeral rejection message; no DB query is made | `Commands/private_voice.py:36-37` |
| Admin panel: room cannot be found from the log message | Ephemeral "Veritabanı kaydı bulunamadı" message | `Commands/private_voice.py:39-41` |
| Admin panel: channel does not exist on Discord | Ephemeral "oda artık mevcut değil" message | `Commands/private_voice.py:43-45` |
| Force delete: channel missing | Ephemeral "Oda zaten silinmiş" message; a channel deletion error is not caught in this function | `Commands/private_voice.py:23-28` |
| Rename cooldown full | Ephemeral rejection with the remaining time; the channel is not edited and nothing is written to the DB | `Commands/private_voice.py:82-89` |
| Rename: `discord.HTTPException` | The cooldown record is rolled back and an ephemeral error is sent | `Commands/private_voice.py:98-102` |
| Limit modal: invalid number | Ephemeral error for a value outside the 0-99 range; the channel is not edited | `Commands/private_voice.py:114-119` |
| Limit modal: general error / 429 | If 429, an API limit message; otherwise a warning log + general error message (followup) | `Commands/private_voice.py:128-133` |
| Kick: member not in the room | Ephemeral "Üye odada bulunamadı" message | `Commands/private_voice.py:143-148` |
| Kick/transfer: no member to kick/transfer | The button callback returns with an ephemeral info message and the select menu is not opened | `Commands/private_voice.py:315-317`, `Commands/private_voice.py:325-327` |
| Panel (not the owner): `interaction_check` | Ephemeral "Bu odayı yönetme yetkiniz yok!" and a `False` return | `Commands/private_voice.py:217-222` |
| Lock/hide: general error | If 429, a waiting message; otherwise an error containing the type/name; response or followup is used according to the `is_done` state | `Commands/private_voice.py:247-254`, `Commands/private_voice.py:279-286` |
| Bitrate: error | There is no try/except inside `bitrate_room`; a `channel.edit` error propagates out of the function | `Commands/private_voice.py:297-311` |
| Log settings: channel cannot be found/accessed | Returns `(None, None)`; the timeline/log paths are skipped silently/conditionally | `Commands/private_voice.py:352-359` |
| Master embed: no message / insufficient field | `log_oda_update` returns early or `append_master_embed_timeline` returns silently | `Commands/private_voice.py:371-377`, `Commands/private_voice.py:487-499` |
| Master embed: `NotFound` | `log_oda_update` swallows it; the timeline function swallows the `NotFound`/`Forbidden`/`HTTPException`/`IndexError` group | `Commands/private_voice.py:391-394`, `Commands/private_voice.py:519-520` |
| Cleanup: `Forbidden` | Tries to send a critical permission warning to the log channel; a second send failure is swallowed | `Commands/private_voice.py:410-415`, `Commands/private_voice.py:433-438` |
| Cleanup: general error | Silently swallowed in the first stage; warning-logged in the orphan stage; the outer error is swallowed with `log.error` | `Commands/private_voice.py:416-417`, `Commands/private_voice.py:439-442` |
| Empty-room deletion (listener): `NotFound` | The DB row is deleted | `Commands/private_voice.py:577-578` |
| Empty-room deletion (listener): `HTTPException` | Warning-logged; the row is not deleted in this branch | `Commands/private_voice.py:579-580` |
| Error moving to the previous room | The error is swallowed and it returns again without opening a new room | `Commands/private_voice.py:612-616` |
| Channel creation: category full (400/50024) | Warning + DM to the user (Forbidden swallowed) + removal from the hub with `move_to(None)` | `Commands/private_voice.py:736-746` |
| Channel creation: no permission (403/Forbidden) | Warning + DM to the user + removal from the hub + critical warning to the log channel | `Commands/private_voice.py:747-762` |
| Channel creation: other HTTP error | Written with `log.error`; no message is sent to the user | `Commands/private_voice.py:763-764` |
| Channel creation: general error | Written with `log.error` | `Commands/private_voice.py:765-766` |
| Founder could not be moved: `Forbidden` | Warning + permission warning to the log channel; the room/row is left in place | `Commands/private_voice.py:693-701` |
| Founder could not be moved: general error | Warning + the new channel and row are deleted + return, the panel is not sent | `Commands/private_voice.py:702-707` |
| Master embed could not be sent | The error is written with `log.error`; the room flow continues | `Commands/private_voice.py:687-691` |
| Control panel could not be sent | The error is written with `log.error` | `Commands/private_voice.py:731-734` |

#### Risks and points of attention

- There is no permission check inside `AdminActionView.force_delete`; protection relies only on the panel being sent via an ephemeral message after passing the panel's `manage_channels` check (`Commands/private_voice.py:20-28`, `Commands/private_voice.py:36-37`, `Commands/private_voice.py:63-64`).
- `MemberTransferSelect.callback` first updates `owner_id` in the DB, then checks whether the new owner exists; if the owner is `None`, the transfer message is still sent and no permission is granted to the new owner (`Commands/private_voice.py:157-169`).
- Transfer does not move or delete the previous owner's settings row (`private_voice_settings`); because the saved room name/limit/bitrate/lock/hiding remain per-user, the new owner continues with their own settings and the previous owner with theirs in their next rooms (`Commands/private_voice.py:160`, `Commands/private_voice.py:622-635`).
- Whitelist and banlist are written only to channel overwrites; `private_voice_settings` does not store these permissions, so when the room is rebuilt these lists are not automatically carried over to the new channel (`Commands/private_voice.py:175-208`, `Commands/private_voice.py:621-667`).
- The lock/hiding state is derived from the `@everyone` overwrite instead of being read from the DB; if the DB write fails after the Discord permission has been applied, an error message is shown but the Discord state remains changed and the next opening applies the previously saved settings (`Commands/private_voice.py:228-246`, `Commands/private_voice.py:653-658`).
- `bitrate_room` contains no try/except and wraps to a fixed 64000 when the guild limit is exceeded; if the guild bitrate limit is lower than 64000 this value can produce an error in `channel.edit` and the callback exits uncaught (`Commands/private_voice.py:297-311`).
- The rename cooldown is in the in-memory `_rename_history` dict; if the bot restarts the counter resets and the limit applies only per channel, for the lifetime of the process (`Commands/private_voice.py:12-13`, `Commands/private_voice.py:77-91`).
- In rename only `discord.HTTPException` is caught; if the DB write fails after the channel edit, the channel name stays changed, the cooldown record is not rolled back, and the error propagates out of the callback (`Commands/private_voice.py:92-102`).
- `creation_locks` is a single set keyed by member ID; a member's simultaneous second hub entry is blocked without any guild distinction and the lock is released only when removed in `finally` (`Commands/private_voice.py:343`, `Commands/private_voice.py:601-603`, `Commands/private_voice.py:768-769`).
- The cleanup task is started inside `__init__`; running before ready is deferred by `wait_until_ready` inside `before_loop`, but because `cog_load` is empty the reload behaviour cannot be verified from this file (`Commands/private_voice.py:338-347`, `Commands/private_voice.py:444-446`).
- The second stage of cleanup treats all empty channels in the hub category other than the hub as "orphans" and deletes them; an empty channel placed in the same category for another purpose can be deleted within this scope (`Commands/private_voice.py:421-432`).
- In the `Forbidden` case, cleanup tries to resend the same critical warning to the log channel every 5 minutes; this loop continues until the bot permission is fixed (`Commands/private_voice.py:396`, `Commands/private_voice.py:411-415`, `Commands/private_voice.py:434-438`).
- `update_live_data` is never called in this file; mute/deaf changes within the same channel are also not logged in the listener, so the `live_data` field is not kept up to date by this file's flow (`Commands/private_voice.py:460-484`, `Commands/private_voice.py:534-545`).
- The settings row is resolved by position with `SELECT *`; if the table column order changes, `room_name`/`user_limit`/`bitrate`/`is_locked`/`is_hidden` are read incorrectly (`Commands/private_voice.py:622`, `Commands/private_voice.py:631-635`).
- The `MemberKickSelect` and `MemberTransferSelect` callbacks assume `self.values[0]`; an empty selection is not additionally checked in this file (`Commands/private_voice.py:142`, `Commands/private_voice.py:156`).
- `log_oda_update` writes `log_db_event` first even if the master embed cannot be updated; because `NotFound` and general errors on the embed side are recorded silently/late, the DB event and the master embed timeline can diverge from each other (`Commands/private_voice.py:361-394`).

---

## 09 — Giveaways, Suggestions and Forums

This section covers three files: `Commands/giveaways.py` (295 lines) for giveaways, `Commands/suggestions.py` (210 lines) for suggestions and `Commands/forums.py` (102 lines) for forum commands (`Commands/giveaways.py:1-9`, `Commands/suggestions.py:1-8`, `Commands/forums.py:1-14`). All claims are referenced with the relevant file and line range; the behaviour of helpers not defined inside a file (`json_load`, `json_save`, `parse_duration`, `kumiho_check`, `kumiho_app_check`) is not defined in this section, only the places of use are documented (`Commands/giveaways.py:11-20`, `Commands/suggestions.py:10-16`, `Commands/forums.py:5`).

General table:

| File | Main class | Storage | Command count | Is a cooldown defined? |
|---|---|---|---|---|
| `Commands/giveaways.py` | `Giveaways` (`Commands/giveaways.py:34-39`) | `Data/giveaways.json` (`Commands/giveaways.py:24`) | 5 (`giveaway`, `start`, `end`, `reroll`, `list`) | No |
| `Commands/suggestions.py` | `Suggestions` (`Commands/suggestions.py:20-25`) | SQLite `USER-DB.db`; tables `suggestions`, `suggestion_config` (`Commands/suggestions.py:7`) | 5 (`suggest`, `channel`, `approve`, `deny`, `consider`) | Yes; only on `suggest` |
| `Commands/forums.py` | `Forums` (`Commands/forums.py:9-14`) | None | 4 (`forum`, `forum_olustur`, `forum_mesaj`, `forum_sil`) | No |

None of the three files contains a `discord.ui.View` subclass defined in these files or a `@commands.Cog.listener`; setup screens are imported lazily from other modules (`Commands/giveaways.py:133`, `Commands/suggestions.py:41`, `Commands/forums.py:26`). As background work there is only the `tasks.loop` in giveaways (`Commands/giveaways.py:51-53`).

---

### Commands/giveaways.py

#### Overview

- The file header defines the system as “sunucu bazlı, arka planda çalışan otomatik çekiliş sistemi” and says the data stays in `Data/giveaways.json` (`Commands/giveaways.py:2-9`).
- The persistent path constant is defined as `DB_FILE = Path("Data/giveaways.json")` (`Commands/giveaways.py:24`).
- `Giveaways` is a subclass of `commands.Cog` and has the class-level fields `category = "Genel Araçlar"`, `category_emoji = "🎉"` (`Commands/giveaways.py:34-39`); the same two fields are reassigned as instance attributes inside `__init__` (`Commands/giveaways.py:41-44`).
- `logging`, `random`, `time` and `Path` come from the standard modules; `discord`, `commands`, `tasks` come from the Discord side (`Commands/giveaways.py:12-20`). The `log` logger is created at module level (`Commands/giveaways.py:22`), but there is no `log.*` call inside this file.

#### Classes and functions

| Function | Line | Who calls it? | Return |
|---|---|---|---|
| `_load()` | `Commands/giveaways.py:27-31` | Loop and commands (below) | `dict` |
| `Giveaways.__init__(bot)` | `Commands/giveaways.py:41-45` | `setup()` (`Commands/giveaways.py:294-295`) | `None` |
| `Giveaways.cog_unload()` | `Commands/giveaways.py:48-49` | The framework when the cog is unloaded | `None` |
| `Giveaways.check_active_giveaways()` | `Commands/giveaways.py:51-72` | `tasks.loop(seconds=10.0)`; `__init__` starts it (`Commands/giveaways.py:45`) | `None` |
| `Giveaways._end_giveaway(gw, data)` | `Commands/giveaways.py:74-125` | Loop (`Commands/giveaways.py:66`) and `giveaway_end` (`Commands/giveaways.py:215`) | `None` |
| `Giveaways.giveaway_group(ctx)` | `Commands/giveaways.py:129-139` | User: the `giveaway` group command | `None` (sends a message) |
| `Giveaways.giveaway_start(ctx, duration, prize)` | `Commands/giveaways.py:141-195` | User: `giveaway start` | `None` (sends a message) |
| `Giveaways.giveaway_end(ctx, message_id)` | `Commands/giveaways.py:197-218` | User: `giveaway end` | `None` (sends a message) |
| `Giveaways.giveaway_reroll(ctx, message_id)` | `Commands/giveaways.py:220-263` | User: `giveaway reroll` | `None` (sends a message) |
| `Giveaways.giveaway_list(ctx)` | `Commands/giveaways.py:265-291` | User: `giveaway list` | `None` (sends a message) |
| `setup(bot)` | `Commands/giveaways.py:294-295` | Bot extension loader | `None` (awaitable function) |

##### `_load()` — `Commands/giveaways.py:27-31`

- What it does: reads the result of `json_load(DB_FILE)`; if missing, it defaults the two lists with `data.setdefault("active", [])` and `data.setdefault("history", [])` (`Commands/giveaways.py:27-31`).
- Parameter: none (`Commands/giveaways.py:27`). Return: a dict (`Commands/giveaways.py:31`).
- Who calls it: the background loop (`Commands/giveaways.py:54`), `giveaway_start` (`Commands/giveaways.py:179`), `giveaway_end` (`Commands/giveaways.py:206`), `giveaway_reroll` (`Commands/giveaways.py:229`) and `giveaway_list` (`Commands/giveaways.py:268`).
- `json_load` is defined externally; what it returns if the file does not exist or is corrupt cannot be understood from this file (`Commands/giveaways.py:20-28`).

##### `Giveaways.__init__` and `cog_unload` — `Commands/giveaways.py:41-49`

- `__init__(self, bot: commands.Bot)` reassigns the category/emoji, saves `self.bot = bot` and immediately starts the 10-second loop with `self.check_active_giveaways.start()` (`Commands/giveaways.py:41-45`).
- `cog_unload(self)` only calls `self.check_active_giveaways.cancel()` (`Commands/giveaways.py:48-49`); it does not perform an explicit JSON write or flush.
- Parameter/return: both run without parameters (except self) and give no explicit return (`Commands/giveaways.py:41-49`).

##### `check_active_giveaways` (background loop) — `Commands/giveaways.py:51-72`

- What it does: runs every 10 seconds with `@tasks.loop(seconds=10.0)`; first waits for `await self.bot.wait_until_ready()` (`Commands/giveaways.py:51-54`). It reads the data with `_load()` and returns if the `active` list is empty (`Commands/giveaways.py:54-57`).
- Flow: takes `now = time.time()` (`Commands/giveaways.py:59`); for each expired giveaway (`now >= gw["end_time"]`) it marks `changed = True` and calls `_end_giveaway(gw, data)`, and adds the non-expired ones to the `updated_active` list (`Commands/giveaways.py:63-68`). If there is a change, it writes `data["active"] = updated_active` and saves with `json_save(DB_FILE, data)` (`Commands/giveaways.py:70-72`).
- Parameter/return: there is no user parameter; there is no return value (`Commands/giveaways.py:52`).
- Error path: the loop itself has no `try/except`; apart from the general `except Exception: return` case inside `_end_giveaway`, an error propagates up out of the loop (`Commands/giveaways.py:88-89`).

##### `_end_giveaway(gw, data)` — `Commands/giveaways.py:74-125`

- Parameters: `gw: dict` (a single giveaway record), `data: dict` (all the JSON data); both are required (`Commands/giveaways.py:74`). There is no explicit return (`Commands/giveaways.py:74-125`).
- Flow: finds the guild with `guild_id` (`Commands/giveaways.py:75`) and the channel with `channel_id` (`Commands/giveaways.py:79`). If there is no guild, the record is added to `data["history"]` and it returns (`Commands/giveaways.py:76-78`); the same is done if there is no channel (`Commands/giveaways.py:80-82`). The message is fetched with `channel.fetch_message(gw["message_id"])` (`Commands/giveaways.py:83-84`); if `discord.NotFound`, the record is added to history and it returns (`Commands/giveaways.py:85-87`); if another `Exception`, it returns **without** adding the record to history (`Commands/giveaways.py:88-89`).
- Participants are taken from the `🎉` reaction on the message: `discord.utils.get(msg.reactions, emoji="🎉")` (`Commands/giveaways.py:91`). If there is no reaction, the message is edited with a participant-less embed, a notification is sent to the channel, and the record is added to history (`Commands/giveaways.py:98-102`). If there is a reaction but the list of non-bot users is empty, the same participant-less path is followed (`Commands/giveaways.py:104-109`).
- Winners: reads `winners_count = gw.get("winners_count", 1)`, samples uniquely with `random.sample(users, min(len(users), winners_count))` (`Commands/giveaways.py:111-113`). The finished embed is red; the prize and winner mentions are written (`Commands/giveaways.py:115-120`). A channel message is sent to the winners (`Commands/giveaways.py:121-123`). Writes `gw["winners"] = [w.id for w in winners]` and adds the record to history (`Commands/giveaways.py:124-125`).
- Who calls it: the loop for an expired giveaway (`Commands/giveaways.py:66`) and `giveaway_end` for manual ending (`Commands/giveaways.py:215`).

#### Commands

##### `giveaway` (group) — `Commands/giveaways.py:129-139`

- Name/usage: the group name is `giveaway`, the aliases are `gway` and `cekilis`; if no subcommand is given, the group callback runs (`invoke_without_command=True`) (`Commands/giveaways.py:129-132`). Usage: `{prefix}giveaway`.
- Permissions: `@kumiho_check("owner")` is present (`Commands/giveaways.py:130`); the meaning of the `"owner"` value of `kumiho_check` is not defined in this file.
- Cooldown: not defined (`Commands/giveaways.py:129-131`).
- Flow: `GiveawaySetupView` is imported lazily from inside `Commands.administration.setup` (`Commands/giveaways.py:133`), and a blurple setup embed is sent with this view (`Commands/giveaways.py:134-139`).
- DB: no reading/writing (`Commands/giveaways.py:131-139`).

##### `giveaway start` — `Commands/giveaways.py:141-195`

- Name/usage: the `giveaway start` subcommand (`Commands/giveaways.py:141-149`). Usage: `{prefix}giveaway start <duration> <prize>`.
- Parameters: `duration: str = None`, `prize: str = None` (keyword-only) (`Commands/giveaways.py:143-145`). If both are missing, a usage message is sent (`Commands/giveaways.py:150-153`).
- Permissions: `@kumiho_check("owner")` (`Commands/giveaways.py:142`). Cooldown: none (`Commands/giveaways.py:141-145`).
- Flow: `secs = parse_duration(duration)`; if `secs <= 0`, an invalid-duration message (`Commands/giveaways.py:155-159`). `end_time = time.time() + secs` is computed and converted to Discord relative-time format (`Commands/giveaways.py:161-164`). A green “NEW GIVEAWAY!” embed is sent with the prize, end time and host mention; a `🎉` reaction is added to the message (`Commands/giveaways.py:166-177`). The record is added to `active` with `guild_id`, `channel_id`, `message_id`, `end_time`, `prize` and the fixed `winners_count: 1`, and saved to JSON (`Commands/giveaways.py:179-190`). Finally, deletion of the invoking message is attempted; an error is swallowed (`Commands/giveaways.py:192-195`).
- DB: writes to `Data/giveaways.json` (`Commands/giveaways.py:24`, `Commands/giveaways.py:190`).
- Return: `None` (`Commands/giveaways.py:143-145`).

##### `giveaway end` — `Commands/giveaways.py:197-218`

- Name/usage: `giveaway end <message_id>` (`Commands/giveaways.py:197-202`). Parameter: `message_id: int = None` (`Commands/giveaways.py:199-201`); if missing, a usage message (`Commands/giveaways.py:203-204`).
- Permissions: `@kumiho_check("owner")` (`Commands/giveaways.py:198`). Cooldown: none.
- Flow: a match for `message_id` is searched inside `active`; if not found, an error message (`Commands/giveaways.py:206-212`). The target's `end_time` is set to `time.time()`, `_end_giveaway(target, data)` is called, the target is removed from `active`, JSON is saved and a confirmation message is sent (`Commands/giveaways.py:214-218`).
- DB: reads and writes (`Commands/giveaways.py:206`, `Commands/giveaways.py:217`).

##### `giveaway reroll` — `Commands/giveaways.py:220-263`

- Name/usage: `giveaway reroll <message_id>` (`Commands/giveaways.py:220-225`). Parameter: `message_id: int = None` (`Commands/giveaways.py:222-224`); if missing, a usage message (`Commands/giveaways.py:226-227`).
- Permissions: `@kumiho_check("owner")` (`Commands/giveaways.py:221`). Cooldown: none.
- Flow: if the record is still in `active`, an error and an `end` suggestion (`Commands/giveaways.py:229-234`). The record is searched in `history`; if absent, an error (`Commands/giveaways.py:236-240`). The channel is found via `ctx.guild`; if absent, an error (`Commands/giveaways.py:242-244`). The message is fetched; any error counts as “mesaj bulunamadı” (`Commands/giveaways.py:246-249`). If there is no `🎉` reaction, an error (`Commands/giveaways.py:251-253`); if there are no non-bot participants, an error (`Commands/giveaways.py:255-257`). A new winner is chosen with `random.choice(users)` and announced in the channel (`Commands/giveaways.py:259-263`).
- DB: read-only (`Commands/giveaways.py:229`); the new winner is not written to history or to the embed (`Commands/giveaways.py:259-263`).

##### `giveaway list` — `Commands/giveaways.py:265-291`

- Name/usage: `giveaway list` (`Commands/giveaways.py:265-267`). Parameter: none (`Commands/giveaways.py:266`).
- Permissions: there is no `@kumiho_check(...)` line in this command (`Commands/giveaways.py:265-266`); the owner check in the other `giveaway` commands is not defined here.
- Cooldown: none.
- Flow: after `_load()`, only active records matching `ctx.guild.id` are filtered (`Commands/giveaways.py:268-271`); if none, an error message (`Commands/giveaways.py:273-274`). For each record, the channel mention (the raw ID if there is no channel), the relative end time and the message ID are written to a green embed (`Commands/giveaways.py:276-291`).
- DB: reads, does not write (`Commands/giveaways.py:268`).

#### View / listener / error paths / risks

- View: no View class is defined in this file; `GiveawaySetupView(self.bot)` is imported from another module and sent with `ctx.send(..., view=...)` (`Commands/giveaways.py:133-139`).
- Listener: there is no event listener; recurring work is done with `tasks.loop` (`Commands/giveaways.py:51-53`) and cancelled in `cog_unload` (`Commands/giveaways.py:48-49`).
- Error-path summary: absence of a guild/channel results in recording to history (`Commands/giveaways.py:76-82`); `NotFound` results in recording to history (`Commands/giveaways.py:85-87`); other fetch errors return without taking the record into history (`Commands/giveaways.py:88-89`). Absence of participants follows the same participant-less embed path both when there is no reaction and when there are no non-bot users (`Commands/giveaways.py:98-109`).
- Risk 1 — record loss on a general error: `_end_giveaway` returns without adding to history on a general `Exception` (`Commands/giveaways.py:88-89`); since the loop caller does not take the expired record into `updated_active`, the record also drops out of `active` and is permanently deleted with `json_save` (`Commands/giveaways.py:63-72`, `Commands/giveaways.py:88-89`).
- Risk 2 — concurrent read/write race: the loop, `start`, `end` and `reroll` each do `_load()` separately and write the whole file with `json_save` (`Commands/giveaways.py:54`, `Commands/giveaways.py:179-190`, `Commands/giveaways.py:206-217`); there is no lock or atomic write in this file.
- Risk 3 — `reroll` can select the previous winner again: selection is `random.choice(users)`, past winners are not eliminated and a single winner is chosen; whereas the ending path supports `winners_count` (`Commands/giveaways.py:111-112`, `Commands/giveaways.py:259`).
- Risk 4 — `start` fixes a single winner: a new record is created with `winners_count: 1`, there is no command parameter (`Commands/giveaways.py:180-188`).
- Risk 5 — DM assumption: `start`, `reroll` and `list` use `ctx.guild.id` / `ctx.guild.get_channel(...)`; if there is no guild there is no guard in this file (`Commands/giveaways.py:182`, `Commands/giveaways.py:242`, `Commands/giveaways.py:270`).
- Risk 6 — unused imports: `kumiho_app_check` is imported but not used in this file (`Commands/giveaways.py:11`); `log` is also unused (`Commands/giveaways.py:22`).

#### `setup(bot)` — `Commands/giveaways.py:294-295`

- `async def setup(bot)` only calls `await bot.add_cog(Giveaways(bot))` (`Commands/giveaways.py:294-295`). Parameter: `bot`; the return is not explicit.

---

### Commands/suggestions.py

#### Overview

- The file header defines the system as “sunucu bazlı öneri kartı, oylama ve inceleme sistemi” and says the data is in the `suggestions` and `suggestion_config` tables in SQLite `USER-DB.db` (`Commands/suggestions.py:2-8`).
- `Suggestions` is a subclass of `commands.Cog`; at class and instance level there are `category = "Genel Araçlar"`, `category_emoji = "💡"` (`Commands/suggestions.py:20-30`).
- Imports: `asyncio`, `logging`, `discord`, `commands` and, from `core.checks`, `kumiho_check`, `kumiho_app_check` (`Commands/suggestions.py:10-16`). `asyncio` and `kumiho_app_check` are not used in this file (`Commands/suggestions.py:10-11`).
- There is no listener in the file; votes are represented only by the 👍/👎 reactions on the message (`Commands/suggestions.py:83-86`).

#### Classes and functions

| Function | Line | Who calls it? | Return |
|---|---|---|---|
| `Suggestions.__init__(bot)` | `Commands/suggestions.py:27-30` | `setup()` (`Commands/suggestions.py:209-210`) | `None` |
| `Suggestions.suggest(ctx, text)` | `Commands/suggestions.py:33-100` | User: the `suggest` group | `None` (sends a message) |
| `Suggestions.suggest_channel(ctx, channel)` | `Commands/suggestions.py:102-115` | User: `suggest channel` | `None` (sends a message) |
| `Suggestions._update_status(...)` | `Commands/suggestions.py:117-165` | `approve`/`deny`/`consider` (`Commands/suggestions.py:175-177`, `187-189`, `199-206`) | `None` (sends a message) |
| `Suggestions.suggest_approve(...)` | `Commands/suggestions.py:167-177` | User: `suggest approve` | `None` |
| `Suggestions.suggest_deny(...)` | `Commands/suggestions.py:179-189` | User: `suggest deny` | `None` |
| `Suggestions.suggest_consider(...)` | `Commands/suggestions.py:191-206` | User: `suggest consider` | `None` |
| `setup(bot)` | `Commands/suggestions.py:209-210` | Bot extension loader | `None` (awaitable function) |

##### `Suggestions.__init__` — `Commands/suggestions.py:27-30`

- It only sets the category/emoji attributes and the `self.bot = bot` assignment; it does not start a background task (`Commands/suggestions.py:27-30`).

##### `suggest(ctx, text)` — `Commands/suggestions.py:33-100`

- Parameters: `ctx: commands.Context`, `text: str = None` (keyword-only) (`Commands/suggestions.py:35`). The return is not explicit; every path ends with a message (`Commands/suggestions.py:39-100`).
- If there is no text: if the author has the `manage_guild` permission, the setup view is sent, otherwise a usage message (`Commands/suggestions.py:39-48`).
- If there is text: creates `g_id = str(ctx.guild.id)` (`Commands/suggestions.py:50`); reads `channel_id` from `suggestion_config` (`Commands/suggestions.py:52`); if there is no row or channel, an error message (`Commands/suggestions.py:53-61`).
- Record: inserts `(guild_id, author_id, text, status="pending", reason="")` into the `suggestions` table (`Commands/suggestions.py:63-66`). The identity is read back with the `ORDER BY suggestion_id DESC LIMIT 1` query for the same guild+author (`Commands/suggestions.py:68-72`).
- Card: a yellow embed; title `Suggestion #<id>`, author name/avatar, “Pending Review” status and, in the footer, vote info text (`Commands/suggestions.py:74-81`). The message is sent to the channel and the 👍 and 👎 reactions are added (`Commands/suggestions.py:83-86`). On a send error, a log is written and an error message is returned to the user (`Commands/suggestions.py:87-89`).
- Result: `message_id` is written to the database (`Commands/suggestions.py:91`), deletion of the invoking message is attempted (`Commands/suggestions.py:93-96`), and a success message is sent to be deleted after 5 seconds (`Commands/suggestions.py:97-100`).

##### `suggest_channel(ctx, channel)` — `Commands/suggestions.py:102-115`

- Parameters: `ctx`, `channel: discord.TextChannel = None` (`Commands/suggestions.py:104-106`). If there is no channel, a usage message (`Commands/suggestions.py:108-109`).
- Operation: writes the guild's channel with `INSERT OR REPLACE INTO suggestion_config` and sends a confirmation message (`Commands/suggestions.py:111-115`).

##### `_update_status(ctx, suggestion_id, status, color, status_text, reason)` — `Commands/suggestions.py:117-165`

- Parameters: `ctx`, `suggestion_id: int`, `status: str`, `color: discord.Color`, `status_text: str`, `reason: str` (`Commands/suggestions.py:117-125`). The return is not explicit.
- Flow: reads the suggestion from `suggestions` (`Commands/suggestions.py:128`); if absent, an error (`Commands/suggestions.py:129-130`). Finds the board channel from `suggestion_config` (`Commands/suggestions.py:132-134`); if there is no channel, an error (`Commands/suggestions.py:135-136`). Fetches the original message; on error, an error is returned to the user (`Commands/suggestions.py:138-141`). Updates the database with `status`/`reason` (`Commands/suggestions.py:143`).
- Embed: if the author is a guild member, their name/avatar, otherwise `ID: <author_id>` is used (`Commands/suggestions.py:145-157`). The status field is written; if `reason` is present, a “Staff Feedback” field is added (`Commands/suggestions.py:158-160`). The message is updated with `msg.edit(embed=embed)` and a confirmation message is sent (`Commands/suggestions.py:162-165`).
- Who calls it: the three review commands; each passes its own status/color/status_text value (`Commands/suggestions.py:175-177`, `Commands/suggestions.py:187-189`, `Commands/suggestions.py:199-206`).

##### `suggest_approve` / `suggest_deny` / `suggest_consider` — `Commands/suggestions.py:167-206`

- All three use the same signature: `suggestion_id: int = None`, `reason: str = ""` (keyword-only) (`Commands/suggestions.py:170`, `Commands/suggestions.py:182`, `Commands/suggestions.py:194`). If `suggestion_id is None`, a usage message (`Commands/suggestions.py:173-174`, `Commands/suggestions.py:185-186`, `Commands/suggestions.py:197-198`).
- `approve`: `_update_status(..., "approved", Color.green(), "✅ Approved", reason)` (`Commands/suggestions.py:175-177`).
- `deny`: `_update_status(..., "denied", Color.red(), "❌ Denied", reason)` (`Commands/suggestions.py:187-189`).
- `consider`: `_update_status(..., "considered", Color.blue(), "🔵 In Consideration", reason)` (`Commands/suggestions.py:199-206`).

#### Commands

##### `suggest` (group) — `Commands/suggestions.py:33-100`

- Name/usage: the group name is `suggest`, `invoke_without_command=True`; usage `{prefix}suggest <text>` (`Commands/suggestions.py:33-38`).
- Parameters: `text: str = None`, keyword-only (`Commands/suggestions.py:35`).
- Permissions: there is no `kumiho_check` in the group callback (`Commands/suggestions.py:33-35`); the only permission branching in this file is the condition for showing the setup view with `manage_guild` on a textless call (`Commands/suggestions.py:40-47`).
- Cooldown: `@commands.cooldown(1, 5.0, commands.BucketType.user)` — 1 call per 5 seconds per user (`Commands/suggestions.py:34`). This decorator is only on the group callback; there is no separate cooldown on the subcommand lines (`Commands/suggestions.py:102-104`).
- Flow: a textless call branches to a view/usage message according to permission (`Commands/suggestions.py:39-48`); a call with text follows channel configuration, DB record, card sending and `message_id` update (`Commands/suggestions.py:50-100`).
- DB: `suggestion_config` read (`Commands/suggestions.py:52`); `suggestions` insert (`Commands/suggestions.py:63-66`), identity selection (`Commands/suggestions.py:68-72`), `message_id` update (`Commands/suggestions.py:91`).

##### `suggest channel` — `Commands/suggestions.py:102-115`

- Name/usage: `suggest channel <#channel>` (`Commands/suggestions.py:102-109`). Parameter: `channel: discord.TextChannel = None` (`Commands/suggestions.py:104-106`).
- Permissions: `@kumiho_check("owner")` (`Commands/suggestions.py:103`). Cooldown: none (`Commands/suggestions.py:102-105`).
- Flow/DB: writes with `INSERT OR REPLACE INTO suggestion_config (guild_id, channel_id)` and sends a confirmation (`Commands/suggestions.py:111-115`). The return is `None` (`Commands/suggestions.py:104-106`).

##### `suggest approve` — `Commands/suggestions.py:167-177`

- Name/usage: `suggest approve <id> [reason]` (`Commands/suggestions.py:167-172`). Parameters: `suggestion_id: int = None`, `reason: str = ""` (`Commands/suggestions.py:170`).
- Permissions: `@kumiho_check("owner")` (`Commands/suggestions.py:168`). Cooldown: none.
- Flow: if there is no ID, a usage message; if there is, `_update_status` with `approved`/green/“✅ Approved” (`Commands/suggestions.py:173-177`). The DB update is the `UPDATE suggestions SET status=?, reason=?` query inside `_update_status` (`Commands/suggestions.py:143`).

##### `suggest deny` — `Commands/suggestions.py:179-189`

- Name/usage: `suggest deny <id> [reason]` (`Commands/suggestions.py:179-184`). Parameters are the same as for `approve` (`Commands/suggestions.py:182`).
- Permissions: `@kumiho_check("owner")` (`Commands/suggestions.py:180`). Cooldown: none.
- Flow: `_update_status(..., "denied", Color.red(), "❌ Denied", reason)` (`Commands/suggestions.py:185-189`).

##### `suggest consider` — `Commands/suggestions.py:191-206`

- Name/usage: `suggest consider <id> [reason]` (`Commands/suggestions.py:191-196`). Parameters are the same (`Commands/suggestions.py:194`).
- Permissions: `@kumiho_check("owner")` (`Commands/suggestions.py:192`). Cooldown: none.
- Flow: `_update_status(..., "considered", Color.blue(), "🔵 In Consideration", reason)` (`Commands/suggestions.py:197-206`).

#### View / listener / error paths / risks

- View: `SuggestionSetupView(self.bot)` is imported lazily from inside `Commands.administration.setup`; it is sent only in the `manage_guild` branch (`Commands/suggestions.py:40-47`).
- Listener: none; vote counting is not done in this file, only the 👍/👎 reactions are added (`Commands/suggestions.py:83-86`).
- Error paths: if there is no configured channel row (`Commands/suggestions.py:52-56`) or the channel cannot be found (`Commands/suggestions.py:59-61`), an error is returned without recording the suggestion. On a card send/reaction error there is a log + error message (`Commands/suggestions.py:87-89`). In `_update_status`, if there is no suggestion (`Commands/suggestions.py:128-130`), no channel (`Commands/suggestions.py:132-136`) or the message cannot be fetched (`Commands/suggestions.py:138-141`), it returns.
- Risk 1 — identity read-back race: after the insert, the identity is taken with the “same guild+author, latest row” query (`Commands/suggestions.py:63-72`); two simultaneous submissions by the same author can take each other's identity. The alternative `lastrowid` is not used in this file.
- Risk 2 — DB record before the Discord send: the row is inserted as `pending` (`Commands/suggestions.py:63-66`); if the send fails, the row remains without a `message_id` and an error is returned to the user (`Commands/suggestions.py:87-89`); there is no cleanup.
- Risk 3 — status update before the message edit: `_update_status` first updates the DB (`Commands/suggestions.py:143`), then does `msg.edit` (`Commands/suggestions.py:162`); if the edit fails, the DB and the message diverge. Also, the status transition is not restricted; there is no previous-status check in the file (`Commands/suggestions.py:128-143`).
- Risk 4 — `message_id` can be None: `_update_status` fetches the message with `int(sg["message_id"])` (`Commands/suggestions.py:139`); for the record in Risk 2 this conversion produces an error and the general `except Exception` reflects it to the user as “mesaj bulunamadı” (`Commands/suggestions.py:138-141`).
- Risk 5 — permission inconsistency: while the setup view opens with `manage_guild` (`Commands/suggestions.py:40`), the channel and review commands use an owner check (`Commands/suggestions.py:103`, `Commands/suggestions.py:168`, `Commands/suggestions.py:180`, `Commands/suggestions.py:192`).
- Risk 6 — lack of validation: there is no suggestion-text length, `reason` length or whitespace check in this file (`Commands/suggestions.py:35`, `Commands/suggestions.py:170`). Notification (a DM to the suggestion owner) is not sent in this file (`Commands/suggestions.py:162-165`).

#### `setup(bot)` — `Commands/suggestions.py:209-210`

- Calls `await bot.add_cog(Suggestions(bot))` (`Commands/suggestions.py:209-210`).

---

### Commands/forums.py

#### Overview

- The file header defines prefix commands for forum management (`Commands/forums.py:12-14`); there is no additional explanation like `<style>` (`Commands/forums.py:1-7`).
- `Forums` is a subclass of `commands.Cog`; at class and instance level there are `category = "Yönetim ve Ayarlar"`, `category_emoji = "⚙️"` (`Commands/forums.py:9-19`).
- There is no storage; all three commands rely on Discord API calls (`Commands/forums.py:34-99`). No cooldown is defined in any command (`Commands/forums.py:22-36`).
- Imports: `logging`, `discord`, `commands`, and only `kumiho_check` from `core.checks` (`Commands/forums.py:1-7`). The `log` logger is created and used in error paths (`Commands/forums.py:7`, `Commands/forums.py:53`, `Commands/forums.py:76`, `Commands/forums.py:98`).

#### Classes and functions

| Function | Line | Who calls it? | Return |
|---|---|---|---|
| `Forums.__init__(bot)` | `Commands/forums.py:16-19` | `setup()` (`Commands/forums.py:101-102`) | `None` |
| `Forums.forum_group(ctx)` | `Commands/forums.py:22-32` | User: the `forum` group | `None` (sends a message) |
| `Forums.forum_olustur(ctx, *, isim)` | `Commands/forums.py:34-54` | User: `forum_olustur` | `None` (sends a message) |
| `Forums.forum_mesaj(ctx, forum, baslik, *, icerik)` | `Commands/forums.py:56-77` | User: `forum_mesaj` | `None` (sends a message) |
| `Forums.forum_sil(ctx, forum)` | `Commands/forums.py:79-99` | User: `forum_sil` | `None` (sends a message) |
| `setup(bot)` | `Commands/forums.py:101-102` | Bot extension loader | `None` (awaitable function) |

##### `Forums.__init__` — `Commands/forums.py:16-19`

- The only parameter is `bot` (there is no type declaration); it assigns the category/emoji and `self.bot` (`Commands/forums.py:16-19`).

##### `forum_group(ctx)` — `Commands/forums.py:22-32`

- Parameter: `ctx: commands.Context` (`Commands/forums.py:24`). The return is not explicit.
- Flow: `ForumSetupView` is imported lazily from inside `Commands.administration.setup` (`Commands/forums.py:26`); the forum-system description embed is sent with this view (`Commands/forums.py:27-32`).

##### `forum_olustur(ctx, *, isim)` — `Commands/forums.py:34-54`

- Parameters: `ctx` (untyped) and keyword-only `isim: str` (`Commands/forums.py:36`). The return is not explicit.
- Flow: calls `ctx.guild.create_forum_channel(name=isim)`; writes `forum_channel.mention` in the success embed (`Commands/forums.py:43-49`).
- Error paths: `discord.Forbidden` is handled with a separate message (`Commands/forums.py:50-51`); a general `Exception` is logged and a general error message is sent (`Commands/forums.py:52-54`).

##### `forum_mesaj(ctx, forum, baslik, *, icerik)` — `Commands/forums.py:56-77`

- Parameters: `forum: discord.ForumChannel`, `baslik: str`, keyword-only `icerik: str` (`Commands/forums.py:58`). The return is not explicit.
- Flow: calls `forum.create_thread(name=baslik, content=icerik)`; uses `thread_with_message.thread.mention` from the return value in the success embed (`Commands/forums.py:65-72`).
- Error paths: `Forbidden` (`Commands/forums.py:73-74`) and a general `Exception` with a logged general error (`Commands/forums.py:75-77`).

##### `forum_sil(ctx, forum)` — `Commands/forums.py:79-99`

- Parameter: `forum: discord.ForumChannel` (`Commands/forums.py:81`). The return is not explicit.
- Flow: calls `await forum.delete()`; writes `forum.name` in the success embed (`Commands/forums.py:88-94`).
- Error paths: `Forbidden` (`Commands/forums.py:95-96`) and a general `Exception` with a logged general error (`Commands/forums.py:97-99`).

#### Commands

##### `forum` (group) — `Commands/forums.py:22-32`

- Name/usage: the group name is `forum`; a call without a subcommand runs the group callback (`Commands/forums.py:22-25`). Usage: `{prefix}forum`.
- Parameter: only `ctx` (`Commands/forums.py:24`).
- Permissions: `@kumiho_check("owner")` (`Commands/forums.py:23`). Cooldown: none (`Commands/forums.py:22-24`).
- Flow: the setup embed + `ForumSetupView(self.bot)` are sent (`Commands/forums.py:26-32`). DB: none.

##### `forum_olustur` — `Commands/forums.py:34-54`

- Name/usage: `forum_olustur`, aliases `forumkur`, `createforum` (`Commands/forums.py:34-40`). Usage: `{prefix}forum_olustur <name>`.
- Parameters: `isim: str`, keyword-only (`Commands/forums.py:36`); there is no missing/empty-name check inside the file, the requirement comes from the command signature (`Commands/forums.py:36`).
- Permissions: `@kumiho_check("owner")` (`Commands/forums.py:35`); the docstring also says “Server Owner or Administrator” (`Commands/forums.py:40`) — this text and the decorator argument come from different layers and the exact equivalent of `kumiho_check("owner")` is not defined in this file.
- Cooldown: none (`Commands/forums.py:34-36`). DB: none.
- Flow/error: `create_forum_channel` → success embed (`Commands/forums.py:43-49`); `Forbidden` message (`Commands/forums.py:50-51`); general error log+message (`Commands/forums.py:52-54`).

##### `forum_mesaj` — `Commands/forums.py:56-77`

- Name/usage: `forum_mesaj`, aliases `forum_post`, `forumpost` (`Commands/forums.py:56-62`). Usage: `{prefix}forum_mesaj <#forum-channel> "Title" <Content>`.
- Parameters: `forum: discord.ForumChannel`, `baslik: str`, `icerik: str` (keyword-only) (`Commands/forums.py:58`).
- Permissions: `@kumiho_check("owner")` (`Commands/forums.py:57`); the docstring says “Server Owner or Administrator” (`Commands/forums.py:62`). Cooldown: none. DB: none.
- Flow: `create_thread(name=baslik, content=icerik)` → success embed with the thread mention (`Commands/forums.py:65-72`). Errors: `Forbidden` (`Commands/forums.py:73-74`), general `Exception` (`Commands/forums.py:75-77`).

##### `forum_sil` — `Commands/forums.py:79-99`

- Name/usage: `forum_sil`, aliases `forumkapat`, `deleteforum` (`Commands/forums.py:79-85`). Usage: `{prefix}forum_sil <#forum-channel>`.
- Parameter: `forum: discord.ForumChannel` (`Commands/forums.py:81`).
- Permissions: `@kumiho_check("owner")` (`Commands/forums.py:80`); the docstring says “Server Owner or Administrator” (`Commands/forums.py:85`). Cooldown: none. DB: none.
- Flow: `forum.delete()` → confirmation embed with the name (`Commands/forums.py:88-94`). Errors: `Forbidden` (`Commands/forums.py:95-96`), general `Exception` (`Commands/forums.py:97-99`).

#### View / listener / error paths / risks

- View: no View class is defined in this file; `ForumSetupView(self.bot)` is imported from an external module and sent (`Commands/forums.py:26-32`).
- Listener: none (`Commands/forums.py:9-102`).
- Error paths follow the common pattern: first the attribute message for `discord.Forbidden`, then for a general `Exception` a `log.error` + a general error message (`Commands/forums.py:50-54`, `Commands/forums.py:73-77`, `Commands/forums.py:95-99`). Argument conversion errors (e.g. if the forum channel cannot be found) are not caught in this file.
- Risk 1 — deletion without confirmation and irreversible: `forum_sil` calls `await forum.delete()` without asking for confirmation (`Commands/forums.py:88`).
- Risk 2 — guild assumption: `forum_olustur` uses `ctx.guild.create_forum_channel(...)` directly; there is no guild check (`Commands/forums.py:43`).
- Risk 3 — lack of input validation: there is no length/emptiness check for the name, title, and content; errors are left to the Discord API or the general `except` path (`Commands/forums.py:36`, `Commands/forums.py:58`, `Commands/forums.py:52-54`).
- Risk 4 — docstring/decorator mismatch: while the docstring of the three commands says "Server Owner or Administrator", the decorator specifies only `@kumiho_check("owner")` (`Commands/forums.py:35-40`, `Commands/forums.py:57-62`, `Commands/forums.py:80-85`).

#### `setup(bot)` — `Commands/forums.py:101-102`

- Calls `await bot.add_cog(Forums(bot))` (`Commands/forums.py:101-102`).

---

### Cross-cutting notes

- In all three files the primary permission gate is the `@kumiho_check("owner")` decorator: in giveaways for four commands (`Commands/giveaways.py:130`, `Commands/giveaways.py:142`, `Commands/giveaways.py:198`, `Commands/giveaways.py:221`), in suggestions for four subcommands (`Commands/suggestions.py:103`, `Commands/suggestions.py:168`, `Commands/suggestions.py:180`, `Commands/suggestions.py:192`), and in all of the forums (`Commands/forums.py:23`, `Commands/forums.py:35`, `Commands/forums.py:57`, `Commands/forums.py:80`); the exceptions are `giveaway list` (`Commands/giveaways.py:265-266`) and the main `suggest` callback (`Commands/suggestions.py:33-35`).
- The only cooldown is on `suggest`: 1 per 5 seconds per user (`Commands/suggestions.py:34`); the other 13 commands in these files have no cooldown line.
- Setup Views are imported lazily in all three files: `GiveawaySetupView` (`Commands/giveaways.py:133`), `SuggestionSetupView` (`Commands/suggestions.py:41`), `ForumSetupView` (`Commands/forums.py:26`).
- The data layers differ: giveaways use a JSON file (`Commands/giveaways.py:24`), suggestions use SQLite tables (`Commands/suggestions.py:63-66`, `Commands/suggestions.py:111-114`), forums write no persistent data (`Commands/forums.py:34-99`).

---

## Section 10 — AutoMod and General Utilities (`Commands/automod.py`, `Commands/utils.py`)

> Scope note: This section was written only from the code in the `Commands/automod.py` (369 lines) and `Commands/utils.py`
> (319 lines) files. Behaviors outside these two files
> (e.g. the full meaning of the internal `core.checks.kumiho_check` check, the internal implementation of `core.utils.json_load/json_save`,
> the `Commands.administration.setup.AutoModSetupView` view) cannot be
> **verified from these files**; in the relevant places this is explicitly marked as "bu dosyada tanımlı değil".
> The code has not been changed.

---

### 1. Purpose of the files and architectural summary

#### 1.1 `Commands/automod.py` — server-based automatic moderation

- The file header summarizes its purpose as: "Sunucu bazlı otomatik moderasyon: antilink,
  antispam, antiprofanity" (`Commands/automod.py:5`).
- Persistent configuration is kept not in SQL but in the `Data/automod.json` file
  (`Commands/automod.py:7-8`); the fixed path is defined as `DB_FILE = Path("Data/automod.json")`
  (`Commands/automod.py:26`).
- Spam history is not persistent; it is kept in the in-memory `self.spam_history` dictionary and
  is reset when the bot restarts (`Commands/automod.py:9`, `Commands/automod.py:48`).
- The architecture consists of a single Discord.py Cog class: `AutoMod(commands.Cog)`
  (`Commands/automod.py:37`). The Cog applies four filters in order with an `on_message` listener
  (antispam → antilink → antiprofanity → antizalgo)
  (`Commands/automod.py:95-221`).
- The configuration commands (the `automod` command group and its subcommands) are defined in the same Cog
  (`Commands/automod.py:225-365`); invoking `automod` itself
  shows the setup view (`AutoModSetupView`) (`Commands/automod.py:229-235`).
- The registration (extension loading) function `setup(bot)` adds the Cog
  (`Commands/automod.py:368-369`).

#### 1.2 `Commands/utils.py` — general information/utility commands

- Single Cog: `Utils(commands.Cog)` (`Commands/utils.py:25`), its category is "Genel Araçlar",
  its emoji is 🔧 (`Commands/utils.py:26-27`, also reassigned inside `__init__`:
  `Commands/utils.py:33-34`).
- It contains six commands: `ping` (`Commands/utils.py:39-51`), `owners`
  (`Commands/utils.py:53-65`), `banner` (`Commands/utils.py:67-84`), `avatar`
  (`Commands/utils.py:86-109`), `about` (`Commands/utils.py:111-224`), and `userinfo`
  (`Commands/utils.py:226-298`).
- It does not use a database; its only external configuration source is the
  `OWNER_ID` environment variable, read when the module is loaded (`Commands/utils.py:15-17`).
- The Cog-specific error handler `cog_command_error` covers all command errors
  (`Commands/utils.py:300-315`).
- The registration function `setup(bot)` adds the Cog (`Commands/utils.py:318-319`).

#### 1.3 Common patterns

- Both files use `from __future__ import annotations`
  (`Commands/automod.py:1`, `Commands/utils.py:1`) and define their own module logger:
  `log = logging.getLogger(__name__)` (`Commands/automod.py:24`, `Commands/utils.py:13`).
- In `automod.py` the logger is only defined and is never used in this file
  (`Commands/automod.py:24`); in `utils.py` it is used inside `about` and `cog_command_error`
  (`Commands/utils.py:189`, `Commands/utils.py:314`).

---

### 2. `Commands/automod.py` — detailed review

#### 2.1 Module-level constants and helper function

| Item | Line | Description |
|---|---|---|
| `DB_FILE` | `Commands/automod.py:26` | `Path("Data/automod.json")` — the JSON path for all settings |
| `_DEFAULT` | `Commands/automod.py:27` | Default schema lambda: returns the `antilink`, `antispam`, `antiprofanity`, `whitelist`, `log_channels`, `ignored_roles` keys with empty dictionaries |
| `_load()` | `Commands/automod.py:30-34` | Reads the JSON and fills in missing keys |

- `_load()` takes no parameters and returns a `dict` (`Commands/automod.py:30`). First it
  reads the file with `json_load(DB_FILE)` (`Commands/automod.py:31`), then
  adds any missing of the `("antilink", "antispam", "antiprofanity", "antizalgo", "whitelist", "log_channels",
  "ignored_roles")` keys with `setdefault(key, {})`
  (`Commands/automod.py:32-33`).
- Important inconsistency: the `_DEFAULT` lambda has no `antizalgo`
  (`Commands/automod.py:27`) but `_load()` adds this key
  (`Commands/automod.py:32`). Also, `_DEFAULT` is **never called** anywhere in this file
  (outside the line where it is defined it has no references) — i.e. it is a candidate for dead/non-functional code.
- Imports: `kumiho_check` and `kumiho_app_check` are taken from `core.checks`
  (`Commands/automod.py:12`); however, only `kumiho_check` is used in the file,
  and there is no reference to `kumiho_app_check`. `json_load`/`json_save` are from `core.utils`
  (`Commands/automod.py:22`). The internal behavior of these two helper functions (e.g. what they
  return if the file does not exist, whether writing is atomic) **cannot be verified from this file**.

#### 2.2 The `AutoMod` class — fields and setup

- Class attributes: `category = "Moderasyon"`, `category_emoji = "🛡️"`
  (`Commands/automod.py:38-39`); the class docstring is a single English line
  (`Commands/automod.py:40-42`).
- `__init__(self, bot: commands.Bot) -> None` (`Commands/automod.py:44`):
  - Reassigns the `category`/`category_emoji` class attributes as instance attributes
    (`Commands/automod.py:45-46`).
  - Stores `self.bot = bot` (`Commands/automod.py:47`).
  - `self.spam_history: dict[str, dict[str, list[float]]]` — server id → user id →
    message timestamps (float) (`Commands/automod.py:48`).
  - `self.invite_regex` — Discord invite patterns
    (`discord.gg`, `discord.com/invite`, `discordapp.com/invite`) + `IGNORECASE`
    (`Commands/automod.py:50-53`).
  - `self.link_regex` — the `https?://<host>.<tld≥2>` pattern + `IGNORECASE`
    (`Commands/automod.py:54-56`).
  - `self.bad_words` — a fixed 7-item English list:
    `fuck, shit, bitch, bastard, asshole, cunt, dick` (`Commands/automod.py:57-59`).
- In `__init__` there is no preparation other than compiling each pattern and the fixed list; no DB
  read is done here (reading is done on every message with `_load()`,
  `Commands/automod.py:103`).

#### 2.3 Lifecycle: `cog_load` / `cog_unload` / cleanup task

- `cog_load` (`Commands/automod.py:61-62`): starts the `cleanup_spam_history` task.
- `cog_unload` (`Commands/automod.py:64-65`): cancels the same task.
- `cleanup_spam_history` (`Commands/automod.py:67-76`):
  - Runs every 5 minutes with `@tasks.loop(minutes=5)` (`Commands/automod.py:67`).
  - Takes `now = time.time()` (`Commands/automod.py:69`).
  - For each server/user, filters out timestamps older than 4 seconds
    (`Commands/automod.py:72`), deletes emptied user records
    (`Commands/automod.py:73-74`), then deletes emptied server records
    (`Commands/automod.py:75-76`).
  - Parameters/return: a parameterless coroutine that returns no value
    (`Commands/automod.py:68`). Caller: only the `tasks.loop` scheduler and
    `cog_load` (`Commands/automod.py:62`).

#### 2.4 The `on_message_edit` listener

- Registered with `@commands.Cog.listener()` (`Commands/automod.py:78`).
- Signature: `on_message_edit(self, before, after)` (`Commands/automod.py:79`).
- Flow: if the content has not changed (`before.content == after.content`) it returns early
  (`Commands/automod.py:80-81`); if it has changed, to run the same filter chain on the edited message
  it calls `await self.on_message(after)`
  (`Commands/automod.py:82`). That is, an edit is also filtered like a new message; the antispam
  counter also operates on edits (see §2.6).

#### 2.5 `_send_log` — moderation log channel

- Signature: `_send_log(self, guild, data, embed)` (`Commands/automod.py:84`).
- Flow: converts `guild.id` to a string (`Commands/automod.py:85`); `data["log_channels"]`
  if it contains this server, reads the channel id (`Commands/automod.py:86-87`),
  resolves the channel **from the cache** with `guild.get_channel(int(channel_id))`
  (`Commands/automod.py:88`), and if found sends the embed (`Commands/automod.py:91`).
- Sending errors are swallowed (`except Exception: pass`,
  `Commands/automod.py:90-93`). If the channel cannot be found, it also silently does nothing
  (`Commands/automod.py:89`).
- There is no command in this file that **writes** `log_channels`; it is only read
  (`Commands/automod.py:86-87`). The setting may be written from elsewhere (e.g. the setup view)
  — this cannot be verified from this file.

#### 2.6 `on_message` — the main filter chain

Signature: `on_message(self, message: discord.Message) -> None`
(`Commands/automod.py:96`), `@commands.Cog.listener()`
(`Commands/automod.py:95`). Callers: the Discord event system and
`on_message_edit` (`Commands/automod.py:82`).

**Common preliminary steps:**

1. Early return if the author is a bot or it is a DM (no `message.guild`)
   (`Commands/automod.py:97-98`).
2. An author with the `manage_messages` permission (staff) is exempted
   (`Commands/automod.py:100-101`).
3. On every message, the JSON is re-read with `_load()` (`Commands/automod.py:103`);
   `g_id`/`u_id` are converted to string ids (`Commands/automod.py:104-105`).
4. `ignored_roles` check: if an ignored role defined for the server matches one of the author's
   roles, the message is skipped entirely (`Commands/automod.py:107-111`).
   There is no command in this file that writes `ignored_roles` (it is only read).

**1) Antispam** (`Commands/automod.py:113-143`):

- Runs if `data["antispam"].get(g_id, False)` is enabled (`Commands/automod.py:114`).
- The timestamp is added and entries older than 4 seconds are pruned
  (`Commands/automod.py:115-120`).
- If the counter is ≥ 5: the message is deleted (`Commands/automod.py:122-125`),
  the author gets a 10-minute timeout (`Commands/automod.py:127-129`), a warning message is posted
  to the channel (`Commands/automod.py:130-132`), and a log embed is sent with `_send_log`
  (`Commands/automod.py:133-138`).
- Fallback path if the timeout/sending block errors: a "please stop spamming!"
  message is posted to the channel (`Commands/automod.py:139-142`).
- In every case, the chain is terminated with `return` (`Commands/automod.py:143`).
- Note: the history is not cleared after triggering; since the counter will still be ≥5 on
  subsequent messages, deletion+timeout is retried on every message (until the 4-second window empties).

**2) Antilink** (`Commands/automod.py:145-180`):

- If enabled, `link_regex` or `invite_regex` is searched for in the content (`Commands/automod.py:146-148`).
- The whitelist logic works only for **normal links**: if the invite pattern has matched,
  the whitelist is never evaluated (`Commands/automod.py:150-151`); if it has not matched, the domain part of the first
  link match (`http(s)://` stripped, up to `/`, lowercased)
  is extracted (`Commands/automod.py:152-160`) and if one of the whitelist entries appears in the domain
  as a **substring**, the message is exempt
  (`Commands/automod.py:161-164`). That is, the matching is substring matching, not full-domain matching.
- If not exempt: the message is deleted, a warning visible for 5 seconds is posted
  (`Commands/automod.py:167-171`), the log embed (including the content) is sent
  (`Commands/automod.py:172-177`).
- The whole block is inside `try/except Exception: pass`; even if an error occurs, `return` runs
  (`Commands/automod.py:166-180`).

**3) Antiprofanity** (`Commands/automod.py:182-202`):

- If enabled, the content is lowercased and a "clean" version is produced by deleting `[\W_]+`
  (`Commands/automod.py:184-185`).
- The first matching word from the `bad_words` list is searched for (as a substring in the clean content)
  (`Commands/automod.py:186`); if found, deletion + a 5-second warning + a log embed
  (including the caught word) (`Commands/automod.py:188-199`) and `return`
  (`Commands/automod.py:202`).
- Because characters other than letters/digits are completely removed (e.g. `f.u.c.k` → `fuck`),
  spaced/separated spellings are also caught; conversely, innocent substrings can also match
  (see Risks).

**4) Antizalgo** (`Commands/automod.py:204-221`):

- If `data.get("antizalgo", {}).get(g_id, False)` is enabled, 4+ consecutive combining
  diacritic characters (`[\u0300-\u036f]{4,}`) are searched for (`Commands/automod.py:205-206`).
- If found, deletion + warning + log (`Commands/automod.py:208-218`) and `return`
  (`Commands/automod.py:221`).

The chain order is fixed: if antispam triggers, antilink/profanity is not tried, etc.
(each branch ends with its own `return`: `Commands/automod.py:143`, `:180`, `:202`, `:221`).

#### 2.7 Commands (the `automod` group and its subcommands)

All commands are protected with `@kumiho_check("owner")`
(`Commands/automod.py:226`, `:249`, `:264`, `:279`, `:294`, `:309`, `:321`, `:345`).
Although the permission is written in the command docstrings as "Server Owner or Administrator"
(`Commands/automod.py:228`, `:256`), the decorator argument is only `"owner"`;
the full logic of `kumiho_check("owner")` is in `core/checks.py` and **cannot be verified from these files**.
None of them have a cooldown or an alias.

##### `automod_group` — the main group (`Commands/automod.py:225-235`)

- `@commands.group(name="automod", invoke_without_command=True)`
  (`Commands/automod.py:225`): invoking it without a subcommand runs this.
- Caller: the user invoking the command. Parameter: only `ctx`.
- Flow: from `Commands.administration.setup` takes `AutoModSetupView` via a **function-local
  import** (`Commands/automod.py:229`), and replies with the setup embed + this view
  (`Commands/automod.py:230-235`). The view itself is defined outside this file.

##### `_toggle(ctx, key, action)` — shared helper (`Commands/automod.py:237-246`)

- Not a command; it is called by the four `automod <module>` commands below.
- Parameters: `ctx`, the JSON key (`key`), user input (`action`).
- Flow: if `action` is not `enable`/`disable`, it returns the usage embed
  (`Commands/automod.py:238-239`); otherwise `_load()` → `data[key][guild_id] = state`
  → `json_save(DB_FILE, data)` (`Commands/automod.py:240-243`), then sends an embed reporting the "Aktif"/"Devre
  Dışı" status (`Commands/automod.py:244-246`).
- `ctx.guild` is assumed (`Commands/automod.py:242`); if called from a DM it
  raises `AttributeError` (there is no guard).

##### Subcommands: antilink / antispam / antiprofanity / antizalgo

| Command | Line | `_toggle` key | Parameter |
|---|---|---|---|
| `automod antilink [action]` (`automod_antilink`) | `Commands/automod.py:248-261` | `"antilink"` (`:261`) | `action: str = None` |
| `automod antispam [action]` (`automod_antispam`) | `Commands/automod.py:263-276` | `"antispam"` (`:276`) | `action: str = None` |
| `automod antiprofanity [action]` (`automod_antiprofanity`) | `Commands/automod.py:278-291` | `"antiprofanity"` (`:291`) | `action: str = None` |
| `automod antizalgo [action]` (`automod_antizalgo`) | `Commands/automod.py:293-306` | `"antizalgo"` (`:306`) | `action: str = None` |

Common flow (the same in all four): if there is no `action`, the usage embed
(`Commands/automod.py:259-260` etc.), otherwise a `_toggle(...)` call
(`Commands/automod.py:261` etc.). Usage: `{prefix}automod antilink enable`
(`Commands/automod.py:255`, `:257`).

##### `whitelist_group` — subgroup (`Commands/automod.py:308-318`)

- `@automod_group.group(name="whitelist", invoke_without_command=True)`
  (`Commands/automod.py:308`).
- Invoking it without a subcommand sends the usage embed (`Commands/automod.py:318`);
  the example domain `google.com` is given (`Commands/automod.py:318`).

##### `whitelist_add` (`Commands/automod.py:320-342`)

- Command: `automod whitelist add [domain]` (`Commands/automod.py:320-322`).
- Flow: if there is no domain, the usage embed (`Commands/automod.py:331-332`); otherwise
  lowercasing + trimming is applied (`Commands/automod.py:335`), the server list is
  opened with `setdefault` (`Commands/automod.py:336`), if absent it is added and `json_save`
  (`Commands/automod.py:338-340`), if present a "Zaten Mevcut" error
  (`Commands/automod.py:341-342`).

##### `whitelist_remove` (`Commands/automod.py:344-365`)

- Command: `automod whitelist remove [domain]` (`Commands/automod.py:344-346`).
- Flow: if there is no domain, the usage embed (`Commands/automod.py:355-356`); otherwise
  lowercasing + trimming (`Commands/automod.py:359`), if present in the list it is removed + a definite
  `json_save` (`Commands/automod.py:360-363`), if absent a "Bulunamadı" error
  (`Commands/automod.py:364-365`).

#### 2.8 Data model (`Data/automod.json`)

- Schema: `{ "antilink": {guild_id: bool}, "antispam": {...}, "antiprofanity": {...},
  "antizalgo": {...}, "whitelist": {guild_id: [domain, ...]}, "log_channels":
  {guild_id: channel_id}, "ignored_roles": {guild_id: role_id} }` — the key set
  comes from `_load()` (`Commands/automod.py:32`); the default schema is from `_DEFAULT`
  (`Commands/automod.py:27`).
- Reading: once on every `on_message` (`Commands/automod.py:103`) and once on every configuration
  command (`Commands/automod.py:240`, `:333`, `:357`).
- Writing: only `_toggle` (`Commands/automod.py:243`), `whitelist_add`
  (`Commands/automod.py:339`), and `whitelist_remove` (`Commands/automod.py:362`)
  call `json_save(DB_FILE, data)`. The entire file is rewritten every time.
- `log_channels` and `ignored_roles` are never written in this file (see §2.5, §2.6);
  their values are only read by `_send_log` (`Commands/automod.py:86-87`) and `on_message`
  (`Commands/automod.py:108-110`).

#### 2.9 `automod.py` — data flow summary

```
Discord message ──► on_message (staff/bot/DM exemption)
                  │
                  ├─ ignored_roles? ──yes──► stop
                  ├─ antispam? (≥5 in 4 s) ──► delete + 10min timeout + log → stop
                  ├─ antilink? (+whitelist substring check) ──► delete + log → stop
                  ├─ antiprofanity? ──► delete + log → stop
                  └─ antizalgo? ──► delete + log → stop
on_message_edit ──┘ (if content changed, reruns the same chain)
```

---

### 3. `Commands/utils.py` — detailed review

#### 3.1 Module level

- `_OWNER_IDS` (`Commands/utils.py:15-17`): the `OWNER_ID` environment variable is
  split on commas and stripped when the module is loaded; IDs are kept as **strings**, and conversion to `int`
  is done only inside the `owners` command (`Commands/utils.py:61`). If the environment variable
  changes at runtime, the list is not updated (it is fixed at module load).
- `_KUMIHO_BANNER` (`Commands/utils.py:19-22`): a fixed CDN banner URL; used as an image in the `ping`
  embed (`Commands/utils.py:50`).
- Imports: `discord`, `psutil`, `asyncio`, `json`, `platform`, `os`, `time`
  (`Commands/utils.py:2-11`). `json` (`Commands/utils.py:10`) is not used in the file.

#### 3.2 The `Utils` class and `__init__`

- `__init__(self, bot)` (`Commands/utils.py:32`): `category`/`category_emoji`
  are reassigned (`Commands/utils.py:33-34`), `self.bot = bot`
  (`Commands/utils.py:35`), `self.bot_start_time = time.time()` — this is the start of the uptime calculation in the `about` command
  (`Commands/utils.py:36`,
  `Commands/utils.py:116`).
- There are no type hints (no annotations on the parameters; `Commands/utils.py:32`).

#### 3.3 `ping` (`Commands/utils.py:39-51`)

- `@commands.command()` (`Commands/utils.py:39`), no alias.
- Cooldown: `@commands.cooldown(1, 5.0, commands.BucketType.user)` — 1 per 5 seconds per user
  (`Commands/utils.py:40`).
- Flow: writes the `round(self.bot.latency * 1000)` ms latency to the embed
  (`Commands/utils.py:45-49`), adds the banner image (`Commands/utils.py:50`),
  sends it (`Commands/utils.py:51`).

#### 3.4 `owners` (`Commands/utils.py:53-65`)

- Command name `owners`, alias `["owner"]` (`Commands/utils.py:53`).
- Cooldown: 1/5 sec, per user (`Commands/utils.py:54`).
- Flow: for each ID in `_OWNER_IDS`, fetches the user **from the cache** with `ctx.bot.get_user(int(user_id))`
  (`Commands/utils.py:60-62`); if not found,
  `Unknown User (<id>)` is written (`Commands/utils.py:62`). If the list is empty,
  "No owners found." (`Commands/utils.py:63-64`); otherwise a comma-separated list of names is
  sent (`Commands/utils.py:65`).
- Note: `get_user` fetches only users in the bot's cache; it does not fetch —
  an owner who has never been on the same server as the bot appears as "Unknown User" (there is no fetch in the code,
  `Commands/utils.py:61`).

#### 3.5 `banner` (`Commands/utils.py:67-84`)

- `@commands.command()` (`Commands/utils.py:67`), no alias.
- Cooldown: 1/5 sec per user (`Commands/utils.py:68`).
- Parameter: `member: discord.Member = None` (`Commands/utils.py:69`);
  if not given, `ctx.author` is used (`Commands/utils.py:71`).
- Flow: fetches the full user with `await self.bot.fetch_user(member.id)`
  (`Commands/utils.py:72`) — this is an API call and there is no `try/except` around it.
  If `user.banner` exists, the format (animated: `gif`, otherwise `png`) is selected and the link + image are put in the embed
  (`Commands/utils.py:73-82`); otherwise "No banner found."
  (`Commands/utils.py:83-84`).

#### 3.6 `avatar` (`Commands/utils.py:86-109`)

- Command name `avatar`, aliases `["pfp", "profile picture"]`
  (`Commands/utils.py:86-88`). The spaced alias `profile picture` normally does not match
  Discord.py's single-token command parsing (the alias is only stored internally;
  since the invocation form still contains a space, it is not expected to trigger).
- Cooldown: 1/5 sec per user (`Commands/utils.py:89`).
- Parameter: `member: discord.Member = None` → defaults to the author
  (`Commands/utils.py:90`, `:92`).
- Flow: `member.display_avatar` (the displayed avatar, including the server avatar) and `member.avatar`
  (global) are taken (`Commands/utils.py:94-95`); the global URL is the same as the displayed one if there is no avatar
  (`Commands/utils.py:101`); both links and the **displayed** avatar
  image are put in the embed (`Commands/utils.py:97-109`).

#### 3.7 `about` (`Commands/utils.py:111-224`)

- Command name `about`, aliases `["botinfo", "stats"]` (`Commands/utils.py:111`).
- Cooldown: 1/5 sec per user (`Commands/utils.py:112`).
- It takes no parameters (`Commands/utils.py:113`).
- Flow:
  1. Uptime: `time.time() - self.bot_start_time` seconds are divided into days/hours/min/sec
     (`Commands/utils.py:116-121`).
  2. Process statistics (PM2 applications): all processes are scanned with `psutil.process_iter(['cmdline'])`
     (`Commands/utils.py:124-131`); in the command line,
     `main.py`+`python` → "Kumiho-Bot", `uvicorn`+`main:app` → "Kumiho-API",
     `processcontainerfork`+`node` or `vite` → "Kumiho-Dashboard" are mapped
     (`Commands/utils.py:140-145`). In the first pass, `cpu_percent(interval=None)` +
     RSS MB are collected (`Commands/utils.py:150-153`).
  3. After `await asyncio.sleep(0.5)`, a **second full scan** is done
     (`Commands/utils.py:158-181`); this time the CPU value is not collected but **overwritten**
     (`Commands/utils.py:177-179`) — the total from the first pass is discarded.
  4. Lines are joined in the form `• **İsim**: \`%x.x\` CPU | \`%y.y\` MB RAM`
     (`Commands/utils.py:183-187`).
  5. If any error occurs it is logged and the statistics field is left empty
     (`Commands/utils.py:188-190`).
  6. Embed fields: library version (`Commands/utils.py:197-199`), Python version
     (`:200-202`), OS (`:203`), PM2 statistic or, if absent, the host CPU/RAM percentage
     fallback (`:205-209`), uptime (`:210`), server count (`:211-213`), total
     member count (`:214-218`), ping (`:219-223`), bot avatar thumbnail
     (`:196`), sending (`:224`).

#### 3.8 `userinfo` (`Commands/utils.py:226-298`)

- Command name `userinfo`, aliases `["ui", "whois"]` (`Commands/utils.py:226`).
- Cooldown: 1/5 sec per user (`Commands/utils.py:227`).
- Parameter: `member: discord.Member = None` → defaults to the author
  (`Commands/utils.py:228`, `:230`).
- Flow:
  - Avatar URL, name, ID (`Commands/utils.py:232-234`).
  - Status emoji dictionary (`online/idle/dnd/offline`) and `member.status`
    matching (`Commands/utils.py:236-243`); unknown status is assumed offline.
  - Activity name (`member.activity.name` or "None") is added to the status
    (`Commands/utils.py:244-245`).
  - Account creation and server join times are printed using the Discord time format
    (`<t:...:F>` + `<t:...:R>`); if there is no `joined_at`, "N/A"
    (`Commands/utils.py:247-252`).
  - Key permissions: `administrator, manage_guild, manage_roles, manage_channels,
    kick_members, ban_members` are checked and converted to a tag list
    (`Commands/utils.py:254-267`); if none are present, "Standard Member".
  - Roles: `reversed(member.roles[1:])` — `@everyone` ([0]) is skipped, mention list in reverse order
    (`Commands/utils.py:269-270`).
  - Color: if the member color is 0, blurple (`Commands/utils.py:272`).
  - Embed fields and sending (`Commands/utils.py:274-298`).

#### 3.9 `cog_command_error` (`Commands/utils.py:300-315`)

- Signature: `cog_command_error(self, ctx, error)` (`Commands/utils.py:300`); Discord.py
  routes this Cog's command errors here.
- Branches:
  - `MissingPermissions` → "You do not have permission to use this command."
    (`Commands/utils.py:302-304`).
  - `BotMissingPermissions` → "I do not have permission to do that."
    (`Commands/utils.py:305-307`).
  - `CommandOnCooldown` → message with the remaining time (`error.retry_after`, 1 decimal)
    (`Commands/utils.py:308-312`).
  - Everything else: the full traceback is logged with `log.exception(...)` and a generic
    error message is sent to the user (`Commands/utils.py:314-315`).
- The commands in this file have no permission-check decorator; in practice the first two branches in this Cog
  only run if another decorator/discord-side check produces them.

#### 3.10 `utils.py` — data flow summary

- There is no persistent data. Input sources: Discord context (`ctx`, `member`),
  `bot.latency` (`Commands/utils.py:47`, `:221`), `bot.guilds` (`:212`, `:216`),
  `psutil` process scan (`:131`, `:160`), environment variable `_OWNER_IDS`
  (`:15-17`, `:60`). Output: embed/text messages only.

---

### 4. Command matrix

#### `automod.py`

| Command | Alias | Cooldown | Permission check | Line |
|---|---|---|---|---|
| `automod` (group) | — | — | `@kumiho_check("owner")` | `Commands/automod.py:225-226` |
| `automod antilink` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:248-249` |
| `automod antispam` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:263-264` |
| `automod antiprofanity` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:278-279` |
| `automod antizalgo` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:293-294` |
| `automod whitelist` (group) | — | — | `@kumiho_check("owner")` | `Commands/automod.py:308-309` |
| `automod whitelist add` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:320-321` |
| `automod whitelist remove` | — | — | `@kumiho_check("owner")` | `Commands/automod.py:344-345` |

#### `utils.py`

| Command | Alias | Cooldown | Permission check | Line |
|---|---|---|---|---|
| `ping` | — | 1/5 sec per user | none | `Commands/utils.py:39-40` |
| `owners` | `owner` | 1/5 sec per user | none | `Commands/utils.py:53-54` |
| `banner` | — | 1/5 sec per user | none | `Commands/utils.py:67-68` |
| `avatar` | `pfp`, `profile picture` | 1/5 sec per user | none | `Commands/utils.py:86-89` |
| `about` | `botinfo`, `stats` | 1/5 sec per user | none | `Commands/utils.py:111-112` |
| `userinfo` | `ui`, `whois` | 1/5 sec per user | none | `Commands/utils.py:226-227` |

---

### 5. Risks and known weaknesses

#### `automod.py`

1. **Disk read on every message** — `on_message` reads the JSON from disk with `_load()` on every call
   (`Commands/automod.py:103`); on busy servers this creates I/O load and latency,
   and if a write happens during the read a stale snapshot may be seen.
   `json_save` overwrites the whole file (`Commands/automod.py:243`, `:339`, `:362`);
   two concurrent settings commands can overwrite each other's change (no lock/atomic write
   exists in this file).
2. **Whitelist substring flaw** — the domain check `wd in domain` is a substring
   match (`Commands/automod.py:162`): with `google.com` whitelisted,
   domains like `evilgoogle.com` or `google.com.evil.com` are also exempt.
   Furthermore invite links can **never** be exempted via the whitelist
   (`Commands/automod.py:151`) — a design choice, but undocumented behavior.
3. **Antiprofanity false positives** — substring search over clean content
   (`Commands/automod.py:185-186`) also catches innocent
   words that contain a bad word as a substring (e.g. words containing the list word `dick`). The list is only
   7 fixed English words (`Commands/automod.py:57-59`); there is no Turkish profanity
   coverage.
4. **Spam history is not cleared after triggering** — after the threshold is exceeded, every new
   message repeats the delete+timeout loop until the 4-second window drains
   (`Commands/automod.py:121-143`); moreover an edit also increases the spam counter
   (`Commands/automod.py:82` → `:117`).
5. **`ctx.guild` assumption** — `_toggle` (`Commands/automod.py:242`) and the whitelist
   commands (`Commands/automod.py:334`, `:358`) operate on `None` in a DM context;
   in that usage they fall through with an `AttributeError` to `cog_command_error` (if present in other
   Cogs) — this file has no error handler of its own.
6. **Silent error swallowing** — all errors in the log-sending (`Commands/automod.py:92-93`), antilink
   (`:178-179`), profanity (`:200-201`) and zalgo (`:219-220`) blocks
   are swallowed with `pass`; even if the moderation action fails there is no feedback to the user,
   and no log. Antispam partially compensates for this
   (`Commands/automod.py:139-142`).
7. **Narrow link pattern** — `link_regex` only catches addresses starting with `http(s)://` and
   containing `.` + a TLD of ≥2 letters (`Commands/automod.py:54-56`);
   bare domains other than bare `discord.gg/...` (like `site.com`) are not caught.
8. **Half-written configuration schema** — `log_channels` and `ignored_roles` are only
   read; since no command in this file writes them, the settings are only meaningful if they can be written from outside (setup
   view etc.) can be written. The `_DEFAULT`'s lack of `antizalgo` and
   the fact that `_DEFAULT` is never used at all show that schema management is scattered
   (`Commands/automod.py:27`, `:32`).
9. **`_load` corrupt-JSON behavior is undefined** — the error behavior of `json_load` cannot be seen
   from this file; `_load` has no `try/except` around it
   (`Commands/automod.py:30-34`), a corrupt file may create an exception chain on every message.
10. **Spam history is reset on session loss** — by conscious design
    (`Commands/automod.py:9`) but a restart instantly forgives the spammer; since the cleanup
    task runs every 5 minutes, empty records may grow in the meantime
    (`Commands/automod.py:67-76`).

#### `utils.py`

1. **Unguarded API call in `banner`** — there is no error handling around `fetch_user`
   (`Commands/utils.py:72`); if the user cannot be found/a rate limit occurs the exception
   falls through to `cog_command_error` (`Commands/utils.py:314-315`).
2. **`owners` cache boundary** — `get_user` only hits cached users
   (`Commands/utils.py:61`); for an owner who shares no common server, "Unknown User"
   is printed. Also `_OWNER_IDS` is frozen at module load time (`Commands/utils.py:15-17`);
   changing an ID requires a restart, and a broken/empty env silently produces an empty list
   and the command says "No owners found." (`Commands/utils.py:63-64`).
3. **`about` CPU measurement flaw** — in the second scan, instead of `+=` the CPU is overwritten with `=`
   (`Commands/utils.py:179`), losing the first scan's total; moreover since the two scans
   may be different `psutil` process objects, the `cpu_percent(interval=None)`
   comparison may be inconsistent per process. RAM comes only from the first pass
   (`Commands/utils.py:151`), CPU from the second pass — the two are measurements from different moments.
   The command also blocks for at least 0.5 sec (`Commands/utils.py:158`) and scans the whole process
   table twice (`:131`, `:160`) — the cooldown partially offsets this.
4. **Privacy in the `about` fallback** — if no PM2 match is found, host CPU/RAM
   percentages are printed into a public embed (`Commands/utils.py:208-209`); this can be considered
   a server-information leak. The command has no permission check.
5. **`userinfo` DM risk** — `ctx.author` is not a `Member` in a DM; the default
   parameter branch (`Commands/utils.py:230`) accesses `joined_at`/`guild_permissions`/
   `roles` (`Commands/utils.py:248-269`) and may raise `AttributeError`.
   The same risk applies to `avatar`/`banner` (`Commands/utils.py:71`, `:92`)
   but since those two only use avatar/banner fields they generally work in a DM.
6. **`avatar` alias with a space** — the `"profile picture"` alias cannot be called with single-token parsing
   (`Commands/utils.py:87`); it is a dead-alias candidate.
7. **`about` thumbnail assumption** — `self.bot.user.display_avatar.url`
   (`Commands/utils.py:196`) produces a `None` access if the bot is not cached.
8. **Broad catching in `cog_command_error`** — all unknown errors end with a generic
   message + log to the user (`Commands/utils.py:314-315`); the shape of
   `error.retry_after` in the cooldown message (`:310`) depends on the Discord.py version.

---

### 6. Developer notes (when making changes)

- Order matters when adding a new filter: branches inside `on_message` end with an early `return`
  (`Commands/automod.py:143`, `:180`, `:202`, `:221`); a new filter must be added at the end of the chain
  and must have its own `return`.
- When adding a new settings key it must be added to the key list in `_load()`
  (`Commands/automod.py:32`); since `_DEFAULT` (`:27`) already
  does not contain `antizalgo`, it must not be used as the single source.
- Every new settings-writing command must follow the `_toggle` pattern: `_load` → modify →
  `json_save(DB_FILE, data)` (`Commands/automod.py:240-243`) and `@kumiho_check("owner")`
  (`Commands/automod.py:249` etc.).
- Pattern when adding a new command to `Utils`: `@commands.command(...)` +
  `@commands.cooldown(1, 5, commands.BucketType.user)`
  (`Commands/utils.py:40`, `:89`, `:112:, `:227`); error messages automatically
  go through `cog_command_error` (`Commands/utils.py:300-315`).
- The spam time window (4 sec / 5 messages) is defined in two places:
  `on_message` (`Commands/automod.py:119`, `:121`) and the cleanup task
  (`Commands/automod.py:72`) — when one is changed the other must also be updated.

---

## 11 — Owner, NSFW, RoleSync and administration package

This section is based solely on the full contents of these four files: `Commands/owner.py` (219 lines), `Commands/nsfw.py` (84 lines), `Commands/role_sync.py` (70 lines) and `Commands/administration/__init__.py` (6 lines). The internal behavior of helpers defined outside these files (e.g. the database class, the `Economy` cog, `core.checks.kumiho_check`) is not verified here; only the call forms and conditions in these files are documented.

### 1. `Commands/owner.py`

#### 1.1 Module purpose and general definitions

- The module docstring defines the file as the "Premium developer / sunucu sahibi komut paketi"; it states that the ban system uses SQL tables (`bot_bans`, `eco_bans`) instead of JSON and that economy coin operations are performed via the `Economy` cog (`Commands/owner.py:2-12`).
- Dependencies: `logging`/`os` (`Commands/owner.py:14-15`), `discord` and `discord.ext.commands` (`Commands/owner.py:17-18`); module logger `log = logging.getLogger(__name__)` (`Commands/owner.py:20`).
- `_EXTRA_ADMINS = os.getenv("EXTRA_ADMIN_IDS", "")` — the environment variable is read once at module load (`Commands/owner.py:22`).
- `_ALLOWED_IDS: frozenset[int]` — comma-separated parts that are only `isdigit()` are converted to `int` and placed in a frozen set; non-numeric parts are silently filtered out (`Commands/owner.py:23`). This set is used only by `cog_check` (`Commands/owner.py:46`).

#### 1.2 `Owner` class

- `class Owner(commands.Cog)` (`Commands/owner.py:26`); class attributes `category = "Yönetim ve Ayarlar"` and `category_emoji = "⚙️"` (`Commands/owner.py:27-28`), class docstring "Premium developer and server owner command suite." (`Commands/owner.py:29-31`).
- `__init__(self, bot: commands.Bot)` (`Commands/owner.py:33-36`): rewrites the same `category`/`category_emoji` values as instance attributes and assigns `self.bot = bot`; it holds no other state.
- `db` property (`Commands/owner.py:39-41`): returns `self.bot.db` on every access; all database calls in this cog go through this property.

##### 1.2.1 `cog_check(ctx)` — permission gate (`Commands/owner.py:45-59`)

- Purpose: runs before all commands in the `Owner` cog (in-file comment: "Auth check", `Commands/owner.py:43`).
- Acceptance conditions, in order:
  1. If `ctx.author.id in _ALLOWED_IDS`, returns `True` (`Commands/owner.py:46-47`).
  2. The `OWNER_ID` environment variable is re-read on every call, split on commas and empties are dropped; if the author ID as a string is in this list, `True` is returned (`Commands/owner.py:49-51`). Note: unlike `_ALLOWED_IDS`, this path is bound to call time, not to module load time.
  3. If `await self.bot.is_owner(ctx.author)` is `True`, it accepts; every exception in this call is swallowed (`except Exception: pass`) and the check falls through to the next step (`Commands/owner.py:53-57`).
- If none match, `commands.NotOwner("❌ Only authorized bot owners can use this command suite.")` is raised (`Commands/owner.py:59`); `False` is never returned.

##### 1.2.2 `_resolve_user(ctx, target)` — user resolver (`Commands/owner.py:63-79`)

- Signature: `async def _resolve_user(self, ctx, target: str) -> tuple[str | None, str]`; its docstring is "Resolves mention, ID or username to (user_id_str, display_str)." (`Commands/owner.py:63-64`).
- Flow:
  - If `target` is empty/falsy, returns `(None, "")` (`Commands/owner.py:65-66`).
  - Mention cleanup: `target.replace("<@", "").replace(">", "").replace("!", "")` is applied and `.strip()` is done (`Commands/owner.py:67`).
  - If the cleaned value is numeric, `await self.bot.fetch_user(int(cleaned))` is tried; on success `(cleaned, u.mention)`, on exception `(cleaned, "User (ID: {cleaned})")` is returned (`Commands/owner.py:68-73`). That is, even if the fetch fails the identity is considered valid.
  - If it is not numeric and `ctx.guild` exists, `target.lower()`; for the first member whose name or display name lowercased is exactly equal, `(str(m.id), m.mention)` is returned (`Commands/owner.py:74-78`). No partial matching is done.
  - If there is no match, `(None, "")` is returned (`Commands/owner.py:79`).
- Callers (in-file): `givemoney` (`Commands/owner.py:89`), `takemoney` (`Commands/owner.py:115`), `ecoban` (`Commands/owner.py:137`), `ecounban` (`Commands/owner.py:153`), `botban` (`Commands/owner.py:167`), `botunban` (`Commands/owner.py:183`).

#### 1.3 Economy commands

Common pattern: first parameter validation, then `_resolve_user`, if there is no resolution an error message to the user; all commands are within `cog_check` (`Commands/owner.py:45-59`).

##### 1.3.1 `givemoney` (`Commands/owner.py:83-107`)

- Registration: `@commands.command(name="givemoney", aliases=["ecogive", "mint"])` (`Commands/owner.py:83`).
- Signature: `givemoney(ctx, target: str = None, amount: int = None)` (`Commands/owner.py:84`). Usage: `{prefix}givemoney <@user/ID/username> <amount>` (`Commands/owner.py:85`, `Commands/owner.py:87`).
- Validation: if there is no `target`, if `amount is None`, or if `amount <= 0`, a usage message is sent (`Commands/owner.py:86-87`).
- Flow/DB: The target is resolved (`Commands/owner.py:89-91`). `self.bot.get_cog("Economy")` is found and if present `await eco_cog.add_wallet(ctx.guild.id, int(user_id), amount)` is called (`Commands/owner.py:93-95`). If the cog is absent, the fallback path: `INSERT OR IGNORE INTO economy (user_id, guild_id) VALUES (?, ?)` followed by `UPDATE economy SET wallet=wallet+? WHERE user_id=? AND guild_id=?` is run (`Commands/owner.py:97-104`).
- Result: `log.info("givemoney: %s coins → user %s by %s", ...)` (`Commands/owner.py:106`) and the message "✅ Added `amount` coins to mention's wallet." (`Commands/owner.py:107`).
- Note: for `ctx.guild` there is no `None` guard; accessing `ctx.guild.id` raises an error in a DM context (`Commands/owner.py:95`, `Commands/owner.py:99`, `Commands/owner.py:103`).

##### 1.3.2 `takemoney` (`Commands/owner.py:109-128`)

- Registration: `@commands.command(name="takemoney", aliases=["ecotake"])` (`Commands/owner.py:109`).
- Signature/validation: `takemoney(ctx, target: str = None, amount: int = None)` (`Commands/owner.py:110`); same usage as `givemoney` and `amount <= 0` check (`Commands/owner.py:111-113`).
- Flow/DB: The target is resolved (`Commands/owner.py:115-117`). The `Economy` cog is not tried; always direct DB: `INSERT OR IGNORE INTO economy ...` (`Commands/owner.py:119-122`) and `UPDATE economy SET wallet=MAX(0, wallet-?) WHERE user_id=? AND guild_id=?` (`Commands/owner.py:123-126`). Thanks to `MAX(0, ...)`, the balance never goes negative.
- Result: `log.info("takemoney: %s coins ← user %s by %s", ...)` (`Commands/owner.py:127`) and the message "✅ Removed up to `amount` coins ..." (`Commands/owner.py:128`); the "up to" wording reflects that it is partially deducted when the balance is insufficient.

#### 1.4 Ban commands (SQL)

Common pattern: `@commands.command(name=..., aliases=[...])`, parameter `*, target: str = None` (all remaining text as a single string), if there is no `target` a usage message, if the target cannot be resolved an error message; then `_ensure_ban_tables()` and a single-line DB write. All four commands call `_resolve_user` + `_ensure_ban_tables`.

##### 1.4.1 `ecoban` (`Commands/owner.py:132-146`)

- Registration: `name="ecoban", aliases=["economyban"]` (`Commands/owner.py:132`). Usage: `{prefix}ecoban <@user/ID/username>` (`Commands/owner.py:134-136`).
- DB: `INSERT OR IGNORE INTO eco_bans (user_id) VALUES (?)` (`Commands/owner.py:142-144`); re-banning does not produce a duplicate-key error.
- Result: log (`Commands/owner.py:145`) and "✅ Banned {mention} from the economy system." (`Commands/owner.py:146`).

##### 1.4.2 `ecounban` (`Commands/owner.py:148-160`)

- Registration: `name="ecounban", aliases=["economyunban"]` (`Commands/owner.py:148`). Usage: `{prefix}ecounban <@user/ID/username>` (`Commands/owner.py:150-152`).
- DB: `DELETE FROM eco_bans WHERE user_id=?` (`Commands/owner.py:158`); if there is no row it is still silently considered successful.
- Result: log (`Commands/owner.py:159`) and "✅ Unbanned {mention} from the economy system." (`Commands/owner.py:160`).

##### 1.4.3 `botban` (`Commands/owner.py:162-176`)

- Registration: `name="botban", aliases=["banbot"]` (`Commands/owner.py:162`). Usage: `{prefix}botban <@user/ID/username>` (`Commands/owner.py:164-166`).
- DB: `INSERT OR IGNORE INTO bot_bans (user_id) VALUES (?)` (`Commands/owner.py:172-174`).
- Result: log (`Commands/owner.py:175`) and "✅ Banned {mention} from the bot." (`Commands/owner.py:176`).

##### 1.4.4 `botunban` (`Commands/owner.py:178-190`)

- Registration: `name="botunban", aliases=["unbanbot"]` (`Commands/owner.py:178`). Usage: `{prefix}botunban <@user/ID/username>` (`Commands/owner.py:180-182`).
- DB: `DELETE FROM bot_bans WHERE user_id=?` (`Commands/owner.py:188`).
- Result: log (`Commands/owner.py:189`) and "✅ Unbanned {mention} from the bot." (`Commands/owner.py:190`).
- Note: These four commands only write/delete the ban table; there is no code in these files checking bans in other commands (the check may be in another file, not verified here).

##### 1.4.5 `_ensure_ban_tables()` (`Commands/owner.py:206-215`)

- Purpose (in-file section heading: "Ban table initializer", `Commands/owner.py:192`): runs the script `CREATE TABLE IF NOT EXISTS bot_bans (user_id TEXT PRIMARY KEY)` and `CREATE TABLE IF NOT EXISTS eco_bans (user_id TEXT PRIMARY KEY)` via `self.db.user_db.executescript(...)`, then calls `await self.db.user_db.commit()` (`Commands/owner.py:207-215`). Note: while other DB calls go through `self.db.execute`, here `self.db.user_db` is used directly.
- Callers: `ecoban` (`Commands/owner.py:141`), `ecounban` (`Commands/owner.py:157`), `botban` (`Commands/owner.py:171`), `botunban` (`Commands/owner.py:187`). It is not registered as a command; it is only called from inside the ban commands.

#### 1.5 `sync` command — `sync_tree` (`Commands/owner.py:194-204`)

- Registration: `@commands.command(name="sync")` (`Commands/owner.py:194`); function name `sync_tree` (`Commands/owner.py:195`). Takes no parameter; usage `{prefix}sync` (`Commands/owner.py:196`).
- Flow: global commands are copied to the current server with `ctx.bot.tree.copy_global_to(guild=ctx.guild)`, then `await ctx.bot.tree.sync(guild=ctx.guild)` syncs only to this server; a message with the count, "✅ N adet slash (/) komutu bu sunucu ile senkronize edildi. (Anında geçerli)", is sent (`Commands/owner.py:197-201`).
- Error path: every exception is logged with `log.exception("Sync failed")` and "❌ Senkronizasyon hatası. Lütfen tekrar deneyin." is sent (`Commands/owner.py:202-204`).
- Note: although the docstring says "current guild or globally", the code syncs only with `guild=ctx.guild`; there is no global sync call (`Commands/owner.py:196`, `Commands/owner.py:199-200`).

#### 1.6 `setup` (`Commands/owner.py:218-219`)

- `async def setup(bot: commands.Bot)`: `await bot.add_cog(Owner(bot))` — registers the cog with the bot. Nothing inside this file calls `setup`; the caller is the bot's extension loading mechanism (outside the scope of these four files).

### 2. `Commands/nsfw.py`

#### 2.1 Module purpose and fixed list

- Module docstring: "Premium \"yetişkin içerik\" modülü — hepsi troll yanıtları verir." (`Commands/nsfw.py:2-6`). That is, this module does not produce real content; all commands return mocking/troll replies.
- Dependencies: `logging`, `random`, `discord`, `discord.ext.commands` (`Commands/nsfw.py:8-11`); logger `Commands/nsfw.py:13`.
- `HORNY_DONKEY_QUOTES` (`Commands/nsfw.py:16-25`): a fixed list of 8 English strings; each command reply is selected from this list with `random.choice(HORNY_DONKEY_QUOTES)`.

#### 2.2 `Nsfw` class

- `class Nsfw(commands.Cog)` (`Commands/nsfw.py:28`); class attributes `category = "Eğlence ve Araçlar"`, `category_emoji = "🔞"` (`Commands/nsfw.py:29-30`); class docstring "Access premium uncensored 18+ adult content and mature feeds." (`Commands/nsfw.py:31-33`) — marketing text that contradicts the real behavior (§2.1).
- `__init__(self, bot)` (`Commands/nsfw.py:35-38`): repeats the category attributes on the instance and assigns `self.bot = bot`.
- This cog has no `cog_check`; the only permission control is each command's cooldown (below). There is no requirement in this file that the channel be NSFW, nor any age or role check.

##### 2.2.1 `cog_command_error(ctx, error)` (`Commands/nsfw.py:41-46`)

- If the error is `commands.CommandOnCooldown`, "❌ Cooldown active! Please wait **{retry_after:.1f}s**." is sent (`Commands/nsfw.py:42-43`).
- For other errors, `log.exception("Nsfw command error in %s", ctx.command, exc_info=error)` is logged and the generic "❌ An error occurred. Please try again later." is sent (`Commands/nsfw.py:44-46`).

#### 2.3 Command group and subcommands

All five commands take no parameters, have no DB access, and have identical bodies: `await ctx.send(random.choice(HORNY_DONKEY_QUOTES))`. Each has `@commands.cooldown(1, 5.0, commands.BucketType.user)` — 1 call per 5 seconds per user.

| Command | Registration | Usage (docstring) | Body |
|---|---|---|---|
| `nsfw` (group) | `@commands.group(name="nsfw", invoke_without_command=True)` + cooldown (`Commands/nsfw.py:48-49`) | `{prefix}nsfw` (`Commands/nsfw.py:51-53`) | Random troll quote (`Commands/nsfw.py:54`) |
| `nsfw bdsm` | `@nsfw_group.command(name="bdsm")` + cooldown (`Commands/nsfw.py:56-57`) | `{prefix}nsfw bdsm` (`Commands/nsfw.py:59-61`) | Same (`Commands/nsfw.py:62`) |
| `nsfw hentai` | `@nsfw_group.command(name="hentai")` + cooldown (`Commands/nsfw.py:64-65`) | `{prefix}nsfw hentai` (`Commands/nsfw.py:67`) | Same (`Commands/nsfw.py:68`) |
| `nsfw feet` | `@nsfw_group.command(name="feet")` + cooldown (`Commands/nsfw.py:70-71`) | `{prefix}nsfw feet` (`Commands/nsfw.py:73`) | Same (`Commands/nsfw.py:74`) |
| `nsfw rule34` | `@nsfw_group.command(name="rule34")` + cooldown (`Commands/nsfw.py:76-77`) | `{prefix}nsfw rule34` (`Commands/nsfw.py:79`) | Same (`Commands/nsfw.py:80`) |

- Function names: `nsfw_group` (`Commands/nsfw.py:50`), `nsfw_bdsm` (`Commands/nsfw.py:58`), `nsfw_hentai` (`Commands/nsfw.py:66`), `nsfw_feet` (`Commands/nsfw.py:72`), `nsfw_rule34` (`Commands/nsfw.py:78`); all have the signature `(self, ctx: commands.Context) -> None` and take no arguments.
- Thanks to `invoke_without_command=True`, bare `nsfw` runs the group body (`Commands/nsfw.py:48`, in-line comment: "NSFW commands group.", `Commands/nsfw.py:51`).

#### 2.4 `setup` (`Commands/nsfw.py:83-84`)

- `async def setup(bot)`: `await bot.add_cog(Nsfw(bot))`. Nothing in the file calls it; calling comes from the extension loading mechanism.

### 3. `Commands/role_sync.py`

#### 3.1 Module and class

- Dependencies: `logging`, `discord`, `discord.ext.commands` and `from core.checks import kumiho_check` (`Commands/role_sync.py:2-5`); logger `Commands/role_sync.py:7`. The definition of `kumiho_check` is not in these files; only its import and use are documented.
- `class RoleSync(commands.Cog)` (`Commands/role_sync.py:9`); attributes `category = "Yönetim ve Ayarlar"`, `category_emoji = "⚙️"` (`Commands/role_sync.py:10-11`), class docstring "Rol Senkronizasyonu" (`Commands/role_sync.py:12`).
- `__init__(self, bot)` (`Commands/role_sync.py:14-17`): repeats the category attributes, assigns `self.bot = bot`. There is no `cog_check` or error handler.

#### 3.2 `sync_roles` command (`Commands/role_sync.py:20-67`)

- Registration: `@commands.command(name="sync_roles", aliases=["rol_senkronize", "rolesync"])` (`Commands/role_sync.py:20`), immediately below it `@kumiho_check("owner")` (`Commands/role_sync.py:21`). Takes no parameter; usage `{prefix}sync_roles` (`Commands/role_sync.py:23-25`). Instead of a cog-specific `cog_check`, permission relies on the decorator's `"owner"` check; the internal logic of the check is not defined in these files.
- Flow:
  1. Information message: `msg = await ctx.send("🔄 Üye rolleri taranıyor, ...")` (`Commands/role_sync.py:26`); later updated with `msg.edit(...)`.
  2. State variables: `events = []`, `guild = ctx.guild`, `member_count = 0`, `role_count = 0` (`Commands/role_sync.py:28-31`).
  3. Kill-switch check (`Commands/role_sync.py:33-39`): if `self.bot` has `db`, `SELECT * FROM db_log_settings WHERE guild_id=?` (parameter `str(guild.id)`) is queried (`Commands/role_sync.py:34-35`). If a row exists and `dict(db_row).get("mod_role_on") == 0`, the information message is edited to "❌ Rol logları (mod_role_on) veritabanında kapalı! ..." and the function stops with `return` (`Commands/role_sync.py:37-39`). If there is no row or the value is not `0`, processing continues. The comment line also mentions `role_add_on` (`Commands/role_sync.py:36`) but in the code only `mod_role_on` is checked.
  4. Member loop (`Commands/role_sync.py:41-62`): `guild.members` is iterated; bot members are skipped (`Commands/role_sync.py:42`). The user's roles are taken excluding `@everyone`: `[r for r in member.roles if r.id != guild.id]` (`Commands/role_sync.py:45`); a member with no roles left is skipped (`Commands/role_sync.py:46`). For a passing member, `member_count += 1` (`Commands/role_sync.py:48`) and (if present) `await self.bot.db.update_user_cache(str(member.id), member.name, member.display_avatar.url)` is called (`Commands/role_sync.py:49-50`). For each role, (if present) `await self.bot.db.update_role_cache(str(guild.id), str(role.id), role.name)` (`Commands/role_sync.py:53-54`), the `events` list gets a `(str(guild.id), str(member.id), str(role.id), role.name)` tuple appended to it (`Commands/role_sync.py:56-61`), and `role_count += 1` is done (`Commands/role_sync.py:62`).
  5. Bulk write (`Commands/role_sync.py:64-65`): if `events` is not empty, the bot has `db`, and the `db.sync_user_roles_bulk` attribute exists, `await self.bot.db.sync_user_roles_bulk(str(guild.id), events)` is called. The definition of this method is not in these files.
  6. Result message: `msg.edit(content="✅ Başarıyla **{member_count}** üyede toplam **{role_count}** rol senkronize edildi. (Web UI barları oluşturuldu.)")` (`Commands/role_sync.py:67`).
- DB summary: reads from `db_log_settings` (`Commands/role_sync.py:35`); writes via `update_user_cache` (`Commands/role_sync.py:50`), `update_role_cache` (`Commands/role_sync.py:54`), `sync_user_roles_bulk` (`Commands/role_sync.py:65`). All DB calls are wrapped in a `hasattr(self.bot, "db")` guard; however there is no guard for `ctx.guild` — in a DM, accessing `guild.id`/`guild.members` raises an error (`Commands/role_sync.py:35`, `Commands/role_sync.py:41`).
- Who calls it: the user as a command (through the decorator gate, `Commands/role_sync.py:20-22`); there is no other caller in the file.

#### 3.3 `setup` (`Commands/role_sync.py:69-70`)

- `async def setup(bot)`: `await bot.add_cog(RoleSync(bot))`. Nothing in the file calls it.

### 4. `Commands/administration/__init__.py`

- The file consists only of `from __future__ import annotations` (`Commands/administration/__init__.py:1`) and a four-line module docstring: "Commands/administration/__init__.py / Administration alt paketi." (`Commands/administration/__init__.py:2-6`).
- There is no class, function, command, import (including its own submodules) or `__all__` definition; that is, this file only marks the package and exports nothing. Within the scope of these four files, no other modules in the `administration` subpackage are documented.

### 5. Scope summary

- `Owner` cog: 1 gate (`cog_check`), 1 helper resolver, 1 table initializer, 6 commands (`givemoney`, `takemoney`, `ecoban`, `ecounban`, `botban`, `botunban`) and 1 sync command (`sync`) + `setup` (`Commands/owner.py:218-219`).
- `Nsfw` cog: 1 group + 4 subcommands, all parameterless troll replies; 1 error handler + `setup` (`Commands/nsfw.py:83-84`).
- `RoleSync` cog: 1 command (`sync_roles`), checked with `kumiho_check("owner")` + `setup` (`Commands/role_sync.py:69-70`).
- `administration/__init__.py`: package docstring only; no defined items (`Commands/administration/__init__.py:1-6`).
- In all three cogs the `setup(bot)` function adds the cog to the bot; the caller of these functions (the extension loader) is not defined in any of these four files and is not verified here.

---

## 14. Step-by-step guide for common changes

### 14.1 Adding a new prefix command

1. Choose the target cog file (`Commands/<file>.py`); add the command inside the cog class, next to similar commands. Example pattern: cooldown and check decorators are used together (e.g. the lines in `Commands/fun.py`, `Commands/economy.py` with `commands.command(...), kumiho_check('public'), commands.cooldown(...)`).
2. Write the signature: `async def <ad>(self, ctx: commands.Context, ...)`; leave parameter types to discord.py converters (e.g. `member: discord.Member`), and if free text is needed use `*, sebep: str`.
3. Determine the permission: `kumiho_check('public')` for public access, `kumiho_check('owner')` for privileged users only. If bot permission is needed, add `@commands.bot_has_permissions(...)` (e.g. the kick/ban lines in `Commands/administration/moderation.py`).
4. If persistent data is needed, access the DB via `bot.db` (economy in §3, leveling tables in §4). If a new table is needed, follow the file's `_ensure_*` pattern and update the schema in Section 3/4.
5. Send the reply as an embed; for long texts follow the `EmbedBuilder` pattern.
6. Test: run the relevant test file (e.g. `tests/test_discord_ux.py`, `tests/test_load_cogs_cwd.py`) and try the bot locally with the `f.` prefix. If you added a new file, `load_cogs` loads it automatically (`main.py:497-502`) — make sure the module name does not start with `_`.

### 14.2 Adding a new slash (application) command

1. Add a method to the cog class with `@app_commands.command(name=..., description=...)`; examples are in `Commands/administration/permissions.py` (`komut-kapat`/`komut-ac`) and `Commands/forms.py` (`form_olustur`, `form_sil`, `form_mesaji_gonder`).
2. Mark the check with `kumiho_app_check(...)` (`core/checks.py:112`).
3. If parameter completion is needed, bind `autocomplete` (e.g. form ID, `Commands/forms.py`'s `form_id_autocompletion`).
4. Synchronizing the command tree is done with the bot owner's `f.sync` command (`Commands/owner.py`, `sync_tree`); it is not run within the scope of this documentation.

### 14.3 Changing the behavior of an existing command

1. Find the line range in the command's section; check the callers (buttons, other commands, `main.py` registrations).
2. If the DB schema changes, first apply the migration pattern (§3/§4 `_ensure`, `Commands/leveling.py` `_ensure_level_tables`); add the new column with a default without breaking old rows.
3. If user-visible text/button labels change, do not change the `custom_id` — buttons in old messages depend on it (§1, `main.py:446-471`).
4. Run the relevant test and record the change in the relevant section of this guide.

### 14.4 Adding a field to the setup flow

1. Find the feature's `*SetupView` class (`Commands/administration/setup.py`): ticket Sec. §8, voice §10, level §4, form §9, suggestion/giveaway/forum §11, automod §12.
2. Add the field to the view (select/modal) and to the saving `*_setup`/`save` callback; verify that the quick-setup and factory-reset buttons also handle the same field.
3. Find where the setting is read (usually the cog's `__init__`/`cog_load` or a DB read on every command) and read the new field with its default.

### 14.5 Adding/changing a panel with buttons

1. Write a `discord.ui.View` class, give every interaction a stable `custom_id`; the custom IDs are listed in §8-§10.
2. If it must keep working after a bot restart, inside `main.py` `setup_hook` add an `self.add_view(...)` registration and update the list in §1.
3. Use `interaction_check` to allow only the room/panel owner to click (e.g. `PrivateVoiceView`, `Commands/private_voice.py`).

## 15. Known risks (summary)

Details are in each section's own "Risks" subsection; summary:

- **Dependency on main.py registrations:** if one of the `setup_hook`'s `add_view` registrations ([Section 1](#1-architecture-summary)) is missing, old panel buttons stop working after the bot restarts; changing a `custom_id` has the same effect.
- **JSON-based features:** `automod` (section 12) reads a JSON file on every message; the concurrent-write and whitelist-matching risks are documented in the section. `giveaways`/`suggestions` also rely on JSON helpers (section 11).
- **Silent error swallowing:** many cogs swallow DB/Discord errors with `try/except`; if a command seems to "not respond", look at the error paths in the relevant section.
- **Old/duplicate command names:** the `Commands/moderation.py` legacy file is not loaded (`main.py:494`); when adding a new file watch out for module name collisions.
- **Permission assumptions:** commands marked `kumiho_check('public')` are open to everyone guild-wide; consciously choose the access level in a new command (§14.1 step 3).
- **Scheduled jobs:** the `tasks.loop` loops (empty-room cleanup, spam history, giveaway ending, form publish queue) are listed in the relevant sections; time zone and DB write frequency can be verified there.

## 16. Coverage and verification note

- This guide covers all 20 files under `Commands/` (11.375 lines); every class/method/command is described in its own section with its purpose, usage, parameters, and flow.
- While writing, the parts were produced separately and passed a full-coverage audit: all `*.py:<line>` references in the parts (3.720 unique references) were resolved in terms of file/line range, no broken references were found; class/function counts were verified by AST counting.
- No code was changed. No push/deploy/SSH was done.
