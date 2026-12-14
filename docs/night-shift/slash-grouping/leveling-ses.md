# GRUP-3: leveling + private voice — slash grouping proposal

Scope: `Commands/leveling.py` (rankpanel, level group) + `Commands/private_voice.py`.
Type: RESEARCH + proposal. Product code did not change in this card; the sole output is this document.

**Counting method (evidence):** The inventory was counted not from this worktree's files,
but from the output of `git show main:<dosya>`. Rationale: this branch is 263
commits behind `main`, and `main` has an additional prefix-only `carpanpanel` command
(below). Decorators were enumerated one by one with grep/AST in the `main` versions.
Line numbers belong to the `main` versions (leveling.py 1956 lines, pv 873 lines).

Slot rule reminder: the Discord limit (global 100 + 22 overflowing to guild,
total top-level 122) counts only **top-level** slash commands; subcommands/groups
do not consume a top slot. A hybrid command also works under the same name in prefix
(aliases do not consume slots). Therefore, a "slot gain" comes only from merging/removing
top-level commands; editing subcommands does not gain a slot,
it only shortens typing depth. The repo total is already full at 122/122
(`tests/test_slash_global_limit.py` pins GLOBAL 100 + overflow = 122;
`main.py` FINAL-3 overflow mechanism).

---

## 1) CURRENT INVENTORY (counted from the main ref)

### 1.1 `Commands/leveling.py` — top-level slash slots: 5

| # | Slash path | Prefix path | Type | Permission | Cooldown | Line (main) |
|---|---|---|---|---|---|---|
| 1 | `/rank [üye]` | `rank` | hybrid_command | `public` | 1/5s user | 751 |
| 2 | `/rankpanel` | `rankpanel` (alias `rank_panel`) | hybrid_command | `public` | 1/5s user | 791 |
| 3 | `/level` (group, bare call opens the setup panel) | `level` | hybrid_group | (in subcommands) | — | 820 |
| 4 | `/leaderboard_xp` | `leaderboard_xp` (+4 aliases) | hybrid_command | `public` | 1/5s user | 1247 |
| 5 | `/leaderboard_voice` | `leaderboard_voice` (+5 aliases) | hybrid_command | `public` | 1/5s user | 1273 |

Prefix-only top-level command (does NOT consume a slash slot):

| # | Slash | Prefix (`f.`) | Type | Permission | Line |
|---|---|---|---|---|---|
| 6 | — | `carpanpanel` (aliases `multiplierpanel`, `carpan_panel`) | `@commands.command` | `owner` | 1001 (only on `main`) |

### 1.2 `/level` subcommands — 15 leaves (+2 intermediate group headings)

They do not consume a top slot. A bare `/level` call opens the LevelSetupView panel
(§4). The two intermediate groups (`channel`, `xp_rate`) show an info embed on a bare call.

| Group | Leaf subcommands (slash = prefix) | Permission note |
|---|---|---|
| Reward | `reward_add`, `reward_remove`, `reward_list` | owner + `default_permissions(administrator)` |
| Multiplier | `multiplier_add`, `multiplier_remove`, `multiplier_list` | owner + admin |
| Exemption | `ignore_add`, `ignore_remove` | owner + admin |
| Announcement channel | `channel set`, `channel remove` (depth 2) | owner + admin |
| XP range | `xp_rate set` (depth 2) | owner + admin |
| Personal appearance | `rank_bg`, `rank_color` | **public** (inside the admin group — inconsistency, §2) |
| Manual XP | `add`, `remove` | admin (`has_permissions` + default_permissions) |

Leaf count: 3+3+2+2+1+2+2 = **15**. Intermediate group headings: 2 (`channel`, `xp_rate`).

### 1.3 `Commands/private_voice.py` — top-level slash slots: 1

| # | Slash path | Prefix path | Type | Permission | Line (main) |
|---|---|---|---|---|---|
| 1 | `/oda-kurulum` | `oda-kurulum` (alias `oda`) | hybrid_command | `owner` (`kumiho_check(default_access="owner")`) | 536 |

It has NO subcommands (0). None of the room actions is a command; all are in the in-channel
permanent panel (`PrivateVoiceView`, `timeout=None`, sent automatically when a room is created,
rejected for non-owners via `interaction_check`):

- Owner panel — **9 actions**: Kilitle, Gizle, İsim Değiştir (modal),
  Kişi Limiti (modal), Ses Kalitesi, Üye Çıkar (select), Odayı Devret
  (select) + Whitelist select + Banlist select.
- Admin panel — **2 actions**: "Oda Durumunu Çek" (button in the master embed
  -> status embed) and "Odayı Zorla Sil" there.
- The `/oda-kurulum` body opens the `Commands/administration/setup.py:VoiceSetupView`
  panel (hub/category selects + Kaydet/Hızlı Kurulum/Sıfırla).

### 1.4 Totals (two files)

| Item | Count |
|---|---|
| Top-level slash slots (share of the limit) | **6** (5 leveling + 1 private_voice) |
| Paths callable via slash | **23** (leveling 22: 4 single + bare /level + 15 leaves + 2 bare intermediate groups; pv 1) |
| Paths callable via prefix | **24** (slash 23 + prefix-only `carpanpanel`) |
| `/level` leaf subcommands | 15 |
| Panel actions (not commands) | leveling RankPanelView 8 buttons + LeaderboardView 3 pagination; pv owner 9 + admin 2 |

Aliases are not included in the count (one path, multiple spellings).

## 2) CLASSIFICATION — with evidenced proxies

**DB usage statistics: NONE.** The code was searched for a command-usage counter
(`command_usage`/`usage_stats`/`command_stats`): none found; the DB has a command
inventory table (`bot_commands_registry`, main.py), but that is a registry,
not a usage counter. There is also no `.db` file in the worktree. Therefore,
the classification is based on the **code proxies** below (all evidenced in §1):

- **Cooldown presence/duration:** a 5s user cooldown = "frequently repeated
  read command expected"; no cooldown means either a rare setting or that the ceiling is
  elsewhere.
- **Permission layer:** `public` = everyday work for everyone; `owner`+admin =
  setup/setting (rare).
- **Action vs. setting:** showing a card/ranking (reading) is frequent; `*_add/*_set` settings
  that write to the DB are rare.
- **Panel access too:** if the same job is also bound to a panel button, the slash
  entry point alone carries no value (duplicate entry).
- **Ephemeral/visibility:** `/rank` and the leaderboards are public (`ephemeral=False`,
  card is printed to chat) = showcase work; settings are ephemeral.

| Command | Class | Rationale (proxy) |
|---|---|---|
| `/rank` | **FREQUENT** | public, 5s cooldown (repeat-call design), public card output, quick to fill with no parameter / 1 parameter. XP is gained in a command-less listener; `/rank` is its reading end. |
| `/leaderboard_xp`, `/leaderboard_voice` | MEDIUM | public + 5s cooldown but viewed less often than `/rank`; parameterless, both use the same pagination view (only the query differs — in code a single `_leaderboard_view` feeds both). |
| `/level add`, `/level remove` | MEDIUM | admin action, parameterized (member+amount). Panel copies exist (RankXpModal, setup XPManageModal), but slash parameter filling + autocomplete is faster than the modal confirmation step. |
| `/level rank_color` | MEDIUM (cosmetic) | public but in the admin group; a panel copy exists (RankColorModal). Not frequent, but still a quick single-parameter job. |
| `/level rank_bg` | RARE | 10s cooldown, every call produces a one-time 15-minute web token; cosmetic. |
| `/level reward_*`, `multiplier_*`, `ignore_*`, `channel set/remove`, `xp_rate set` (11 leaves) | RARE (setting) | owner+admin default_permissions, writes DB settings; panel copies already exist in the setup panel (reward/multiplier add buttons, channel/ignore selects). |
| `/rankpanel` | RARE (panel entry) | It does no work itself; it opens a panel. All 8 of its buttons are bound to another primary path (§3.2 table) — a pure duplicate entry point. |
| `carpanpanel` (prefix-only) | RARE (panel entry) | Panel copy of `multiplier_remove`; it does not consume a slash slot but is a second entry point. |
| `/oda-kurulum` | RARE (setup) | owner-only, one-time system setup; the body already opens a panel. |
| Room panel actions (9 owner + 2 admin) | **FREQUENT but must stay on the panel** | Jobs repeated while a room is open (kilitle/gizle/at/isim) — but the context is the channel itself; the panel is permanent with `timeout=None` and embedded in the channel embed. If they were slash, they would require a channel parameter + ownership check. |

## 3) GROUPING DESIGN

### 3.1 Proposed top-level tree (6 slots → 4 slots)

```
BEFORE (6 top slots)            AFTER (4 top slots)
─────────────────                ──────────────────
/rank                ───────►    /rank                       (FREQUENT, as-is)
 /rankpanel          ── REMOVE   (panel connects to the bare /level member flow with 0 slots, §4.2)
 /level (grup)       ───────►    /level (grup)               (15 leaves as-is; the index is shortened by the §3.3 fix)
/leaderboard_xp      ──┐
                      ├──►       /leaderboard xp | voice    (MEDIUM, 2 slots → 1 slot)
 /leaderboard_voice   ─┘
/oda-kurulum         ───────►    /oda-kurulum                (RARE, as-is: single entry panel)
carpanpanel (prefix)── REMOVE   (prefix path; stays under multiplier_remove)
```

**Gain: 2 top-level slots** (the rankpanel + leaderboard merger). Since the repo total is
122/122 full, these 2 slots relieve pressure on the global pool/overflow;
they open up 2 slots for other groups that want to add new commands (e.g. new panel cores).
Nothing more than this honestly comes out of this area: the 15 leaves under `/level` already
do not consume slots, and `/oda-kurulum` is a single slot and
the sole entry to the setup panel.

Rejected alternatives:
- Demoting `/rank` to a `/level rank` subcommand: gains 1 more slot but
  buries the FREQUENT showcase command under an admin-group name; the member's first command in mind is
  `/rank`. Not accepted.
- Keeping `/rankpanel` and deleting the `rank_bg`/`rank_color` leaves: gains 0 slots
  (leaves are free), preserves discoverability but gives no saving. Not accepted on slot grounds; the discoverability loss is
  covered by the member
  flow in §4.2.
- Promoting the room actions (kilitle/gizle/...) to slash: would require +9 slots,
  and would have to carry the context (open room) as a parameter. Not accepted.

### 3.2 FREQUENT/MEDIUM equivalents for the 8 buttons if `/rankpanel` is removed

RankPanelView (main:1651+) buttons are mapped one by one to a primary path:

| Panel button | Primary path (after removal) | Equivalent class |
|---|---|---|
| 🎖️ Rank Kartım | `/rank` | FREQUENT |
| 📊 XP Durumum | `/rank` (XP progress in the card embed) | FREQUENT |
| 🏆 Liderlik Tablosu | `/leaderboard xp` | MEDIUM |
| 🎨 Renk Değiştir | `/level rank_color` | MEDIUM |
| 🖼️ Arkaplan Yükle | `/level rank_bg` | RARE |
| 🎁 Rol Ödülü Ekle (admin) | `/level reward_add` | RARE setting |
| ⚡ XP Ekle / ➖ XP Çıkar (admin) | `/level add` / `/level remove` | MEDIUM |

No loss of capability: the panel was only a second entry point.

### 3.3 Fixes inside `/level` (does not gain slots, shortens typing)

- Flatten the `channel` and `xp_rate` intermediate groups: `channel_set`,
  `channel_remove`, `xp_rate_set` as single-level leaves. Rationale:
  while the other 12 leaves are single-level, requiring two tokens for these 3 is inconsistent;
  the bare-call notification of the intermediate groups (2 embeds) also disappears.
  Slot effect 0, discoverability effect is not less than zero, but cost to the user is
  also zero (same commands, shorter path).
- `rank_bg`/`rank_color` being public contradicts their reason for staying in the admin group;
  as group policy, either these are removed from `/level` or
  a bare `/level` call is also opened to the member flow (§4.2). Proposal: they stay,
  the top group's name is "seviye sistemi" — personal appearance is also part of the system;
  but `kumiho_check("public")` is preserved exactly, admin status does not contaminate these two leaves
  (already so).

## 4) DESIGN DECISION FOR EACH GROUP (parameters or panel?)

### 4.1 `/rank` — direct slash parameters (NO panel)

The member enters the command, fills the `üye` parameter (empty = self), and the card is printed.
Why: FREQUENT class. Opening from a panel would mean 2 clicks + 180s timeout; slash
parameter filling with native autocomplete is a single move. Public output
(`ephemeral=False`) is the chat showcase, so it does not want the panel's ephemeral
coverage either.

### 4.2 `/leaderboard` and RankPanel — subcommand directly, panel only as result view

- `/leaderboard xp|voice`: a subcommand is chosen, no parameters; the result
  is the `LeaderboardView` pagination panel — **this is not an entry panel,
  it is a result view** (previous/next/"Beni Bul" buttons on top of the list).
  The entry itself stays in slash; gathering everything into a single panel, modpanel-style,
  would slow down leaderboard browsing here.
- Bare `/level`: current behaviour (admin setup panel) is preserved; the panel is
  the right tool for discovering RARE settings. **Phase-2 proposal:** if a non-admin user
  types `/level`, RankPanelView opens (condition: guild_permissions).
  Thus the discoverability value of the removed `/rankpanel` is carried with 0 new slots and
  the colour/background shortcuts in the member panel do not disappear. (The admin panel and
  the member panel are two faces of the same top-level command; changing by user
  happens with a single condition in the `invoke_without_command` body — this design decision is not
  encoded in this card; if implemented, it will be a separate card.)

### 4.3 `/level` leaves (settings) — direct subcommand parameters

Each leaf fills its own parameters (role/channel/member native selections,
level/multiplier/amount numbers). Why not a panel: (1) settings are one by one and
idempotent; the panel's Kaydet/Hızlı/Sıfırla flow is good for bulk setup but
slow for changing a single setting; (2) `default_permissions(administrator)` is
visible in slash, permission in a panel is invisible; (3) panel copies
(LevelSetupView selects/modals, the `carpanpanel` flow) can already remain as a second path
— but separate entry commands such as `carpanpanel` are
removed, panel paths are fed from inside the existing panel bodies.
XP `add/remove` in particular must not be made panel-only: modal+confirmation is two-stage
and has a wide error surface; parameterized slash is single-stage.

### 4.4 `/oda-kurulum` — single entry, opens embed/panel (current behaviour exactly)

Setup is RARE and owner work; the body opens the VoiceSetupView panel, no new
parameter is added to slash. Rejected: the `/oda kurulum` group (same 1 slot,
extra token). The 9 owner + 2 admin actions inside the room are **never promoted to slash**:
the panel is already inside the room, permanent (`timeout=None`), context is
`interaction.channel`, ownership is in `interaction_check`. These are the canonical example of the FREQUENT jobs'
"must stay on the panel" rule: channel context cannot be
carried by a parameter.

## 5) CONCLUSION TABLE

| | Before | After | Delta |
|---|---|---|---|
| leveling top-level slash slots | 5 | 3 (`rank`, `leaderboard`, `level`) | −2 |
| private_voice top-level slash slots | 1 | 1 (`oda-kurulum`) | 0 |
| **Combined top-level slots for the area** | **6** | **4** | **−2** |
| Slash paths | 23 | 20 (rankpanel −1, leaderboard tops descended to leaves 0 net, interim-group bare calls −2, bare /level preserved)* | −3 paths |
| Prefix paths | 24 | 20 (carpanpanel −1, rankpanel path −1, interim-group bare calls −2)* | −4 paths |
| `/level` leaves | 15 | 15 (3 flattened) | 0 |
| Repo total top-level (100 global + overflow) | 122/122 | 120/122 | 2 slots of breathing room |

\* Path calculation: `/leaderboard_xp` + `/leaderboard_voice` tops
become the two leaves of `/leaderboard xp|voice` (the number of paths stays the same).
Lost paths: `/rankpanel`, bare `/level channel`, bare `/level xp_rate`;
and on prefix also `carpanpanel`. None carries a primary capability
(§3.2, §4.3).

**Proposed implementation order** (outside this card's scope, no code change):
1) Retire the `/leaderboard` group + the two old commands with alias/prefix compatibility;
2) Remove the `/rankpanel` top-level, add the §4.2 member-flow condition;
3) Flatten `channel`/`xp_rate`;
4) Remove the `carpanpanel` prefix entry (panel flow continues from inside the setup body);
5) Verify with `tests/test_slash_leveling.py` + `tests/test_slash_ozel_ses.py` parity +
   global limit test (the 122 constant is updated to 120).

---
**Final Plan approval (GRUP-3G, t_6d01d961, 2026-12-12):** This document is marked as the final plan for the leveling + private voice area; the area's top-level slash slots did not change (**6 → 4**, §3.1 and §5). Implementation is done with separate code cards; this approval does not change product code.
