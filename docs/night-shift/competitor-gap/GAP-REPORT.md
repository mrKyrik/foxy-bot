# Competitor Capability Gap Report — Competitors vs Kumiho (COMP-3)

Task COMP-3 (t_9862c307). Synthesis of two parent reports only; no new
web research and no code changed:

- **TAX** = `OTHER-BOTS-TAXONOMY.md` (COMP-1, t_3e7ed77c): 9 competitor
  bots (MEE6, Carl-bot, Dyno, Wick, YAGPDB, Sapphire, Ticket Tool,
  Kyoko, Statbot) across 12 categories, every claim tied to numbered
  sources whose URLs are listed in TAX's Sources section (TAX L131-167,
  e.g. [13] https://docs.wickbot.com/intro/features, [24]
  https://ticket-tool.app/docs/dashboard/localization).
- **INV** = `KUMIHO-INVENTORY.md` (COMP-2, t_69ceca19): Kumiho's
  capabilities as proven by its help surface, locale keys, and
  developer guide (124 help roots, 303 §3 command entries, 309
  `cmd.*` stems; INV L42-57).

Line citations below are to those two files, so every gap can be
re-checked against its parent evidence without re-doing either sweep.

## How to read this report

- **Gap** = a capability at least one competitor documents (TAX ●/◐
  row) that Kumiho's inventory does not show (INV row absent, partial,
  or an explicit "not found in tasked sources" negative, INV L331-337).
- **V** = user value (1-5): how often/on how many servers the missing
  capability is felt, and how badly.
- **C** = bot-internal consistency (1-5): how well the gap closes by
  reusing systems Kumiho already ships (setup wizard, modpanel,
  forms, DB logs, locale stack).
- **Size** = estimated scope: **S** days, **M** a focused feature
  build, **L** a subsystem.
- **Rank** is editorial, informed by V×C/effort — cheap completions
  of half-shipped systems rank with platform gaps, not below them.
- Negatives from INV are *"not found in tasked sources"* (SURFACE-en +
  en.json), not proof of absence in code (INV L336-337); each gap
  below inherits that bound. TAX ○ rows are likewise "no source
  found" in the pages checked (TAX L7-8, L125).

## Parity at a glance (12 TAX categories)

| TAX category | Kumiho today | Verdict |
|---|---|---|
| 1 Moderation & security | Commands, modpanel, 4-filter AutoMod, warns/modlogs (INV §3, §5) | **Partial** — no join gate, anti-raid, anti-nuke, ladder (G2-G5) |
| 2 Leveling & rewards | XP+voice, rank cards, role rewards, leaderboards (INV §6) | At parity+; minus achievements/invite board (G12) |
| 3 Economy | Wallet/bank/shop/gambling/farm/jobs (INV §7) | **Exceeds** TAX scope (MEE6/Dyno/Kyoko) |
| 4 Tickets | Panels, claim, HTML transcripts (INV §8) | Near parity; minus auto-close/pre-questions (G9) |
| 5 Giveaways & events | Start/reroll/list (INV §11) | Partial — single winner, reroll flaw (G7) |
| 6 Logging | 23 toggles, channel + DB layers (INV §2) | Near parity; depth additions unverified (G21) |
| 7 Reaction roles / auto-roles | Not found (INV L335) | **Gap** (G1) |
| 8 Forms & applications | 3 form types + wizard (INV §9) | At parity+; minus ticket-embedded questions (G9) |
| 9 Voice tools | Join-to-create rooms with owner panel (INV §10) | **Exceeds** temp channels; minus music, voice roles (G13, G18) |
| 10 AI features | Not found (INV L332) | **Gap**, evidence-flagged (G15) |
| 11 Dashboard & automation | Web panel pointers only, details unverified (INV §18); no custom commands | Evidence gap + capability gap (G14, §Evidence gaps) |
| 12 Multilingual | 4 UI languages, **per-member** choice (INV §1) | Parity on UI count vs Sapphire; behind MEE6's 10 (G19); no per-server string packs (G16) |

## Gap register (ranked)

Evidence shorthand: TAX lines prove the competitor side, INV lines
prove the Kumiho side. "Scenario" = the concrete moment the absence
is felt.

| # | Gap | Competitor evidence | Kumiho evidence | Scenario where it hurts | V | C | Size |
|---|---|---|---|---|---|---|---|
| G1 | Reaction/button/dropdown role menus + join auto-roles (incl. rules-accept role) | TAX L66-67: MEE6, Carl-bot (250 pairs/server free), Dyno, YAGPDB, Sapphire | INV L335: reaction-roles and auto-role on join "not found"; only form-type-2 approval grants a role (INV L196) | A community server cannot let members self-pick colour/platform/language roles, nor gate channels behind a rules-accept click — the single most common bot setup task is missing | 5 | 5 | M |
| G2 | Verification gate (captcha / verify button) on join | TAX L24: MEE6 Verification [1][34], Wick modes [13]; YAGPDB listed [16] | INV §1 welcome is informational only (L72); zero captcha hits in INV | A raid/hype server gets flooded by bots; mods must hand-check every join because newcomers cannot prove humanity before chatting | 5 | 4 | M |
| G3 | Join filtering + anti-raid (account age, default avatar, join-spike reaction, autoban) | TAX L22, L25: Wick JoinGate/JoinRaid [13], Dyno Autoban [9], Sapphire Join Guard ◐ second-hand [22] | Zero raid/captcha hits in INV; welcome + log toggles only (INV L72, L98) | One link posted anywhere and 500 fresh accounts join in a minute; without spike reaction moderators race the flood manually | 4 | 4 | S-M |
| G4 | Automod depth: per-rule punishments, channel/role exclusions, escalating ladder, more filter types (caps, mentions, duplicates, slurs) | TAX L20-21: per-rule actions/exclusions (MEE6 [2], Carl [6], Dyno [10]), N-infraction ladders (MEE6/Dyno/Wick/YAG), Wick scored Heat [13] | INV §5 (L141-145): exactly 4 fixed filters, fixed delete+log action (spam: 10-min timeout), staff exempt + one ignored role | A large server needs "delete links from new members, warn on 3rd spam, mute on 5th, but let the announcement channel post links" — Kumiho offers on/off per filter and one behaviour | 4 | 5 | M |
| G5 | Suggestion completion: counted votes, decision DM to author, anonymous mode, decision log | TAX L54, L74: Carl-bot suggestions with voting/anonymous/decision log [6] | INV L239-241 + L346-347: votes never counted, no decision DM — stated limitation | Staff deny a popular suggestion; author never learns why, proposers watch 👍 counts nobody reads, trust in the system erodes | 3 | 5 | S |
| G6 | Giveaway completion: multi-winner draws, reroll excluding past winners, prize types (coins/XP) | TAX L53: MEE6 custom/XP/coin prizes, up to 90 winners [3]; Carl reroll [31]; Dyno timed [32] | INV L225-228: `start` fixes a single winner, reroll can re-pick the previous winner, JSON state unlocked | A holiday event wants 10 winners; reroll after a bot-account win re-draws the same account and the chat calls it rigged | 3 | 5 | S |
| G7 | Anti-nuke: rogue-admin monitoring, panic lock, server restore | TAX L23, L113: Wick only — monitors mass ban/kick/channel/role/webhook abuse, quarantines, panic mode, restore from images [13][14]; Dyno explicitly none [11] | INV §3 has the inverse tool (`f.nuke` clone+delete, L121) but no guard; mod actions are logged (INV L98) after the fact | A compromised or angry admin deletes channels/roles in minutes; Kumiho logs the damage but cannot stop or undo it | 5* | 3 | M (lock) / L (restore) |
| G8 | Moderation appeals flow (in-Discord or dashboard), linked to mod cases | TAX L26: Carl history [6], Dyno ban/mute appeals [35], Sapphire appeals module ◐ [20] | INV §3/L124: modlogs/history exist; zero appeal hits; forms (§9) could carry appeals but are not framed/wired for it | A wrongly banned member has no in-server path back; every appeal becomes ad-hoc DMs to whichever mod is online | 4 | 5 | S-M |
| G9 | Ticket depth: pre-ticket question forms, inactivity auto-close, hourly anti-raid limits | TAX L47, L116: Ticket Tool panels/flows/questions, claiming, auto-close, transcripts [23][25]; Dyno forms incl. appeals [33]; TAX L73 pre-ticket questionnaires up to 5 questions [26] | INV §8 (L186-190): claim, transcripts, max-3-open exist; reason is a single modal, no auto-close, no pre-questions (forms engine exists separately, INV §9) | Support floods with empty "help" tickets and stale channels pile up; staff ask the same first questions by hand in every ticket | 4 | 5 | M |
| G10 | Polls (native or reaction-based) | TAX L54: MEE6 polls [1][3] | INV L333-335: polls not a bot feature (only Discord permission names) | "Which day for movie night?" forces a reaction-spam thread or an external strawpoll link | 3 | 4 | S |
| G11 | Starboard (highlight popular messages to a channel) | TAX L54: MEE6 [3], Carl [6], Dyno [9] | Zero starboard hits in INV | The server's best clips/quotes scroll away; mods repost manually or lose community highlights | 3 | 4 | S |
| G12 | Invite leaderboard / achievements | TAX L34: MEE6 rank cards, achievements, invite leaderboard [1][3] | INV §6 leaderboards are XP/voice only (L158); invite logging toggles exist (L98) but no per-inviter counts surface | Referral contests ("bring 10 friends, win a role") cannot be run or verified | 2 | 4 | S |
| G13 | Voice-linked roles (grant on voice join, remove on leave) and voice-text linking as standalone features | TAX L81: YAGPDB voice roles [16], Carl premium [7], Dyno voice-text [9] | INV §10 rooms have text chat, but no join/leave role grant outside rooms (L207-211) | A "currently in voice" role or VC-only channels for a game night need manual role juggling | 2 | 4 | S |
| G14 | Custom commands / automations (static responses first; scripted templates later) | TAX L97: MEE6 custom commands+automations [1], Carl TagScript [6], YAG templates+DB [15][16], Sapphire custom commands/buttons [20] | No custom-command system in INV §1-21 (negative over tasked sources; re-check code per INV L336-337) | Power-user servers build FAQ/macro replies elsewhere; every repeated answer needs a maintainer code change | 4 | 3 | M (static) / L (scripting) |
| G15 | AI features: AI moderation classifier; AI-assisted replies/setup | TAX L88-90: Sapphire AI moderation ◐ **second-hand** [22] (EN/DE, per-category sensitivity, rate-limited); MEE6 AI bot-maker [1]; Ticket Tool AI replies [23] | INV L332: AI/LLM features "not found in tasked sources" | Keyword-list automod misses context-slurs; multilingual support queues wait hours for a reply. Evidence caveat: Sapphire row rests on a rival vendor's audit (TAX L126) — treat as unverified until Sapphire docs are read directly | 3 | 2 | L |
| G16 | Per-server custom text / message packs (rewrite bot strings per server) | TAX L107: Ticket Tool 45 language packs, per-server rewrites, free [24]; TAX L106 Sapphire message kits ◐ [21] | INV §1: 4 shipped UI languages + custom welcome text only (L92); no string-override layer | A Spanish-only server, or one wanting house tone, cannot translate a single bot message beyond welcome text | 3 | 3 | M |
| G17 | Community analytics: per-member/channel stats, channel counters, activity roles that are granted **and removed** | TAX L33, L96, L117: Statbot tracking/counters/Statroles [29][30] | INV §6: XP/voice leaderboards only; level rewards explicitly never revoked (L156); DB logs queryable (L106) but no stats surface | Admins cannot answer "which channels are dying?", run counters, or expire inactive-member roles | 3 | 3 | M |
| G18 | Music playback / soundboard | TAX L82: Kyoko music-first ◐ listing-only [27]; YAGPDB soundboard page existence-only [16] | INV L331: music/queues "not found"; Dyno's current list has no music either (TAX L82) | A music-room audience simply chooses another bot; but streaming infra + platform terms make this the worst consistency fit in the register | 2 | 1 | L |
| G19 | More UI languages beyond EN/TR/DE/FR | TAX L106: MEE6 lists 10 bot-response languages [5] | INV §1 (L74): 4 languages; en.json alone is 3,196 leaf keys (INV L37) — each added language is a full-catalogue translation | Servers outside the 4-language footprint get a bot that speaks no local language to most members | 2 | 2 | L per language |
| G20 | Reputation system (+rep with threshold role rewards) | TAX L33: YAGPDB reputation, role rewards at thresholds [17] | INV §15 ragepoints leaderboard (L274) is the nearest neighbour; leveling rewards already cover threshold roles (INV L156) | "Thanks" economies have no currency; helpers are recognised only via XP | 2 | 2 | M |
| G21 | Log-event depth beyond the 23 toggles (e.g. nickname/avatar/member-update, thread events) | TAX L60: MEE6/Carl/Dyno/Wick/YAG/Sapphire log splits incl. nickname/role/channel/voice events [2][6][9][14][16][19] | INV L98: 23 toggles in 9 groups enumerated — nickname/avatar/member-update events are not among them | A user changes name/avatar to impersonate a mod; the log layer does not show when or from what | 2 | 4 | S |

\* G7 value 5 is *impact when it happens*; frequency is low, which is
why it ranks below daily-use gaps despite the score inputs.

## Top 10 opportunities (recommendation to the manager)

Ordered by V×C/effort with editorial judgement; sizes are for a
first shippable slice.

1. **Role menus + join auto-roles (G1, M).** The only top-tier
   category-screen capability Kumiho wholly lacks (INV L335), present
   in five competitors (TAX L66-67). Reuse: setup wizard (INV §2),
   select-menu panels already everywhere (INV §12-13), per-command
   permission plumbing (INV §4). Ship reaction+button menus first,
   dropdown second.
2. **Join gate: filters + verification (G3 then G2, S-M + M).**
   Wick/MEE6-grade protection (TAX L22-25) built on the existing
   welcome listener (INV L72) and log toggles. Filters first (age/
   avatar/name patterns, join-spike pause), captcha/verify-button
   second. Closes the raid scenario mods actually lose sleep over.
3. **Automod depth (G4, M).** Per-rule punishment + exclusions +
   violation ladder on top of the 4 shipped filters (INV §5):
   the difference between a demo filter and a production automod.
   TAX evidence: every major competitor except Wick's Heat ships
   this shape (TAX L20-21).
4. **Appeals via the existing forms engine (G8, S-M).** Ship an
   appeal form template + case link from modlogs (INV L124, §9)
   before building any new appeals subsystem; Dyno/Sapphire prove
   the demand (TAX L26).
5. **Ticket depth (G9, M).** Pre-ticket questions from the forms
   engine + inactivity auto-close + per-hour open limit. Ticket
   Tool's differentiators (TAX L47, L116) layered onto INV §8's
   already-solid claiming/transcripts.
6. **Suggestion completion (G5, S).** Count votes, DM the author on
   decision, decision log channel. A known, documented limitation
   (INV L346-347) with a Carl-bot-proven shape (TAX L74) — cheapest
   trust win in the register.
7. **Giveaway completion (G6, S).** Winner-count parameter, reroll
   excluding previous winners, coin/XP prizes, state locking
   (INV L225-228 caveats; TAX L53 shapes).
8. **Anti-nuke panic lock (G7, M for lock; restore as follow-up L).**
   Only Wick ships it (TAX L23), but Kumiho holding a `f.nuke`
   command (INV L121) with no guard inverts the safety story.
   Phase 1: rate-limit mass destructive actions + freeze server.
   Phase 2: snapshot/restore.
9. **Polls + starboard (G10+G11, S each).** Two engagement basics
   (TAX L54) that every generalist competitor bundles; both fit the
   reaction/button patterns Kumiho already uses in suggestions and
   giveaways (INV L220, L234).
10. **Invite leaderboard + lightweight achievements (G12, S).**
    Invite create/use logging already ships (INV L98); per-inviter
    counts and a small achievement set match MEE6's engagement
    bundle (TAX L34) at small scope.

**Deliberately below the line:** custom commands (G14 — real demand,
TAX L97, but a scripting surface is an L with abuse/moderation design
attached; a static-response subset is the sane phase 1), AI
moderation (G15 — promising but the taxonomy row is second-hand,
TAX L126; verify Sapphire's own docs before committing), per-server
string packs (G16 — Ticket Tool's 45-pack model, TAX L107, is the
cheaper route to new languages than G19's full-catalogue cost),
analytics/Statroles (G17), log depth (G21), voice roles (G13),
reputation (G20 — overlaps leveling/ragepoints), music (G18 — infra
and terms risk; Kyoko's own evidence is listing-only, TAX L127),
more UI languages (G19), and premium/billing (not scored: TAX notes
premium gating, e.g. TAX L129, but monetisation is a business
decision, not a capability gap; INV L332 records no billing).

## What is NOT a gap (do not let comparisons claim otherwise)

- **Leveling + economy depth** meets or exceeds the TAX set:
  voice-time XP, multipliers, rank cards, shop/farm/gambling/jobs
  (INV §6-7) versus MEE6's premium-gated suite (TAX L115).
- **Private voice rooms** exceed "temporary channels" (TAX L80):
  owner panels, saved defaults, activity timeline (INV §10).
- **Forms** (3 types, wizard, web actions) match Dyno-class forms
  (TAX L73, INV §9) — the gap is wiring them into tickets/appeals,
  not building them.
- **Per-member language choice** exceeds Sapphire (English + kits,
  TAX L106) and per-server-only models (TAX L107): server default +
  member override (INV L74-75).
- **Permissions**: per-command grants, command disable, separate
  web-panel grants (INV §4) cover the Bot-Master/control-panel
  shapes in TAX L98.
- **Setup UX** (12-system wizard, INV §2) is at parity with
  dashboard-first competitors for in-Discord administration.

## Evidence gaps (boundaries of this synthesis)

1. **Web dashboard coverage is unverified.** INV §18 (L295-314)
   proves a panel exists (grants, DB-log layer, "Detailed Settings"
   routing) but inventories no pages. Every competitor TAX L96 row
   is dashboard-centric, so a dashboard-parity gap may exist that
   neither parent report can size. Follow-up needs INV-style
   evidence from `web-panel.md`/`web-api.md` before any claim.
2. **Sapphire AI moderation + Join Guard are second-hand** (TAX
   L88, L126): a rival vendor's audit quoting Sapphire docs.
   G3/G15 competitor sides inherit that flag.
3. **Kyoko rows are listing-sourced** (TAX L127); G18 rests on the
   weakest evidence in TAX and on an existence-only YAGPDB page.
4. **All Kumiho negatives are bounded** to INV's tasked sources
   (INV L336-337): custom commands (G14) especially should be
   re-checked in code before being quoted as absent.
5. **Premium gating** was noted only where TAX pages stated it
   (TAX L129); "competitor has it" rows may be paywalled there,
   which lowers the practical gap for free-tier comparisons.

## Suggested sequencing

- **Batch 1 (S, ship-anytime completions):** G5, G6, G10, G11,
  G12, G13, G21 — each finishes a half-shipped system.
- **Batch 2 (M, platform):** G1, G4, G8, G9, then G2/G3 join gate.
- **Batch 3 (M→L, guardrails):** G7 panic lock, G14 static custom
  commands, G16 string packs, G17 analytics.
- **Verify-first, then decide:** G15 AI (read Sapphire docs
  directly), dashboard parity (inventory the web panel), G18 music
  (terms + infra review), G19 languages (community-pack route,
  G16, before catalogue translation).
