# EMU-EVAL-R6 — Classification of the 20 new EMU-R6 scenarios (N1–N20) + FIXLIST-R6

- Scope: classify every EMU-R6 persona finding (N1–N20, personas P1–P5) as
  **A** (product) / **B** (emulator) / **C** (design decision), with severity,
  source evidence (`file:line`) and/or runtime-probe evidence, plus a minimal
  fix per finding. No product, test, or emulator code was changed; probes ran
  from scratch only.
- Inputs: `emu-runs/persona-p{1..5}-report-r6.md` (+ P3/P5 transcripts), read
  after `git merge main` (FF to `9bf47b5`).
- Method: read the product paths for each scenario, then drove the real
  emulator engine **in-process and sequentially** (one session at a time) with
  product logging captured. Decisive probe excerpts are quoted inline. Where a
  persona observation could not be reproduced sequentially at HEAD, that is
  stated plainly and the likely mechanism is given (see RC-3).
- Severity: 1 = ship-blocking product defect · 2 = major (flow broken for real
  users, or scenario proof blocked) · 3 = moderate · 4 = minor · 5 = cosmetic.

## Verdict summary

| # | Scenario (persona) | Class | Sev | One-line verdict |
|---|---|---|---|---|
| N1 | Mention silence (P1) | C | 3 | Unchanged since EMU-18: prefix is `f.` only (`main.py:1061`); mention never dispatches. Known decision, still open. |
| N2 | Parser tolerance (P1) | A (+B sub) | 3 | Two-tier forgiveness is real product behaviour (discord.py prefix semantics + case-sensitive names); the post-Dene locale flip is a B artifact (not reproduced). |
| N3 | Cooldown EN (P4) | A | 4 | Two inconsistent cooldown presentations; "1 seconds" plural bug. |
| N4 | Hidden channel (P4) | B | 3 | No hidden/forum/thread fixture exists; unknown-channel drop is the harness's pinned behaviour. No product leak shown. |
| N5 | Reactions (P1) | B (+C) | 3 | No reaction act in the emu protocol (`engine.py:1413-1435`); product has no user-reaction feature either (C, sev-5). |
| N6 | Panel grant (P2) | B + A | 2 | Grant never completes in emu: `BadUnionArgument` because `FakeGuild` lacks `_roles` (probe). On real Discord the plain-name form works; `@name`/short-id forms fail there too, and the error taxonomy turns every converter failure into a generic "unexpected" embed (A, FIXLIST-R6-P1). No setup-panel grant path exists (`setup.py:2534-2546`). |
| N7 | Log gap (P3) | B + A | 2 | (a) Edit: product listener exists and writes old/new text, but the emu edit act never dispatches it (B). (b) Purge content: product `_log` row carries only the count (A). (c) `f.log set`: `ConversionError` on missing `FakeGuild.text_channels` (B, probe). |
| N8 | AutoMod (P3) | A + B | 3 | `f.automod` exists, owner-gated (`automod.py:298-301`); fixture seed excludes the `automod` root so P3 is denied by construction (B). `f.help automod` prints an empty category embed — product bug (A, probe: `fields=[]`). |
| N9 | Command disable (P2) | B + A | 4 | Round-trip works; member-eye message is unobservable due to per-session DB reset (B). Disable/enable confirms are actorless (A). Owner bypass is by design in `core/checks.py:131-133` (C note). |
| N10 | Category permissions (P2) | B + A | 3 | No category objects in the fixture guild and no `FakeGuild.categories` — converter dies before validation (B). Product path (`permissions.py:724-792`) exists and works with a real category. |
| N11 | Guest in room (P5) | B + A | 3 | No voice-join act in emu (B). Product guest controls exist only as in-room panel buttons; no help/tour guest entry (A discoverability). |
| N12 | Owner leaves (P2) | A (observed via B gap) | 3 | Product: no auto-transfer on owner leave; room persists ownerless-panelled until empty, then closes. Panel is owner-only, so guests are stuck with an absent owner. |
| N13 | i18n residuals (P4, P1) | mixed | 2–5 | (a) "Dene" in DE/FR: **not reproduced** at HEAD (probe label = `Versuchen`) → B (RC-3). (b) `` `869` coin `` in DE wallet field: A, hardcoded unit. (c) FR tu/vous: A sev-5. (d) Daily cooldown across language switch: **not reproduced** sequentially (probe waits correctly) → B (RC-3). (e) Rank image-only: A/C product design + B Turkish placeholder. |
| N14 | Slash-only (P4) | B | 3 | Ephemeral flags never reach STATE (`engine.py:564-578` has no `ephemeral` key); no command-list/autocomplete surface by construction. |
| N15 | Ticket add/claim (P3) | A + B | 3 | Claim is button-only by design (support/admin inside the button); command `add`/`remove` are owner-gated at group root while the panel path allows staff — gate asymmetry (A). No ticket fixture in emu (B). |
| N16 | Giveaway (P5) | B + A/C | 2 | Start never registers in emu: `FakeChannel.send` returns a `SimpleNamespace` without `add_reaction`, and `_create_giveaway` reacts *before* appending the record (B, probe). Start/reroll are admin-only by design (A/C); no `edit` subcommand (C). |
| N17 | Inventory use (P5) | A | 4 | Works end-to-end in product (persona-proven). Friction only: no Use button on the panel; panel shows display names, `use` needs the market item id. |
| N18 | Suggest (P5) | B + A | 2 | Chain broken in emu at two points (TextChannel converter B; `add_reaction` on fake message B; `#None` from lazy schema B). Product status change edits the board card only — **no author DM** (A). |
| N19 | Join flow (P1) | B | 2 | Product welcome exists (DM-first, `Events/onboarding.py:141-147`) but session creation never dispatches `on_member_join` (B). No bot-side auto-role on join (C, sev-4). |
| N20 | Language chain (P3) | B | 2 | Chain user > guild > en is correct in product (`core/i18n_store.py:155-173`); reset resurrection is `FakeDB` incoherence (probe-reproduced). Two-guild leg is unrepresentable in a single-guild session (B). |

Headline: **most EMU-R6 "blocked/absent" verdicts are harness gaps, not product
gaps** — but three product issues deserve cards before the next round: the
converter-error taxonomy (RC-2, ★ ship-before-close), the empty help-category
embed + unfiltered help counts (RC-4), and purge-log content (N7b). Two persona
observations (N13a, N13d) are positively **invalidated** by sequential probes
and should be re-run isolated before anyone "fixes" them in product code.

## Root causes (cross-cutting)

### RC-1 — Fake surface vs discord.py converter internals (B family)

discord.py's prefix converters read internal guild attributes the fakes do
not provide, so *every* Role/TextChannel/CategoryChannel-typed parameter dies
in emu regardless of the form typed:

- `FakeGuild` has no `_roles` dict (`fixtures.py:639-663`): `RoleConverter`
  name branch reads `guild._roles.values()` → `AttributeError`, swallowed
  into `BadUnionArgument`. Mention branch needs a 15–20 digit snowflake
  (`<@&([0-9]{15,20})>`), fake id `4002` never matches.
- `FakeGuild` has no `text_channels`/`categories` properties:
  `GuildChannelConverter._resolve_channel` reads them → `ConversionError`.
  Probe (product log, in-process):
  `Command error [log set]: ConversionError(... AttributeError("'FakeGuild' object has no attribute 'text_channels'"))`.
- `FakeChannel.send` returns `SimpleNamespace(id=...)` (`fixtures.py:600-602`)
  with no `add_reaction`/`edit`/`fetch_message` — kills giveaway start
  (`giveaways.py:184-185`, reaction *before* the record append at `:187-198`)
  and suggest send (`suggestions.py:410-412`).
- Lazy FakeDB schema has no `suggestions` identity column
  (`fixtures.py:103-142` registry and `:158-163` first-touch defs register
  only economy/ticket/inventory/command_permissions/levels/warns), so
  `suggestion_id` reads back `None` → "Suggestion #None" (P5, `emu-17`).
- `FakeMember` defines no `__str__` (`fixtures.py:542`), so f-string rendering
  of a member (`moderation.py:1927`) prints `<fixtures.FakeMember object at …>`
  in `kayit liste` (P3 N7). Real `discord.Member.__str__` is the username.

Affected: N6, N7c, N10, N16, N18 (+ N7 actor rendering). Harness cards H1–H3, H9.

### RC-2 — Converter failures fall through the product error taxonomy (A)

`core/command_errors.py:classify_error` handles `BadArgument`
(`:342-349`) but **not** `BadUnionArgument` (a `UserInputError` sibling in
discord.py 2.7, not a `BadArgument`) and **not** `ConversionError`. Both fall
to the `unexpected` branch (`:368-372`) → generic "❌ Something went wrong …
Type `f.help …`" embed + an ERROR-level log (`main.py:1618-1624`). This fires
on **real Discord too** whenever a union-typed parameter cannot convert —
e.g. N6's documented form `f.panel-permission add @Moderatör read` (the `@`
form the panel itself teaches) fails conversion on a real guild, and the user
is told nothing about *what* failed. Probe (all four persona forms, plus the
TR alias): `BadUnionArgument: Could not convert "hedef" into Role, Member or
User`, `panel_access_controls` stayed `[]`.

★ This is the one product item marked ship-before-close in FIXLIST-R6 (P1):
classify `BadUnionArgument`/`ConversionError` as `bad_argument` with the
command's usage line, no ERROR log.

### RC-3 — One shared bot/DB for all sessions; concurrent personas contaminate each other (B)

The live emu server holds a single bot + `FakeDB`. `create_session` **drops
every table** (`engine.py:1381-1384`, `fixtures.py:263-272` `reset()`) and
re-seeds locale dicts/caches (`engine.py:257-272`, `:1408`). The five R6
personas ran as concurrent sessions on one server, so a session created
mid-run by persona X wipes persona Y's economy/command-permission/locale
state. This is the only available mechanism that fits three observations that
**do not reproduce** when probed sequentially at HEAD:

- **N13d** (P4): EN daily claimed → DE switch → second DE claim succeeded,
  wallet showed only the DE amount. Sequential probe: EN claim 520, DE daily
  correctly waits `23h 59m 50s`, one economy row `wallet=520` with cooldown
  set. Product keying is locale-free (`economy.py:1092-1095`
  `UPDATE … WHERE user_id=? AND guild_id=?`), so a language switch cannot
  re-arm daily in product code. A concurrent `create_session` dropping the
  `economy` table between the two claims explains both the double-claim and
  the exact-869 wallet.
- **N13a** (P4): DE/FR suggestion button stayed Turkish "Dene". Sequential
  probe at HEAD: DE suggestion control label is `Versuchen` (locale key
  `help.suggestion_try` = `Versuchen` in `locales/de.json`, applied at
  `main.py:1448-1454`). The embed body and button read the *same* `_loc`
  (`main.py:1573-1581`), so a mixed-language pair cannot be produced by the
  current product code in isolation.
- **N2 sub-finding** (P1): pressing Dene flipped a `tr` session to English
  permanently. Sequential probe: Dene runs the tour in Turkish, session locale
  stays `tr`. Same contamination family (shared locale dicts/caches,
  `engine.py:275-301`).

Verdict: N13a/N13d and the N2 locale flip are **evidence-invalidating harness
artifacts**. Do not fix product code for them; re-run those steps in isolated
sessions (H6) and treat the persona lines as unproven until then. The same
mechanism plausibly explains P2's mid-session English list reply (N6) and
P5's German giveaway-list reply (N16).

### RC-4 — Help discoverability: empty category embed + unfiltered counts (A)

- `send_cog_help` (`main.py:690-707`) never checks whether `filtered` is
  empty. For P3, `Moderasyon` has commands but none visible to a moderator
  seed without the `automod` root, so `f.help automod` prints the cog embed
  with the fallback description `help.no_category_description`
  ("*Kategori açıklaması belirtilmemiş.*") and **zero fields**. Probe
  reproduced exactly: `title='🛡️ Moderasyon 🛡️'`, `fields=[]`. The denial
  embed for `f.automod` then points the user back to this empty page
  (dead-end loop, P3 N8).
- `send_bot_help` computes `filtered` but stores the **unfiltered**
  `cmd_list` in the mapping (`main.py:649-655`), so category option counts
  (25 moderation commands) disagree with the filtered page a moderator sees
  (5 fields, pagination disabled at "Sayfa 1/1") — P3 cross-cutting note.

Fix: P2 (empty-filter guard + store filtered lists).

### RC-5 — Engine never dispatches lifecycle events (B family)

`act_edit` rewrites STATE text only (`engine.py:1101-1117` — "urun=no-op"
pinned for *command re-dispatch*, but it also skips the `on_message_edit`
**listeners**); session creation dispatches no `on_member_join`
(`engine.py:1396-1401`); there is no voice-join/leave or reaction act type
(`engine.py:1413-1435`, unknown types are refused). Product listeners exist
for all of these (edit log `Events/messages.py:129-178`; welcome
`Events/onboarding.py:141-147`; voice room lifecycle
`Commands/private_voice.py:738-790`). Affected: N7a, N19, N11, N12
(observation), N5. Harness card H5.

## Per-scenario evidence (the especially-verify list)

### 1) N6 — panel grant flow end-to-end (P2, BLOCKED)

Real product paths (there are two, and **no setup-panel path**):

- Prefix: `f.panel-permission add <hedef: Role|Member|User> [seviye=read]`
  (`permissions.py:816-844`, TR alias `panel-yetki ekle`), body
  `_panel_grant` (`:328-352`) upserts `panel_access_controls`.
- Slash: `/yetki panel-ekle hedef:<picker> seviye:<read|write choice>`
  (`permissions.py:564-583`).
- Setup panel: `SetupDropdown` options are exactly
  log/ticket/voice/level/form/suggestion/automod/forum/giveaway/language/welcome
  (`setup.py:2534-2546`) — **no permissions category exists**, so the
  "setup paneli permissions butonları" flow the task posits is absent in
  product (discoverability gap A sev-3; the command path is the real door and
  `f.help` lists it for owners).

Why the persona could not complete it: **converter, not form choice.**
Probe at HEAD, all forms (`@Moderatör`, plain `Moderatör`, `<@&4002>`, TR
alias, slash-as-text) → `BadUnionArgument`, table stays empty (RC-1/RC-2).
Form-by-form on real Discord: plain name `Moderatör` converts by name and
**works**; `@Moderatör` and `<@&4002>` fail (the latter also in emu, because
4-digit fake ids cannot match the snowflake regex). The slash picker path is
untestable in emu because `_handle_slash` rides prefix dispatch
(`engine.py:1054-1076`). Minimal product fix is P1 (taxonomy + a
target-parse hint naming valid forms); the emu completion proof needs H1.

### 2) N7 — log gap (P3)

(a) **Edit (B).** Product listener `Events/messages.py:129-178` logs
old/new content to the DB (`log_db_event`, gated by the `msg_edit_on`
settings key, `core/database.py:697-746`) and, when `msg_edit_on=1` **and**
`msg_channel` is set (`:137`), posts an embed with old/new fields
(`:171-172`). The emu edit act dispatch­es nothing (`engine.py:1101-1117`);
probe with `f.log text edit on` already applied: `db_event_logs` stayed `[]`
after an edit. Note the second-order block: even with dispatch, the Discord
embed leg needs `msg_channel`, which the persona could not set because of
N7c — so in emu today *neither* leg can ever fire.
(b) **Purge content (A sev-3).** `purge` deletes, then
`_log(ctx, "PURGE", ctx.channel.id, "{n} mesaj silindi")`
(`moderation.py:854-857`) — the mod-log row (`log_admin_event`,
`core/database.py:690-695`) carries action/target/reason only, **never the
deleted contents**; the result embed is count-only by construction
(`moderation.py:859-864`). Deleted *content* reaches a log channel only via
`on_message_delete` (`Events/messages.py:43-126`, content field `:119-120`)
when `msg_delete_on` + a channel are configured — and bulk purge surfaces as
`on_bulk_message_delete` (`:180-202`), whose embed is again count-only.
"Why only a number": that is literally all three product writes contain.
Two rendering nits in the one visible row: actor = `FakeMember` repr (B,
RC-1; `moderation.py:1927`) and target `<@2001>` — the channel id rendered
through the user-mention template (`moderation.py:857` passes
`channel.id`; `:1929-1930` formats `target_id`) (A sev-4).
(c) **`f.log set` (B sev-2).** Signature `log set <type> <channel:TextChannel>`
(`settings.py:85-101`, types `mesaj/mod/…` `:44-53`). Both persona forms
(raw id, `<#id>`) die in the converter: probe log
`ConversionError(AttributeError("'FakeGuild' object has no attribute 'text_channels'"))`
→ generic embed (RC-1/RC-2). On real Discord both forms convert; the toggle
forms (`f.log text delete|edit on`,
`settings.py:135-141`) work in emu today, as the persona saw.

### 3) N8 — AutoMod (P3)

- Setup surface: `f.automod` hybrid group (`automod.py:298-301`), plus
  `antilink/antispam/antiprofanity/antizalgo/whitelist` subcommands
  (`:347-498`), **every leaf `@kumiho_check("owner")`** — admins and
  panel-granted roles pass `core/checks.py:182-189`, a bare moderator does
  not. There is also a full panel path (`AutoModSetupView`,
  `setup.py:1770`, reachable from `/setup` → automod) with the same guard.
- Why P3 was denied: the fixture seed grants only
  `("modpanel","purge","warn","kayit","modlogs")` to role 4002
  (`fixtures.py:31-34`, applied `engine.py:1391-1392`). The `automod` root is
  absent from the seed list, so denial is by construction, not behaviour
  evidence about a real grant. (B sev-3, H8.)
- Why absent from tour/help: tour `CATEGORIES` moderasyon entries list
  modpanel/kick/ban/purge/warn/modlogs and nothing else
  (`core/onboarding.py:137-147`); the interactive help filters owner-gated
  commands out for the moderator (`main.py:649-650`), and the one direct
  query degenerates to the empty-category embed (RC-4). Trigger leg is
  therefore untestable from the P3 seat; no product claim either way.

### 4) N9/N10 — disable round-trip + category bulk visibility (P2)

N9 product reality: `f.komut-kapat ping` → `command_permissions.is_enabled=0`
(`permissions.py:521-524`); guild owner and bot owner **bypass any rows**
(`core/checks.py:126-133`, checked before `is_enabled` at `:154-155`), so the
owner's own `f.ping` returning Pong is designed behaviour, not bypass-by-bug
(C note). A regular member gets `CommandDisabled` →
`errors.command_disabled_server` ("This command has been completely disabled
on this server.", keys verified in all 4 locales) via
`command_errors.py:269-274`. The persona could not observe that message
because each emu session is a fresh universe (RC-3 mechanics, B). The
actorless confirmations are real: `perm.disabled_body`/`enabled_body` name
only the command (A sev-4, P5-card locales/embeds in `permissions.py:526-530,558-562`).
N10 product reality: `f.kategori-izinleri rol-ayarla <kategori:CategoryChannel>
<rol:Role> <ac|kapat>` (`permissions.py:724-792`; visibility applies to the
category **and every channel under it**, `_apply_role_visibility` `:221-239`)
and `… senkronize <kategori>` (`:662-722`, confirm-gated). The persona's
target `mod-log` is a *channel*, not a category — with a real category the
command resolves; in emu there are no category objects and no
`FakeGuild.categories`, so the converter dies first (B, RC-1). The generic
error (instead of "not a category / valid categories are …") is RC-2 again.

### 5) N12 — owner leaves the room (P2; cf. N11 guest view, P5)

Deterministic from product code (emu cannot stage a voice join, B):
`on_voice_state_update` (`private_voice.py:738-790`) — on leave, if members
remain, **nothing happens to ownership**: no transfer, no notice; the
`private_voice_rooms.owner_id` row still names the departed owner. Only when
the room empties is it deleted (`:770-778`; backstop loop `cleanup_empty_rooms`
`:564-613`). Transfer exists only as a manual panel button
(`pv_transfer`, `:488-497`) inside `PrivateVoiceView`, whose
`interaction_check` is owner-only (`:365-372`) — so after abandonment
* nobody present can operate any panel button (lock/kick/transfer all dead)
until the room empties. Lock/kick for guests: buttons exist in-room
(`pv_lock :373`, `pv_kick`, `pv_hide`, whitelist/banlist selects;
kick/lock act via `channel.set_permissions`/`member.move_to`) but are
discoverable only from inside the room (A sev-3, with N11).
Classification: **A sev-3** — orphaned ownership is a product lifecycle gap
(card P8: auto-transfer to the longest-present member on owner leave, or
staff-takeover). The persona's "unreachable" observation itself is B.

### 6) N13 — i18n residuals (P4; N2 flip from P1)

(a) Suggestion "Dene" in DE/FR — **B, invalidated** (RC-3): sequential probe
label = `Versuchen`; code localizes the button from the same locale as the
embed (`main.py:1448-1454,1573-1581`). (b) Wallet `` `869` coin `` — **A
sev-4**: the unit is a hardcoded literal in every economy field
(`economy.py:1101` daily; siblings `:918-920,990-991,1059-1060,1160,1495-1496,1572,2580,2751`),
while the body sentence localizes the unit (`economy.daily_success_body` DE
"… Münzen …", verified). (c) FR register — **A sev-5**: panel title
`🌐 Ta langue` (`locales/fr.json:2931`, tu-imperative copy) vs formal vous in
tour (`:1261-1266`) and suggestions (`:2894-2895`). (d) Daily cooldown across
the switch — **B, invalidated** (RC-3; probe waits correctly, product keying
locale-free). (e) Rank — **A/C sev-4 + B sev-4**: the success path sends
*file only* (`leveling.py:893`); the localized text embed exists only on the
render-failure path (`:876-891`). The Turkish `[dosya eklentisi: …]` text is
the emu's hardcoded placeholder (`engine.py:681`), not product text.

### 7) N15 — ticket add-user + claim (P3)

Product paths both exist, through different doors: panel buttons on the
ticket panel (`claim_ticket_btn` → `tickets.py:414-505`, gated inside to
support-role/support-users/admin `:463-472`; `add_member_ticket_btn`/
`remove_member_ticket_btn` `:540-555` → `_can_manage_ticket` `:886-895` =
ticket owner **or staff**), and commands `f.ticket add|remove <member>`
(`:970-1023`, `:1025-…`) which additionally require the channel to be a
ticket channel (`:990-998`). The command door is, however, hung on
`@kumiho_check("owner")` at group root and both leaves (`:903,974,1029`), so
a staff moderator can use the panel but not the command — gate asymmetry
(**A sev-3**, card P6). Claim-as-command does not exist under any probed name
because claim is button-only by design (C; discoverability nit A sev-4: the
group help (`:917-921`) advertises add/remove but never claim). The persona
reached none of it because emu seeds no ticket channel/`active_tickets` row
and P3 lacks the owner gate (B).

### 8) N16 — giveaway (P5)

- Authority: every mutating leaf is `@kumiho_check("owner")`
  (`giveaways.py:350,483,634`); the panel re-checks the same owner gate
  (`_panel_can_start`, `:145-158`). The Etkinlik fixture is
  manage_guild/manage_channels, *not* administrator (`engine.py:52-54`), so
  P5's denials are the designed gate working — "Etkinlik rolu fixture'i mi
  yetersiz" → yes, relative to this product's admin-only design (C; card D3
  asks whether an event-role grant path should exist, mirroring N8/N15's
  panel-grant mechanism — which itself is unproven in emu per N6).
- Reroll matching: product looks the record up by the *Discord message id*
  stored at creation (`giveaways.py:187-198`, `:485-519`). Emu message ids
  are `m4`-style strings and no record was ever stored (next point), so
  `reroll m4` → Invalid information and `reroll 123456789` → Record Not
  Found are harness consequences (B), correctly shaped product errors.
- Why start never registers (B sev-2, probe): text start posts the embed,
  then `await msg.add_reaction("🎉")` (`:185`) raises `AttributeError` on
  the fake `SimpleNamespace` message (RC-1) → generic error, record append
  (`:187-198`) never runs, `list` stays empty. Modal path dies the same way
  (P5 transcript `act hatasi … 'add_reaction'`).
- Edit: no `edit` subcommand exists (persona probe; subcommands are
  start/end/reroll/list/panel) — **C sev-4 feature absence** (D2).
- Discoverability: no tour category/entry anywhere
  (`core/onboarding.py:60-153` has no giveaway entry) — **A sev-3**; the cog
  *does* declare category `Genel Araçlar` (`giveaways.py:203-204`), so its
  absence from P5's paged help categories is the RC-4 filtering/pagination
  behaviour, persona-observed.

### 9) N17/N18 — inventory use (P5, works) / suggest chain (P5, broken in emu)

N17 product-verified by the persona end-to-end (daily/work → market buy →
`f.inventory use scratch_card` → consumed): the verb exists as
`inventory_group` + `use` subcommand (`economy.py:1580-1613+`). Residual
friction is real but minor (A sev-4): the inventory panel is a view-less
embed (`:517`) with no Use button/select, and rows print display names while
`use` keys on the market item id — the user must cross-reference `/market`.
N18: bare `f.suggest` behaviour is product-consistent (setup panel only for
`manage_guild`, usage hint otherwise — `suggestions.py:334-353`; P5's
fixture *has* manage_guild, so seeing the panel is correct, and its select
denial comes from the setup guard). The chain then breaks in emu at RC-1
points: `suggest channel` TextChannel converter (probe: generic error, all
forms), then panel-set + `send` → embed posts, `add_reaction` dies
(`suggestions.py:410-412`) → "Could Not Be Sent", and the id is `#None` from
the lazy schema (RC-1). Product-side truth the persona could not reach:
voting is reaction-based 👍/👎 added at `:411-412` (no buttons on the card —
C/B for voteability), and `_update_status` (`:479-561`) rewrites the board
embed and confirms to the *staff invoker* — **it never DMs the suggestion
author** (`:531-561` contains no author send), so "status DM" is an A sev-3
gap (card P7), not just an emu unreachable.

### 10) N19 — join flow (P1)

Product welcome **exists and is push, not pull**: `on_member_join`
(`Events/onboarding.py:141-147`) sends the tour embed DM-first, falling back
to a configured channel or the auto-picked writable channel (`:88-139`),
kill-switchable via `ONBOARDING_WELCOME`. The persona saw none of it because
emu session creation seeds a member without dispatching the join event
(`engine.py:1396-1401`) — **B sev-2** (H5). Auto-role: no bot-side join
assignment exists (join only restores saved roles, early-return when none —
`Events/members.py:125-136`), so "oto-rol bildirimi yok" is a true product
absence (C sev-4) — distinguished from the welcome, which is purely the
harness's missing dispatch.

### 11) N20 — language chain (P3)

Design chain is user pref > guild default > `en`
(`core/i18n_store.py:155-173`); P3 verified pref-TR beating guild-EN in-panel
and in `f.tur` output — that link is sound. The reset link is broken **in
the harness**: probe reproduced P3 exactly (reset notice claims English
default while the panel still reads "Türkçe (sunucu varsayılanı)", and the
preference resurrects on reopen; `db.users` unchanged). Mechanism: product
`delete_user_locale` deletes the SQL row (`i18n_store.py:223-228`), but
`FakeDB.get_user_locale` never returns `None` — it falls back to
`(self.locale, "explicit")` (`fixtures.py:247-250`) and its dict is never
synced from the SQL delete. On the real DB (`core/database.py:421ff`) the
row is gone and the chain falls through correctly. Two-guild leg: one guild
per session by construction, guild default seeded from the session locale
(`engine.py:257-272`) — **B sev-3**, unrepresentable today (H6/H8).

### 12) N1–N5 status check (P1/P4)

- **N1 mention** — unchanged C/A sev-3 decision from EVALUATION-EMU (EMU-18):
  `command_prefix="f."` only (`main.py:1061`); no `when_mentioned_or` added
  since. Emu mention act faithfully surfaces the silence (`engine.py:1079-1098`).
- **N2 parser** — product/discord.py semantics, all confirmed in code paths:
  prefix match is exact and case-sensitive at message start (leading spaces
  and `F.` never reach dispatch — the emu pre-gate at `engine.py:1035`
  mirrors this); command names are case-sensitive, but `CommandNotFound`
  after a valid prefix gets the difflib suggestion + working Dene button
  (`main.py:1539-1585`, case-insensitive candidate match `:75-91` of the
  test-pinned helper). The asymmetry `F.HELP` silent vs `f.TUR` forgiven is
  therefore real on Discord too (A sev-3; a near-prefix hint hook in
  `on_message` is the minimal product option — D1 card covers the decision).
- **N3 cooldowns** — generic `CommandOnCooldown` → ⏳ embed + help button
  (`command_errors.py:287-295`); economy daily/work use their own ⚠️ warning
  embeds (`economy.py:1079-1089,1117-1127`) with slash footer and no button
  and no absolute reset time. Two presentations for one concept (A sev-4).
  Ping's own bucket is `1 per 5s` (`Commands/utils.py:91-92`), so the
  persona's success/cooldown alternation at ~4s ticks is faithful. "wait
  1 seconds" is the un-pluralized `errors.duration_seconds` string (A sev-5,
  card P4). No spam-escalation design exists (C sev-5).
- **N4 hidden channel** — nothing to leak in product: the bot only receives
  messages from channels it can see; emu adds *no* hidden/forum/thread
  fixture and drops unknown-channel acts silently (`engine.py:955-960`) —
  surface absence, not a pass or a leak (B sev-3). Caveat worth one line:
  on the *prefix* path the tour's "only visible to you" claim is not
  enforceable (ephemeral is interaction-only; cf. `main.py:1542-1544`), so a
  prefix `f.tur` in a staff channel *is* channel-visible on real Discord
  (A sev-5 copy/behaviour nit).
- **N5 reactions** — no reaction act exists in the client protocol (unknown
  type refused, `engine.py:1435`; a raw probe's `ok:true` changed nothing —
  P1). Product-side, users cannot leave reactions through any feature; the
  bot itself only *adds* reactions (giveaway/suggest). B sev-3 for proof,
  C sev-5 for the absence itself.

## FIXLIST-R6

Product and harness cards are listed separately, grouped by file so they can
run as parallel cards. ★ = must close before product ship. Harness cards are
not ship-gating for the product, but **H1–H6 must close before any EMU-R7
round can claim N6/N7/N16/N18/N19/N20 proven**.

### Product cards

| Card | Files | Fix (minimal) |
|---|---|---|
| **P1 ★** (RC-2) | `core/command_errors.py` | Classify `BadUnionArgument` and `ConversionError` (wrap-unwrap via existing `unwrap_error`) as `bad_argument` with usage line + argument hint; not `unexpected`, no ERROR log. Tests: union-conversion failure on a Role\|Member\|User param renders the argument hint. |
| **P2** (RC-4) | `main.py` | `send_cog_help`: when `filtered` is empty, send the localized not-available/permission message instead of the empty category embed. `send_bot_help`: store the filtered list in `valid_mapping` so category counts match the visible pages. |
| **P3** (N13b) | `locales/{tr,en,de,fr}.json`, `Commands/economy.py` | Add `economy.unit_coin` (TR `coin`, EN `coin`, DE `Münzen`, FR `pièces`) and use it in every `` `{n}` coin `` field (`economy.py:918-920,990-991,1059-1060,1101,1160,1495-1496,1572,2580,2751`). |
| **P4** (N3, N13c) | `locales/*.json`, `core/command_errors.py` | Pluralize `errors.duration_seconds` via the existing `plural()` helper (`format_retry_after`, `:86-99`); normalize FR register to vous in the language-panel strings (`fr.json` `lang.*`, e.g. `:2931`). |
| **P5** (N7b) | `Commands/administration/moderation.py`, `Events/messages.py` | Include deleted-message samples (author + truncated content, capped) in the PURGE mod-log row and/or the bulk-delete embed; render a channel target as `#name`/`<#id>` instead of `<@id>` (`moderation.py:857,1927-1930`). |
| **P6** (N15) | `Commands/tickets.py` | Drop `@kumiho_check("owner")` from `ticket add`/`remove` leaves (`:974,1029`) in favour of the existing `_can_manage_ticket` check (`:886-895`) so staff command==panel; keep `setup`/group root owner-gated. Mention the claim **button** in the group help text (`:917-921`). |
| **P7** (N18) | `Commands/suggestions.py` | In `_update_status` (`:531-561`), DM the suggestion author the new status + reason (best-effort try/except, mirroring other DM-fallback patterns). |
| **P8** (N12) | `Commands/private_voice.py` | On owner leave with members remaining (`:758-790`): transfer `owner_id` to the longest-present remaining member (DB update + timeline entry), or explicitly mark the room staff-manageable; currently `PrivateVoiceView.interaction_check` (`:365-372`) locks everyone out. |
| **P9** (N8/N16/N11) | `core/onboarding.py` | Discoverability: add AutoMod to the tour moderasyon entries (`:137-147`); add giveaway and private-voice entries (new category or into existing ones) in the fixed `CATEGORIES` list (`:60-153`). Text-only change. |
| **P10** (N9 confirms) | `Commands/administration/permissions.py`, `locales/*.json` | `perm.disabled_body`/`enabled_body`: include actor and, on disable, the re-enable hint for staff (`f.komut-ac <name>`). Cosmetic; batch with P3 locale pass if desired. |

### Harness (emulator/fixtures) cards

| Card | Files | Fix (minimal) |
|---|---|---|
| **H1** (RC-1) | `docs/night-shift/ux-sim/fixtures.py` | `FakeGuild`: add `_roles` ({id: FakeRole}), `text_channels`/`voice_channels`/`categories` properties (type-filtered views of `channels`/`roles`), so discord.py converters resolve. Note: 4-digit fake ids still miss snowflake regexes — name-based forms are the emu-provable path; document this in the emu README. |
| **H2** (RC-1) | `docs/night-shift/ux-sim/fixtures.py` | `FakeChannel.send` returns a `FakeMessage`-shaped object with `add_reaction` (recorded no-op), `edit`, `delete`, `fetch_message` support — unblocks giveaway record + suggest send. |
| **H3** (RC-1) | `docs/night-shift/ux-sim/fixtures.py` | Add `suggestions` to `_FAKE_FIRST_TOUCH_DEFS` (`suggestion_id INTEGER PRIMARY KEY AUTOINCREMENT`, mirroring the `warns` pattern `:158-163`) so `#None` becomes a real id. |
| **H4** (N20) | `docs/night-shift/ux-sim/fixtures.py` | Locale coherence: `get_user_locale` returns `None` when absent (real-DB contract); sync the `users` dict on SQL `DELETE FROM user_preferences` (intercept in `FakeDB.execute`) or add a `delete_user_locale` method the store can call. Re-probe N20 reset after. |
| **H5** (RC-5) | `docs/night-shift/ux-sim/emu/engine.py` | Dispatch lifecycle events: `act_edit` fires `on_message_edit` listeners with before/after message copies (keep the no-re-dispatch pin); session creation fires `on_member_join` (welcome leg); add `voice_join`/`voice_leave` and `reaction` act types. |
| **H6** (RC-3) | `docs/night-shift/ux-sim/emu/engine.py`, `server.py` | Session isolation: serialize session creation against live sessions (refuse/warn when another session is active), or give each session its own FakeDB. Until then, EMU rounds must run personas **sequentially**; re-run N13a/N13d/N2-flip isolated and amend this file. |
| **H7** (N14/N13e) | `docs/night-shift/ux-sim/emu/engine.py` | Surface honesty: `_embed_dict` gains an `ephemeral` key (`engine.py:564-578`); attachment placeholder becomes language-neutral `[attachment: {name}]` (`:681`) instead of Turkish. |
| **H8** (N8/N10/N15/N4) | `docs/night-shift/ux-sim/fixtures.py`, `emu/engine.py` | Fixture completeness: seed a category with channels in the example guild; seed one `active_tickets` ticket channel; add opt-in hidden/forum channel types; extend `MODERATOR_SPECIAL_ROLE_COMMANDS` (`fixtures.py:34`) only via explicit scenario requests (e.g. an `automod_grant` seed flag), never silently. |
| **H9** (N7b) | `docs/night-shift/ux-sim/fixtures.py` | `FakeMember.__str__ = name` (keep `__repr__` for debugging) so log/history rendering matches real `discord.Member`. |

### Design decisions for the owner (no card until decided)

| # | Decision | Where |
|---|---|---|
| D1 | Mention-as-prefix (`when_mentioned_or("f.")`) and/or near-prefix typo hint — N1/N2, open since EMU-18 | `main.py:1061`, `on_message` |
| D2 | Giveaway `edit` subcommand (prize/duration/winners before finish) — N16 feature absence | `Commands/giveaways.py` |
| D3 | Should non-admin event roles (Etkinlik) be able to start/reroll giveaways via a panel grant, like other owner-gated surfaces? — N16/N8/N15 share this question | `giveaways.py:145-158`, `core/checks.py` |
| D4 | Rank text fallback on the success path (embed + file, as the failure path already does) — N13e | `Commands/leveling.py:876-893` |
| D5 | Confirm/document the guild-owner bypass of command-disable in user-facing copy — N9 | `core/checks.py:131-133` |

## Ship-before-close checklist

- ★ **P1** (error taxonomy for converter failures) — the only R6 product item
  that misleads real users on common inputs today.
- Before the next emu round claims these scenarios proven: **H1, H2, H3, H4,
  H5, H6** (concurrency), then re-run N6, N7, N13a, N13d, N16, N18, N19, N20
  isolated and amend this evaluation.
- Everything else (P2–P10, H7–H9, D1–D5) is backlog polish/discoverability;
  none of it gates a product ship.
