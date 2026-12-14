# GRUP-4 — fun + nsfw + utils (+music) slash grouping proposal

Scope: `Commands/fun.py`, `Commands/nsfw.py`, `Commands/utils.py`. This is a
research/document card; there is no change to product code, no push/deploy.
Numbers were counted by AST from the code in this tree (2026-12-12), not estimates.

## 0. Method and evidence proxies

- Inventory: the `@commands.command/group`, `@<grup>.command`,
  `@app_commands.command`, `app_commands.Group` and `@<grup_slash>.command`
  decorators in the three files were extracted by AST; where there was no
  `name=`, the function name was taken as basis.
- There is **no** per-command usage statistic in the DB for usage frequency:
  no `usage_stats` /
  `command_usage` / `command_log` table was found in `core/`, `Commands/`, `main.py`, `Events/`. `main.py:670`
  `bot_commands_registry` is only command name/category/description/access
  metadata (not a count); the web panel reads this table for listing
  (`web/api/main.py:1808`). The only real usage proxies: prefix
  cooldowns, parameter count/requiredness, `guild_only`, owner-check,
  daily repeat (`iq`), DB write (`ragepoints`) and external network call.
- Panel access: in `web/dashboard/src` there is no panel entry for this area's commands
  (8ball/coinflip/trivia/userinfo/avatar/nsfw/rage etc.);
  the `avatar` references found are generic UI components, not commands.
  So no command is used from the panel — the classification is based not on panel load,
  but on the form of interaction.
- Music: in `Commands/` and `main.py` there is **no** music/queue/song command
  (0 matches); nothing was found to add to this area.
- Context: repo-wide, approximately **125 top-level slash slots** are counted by AST
  (hybrid + `app_commands.command` + `app_commands.Group`);
  the 100 global limit is already exceeded and the overflow is moved to guild scope with the `main.py` FINAL-3
  block (`main.py:508,633-653`,
  `bot._slash_overflow`, per-guild `tree.sync(guild=...)`). This area
  alone does not solve the limit; with 43 slots the largest single contribution is here.

## 1. Existing inventory

### 1.1 `Commands/fun.py` (1976 lines)

Prefix (39 records):
- Top-level single commands: **35** —
  game/humor core (17): `8ball, say, joke, mock, love, howgay,
  howaustic, iq, meme, cat, dog, coinflip, roll, rps, choose, fact, trivia`;
  social actions (18): `slap, hug, pat, kiss, cuddle, bite, punch, poke,
  lick, boop, tickle, wave, highfive, cry, laugh, blush, yeet, dance`.
- Group entry: **1** — `rage` (`commands.group`,
  `invoke_without_command=True`, aliases `ragebait, rb`); the group body
  is the default "puan ver" action.
- Subcommands: **3** — `rage list|remove|set`.
- Aliases: `howautistic, meow, woof, cf, dice, choice` (not slots).

Slash (39 behaviors, **36 top-level slots**):
- `app_commands.command` top-level: **35** (exactly the same as the 35 in prefix;
  no aliases).
- `app_commands.Group` `rage`: **1 slot**, with **4** subcommands beneath it:
  `ver, listele, sil, ayarla` (the "ver" in the prefix body is an explicit
  subcommand here; prefix sub-names `list/remove/set` and slash sub-names
  `listele/sil/ayarla` are different from each other).

### 1.2 `Commands/nsfw.py` (159 lines)

Prefix (5 records): group `nsfw` (1, `invoke_without_command=True`) +
subcommands **4**: `bdsm, hentai, feet, rule34`. All return the same joke response
(`HORNY_DONKEY_QUOTES`).

Slash (4 behaviors, **1 top-level slot**): `app_commands.Group(name="nsfw",
nsfw=True)` + the same **4** subcommands. In slash there is no group body;
only `/nsfw <alt>` works. Subcommands are `guild_only` + `nsfw=True`.

### 1.3 `Commands/utils.py` (554 lines)

Prefix **6** / Slash **6 top-level slots** (exactly the same list):
`ping, owners, banner, avatar, about, userinfo`.
Aliases (prefix): `owner, pfp, "profile picture", botinfo, stats, ui, whois`.
`banner/avatar/userinfo` are `guild_only` in slash; all have a `public` check.

### 1.4 Totals (this area)

| Measure | fun | nsfw | utils | Total |
|---|---:|---:|---:|---:|
| Prefix records (top single + group + sub) | 39 | 5 | 6 | **50** |
| Slash behaviors (callable leaves) | 39 | 4 | 6 | **49** |
| Slash top-level slots (100-limit unit) | 36 | 1 | 6 | **43** |

Note: the prefix/slash leaf count is the same (the difference between 49 versus 50 records is
the extra behavior of the prefix `nsfw` group body). The problem is not command
abundance, but **35 of the same behavior occupying separate top-level slash slots**.

## 2. Priority classification

Classes: **FREQUENT** = stays as direct slash; **MEDIUM** = goes under a subcommand;
**RARE** = under a single entry, returns with an embed.

Proxy summary: almost all prefix cooldowns are 5 sec per user
(exception `choose` 3 sec, `trivia` 10 sec); on the slash side there is no
cooldown. No panel access (see §0). `iq` is day-seeded (`time // 86400` —
same day, same result, i.e. asked once per day). `say` is owner-only.
`rage` subcommands write to the `ragepoints` table. `meme/cat/dog/joke/
fact/trivia` make external network calls.

| Command(s) | Class | Evidence / rationale |
|---|---|---|
| `8ball` | FREQUENT | Single required text parameter; in-chat quick question-answer, a panel/modal would be an extra step. |
| `coinflip, roll, rps, choose` | FREQUENT | No parameter or a single choice/number; 3-5 sec cooldown; instant game loop. |
| `meme, cat, dog` | FREQUENT | Parameterless single-shot media; the flow does not go through a panel, direct embed answer. |
| `trivia` | FREQUENT | `guild_only`, 15 sec interactive loop + 100 coin reward; subcommand choice would be unnecessary delay before the loop. |
| `say` | FREQUENT | Owner-only **action** (message via webhook); not a setting/info. Panel adds artificial delay + webhook risk (also see §4). |
| `ping` | FREQUENT | Parameterless health check; typical use where a latency answer is wanted in a single click. |
| `userinfo` | FREQUENT | The moderator's frequent look; `guild_only`, single multi-field embed. Justifies a separate top slot (see §4 `/profil` note). |
| Social actions (18): `slap…dance` | MEDIUM | All the same pattern: single `uye` parameter + gif/embed. Their differences are only in the body; 18 separate slots is waste. |
| `howgay, howaustic, iq, love` | MEDIUM | "Ölçer" family; all are joke measurements with a `uye` parameter (a second member in love). The `iq` day-seed behavior is preserved exactly under a subcommand. |
| `joke, fact, mock` | MEDIUM | Parameterless random content (joke/fact) and a single text parameter (mock). Discoverability is sufficient under a single group. |
| `rage ver, listele, sil, ayarla` | MEDIUM (already so) | Already under a single `/rage` group; since they are DB-writing actions, direct parameters rather than a panel (§4). |
| `nsfw bdsm, hentai, feet, rule34` | RARE (already so) | Already a single slot; joke response, ephemeral, `nsfw=True`. No change proposed (§4). |
| `avatar, banner` | MEDIUM | Both have the same shape: optional `uye` + visual embed. Siblings of each other; a common `/profil` instead of separate slots. |
| `about, owners` | RARE | Parameterless, read-only bot info that is rarely viewed. A single entry with an embed is sufficient; no interactive panel needed. |

Count: FREQUENT **12** + MEDIUM **31** + RARE **6** = **49** leaves:
12 direct + 18 actions + 4 measures + 3 random + 4 rage + 2 profile
(MEDIUM 31) and 4 nsfw + 2 bot (RARE 6). Since nsfw and rage are already grouped,
their classes confirm their current state; the change is in the
`etkilesim/olcu/rastgele/profil/bot` groups and the 12 commands remaining
direct.

## 3. Grouping design and slot gain

Proposed top-level structure (7 groups + 12 direct = **19 slots**):

| New top command | Collected beneath it | Old slots | New slots | Gain |
|---|---|---:|---:|---:|
| *(stays direct)* `8ball, coinflip, roll, rps, choose, meme, cat, dog, trivia, say, ping, userinfo` | — | 12 | 12 | 0 |
| `/etkilesim` | 18 social actions (`slap, hug, …, dance`) | 18 | 1 | **17** |
| `/olcu` | `howgay, howaustic, iq, love` | 4 | 1 | **3** |
| `/rastgele` | `joke, fact, mock` | 3 | 1 | **2** |
| `/rage` | `ver, listele, sil, ayarla` (existing) | 1 | 1 | 0 |
| `/nsfw` | `bdsm, hentai, feet, rule34` (existing) | 1 | 1 | 0 |
| `/profil` | `avatar, banner` | 2 | 1 | **1** |
| `/bot` | `about, owners` | 2 | 1 | **1** |
| **Total** | | **43** | **19** | **24** |

Per file: fun 36 → 14 (−22), nsfw 1 → 1 (0), utils 6 → 4 (−2).

Discord constraints: a group can take at most 25 subcommands; the most crowded
group `/etkilesim` at 18 is below the limit. Subcommands are not counted as
top-level slots; the leaf behavior count does not change (49 → 49). Repo-wide
≈125 slots drops to ≈101 with this change — this area alone does not close the 100 global
limit, it closes it together with the other groups' cards (economy/moderation etc.).
The gain is still the largest because 22 of the 43 slots are
the same-pattern 18 actions inside fun.

## 4. Per-group design decision

Principle: on entering the top command, **direct slash parameters** are filled in
(subcommand + Discord's built-in member autocomplete); embed/panel
is only the answer itself. An interactive panel (View/modal) is proposed in no
group in this area: a panel turns single-parameter instant actions
(`slap`, `coinflip`) into a multi-step flow and, as seen in the modpanel,
slows everything down — frequent tasks should stay direct.

- **`/etkilesim <eylem> uye:`** — Direct parameter. Each subcommand has
  its own `uye` parameter (Discord provides the member picker via autocomplete);
  `slap`'s existing optional `sebep` parameter is preserved only on
  itself. No panel/modal: the value of these commands is reacting instantly;
  a panel with member selection does the same work in 2-3 interactions.
- **`/olcu <olcum> uye: [uye2:]`** — Direct parameter. `iq`'s day
  seed and `love`'s second member parameter live exactly on a per-subcommand basis.
  No panel: a measurement is a single answer, nothing is operated on it.
- **`/rastgele <icerik> [mesaj:]`** — Direct parameter; `joke/fact`
  return a parameterless embed, `mock` takes its text. The external service call
  continues exactly.
- **`/rage <islem> uye: [miktar:]`** — The existing structure is preserved. `ver/sil/
  ayarla` write to the DB; `uye + miktar` must be filled directly, because
  member select + modal in a panel reduces the speed of giving points and increases
  the risk of writing to the wrong member. `listele` is a read-only embed; it still
  stays as a subcommand in the same group (consistency). The `rage` group body on the prefix side
  (default "ver") does not already exist in slash;
  this proposal does not change that. Note: prefix sub-names (`list/remove/set`)
  and slash sub-names (`listele/sil/ayarla`) are incompatible — in migration
  the slash names must be preserved, the prefix must stay exactly as is.
- **`/nsfw <kategori>`** — The existing structure is preserved, no change.
  The `nsfw=True` group flag and `guild_only` stay on the subcommands; the response is
  an ephemeral joke embed. Reducing it to a single `kategori:` choices parameter
  gains no slot (already 1 slot) and reduces discoverability;
  the subcommands remain.
- **`/profil <gorsel> uye:`** — Direct parameter. `avatar/banner`
  are a same-shaped single embed answer. `userinfo` is not taken here and
  stays direct: it is the most frequently used one in mod tools and its
  multi-field output is a different intent from the `/profil` visual family;
  the risk of confusion outweighs the slot gain (1).
- **`/bot <bilgi>`** — **RARE single entry**: `about|owners` subcommands
  return a direct embed; no interactive panel is opened. Rationale: both are
  parameterless and read-only; there is no state for a panel to carry, the only
  gain would be buttons and that would add delay. (This is the counterpart in this area
  to the pattern of gathering rare settings like automod under a single entry;
  but here too subcommand+embed suffices instead of a panel because there is no setting write.)
- **Direct remaining 12** — All are 0-1 parameter and instant: games
  (`coinflip/roll/rps/choose`), single-shot media (`meme/cat/dog`),
  text-parameter `8ball`, interaction-loop `trivia`, owner action
  `say`, health `ping`, mod look `userinfo`. Adding a subcommand
  step to these gains nothing (a group would still require 1 slot).

The prefix side is **not affected** by this proposal: the 50 prefix records and aliases
stay exactly as they are; the grouping only changes the slash representation. In implementation
(in the next card), while slash bodies are converted to hybrid, this structure can be
targeted; this document contains no code change.

## 5. Results table

| | Before | After | Difference |
|---|---:|---:|---:|
| fun top-level slash slots | 36 | 14 | −22 |
| nsfw top-level slash slots | 1 | 1 | 0 |
| utils top-level slash slots | 6 | 4 | −2 |
| **Area total (top slots)** | **43** | **19** | **−24 (%56)** |
| Slash leaf behaviors | 49 | 49 | 0 |
| Prefix records | 50 | 50 | 0 |
| Repo-wide ≈ top slots (AST) | ≈125 | ≈101 | −24 |

Risk notes: (1) usage accustomed to direct names like `/slap`
becomes `/etkilesim slap` — since the prefix stays the same, the `f.slap` path
is preserved. (2) `say`'s owner-check and `trivia`'s `guild_only` +
`wait_for` loop are unaffected as they continue to stay direct.
(3) If the `nsfw=True` flag is not preserved in the group, the content warning is lost —
it must stay fixed in the group definition.

## 6. Final Plan approval

- The area slot has not changed: the plan in this document remains exactly valid
  (**43 → 19 top-level slash slots**, −24; leaf behavior 49 fixed,
  prefix 50 records stay exactly as they are).
- The proposal to drop directly from `/etkilesim` was **rejected by the user**;
  the existing plan stays exactly as it is — the 18 social actions
  will continue to be gathered under `/etkilesim`, and the grouping in §3–§4
  and the 12 commands remaining direct will not change.

**Final Plan approval:** the GRUP-4 fun+nsfw+utils slash grouping in this document's form is the final plan (43→19 slots); the proposal to drop directly from `/etkilesim` was rejected by the user, the existing plan remains exactly as it is.
