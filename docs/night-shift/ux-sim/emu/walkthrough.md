# EMU-UI walkthrough — web interface (DC chat view)

## What arrived

`docs/night-shift/ux-sim/emu/index.html` — single file, no external dependencies (CSS+JS inline).
Discord dark theme: left server/channel panel, middle message flow, bottom message box.

Features:

- **Persona picker** (on load): `persona_id` free text + preset chips
  (admin / moderator / member / newbie / tester) and a `locale` select (tr/en/de/fr).
  Start → `POST /api/session`. For an invalid/empty persona the button is disabled, and the error is shown below the card.
- **Channel list**: guild name, `channels` (# name + topic tooltip), active channel heading + topic,
  roles (as pills if present).
- **Message flow**: avatar (color derived from name) + name + BOT badge + timestamp,
  multiline content (with XSS-safe escaping).
- **Embed cards**: title / description / fields (name-value, single column in one field) / footer,
  left-edge accent line.
- **Buttons**: under the embed (and if they arrive at message level) clickable;
  style → primary/secondary/success/danger/link color mapping; the `disabled` state is really
  disabled + visibly faded. Click → `POST .../act {"type":"button","button_id":...}`.
- **Selects**: dropdown with a placeholder; on selection → `{"type":"select","select_id":...,"values":[...]}`.
- **Message box**: textarea, Enter sends (Shift+Enter inserts a line break), send button disabled when there is no text.
  On send → `{"type":"message","content":...}`.
- **Modal (defensive)**: there is no modal definition in STATE for the `modal_submit` flow in the
  contract; if a button object carries `modal_id` or `modal:{id,title,fields:[{id,label}]}`, a small form opens
  and `{"type":"modal_submit","modal_id":...,"values":{...}}` is sent. If none arrives, it never triggers.
- **State refresh**: the `state` returned from every action is rendered immediately + polling of
  `GET /api/session/{id}/state` every 2 seconds (skipped while the tab is hidden, no re-render if the content is unchanged).
- **Session link**: `?session_id=...` URL at the bottom left + Copy button; when the link is opened the session
  is resumed (`GET state`), and if there is no session it falls back to the persona picker. There is also a Transcript viewer
  and a "Yeni oturum" button.
- **Channel filter (defensive)**: if STATE messages carry a `channel_id`, they are filtered by the clicked channel;
  otherwise all messages are visible (the contract's STATE has no `channel_id` — behavior is set accordingly).
- **Error banner**: if the server cannot be reached, a red banner at the top (poll retries every 2 seconds).

## Manager integration note (EMU-CORE)

- This card did **not** touch `server.py`. `index.html` was written to be served statically:
  API calls are made relative to the same origin (`location.origin`); if the page is opened via `file://`
  it goes to `http://127.0.0.1:8799`.
- Integration: in EMU-CORE's `server.py`, `GET /` (and if desired `/index.html`) → the bytes of this file,
  `Content-Type: text/html; charset=utf-8`. The API is already on the same port (8799),
  no extra CORS is needed.
- The persona list is not fixed in the contract: once the real persona ids are settled in EMU-CORE,
  the datalist/chips on the page (`#persona-list`, `#persona-chips`) can be updated;
  free-text entry accepts every id, so it is not an obstacle.

## Manual verification (done — 2026-12-13)

With a temporary mock server outside the repo (exactly the fixed contract: session/state/act/transcript,
an example state with an embed + disabled button + select, serving index.html at `/`) in a real
browser (fresh profile, 127.0.0.1:8799):

1. Page opened → persona picker card appeared. Start was pressed with `member` + `tr`.
2. `POST /api/session` → 201, session opened; channel list (genel/yardim), guild name,
   roles and session link (`?session_id=fc74e7a0c1f7`) were rendered.
3. Bot message + embed card (title/description/2 fields/footer) rendered correctly.
4. Buttons: `help:page:2` active, `help:page:0` **disabled** (verified: `disabled=true`).
5. `f.help` typed into the message box and Enter → user message + bot reply (new embed + `tur:next`
   green button) landed in the flow.
6. `help:page:2` button clicked → "Buton tiklandi: help:page:2" message arrived.
7. `en` selected from the select → "Select secildi: ['en']" message arrived.
8. Layout was checked with a screenshot: left panel / message flow / embed / composer
   settled without breakage.

Note: The texts in steps 5-7 are the mock server's ASCII responses; the interface's own texts
contain Turkish characters. The mock server was shut down after verification; no mock/server code was left in the repo.

## To re-check once EMU-CORE is connected

- [ ] Opening with real persona ids (datalist/chip ids updated if needed)
- [ ] Real button ids (deterministic tour ids) and disabled semantics
- [ ] Live multi-turn flow + transcript output under 2-second polling
- [ ] Real modal definition shape for the modal_submit flow, if any (UI adapted if a field is added to STATE)

## EMU-R6 P5 (Event Manager) — 2026-12-13
- N11 step: probed `f.help voice|oda|room|lock|unlock|claim|permit|rename` as guest (p5) because guest lock/kick experience should be discoverable from help alone; only `oda` (=room-setup, admin) resolved, no guest room controls found.
- N11 step: owner `f.oda` + Quick Setup created hub channels 9001/9002 (type text in emu); messaging the hub opened no room — emu protocol has no voice-join act, so guest lock/kick notice is unreachable here.
- N16 step: probed `f.help giveaway|cekilis|draw` as p5; giveaway exists but is absent from every f.help category and f.tur; bare/start/reroll all permission-denied for the Etkinlik role.
- N16 step: owner text start posted the giveaway embed then a generic error and registered nothing (`list` empty); modal Start -> Confirm also registered nothing (no bot reply); there is no `giveaway edit` subcommand; reroll on a numeric id returns Record Not Found.
- N17 step: `f.help inventory use` revealed `inventory use [item]` (2-level help; the inventory panel itself has no Use button/select).
- N17 step: empty-bag use gave a clear `Not in Inventory`; earned via daily+work, bought `scratch_card` (200), `inventory use scratch_card` consumed it (blank result) and the bag emptied — use flow works end-to-end.
- N18 step: as p5, `f.suggest <text>` failed with Suggestion Channel Not Set; bare `f.suggest` opened the admin setup panel to a non-admin, but select/save were rejected (permission) — panel visibility leaks past the role gate.
- N18 step: owner panel Save set #genel, but `suggest send` then produced `Suggestion #None` + "could not be sent"; approve #1 = Not Found. Voting is reaction-only (no buttons in STATE, no reaction act in protocol), so vote + status-change notice are unreachable in emu.



## FIX-R6-HA (emu-fix) — 2026-12-13

Impact pre-scan (before changes): searched consumers of FakeGuild/FakeChannel/
FakeMember/FakeDB across emu engine, snapshot, and tests; read the installed
discord.py 2.7.1 converter sources (RoleConverter reads guild._roles.values();
GuildChannelConverter._resolve_channel reads guild.<attr> by name and then
requires isinstance(result, discord.<Channel>) — a plain fake channel can never
pass that check) and the real-DB locale contract (core/database.py
get_user_locale returns None when unset; core/i18n_store.py:223-228 deletes via
SQL DELETE FROM user_preferences). Plan: H1 guild/channel surface (with discord
subclass instances so converter isinstance checks pass), H2 sent-message
object, H3 suggestions first-touch column, H4 locale coherence, H9 member
__str__; pins + README snowflake note last. No push.

- H1+H9 step: FakeGuild gained a live `_roles` view (roles + @everyone) and
  type-filtered `text_channels`/`voice_channels`/`categories` properties.
  FakeChannel now allocates a cached discord-subclass stand-in per kind
  (FakeTextChannel/FakeVoiceChannel/FakeCategoryChannel) via `__new__`,
  because GuildChannelConverter's isinstance check rejects plain fakes even
  by name; a property mixin stores mention/type/category/channels/
  overwrites/members/threads/last_message over the read-only discord
  properties. FakeMember.__str__ is the name (repr stays debug-shaped);
  FakeChannel.__str__ is the name too. Probe (direct discord.py converters
  over a fake ctx): Role/TextChannel/VoiceChannel/CategoryChannel all
  convert by name; mention (`<@&4002>`, `<#2001>`) and bare-id (`4002`,
  `2001`) forms still miss discord.py's 15-20 digit snowflake regexes —
  documented boundary, name is the emu-provable form. tests/test_ux_emulator.py: 65 passed.

- H2 step: FakeChannel.send now returns FakeSentMessage (id counter seeded
  at 7700+channel_id, unique per send) with recorded add_reaction (accrues
  FakeReaction rows so discord.utils.get(..., emoji=...) finds them),
  edit/delete/pin/reply, and FakeChannel.fetch_message(message_id) backed
  by the sent registry (unknown/deleted ids raise discord.NotFound).
  Probe: two sends get distinct ids, fetch returns the same object,
  reaction counts accumulate, edit records, deleted ids 404. Tests:
  test_ux_emulator + giveaway-end + suggestion-panel: 92 passed.

- H3 step: _FAKE_FIRST_TOUCH_DEFS gained suggestions.suggestion_id
  (INTEGER PRIMARY KEY AUTOINCREMENT, first-touch only like warns).
  Probe mirroring suggestions.py:397-404: insert then read back yields
  suggestion_id=1, second insert 2, no recorded SQL errors — the card
  renders "#1", not "#None".

- H4 step: FakeDB.get_user_locale returns None when unset (real-DB
  contract); FakeDB.execute intercepts DELETE FROM user_preferences and
  drops the users-dict entry (numbered binds reordered via
  _fake_translate); delete_user_locale added for direct callers.
  N20 reset probe re-run (direct): unset -> None; store set -> ('tr',
  'explicit'); i18n_store.delete_user_locale -> None and dict empty;
  raw SQL DELETE -> None; resolve falls through to guild ('de') / 'en'.
  N20 engine probe re-run (session uye/tr): f.dil panel, lang_en ->
  English (your preference); lang_reset -> "Şu an: Türkçe (sunucu
  varsayılanı)", and reopening f.dil keeps the server-default
  attribution — the preference no longer resurrects. Tests: emu +
  i18n store/surfaces + language cog + snapshot + onboarding: 210 passed.

- Pins step: tests/test_emu_r6_ha_pins.py (12 tests) — converter resolves
  by name for Role/TextChannel/VoiceChannel/CategoryChannel (mention and
  bare-id forms pinned as RoleNotFound/ChannelNotFound snowflake
  boundary), FakeSentMessage reaction/edit/fetch surface, FakeMember str,
  suggestions first-touch id, locale None + delete sync, and engine acts:
  panel-yetki add by role name, log set by channel name, kategori-
  izinleri sync by category name, giveaway start creates its record,
  suggest card shows #1 (not #None), language reset sticks. The engine
  capture layer (emu/fakes.py FakeMessage) gained the same reaction
  surface because patched channel.send returns it in emu; capture sends
  now mint unique ids from 99001. Emu README documents the 4-digit /
  snowflake-regex boundary. All 12 passed.

- Ordering fix: the pins file was renamed tests/test_emu_r6_ha_pins.py ->
  tests/test_ux_r6_ha_pins.py. Full-suite baseline (merge point) passes
  1821/7-skipped, but with the old name the pins' first engine act loaded
  cogs early: discord.py load_extension re-execs already-imported
  Commands.* modules, so later tests comparing class identity
  (test_level_reward_hierarchy RankConfirmView) and the shared bot.db
  state broke (59 failures, all downstream of the early load). Sorting
  after test_ux_emulator.py keeps the one-time cog load at the point the
  suite already expects; the file carries an ordering comment.

- Final verification: compileall clean on fixtures.py, emu/fakes.py and
  the pins file. Full suite: 1833 passed, 7 skipped, 0 failed
  (baseline at the merge point: 1821 passed, 7 skipped — delta is the
  12 pins, no new failures). No push.


## FIX-R6-HB step 1 (H7, surface honesty) — 2026-12-13
- Impact scan (pre-change): `_embed_dict` has exactly two callers, both in `_outputs_to_messages` (engine.py); no exact-equality asserts on embed dicts exist in tests; the Turkish `[dosya eklentisi: ...]` placeholder appears only in historical persona reports/transcripts (not live code) plus one rank assert in `tests/test_ux_emulator.py` (updated to the new placeholder).
- `_embed_dict` gained an `ephemeral` parameter; both call sites pass the output-level flag, and every STATE embed now carries `ephemeral: true/false` (modal placeholder embeds carry `false`). The message-level `ephemeral: true` marker is unchanged.
- File-only sends now render `[attachment: {name}]` instead of the Turkish `[dosya eklentisi: {name}]`, so DE/FR/EN sessions no longer leak Turkish harness text.
- Pins: `tests/test_emu_r6_hb.py` (3 tests: ephemeral embed+message, public embed `false`, neutral placeholder) — passed.

## FIX-R6-HB step 2 (H5, lifecycle dispatch) — 2026-12-13
- Impact scan (pre-change): `_handle_edit` was STATE-only; `create_session` dispatched no join event; no `voice_join`/`voice_leave`/`reaction` act types existed (unknown types refused). Product listeners verified present: edit log (Events/messages.py), welcome (Events/onboarding.py), role restore + invites (Events/members.py, Events/invites.py), voice room/XP (Commands/private_voice.py, Commands/leveling.py); no product reaction listener exists today, so the reaction act's event leg is dispatch-faithful for future listeners. FakeMember had no `guild` attribute and FakeGuild no `invites()` — both now set engine-side in `_make_server` (discord.py always provides them), no fixture changes.
- New `_dispatch_event` helper: installs the act capture, fires the real `bot.dispatch(event, ...)`, drains spawned listener tasks into the same outputs list. A raising listener stays on discord.py's event-runner path and never crashes the act.
- `act_edit` now builds before/after message copies (session clock, STATE-mirrored ids), rewrites STATE as before, then dispatches `message_edit`. The no-re-dispatch pin is preserved and asserted: editing a message into `f.ping` adds only the log-listener row, never a ping reply. With `log_settings.msg_edit_on=1 + msg_channel` seeded, the product's edited-message embed (old/new fields) lands in STATE.
- Session creation now dispatches `member_join` under the DM context: the welcome DM is the session's first bot message (`channel_id: "dm"`), rendered before the context resets so the tag sticks. The session-open transcript line records the dispatch.
- New act types: `voice_join`/`voice_leave` (`{"channel_id": ...}`, unknown channel refused, `member.voice` mirrored, real `voice_state_update` with a full-field VoiceState stand-in) and `reaction` (`{"message_id", "emoji"}`: recorded on the STATE message's `reactions` list, `raw_reaction_add` + `reaction_add` dispatched with the session member as the reactor; unknown message/empty emoji refused without crashing).
- Existing emu tests updated where the join welcome legitimately shifts exact-list expectations (session shape, moderator denial, DM help/rank/daily pins, no-channel regression, unknown channel, reply meta, mention silence) — each now asserts the post-join surface exactly as before. Pins: `tests/test_emu_r6_hb.py` H5 tests + full `test_ux_emulator.py` (72 passed together).

## FIX-R6-HB step 3 (H6, session isolation) — 2026-12-13
- Impact scan (pre-change): product code reads the DB dynamically (`self.bot.db` everywhere; zero `self.db =` assignments in Commands/Events/core/main.py — economy exposes a `db` property returning `self.bot.db`), so swapping `bot.db` per act is safe. Engine-side readers of the shared DB were exactly three: `_BotHandle._load` (placeholder), `_set_session_locale`, `_sync_session_locale`, plus the `bot.db.reset()` + moderator seed in `create_session`. Refusing a second live session was rejected: the protocol has no close-session intent and in-process callers (the whole test suite) legitimately hold several sessions; a mere warning would not stop the reset-driven contamination (RC-3) at all.
- Decision (also in README "Session isolation"): **each session owns its own FakeDB; a second session is accepted and isolated, never refused.** `create_session` builds a fresh `fx.FakeDB(locale=...)`, seeds moderator grants + locale into it, and `_activate_session` swaps it onto the bot and — only on an actual session switch — resets cooldown buckets and clears i18n caches. `act()` activates its session first, so interleaved acts across live sessions each see their own tables and locale dicts. Single-session behaviour is unchanged (fresh seeded DB per new session, as the old reset produced).
- Residual sharing, accepted and documented in README: cog-instance caches keyed by guild id (invite cache) stay shared; harmless because every session's fake guild carries identical ids by design.
- `server.py` needed no behaviour change (creation is still always accepted); a comment records the NO-refusal decision at the route.
- Pin (`tests/test_emu_r6_hb.py::test_h6_second_session_accepted_and_isolated`): s1 `f.daily` persists an `economy` row; creating and using s2 (different locale) leaves s1's row, locale and `db.users` entry intact; returning to s1 swaps `bot.db` back. Emu suites: 98 passed.

## FIX-R6-HB step 4 (full-suite verification + test placement fix) — 2026-12-13
- Full `pytest -q` initially showed 59 order-dependent failures (baseline at `feac1b6` is fully green: 1821 passed). Root cause was NOT the engine changes: the new pin tests lived in `tests/test_emu_r6_hb.py`, which sorts ~100 files before `test_ux_emulator.py`; executing it loaded cogs onto the shared `main.bot` mid-suite and polluted module/cog state for later suites (first symptom: `RankConfirmView` class-identity failure in test_level_reward_hierarchy). The HB pins now live at the end of `tests/test_ux_emulator.py` (same late slot the emulator bot always loaded at), with a comment recording why. No engine behaviour changed in this step.
- Result: full `pytest -q` = **1829 passed** (baseline 1821 + 8 new HB pins), 7 skipped, 0 failed. `tests/test_ux_emulator.py` alone = 73 passed. Post-change scans: no `[dosya eklentisi:` left in engine code; `_embed_dict` ephemeral key and per-session FakeDB wiring present at all call sites. `compileall` clean (below).

## FIX-R6-HC step 1 (opening + impact pre-scan, H8) — 2026-12-13
- Precondition note: `git merge main` brought this branch to `cc577be`, but FIX-R6-HA/HB were not yet on main (only on their task branches), so both parent branches were merged locally (HA clean; HB walkthrough conflict resolved by keeping both appends). H8 depends on HA's category/subclass surface, so building on bare main would have re-created a known converter gap.
- Impact pre-scan (before changes): `make_example_server` consumers are engine `_make_server`, snapshot.py:1618, HA pins and two emulator tests. Existing asserts pin the first four STATE channel names (`genel/duyurular/mod-log/ticketler`), so the seeded category is appended after `ticketler` to keep those asserts meaningful. Engine `_make_server` currently force-sets every channel type to text (would erase category/forum types) and appends `#ticketler` itself — both move into the fixtures seed. `guild_dict` hardcodes `"type": "text"` for every channel; ticket product code keys `active_tickets` by (ticket_id, guild_id, channel_id, owner_id, reason, status) (`Commands/tickets.py:264-267`), which fixes the seed row shape. `MODERATOR_SPECIAL_ROLE_COMMANDS` (fixtures.py:34) is consumed only by `seed_moderator_special_role_grants`; the automod extension must stay opt-in so the default moderator persona keeps its denial behaviour (negative pin). Plan: fixtures seed (category + ticket channel + one open `active_tickets` row, opt-in hidden/forum), engine session flags (`automod_grant`, `hidden_channel`, `forum_channel`), real channel types in STATE, pins last. No push.

## FIX-R6-HC step 2 (fixtures seed) — 2026-12-13
- `make_example_server(include_hidden=False, include_forum=False)`: seeds category `topluluk` (2101, ChannelType.category) with #genel/#duyurular under it, the ticket channel #ticketler (2004, topic=owner id per product convention), and — only on explicit opt-in — hidden #gizli-salon (2005, `hidden=True`) and #forum (2006, ChannelType.forum). Namespace gains `kanal_ticketler`, `kanal_kategori`/`kategori`, `kanal_gizli`, `kanal_forum` (None when not opted in).
- `seed_example_ticket(db, ...)`: inserts the one open active_tickets row ('001-alex', guild 3001, channel 2004, owner alex 1003) in the product insert shape. `seed_moderator_special_role_grants(..., automod_grant=False)`: default unchanged; True appends only the `automod` root row for role 4002 — MODERATOR_SPECIAL_ROLE_COMMANDS itself is untouched.
- Forum kind added to the HA subclass map (incl. int value 15) plus `FakeGuild.forum_channels`; `FakeChannel(hidden=...)` with `permissions_for` denying plain members view/send/history while bot/admin/owner keep access.
- Probe: category/forum isinstance pass, category.channels == [genel, duyurular], hidden perms deny uye but not the bot, default server has 5 channels and no hidden/forum, ticket + automod seed rows read back correctly.

## FIX-R6-HC step 3 (engine seed points) — 2026-12-13
- `create_session(..., automod_grant=False, hidden_channel=False, forum_channel=False)`: flags stored on the session, passed to `_make_server(include_hidden/include_forum)`; `seed_example_ticket` runs for every session DB; automod root joins the moderator seed only when `automod_grant=True` (and as a single row when `moderator_grant=False`).
- `_make_server` no longer appends #ticketler itself (fixtures seed it) and no longer force-sets every channel type to text — only a missing type is filled, so category/forum types survive into the session.
- `guild_dict` reports each channel's real type plus `category_id` and `hidden` (DM entry carries the same keys for a uniform shape).
- Engine probe: `f.kategori-izinleri senkronize topluluk` resolves the seeded category (confirm prompt names #topluluk + its 2 channels, no AttributeError); p3 `f.automod` denied by default ("Yetki reddedildi") and opens the AutoMod setup panel with `automod_grant=True`; STATE shows category/forum/hidden types only under opt-in, ticket channel always present.

## FIX-R6-HC step 4 (pins + existing-assert updates) — 2026-12-13
- Two existing asserts updated for the intentional shape change: the DM channel dict in `test_dm_channel_in_state` gains `category_id`/`hidden` keys (uniform channel shape), and `test_native_channel_role_selects_filled_from_fake_guild` now locates the channel/role selects by their options because the seeded category adds a category select to the ticket setup panel (asserted via the 2101 option).
- New pins in `tests/test_ux_r6_hc_pins.py` (7 tests, sorts after the emulator tests like the HA pins): seeded category resolves via CategoryChannelConverter and through `f.kategori-izinleri senkronize topluluk` with no runtime-created category; ticket channel visible in STATE with its single open active_tickets row and a bot reply landing in it; hidden/forum absent by default and present (typed/hidden-flagged) only under opt-in, with hidden permission effects at unit level; automod negative pin (default p3 denied + no automod row), positive pin (flag seeds the row and opens the panel), and automod-only-row pin when moderator_grant=False.
- Emu suites: tests/test_ux_emulator.py + HA pins + HC pins = 92 passed.

## FIX-R6-HC step 5 (final verification) — 2026-12-13
- Post-change impact scan: `automod_grant` wired fixtures seed -> engine `create_session` only (default False at every site); `MODERATOR_SPECIAL_ROLE_COMMANDS` unchanged at fixtures.py:34; `seed_example_ticket` called once per session creation; hidden/forum opt-ins reach the guild only via `include_hidden`/`include_forum`. HTTP layer (server.py/client.py) intentionally untouched — out of HC scope; flags are engine-level until a scenario runner wires them through.
- `compileall` clean on fixtures.py, emu/engine.py and both test files.
- Full `pytest -q` = **1848 passed, 7 skipped, 0 failed** (merged HA+HB+main baseline 1841 = 1848 - 7 new HC pins; no new failures).
- No push. No locale keys added (no product text changed).


## EMU-R7-P3 step 1 (N7 opening: help/log discovery, session emu-5) — 2026-12-13
- Session created (persona p3, locale tr). First bot message is the member_join welcome DM (`channel_id=dm`, "Example Community sunucusuna hos geldin, deniz!") — FIX-R6-HB lifecycle dispatch visible at session open, where R6 had no event leg at all.
- `f.help` opens the help center; `f.help log` shows the LOG group page (subcommands app/invite/mod/role/...). `f.log` opens the setup panel with quick-setup/reset buttons and a type select (text/voice/mod/server/warn/ticket/app/invite/role).
- Why: N7 starts from discoverability — can a moderator find the log toggles and the log-channel setting from help alone, as in R6?

## EMU-R7-P3 step 2 (N7 setup: toggles + `f.log set` channel, post-FIX-R6-HA) — 2026-12-13
- `f.log text edit on` and `f.log text delete on` both accepted with the synchronized channel+DB confirmation (same as R6).
- `f.log set mod mod-log` (channel **name** form) now succeeds: "Mod Log kanali basariyla <#2003> olarak ayarlandi." In R6 both argument forms generic-errored ("Bir seyler ters gitti"); the name form is the FIX-R6-HA emu-provable converter path.
- `f.log set mod <#2003>` and `f.log set mod 2003` now fail with a proper converter embed ("Gecersiz bilgi", example usage `f.log set <log_type> <channel>`) instead of the R6 generic crash. Per the emu README converter note, 4-digit fake ids cannot snowflake-convert in emu; on real Discord these forms convert — not reported as product bugs.

## EMU-R7-P3 step 3 (N7 edit leg: act_edit -> log embed, post-FIX-R6-HB H5) — 2026-12-13
- First edit attempt after only `f.log set mod mod-log` + `f.log text edit on`: `act_edit` on "r7 orijinal mesaj metni ABC123" produced **no new message at all** (STATE only marks the edit); `f.kayit liste` still empty. Same surface as R6.
- Discovery via `f.help log set`: valid log types are mesaj/message, ses/voice, uyari/warning, ticket, mod, basvuru/application, davet/invite, sunucu/server, rol/role — so the message-edit channel is the separate `mesaj` type. (`f.log set text mod-log` correctly rejected with the valid-type list.)
- `f.log set mesaj mod-log` accepted ("Mesaj Log kanali basariyla <#2003> olarak ayarlandi"). Re-post + `act_edit` ("r7 ucuncu orijinal metin JKL012" -> "r7 ucuncu duzenlenmis MNO345") now fires the real listener: bot embed m29 with old-message field = exact old text and new-message field = exact new text (endpoint evidence: old/new both present in STATE). In R6 this leg produced nothing in any configuration tried.
- Defect in the opened leg: the embed's title/description/field names render as raw i18n keys (`events.messages.edited_title`, `events.messages.old_message_field`, ...) instead of localized text in this TR session. The log message also carries no channel tag in STATE, so its destination (#mod-log 2003 vs default channel capture) cannot be distinguished from STATE alone.
- `f.kayit liste` after the logged edit: still "Hicbir kayit bulunamadi" — the edit log is a channel embed only; no mod-log DB row is readable on that surface.

## EMU-R7-P3 step 4 (N7 delete leg: purge + kayit rendering, post-FIX-R6-HA) — 2026-12-13
- Posted "r7 silinecek mesaj icerigi DEL456", ran `f.purge 1`. The confirm embed offers both buttons; an accidental click on `modconfirm:purge:cancel` (driver picked the last confirm-like button) verified the cancel path: "Islem iptal edildi", no deletion, `f.kayit liste` still empty afterwards.
- Re-ran `f.purge 1` + explicit `modconfirm:purge:confirm`: result embed is count-only ("1 mesaj basariyla silindi") as in R6. Search of full STATE for DEL456 finds it **only** in the original user message (which remains visible in STATE); no bot log embed carries the deleted content, despite `f.log text delete on` and the `mesaj` log channel being set. The delete-content leg is still absent on the purge path.
- `f.kayit liste` now renders the PURGE row readably: "Yetkili: deniz • Hedef: #genel • Sebep: 1 mesaj silindi". In R6 the same row leaked `<fixtures.FakeMember object at 0x...>` as actor and `<@2001>` as target — the FIX-R6-HA fake-surface fix is visible end-to-end here (endpoint 3). The row appears after this single purge (R6's first purge left no row).

## EMU-R7-P3 step 5 (N7 toggle control: off blocks, on restores) — 2026-12-13
- `f.log text edit off` accepted ("kapatildi"). Posted "r7 toggleoff orijinal OFF111" and edited it: **no bot message at all** (search for the new text in bot output: none). The toggle genuinely gates the listener.
- `f.log text edit on` again, posted "r7 toggleon orijinal ON111", edited: bot log embed m50 appears with old/new fields exact. On/off causality is proven from the persona seat, not just the confirmation text.
- `f.kayit liste` still shows only the single PURGE row — edit logs never become kayit rows.

## EMU-R7-P3 step 6 (N20 leg 1: TR session, reset behaviour post-FIX) — 2026-12-13
- `f.dil` (locale tr session): "Su an: Turkce (tercihin) · Sunucu varsayilani: Turkce", lang_tr disabled with checkmark, lang_reset enabled. `f.tur` renders the full Turkish tour.
- `lang_reset` updates the same panel coherently this time: "Su an: Turkce (sunucu varsayilani)" + "Tercihin silindi; artik sunucu varsayilani gecerli: Turkce" and the reset button becomes **disabled**. In R6 the reset embed contradicted itself (current=Turkce-as-default vs default=English) and the next open resurrected the preference.
- Reopened `f.dil`: still "(sunucu varsayilani)", reset still disabled — **no resurrection on panel reopen** in this session.
- BUT the next `f.tur` does not fall back to the guild default (Turkce); it shows the language gate ("Once dilini sec / Pick your language first", `languagegate:` buttons TR/EN/skip). So the panel claims the guild default applies while the tour asks for a language first — the fallback leg is replaced by a gate in this no-pref state. Weakness of this leg: pref and guild default are both TR here, so the informative pref-vs-default contrast needs the EN-default probe (step 7).

## EMU-R7-P3 step 7 (N20 leg 2: EN-default probe + reset in the informative condition + session isolation) — 2026-12-13
- Second session (p3, locale en; emu-10) created while the first session lives. `f.dil`: "Currently: English (your preference) · Server default: English". Clicked `lang_tr`: panel re-renders in Turkish — "Su an: Turkce (tercihin) · Sunucu varsayilani: English" — and `f.tur` renders the **full Turkish tour**. User-pref > guild-default verified under the exact card condition (TR pref, EN guild default), in panel attribution and in output language.
- `f.dil` in DM (`channel_id="dm"`) still reports the TR preference against the English server default; `f.ping` in DM works.
- `lang_reset` under this informative condition, then reopened `f.dil`: "Currently: English (server default)", checkmark on English, reset button disabled. **No resurrection and no self-contradicting reset embed** — the R6-broken link is fixed at panel level in both sessions tried.
- Remaining friction in the same leg: the first `f.tur` after reset shows the language gate instead of falling back to the guild-default (English) tour, and a second immediate `f.tur` hits the 6-second tour cooldown. Clicking `languagegate:_skip` opens the tour in English (the guild default), and the panel still reads "(server default)" with reset disabled afterwards. So the fallback is reachable via Skip; the gate-first behaviour is a UX inconsistency with the panel's "server default applies" claim, not a resurrection.
- Session isolation (FIX-R6-HB H6): after all emu-10 activity, returning to the first session shows its Turkish-default panel with the reset state intact and its PURGE kayit row intact. Creating/using a second session no longer wipes the first (the R6-era shared-DB reset contamination is gone).

## EMU-R7-P3 step 8 (report + transcripts) — 2026-12-13
- Report written to `docs/night-shift/ux-sim/emu-runs/persona-p3-report-r7.md` with the three-point R6-vs-R7 evidence table, per-scenario "NE OLMASINI BEKLERDIM" sections, and verdicts (edit/log-set/reset legs opened; purge delete-content still absent; edit embed raw i18n keys; tour gate-first after reset).
- Transcripts saved verbatim: `persona-p3-transcript-r7.md` (emu-5, 41 turns) + `persona-p3-transcript-r7-s2.md` (emu-10, 13 turns); 0 `act hatasi` lines in either. No push.
## EMU-R7-P4 (N13a/N13d/N14 re-verification) — 2026-12-13
- Precondition: `git merge main` clean (branch to 18bcdb2, FIX-R6-HA/HB/HC on main); server 127.0.0.1:8799 alive. Own isolated session `emu-6` (persona p4, locale en) created; session-open fires the real `member_join` welcome DM (m1): embed-level `ephemeral=False`, message-level `ephemeral=None`, while its text claims "only you see the answers" — first N14 data point, recorded as-is.
- Step 2 `f.help`: English Interactive Help Center (m3, embed `ephemeral=false`); category select labels English but values still Turkish (`Yönetim ve Ayarlar` etc.).
- Step 3 `f.daily` (EN claim): "✅ Daily Reward Claimed — **729 coin** earned!" wallet `` `729` coin `` (m5). Immediate repeat (step 4, control): blocked, "⚠️ Wait Time — Wait **23h 59m 56s**…" (m7). Same-language cooldown holds in the control leg.
- Step 5 select `help:category=Yönetim ve Ayarlar` (value exactly as seen): panel edited in place to Management & Settings page 1/2.
- Step 6 button `help:next`: page 2/2 lists ``f.[language|dil]`` — "Open the language panel (ephemeral)." Zero-knowledge path to the language switch found on screen.
- Step 7 `f.language`: user-language panel (m9) — user buttons `lang_*`/`lang_reset` separated from server-default `guild_*`; "Currently: English (your preference) · Server default: English"; panel embed `ephemeral=false` despite help listing it "(ephemeral)".
- Step 8 button `lang_de` (user preference only, server buttons untouched): panel re-renders in place in German ("🌐 Deine Sprache", "✅ Sprache auf Deutsch eingestellt"), `lang_de` now success+disabled with ✅.
- Step 9 (N13d test) `f.daily` immediately after the switch: cooldown HOLDS — "⚠️ Wartezeit — Warte **23h 59m 42s**, um deine Tagesbelohnung erneut abzuholen." (m11), fully German, no second payout. Controls against R6's DE double-claim.
- Step 10 (N13a test) `f.hepl`: German suggestion "🤔 Meintest du das? Kein Befehl mit dem Namen `hepl`. Meintest du `f.help`?" — retry button `commandsuggestion:try_again` label is now German "**Versuchen**" (R6: Turkish "Dene").
- Step 11 button `commandsuggestion:try_again`: runs the suggested command — new German help center message (m14, "❓ Interaktives Hilfe-Center ❓"); the suggestion message m13 still shows the button enabled afterwards.
- Step 12 button `lang_en` on the still-live panel (m9): user preference back to English in place ("✅ Language set to English"). No prefix typed from here on (N14 slash-only leg; buttons/selects are interactions, not prefix messages).
- Step 13 slash `/help`: user message recorded as `/help`; reply m16 msg-level `ephemeral` absent (None), embed `ephemeral=false`. Panel text still tells a slash-only user to use `f.help [command]`.
- Step 14 select `help:category=General` on m16: edits in place to "📜 General 📜", embed `ephemeral=false`.
- Step 15 slash `/daily` (cooldown error): "⚠️ Wait Time — Wait **23h 59m 23s**…" (m18), embed `ephemeral=false`, msg-level absent — the slash error is flagged public, not ephemeral.
- Step 16 slash `/wallet`: Wallet/Bank/Total = 729/0/729 (m20) — exactly the single EN claim; no phantom second payout survives in the balance. Embed `ephemeral=false`.
- Step 17 slash `/ping`: normal public reply (m22), embed `ephemeral=false`.
- Step 18 slash `/hepl`: English suggestion (m24) with retry button label "**Try**" (English), embed `ephemeral=false`.
- Step 19 slash `/tur`: tour panel (m26) whose text/footer claim "visible only to you (ephemeral)" / "Answers are only visible to you", yet embed `ephemeral=false` and no msg-level marker — claim/flag mismatch on the opening panel.
- Step 20 button `tur:category:genel` on m26: NEW message m27 "🔧 General Commands🔧" with msg-level `ephemeral=True` AND embed `ephemeral=True`, as a separate message (main panel m26 untouched, still `false`).
- Step 21 button `tur:try` on m27: new message m28 "▶️ Try Example: 🔧 General", msg-level and embed `ephemeral=True` — second positive ephemeral sighting.
- Report written: `emu-runs/persona-p4-report-r7.md` (21 acts, full emu-6 transcript appended). Verdicts: N13d OPEN/fixed (cooldown holds across EN→DE, wallet=729 single claim), N13a OPEN/fixed (DE retry "Versuchen", EN "Try", click opens suggested help), N14 PARTIAL (ephemeral=True visible at msg+embed level on tour interaction followups m27/m28 and embed-level false everywhere else; residues: msg-level absent on public replies, welcome/tour opening panels claim "only you" while flagged false).


## EMU-R9-P2 step 1 (full ring, leg 1: grantless baseline, session emu-1) — 2026-12-14
- New p3 session (emu-1, locale tr, NO moderator_grant flag — the FIX-R8-H1 grantless default). `f.help` opens the Interactive Help Center (m3) and `f.tur` opens the quick-tour panel (m5) normally; the hint suggests f.help/f.tur/f.ping/f.modpanel.
- `f.modpanel`: exactly ONE new bot embed, "❌ Yetki reddedildi" (m7) — "Bu komut sadece yöneticiler veya panelden atanmış özel yetkili roller tarafından kullanılabilir" + `f.help modpanel` pointer; its only button is `helpbutton:_help_button`. The mod panel does NOT open.
- `f.purge 1`: likewise exactly ONE denial embed (m9, `f.help purge` pointer), no confirmation panel, no buttons beyond the help button.
- Why this leg matters: this is the causal zero-point of the ring — with the default seed the Moderator role holds no /modpanel or /purge row, so both commands die at the same permission gate before any panel code runs. Any later opening in leg 4 can therefore only be attributed to the leg-2 panel grant (same grantless template).
- Transcript: emu-runs/persona-p2-transcript-r9-ring1.md (session emu-1, 0 act-error lines).

## EMU-R9-P2 step 2 (full ring, leg 2: OWNER button grant, session emu-2) — 2026-12-14
- New owner p2 session (emu-2, locale tr). `f.help` (m3) and `f.tur` (m5) open normally; `f.help setup` identifies `f.setup` and `f.help panel-yetki` identifies the separate web-panel permission group.
- `f.setup` opens the System Setup Menu (m11) with the 12-item `setup:menu` select; item 12 is "Yetkiler" (`permissions`). Selecting it edits m11 in place to "🔑 Komut Yetkileri": RoleSelect `permissionsetup:0` (Kurucu=4001, Moderatör=4002, Üye=4003, Destek=4004), CommandSelect `permissionsetup:1` (/purge first), Save `permissionsetup:save_setup` DISABLED, and an empty "Özel Komut Yetkileri — Henüz özel komut yetkisi verilmemiş" list. The panel text states this writes the same command permission as `permission add` and does NOT grant web-panel access.
- RoleSelect=Moderatör (4002) alone: Save stays disabled. CommandSelect=/purge: Save enables. Save click: panel confirms "✅ Kaydedildi: <@&<@&4002>> rolü artık `/purge` komutunu kullanabilir" (cosmetic defect: the role mention is double-nested `<@&<@&4002>>`), the list now shows "`/purge`: <@&4002>", and Save disables again. No prefix grant command was used anywhere in this leg.
- Why: leg 1 proved the Moderator role is denied with no seeded row; this leg is the only mutation in the ring, performed purely through the button/select flow an owner would use.

## EMU-R9-P2 step 3 (full ring, leg 3: read the grant back, session emu-2) — 2026-12-14
- Same-session reread: `permissionsetup:back_callback` returns m11 to the setup menu; reselecting `permissions` reopens the panel and the "Özel Komut Yetkileri" list still shows "`/purge`: <@&4002>" — the record persists across panel navigation within the session (DB-backed, not just an ephemeral confirmation line).
- Terminology control: the read-only prefix `f.panel-yetki listele` answers "Bu sunucu için ayarlanmış özel bir web paneli yetkisi bulunmuyor" (m13). That surface is the WEB-panel table, a different store from command permissions — the setup panel's own text says so explicitly. The new record therefore correctly appears in the setup panel's command-permission list and correctly does NOT appear in `panel-yetki listele`; reading the empty web list as "grant missing" would be a category error.
- Transcript: emu-runs/persona-p2-transcript-r9-ring2-owner.md (session emu-2, 0 act-error lines).

## EMU-R9-P2 step 4 (full ring, leg 4: NEW grantless p3 session, session emu-3) — 2026-12-14
- New p3 session (emu-3, locale tr, again NO moderator_grant flag — the identical grantless template as leg 1). `f.help` (m3), `f.tur` (m5) and `f.help warn` (m7, syntax `f.warn <user> [reason]`) all open normally.
- `f.modpanel`: still exactly ONE "❌ Yetki reddedildi" embed (m9), panel does NOT open. `f.purge 1`: still exactly ONE denial embed (m11), no confirmation panel. The leg-2 grant does NOT take effect in this fresh session.
- Negative control: `f.warn deniz r9-negatif-kontrol` also receives the single denial embed (m13), no warn modal/recording — an ungranted root stays denied, as expected.
- Why (two independent causes, kept separate): (a) the grant given in leg 2 was purge-only, so `f.modpanel` — a different root — would remain denied even in a shared database; that denial here is CORRECT product behaviour, not a defect. (b) `f.purge` remaining denied is an emulator-isolation artefact: per the README H6 decision every session owns its own FakeDB and a new session starts from a fresh grantless seed, so the owner's emu-2 row never reaches emu-3's database. On real Discord both personas share one guild database, so this leg cannot be reproduced there; the emu ring therefore proves baseline -> panel grant -> list persistence, but cross-session effect must be proven by the positive control (step 5), not by a fresh emu session.
- Session-isolation cross-check: re-reading emu-2 afterwards shows its m11 panel still listing "`/purge`: <@&4002>" — later sessions neither wipe nor inherit it.
- Transcript: emu-runs/persona-p2-transcript-r9-ring4.md (session emu-3).

## EMU-R9-P2 step 5 (full ring, positive control: granted DB state, session emu-4) — 2026-12-14
- New p3 session (emu-4) with the explicit opt-in `moderator_grant=True` — the FIX-R8-H1 documented way to place a DB in the granted state (seeds /modpanel, /purge, /warn, /kayit, /modlogs rows for the Moderator role).
- `f.modpanel` OPENS: "🛡️ Moderatör Kontrol Paneli" (m3) with all 11 buttons (modpanel:kick/ban/softban/mute/unban/purge/nuke/lock/slowmode/warn/history).
- `f.purge 1` reaches the confirmation step: "⚠️ İşlem Onayı" (m5), "<#2001> kanalından mesajlar silinecek — Son 1 mesajda 1 mesaj bulundu", buttons `modconfirm:purge:confirm` / `modconfirm:purge:cancel`. Cancel was clicked (m6 "↩️ İşlem iptal edildi") — no deletion performed; the leg only required reaching confirmation.
- Why: this closes the causal chain that leg 4's fresh-seed isolation breaks. Baseline (leg 1) denies, the panel grant writes the row (legs 2-3), and a DB holding that granted state (emu-4) opens both panels — so the permission gate honours panel-written rows; the only unproven-in-emu link is cross-session DB sharing, which the per-session-FakeDB design (README H6) removes by construction and which does not exist on real Discord.
- Transcript: emu-runs/persona-p2-transcript-r9-poscontrol.md (session emu-4).

## EMU-R9-P2 step 6 (report) — 2026-12-14
- Report written to `emu-runs/persona-p2-report-r9.md`: per-leg tables with message-id evidence (emu-1 baseline m7/m9 → emu-2 grant m11 + list reread → emu-3 fresh-session still-denied m9/m11 + warn negative control m13 → emu-4 positive control m3 panel open, m5 confirmation reached, cancel clicked), a "NE OLMASINI BEKLERDIM" section (including two caller errors owned: expecting `panel-yetki listele` to show a command grant, and expecting a fresh emu session to inherit the owner's DB), and a verdict table separating the closed links from the two non-defect reasons leg 4 stays denied (purge-only root vs modpanel; per-session FakeDB isolation).
- Defects noted for the record: cosmetic double-nested role mention `<@&<@&4002>>` in the save confirmation (emu-2 m11).
- Total: 25 acts + 4 session creates across emu-1..emu-4; four transcript files saved (ring1, ring2-owner, ring4, poscontrol). No push.

## EMU-HB2 step 1 (RED pins for the P1/P2/P3 harness findings) — 2026-12-14
- Impact gate: changes stay inside the emu harness (engine.py, fakes.py consumers, fixtures.py, server.py, client.py) plus one emu fixture data file; no product code changes. Existing contracts kept: _install_capture/_restore_capture 2-tuple shape (test helper unpacks it), FakeChannel.send recording behaviour outside capture, session STATE shape only gains an `actor_role` key.
- Root causes confirmed from the persona-gap reports + source: (a) capture was installed only around message dispatch and event dispatch, never around button/select/modal acts, and channels created mid-act (guild.create_*) were never patched — so setup panel posts (ticket send_panel via interaction.channel.send, appeal form via a freshly created log channel) never reached STATE; (b) FakeMember had no add_roles/remove_roles/move_to, FakeDB had no voice-role accessors (the __getattr__ _noop silently swallowed them), FakeGuild had no bitrate_limit — voice-role grants and the private_voice room creation died silently in listeners; (c) actor_role was accepted by nobody and ignored everywhere; (d) unknown act types fell through to ok:true in server.py; (e) no seeded poll/starboard record existed, and _interaction_for built the interaction message with a default id (99001) so poll vote lookup by message id could never match a real record.
- RED: 7 new pins in tests/test_ux_emulator.py::test_hb2_* plus 1 client pin all fail for the expected reasons (panel button absent, appeal button absent, mapped role not granted, private room not created, unknown act not refused, actor_role ignored/TypeError, seeded poll absent). No push.

## EMU-HB2 step 2 (panel materialization + voice/delete act + actor_role + seeded poll/starboard) — 2026-12-14
- (a) Capture now wraps button/select/modal acts (_capture context manager around interaction_check + callback), and _install_capture also wraps guild.create_text_channel/create_voice_channel/create_category so channels born mid-act are patched at birth. _view_controls unwraps discord.ui.DynamicItem children (the form trigger button) via `.item` while registering the wrapper for callback dispatch. Smoke: setup ticket panel send_panel posts the open_ticket_btn message into STATE; `f.form sablon` posts the appeal trigger button into the freshly created log channel, both visible and clickable.
- (b) Voice acts drive the real on_voice_state_update with channel occupancy (channel._fake_members) kept in step. FakeGuild gained bitrate_limit + an empty audit_logs async generator; FakeChannel gained edit/delete + bitrate/user_limit defaults and honours create kwargs; FakeMember gained add_roles/remove_roles/move_to + voice; FakeDB gained sqlite-backed voice-role accessors mirroring core/database.py (the __getattr__ _noop previously swallowed them). Smoke: hub join creates the private room (bitrate_limit no longer crashes the listener); a mapped voice channel grants its role on join and removes it on leave.
- (c) actor_role applied: aliases (kurucu/owner, moderator/mod, uye/member, uye2/mert, yonetici/admin, etkinlik + p1..p5) select the acting member; STATE carries the canonical actor_role; unknown roles raise ValueError in the engine, HTTP 400 invalid_actor_role in the server, and forward through the client — no silent fallback anywhere.
- (d) Loud refusals: handlers mark refusals via _refuse (summary text unchanged); Emulator.act records session._last_act {ok, reason, type}; server answers ok:false + reason for refusals and crashed acts (was ok:true always). New delete/message_delete act removes the member's own STATE message and fires the real on_message_delete. Client gained act_voice_join/act_voice_leave/act_delete (+ module-level helpers).
- (e) Fixtures: every session seeds starboard settings (2002, threshold 3) + one entry (5 stars) in FakeDB and renders the starboard post into #duyurular; the polls JSON store is pinned to emu/Data/polls.json at bot load and upserts one open seeded poll (message 99100, #genel) rendered into STATE with live vote buttons. _interaction_for now carries the bound captured send's real message id, so poll votes find their record (the "Bu anket kapalı" false-closed bug). Four DM/channel-tag pins were rescoped to dm-tagged / seeded-aware assertions (intent preserved).
- Verification: 7 HB2 engine pins + 1 client pin green; full test_ux_emulator.py + test_ux_emulator_client.py = 128 passed. No push.

## EMU-HB2 step 3 (HTTP envelope pin) — 2026-12-14
- Added test_hb2_http_unknown_act_refused_and_actor_role_validated against a real ephemeral-port server: actor_role=moderator creates a session whose STATE carries actor_role=moderator; an unknown act type answers ok:false with the type named in reason; actor_role=superuser answers HTTP 400 invalid_actor_role with the value named in reason. Related suites green: voice/poll/starboard/ticket/form/setup/snapshot batches (197 + 37 + 42 passed). No push.

## EMU-HB2 step 4 (fixture stability + protocol docs + full verification) — 2026-12-14
- The seeded poll record now uses a fixed seed instant (EXAMPLE_POLL_CREATED_AT) and the poll pin resets votes after its counted vote (giveaway-pin cleanup pattern), so emu/Data/polls.json is byte-stable across runs; verified clean in git status after the HB2 batch.
- README protocol block documents the delete/voice_join act shapes, the ok:false refusal envelope, and the actor_role session field with its 400 refusal.
- Full verification: `pytest tests/ -q` = 2357 passed, 7 skipped, 0 failed (174s); compileall clean on the emu tree + fixtures + touched tests. No push (per task rules).
