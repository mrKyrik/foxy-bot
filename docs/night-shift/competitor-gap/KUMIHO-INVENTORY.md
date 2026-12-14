# Kumiho — Current Capability Inventory (evidence-backed)

Task COMP-2 (t_69ceca19). Baseline: local `main` merged first
(fast-forward to `fda6829`). No code changed. Report language: English.

## How to read this inventory

Every capability row carries its surface evidence. Citations:

- **S** = `docs/night-shift/ux-sim/SURFACE-en.md` (the help-surface
  snapshot a first-time user sees; its own header, L1-3, claims it
  contains the help menu, tour, every command, panel entries, sample
  errors, and the language flow).
- **K** = `docs/developer-guide/komutlar.md` (developer guide to the
  `Commands/` package; line numbers are that document's lines, and
  where it quotes a source reference such as `Commands/economy.py:90`
  that reference is kept).
- **E** = `locales/en.json` key (flattened dotted key).

Status marks:

- *(surface)* — directly visible on a named SURFACE section.
- *(doc)* — described in `komutlar.md` with quoted `Commands/*.py`
  references; consistent with the SURFACE listing of the same command.
- **unverified** — the tasked sources point at it but do not prove the
  detail; do not build competitor-gap claims on these rows without a
  follow-up check.
- **not found in tasked sources** — negative search result over
  SURFACE-en.md text and `en.json` values only; this is not an
  absolute claim about code outside those surfaces.

## Sources and count reconciliation

| Source | Size | What was extracted |
|---|---|---|
| `SURFACE-en.md` | 5,417 lines | §1 Help menu L5-878; §2 Tour L879-1052; §3 All commands L1053-4832; §4 Panel entries L4833-5329; §5 Sample errors L5330-5375; §6 Language flow L5376-5417 |
| `locales/en.json` | 3,196 flattened leaf keys | `cmd.*` = 329 keys across 309 distinct `cmd.<stem>` stems, incl. exactly 20 `cmd.*.desc` short-description keys. Other namespaces prove whole subsystems exist as copy: `setup` 353 keys, `economy` 400, `mod` 293, `leveling` 197, `forms` 145, `voice` 112, `ticket` 90, `giveaway` 105, `automod` 81, `logsys` 83, `perm` 67, `tour` 85, `help` 48 |
| `komutlar.md` | 3,396 lines | Per-file developer inventory of `Commands/`; its coverage note (L3394-3396) claims all 20 `Commands/` files (11,375 lines) are covered, with 3,720 unique `*.py:<line>` references resolved — treated here as a doc claim, not re-audited line by line |

Counts do not contradict each other once the unit is named:

- SURFACE §1 help categories (L17-26) sum to **124 help roots**:
  Management & Settings 19, Moderation 27, Permissions 5,
  Growth & Economy 16, Applications & Forms 5, Fun & Tools 38,
  General Tools 11, Private Voice Rooms 1, Support & Contact 1,
  General 1.
- SURFACE §3 has **303** `#### f.*` command entries grouped under
  **124** first-token roots (script count over L1053-4832); the
  difference is subcommands (e.g. `db` alone has 33 §3 entries,
  `log` 34, `level` 16, `yetki` 9).
- `en.json` has **309** `cmd.<stem>` stems because stems keep legacy
  and alias spellings as separate keys (e.g. `cmd.form_create` next
  to `cmd.form-olustur.help`), and **329** `cmd.*` keys because 20 stems
  also carry a `.desc` sibling (the CONF-2 short slash descriptions;
  the three English `.help` strings still over Discord's 100-char
  slash limit are `cmd.set.help` 166, `cmd.suggest.help` 190,
  `cmd.log-set.help` 154 — verified by script).

The three invocation forms are themselves a surfaced capability:
commands work as `f.<cmd>` prefix, as `/<cmd>` slash, or as
`@Kumiho <cmd>` mention (S L11-14, L889-891; `cmd.tur.help`).

---

## 1. Onboarding, help, tour, and language (i18n)

| Capability | Commands / surface | Evidence |
|---|---|---|
| Interactive help center: category select menu, per-category command lists with usage, prev/next paging | `f.help [command]`, `f.h` (S §1, L5-311) | S L7-30 (landing + controls), L31-311 (category pages); `cmd.help.help` = "Opens the help panel." (E) |
| Per-command detail pages reached from help (`f.help <command>`) | §1 "Category detail pages" and §1 "Group pages" | S L312-878; group pages at L509 (`f.automod`) … L861 (`f.yetki`) |
| Button-driven guided tour for new members: landing, 6 category steps (General, Fun, Economy, Leveling, Tickets, Moderation), safe "Try Example" previews, completion screen | `f.tur` / `/tur` (aliases `yardim-panel`, `rehber`, `baslangic`) | S §2 L879-1051; `cmd.tur.help` (E); K L288 (tour listed in General Tools) mirrored at S L288 |
| Welcome message to a joining member, with tour buttons attached; ephemeral (only the member sees answers); also points at `/tur`, `f.help`, `/language`, and the invite button | automatic on join; channel configurable via setup | S L881-892; welcome sub-view S L5161-5181 (see §2) |
| Language gate before the tour: pick a language first or skip and change later | tour flow; `/language` afterwards | S L5378-5387 (§6) |
| Per-member language choice (TR/EN/DE/FR) + reset to server default; admins additionally set the server default from the same panel | `f.language` / `/language` | S L5389-5415; `cmd.language.help` = "Open the language panel (ephemeral)." (E) |
| Server-default language as a setup system (members without a preference inherit it; factory reset does not delete it) | `/setup` → Language; `/language` → Server: … | S L5149-5160, L5412-5415; K setup flow L1338-1355 |

Caveat: the tour's Economy step names `/profile` (S L962), but no
`f.profile` entry exists in §3; the real leaf is `wallet profile`
(S L4527-4535, `cmd.wallet-profile.help` = "Shows your economy
profile."). **unverified** whether `/profile` is a registered alias
or stale tour copy.

## 2. Server setup wizard and logging

In-Discord, button/select/modal driven; entry point `f.setup`
(`cmd.setup.help`, E; S L791 group page, S L4963-4994 main menu).

| Capability | Surface / evidence |
|---|---|
| Setup main menu listing 12 systems with an installed/not-installed status summary: Log, Ticket, Private Voice Rooms, Level, Application (forms), Suggestion, AutoMod, Forum, Giveaway, Language, Welcome, Permissions | S L4963-4993 (menu), L5220-5236 (all-installed status after saving) |
| Per-system guided setup with Quick Setup / custom Save / factory reset paths | S §4 "Setup sub-views" L4995-5236; *(doc)* K L1338-1466 walks each wizard (`LogSetupView`, `TicketSetupView`, `VoiceSetupView`, `LevelSetupView`, form wizard, `SuggestionSetupView`, `AutoModSetupView`, forum/giveaway) |
| Welcome system setup: welcome channel (or automatic), custom text with `{member}`-style placeholders, default fixed text | S L5161-5181; *(doc)* welcome falls back DM → automatic channel (S L5163-5165) |

### 2a. Channel (Discord embed) logs — `f.log`

| Capability | Evidence |
|---|---|
| Log setup panel (`f.log` root) plus per-event channel/toggle commands; 23 toggles across 9 groups: text delete/edit, voice join/switch/stream, mod role/channel/msg, server update/emoji/role/perm, warn add/remove, ticket create/close, app create/accept/reject, invite create/use, role add/remove | S L696-713 (group page); `cmd.log-set.help` (E, lists the 9 log types); *(doc)* K L1234-1264 toggle table with `settings.py` column names |
| Quick Setup creates the whole log category + channels and turns every toggle on; detailed settings manage one toggle group at a time | S L4996-5015; *(doc)* K L1361-1369 |

### 2b. Database (dashboard) logs — `f.db` / `f.dblog`

| Capability | Evidence |
|---|---|
| Mirror panel showing the same 23 switches for the DB/dashboard log layer, kept in sync with the channel-log switches | S L537-553 (group page); `cmd.db.help` = "Shows the database & dashboard log switches." (E); *(doc)* K L1268-1307 |
| Query recent DB log records filtered by event type and/or user, with a limit | `f.dblog [event_type] [user] [limit=10]` — S L40; *(doc)* K L1301-1307 (`db_event_logs`, newest first) |

## 3. Moderation

Two surfaces onto the same bodies: direct commands and the button
`modpanel`. All moderation commands sit in the §1 Moderation
category (27 roots, S L75-131).

| Capability | Commands | Evidence |
|---|---|---|
| Ban / unban / softban (ban + purge recent messages + instant unban) | `f.ban`, `f.ban ban`, `f.ban unban`, `f.ban softban`, legacy `f.softban`, `f.unban` | S L80-108, L515-525; *(doc)* K L968-975 |
| Kick | `f.kick` | S L93; K L970 |
| Timeout with composite durations in the panel (`1d2h30m`), minutes-only on the command; remove timeout | `f.timeout`, `f.timeout timeout`, `f.timeout untimeout`, `f.untimeout` | S L107-109, L837-846; `cmd.timeout.help` + `cmd.timeout.desc` (E); K L974-975 |
| Purge (bulk delete, panel asks 1-500) | `f.purge` | S L97, L4881-4882; K L979 |
| Slowmode set/clear (`off`) | `f.slowmode`, `f.kanal slowmode` | S L105, L640-651; K L980 |
| Channel nuke (clone + delete old), create/delete channel | `f.nuke`, `f.create_channel`, `f.delete_channel`, `f.kanal olustur/sil/nuke` | S L85, L96; *(doc)* K L999-1003 |
| Room-lock note: "Lock / Unlock" appears only as a modpanel channel action | modpanel button | S L4839, L4849 — **unverified** as a standalone `lock` command; no such §3 entry exists |
| Warnings: warn a member, list a member's warns, delete a warn by id | `f.warn`, `f.warns`/`warnlist`, `f.clearwarn`, `f.kayit uyarilar/uyari-sil` | S L82, L128-129, L652-662; K L982-986 |
| Moderation history / records with period filters (7/30 days/all) | `f.modlogs`/`history`, `f.kayit liste` | S L94, L1021; K L1005-1007 |
| Voice moderation: mute/unmute, deafen/undeafen, disconnect, move — via `/ses …` and legacy `f.vmute` etc. aliases | `f.ses mute/unmute/deafen/undeafen/disconnect/move`, `f.v*` aliases | S L104, L116-121, L777-790; K L988-997 |
| Button moderator panel: member actions (kick/ban/softban/mute/unmute/unban/warn/history) and channel actions (purge/nuke/lock/slowmode), member-select → reason/duration form → confirmation step, Undo after ban/timeout | `f.modpanel` / `f.mod_panel` | S L4835-4961 (§4, incl. every confirmation and both Undo flows L4948-4961); K L1008-1056 |

## 4. Permissions and access control

| Capability | Commands | Evidence |
|---|---|---|
| Per-command role grants: grant a role the right to use a command, revoke it, list grants | `f.yetki` (`permission`) group: `rol-ekle`, `rol-kaldir`, `liste`; setup-panel equivalent (pick role + command + Save, capped option list, moderation roots first) | S L141, L861-878 (group page), L5182-5219 (setup Permissions sub-view); `cmd.yetki.help`, `cmd.rol-ekle.help` (E); *(doc)* K L1075-1106 |
| Disable/enable a command server-wide | `f.command-disable`/`komut-kapat`, `f.command-enable`/`komut-ac` | S L138-139; `cmd.command-disable.help` (E); K L1086-1087 |
| Web-panel access grants, separate from command permissions: add (role/member, read/write), remove, list | `f.panel-permission` group: `add`, `remove`, `list` | S L140, L742-753; `cmd.panel-permission.help` (E); K L1088-1091. The setup-panel copy explicitly states the two grant systems are different (S L5184) |
| Category permission sync: copy a category's overwrites to all channels under it; set a role's visibility on a category (and its channels) | `f.category-permissions`, `… set-role`, `… sync` | S L137, L526-536; `cmd.category-permissions.help`, `cmd.category-permissions-sync.help`, `cmd.set-role.help`, `cmd.category-permissions.desc` (E) |

## 5. AutoMod

| Capability | Commands / trigger | Evidence |
|---|---|---|
| Four toggleable filters: anti-link, anti-spam, anti-profanity, anti-zalgo | `f.automod antilink/antispam/antiprofanity/antizalgo [enable\|disable]`; bare `f.automod` opens the setup panel | S L80, L509-514, L1092-1130; `cmd.automod.help` (E); *(doc)* K L2786-2827 |
| Automatic enforcement on every message (and edit): delete offending message, timed warning/log embed; anti-spam additionally times the author out 10 minutes at ≥5 messages/4s | `on_message` listener, fixed order antispam → antilink → antiprofanity → antizalgo | *(doc)* K L2715-2784; surfaced to users in the tour (S L1022) |
| Link whitelist by domain (add/remove); invites are never whitelisted by this path | `f.automod whitelist add/remove <domain>`; `f.whitelistpanel` | S L130, L1124-1146; K L2829-2851 |
| Exemptions: staff (`manage_messages`) always exempt; a per-server ignored role exempt | listener guards | *(doc)* K L2724-2732 — note: no automod command writes `ignored_roles`; it is set via the setup panel's whitelist-role select (S L5111-5116; K L2865-2867) |
| AutoMod setup sub-view: log channel, whitelist role, per-filter toggles, "Max Security" quick setup | setup → AutoMod | S L5105-5124; K L1451-1459 |

Config storage is a JSON file (`Data/automod.json`), not SQL *(doc)*
K L2588-2596, L2853-2867 — an implementation fact a competitor
comparison may care about, stated here only as documented.

## 6. Leveling (XP)

| Capability | Commands | Evidence |
|---|---|---|
| XP for chatting (configurable min/max per message, default 15-25) and for voice time (1 XP per voice minute), with per-channel XP ignores and per-role XP multipliers that stack multiplicatively | automatic listeners; `f.level channel_set/channel_remove`, `ignore_add/ignore_remove`, `xp_rate_set`, `multiplier_add/list/remove` | S L673-695; *(doc)* K L353, L393-397, L470-484, L489-518 |
| Level-up announcements (card image, or text embed if Pillow is missing) in a configured announcement channel; role rewards granted at exact level thresholds (never revoked on level-down) | automatic; `f.level reward_add/list/remove` | *(doc)* K L455-466 (= `add_xp` flow), L522-547 (card rendering); S L5061-5076 (setup sub-view) |
| Rank card image (900×250) with per-user customization: rank background upload token, rank bar/name colors | `f.rank`, `f.level rank_bg`, `f.level rank_color`, `f.level` member panel (admins get the setup panel instead) | S L162, L172, L979-981; `cmd.level.help` (E); *(doc)* K L489-547. **unverified:** the rank-bg upload endpoint URL (K L511 is truncated at `https://kyrik.duck…` in the doc) |
| XP and voice-time leaderboards (paginated image views) | `f.leaderboard`, `f.leaderboard xp`, `f.leaderboard voice` | S L161, L663-672; K L513-514, L541-565 |
| Admin XP correction: add/remove XP (multi-level up/down arithmetic), also via the level panel's member modal | `f.level add/remove @user` | *(doc)* K L366-391 (formula `100*L²+100`), L515-516; S L5063 |
| XP multiplier removal panel (Select instead of typing) | `f.carpanpanel` | S L148 |

## 7. Economy

SQLite-backed wallet/bank/inventory per guild+user *(doc)* K L116-136.
All amounts are virtual coins (tour copy says so explicitly, S L958).

| Capability | Commands | Evidence |
|---|---|---|
| Wallet/bank balance, deposit/withdraw (amount or `all`), pay another member, economy profile + statistics, cooldown overview | `f.wallet`/`balance`/`bal`, `f.wallet deposit/withdraw/profile/leaderboard/cooldowns`, `f.pay`/`give` | S L164, L174, L847-860; *(doc)* K L196-202, L244-249 |
| Income: daily reward (24h), work (30m, item multipliers), beg (30s, 60% success) | `f.daily`, `f.work`, `f.earn beg` | S L149-150; K L204-210 |
| Gathering mini-loop gated by tools: fish (rod), hunt (rifle), mine (pickaxe) — weighted loot tables, own cooldowns | `f.earn fish/hunt/mine/crime` | S L554-566 (group page); *(doc)* K L212-218, L241 |
| Crime (risk/reward) | `f.earn crime` | K L241 (60% success, wallet-scaled penalty) |
| Shop of 15 items, buy/sell (32 sellable items), inventory view/use (padlock shields robberies; scratch cards pay out on use) | `f.market`/`shop`, `f.market buy/sell`, `f.inventory`/`inv`, `f.inventory use` | S L163, L252… L714-724, L630-639; *(doc)* K L220-228; full priced item list incl. perks at S L5249-5265 |
| Economy button panel: Buy / Sell Item / Balance / Inventory with item select, quantity and confirmation in-panel | `f.econpanel` | S L151, L5238-5271 (§4) |
| Gambling: slots, heads/tails, roulette, blackjack (hit/stand vs dealer), high/low card, scratch cards — bet-first deduction, animated results | `f.gamble gamble/slots/roulette/blackjack/highlow/scratch` | S L153, L602-615; *(doc)* K L230-242 (payout tables quoted there) |
| Robbery (`f.social rob`) blocked by the padlock item; marriage/divorce (`f.social marry/divorce`, target confirms yes/no in-chat) | `f.social` group | S L173, L800-810; K L244-258 |
| Purchased perks: custom role color (hex, role must sit below the bot) and custom profile title (≤50 chars) | `f.perk color/title` | S L165, L754-763; *(doc)* K L188-194 |
| Virtual farm: plant (wheat/carrot/melon seeds), water, harvest, status — growth timers per crop | `f.farm plant/water/harvest/status` | S L152, L567-578; K L266-275 headings + L125 constants |
| Trivia correctly answered pays 100 coins into the wallet | `f.trivia` (Fun category, economy-coupled) | *(doc)* K L790-802 |
| Owner-set economy bans block all economy commands (`eco_bans` check in the cog) | `f.ecoban/ecounban` (see §14) | *(doc)* K L122, L158 |

## 8. Support tickets

| Capability | Surface | Evidence |
|---|---|---|
| Admin setup panel: ticket category, log channel, support role; Quick Setup; "Send Support Panel" posts the member-facing panel | `f.ticket`, `f.ticket setup` | S L303, L825-836, L5288-5308; *(doc)* K L1645-1656, setup wizard K L1371-1379 |
| Member opens a ticket from the panel button → reason modal → private channel (hidden from `@everyone`, visible to owner/support/admins), numbered `ticket-001-…`; max 3 open tickets per member | panel button, `🎟️ Open Ticket` | S L5309-5319; *(doc)* K L1657-1676 |
| Staff claim: Claim button moves channel permissions to the claimer, disables itself, announces in-channel; second claim rejected | ticket panel button | *(doc)* K L1678-1691; surfaced at S L5298 |
| Add/remove a member to/from an open ticket channel | `f.ticket add/remove @user` | S L5297; K L1651-1652 |
| Close with confirmation; HTML transcript (last 1000 messages, image attachments embedded as base64) DM'd to the owner and posted to the log channel; channel deleted after 5s | close button flow | *(doc)* K L1693-1716; ghost-ticket cleanup task K L1734-1745 |

## 9. Forms / applications

| Capability | Commands / surface | Evidence |
|---|---|---|
| Three form types: (1) normal application → staff review, (2) role-selection → auto-role on approval, (4) automatic publish ("confession") to a publish channel with optional auto-approve | `f.form olustur` (types 1/2/4 only) | *(doc)* K L1885-1895, L1417-1423; S L182-186 category page |
| Create form: id + title + type + up to 5 questions (+ target channel/roles per type), via command shortcut or the 5-step setup wizard (init modal → type select → channel/role selects → questions modal → summon) | `f.form_create`/`form_olustur`; wizard from `f.setup` → Application System or `f.form` panel | S L183; *(doc)* K L1403-1441 |
| Post the trigger message/button into a channel; members fill it via modal; 20s resubmit cooldown | `f.form_send_message`/`form mesaj`, "Fill Out the Form" button | S L185, L5322-5326; *(doc)* K L1897-1930 |
| Staff review on the submitted embed: Approve/Reject buttons (admin or form-admin role) with optional reason modal; decision DM'd to the applicant; role grant (type 2) or publish (type 4) on approval; "Open Ticket" escalation button; admin-settings button to set form-admin roles | review panel on the log embed | *(doc)* K L1931-1941; S L5323-5326 |
| Delete a form (command or Select-based panel, no id typing) | `f.form_delete`, `f.formpanel` | S L184, L186 |
| Quick Setup creates a ready staff-application form (`yetkili-alim-1`) | setup → Application System | S L5077-5090; *(doc)* K L1432 |

## 10. Private voice rooms

| Capability | Surface | Evidence |
|---|---|---|
| Join-to-create: joining the hub channel creates (or reopens) the member's personal voice room, moved automatically; room deleted when it empties | hub listener; setup via `f.room-setup`/`oda-kurulum` or setup wizard Voice sub-view | S L296, L917, L5036-5054; *(doc)* K L2080-2119 |
| Owner-only in-room control panel: rename (cooldown), user limit 0-99, bitrate step-up, lock (connect off for `@everyone`), hide (view off), kick member, transfer ownership, whitelist/banlist user selects | panel buttons/selects/modals in the room's text chat | *(doc)* K L2129-2136, L2146-2168 |
| Per-user saved room defaults (name, limit, bitrate, locked, hidden) reapplied next time | `private_voice_settings` | *(doc)* K L2109-2114 |
| Room activity timeline: a master embed in the log channel tracks setting changes and join/leave/camera/stream events; admins get an analysis + force-delete panel | master embed + admin panel button | *(doc)* K L2170-2176, L2150-2151 |
| Orphan cleanup deletes empty leftover room channels in the hub category | background task | *(doc)* K L2224 (also flags the risk scope) |

Caveat from the doc: whitelist/banlist live only in channel
overwrites and do not carry to the member's next room (K L2217).

## 11. Giveaways

| Capability | Commands | Evidence |
|---|---|---|
| Start a giveaway (duration + prize), shown with a Discord relative-time end; members enter by 🎉 reaction | `f.giveaway start`, aliases `gway`/`cekilis` | S L276, L616-629; *(doc)* K L2312-2319; tour S L942 |
| Button start panel: channel + duration/prize form + confirm, no command typing | `f.giveawaypanel` | S L277, L5272-5287 (§4) |
| End early by message id; reroll a finished giveaway; list this server's active giveaways | `f.giveaway end/reroll/list` | S L616-629; *(doc)* K L2321-2341 |
| Automatic ending by a background loop | task loop over `Data/giveaways.json` | *(doc)* K L2287-2302, L2346 |

Caveats *(doc)* K L2348-2352: `start` fixes a single winner (no
winner-count parameter); reroll draws `random.choice` over all
entrants and can re-pick the previous winner; state is a JSON file
rewritten whole-cloth without a lock.

## 12. Suggestions

| Capability | Commands | Evidence |
|---|---|---|
| Submit a suggestion → pending card embed in the configured channel with 👍/👎 reactions | `f.suggest <text>` (`oneri`) | S L287, L811-824; *(doc)* K L2387-2394 |
| Staff review: approve / deny / consider, each with an optional reason appended to the card as staff feedback | `f.suggest approve/deny/consider <id> [reason]` | *(doc)* K L2401-2413 |
| Set the suggestion channel; bare `f.suggest` opens the setup panel for `manage_guild` holders | `f.suggest channel` | K L2396-2399, L2426-2430 |
| Review panel listing pending suggestions in a select menu (approve/reject/consider without ids) | `f.oneripanel`/`suggestpanel` | S L278 |

Caveat *(doc)* K L2453, L2460: no code counts the 👍/👎 votes and no
DM is sent to the suggestion author on a decision — votes are
reactions only, decisions are manual.

## 13. Forums

| Capability | Commands | Evidence |
|---|---|---|
| Create a forum channel; open a post in it (title + content); delete a forum channel | `f.forum create/post/delete`, legacy `f.forum_create` etc. | S L49-53, L591-601; *(doc)* K L2481-2545 |
| Delete via a confirmation panel (pick channel → confirm by typing its name) | `f.forumpanel` | S L53 |
| One-click forum quick setup in the setup wizard | setup → Forum Systems | S L5125-5136; *(doc)* K L1463 (setup creates the channel, stores nothing) |

## 14. Owner (bot-operator) administration

| Capability | Commands | Evidence |
|---|---|---|
| Mint/remove economy coins for any user | `f.givemoney`/`ecogive`/`mint`, `f.takemoney`/`ecotake` | S L54, L73; *(doc)* K L3201-3219 |
| Ban a user from the economy system / from the whole bot, and undo both (global ban tables, not per-guild) | `f.ecoban/economyban`, `f.ecounban`, `f.botban`/`banbot`, `f.botunban` | S L37-42; *(doc)* K L3221-3253. Note K L3248: enforcement of `bot_bans` outside the owner file is stated as not verified there — surface shows the ban commands exist; end-to-end blocking is *(doc)* for economy (`eco_bans` cog check, K L122) and **unverified** for `bot_bans` from these sources |
| Sync slash commands to the current server (global commands copied guild-locally, then synced) | `f.sync` / `f.owner` group | S L65, L730-741; *(doc)* K L3255-3260 (guild-only sync; no global sync call) |
| Resync every member's roles into the DB/cache backing the web UI bars, respecting the `mod_role_on` kill-switch | `f.sync_roles`/`rol_senkronize`/`rolesync`; also `f.setup sync-roles` | S L66; *(doc)* K L3312-3322 |
| List bot owners (from the `OWNER_ID` env var) | `f.owners` | S L285; *(doc)* K L2915-2926 |

## 15. Fun, interactions, and games

Category page evidence: S L188-267 (Fun & Tools, 38 roots).
External API routing *(doc)* K L851-865.

| Capability | Commands | Evidence |
|---|---|---|
| GIF reaction actions with a target member (or a member-picker menu when omitted): hug, pat, kiss, cuddle, bite, punch, poke, lick, boop, tickle, wave, highfive, cry, laugh, blush, dance, slap (with reason), yeet | `f.hug` … `f.yeet` (16+ actions) | S L193-267 passim; *(doc)* K L804-849 (per-command table; GIFs from nekos.best / otakugifs.xyz with fixed Giphy fallbacks, K L855-857) |
| Fun panel: action+member select, 8-ball and dice modals in one panel | `f.funpanel` | S L217 |
| Text toys: magic 8-ball (local answer list), mocking-spongebob case (incl. reply-target), love meter, say (bot speaks; webhook impersonation path for authorized callers) | `f.8ball`, `f.mock`, `f.love`, `f.say` | S L193, L233, L241, L255; *(doc)* K L686-733. Caveat K L705: the plain (non-impersonation) `say` path authorization differs from the impersonation path — flagged, not re-verified here |
| Counter meters: how-gay, how-autistic, IQ (IQ is seeded by user+day, stable within a day) | `f.howgay`, `f.howaustic`, `f.iq` | S L219-222; *(doc)* K L747-753 |
| Chance games (no economy): coin flip, dice roll (arbitrary sides), rock-paper-scissors, choose-between-options | `f.coinflip`/`cf`, `f.roll`/`dice`, `f.rps`, `f.choose`/`choice` | S L198, L205, L253-254; K L773-780 |
| API content: random meme (meme-api.com), cat/dog pictures (TheCatAPI / dog.ceo), useless fact (with built-in fallbacks), joke (JokeAPI safe-mode), trivia quiz (Open Trivia DB, 15s to answer A-D) | `f.meme`, `f.cat`/`meow`, `f.dog`/`woof`, `f.fact`, `f.joke`, `f.trivia` | S L197, L209-210, L229, L234, L258; *(doc)* K L755-802, endpoint table L855-864 |
| Ragebait points: add points to a member, set/remove, top-10 leaderboard (SQLite `ragepoints`) | `f.rage`, `f.rage add/list/remove/set` | S L246, L764-776; *(doc)* K L735-745 |

## 16. NSFW commands — troll replies only

`f.nsfw` and `f.nsfw bdsm/hentai/feet/rule34` exist in the Fun &
Tools category (S L242, L725-729; `cmd.nsfw.help` and friends, E),
but *(doc)* K L3268-3298 is explicit: the module "does not produce
real content; all commands return mocking/troll replies" from a
fixed 8-quote list, with no channel-is-NSFW, age, or role check.
Any competitor comparison must not count this as NSFW content
delivery.

## 17. General utilities / info

| Capability | Commands | Evidence |
|---|---|---|
| Latency ping (with live/unmeasured states surfaced in the tour) | `f.ping` | S L286, L930-931, L1048-1050; *(doc)* K L2906-2913 |
| Bot info: version, uptime, latency, system usage | `f.about`/`botinfo`/`stats` | S L273; K L2954-2980 |
| Avatar (server + global, links and image), profile banner image | `f.avatar`/`pfp`, `f.banner` | S L274-275; *(doc)* K L2928-2952 |
| Detailed user info (join date, roles, …) | `f.userinfo`/`ui`/`whois` | S L289; *(doc)* K L2981-3003 |

## 18. Web panel / dashboard — pointers only (details unverified)

The tasked sources prove a web surface *exists and is wired into
the bot*, but they do not inventory it (that lives in
`docs/developer-guide/web-panel.md` / `web-api.md`, outside this
task's source list):

- The setup sub-views for Applications, Forums, and Giveaways route
  their "Detailed Settings" to a "Web Dashboard" option (S L5082,
  L5130, L5142; K L1461-1466 calls the same dropdowns `web`-only).
- The `db`/`dblog` layer is explicitly the dashboard log layer (§2b).
- Panel access is its own permission system with read/write levels
  (§4, `panel_access_controls`).
- Level rewards can also be managed "(Visit the Web Panel…)"
  (S L5076).
- **unverified:** every concrete dashboard page, page-per-feature
  coverage, and any dashboard-only capability (e.g. web-driven form
  actions are hinted by K L1897 "command and web action" trigger
  flow and the `web_actions` table at K L1427-1428, but not
  inventoried here).

## 19. Error and safety UX surfaces

Sampled error embeds are themselves surfaced behavior (S L5330-5375,
SURFACE §5): command-not-found with a help hint and an "Example
usage" button (L5332-5337); permission-denied naming the missing
Discord permission (L5339-5345); special-role-required denial
pointing at the Web Panel grant (L5347-5352); missing-argument
embed quoting the exact usage line (L5354-5361); cooldown embed
with remaining time (L5363-5368); and a domain guard surfaced
mid-flow — a level role reward at/above the bot's top role is
rejected and not saved (L5370-5375).

## 20. Not found in the tasked sources

Scripted search over SURFACE-en.md text and all `en.json` values
(zero hits each): music/audio playback, queues/playlists, Spotify
or YouTube playback, premium tiers or billing/paywalls, AI/LLM
features, reminders/scheduling, polls as a bot feature (only the
Discord permission names `errors.permissions.create_polls` /
`send_polls` exist), reaction-roles, auto-role on join, birthdays.
These are recorded as **not found in tasked sources**, so a
competitor-gap pass should re-check code before claiming absence.

## 21. Known limitations stated by the developer guide

Worth carrying into any gap analysis verbatim from `komutlar.md`
(each is the guide's own risk note, not this inventory's finding):

- AutoMod `log_channels`/`ignored_roles` are never written by the
  automod commands themselves (K L2865-2867).
- Suggestion votes are never counted; decision DMs are never sent
  (K L2453, L2460).
- Giveaway reroll can re-select the previous winner; JSON state has
  no lock (K L2349-2350).
- `say`'s plain path has a weaker authorization condition than its
  impersonation path (K L705).
- NSFW commands return troll quotes with no NSFW-channel check
  (K L3278).
- Setup factory resets are partial in places: level reset leaves
  `level_multipliers` behind (K L1399); ticket/log resets delete
  rows but not Discord channels (K L1363, L1378).
