# GROUP-6 — Owner + Setup + Role slash grouping proposal

Scope: `Commands/owner.py`, `Commands/administration/setup.py`, `Commands/role_sync.py`, `Commands/onboarding.py` (`tur`), `main.py` (owner/misc + `MyHelp`).
Type: research + proposal. **Product code unchanged.**

> **REVISION (GROUP-6G, t_3490abe5):** the help decision changed — `/help` will be added as slash (+1 slot,
> connected to the existing `MyHelp` panel) and a slash equivalent `/tur` will be added for the `tur` command in `Commands/onboarding.py` (+1 slot; the `f.tur` prefix path remains). Final slot calculation **8 → 5** (`/owner`, `/sync`,
> `/setup`, `/help`, `/tur`); see §3–§6. The initial proposal's 8 → 3 calculation is invalidated by these two additions.

Method / base: The inventory was counted from the files on the product's current
`main` ref (193eecf) via `git show main:<dosya>` with AST + decorator grep, instead of the old HEAD (`ec321a4`, before FINAL-4) in the working tree.
Command names in scope are identical in both trees (decorator diff is empty; the difference is only `setup.py` line shifts and body fixes).

## 1) Current command inventory (counted from the product code)

| # | Command | File:line (main) | Prefix | Slash (upper level) | Aliases | Subcommand | Type | Permission |
|---|---|---|---|---|---|---|---|---|
| 1 | `givemoney` | `Commands/owner.py:116` | `f.givemoney` | `/givemoney` | `ecogive`, `mint` | — | action (balance +) | bot owner* |
| 2 | `takemoney` | `Commands/owner.py:164` | `f.takemoney` | `/takemoney` | `ecotake` | — | action (balance −) | bot owner* |
| 3 | `ecoban` | `Commands/owner.py:209` | `f.ecoban` | `/ecoban` | `economyban` | — | action (ban) | bot owner* |
| 4 | `ecounban` | `Commands/owner.py:246` | `f.ecounban` | `/ecounban` | `economyunban` | — | action (remove ban) | bot owner* |
| 5 | `botban` | `Commands/owner.py:281` | `f.botban` | `/botban` | `banbot` | — | action (ban) | bot owner* |
| 6 | `botunban` | `Commands/owner.py:318` | `f.botunban` | `/botunban` | `unbanbot` | — | action (remove ban) | bot owner* |
| 7 | `sync` | `Commands/owner.py:355` | `f.sync` | `/sync` | — | — | action (system) | `is_owner()` + bot owner* |
| 8 | `sync_roles` | `Commands/role_sync.py:31` | `f.sync_roles` | `/sync_roles` | `rol_senkronize`, `rolesync` | — | action (maintenance) | `kumiho_check("owner")` + admin |
| 9 | `setup` | `Commands/administration/setup.py:1696` | `f.setup` | **none** | — | — | setting (opens panel) | `kumiho_check("owner")` |
| 10 | `help` | `main.py:250` (`MyHelp`, registered at :493) | `f.help` | **none → `/help` will be added (REVISED)** | `h` | — | info (opens panel) | open to everyone |
| 11 | `tur` | `Commands/onboarding.py:34` (main) | `f.tur` | **none → `/tur` will be added** | `yardim-panel`, `rehber`, `baslangic` | — | info (opens panel) | open to everyone; cooldown 1/10 sec (user) |

\* The `Owner` cog's `cog_check` (`owner.py:60`): only bot owners in the `OWNER_ID` / `EXTRA_ADMIN_IDS` env lists.
A guild admin / server owner cannot enter this cog.

**Totals (explicit):**
- Canonical command entry: **11** (owner 7 + role_sync 1 + setup 1 + help 1 + tur 1)
- Occupying an upper-level slash slot (today): **8** (numbers 1–8; all via the `hybrid_command`/hybrid path)
- Prefix-only (spending no slot, today): **3** (`setup`, `help`, `tur`)
- Subcommand: **0** (no group/subcommand in scope)
- Alias names: **13** (including `givemoney` 2 + `sync_roles` 2 + `tur` 3) → total names callable via prefix: 11 canonical + 13 aliases = **24**

`tur` note (no code change was made, only included in the final plan): the `Commands/onboarding.py` docstring
says "Yeni slash komutu eklenmez (100 global slash limiti…)"; the GROUP-6G decision REVISES this line —
the `/tur` slash equivalent is added, the existing `HelpTourView` panel is used exactly as is, and the `f.tur` prefix path remains.
The file does not exist in this working tree's old HEAD; the inventory was counted via `main`.

### Setup panel surfaces (not commands — inner categories of the single `f.setup` panel)

`SetupDropdown` (`setup.py:1585`) presents 9 categories; each opens a separate View: log, ticket, voice (private voice),
level, form/application, suggestion, automod, forum, giveaway. These do not count toward the command count, but were classified separately in §2.

**Finding (no code change was made, a separate card is recommended):** while the option value at `setup.py:1592` is `app`,
the callback at `setup.py:1635` expects `sys_type == "form"` → when the Application category is selected, instead of the panel it falls to
"Bu modül (app) henüz yüklenmedi!" (the `else` branch). The Application setup panel is currently inaccessible.

## 2) Usage frequency / priority classification

### Proven proxies

1. **There is NO usage counter in the DB.** `main.py:580` `_update_bot_commands_registry` only refreshes the name/category/description/permission
   record (there is no counter column). `admin_events` (`core/database.py:417`) writes moderation actions;
   owner/setup/role commands do not write to it — owner commands only drop `log.info` (`owner.py:151,194,234,306`),
   setup writes go to setting tables such as `db_log_settings`, but no command-based usage statistic is kept.
   → A frequency claim cannot be proven; the classes rest on the structural proxies below, and no command without "FREQUENT" evidence was given FREQUENT.
2. **Access from the (web) panel:** for owner commands (`givemoney`…`sync`) there is NO web/api endpoint; they are only listed
   inside the static `web/api/commands_list.json`, and there is a `web/docs/.../rol-senkronizasyonu.mdx` document.
   → Moving these to the web panel would be new work (there is no existing access), and the proposal does not rest on this.
3. **Some Setup categories already delegate to the web:** log switches can also be set from the web `SettingsPage.jsx`;
   the level/form/forum/giveaway "Detaylı Ayarlar" options directly redirect to the "Web Dashboard" embed
   (`setup.py:918,1228,1531,1570`). In contrast, the `quick_setup` flows (channel creation etc.) are only in the Discord panel.
4. **Cooldown: 0 in the first four files; it exists in `tur`.** There is no `cooldown`
   decorator in `owner.py`/`setup.py`/`role_sync.py`/`main.py` (grep is empty; the 2 matches in `main.py` are error-handling text). In contrast, `tur`
   (`Commands/onboarding.py:37`) has a 1/10 sec user cooldown — it continues exactly in the final plan.
   → The "short cooldown" proxy is not distinguishing for this area.
5. **Audience:** the owner cog is limited to the bot owner (1–3 people); `sync_roles` and `setup`, however, with `kumiho_check("owner")`
   (`core/checks.py:20,113`) are for a **guild admin / server owner / a role assigned from the panel** — i.e. the audience changes per guild.
   The frequency upper bound is proportional to the audience size.
6. **Need for repetition:** since `bg_sync_cache` (`main.py:658`) inside `on_ready` for `sync_roles` already automatically scans all
   members/channels/roles, it is only needed manually when the role log switch was turned on later / the cache is stale;
   moreover, if `mod_role_on` is off it rejects itself (`role_sync.py:66`) — i.e. its function is a continuation of the setup flow.

### Classes

| Command / surface | Class | Rationale (proxy) |
|---|---|---|
| `givemoney`, `takemoney` | **MEDIUM** | Action, few parameters (target+amount); the need may be instant (event/reward correction) but the audience is limited to the bot owner and there is no usage counter → no FREQUENT evidence. Not a panel: 2 parameters, a panel would be 3+ clicks. |
| `ecoban`, `ecounban`, `botban`, `botunban` | **RARE** | Ban/remove ban; low repetition, in binary pairs. Since the target can be selected in a single step with the Member picker, a single subcommand + choice is sufficient instead of a panel. |
| `sync` | **RARE** (exception: stays direct) | Its frequency is low but its criticality is high: it synchronizes the slash tree itself; the `_slash_overflow` special logic assumes a top-level command (`main.py:450,513`). Embedding it under a group would blur the recovery entrance. |
| `sync_roles` | **RARE** | Maintenance action; automatic cache sync already exists, manual running is exceptional. Same permission audience and same context (role log switch) as `setup`. |
| `setup` + 9 categories (log, ticket, voice, level, form, suggestion, automod, forum, giveaway) | **RARE** | Setup setting: done once, then rarely changes. Already a single panel entrance; opening a slash slot per category would be wasteful. |
| `help` | **RARE → REVISED: `/help` will be added** | In the first proposal it was said "not spending a slot is enough, don't touch"; **the GROUP-6G decision REVISES this**: `/help` slash is connected to the existing `MyHelp` interactive panel (+1 slot). No new panel is written, the `f.help` prefix path continues; rationale in §4. |
| `tur` | **RARE → `/tur` will be added** | New-member tour panel; no usage counter, class is structural. The `/tur` slash is connected to the existing `HelpTourView` in `Commands/onboarding.py` (+1 slot); `f.tur` prefix + cooldown (1/10 sec) remain. |

No command enters the FREQUENT class in this area — this is not a deficiency, it is the result of the counting: the audience is narrow (bot owner)
or the work is setup/maintenance in nature; no daily-repetition evidence was found for any entry.

## 3) Grouping design and slot accounting

Discord limit: **100 global upper-level slash + 22 per guild**. FINAL-3 record (`f165c9f`): global sync filled 100,
22 commands overflowed to guild scope (2 servers), registry 243 rows. The overflow order depends on the cog load order
(`main.py:513` `_add_to_global_or_overflow`); a slot change in this area directly reflects in the global pool —
in the final plan a net −3 slots (below), and the `/help` + `/tur` additions take back 2 slots of this gain.

Proposed structure (final):

```
/owner   (hybrid_group; the bot-owner cog_check is preserved)
├── eco-give     target:<Member> amount:<int>        ← givemoney
├── eco-take     target:<Member> amount:<int>        ← takemoney
└── ban          target:<Member> system:<eco|bot> action:<ban|unban>
                                                     ← ecoban + ecounban + botban + botunban (4→1)

/sync   (stays at the top level as-is — see §4)

/setup  (becomes a hybrid_command; kumiho_check("owner") is preserved)
└── sync-roles   (parameterless subcommand)               ← sync_roles

/help   (REVISED: slash bound to the existing MyHelp panel; f.help prefix stays)        ← help (+1 slot)
/tur    (slash bound to the existing HelpTourView panel; f.tur prefix stays)           ← tur (+1 slot)
```

- `/owner ban` choices: `system` (eco/bot) and `action` (ban/unban) — the bodies of the 4 commands are already in the same
  `_resolve_user` + table-writing pattern; it reduces to a single body.
- When `/setup` is called with no parameters, the existing main menu panel opens (behavior is the same); as a subcommand, only `sync-roles`.
  The 9 setup categories are **not made subcommands** — the in-panel dropdown already offers selection at a single glance (see §4).
- `/help` and `/tur`, on a parameterless call, open the existing panels (`MyHelp` / `HelpTourView`); there is no new body/panel.
  `help`'s prefix path `f.help` continues exactly, `tur`'s `f.tur` path + cooldown continue exactly.

**Slot accounting (final):** before **8** → after **5** (`/owner`, `/sync`, `/setup`, `/help`, `/tur`) = a **3-slot
gain** (37.5% of this area's slots). The initial proposal's 8 → 3 (−5) calculation was revised with GROUP-6G's `/help` (+1) and
`/tur` (+1) additions; the net gain is not 5 but **3**. `/setup` being slash joins as +1 as in the initial
calculation (setup spent 0 slots today).

## 4) Design decision for each group: parameter or panel/embed?

### `/owner` — direct slash parameters (NO panel)
The user selects the subcommand, fills in the parameter, and is done. Rationale: (a) the jobs are 1–2 parameter actions; a panel (select →
button → confirmation) makes every job 3+ interactions and is contrary to the bot owner's fast-correction need. (b) Today `target` is free
text (`str`) + manual `_resolve_user` is used and **there is no autocomplete** (grep: 0) — switching to the `Member` type gives Discord's
native user picker, both speeding things up and removing `_resolve_user`'s username-matching path (an accepted
opportunity cost; the ID/mention path already exists in the picker). (c) the two choices in the `ban` subcommand gather four separate entries into a single entry,
but still stay at parameter-filling speed. Permission warning: `kumiho_check("owner")` must **not be added** to the group —
that would open it to guild admins; the existing `cog_check` bot-owner boundary must be preserved exactly.

### `/setup` — panel/embed (existing behavior preserved)
The user calls `/setup` → the existing `SetupMainView` embed + dropdown panel opens; category selection continues inside the panel.
Rationale: setup is one-time and multi-step (choose a channel, choose a role, save, quick setup); dividing this into 9 subcommands would
both create 9 separate call paths and break the quick-setup/reset/save button pattern. The example's "rare settings under a single
entrance" principle is already applied here — the change is only opening the entrance to slash as well + adding `sync-roles` to the
same entrance. `sync-roles` does not open a panel: the parameterless subcommand runs directly and prints the progress embed
(the existing body is preserved), because it is not a setting but a one-shot maintenance action. It is also recommended to add `default_permissions(administrator=True)` to `setup` as well, like in `sync_roles`
(today the setup menu is visible to everyone, the panel is blocked by `_GuardedSetupView.interaction_check`; for consistency).

### `/sync` — untouched, not a panel either
It remains upper-level standalone. Rationale: this command updates the tree itself; embedding it under a group and its conflict with the `_slash_overflow`
temporary-remove/re-add logic (around `owner.py:368`) would, at the moment of recovery, reduce the findability of the entrance most needed.
Its cost is 1 slot; it is accepted with the criticality rationale.

### `help` — REVISED: `/help` slash, connected to the existing `MyHelp` panel
The first proposal had said "no change"; **GROUP-6G REVISES this decision**: `/help` is added as slash (+1 slot)
and opens the existing interactive help panel (`MyHelp`, `main.py:250`) — no new panel/body is written.
The `f.help` prefix path remains exactly (both open the same panel). Parameter decision: a parameterless main panel;
if desired, an optional command argument can later be connected to the existing `command` path of `command_callback` —
out of scope in this card, note only.

### `tur` — `/tur` slash, connected to the existing `HelpTourView` panel (new)
The slash equivalent of the `tur` command at `Commands/onboarding.py:34` is added (+1 slot). Panel/embed decision:
the existing button tour (`HelpTourView`, `core/onboarding.py`) is used exactly as is — category selection continues inside the panel,
replies stay ephemeral/visible only to the caller. The `f.tur` prefix path and cooldown (1/10 sec,
user) continue exactly; aliases (`yardim-panel`, `rehber`, `baslangic`) stay in the prefix. The
"Yeni slash komutu eklenmez" line in the file's docstring counts as REVISED in the final plan (code unchanged in this card).

## 5) Result table

| Measure | Before | After (final) | Difference |
|---|---|---|---|
| Upper-level slash slot (this area) | 8 | 5 (`/owner`, `/sync`, `/setup`, `/help`, `/tur`) | **−3** |
| Canonical command entry (prefix+slash) | 11 | 7 upper entries (3 under `/owner` + `/sync` + `/setup` + `/help` + `/tur`) | −4 entries |
| Subcommand | 0 | 4 (`eco-give`, `eco-take`, `ban`, `sync-roles`) | does not count as a slot |
| Prefix-only entry | 3 (`setup`, `help`, `tur`) | 0 (`setup`/`help`/`tur` open to slash; prefix paths continue) | −3 |

Transition notes (implementation was not done in this card — decisions belong to the backlog):
- Prefix paths change: `f.givemoney …` → `f.owner eco-give …`. Keeping the old flat names as aliases in the prefix
  would bring a slash slot back (hybrid registration); since the audience is limited to the bot owner, breakage + showing the new path in the help embed
  is acceptable. It must be implemented without breaking the Owner cog_check boundary.
- `_permission_key` (`core/checks.py:100`) normalizes to the root command: `/owner` becomes a single panel switch,
  per-subcommand on/off disappears. Since Owner commands are in the bot-owner audience, there is practically no loss;
  the same normalization applies to `/setup sync-roles` as well.
- Finding: the `setup.py:1592` `app` value and the `:1635` `form` condition are incompatible — it must be fixed separately before grouping
  (it enters this card's scope only as a note).
- In the `target: str` → `Member` transition, `_resolve_user`'s text/ID paths should be checked; in slash the picker is sufficient,
  in the prefix path a parameterless call must stay compatible with the existing behavior (usage embed).
- `/help` addition: the slash body opens the `MyHelp` panel; the `f.help` prefix path and the `h` alias continue.
  Any conflict with `MyHelp`'s `help_command` registration (`main.py:493`) must be verified at implementation time.
- `/tur` addition: the slash body opens the existing `HelpTourView` (ephemeral); the `f.tur` prefix path, its aliases
  and cooldown (1/10 sec) continue exactly. The "Yeni slash eklenmez"
  line in the `Commands/onboarding.py` docstring must be updated at implementation time.
- At the global 100 limit, +2 slots (`/help`, `/tur`): since the overflow order depends on the cog load order,
  `/sync` staying global must be verified at implementation time (§4 `/sync` decision).

## 6) Final Plan summary (GROUP-6G)

| Upper slash | Content | Source | Panel or parameter |
|---|---|---|---|
| `/owner` | `eco-give`, `eco-take`, `ban` subcommands | `givemoney`, `takemoney`, `ecoban`/`ecounban`/`botban`/`botunban` | parameter (no panel) |
| `/sync` | as it is | `sync` | untouched, upper level |
| `/setup` | parameterless panel + `sync-roles` subcommand | `setup` + `sync_roles` | panel (existing) + one-shot subcommand |
| `/help` | REVISED — new | `help` (`MyHelp`) | existing panel, `f.help` remains |
| `/tur` | new | `tur` (`Commands/onboarding.py`) | existing `HelpTourView` panel, `f.tur` remains |

- Slot: **8 → 5** (`/owner`, `/sync`, `/setup`, `/help`, `/tur`), net **−3**. The initial proposal's 8 → 3 (−5)
  calculation was REVISED with the `/help` (+1) and `/tur` (+1) additions.
- Canonical entry: 11 → 7 upper entries; subcommands 4; prefix-only 3 → 0 (prefix paths including `f.help`/`f.tur` continue,
  only the owner flat paths move under `f.owner …`).
- This card is only a document update; product code unchanged, implementation belongs to the backlog.
