# EMU-EVAL-R7 — Classification of the R7 residuals (giveaway grant/record, purge content, suggest) + FIXLIST-R7

- Scope: classify the eight R7 residuals from the persona reports
  (`emu-runs/persona-p{1..5}-report-r7.md`, transcripts P1/P2/P3/P5) as
  **A** (product) / **B** (emulator) / **C** (design decision), with severity,
  source evidence (`file:line`) and runtime-probe evidence. No product, test,
  or emulator code was changed; probes ran from scratch only (one script,
  `Data/giveaways.json` backed up and restored, sessions sequential).
- Inputs read after `git merge main` (FF to `2777ad0`).
- Probe method: drove the real emulator engine in-process
  (`Emulator.create_session` / `act`, hermes 3622db9e venv python — the
  system python lacks `oracledb`), plus pure-function probes for the purge
  formatter and the `events.messages.*` locale keys. Decisive excerpts are
  quoted inline per finding.
- Severity: 1 = ship-blocking product defect · 2 = major (flow broken for
  real users, or scenario proof blocked) · 3 = moderate · 4 = minor ·
  5 = cosmetic.

## Headline

**The R7 walls are still mostly harness, but one root cause now explains
three of them.** DEC-D3's product gate works (probe below); giveaway
record/fetch, suggest status, and the invisible purge samples all trace to
the same emu capture layer: captured sends are never registered in
`FakeChannel._sent_messages`, and `FakeChannel.purge` returns contentless
stand-ins. One genuinely new product defect was confirmed: the
`events.messages.*` locale keys are missing in all four locales, so every
edit/delete log embed prints raw keys as its chrome. The tour
language-gate-after-reset is a deliberate design with an inconsistent
surface, not a fallback bug.

## Verdict summary

| # | Residual | Class | Sev | One-line verdict |
|---|---|---|---|---|
| 1 | DEC-D3 grant never opens for P5 | B (+A/C sub) | 2 | Product gate is real and probe-verified: a `command_permissions` row `giveaway → [Etkinlik]` opens typed start **and** the panel. The emu fixture simply never seeds that row for the Etkinlik role (4006). |
| 2 | Giveaway end/reroll/edit chain breaks | B (+A sub) | 2 | Record stores the capture-send id `99001`; `fetch_message` searches `_sent_messages`, which capture sends never populate → `NotFound` at every later step. Product sub-defect: `end` reports winner-announced success even when the fetch failed. |
| 3a | Purge shows a count only | A closed, B residual | 2 (proof) | FIX-R6-P5 is implemented in product (samples in the mod-log reason, `#name`/`<#id>` target) and probe-verified; in emu the fake purge returns contentless stand-ins, so samples are empty. |
| 3b | Edit-log embed prints raw i18n keys | A | 2 | 13 of 14 `events.messages.*` keys are missing in tr/en/de/fr; `t()` returns the key verbatim. Old/new values are correct; all chrome (title, desc, field names, footer) is raw. |
| 4 | `f.log set <#id>`/bare-id converter errors | B (documented) | 4 | Known, documented emu boundary (README). Name form works; id forms give a proper converter embed now, and convert fine on real Discord. |
| 5 | Tour gates after language reset | C (+A sub) | 3 | Deliberate: the gate condition is "no stored user preference", guild default notwithstanding; Skip then continues in the resolved (guild-default) language. The panel/tour surfaces disagree about what "server default" promises. |
| 6 | Suggest approve/deny unreachable; no tally; author DM unseen | B (+C sub) | 2 | Same fetch wall as #2, struck **before** the DB update and the author DM. Bypass probe: status flips, card edits, DM embed is produced — FIX-R6-P7 works. Tally never updates anywhere (no reaction listener exists in product). |
| 7 | Typed-mention message form silent | B | 2 | The emu message-act gate only dispatches `f.`-prefixed text; the mention *act* bypasses the gate and passes `mentions=[bot]`. Product `when_mentioned_or` would dispatch the typed form identically on real Discord. |
| 8 | P2 N6 grant verdict | Verified, with B caveats | — | Grant lifecycle by name form is real end-to-end (transcript + product counterparts 1:1). Post-grant purge opening is transcript-verified but **not** causally attributable to the grant (seeded moderator grants pre-open it; per-session DBs isolate the row). The `<@4002>` list wart is a fake-`isinstance` artifact. |

## Per-finding evidence

### 1) DEC-D3 giveaway grant — product gate exists; the seed does not (B sev-2)

Product side, three facts:

- The owner gate for every mutating giveaway leaf is
  `evaluate_kumiho_permissions(..., "giveaway", "owner")`
  (`Commands/giveaways.py:379,413,493,546,754,905`; panel re-check
  `_panel_can_start` `:145-158` uses the same root).
- DEC-D3 unified the panel entry under the same root key:
  `"giveawaypanel": "giveaway"` in `PERMISSION_KEY_RENAMES`
  (`core/checks.py:53-58`), so `_permission_key(giveawaypanel)` resolves to
  `giveaway` (`core/checks.py:200-213`) and pre-existing `giveawaypanel`
  rows still match via the legacy reverse probe (`:147-154`).
- The gate consults `command_permissions.allowed_roles`: a row
  `giveaway → ["4006"]` admits role holders before the admin/owner fallback
  (`core/checks.py:156-195`). That row is written by the permission surface
  (`f.permission add <komut> <rol>`, `Commands/administration/permissions.py`
  `yetki` group, INSERT at `:413`), **not** by `f.panel-permission add`,
  which writes the separate web-panel table `panel_access_controls`
  (`permissions.py:328-345`) and never opened owner-gated commands.

Why P5 was denied everywhere: the fixture seeds command-permission rows
only for the Moderator role and only for
`("modpanel","purge","warn","kayit","modlogs")` (`fixtures.py:31-34`,
`seed_moderator_special_role_grants` `:550-577`, applied per session at
`emu/engine.py:1660-1665`). The Etkinlik persona (role 4006,
`emu/engine.py:411-418`) gets no `giveaway` row — there is no seed function
or session flag for it, unlike the explicit `automod_grant` opt-in
(`fixtures.py:48-50,534-548`). Denial at all three surfaces is therefore
the designed gate working on an unseeded universe.

Probe (in-process, sequential): p5 session, `f.giveaway start 1h Nitro 1`
→ `❌ Yetki reddedildi`; insert
`command_permissions(3001, "giveaway", 1, '["4006"]')` into the session DB;
same command → `🎊 YENİ ÇEKİLİŞ!` + `✅ Çekiliş Başlatıldı`, record written
(`message_id 99001`); `f.giveawaypanel` → panel opens. **The product gate
accepts a granted event role on typed and panel paths alike; (a) is yes,
(b) is the whole residual.**

Sub-findings: (i) discoverability — help text says "özel yetki verilmiş
roller kullanabilir" (persona step 8) but no giveaway surface names the
granting command (`f.permission add giveaway <rol>`), and the similarly
named `panel-permission` surface grants something else entirely (A/C
sev-4). (ii) Bare `f.giveaway` is owner-gated (`giveaways.py:379-380`)
while `list` is public (`:858`, no check), so the group view refuses a
user who may list — friction, sev-4.

### 2) Giveaway record matching — capture ids never enter the fetch registry (B sev-2, A sub sev-4)

The record is keyed by the Discord message id returned by `channel.send`:
`_create_giveaway` stores `msg.id` (`Commands/giveaways.py:244-259`), and
`end`/`edit`/`reroll` first match that id in `Data/giveaways.json`
(`:514-517`, `:623-642`, `:772-793`), then call `channel.fetch_message`
(`:316`, `:675`, `:806`).

In emu, channel sends are replaced per act by `make_capture_send`
(`emu/engine.py:910-928` `_install_capture`; `emu/fakes.py:219-255`), which
returns a `FakeMessage` with id from a per-install counter starting at
`99001`. It appends only to the act `outputs` (and optionally `sent_log`) —
it never registers the message in the channel's `_sent_messages` list,
which is the only registry `FakeChannel.fetch_message` searches
(`fixtures.py:990-1011`). The STATE id (`m7` in the persona transcript) is
a third, unrelated id space assigned when outputs are rendered.

Probe: after a seeded start, the JSON record holds
`{'message_id': 99001, ...}` while `channel._sent_messages == []` and
`fetch_message(99001)` → `discord.NotFound 404`. Consequences per step:

- `edit 99001` → record found, fetch raises → `❌ Mesaj Bulunamadı`
  (`giveaways.py:674-683`). Matches persona steps 22–23.
- `end 99001` → fetch raises inside `_end_giveaway`, which silently moves
  the record to history and returns (`:315-328`); no `msg.edit`, no winner
  send — yet the `end` command then unconditionally sends the success
  embed whose body claims the winner was announced (`:528-540`). This is
  the persona's "onay geldi ama STATE'te duyuru yok" (step 27). The
  misleading success wording is a product sub-defect (A sev-4): on real
  Discord this branch means "the announcement was deleted", and the user
  is told the opposite.
- `reroll 99001` → record is in history, fetch raises →
  `❌ Mesaj Bulunamadı` (`:805-814`).

Second layer, proven by reading: even with registration, entrants would
read empty — the emu reaction act records only on the STATE message
(`emu/engine.py:1327-1330`) and never mirrors onto a fetched message's
`reactions`, so `reaction.users()` (`giveaways.py:345,826`) finds nobody.
On real Discord both legs work: the send returns the real message (the
product also adds the bot's own 🎉 at `:245`) and user reactions land on
that same object. **Classification: B root cause (capture/registry +
reaction mirroring), one A wording sub-defect.**

### 3a) Purge delete leg — product fixed (FIX-R6-P5), emu proof empty (B sev-2 for proof)

FIX-R6-P5 is implemented exactly as the R6 card specified:

- `purge` deletes, then builds the mod-log reason with capped samples:
  `format_purge_log_reason(count_line, deleted, ...)`
  (`moderation.py:854-870`), samples capped at 5 lines × 120 chars inside a
  900-char reason (`:2180-2248`).
- The channel target renders `#name` when resolvable, else `<#id>` —
  `format_modlog_target` (`:2157-2176`), used both in the stored reason's
  channel label (`:867-868`) and in the kayit rendering (`:1941-1945`),
  so `<@id>` user-mention rendering is gone.

Probe: `format_purge_log_reason("1 mesaj silindi", [msg(author=deniz,
content="r7 silinecek DEL456")], channel_label="#genel")` →
`'1 mesaj silindi\n#genel\nSilinen mesaj örnekleri:\n- deniz: …DEL456'`.
So on real Discord the kayit row (persona P3 saw "Yetkili: deniz • Hedef:
#genel") now also carries the deleted content in its reason field. The
**result embed stays count-only by design** (`:872-877`) — the persona
looked at the result embed; the R6 acceptance surface was the log row.

Why emu still shows a bare count: `FakeChannel.purge` returns
contentless stand-ins (`fixtures.py:1013-1019`,
`[SimpleNamespace(id=88000+i) ...]` — no `author`, no `content`), so
`purge_deleted_samples` legitimately finds nothing (probe: `[]` for the
stand-ins vs `['deniz: r7 silinecek DEL456']` for contentful messages).
FakeChannel also has no `history()`, so the confirm preview falls back to
amount-only (`moderation.py:2289-2310`). **Residual is harness fidelity,
sev-2 for proof purposes; the product card is closed.**

### 3b) Edit-log raw i18n keys — real product defect (A sev-2)

`Events/messages.py` renders the edit/delete/bulk embeds from
`events.messages.*` keys (`:136,138,142,144,160,161,180,181,205,206,
211-213,234,235`). Probe across all four locales: **only
`bulk_samples_field` exists**; the other 13 keys (`edited_title`,
`edited_desc`, `old_message_field`, `new_message_field`, `footer_ids`,
`no_content`, `deleted_title`, `deleted_desc`, `mod_deleted_title`,
`mod_deleted_desc`, `content_field`, `bulk_deleted_title`,
`bulk_deleted`) are absent in tr/en/de/fr alike, `has_key` is False, and
`t()` returns the raw key (with a missing-key warning per render). This
matches the persona transcript exactly: old/new **values** correct
(`:180-181` fall back per-message, values are user content), every chrome
string raw. The same defect hits the single-delete and bulk-delete embeds
in the same file, not only the edit embed P3 exercised. Minimal fix =
add the 13 keys × 4 locales (the values already flow correctly).

### 4) `f.log set` id/mention forms — documented boundary (B sev-4, closed)

The emu README documents this precisely (`emu/README.md:316-330`): fake
ids are 4-digit, discord.py mention/id converters require 15–20 digit
snowflakes, so `<#2003>` and `2003` cannot convert in emu and surface as
ordinary converter errors; **name forms are the emu-provable path**; "On
real Discord all three forms convert; do not report mention/id-form
failures in emu as product bugs." Post-HA the name form works through the
real converter (`FakeGuild.text_channels`, `fixtures.py:1112-1119`), and
the failing forms now produce the specific bad-argument embed
(`❌ Geçersiz bilgi` + example, via `core/command_errors.py:382-386`)
instead of R6's generic crash. Product signature is
`channel: discord.TextChannel` (`settings.py:86`), which accepts all
three forms on a real guild. **Settled: B, documented, no action beyond
the standing README note.** (The P3 side-note that log embeds carry no
channel tag in STATE is the same capture-layer family as H-R7-1, sev-5.)

### 5) Tour gate after reset — deliberate design, inconsistent promise (C sev-3, A sub sev-4)

Not a fallback bug. `needs_language_gate` is true iff the user has **no
stored preference** (`core/onboarding.py:577-589`, `entry is None`); the
guild default is never consulted. The `tur` command gates first and only
then falls through to the tour (`Commands/onboarding.py:80-85`), passing
the resolved locale (user > guild > en, `core/i18n_store.py:155-173`) to
the gate view; Skip opens the tour in that resolved locale without saving
(`core/onboarding.py:635-642`). After a reset the user is
indistinguishable from a never-configured user, so the gate reappears —
by construction, and the comment at `Commands/onboarding.py:78` ("auto-
record must not pre-empt the gate") shows the ordering is intentional.

The residual wart is surface consistency (A sev-4): the language panel
says "(server default)" applies after reset, while the first `f.tur`
asks for a language anyway; and the gate offers only TR/EN buttons
(`core/onboarding.py:603-606`) even when the guild default is DE/FR —
Skip is then the only correct path. Minimal product options: make the
gate guild-aware (skip the gate when a guild default exists), or keep
the gate but have its copy name the guild default it will fall back to.
Owner decision; no harness involvement.

### 6) Suggest chain — same fetch wall; DM verified behind it (B sev-2, C sub sev-4)

The chain breaks at exactly one step, and it is the #2 wall again:
suggest send stores the capture id into `suggestions.message_id`
(`Commands/suggestions.py:410-423`); `_update_status` fetches that id
**before** updating the DB row or notifying anyone (`:568-580`), so fetch
failure (`:570-578`, "Öneri Mesajına Ulaşılamadı") leaves status, card,
and DM untouched. Authority is not the blocker (the invoker passed the
owner gate; the error is the fetch branch), and there is no collector
involved — voting is bare reactions added at send (`:411-412`).

Probe: p2 session, channel set by name, `f.oneri …` → row
`{suggestion_id: 1, message_id: '99001', status: 'pending'}`;
`f.suggest approve 1 …` → `❌ Öneri Mesajına Ulaşılamadı`, row still
`pending`. Then registering a `FakeSentMessage` under the stored id and
repeating approve → success embed, card edited (`fsm.edits == 1`), row
`status='approved'`, and the author-status DM embed is produced
(`💡 Öneri Durumun Güncellendi`, fields `#1 / ✅ Onaylandı / sebep`).
**FIX-R6-P7's DM (`_notify_author_of_status_change`, `:479-526`, called
at `:607-609`) is implemented and reachable the moment fetch works** —
the R7 "DM never arrived" is fully explained by the fetch wall, not by a
missing DM. Minor emu note: in STATE the DM capture renders under the
act's active channel (2001), not a `dm` tag — a capture-tagging artifact
for H-R7-6, not product behaviour.

Tally sub-finding (C/A sev-4): no reaction listener for suggestions
exists anywhere in product (no `on_raw_reaction_add` handling for
suggestion cards), and the card's vote field is a static locale line
(`_suggestion_embed`, `:93-96`). On real Discord users see live 👍/👎
counts on the message itself, but the embed never tallies and nothing
persists a score. Design question, not a breakage.

Channel-seed sub-finding (B sev-3): a fresh p5 session has no suggestion
channel, and the member-opened setup panel correctly refuses actions
(persona steps 15–18) — the persona cannot bootstrap N18 alone. An
explicit seed opt-in (like `automod_grant`) is the harness fix.

### 7) Typed-mention message form — act-type routing, not product dispatch (B sev-2)

The difference is entirely in the harness's act handlers:

- Mention act: builds `"<@1009> " + text`, appends the user message, and
  calls the real dispatch directly with `mentions=[bot_member]`
  (`emu/engine.py:1199-1218`).
- Message act: `_handle_message_inner` refuses dispatch unless the text
  starts with `f.` (`emu/engine.py:1155-1160`) — a typed
  `<@1009> tur` is recorded as `duz mesaj (bot yaniti yok)` and never
  reaches `get_context`, and no `mentions` are ever computed for it.

Product-side, the prefix is `commands.when_mentioned_or("f.")`
(`main.py:1077`): discord.py matches a real typed mention and builds the
mention list from the content itself, so on real Discord the typed form
and the mention act are the same message. The mention-act proof therefore
already proves the product path; the typed form is unverifiable in emu
until the message handler routes bot-mention-prefixed text (with
`mentions=[bot]`) into dispatch. **B, sev-2 for proof.**

### 8) P2 N6 verdict — confirmed, causality caveat stands (verified)

Transcript (`persona-p2-transcript-r7.md`) against product counterparts,
step by step:

- `@Moderatör` form → now a **specific** converter embed
  (`❌ Geçersiz bilgi … Role, Member veya User`) — this is FIX-R6-P1
  working (`core/command_errors.py:382-386` classifies
  `BadUnionArgument`/`ConversionError` as bad-argument). It still fails,
  correctly: `@name` text matches no discord.py converter branch
  (mention syntax needs a snowflake) — on real Discord too. Sub-defect
  (A sev-4): the panel's own usage example teaches this failing form
  (persona step 5 → step 13).
- Plain name `Moderatör` → `🛡️ Panel Yetkisi Verildi`. Counterpart:
  `panel-permission add` prefix leaf (`permissions.py:837-844`) →
  `_panel_grant` (`:328-345`) upserts `panel_access_controls`. The name
  resolves because `FakeGuild._roles` now exists (`fixtures.py:1089-1104`,
  FIX-R6-HA H1) — **HA confirmed live, not just pin-tested.**
- List / remove / re-add lifecycle, all by name, all with read-back
  (transcript turns 14–27): counterparts `panel_permission_list_prefix`
  (`:858+`, render `:620-631`), remove leaf (`:848+`). Slash
  `/yetki panel-liste` reads the same row. **Grant leg: fully verified.**
- Post-grant purge panel in a new moderator session: transcript emu-7 —
  `f.modpanel` opens, `modpanel:purge` opens the "Mesajları Temizle"
  modal, submit reaches the irreversible-confirm naming `<#2001>`, cancel
  aborts cleanly. **Opening is verified.** Causality is not: the
  pre-grant emu-3 session opened the same modal (persona steps 10–12)
  because the fixture seeds the Moderator role with purge/modpanel
  command-permission rows (`fixtures.py:34`), and under per-session DBs
  (H6) the owner's `panel_access_controls` row exists only in emu-1 —
  a moderator session cannot even list it (step 16, admin-gated). P2's
  own verdict (PARTIAL, causality not provable here) is accurate and
  stands. Note also that a web-panel grant would not open the purge
  *command* gate anyway (different table, see #1) — the scenario's
  grant→purge causal chain conflates the two grant systems; on real
  Discord they share one DB but remain different mechanisms.
- List render wart `<@4002>` vs grant-confirm `<@&4002>`: B artifact.
  `_panel_grant` stores `target_type="role"` only when
  `isinstance(hedef, discord.Role)` (`permissions.py:339`); `FakeRole` is
  a plain class, so it stores `"user"` and the list renders `<@4002>`
  (`:630`). A real converter returns a real `Role`. Sev-5, harness only.

## Closure summary — R6 items verified closed in R7 (not reclassified)

| Item | R7 evidence |
|---|---|
| N19 welcome DM | P1: `messages[0]` is the welcome DM in both sessions; its category buttons work (steps 1–3). Session creation now dispatches `on_member_join` (`emu/engine.py:1668+`). |
| N1 mention dispatch | P1: mention act `<@1009> help`/`tur` → real `process_commands` dispatch; misspellings get the suggestion embed with a working Dene button; greetings get `Komut bulunamadı!` instead of silence. (Typed-form residual = finding 7.) |
| N20 reset resurrection | P3: reset sticks at panel level in both sessions incl. the informative EN-guild condition; no contradiction, reset button disabled. (Gate-after-reset residual = finding 5.) |
| N13a "Dene" label | P4: DE suggestion button reads `Versuchen`, EN reads `Try`; TR kept in P1's session. No locale flip after Dene. |
| N13d cooldown across language switch | P4: EN claim 729 → DE retry correctly waits (German countdown), wallet total stays 729 — single claim, cooldown survives the switch. |

Also closed by R7 evidence, for the record: FIX-R6-P1 (converter-error
taxonomy — findings 4/8), FIX-R6-P5 product side (finding 3a),
FIX-R6-P7 author DM (finding 6, behind the fetch wall), DEC-D3 product
side (finding 1), DEC-D2 edit command existence (reachable in product;
emu-blocked only by finding 2's fetch wall).

## FIXLIST-R7

### Product cards

| Card | Files | Fix (minimal) |
|---|---|---|
| **P-R7-1 ★** (finding 3b) | `locales/{tr,en,de,fr}.json` | Add the 13 missing `events.messages.*` keys to all four locales (`edited_title/desc`, `old_message_field`, `new_message_field`, `footer_ids`, `no_content`, `deleted_title/desc`, `mod_deleted_title/desc`, `content_field`, `bulk_deleted_title`, `bulk_deleted` — plural forms per `core/i18n.py` convention). `Events/messages.py` needs no logic change. Pin: every `events.messages.*` key referenced in code exists in all locales. |
| **P-R7-2** (finding 2, A sub) | `Commands/giveaways.py:315-328,528-540` | `_end_giveaway` fetch-failure currently moves the record to history silently and `end` still announces a winner. Return/report the fetch failure so the `end` confirmation says the announcement could not be found (deleted?) instead of claiming a winner was announced; keep the record in history either way. |
| **P-R7-3** (finding 5, decision) | `core/onboarding.py:577-589`, `Commands/onboarding.py:80-85` | Owner decision: make `needs_language_gate` guild-aware (no gate when a guild default resolves), or keep the gate but name the guild default in its copy and offer DE/FR picks when they are the resolved locale. Panel copy and tour behaviour must agree on what "server default" does after a reset. |
| **P-R7-4** (finding 1/8, discoverability) | `Commands/giveaways.py` help/docstrings, `core/onboarding.py` | State the granting path where the gate bites: giveaway help/tour should name `f.permission add giveaway <rol>` for event roles, and distinguish it from the web-panel `panel-permission` grant. Optionally let bare `f.giveaway` open the read-only group view for non-managers while keeping mutating leaves gated (cf. public `list`). |
| **P-R7-5** (finding 8, example form) | `Commands/administration/permissions.py` panel usage text | The panel's own example teaches `add @Moderatör read`, which no converter accepts. Change the example to the plain role-name form (and mention `<@&snowflake>` requires a real id). |
| **P-R7-6** (finding 6, decision) | `Commands/suggestions.py` | Owner decision only: persist/display a vote tally (reaction listener updating the card) or explicitly document reactions-on-message as the tally. No breakage either way. |

### Harness (emulator/fixtures) cards

| Card | Files | Fix (minimal) |
|---|---|---|
| **H-R7-1 ★** (findings 2, 6) | `docs/night-shift/ux-sim/emu/fakes.py`, `emu/engine.py` | Make captured sends fetchable: `make_capture_send` (bound per channel in `_install_capture`, `engine.py:918`) registers its `FakeMessage` into that channel's `_sent_messages` so `FakeChannel.fetch_message(id)` finds giveaway/suggest board messages; keep message-id allocation unique across acts (counter must not reset to 99001 per install, or registration must key by the stored id). Mirror reaction acts onto the registered message's `reactions` with a `users()` surface, so end/reroll entrant reads see the 🎉 voters. This one card unblocks findings 2 and 6 end-to-end. Until it lands, no EMU round can claim giveaway edit/end/reroll or suggest status/DM proven. |
| **H-R7-2** (finding 1) | `docs/night-shift/ux-sim/fixtures.py`, `emu/engine.py` | Seed opt-in mirroring `automod_grant`: a `seed_event_role_grant(db, role_id=4006, command="giveaway")` (or session flag `giveaway_grant=True`) inserting `command_permissions(3001,'giveaway',1,'["4006"]')`. Default off, so ungranted-denial pins stay honest; scenario sessions request it explicitly. |
| **H-R7-3** (finding 3a) | `docs/night-shift/ux-sim/fixtures.py` | Make `FakeChannel.purge` faithful: return contentful stand-ins for the messages STATE says were deleted (author + content from the channel's recorded messages), and give FakeChannel a `history()` over the same record so the purge preview path also runs. Then the PURGE mod-log reason carries samples in emu exactly as in product. |
| **H-R7-4** (finding 7) | `docs/night-shift/ux-sim/emu/engine.py` | Route typed bot mentions in the message handler: text starting with `<@BOT_ID>` (or `<@!BOT_ID>`) dispatches through `_dispatch_and_render` with `mentions=[bot_member]`, same as the mention act — instead of the plain-message short-circuit at `:1155`. |
| **H-R7-5** (finding 6, seed) | `docs/night-shift/ux-sim/fixtures.py`, `emu/engine.py` | Suggestion-channel seed opt-in (session flag, e.g. `suggest_channel=True`) inserting a `suggestion_config` row for channel 2001, so member personas can submit without an admin proxy session. |
| **H-R7-6** (finding 6, tagging) | `docs/night-shift/ux-sim/emu/engine.py` | Tag member-DM captures with `channel_id="dm"` in STATE rendering (author.send captures currently inherit the act's active guild channel), and likewise carry the destination channel on other directed sends (log-channel embeds), so DM/log delivery is confirmable from STATE alone. |

### Design decisions for the owner (no card until decided)

| # | Decision | Where |
|---|---|---|
| D-R7-1 | Gate-after-reset: guild-aware gate vs gate-that-names-the-default (finding 5 / P-R7-3) | `core/onboarding.py:577-589` |
| D-R7-2 | Suggestion vote tally: persisted counts vs reactions-are-the-count (finding 6 / P-R7-6) | `Commands/suggestions.py:93-96` |
| D-R7-3 | One grant vocabulary: keep `permission add` (command gates) and `panel-permission` (web panel) as separate surfaces with look-alike names, or document the split where users meet it (findings 1/8 / P-R7-4) | `Commands/administration/permissions.py` |

## Ship-before-close checklist

- ★ **P-R7-1** (missing `events.messages.*` keys) — the only R7 item that
  puts broken chrome in front of real users today (every edit/delete log
  embed, all locales).
- Before the next emu round claims these legs proven: **H-R7-1**
  (giveaway end/reroll/edit, suggest status + author DM), then
  **H-R7-2/H-R7-5** seeds for the persona-owned legs, **H-R7-3** for the
  purge-content leg, **H-R7-4** for the typed-mention leg.
- Everything else (P-R7-2…6, H-R7-6, D-R7-1…3) is wording,
  discoverability, or a design call; none of it gates a product ship.
