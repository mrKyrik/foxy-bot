# I18N-2: Research on making prefix command names English

- **Card:** t_c17ec5d9 (I18N-2) · **Type:** doc-only research, no product code changes
- **Snapshot:** this worktree's HEAD is `ec321a4`; method is in §1 below — after merge the inventory must be
  rerun (especially the proposed `/help` + `/tur` in the GRUP branch do not yet exist in this tree).
- **Design capital (binding):** all command names (prefix + slash) stay **English**;
  descriptions and bot responses will be in the user's language. Language chain: user preference
  (`/language`) > server default > English.

## 0. Summary / verdict

1. A total of **299 command definitions** were scanned. Only **23 definitions** have a Turkish primary name (+ 2 slash group names
   = 25 name surfaces); the rest are already in English. The problem is not "all prefixes are Turkish", but **a cluster of Turkish-named administration commands confined to 5 files**.
2. Of the Turkish names, **8 are hybrid** (prefix+slash share the same name — a single rename fixes both surfaces),
   **3 are prefix-only shortcuts**, **12 are slash-only** (the actually fragile group: there is no alias concept in slash).
3. **Zero-breaking is technically impossible for a slash rename:** when a Discord app-command name changes,
   the old name disappears after sync, and there is no redirect/alias. The prefix side can be preserved without issue via aliases.
   Recommendation: prefix aliases stay **indefinitely / long-term** (cost ~0), slash is moved in one go
   and announced (§5).
4. The most hidden risk is not the name but the **DB key**: `command_permissions.command_name` is written with the root command's
   `qualified_name` (`core/checks.py:100-110` `_permission_key`). A root rename =
   existing permission rows silently orphaned. An idempotent old→new move is required at the start (§4).
5. The "English name, description/response in the person's language" separation is the right direction; its harm is mainly in the
   discoverability for the **Turkish-only administrator user** and concentrates on admin commands.
   Everyday user commands (economy/fun/leveling) already carry English names, and there is no harm there (§6).

## 1. Method (reproducible)

`Commands/**/*.py` was scanned with AST; for every decorator with a `command/group/hybrid_command/hybrid_group` attribute, the effective name (function name if no `name=`), `aliases=`, and the qualified decorator
(`commands.hybrid_command`, `yetki_group.command`, `app_commands.command`, …) were extracted.
Turkish classification was done manually with a dictionary (the `ğüşöçıİ` character alone is not enough: false positives such as `ticket`, `kick`,
`bal` were filtered out). Additionally: `app_commands.Group(name=...)` assignments,
the `core/checks.py` permission key, the `main.py` registry rebuild, and the `MyHelp` alias display were
verified from the code. The full inventory is in Appendix A.

Decorator distribution (299): `hybrid_command` 69 · `hybrid_group` 9 · `commands.command` 43 ·
`commands.group` 4 · `app_commands.command` 43 · group subcommands 131.

## 2. Turkish primary names (23 definitions + 2 group names)

| # | File | Current name | Surface | Proposed English name | Risk of losing permission key |
|---|---|---|---|---|---|
| 1 | `administration/permissions.py:22,24` | `yetki` (group) + `yetki ekle` | slash-only | `permission add` | yes (root `yetki`) |
| 2 | `administration/permissions.py:64` | `yetki kaldir` | slash-only | `permission remove` | same as root |
| 3 | `administration/permissions.py:95` | `yetki listele` | slash-only | `permission list` | same as root |
| 4 | `administration/permissions.py:124` | `komut-kapat` | slash-only | `command-disable` | yes (the root itself) |
| 5 | `administration/permissions.py:147` | `komut-ac` | slash-only | `command-enable` | yes |
| 6 | `administration/permissions.py:170,172` | `panel-yetki` (group) + `panel-yetki ekle` | slash-only | `panel-permission add` | yes (root `panel-yetki`) |
| 7 | `administration/permissions.py:201` | `panel-yetki sil` | slash-only | `panel-permission remove` | same as root |
| 8 | `administration/permissions.py:217` | `panel-yetki listele` | slash-only | `panel-permission list` | same as root |
| 9 | `forms.py:684` | `form_olustur` | hybrid | `form_create` | yes (root) |
| 10 | `forms.py:822` | `form_sil` | hybrid | `form_delete` | yes (root) |
| 11 | `forms.py:852` | `form_mesaji_gonder` | hybrid | `form_send_message` | yes (root) |
| 12 | `forums.py:170` | `forum olustur` | hybrid group subcommand | `forum create` | none (root `forum` is English) |
| 13 | `forums.py:180` | `forum mesaj` | hybrid group subcommand | `forum post` | none |
| 14 | `forums.py:201` | `forum sil` | hybrid group subcommand | `forum delete` | none |
| 15 | `forums.py:214` | `forum_olustur` (prefix shortcut, `with_app_command=False`) | prefix-only | `forum_create` | yes (root, prefix side) |
| 16 | `forums.py:228` | `forum_mesaj` (shortcut) | prefix-only | `forum_post` (existing EN alias is promoted) | yes |
| 17 | `forums.py:242` | `forum_sil` (shortcut) | prefix-only | `forum_delete` | yes |
| 18 | `fun.py:1246` | `rage ver` (slash group) | slash-only | `rage add` | none (root `rage`); also prefix parity is missing — see §3 |
| 19 | `fun.py:1277` | `rage listele` | slash-only | `rage list` | none |
| 20 | `fun.py:1309` | `rage sil` | slash-only | `rage remove` | none |
| 21 | `fun.py:1349` | `rage ayarla` | slash-only | `rage set` | none |
| 22 | `private_voice.py:460` | `oda-kurulum` (alias `oda`) | hybrid | `room-setup` | yes (root) |
| 23 | `suggestions.py:112` | `suggest gonder` | hybrid group subcommand | `suggest send` | none (root `suggest`) |

Rationale for the proposals: subcommand verbs were fitted to the established English set in the repo
(`add/remove/list/set/delete/create` — see the `automod whitelist`, `level reward_*`, `log/db` trees).
`permission/panel-permission` was chosen in the singular because group names in the repo are singular (`ticket`, `suggest`, `form`).
`command-disable/enable` preserves the hyphenated structure and alphabetical neighbourhood of the `komut-kapat/aç` pair.

### 2.1 Those with English primary but a Turkish alias (12 aliases, 10 definitions)

| Definition | Turkish alias | Note |
|---|---|---|
| `moderation.py:623` `slowmode` | `yavasmod` | EN alias `slow` also exists |
| `forms.py:585` `form` | `basvuru` | EN alias `app` also exists |
| `forums.py:220` `forum_create` (shortcut) | `forumkur` | EN alias `createforum` also exists |
| `forums.py:248` `forum_delete` (shortcut) | `forumkapat` | EN alias `deleteforum` also exists |
| `giveaways.py:154` `giveaway` | `cekilis` | EN alias `gway` also exists |
| `leveling.py:1241` `leaderboard_voice` | `sestop`, `ses_top`, `ses_rank` | 3 Turkish aliases |
| `private_voice.py:460` `oda-kurulum` | `oda` | primary is also Turkish (§2 #22) |
| `role_sync.py:34` `sync_roles` | `rol_senkronize` | EN alias `rolesync` also exists |
| `suggestions.py:80` `suggest` | `oneri` | |
| `tickets.py:613` `ticket` | `bilet` | |

### 2.2 Parameter names that are candidates for the same release although out of scope

Slash parameter names are visible to the user; the Turkish ones are: `forms` (`baslik`, `form_turu`,
`hedef_kanal`, `hedef_roller`, `yayin_kanali`, `soru_1..5`), `forums` (`isim`, `baslik`, `icerik`),
`permissions` (`komut_adi`, `rol`, `hedef`, `seviye`). Proposal: `title`, `form_type`, `target_channel`,
`target_roles`, `publish_channel`, `question_1..5`, `name`, `content`, `command_name`, `role`,
`target`, `level`. A parameter rename does not break behaviour in prefix (mostly positional/`keyword-only` text);
in slash it changes with sync. A separate card topic from the command name — flagged here only.

## 3. Slash/prefix parity table (limited to the Turkish set)

| Task | Prefix today | Slash today | Parity status |
|---|---|---|---|
| form create/delete/send | `f.form_olustur` etc. (hybrid) | `/form_olustur` etc. | full, names TR |
| forum create/post/delete | `f.forum olustur` **and** `f.forum_olustur` shortcut | `/forum olustur` | full but there is a **dual prefix path** |
| yetki/panel-yetki/komut-kapat-aç | none (`permissions.py` is entirely slash) | TR names | slash-only |
| rage ver | **none** (prefix `rage` group body + `list/remove/set`) | `/rage ver` | **asymmetry: exists in slash, not in prefix** |
| rage listele/sil/ayarla | `f.rage list/remove/set` | TR names | same task, two languages — the most fixable contradiction |
| oda kurulumu | `f.oda-kurulum`/`f.oda` | `/oda-kurulum` | full, name TR |
| suggest gönder | `f.suggest gonder` | `/suggest gonder` | full, subcommand name TR |

Additional notes:

- **`rage add` parity debt:** the prefix counterpart of `/rage ver`, the `rage_group` body, already
  does the "puan ekle" job as a group command (`fun.py:359-383`). If a `rage add` subcommand is added to prefix during the rename,
  parity is completed; if not, the asymmetry persists even with the EN name.
- **Forum shortcuts:** the three prefix shortcuts `forum_olustur/mesaj/sil`, deliberately preserved with `with_app_command=False`
  as backward-compatibility paths (`forums.py:23-25`). When Englishifying, the options are:
  (a) make the primary EN + leave a TR alias (recommended, §5), (b) remove the shortcuts entirely and
  redirect to `f.forum create`. (b) is not a slot issue but breaks habits; a separate decision, this card's recommendation is (a).
- **Form structural opportunity (out of scope, flagged):** today the `form` group is a hybrid group; the three form commands are
  separate top-level commands. Converting them to `form create/delete/send-message` subcommands would reduce 4 slots to 1.
  This must be decided together with the slot calculation in GRUP-5G; this card only looks at name language.

## 4. Hidden breaking surfaces (those that silently break when the name changes)

1. **`command_permissions` orphaning (most critical).** Key = root `qualified_name`
   (`core/checks.py:100-110`), rows are written with the `permissions.py:56/136` UPSERTs.
   Root rename list: `yetki→permission`, `panel-yetki→panel-permission`, `komut-kapat→command-disable`,
   `komut-ac→command-enable`, `form_olustur→form_create`, `form_sil→form_delete`,
   `form_mesaji_gonder→form_send_message`, `oda-kurulum→room-setup`, `forum_olustur/forum_mesaj/forum_sil→…`.
   If the move is not done: the old row is orphaned, the new name falls back to default access (a silent permission change
   towards unlocking or locking). Subcommand renames (e.g. `forum olustur→create`) do not affect the root key
   — this is the risk-free layer.
2. **The registry self-heals:** `main.py:686` rewrites it on startup with `DELETE FROM bot_commands_registry`
   + `walk_commands()`; after the rename the panel list updates automatically.
   But screens/tabs recorded in the panel under the old name (if any) and documentation links are fixed manually.
3. **The `komut_adi` argument is a string:** `yetki ekle`/`komut-kapat` looks up the name the user typed
   with `bot.get_command()` + `tree.get_commands(name=…)` (`permissions.py:33-40` pattern).
   Prefix aliases resolve in `get_command`; **on the slash side the old TR name cannot be found**.
   Solution: a small canonicalisation dictionary (old→new) in the argument — it must be part of the rename card.
4. **Hardcoded usage texts:** embed fields and docstrings print the old name:
   `forms.py:608-610` (`/form_olustur` fields), `forms.py:723,747,767,775,830,872`,
   `forums.py:38,163-165,176,223`, `private_voice.py:468,477` (footer `/oda-kurulum`),
   the `moderation` footprint (`footer="Kumiho • /<komut>"` pattern).
5. **Do not confuse with the Web API route:** `/api/settings/oda-kurulum/{guild_id}` (`web/api/main.py:592,639,1483`)
   is **not** a Discord command; a command rename does not change this route, and must not (an HTTP API
   break is a separate breaking-change topic). Likewise DB schema/table names are out of scope.
6. **100 global slash limit:** renaming does not change the slot count; but the "register the old slash name in parallel for a while"
   option (§5B) needs a slot — if that option is chosen, a tree count is required first.

## 5. Migration plan and alias duration (resolving the contradiction with zero-breaking)

### Principle

In this project zero-breaking historically meant "the prefix path is preserved" (the slash migration hybrid pattern).
This principle **can be preserved exactly in prefix, cannot be preserved in slash** — accept the difference and separate the layers:

- **Prefix layer:** the old TR name is taken into `aliases=` → `f.oda`, `f.form_olustur`, `f.forum sil`… continue to work forever
  (or at least 12 months + a separate removal card). Cost: zero slots, zero risk;
  price: the alias line is visible in help (`main.py:402,432` lists aliases) — acceptable,
  even helpful for discovery.
- **Slash layer:** there is no alias in Discord. Two options:

  - **A (recommended) — Move in one go:** the new EN name arrives with sync, the old TR slash disappears.
    The user already picks slash from the autocomplete menu; muscle memory is not as strong as in prefix.
    The announcement is made via help/tour + changelog.
  - **B — Dual-registration window:** old + new slash coexist for ~1 month. For the 12 slash-only TR definitions,
    ~12 extra slots; the 100 limit must be counted, moving to guild scope may be needed. Low cost/benefit ratio.

### Alias duration recommendation

| Layer | Decision |
|---|---|
| Prefix TR aliases (newly demoted primaries + the existing ones in §2.1) | **Leave indefinitely, review in 12 months.** Removal only with usage telemetry (below) and a separate major announcement. |
| Old slash names | No alias; dropped immediately under option A. If B is chosen, window = 1 release (~1 month), then a single name. |
| `f.forum_*` shortcuts | Their names become EN, the TR alias remains; the shortcut itself is untouched (separate decision, §3). |

**Telemetry recommendation:** the removal decision must not be made without data. If a counter of which
alias was used is kept in the `on_command` hook (daily/weekly, an event counter not per user),
the question "is the TR alias still being used" becomes measurable. This is a small part of the rename card.

### Phases (each phase can be a separate card/slice)

0. **Map lock:** this document + the §2 table become the single source of the old→new canonical dictionary.
1. **DB move + canonicaliser:** an idempotent `command_permissions` old→new UPDATE on startup
   (root rename list §4.1) and old→new resolution in the `komut_adi` argument. Test: old row → new name.
2. **Hybrid group-subcommand renames (risk-free layer):** `forum create/post/delete`, `suggest send`,
   `rage list/remove/set` + `rage add` parity in prefix. The root key is unaffected.
3. **Hybrid root renames:** `form_create/delete/send_message`, `room-setup`; TR names move to alias.
   Hardcoded usage texts (§4.4) are updated in the same slice.
4. **Prefix shortcut renames:** `forum_create/post/delete` (TR alias preserved).
5. **Slash-only renames (last and announced phase):** `permission*`, `panel-permission*`,
   `command-disable/enable`, the slash side of `rage add`. A single sync under option A.
6. **Announcement surface:** `/help` (MyHelp lists automatically; if the `/help` slash in GRUP-6G arrives,
   the same list), `/tur` texts (GRUP-6G), embed footers, `web/docs` mdx
   (`yetki-yonetimi` etc.), dashboard command-management page, changelog. When the old alias is used in prefix,
   a one-time ephemeral hint: "Bu komutun yeni adı: `f.room-setup`" (1 per session).

## 6. Weighing the benefits/harms of the "English name, description/response in the person's language" separation

### Benefits

- **Single learning surface:** prefix and slash say the same name; documentation, support answers and
  muscle memory look at a single list. Today the same task in two languages, such as `rage sil` vs `f.rage remove`,
  makes the user ask "which one is right".
- **i18n cost does not spread to names:** translation is applied only to `description`/response texts;
  the language can be changed without the command name changing. Discord's own slash UI (autocomplete)
  also assumes the EN name + localised description pattern.
- **Global discoverability:** in multilingual servers the EN name is the common denominator; a TR name is completely opaque to a non-Turkish
  member (what does `komut-kapat` mean?). Most commands of the existing user are already EN
  (`/balance`, `/daily`, `/rank`) — parity increases, exceptions decrease.
- **Documentation/panel side:** registry and dashboard already work through the name; EN is the single canonical name,
  requiring no translation table.

### Harms

- **Turkish-only administrator discovery drops:** almost all of the affected 23 names are admin/owner commands
  (`yetki`, `form oluştur`, `oda kurulum`). The causal harm concentrates here; mitigation: prefix
  aliases (typed use preserved), slash autocomplete (menu selection removes the language barrier),
  descriptions staying in TR (function explanation in the native language).
- **Muscle memory / old habit:** an admin typing `f.oda-kurulum` gets an error in the first days —
  thanks to the prefix alias they still get the correct answer; in slash `/oda-kurulum` disappears, typing `/room-`
  finds it in autocomplete. Lasting harm is low, transition shock is medium.
- **Support load (temporary):** "command not working" reports increase in the first release; the §5 phase-6 hint and
  the announcement suppress this.
- **Risk of consistency loss:** while names are EN but descriptions are TR, verb-root confusion may occur
  (`/permission add` description "yetki verir" — the user learns the meaning of the name from the description).
  This is managed with translation quality; the name being TR would have produced the same problem in the opposite direction.

### Rejected alternative: `name_localizations`

Discord app-commands can carry a name shown in the user's language via `name_localizations`
(canonical name stays EN). Because the design capital says "names are English", in v1 this is **out of scope**;
but if TR user pressure grows later, this is the cheapest relief (no slot cost, arrives with sync).
It has no counterpart on the prefix side — it would break parity again, so it should only be put on the agenda if the slash discovery problem
is measured.

## 7. Points awaiting decision (this card does not decide, it lists)

1. In the slash-only phase, option A (in one go) or B (dual registration)? Recommendation: A.
2. Should the `f.forum_*` shortcuts live on with EN names, or be fully redirected to `f.forum create`?
3. Should the form commands be converted to `form create/delete/send-message` subcommands (4→1 slots)? Shared with GRUP-5G.
4. Parameter names (§2.2) in the same release, or separately?
5. Should a prefix alias usage counter (§5 telemetry) be added — a prerequisite for the alias-removal decision.

---

## Appendix A: Complete inventory (299 definitions, by file)

Type codes: **H** hybrid, **P** prefix-only, **S** slash-only, **G** group/subcommand (bound to its parent).
Bold ones are those whose primary name is Turkish (§2).

- `Commands/administration/db_settings.py` (34, all P/G): `db`, `db text delete/edit`, `db voice join/switch/stream`,
  `db mod role/channel/msg`, `db server update/emoji/role/perm`, `db warn add/remove`, `db ticket create/close`,
  `db app create/accept/reject`, `db invite create/use`, `db role add/remove`, `dblog`
- `Commands/administration/moderation.py` (22, H): `kick, ban, unban, softban, timeout, untimeout, purge,
  slowmode(yavasmod), warn, warns, clearwarn, vmute, vunmute, vdeafen, vundeafen, vdisconnect, vmove,
  create_channel, delete_channel, nuke, modlogs, modpanel`
- `Commands/administration/permissions.py` (8 definitions + 2 `app_commands.Group`, all S):
  **yetki ekle/kaldir/listele**, **komut-kapat**, **komut-ac**, **panel-yetki ekle/sil/listele**
- `Commands/administration/settings.py` (34, all P/G): under `log`, the same subcommand names as the `db` tree
  (`set`, `text delete/edit`, `voice join/switch/stream`, `mod role/channel/msg`, `server update/emoji/role/perm`,
  `warn add/remove`, `ticket create/close`, `app create/accept/reject`, `invite create/use`, `role add/remove`)
- `Commands/administration/setup.py` (1, P): `setup`
- `Commands/automod.py` (8): under the `automod` (H group) `antilink, antispam, antiprofanity, antizalgo`
  + `whitelist add/remove`
- `Commands/economy.py` (36, H + 2 G): `balance, deposit, withdraw, daily, work, beg, fish, hunt, mine, shop,
  buy, sell, inventory, use, slots, gamble, roulette, blackjack, highlow, crime, scratch, rob, pay, marry,
  divorce, profile, leaderboard, cooldowns`; groups `perk color/title`, `farm plant/water/status/harvest`
- `Commands/forms.py` (4, H): `form(basvuru)`, **form_olustur**, **form_sil**, **form_mesaji_gonder**
- `Commands/forums.py` (7, H): under `forum` **olustur/mesaj/sil**; shortcuts **forum_olustur(forumkur),
  forum_mesaj, forum_sil(forumkapat)**
- `Commands/fun.py` (78): prefix `8ball, say, joke, mock, love, rage(list/remove/set), howgay, howaustic, iq,
  meme, cat, dog, coinflip, roll, rps, choose, fact, trivia, slap, hug, pat, kiss, cuddle, bite, punch, poke,
  lick, boop, tickle, wave, highfive, cry, laugh, blush, yeet, dance` (P or non-H `commands.command`);
  slash twins (S): the same list app_commands + `rage ver/listele/sil/ayarla` (**TR**)
- `Commands/giveaways.py` (5, H group subcommand): `giveaway(cekilis) start/end/reroll/list`
- `Commands/leveling.py` (22): `rank, rankpanel, level reward_add/reward_remove/reward_list,
  multiplier_add/remove/list, ignore_add/remove, channel set/remove, xp_rate set, rank_bg, rank_color,
  add, remove; leaderboard_xp, leaderboard_voice(sestop/ses_top/ses_rank)`
- `Commands/nsfw.py` (9): `nsfw bdsm/hentai/feet/rule34` (P) + slash twins (S)
- `Commands/owner.py` (7, H): `givemoney, takemoney, ecoban, ecounban, botban, botunban, sync`
- `Commands/private_voice.py` (1, H): **oda-kurulum** (alias `oda`)
- `Commands/role_sync.py` (1, H): `sync_roles` (alias `rol_senkronize`)
- `Commands/suggestions.py` (6): under `suggest(oneri)` (H group) **gonder**, `channel, approve, deny, consider`
- `Commands/tickets.py` (4, H group subcommand): `ticket(bilet) setup/add/remove`
- `Commands/utils.py` (12): `ping, owners, banner, avatar, about, userinfo` (P) + slash twins (S)

## Appendix B: Source evidence

- Inventory count: AST scan, 299 definitions (method §1); file breakdown agrees with Appendix A (total 299).
- `_permission_key` root-key semantics: `core/checks.py:100-110`; consumption `:56,121,136`.
- The registry is fully rewritten on startup: `main.py:686-701` (`DELETE` + `walk_commands`).
- `MyHelp` shows aliases: `main.py:399-402` (group), `:429-432` (command).
- Forum shortcuts `with_app_command=False`: around `Commands/forums.py:214,233,248`; rationale `:23-25`.
- Rage prefix/slash asymmetry: `fun.py:359` (the prefix group body adds points) vs `fun.py:1244-1353` (slash `ver`).
- Hardcoded old-name texts: `forms.py:608-610,723,747,767,775,830,872`; `forums.py:38,163-165`;
  `private_voice.py:468,477`.
- Language/i18n infrastructure does not exist in this tree: a `locale/language/i18n` scan under `Commands/core/main` found no
  command-language chain (only unrelated `language=` API parameters) — the §5 phases
  sit on top of I18N-1's language-chain decision.

*Last: 2026-12-12 · doc-only; no product code, test or DB changes; no push/deploy.*
