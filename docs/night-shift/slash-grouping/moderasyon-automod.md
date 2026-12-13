# GROUP-1 — Moderation + AutoMod + Permissions slash grouping proposal

> Card: `t_b6475166` (GROUP-1). Scope: `Commands/administration/moderation.py` (1781 lines),
> `Commands/automod.py` (437 lines), `Commands/administration/permissions.py` (239 lines).
> Type: **research + design proposal; product code unchanged.** Numbers were counted
> from the code with AST/grep (2026-12-12, HEAD of this branch), not estimates.
>
> **Final plan correction (GROUP-1G, card `t_8e9708da`):** the `/ceza`
> group in the previous version was **removed**. In its place, by user decision, the `/ban` group (subcommands:
> `ban`, `unban`, `softban`) and the `/timeout` group (`timeout`, `untimeout`) came.
> Area result **27 → 11** upper-level slots (an additional 1-slot gain over the previous proposal).
> Details are in the Final Plan summary in §6; the tables below are updated to the final plan.

## 1. Current inventory (counted from code)

### 1.0 Counting method (three separate numbers must not be confused)

| Term | Meaning | Why it matters |
|---|---|---|
| **Upper-level slash slot** | Separate top-level app-command registration on Discord | The 100 global command limit counts **this**; subcommands/groups do not consume a slot |
| **Leaf command** | Handler doing the real work (excluding group callbacks) | Number of actual actions/settings the user can run |
| **Surface** | `f.` prefix and/or `/` slash access | The same handler can provide both surfaces (hybrid) |

### 1.1 `moderation.py` — 22 leaves, 22 upper slots, all hybrid (prefix+slash)

All are `commands.hybrid_command` (AST: `hybrid_command=22`, `hybrid_group=0`, no subcommands).
Aliases exist only on the prefix surface; they do not increase the slash slot count.

| # | Command | Line | Alias | In panel? | Note |
|---|---|---|---|---|---|
| 1 | `kick` | 183 | — | ✅ button | if member is empty, selection panel |
| 2 | `ban` | 242 | — | ✅ button | if member is empty, selection panel |
| 3 | `unban` | 301 | — | ✅ button (modal) | Discord ID parameter |
| 4 | `softban` | 348 | — | ✅ button | ban + delete messages + immediate unban |
| 5 | `timeout` | 425 | — | ✅ Mute/Unmute button | if member is empty, selection panel |
| 6 | `untimeout` | 498 | — | ✅ (in the mute flow) | timeout's undo branch |
| 7 | `purge` | 560 | — | ✅ button (modal) | 1–500 messages |
| 8 | `slowmode` | 623 | `yavasmod`, `slow` | ✅ button (modal) | `seconds` autocomplete exists |
| 9 | `warn` | 706 | — | ❌ | the only warning path recorded in the DB |
| 10 | `warns` | 804 | `warnlist` | ❌ | if member is empty, selection panel |
| 11 | `clearwarn` | 835 | — | ❌ | deletes a single warning record |
| 12 | `vmute` | 884 | — | ❌ | voice |
| 13 | `vunmute` | 929 | — | ❌ | voice |
| 14 | `vdeafen` | 973 | — | ❌ | voice |
| 15 | `vundeafen` | 1018 | — | ❌ | voice |
| 16 | `vdisconnect` | 1062 | — | ❌ | voice |
| 17 | `vmove` | 1114 | — | ❌ | voice |
| 18 | `create_channel` | 1184 | — | ❌ | creates a channel |
| 19 | `delete_channel` | 1209 | — | ❌ | deletes a channel (destructive) |
| 20 | `nuke` | 1251 | — | ✅ button + confirmation | clones the channel and resets it |
| 21 | `modlogs` | 1309 | `history`, `modlog` | ❌ | operation history list |
| 22 | `modpanel` | 1365 | `mod_panel` | the panel itself | button panel entry |

Panel coverage evidence: `ModPanelView` buttons at `moderation.py:1720-1777`
(Kick, Ban, Softban, Mute/Unmute, Unban, Purge, Nuke, Lock/Unlock, Slowmode);
confirmed execution `_execute` `:1450-1469`. The panel covers **9 actions**; the voice commands,
`warn/warns/clearwarn`, channel create/delete and `modlogs` are **outside** the panel —
the grouping target of this card is precisely these off-panel items.

### 1.2 `automod.py` — 6 leaves, 1 upper slot (already grouped), all hybrid

AST: `hybrid_group=1`, leaf `command=6` (4 toggles + `whitelist add/remove`).
Listeners (`on_message`:116, `on_message_edit`:99) and the `cleanup_spam_history`
loop are not commands and do not enter the count.

| Command | Line | Type | Note |
|---|---|---|---|
| `/automod` (group callback) | 245 | hybrid_group, `invoke_without_command` | on empty call, embed + `AutoModSetupView` panel (log channel / whitelist role selects, `setup.py:1226`) |
| `automod antilink` | 295 | leaf | `action` Aç/Kapat choice |
| `automod antispam` | 308 | leaf | `action` Aç/Kapat choice |
| `automod antiprofanity` | 321 | leaf | `action` Aç/Kapat choice |
| `automod antizalgo` | 334 | leaf | `action` Aç/Kapat choice |
| `automod whitelist` (sub-group callback) | 345 | hybrid sub-group | on empty call, info embed |
| `automod whitelist add` | 365 | leaf | `domain` parameter |
| `automod whitelist remove` | 402 | leaf | `domain` parameter |

So the "automod aç/kapa en az 5" in the card text: **4 toggle leaves + whitelist add/remove = 6 leaves**,
but all of them already share **1 upper slot**. There is no slot to gain here; the correct model is already here.

### 1.3 `permissions.py` — 8 leaves, 4 upper slots, **slash-only** (no prefix)

AST: `app_commands.command=2` + `app_commands.Group=2` (permission :22, panel-permission :170), 8 leaves.
The `` `{prefix}yetki_ekle` `` lines in the docstrings are wrong/old migration remnants —
since the decorators are `app_commands.*`, these commands have **no** prefix surface.

| Upper slot | Leaves (line) | Note |
|---|---|---|
| `/yetki` (group) | `ekle` :31, `kaldir` :71, `listele` :98 | role permission into the `command_permissions` table |
| `/komut-kapat` | alone :128 | closes the command server-wide |
| `/komut-ac` | alone :151 | reopens the closed command |
| `/panel-yetki` (group) | `ekle` :183, `sil` :205, `listele` :220 | `panel_access_controls` (web panel role) |

### 1.4 Area totals (this card's headline numbers)

| Measure | moderation | automod | permissions | **Total** |
|---|---|---|---|---|
| Upper-level slash slot | 22 | 1 | 4 | **27** |
| Leaf command | 22 | 6 | 8 | **36** |
| Group callback (opens panel/embed) | 0 | 2 | 0 | **2** |
| Node callable with prefix | 22 | 8 | 0 | **30** |

## 2. Classification and evidence proxies

**There is no usage statistic in the DB.** Evidence: the `bot_commands_registry` schema only keeps
`command_name/category/description/default_access` (`main.py:670-691`), there is no counter column;
apart from the error handlers at `main.py:810/826` there is no command-usage logging handler,
and no code counting command usage was found under Events/ either. The `warns` table and the mod-log history
are *operation* records, not a measure of how many times a command ran. Therefore
frequency proxies were taken from the code structure:

| Proxy | Assessment |
|---|---|
| **Cooldown** | **0** `cooldown` decorators in all three files (AST-verified) → not distinguishing, could not be used |
| **Panel access** | 9 moderation actions are also accessible from `/modpanel` buttons (see §1.1) |
| **Action vs setting** | moderation = instant action; automod = permanent JSON setting; permissions = permanent DB setting |
| **Parameter speed** | in kick/ban/timeout/warns, if member is empty there is a selection panel, in slowmode there is autocomplete → direct slash is fast |
| **Repetition/daily** | purge/timeout/kick/ban repeat at the moment of an incident; channel create/delete, permission setting once a month |

| Class | Commands | Rationale |
|---|---|---|
| **FREQUENT** — remains direct slash | `kick`, `purge`, `warn`, `modpanel` | Speed at the moment of an incident; let the panel button path stand, but do not lengthen the expert path. `warn` is not in the panel and is the single recorded warning path. `modpanel` is the entrance for panel lovers |
| **FREQUENT group** — single upper slot, subcommand + parameter | `ban` group (`ban`, `unban`, `softban`), `timeout` group (`timeout`, `untimeout`) | High-usage items were gathered in a group (user decision, GROUP-1G): upper command + sub-selection is still 2 touches and member/autocomplete parameters are preserved; undo leaves (`unban`/`untimeout`) are natural complements in the same slot. The direct top-level `ban`/`timeout` slots disappear |
| **MEDIUM** — subcommand under an upper group | `slowmode`, `warns`, `modlogs`, the voice sextet, `create_channel`, `delete_channel`, `nuke` | Rarely used alone but needed at work time; group + parameter is still 2 touches |
| **RARE** — under a single entrance | automod's 6 leaves (already so), permissions' 8 leaves, `clearwarn` | Permanent setting / single-record deletion; infrequent, discoverability comes first |

## 3. Grouping design and slot gain

| New upper command | Leaves inside (new name → old name) | Old slot | New slot | Gain |
|---|---|---|---|---|
| *(direct)* `/kick` | kick | 1 | 1 | 0 |
| *(direct)* `/purge` | purge | 1 | 1 | 0 |
| *(direct)* `/warn` | warn | 1 | 1 | 0 |
| *(direct)* `/modpanel` | modpanel | 1 | 1 | 0 |
| `/ban` | `ban`, `unban`, `softban` | 3 | 1 | **2** |
| `/timeout` | `timeout`, `untimeout` | 2 | 1 | **1** |
| `/ses` | `mute`, `unmute`, `deafen`, `undeafen`, `disconnect`, `move` → vmute…vmove | 6 | 1 | **5** |
| `/kanal` | `olustur`→create_channel, `sil`→delete_channel, `nuke`, `slowmode` | 4 | 1 | **3** |
| `/kayit` | `liste`→modlogs, `uyarilar`→warns, `uyari-sil`→clearwarn | 3 | 1 | **2** |
| `/automod` | existing structure exactly as is (6 leaves + whitelist sub-group) | 1 | 1 | 0 |
| `/yetki` | `rol-ekle`, `rol-kaldir`, `liste`, `komut-kapat`, `komut-ac`, `panel-ekle`, `panel-sil`, `panel-liste` | 4 | 1 | **3** |
| **Total** | all 36 leaves preserved | **27** | **11** | **16 slots (−59%)** |

Name-conflict check: no existing top-level command conflicting with the names `/ses`, `/kanal`, `/kayit`, `/ban`, `/timeout` was found in the code (grep by candidate names only); it must be re-verified via the registry at implementation time. Notes: in the `/ban ban` and `/timeout timeout`
paths the upper command name repeats in the subcommand — the final plan preserves this naming exactly
(user decision); the gain comes from the upper slot count, a subcommand consumes no slot.
Since `softban` is a "ban + delete + undo" compound, it stays on the ban side of the lifecycle
(under `/ban`); undo leaves also match their own action family (`unban` → `/ban`,
`untimeout` → `/timeout`).

### Global limit context

- Total upper-level slash **122** (`tests/test_slash_global_limit.py` pins global+overflow=122);
  Discord's global limit is **100**, and the **22** commands exceeding it are moved to guild scope by `_slash_overflow` at `main.py:505-533`.
  Administration cogs load **first** (`main.py:541`),
  meaning this area's slots are among the first to use the global quota; every slot freed here
  moves a command in the overflow back to global.
- This area alone gains **16 slots**: 122 → 106, guild overflow 22 → **6**.
  The global 100 limit is not closed by this alone (there are still 6 over); combined with the other groups' gains
  it is zeroed. The guild limit (up to 22 custom command registrations per server,
  overflow count 6) is comfortable with this number. The combined final
  total of all GROUP documents is given in the parent card comment as **122 → 53**; this area's standalone
  contribution is the 16 slots above (an additional **1 slot** over the previous `/ceza` proposal: old
  `ban`+`timeout`+`/ceza` = 3 slots → new `/ban`+`/timeout` = 2 slots).

## 4. Design decision for each group (parameter or panel?)

| Group | Decision | Why |
|---|---|---|
| Direct FREQUENT quartet (`kick/purge/warn/modpanel`) | **Direct parameter** (existing member picker/autocomplete preserved), no panel | Speed is decisive at the moment of an incident. `/modpanel` is already open to button lovers; making a single panel gate for everyone (panel → button → modal/selection → confirmation) would make **every job 3-4 interactions**, slowing the frequent action. The definition of the FREQUENT class also says this |
| `/ban` | **Subcommand + direct parameter** (`ban`/`unban`/`softban`); if the destructive `softban` is wanted, the existing `ModConfirmView` pattern is chosen inside the leaf, no panel/modal | Ban lifecycle in a single slot: granting (FREQUENT), undoing (with ID parameter) and the softban compound in the same family. Member picker/autocomplete continues in the subcommand exactly; the panel path (`/modpanel` buttons) separately remains, this group does not repeat the panel |
| `/timeout` | **Subcommand + direct parameter** (`timeout`/`untimeout`); the existing member selection panel/adaptive duration parameters are preserved in the leaf | Muting and undoing are the same action family; both must work at the moment of an incident, without a panel step. `/modpanel` Mute/Unmute buttons remain as a side path |
| `/ses` | **Subcommand + direct parameter**; an empty `/ses` call shows a usage embed (automod pattern) | Voice actions are single-target + channel-context based; member/channel parameter is sufficient. They are not in the panel already, adding a panel means a new surface. The `invoke_without_command` embed provides discoverability |
| `/kanal` | **Subcommand + parameter**; the `nuke`/`sil` leaves preserve the existing confirmation embed inside themselves | Destructiveness must be confirmed at leaf level, not by an entrance panel. `slowmode` autocomplete continues in the subcommand exactly. The panel's Lock/Unlock continues to stay in the panel (this group does not repeat the panel) |
| `/kayit` | **Subcommand + parameter**, result embed exactly as is | All read-only list/deletion; the panel adds no step. `clearwarn` is RARE so it is absorbed here, but it is found in the warning context |
| `/automod` | **Existing hybrid pattern preserved**: empty call panel, subcommands are parameters | Already the correct example: a single toggle = 1 choice parameter (cheaper than a panel); the panel's main value is work that cannot be done with a slash parameter — log channel select, ignored-role select (`setup.py:1226-1235`). Moving toggles to the panel adds steps, not gain |
| `/yetki` | **Subcommand + direct parameter**, no panel; list leaves return an embed | Role/member targets are Discord's native parameter types; a panel modal asks for the same information + adds a step. Improvement note: `komut_adi` is currently free text — autocomplete from the command tree should be added at implementation stage (cheaper and safer than a panel) |

Implementation notes (those requiring a design decision, outside this card's scope):

1. **Prefix names change** (`f.vmute` → `f.ses mute`). For moderator muscle memory, old
   prefix names should be preserved as transition-period aliases; there are no aliases on the slash side,
   a top-level name change is inevitable.
2. **DB keys:** `command_permissions.command_name` is written with the old names
   (`permissions.py:41,56`). On transition to group names, old rows must be mapped/migrated to the new canonical names;
   otherwise existing special permissions silently become orphaned.
3. `/yetki` must stay slash-only (opening a prefix surface gains no slot). `app_commands.Group`
   does not support an empty call; eight leaves in a single group are within Discord's 25-subcommand limit.

## 5. Result table

| Area | Previous upper slot | Next upper slot | Leaf (unchanged) |
|---|---|---|---|
| moderation | 22 | 9 (4 direct + `/ban` + `/timeout` + `/ses` + `/kanal` + `/kayit`) | 22 |
| automod | 1 | 1 (existing group exactly as is) | 6 |
| permissions | 4 | 1 (`/yetki`) | 8 |
| **Area total** | **27** | **11** | **36** |
| Bot overall (with FINAL-3 measurement) | 122 (100 global + 22 guild overflow) | 106 (100 global + 6 guild overflow) | — |

**Summary:** none of the 36 leaves is deleted; the FREQUENT four commands remain as direct slash,
the `ban`/`timeout` families continue with parameter filling in their own upper groups,
off-panel RARE/MEDIUM items are gathered under `/ses`, `/kanal`, `/kayit` and permissions under the single
`/yetki`; the area gains **16 upper-level slots** (**27 → 11**).
AutoMod is already a working example of this pattern so it does not change — the proposal is to apply its pattern
to permissions and to the off-panel moderation tail.

## 6. Final Plan summary (GROUP-1G — after the user correction)

The previous version's `/ceza` group was **removed**. Final structure:

- **Direct remaining (4 slots):** `/kick`, `/purge`, `/warn`, `/modpanel`
  (existing member picker/autocomplete and panel button paths preserved exactly).
- **`/ban` group (1 slot):** subcommands `ban`, `unban`, `softban` — subcommand +
  direct parameter; no panel/modal gate (the existing confirmation pattern continues in the `softban` leaf).
- **`/timeout` group (1 slot):** subcommands `timeout`, `untimeout` — subcommand +
  direct parameter; no panel gate.
- **Other groups:** `/ses` (6 voice leaves), `/kanal` (`olustur`/`sil`/`nuke`/`slowmode`),
  `/kayit` (`liste`/`uyarilar`/`uyari-sil`), `/automod` (as it currently is), `/yetki`
  (permissions' 8 leaves under a single upper).
- **Slot accounting:** old proposal `ban` (1) + `timeout` (1) + `/ceza` (1) = 3 slots →
  new `/ban` (1) + `/timeout` (1) = 2 slots; **an additional 1-slot gain**. Area total
  **27 → 11** (moderation 22 → 9, automod 1 → 1, permissions 4 → 1), all 36 leaves
  preserved. This area's standalone effect on the bot overall is 122 → 106 (guild overflow
  22 → 6); the combined final total of all groups is given in the parent card comment as 122 → 53.
- **Implementation notes remain valid:** on prefix name transition old names should remain aliases for a while;
  `command_permissions.command_name` rows must be mapped to the new canonical names
  (see §4 implementation notes). This card only updates the document; product code unchanged.
