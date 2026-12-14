# Competitor Discord Bots — Capability Taxonomy (COMP-1)

Web research snapshot (retrieved 2026-12-14) covering nine widely used Discord bots:
MEE6, Carl-bot, Dyno, Wick, YAGPDB, Sapphire, Ticket Tool, Kyokko (see naming note),
Statbot (see Source notes). Every row is traced to the numbered sources at the end;
claims taken only from a vendor's comparison of a rival are marked **second-hand**,
and rows with no supporting source in the pages checked are marked **no source found**
— that means "not found in the official pages listed", not proof the feature does not exist.

Legend: **●** documented in the bot's official pages/docs · **◐** partial, premium-gated,
custom-command-built, or second-hand · **○** no source found in the pages checked.

Bot codes: MEE6 · CARL (Carl-bot) · DYNO (Dyno) · WICK (Wick) · YAG (YAGPDB) ·
SAP (Sapphire) · TKT (Ticket Tool) · KYO (Kyokko/Kyoko) · STAT (Statbot)

## 1. Moderation & security

| Capability | Bots | Notes |
|---|---|---|
| Automod rules (words/links/spam/mentions…) | ● MEE6 [1][2], CARL [6], DYNO [9][10], WICK [13], YAG [15][16], SAP [19][20] | MEE6: bad words, invites, external links, anti-spam, caps/emoji/mentions/spoilers, zalgo; per-rule channel/role exclusions [2]. Carl-bot: bad links, spam, mass mentions, attachment spam, slurs, per-rule punishments and rate limits [6]. Dyno: all-caps, bad words, duplicates, spoilers etc. with warn/delete/mute/ban actions [10]. Wick has its own scored "Heat" system instead of plain rules [13]. YAGPDB: advanced automoderator with violation-count punishments [15][16]. Sapphire: automod modules plus actions attached to Discord's native AutoMod rules [19][20]. |
| Escalating punishment ladder (warn → mute/kick/ban) | ● MEE6 [2], DYNO [10][35], WICK [13], YAG [15] | MEE6 automated actions trigger after N infractions in a time window [2]. Dyno autopunish after N warns; automod auto/instant mute/ban [10][35]. Wick auto-timeouts escalate to a "cap" strike, with an optional multiplier that lengthens repeat timeouts [13]. YAGPDB mutes/kicks/bans after a set number of violations in a timeframe [15]. No public ladder documented for CARL/SAP in the pages checked beyond per-rule punishments [6][19] (○ for a named ladder). |
| Anti-raid / join filtering | ● WICK [13], ● MEE6 (verification gate) [1][34], ◐ SAP Join Guard [22], ● DYNO Autoban [9] | Wick Join Gate filters no-avatar accounts, new accounts below a set age, advertising accounts, username patterns, unauthorized/unverified bots; JoinRaid reacts to join spikes [13]. MEE6 verification keeps fake-account raids out (see next row) [34]. Dyno Autoban bans new users based on rules [9]. Sapphire Join Guard (account age, default avatar, generated names, unverified bots) is reported by a vendor audit quoting Sapphire docs — **second-hand** [22]. |
| Anti-nuke (rogue-admin protection) | ● WICK [13][14]; explicitly absent in DYNO [11] | Wick monitors channel/role creation+deletion, mass bans/kicks, webhook changes; quarantines offenders, locks the server ("panic mode") and can restore from server images/backups [13]. Dyno's FAQ states it does **not** prevent moderators/admins from abusing privileges or "nuking" the server [11]. No anti-nuke source found for the other seven bots (○). |
| Captcha / verification gate | ● MEE6 [1][34], ● WICK [13], ◐ YAG [16], ◐ CARL verify-mode roles [6] | MEE6 Verification: newcomers click Verify and solve a quick captcha, then receive the Verified role [1][34]. Wick verification modes: captcha, web verification, or instant; targets everyone or suspicious accounts only [13]. YAGPDB verification is listed in its docs index (existence only; mechanics not read) [16]. Carl-bot's "verify" is a reaction-role mode, not a join captcha [6]. No join-captcha source found for DYNO/SAP/TKT/KYO/STAT (○). |
| Alt / new-account detection | ● WICK [13], ◐ DYNO [9], ◐ SAP [22] | Wick Join Gate: minimum account age, no-avatar, generated/pattern usernames, advertising accounts [13]. Dyno Autoban rules apply to new users [9]. Sapphire Join Guard seven filters incl. account age/creation date/default avatar — **second-hand** [22]. No alt-detection source found for MEE6/CARL/YAG/TKT/KYO/STAT beyond the gates above (○). |
| Moderation case history / appeals | ● CARL [6], ◐ DYNO [35], ◐ SAP appeals [20] | Carl-bot: modlogs, timed punishments, sticky roles, full infraction history [6]. Dyno: moderation cases plus ban/mute appeals handled in Discord or on the dashboard [35]. Sapphire docs list an "Appeals (appeal.gg)" module [20]. |

## 2. Leveling & rewards

| Capability | Bots | Notes |
|---|---|---|
| XP leveling (messages → levels, leaderboard) | ● MEE6 [3][4], ● DYNO [9], ◐ CARL premium-only [7][8], ● KYO [27] | MEE6 Levels is a Premium feature incl. role rewards, XP rate and `/give-xp` [4]. Carl-bot Levels & XP is Premium-only (free tier: No) [7]; docs give 15–25 XP/message default [8]. Dyno has a Levels module ("reward users with XP") [9]; tier not verified in this sweep. Kyoko listing claims an economy+leveling system — third-party listing [27]. |
| Role rewards by level/activity | ● MEE6 [3][4], ◐ CARL [7], ● YAG reputation rewards [17], ● STAT Statroles [29][30] | MEE6 hands out the configured role on level-up [3]. Carl-bot premium page lists role rewards with levels [7]. YAGPDB reputation: role rewards at reputation thresholds, up to 5 free / 25 premium [17] (reputation, not XP leveling). Statbot Statroles give **and remove** roles based on activity over time [29][30]. |
| Rank cards / achievements / invite tracking | ● MEE6 [1][3] | MEE6: customizable rank/profile card, achievements, invite leaderboard [1][3]. No equivalent source found for the others in this sweep (○) except Carl-bot rank cards mentioned on its premium page [7]. |

## 3. Economy

| Capability | Bots | Notes |
|---|---|---|
| Currency + spending (shop/roles/games) | ● MEE6 [3], ● DYNO [9], ● KYO [27] | MEE6 economy plugin: own currency, items, paid roles; daily coins, roulette/RPS games [3]. Dyno: a global currency (Dyno Coins) module [9]. Kyoko listing claims economy — third-party [27]. |
| Currency via custom commands/templates | ◐ YAG [15][16] | YAGPDB has no native economy module in its docs index [16]; custom commands with triggers/regex and a template database exist [15][16], so economies are community-built patterns rather than a shipped module (inference). No economy source found for CARL/WICK/SAP/TKT/STAT (○). TKT is a ticketing specialist [23][25]; STAT is statistics-only in scope [29][30]. |

## 4. Tickets

| Capability | Bots | Notes |
|---|---|---|
| Support tickets (panels, private channels/threads, transcripts) | ● MEE6 [1], ● DYNO [9], ● YAG [16][18], ● TKT [23][25] | MEE6 ticketing plugin: submit via command/reaction, private channel/thread assigned to mods [1]. Dyno Tickets module: dashboard-deployed panel, private channels, transcripts, staff actions [9]. YAGPDB tickets create a staff+creator-only channel, users can be added [18]. Ticket Tool is purpose-built: panels/categories/flows, claiming, auto-close, automatic HTML transcripts to channel/DM [23][25]. No ticket source found for CARL/WICK/SAP/KYO/STAT (○). |

## 5. Giveaways & events

| Capability | Bots | Notes |
|---|---|---|
| Timed giveaways with reroll | ● MEE6 [3], ● CARL [6][31], ● DYNO [9][32] | MEE6: custom/XP/coin prizes, adjustable odds, up to 90 winners per its wiki (search excerpt not in ledger — prize/odds/reroll from [3]). Carl-bot docs list giveaway create/reroll/end commands [31]. Dyno giveaways module: timed, enterable in Discord or on a dyno.gg page [32]. |
| Polls / starboard / suggestions | ● MEE6 polls+starboard [1][3]; ● CARL starboard+suggestions [6]; ● DYNO starboard [9] | Carl-bot suggestions include voting, anonymous mode, mod responses and a decision log [6]. MEE6 polls/starboards [3]. Dyno starboard module [9]. No native giveaway module found for YAG/WICK/SAP/TKT/STAT (○); YAGPDB giveaways would be custom-command patterns [15][16] (inference). |

## 6. Logging

| Capability | Bots | Notes |
|---|---|---|
| Audit/message/mod logs split by channel | ● MEE6 [1][2], CARL [6], DYNO [9], WICK [14], YAG [15][16], SAP [19] | MEE6 logs edits/deletes, joins/leaves, bans, nickname/role/channel changes, voice join/leave [2]. Carl-bot: deleted/edited messages, joins, leaves, role changes, bans, invites, splittable across channels [6]. Dyno Action Log module [9]. Wick: "everything Wick does is also logged" plus message logging added in docs changelog [14]. YAGPDB: modlog + message logs [15], dedicated Message Logs docs page [16]. Sapphire claims 80+ log types, monitoring "every action" [19]. No general server-logging source found for TKT/KYO/STAT (○) — TKT logs ticket events/transcripts instead [23], STAT is analytics [29]. |

## 7. Reaction roles & self-assignable roles

| Capability | Bots | Notes |
|---|---|---|
| Reaction/button/dropdown role menus | ● MEE6 [1], CARL [6], DYNO [9][12], YAG [15], SAP [19][20] | MEE6 reaction roles [1]. Carl-bot: up to 250 reaction-role pairs/server free (1,000 premium), unique/verify/reversed/binding/temporary modes [6][7]. Dyno: reaction, button or dropdown pickers; free servers capped at 3 reaction roles / 1 at a time per its docs [12]. YAGPDB role menus via reactions or select menus, single/multiple modes, require/ignore roles (20-role reaction limit) [15]. Sapphire reaction roles [19][20]. |
| Auto-roles / join roles | ● MEE6 [1], DYNO [9], YAG [16], SAP [19][20] | MEE6 auto-roles on join or after rules acceptance [1]. Dyno Autoroles incl. timed auto roles and joinable ranks [9]. YAGPDB autorole docs [16]. Sapphire join roles respecting membership-screening verification [20]. No auto-role source found for WICK/TKT/KYO/STAT (○) — STAT's Statroles are activity-based, not join-based [29]. |

## 8. Forms & applications

| Capability | Bots | Notes |
|---|---|---|
| Question forms feeding a channel (applications, appeals, feedback) | ● DYNO [9][33], ● TKT [25][26] | Dyno Forms module: custom question sets, submissions into a Discord channel, templates incl. staff applications and ban/mute appeals [33]. Ticket Tool (.app): ticket flows ask questions before opening; its .xyz-name docs describe pre-ticket form questionnaires (up to 5 questions) [25][26] — see domain-collision note. |
| Suggestions / feedback voting | ● CARL [6] | Carl-bot suggestions with voting and a decision log [6]. No other suggestion-system source found in this sweep (○); MEE6 polls are the nearest neighbour [3]. No application-form source found for MEE6/WICK/YAG/SAP/KYO/STAT (○). |

## 9. Voice tools

| Capability | Bots | Notes |
|---|---|---|
| Temporary voice channels | ● MEE6 [1], ◐ CARL premium temp channels [6][7] | MEE6 temporary channels: members create temp voice channels in one click [1]. Carl-bot premium includes temporary channels that auto-delete [7] (listed among premium extras on its home page [6]). |
| Voice-linked roles / voice text channels | ● YAG voice roles [16], ◐ CARL premium voice-role links [7], ● DYNO voice-text linking [9] | YAGPDB has a Voice Roles docs page [16]. Carl-bot premium: roles handed out on voice join, removed on leave [7]. Dyno Voice Text Linking opens a text channel when a user joins voice [9]. |
| Music playback / soundboard | ● KYO [27], ◐ YAG soundboard [16] | Kyoko's core claim is music from many sources with real-time audio filters (listing-sourced) [27]; its official site is only a landing page [28]. YAGPDB docs index lists a Soundboard page (existence only; not music playback) [16]. No music source found for MEE6/CARL/DYNO/WICK/SAP/TKT/STAT in current pages (○); DYNO's current module list contains no music module [9], STAT tracks voice *minutes* as a statistic instead [30]. |

## 10. AI features

| Capability | Bots | Notes |
|---|---|---|
| AI message classification (moderation) | ◐ SAP [22] (second-hand) | A vendor audit (Supervisor, which sells a rival AI moderator) quotes Sapphire's own docs: AI moderation flags insults, threats, identity attacks and other offensive language, per-category sensitivity levels, scanning 10 messages/server/minute unless a paid Limit Increase plan is bought [22]. Sapphire's retrieved homepage/docs index do not themselves mention AI [19][20], so this row rests on that quoted evidence — flagged, not asserted as directly verified. |
| AI-built/personalized bot features | ● MEE6 [1] | MEE6 lists "Bot Personalizer" (incl. AI-based backstory) and "Bot Maker: make your own Discord bot with AI… no coding needed" [1]. |
| AI ticket replies / AI-assisted setup | ● TKT [23][24][25] | Ticket Tool (.app): paid plans add AI features incl. AI replies [23]; its in-language guide describes Pro AI Assist reply-language and a Translate node for multilingual intake [24]. No AI source found for CARL/DYNO/WICK/YAG/KYO/STAT (○); their automod is rule/list-based per their docs [6][10][13][15]. |

## 11. Dashboard management & automation

| Capability | Bots | Notes |
|---|---|---|
| Web dashboard configuring modules | ● MEE6 [1], CARL [6], DYNO [9], WICK [13][14], YAG control panel [16], SAP [19][20], TKT [23], STAT [29][30] | All nine-scope bots except KYO/WICK-adjacent evidence run module configuration from a web dashboard/control panel: MEE6 "every feature is set up from the dashboard" [1]; Carl-bot per-command permissions managed in bulk on the dashboard [6]; Dyno modules are enabled/configured per module on the dashboard [9]; Wick settings are driven largely via commands + dashboard panels (e.g. Discord AutoMod panel) [13]; YAGPDB control panel + logs pages [16]; Sapphire dashboard with message editor [19][20]; Ticket Tool dashboard incl. replying from the web [23]; Statbot personalized dashboard + channel counters [29][30]. Kyoko: web dashboard listed as WIP in its listing [27]. |
| Custom commands / automations / scripting | ● MEE6 [1], CARL TagScript [6], DYNO [9], YAG templates [15][16], SAP custom commands [20] | MEE6 custom commands + event automations [1]. Carl-bot custom commands via TagScript [6]. Dyno custom commands/tags/autoresponder modules [9]. YAGPDB custom commands (prefix/contains/regex triggers) and a full template system with a database [15][16]. Sapphire custom (slash) commands, buttons and select menus with actions [20]. No custom-command source found for WICK/TKT/KYO/STAT (○). |
| Role-based staff access to dashboard/settings | ◐ MEE6 Bot Masters [5], ● YAG control-panel access [16], ● CARL per-command rules [6] | MEE6 Settings wiki: Bot Master roles can modify bot settings without administrator permissions (extra Bot Master roles are Premium) [5]. YAGPDB documents control-panel access and command settings [16]. Carl-bot documents per-command permission rules + global overrides [6]. Tier/permission detail for the others not verified in this sweep (○). |

## 12. Multilingual support

"Multilingual" splits into three different things — keep them separate:

| Capability | Bots | Notes |
|---|---|---|
| Bot/dashboard UI in multiple languages | ● MEE6 [5], ◐ SAP community kits [21] | MEE6 wiki Settings lists bot-response languages: English, French, Spanish, German, Turkish, Arabic, Portuguese, Traditional Chinese, Russian, Japanese [5]. Sapphire docs: "Sapphire is currently only available in English. However, you can change the language of Sapphire's default messages by applying community-made Message Kits" [21]. No published UI-language count found for CARL/DYNO/WICK/YAG/STAT in the pages checked (○ — absence of evidence, not evidence of absence). |
| Per-server custom text translations | ● TKT 45 language packs [24] | Ticket Tool (.app) localization: every bot string in tickets can be rewritten/translated; starter packs for 45 languages (incl. Türkçe), free on every plan, per-server not per-member [24]. |
| Moderation coverage by language | ◐ SAP AI EN/DE [22]; rule-list bots any-language-you-write [6][10][13] | Sapphire AI moderation "fully supports English and German"; other languages supported without inappropriate-language categorization, per the vendor audit quoting Sapphire docs — **second-hand** [22]. Carl-bot/Dyno/Wick automod act on word lists the server owner supplies [6][10][13], so coverage follows the owner's lists per language. |
| Listing-claimed multi-language | ◐ KYO [27] | Kyoko's bots.gg listing claims "Multiple languages — interact with Kyoko in your native language" [27]. Third-party listing; not corroborated on the official landing page [28]. |

## Notable differentiators (one line each, sourced)

- **Wick** is the security specialist: anti-nuke + panic/restore, Heat automod, Join Gate/JoinRaid, verification modes [13][14] — and its public feature set is scoped to moderation/security [14].
- **Sapphire** is the customization/free-tier angler: editable messages, custom commands/buttons/menus, 80+ log types [19][20], plus the only documented AI moderation classifier in this set [22].
- **MEE6** is the engagement suite: leveling/economy/giveaways/achievements bundled behind plugins, several Premium-gated [1][3][4], and the only bot here marketing AI bot-building [1].
- **Ticket Tool** is the support-desk specialist: panels, flows, claiming, auto-close, HTML transcripts, dashboard replies — with anti-raid hourly ticket limits on all plans [23][25].
- **Statbot** is analytics-only in scope: message/voice/emoji/activity/status tracking per member and channel, Statdocks counters, Statroles [29][30].
- **YAGPDB** is the scripter's bot: template/custom-command system with database underpins features competitors ship as modules [15][16].
- **Dyno** is the broadest single module list checked here (moderation → tickets → forms → economy → levels → giveaways) [9], but explicitly ships no anti-nuke [11].
- **Carl-bot** concentrates on roles/logging/automod depth for free, with levels and several tools Premium-only [6][7].
- **Kyoko** is the music-first bot; everything beyond music rests on a third-party listing [27].

## Evidence limits & flags

- **○ rows are "no source found"**, bounded to the official pages/docs in Sources below, retrieved 2026-12-14. Absence there does not prove a feature is missing (locked dashboard pages, undocumented modules).
- **Second-hand rows (SAP AI moderation, Join Guard):** sourced only from Supervisor's vendor audit quoting Sapphire docs verbatim [22]. Sapphire's own pages retrieved here neither confirm nor deny. Treat as unverified until docs.sapph.xyz automod pages are read directly.
- **Kyoko naming/evidence:** the task names "Kyokko"; the bot found is **Kyoko** (kyokobot.moe) [27][28]. Its official site carries no feature list [28], so all KYO rows rest on the bots.gg listing [27] — weakest evidence in this report.
- **Ticket Tool domain collision:** two different official-looking footprints exist — ticket-tool.app (dashboard dash.ticket-tool.app) [23][24][25] and tickettool.xyz [26]. The .app docs themselves warn that similarly named bots' guides may not match [23]. Rows above cite the .app product unless marked (.xyz) [26].
- **Premium gating** is noted only where the retrieved page states it (MEE6 levels [4], Carl-bot levels/limits [7], Ticket Tool plan limits [23]); unmarked features were not tier-checked.

## Sources

[1] https://mee6.xyz/en/plugins
[2] https://mee6.xyz/en/plugins/moderation
[3] https://mee6.xyz/en/plugins/engagement-and-fun
[4] https://mee6.xyz/en/plugins/levels
[5] https://wiki.mee6.xyz/en/features/settings
[6] https://carl.gg
[7] https://carl.gg/get-premium
[8] https://docs.carl.gg/levels.md
[9] https://docs.dyno.gg/en/modules
[10] https://docs.dyno.gg/modules/automod
[11] https://docs.dyno.gg/en/faq
[12] https://docs.dyno.gg/modules/reactionroles
[13] https://docs.wickbot.com/intro/features
[14] https://docs.wickbot.com/intro/what-is-wick
[15] https://yagpdb.xyz
[16] https://help.yagpdb.xyz/docs
[17] https://help.yagpdb.xyz/docs/fun/reputation
[18] https://help.yagpdb.xyz/docs/tools-and-utilities/tickets
[19] https://sapph.xyz
[20] https://docs.sapph.xyz
[21] https://docs.sapph.xyz/generalsettings.md
[22] https://supervisor.gg/blog/supervisor-vs-sapphire-moderation
[23] https://ticket-tool.app/docs/guides/free-discord-ticket-bot
[24] https://ticket-tool.app/docs/dashboard/localization
[25] https://ticket-tool.app/faq
[26] https://docs.tickettool.xyz/dashboard/panel-configs/form-options
[27] https://discord.bots.gg/bots/375750637540868107
[28] https://kyokobot.moe
[29] https://statbot.net
[30] https://docs.statbot.net/docs/faq/general/what-is-statbot
[31] https://docs.carl.gg/utilities.md
[32] https://docs.dyno.gg/en/modules/giveaways
[33] https://docs.dyno.gg/en/modules/forms
[34] https://mee6.xyz/en/plugins/verification
[35] https://docs.dyno.gg/en/modules/moderation
