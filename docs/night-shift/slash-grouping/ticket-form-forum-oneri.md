# GROUP-5: ticket + form + forum + suggestion slash grouping proposal

Scope: `Commands/tickets.py`, `Commands/forms.py`, `Commands/forums.py`,
`Commands/suggestions.py`. This document is a **research/proposal** document;
there is no product-code change. The counts are taken from the code (AST scan +
runtime recording with a fake bot), not estimated.

## 1. Current inventory

### 1.1 Counting method and definitions

- **Registration**: a handler decorated with a single `@commands.hybrid_group` / `@commands.hybrid_command` /
  `@<grup>.command(...)`.
- **Top slash slot**: a top-level command in Discord's tree. The global 100
  limit (and the guild-overflow spill pattern in this repo) counts only these;
  a `hybrid_group` is a root, and its subcommands do not consume additional slots.
  Those with `with_app_command=False` never appear in the slash text.
- **Subcommand (sub)**: a slash leaf under a group.
- **Prefix entry**: the path that runs with the `f.` prefix (`main.py` prefix `f.`).
  All hybrid registrations also work in prefix.

Counting: all command decorators in the 4 files were extracted with AST; then the 4 cogs
were loaded into a fake `commands.Bot` and the tree was verified at runtime. Both gave the same
result: **7 top slash slots**, **21 entries** in prefix (excluding the help command).

### 1.2 File-by-file inventory

| File | Line | Registration | Top slash slot | Subcommand | Prefix-only | Total prefix entries | Alias |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Commands/tickets.py` | 815 | 4 | 1 (`/ticket`) | 3 (`setup`, `add`, `remove`) | 0 | 4 | 1 (`bilet`) |
| `Commands/forms.py` | 952 | 4 | 4 (`/form`, `/form_olustur`, `/form_sil`, `/form_mesaji_gonder`) | 0 | 0 | 4 | 2 (`basvuru`, `app`) |
| `Commands/forums.py` | 257 | 7 | 1 (`/forum`) | 3 (`olustur`, `mesaj`, `sil`) | 3 (`forum_olustur`, `forum_mesaj`, `forum_sil`) | 7 | 6 |
| `Commands/suggestions.py` | 415 | 6 | 1 (`/suggest`) | 5 (`gonder`, `channel`, `approve`, `deny`, `consider`) | 0 | 6 | 1 (`oneri`) |
| **Total** | 2439 | **21** | **7** | **11** | **3** | **21** | **10** |

Total nodes visible in slash: 7 roots + 11 subcommands = **18**. The 3 prefix-only
registrations never appear in slash; 18 + 3 = 21, and all registrations run in prefix.
None of the four files has a plain `@commands.command`; all are hybrid
(group-bound subcommands appear as subcommands in slash and as group paths in prefix).

### 1.3 Command-by-command breakdown

| # | Command (slash) | Prefix equivalent | Permission | Cooldown | Parameter / autocomplete |
|---|---|---|---|---|---|
| 1 | `/ticket` (group callback, panel) | `f.ticket` | `kumiho_check("owner")` | none | parameterless, `TicketSetupView` |
| 2 | `/ticket setup` | `f.ticket setup` | owner | none | parameterless (channel = current channel) |
| 3 | `/ticket add` | `f.ticket add <@üye>` | owner + in-handler owner/team check | none | `member` (native member picker) |
| 4 | `/ticket remove` | `f.ticket remove <@üye>` | owner + in-handler owner/team check | none | `member` |
| 5 | `/form` (group callback, panel) | `f.form` | `default_access="owner"` | none | parameterless, `FormSetupView` |
| 6 | `/form_olustur` | `f.form_olustur` | owner | none | 11 parameters (`form_id`, `baslik`, `form_turu` choice, `soru_1..5`, `hedef_kanal`, `hedef_roller`, `yayin_kanali`) |
| 7 | `/form_sil` | `f.form_sil <id>` | owner | none | `form_id` + autocomplete |
| 8 | `/form_mesaji_gonder` | `f.form_mesaji_gonder <id>` | owner | none | `form_id` + autocomplete |
| 9 | `/forum` (group callback, panel) | `f.forum` | owner | none | parameterless, `ForumSetupView` |
| 10 | `/forum olustur` | `f.forum olustur <ad>` | owner | none | `isim` |
| 11 | `/forum mesaj` | `f.forum mesaj <#forum> "başlık" <içerik>` | owner | none | `forum` picker + `baslik` + `icerik` |
| 12 | `/forum sil` | `f.forum sil <#forum>` | owner | none | `forum` picker |
| 13 | (none in slash) | `f.forum_olustur` | owner | none | `with_app_command=False`, aliases: `forumkur`, `createforum` |
| 14 | (none in slash) | `f.forum_mesaj` | owner | none | aliases: `forum_post`, `forumpost` |
| 15 | (none in slash) | `f.forum_sil` | owner | none | aliases: `forumkapat`, `deleteforum` |
| 16 | `/suggest` (group callback) | `f.suggest <metin>` | no check on the group; `manage_guild` panel on the textless path | **1 / 5 sec, per user** (the only cooldown in the area) | `text` |
| 17 | `/suggest gonder` | `f.suggest <metin>` (via callback) | no check (everyone) | group cooldown | `metin` (free text) |
| 18 | `/suggest channel` | `f.suggest channel <#kanal>` | owner | none | `channel` picker |
| 19 | `/suggest approve` | `f.suggest approve <id> [not]` | owner | none | `suggestion_id` + autocomplete, `reason` |
| 20 | `/suggest deny` | `f.suggest deny <id> [not]` | owner | none | `suggestion_id` + autocomplete, `reason` |
| 21 | `/suggest consider` | `f.suggest consider <id> [not]` | owner | none | `suggestion_id` + autocomplete, `reason` |

Critical observation on its own: three systems (`ticket`, `forum`, `suggest`) are already
grouped under a single root. **The only ungrouped system is form**: alongside the `/form`
callback there are three independent top-level slash commands (`/form_olustur`, `/form_sil`,
`/form_mesaji_gonder`). All of the excess slots in the area come from here.

## 2. Usage frequency / priority classification

There is **no** per-command usage statistics in the DB: the only command
table in the repo, `bot_commands_registry`, is a static list that is deleted at startup in `main.py` and
refilled from the command tree (there is no counter column or usage
log); there is also no counter like `on_app_command_completion`.
Classification was therefore done with the following provable proxies:

- **Permission**: an action open to everyone (submitting) is frequent; owner-locked setup is rare.
- **Cooldown**: the only cooldown in the area is on the `/suggest` group
  (1 command / 5 sec, per user) — the only path expected to be repeated.
- **Panel/web alternative**: the group callbacks already open panels
  (`TicketSetupView`, `FormSetupView`, `ForumSetupView`,
  `SuggestionSetupView` — panel paths are in `Commands/administration/setup.py`);
  `forms.py` also awaits the `summon_form` action from the web panel via `web_actions_loop`.
  Work already reachable from the panel does not deserve a second top-level
  slot in slash.
- **Button/modal flow is outside slash**: ticket open/close
  (`TicketOpenView`, `TicketCloseView`) and form filling
  (`DynamicFormModal`) run via buttons/modals; their frequency
  does not enter the slash classification and they need no slash shortcut either.
- **Setting or action**: those that write a channel/role/category are settings (rare),
  those that run inside (add a member, vote on a suggestion, review) are actions/repeated.

Classes: **FREQUENT** = a direct slash path should remain (fast parameter filling),
**MEDIUM** = a direct parameter under a subcommand, **RARE** = under a single entry
(a group callback panel, or a rarely used subcommand under the same root).

| Command | Class | Rationale (proxy) |
|---|---|---|
| `/suggest gonder` (+ prefix callback text path) | FREQUENT | Open to everyone, cooldown-gated, repeated daily; free text, single parameter. A panel/modal would be an extra step. |
| `/ticket add` | FREQUENT | Runs not when the ticket is closed but *inside* the ticket, in a single step with the member picker; a panel round-trip slows the live flow. |
| `/ticket remove` | FREQUENT | Same as `add`. |
| `/ticket setup` | MEDIUM | Parameterless; sends the panel to the current channel; once per channel, but being a single click is valuable. |
| `/form gonder` (current `/form_mesaji_gonder`) | MEDIUM | Published once when the form is ready; single autocomplete parameter, target channel is the current channel. |
| `/forum olustur` | MEDIUM | Rare but single-parameter (`isim`); the same job in Discord also comes from the channel menu, so remaining as a shortcut is enough. |
| `/forum mesaj` | MEDIUM | Forum-native "open post" already exists; slash is a shortcut for quickly posting from another channel. Does not deserve a top slot. |
| `/suggest approve` / `deny` / `consider` | MEDIUM | Team actions repeated as suggestions arrive; two autocomplete parameters, fast. Gathering all three under a single `incele` gains no slot (below). |
| `/ticket`, `/form`, `/forum`, `/suggest` callbacks | RARE | Setup panels; settings are already in panel/web (`TicketSetupView`, `FormSetupView`, `ForumSetupView`, `SuggestionSetupView`). |
| `/form olustur` | RARE | Setup wizard; a modal equivalent exists in the panel (`FormSetupView` → `FormInitModal`), and there is also a web path. |
| `/form sil` | RARE | Deletion, rare and destructive; safe/fast with a single autocomplete parameter. |
| `/forum sil` | RARE | Destructive channel deletion, rare. |
| `/suggest channel` | RARE | One-off setting; a panel equivalent (`SuggestionSetupView` select) already exists, and the slash shortcut stays under the same root. |
| Prefix-only `f.forum_olustur` / `f.forum_mesaj` / `f.forum_sil` | (inherits the slash class) | They consume no slash slot; their class is the same as the corresponding subcommand, they are only prefix muscle memory. |

Class count (18 nodes visible in slash): **FREQUENT 3, MEDIUM 7, RARE 8**.

## 3. Grouping design

The proposal is a single change on top of the existing structure: **bringing form's three independent
top-level slash commands under the `/form` group**. The other three roots are already
grouped and stay untouched.

Proposed tree:

```
/ticket            (callback panel — existing)
/ticket setup      (existing)
/ticket add        (existing)
/ticket remove     (existing)

/form              (callback panel — existing)
/form olustur      ← /form_olustur moved
/form sil          ← /form_sil moved
/form mesaj        ← /form_mesaji_gonder moved (name shortened)

/forum             (callback panel — existing)
/forum olustur     (existing)
/forum mesaj       (existing)
/forum sil         (existing)

/suggest           (callback — existing)
/suggest gonder    (existing)
/suggest channel   (existing)
/suggest approve   (existing)
/suggest deny      (existing)
/suggest consider  (existing)
```

For prefix compatibility, the existing pattern in forum is applied as-is: the three moved
commands remain as `with_app_command=False` hybrid prefix shortcuts
(`f.form_olustur`, `f.form_sil`, `f.form_mesaji_gonder`), and slash opens no separate top-level
slot. This pattern is proven in the forum slice (`forums.py` 213-253).
Since the same bodies are shared, the maintenance burden does not increase.

Gain: **7 → 4 top slash slots (−3)**.

### Rejected alternatives

- **Bringing the four systems under a single root** (e.g. a single `/panel` or a single
  `/destek`): would gain another −3 slots but was rejected. (1) The permission sets
  collide: `/suggest gonder` is open to everyone while the others are owner-locked;
  a single root callback breaks this distinction. (2) Users search by name;
  burying memorable roots like `/ticket` and `/suggest` lowers
  discoverability. (3) In a panel-rooted design, frequent jobs
  (submit a suggestion, add a member to a ticket) enter a panel round-trip.
- **Merging the subcommands even further** (e.g. `approve`/`deny`/`consider`
  → a single `incele durum:`): **zero gain**. The Discord limit counts top roots;
  merging subcommands opens no slot, it only slows the review loop.
  Likewise, merging `ticket add/remove` gains nothing.
- **Removing the prefix-only forum shortcuts**: zero slot gain
  (they are not in slash already); it would only break backward compatibility.

### Limit context

Since the total number of top-level slash commands in the repo exceeds the 100 global limit, commands that overflow
are moved into guild scope by the FINAL-3 pattern in `main.py` (100 global +
22 guild; see `main.load_cogs` / `on_ready`). Freeing 3 slots in this area
lets another 3 commands that would have fallen into guild overflow, depending on load order,
return to global or delays the next overflow;
exactly which commands are affected depends on cog load order.

## 4. Design decision per group

Principle: **root callback = panel (rare setting), leaves = direct slash
parameter (frequent/medium action)**. No frequent job is ever put behind a panel.

| Group | Root behavior | Leaf behavior | Why |
|---|---|---|---|
| `/ticket` | Parameterless `/ticket` opens the `TicketSetupView` panel (category/log/role selects + quick setup + send-panel button, `setup.py:271`) | `setup` sends directly with no parameters; `add`/`remove` directly with the member picker | Setup is rare → panel is correct; `add`/`remove` run live inside the ticket → an extra panel/modal round-trip is unacceptable. The panel's "Destek Paneli Gönder" button already does `setup`'s job; the slash leaf is a single-click path without opening the panel. |
| `/form` | Parameterless `/form` opens the `FormSetupView` panel (quick setup, custom form modal, factory setting, web panel note, `setup.py:1006`) | `olustur`: 11 parameters directly in slash (choice + channel pickers); `sil`: directly with autocomplete; `mesaj`: directly with autocomplete, channel = current channel | Setup is rare → root panel. The modal equivalent of `olustur` already exists in the panel; the slash leaf remains the primary path because it reports conditional requirements (`hedef_kanal`/`hedef_roller`/`yayin_kanali`) instantly with ready-made error embeds and is scriptable — but **under the root**, not as an independent top slot. In `mesaj`, since the target channel context is the current channel, adding a panel channel picker would be unnecessary friction. |
| `/forum` | Parameterless `/forum` opens the `ForumSetupView` panel (quick setup + web note, `setup.py:1322`) | `olustur`/`mesaj`/`sil` directly with parameters | Settings in the panel; channel/post actions finish with a single parameter sequence. Since `mesaj` wants free text, a modal would be slower than a slash parameter. |
| `/suggest` | Parameterless: `manage_guild` owners get the `SuggestionSetupView` panel, everyone else gets a usage embed; in prefix, use with text falls through to submission | `gonder` directly with a single free-text parameter; `channel` with the channel picker; `approve`/`deny`/`consider` with autocomplete `suggestion_id` + optional note | Submission is open to everyone and frequent: a modal/panel slows this job down, slash text is enough. Merging the review trio gains no slot (see §3). The `channel` setting can also be done from the panel; the slash leaf stays under the same root as a single-click shortcut. |

## 5. Result table

| Measure | Before | After | Difference |
|---|---:|---:|---:|
| Top slash slots (limit counters) | 7 | 4 | **−3** |
| Nodes visible in slash (root + subcommands) | 18 | 18 | 0 |
| Prefix entries (excluding aliases) | 21 | 21 | 0 |
| Registration count (code) | 21 | 21 | 0 |
| Subcommand count | 11 | 14 | +3 (form's 3 independent commands become subcommands) |

Summary: the only real flat excess in this area is form's three independent top-level
slash commands. Bringing them under `/form` gains 3 slots, breaks no prefix
path (with the `with_app_command=False` shortcuts from the forum pattern),
and does not hide frequent jobs behind a panel. The other three roots are already in the right structure;
any merging done on them either gains nothing (subcommand merging) or brings
a discoverability/permission cost (a single root).

## 6. Implementation notes (for the work that will follow this proposal)

- The `EXPECTED_SLASH` record in `tests/test_slash_ticket_form.py`
  (`form_olustur`, `form_sil`, `form_mesaji_gonder` top roots) must be updated to the new
  tree; `EXPECTED_PREFIX` stays as-is.
- The command spellings in the in-handler success embeds in `forms.py` and in the `/form`/`/form_olustur`
  docstrings must be changed to the new names (`/form olustur`, etc.).
- The `kumiho_check("owner")` checks of the moved handlers and
  the autocomplete bindings (`_form_id_autocomplete`) must be preserved so they also work
  on the subcommands.
- This document is within research/proposal scope; no product code was changed,
  and no push/deploy was made.

## 7. Verification records

- AST scan: decorator dump in 4 files (tables 1.2/1.3 are from this dump).
- Runtime: 4 cogs were loaded into a fake bot; top roots were `ticket`, `form`,
  `form_olustur`, `form_sil`, `form_mesaji_gonder`, `forum`, `suggest`
  (7 slots); `bot.walk_commands()` prefix entry count was 21 (excluding help).
- DB: `core/database.py` and `main.py` were scanned; there is no table containing a per-command usage
  counter (`bot_commands_registry` is a static list).
- Product-code change: none. No tests were run (no code changed).

**Final Plan approval (GRUP-5G, t_5fb33f37, 2026-12-12):** This document was marked as the final plan; the area slot count did not change (7 → 4, −3 slots).
