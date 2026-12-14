# EMU Protocol — UX emulator agent driver client

This directory is for agents that talk to a server that simulates the bot's
user surface **without live Discord**. The agent loop:

```
state read -> decide -> act -> repeat (state comes in the act response)
```

All parts follow the **fixed contract** below; the server side
(stdlib `http.server`, `127.0.0.1:8799`) and this client
(`client.py`, stdlib `urllib`) are the two ends of this contract.

## Fixed API contract

### Open a session

```
POST /api/session
Body: {"persona_id": "...", "locale": "tr|en|de|fr"}
-> {"session_id": "...", "state": STATE}
```

Opt-in seed flags may ride in the same body (EMU-R8-P5; engine
defaults apply when omitted — **every seed flag defaults off**
since FIX-R8-H1, `moderator_grant` included):
`giveaway_grant`, `suggest_channel`, `automod_grant`,
`hidden_channel`, `forum_channel`, `moderator_grant`. Both flags can
be requested in one session, e.g. an event-manager persona:
`{"persona_id": "p5", "locale": "tr", "giveaway_grant": true,
"suggest_channel": true}`. `client.create_session(...)` accepts the
same keyword arguments and only sends flags that were passed
explicitly.

### Moderator baseline vs. grant (FIX-R8-H1)

The default session is the **grantless baseline**: the seeded
`command_permissions` rows that grant the Moderator role (4002)
`/modpanel`, `/purge`, `/warn`, `/kayit` and `/modlogs` do **not**
land, so a default p3 session receives the product's real
"Yetki reddedildi" denial for `f.modpanel`/`f.purge` (exactly one
denial embed each). Pass `moderator_grant=true` (HTTP body) or
`moderator_grant=True` (engine/`client.create_session`) to seed
those grants explicitly and open the granted-moderator universe —
the same opt-in pattern as `automod_grant`/`giveaway_grant`.
Grant causality is therefore observable: baseline denial first,
grant-flagged session opens. `automod_grant=true` alone still
seeds only the `automod` root row; combine both flags for a
granted moderator who also has automod.

### Read the state

```
GET /api/session/{id}/state
-> STATE
```

### Take an action (one act per turn)

```
POST /api/session/{id}/act
Body (one of):
  {"type": "message", "content": "f.help"}
  {"type": "message", "content": "f.help", "channel_id": "dm"}
  {"type": "button", "button_id": "help:page:2"}
  {"type": "select", "select_id": "...", "values": ["..."]}
  {"type": "modal_submit", "modal_id": "...", "values": {...}}
  {"type": "delete", "message_id": "m3"}
  {"type": "voice_join", "channel_id": "2001"}
-> {"ok": true, "state": STATE_FULL}
```

Unknown act types and refused acts (unknown channel/message/control)
answer `{"ok": false, "reason": "...", "state": STATE_FULL}` — never a
silent `ok: true`. Session creation accepts an optional `actor_role`
(`kurucu|moderator|uye|uye2|yonetici|etkinlik`) selecting the acting
member; unknown roles answer HTTP 400 `invalid_actor_role`.

### Get the turn record

```
GET /api/session/{id}/transcript
-> markdown text (turn-by-turn record)
```

## DM context

In addition to guild channels, each session's channels include a DM channel:

```json
{"id": "dm", "name": "DM — Kumiho", "topic": "", "type": "dm", "guild_id": null}
```

The persona can message the DM; turns without a `channel_id` run in the default
guild channel (behavior unchanged):

```python
state = act_message(s, "f.help", channel_id="dm")
state = s_client.act_message(s, "f.tur", channel_id="dm")  # also via EmuClient
```

In a DM turn, `ctx.guild is None` and the channel is the fake DM channel; button/select
turns also preserve the context in which the control was opened (DM/guild). Messages produced in
DM carry the `"channel_id": "dm"` and `"channel_name": "DM — Kumiho"`
fields; guild messages do not have these fields.

**DM behavior is a product of the real code — flaws are not hidden.**
`f.ping` and `f.tur` work normally in DM; after FIX-EMU-A2
`f.help` opens a single help-center embed in DM (a side-effect-free
cog_check, no spam), `f.daily` with a single "Sunucu Gerekli" embed
is rejected. `@commands.guild_only()` commands (e.g.
`f.rank`) are rejected with a single error embed without ever entering the callback.
An unknown
`channel_id` does not drop the session: the user message is added to STATE,
no bot reply is written, and the turn record notes this.
**DM behavior is a product of the real code — flaws are not hidden.**
`f.ping` and `f.tur` work normally in DM; `f.help` in DM prints **12**
separate "❌ Sunucu Gerekli" errors for economy commands and then opens
the real help center (the error spam is visible as-is, and its count/order
are measured). Commands with `@commands.guild_only()` (e.g.
`f.rank`) are rejected with a single error embed without ever entering the
callback; in economy commands such as `f.daily`, the cog check's
"Sunucu Gerekli" message and the error embed appear together. An unknown
`channel_id` does not drop the session: the user message is added to STATE,
no bot reply is written, and the turn record notes this.

## Act types: slash / mention / edit / reply (HE-2)

```python
state = act_slash(s, "ping")                     # /ping
state = act_slash(s, "pay", {"member": "alex", "amount": 10})
state = act_slash(s, "/modpanel")                # content form works too
state = act_mention(s, "f.help")                 # writes <@bot_id> f.help
state = act_edit(s, "f.ping", message_id="m1")   # message edit
state = act_message(s, "f.ping", reply_to="m3")  # message with reply meta
```

- **`slash`**: the hybrid command runs in `/` form; the real check/
  converter chain runs, the STATE user message is in `/komut arg` shape,
  and the transcript says `slash interaction`. (The emulator has no
  gateway interaction state; in hybrid commands the same product behavior
  is produced via the prefix path.)
- **`mention`**: writes `<@bot_id> f.help`. The bot id/mention lives in the STATE
  `bot: {"id", "name", "mention"}` field. Because the product prefix today is
  only `f.`, the mention form is **silent** — this
  is real product behavior; if the product adds `when_mentioned`, the act
  starts working automatically.
- **`edit`**: a message edit. In the product an edit does not rerun the
  command (no-op, pinned); in STATE the target user message is updated
  and gets `edited: true`. The real `on_message_edit` listeners DO fire
  (before/after copies through the gateway dispatch path), so a
  configured edit-log listener lands its log row in STATE and its DB
  row in the session database — but the edited command never
  re-dispatches. Opening a session likewise fires `on_member_join`:
  the welcome DM is the first bot message of every session.
- **`voice_join` / `voice_leave`**: `{"type": "voice_join", "channel_id": "..."}`.
  Fires the real `on_voice_state_update` (voice-room and voice-XP
  listeners run); `member.voice` mirrors the move. An unknown
  `channel_id` is refused in the transcript without crashing.
- **`reaction`**: `{"type": "reaction", "message_id": "mN", "emoji": "..."}`.
  The reaction is recorded on the target STATE message's `reactions`
  list (`{"emoji", "user", "user_id"}`) and both `raw_reaction_add` /
  `reaction_add` are dispatched with the session member as reactor.
  Unknown message ids are refused in the transcript.
- **`reply_to`** (message act): the user message carries the `reply_to` field
  and dispatch runs with the reply meta.

Pending modal definitions appear in STATE as `"modals": {modal_id: {"title",
"fields": [{"key", "label", "custom_id", "index", "placeholder"}]}}`
In `modal_submit`, one of these field keys (or `"*"`) is used
as the `values` key. Select options
carry `description` and `emoji` alongside `label`/`value`;
ChannelSelect/RoleSelect options are filled with the fake server's channels/roles.
Button/select acts can also take `"message_id"`:
the control binds to the view in the message it was opened from; a stopped
(stopped) or disabled control cannot be called.
Ephemeral replies land in STATE as separate messages marked `ephemeral: true`;
they do not overwrite the main panel message.

## Session isolation (H6 decision: per-session FakeDB)

**Decision: every session owns its own `FakeDB`; a second concurrent
session is accepted, never refused.** Creating a session used to reset
the one shared FakeDB, so a persona created mid-run wiped every other
live persona's economy/locale/permission rows (RC-3 in
EVALUATION-EMU-R6). The engine now swaps the active session's DB onto
the shared bot (`bot.db`) at act time — product code reads
`self.bot.db` dynamically, so no product change is needed — and, when
the active session changes, resets cooldown buckets and clears the
i18n locale caches (the other shared mutable surfaces). Acts are
serialized by the bot handle lock, so the swap is never observed
mid-act.

Why not refuse/warn on a second session?
- There is no close-session intent in the protocol; refusing would
  force clients to guess when a session is "done" and would break
  every in-process caller that legitimately holds several sessions
  (the test suite creates many).
- A warning alone would not stop the contamination — the DB reset is
  what corrupts neighbours, and that reset is gone.
- Per-session DBs keep the single-session behaviour identical (a new
  session still starts from a fresh, seeded database) while making
  parallel persona runs on one server isolated by construction.

Known residual sharing (accepted, documented): the bot/cog registry
itself is a singleton, so cog-instance caches keyed by guild id (e.g.
the invite cache) are shared across sessions — harmless because every
session's fake guild carries the same ids by design.

## STATE shape

```json
{
  "session_id": "...",
  "guild": {
    "name": "Örnek Sunucu",
    "channels": [{"id": "1001", "name": "genel", "topic": "Herkese açık"}],
    "roles": ["Kurucu", "Moderatör", "Üye"]
  },
  "bot": {"id": "1009", "name": "Kumiho", "mention": "<@1009>"},
  "modals": {"modal:reason": {"title": "...", "fields": [
      {"key": "...", "label": "Sebep", "custom_id": "...", "index": 0,
       "placeholder": "..."}]}},
  "messages": [{
    "id": "m1",
    "author": {"name": "Kumiho", "bot": true},
    "content": "...",
    "embeds": [{
      "title": "...", "description": "...",
      "fields": [{"name": "...", "value": "..."}],
      "footer": "...",
      "buttons": [{"id": "help:page:2", "label": "Sonraki", "style": "primary", "disabled": false}],
      "selects": [{"id": "lang:pick", "placeholder": "Dil seç",
                    "options": [{"label": "Türkçe", "value": "tr"}]}]
    }],
    "timestamp": "..."
  }],
  "hint": "kısa durum notu (opsiyonel)"
}
```

- Button/select ids are **turn-stable and deterministic**
  (e.g. `tur:next`, `modpanel:warn`, `help:page:2`): the same id represents the same
  control. The agent uses ids **exactly as seen in STATE**;
  it does not invent them.
- A button with `disabled: true` cannot be clicked — skip it when deciding.
- If there is a `hint` field, read it first: it is the server's note on the
  "currently expected action".

## Client (`client.py`)

Stdlib-only (`urllib`). There are two ways to use it:

1. **Module functions** (single server, default `http://127.0.0.1:8799`):
   `create_session(persona_id, locale)`, `state(session)`,
   `act_message(session, text)`, `act_button(session, button_id)`,
   `act_select(session, select_id, values)`,
   `act_modal(session, modal_id, values)`, `transcript(session)`,
   `print_state_human(state)`. If `channel_id="dm"` is given to `act_message`,
   the turn runs in DM context (see "DM context").
2. **`EmuClient` class**: with `base_url` / `timeout` / an injectable
   `transport`. Tests use a mock transport; it is not needed for
   agent work. `create_session` returns an `EmuSession`
   (`session_id` + last known `state`); passing this object as the `session`
   argument is enough (a string id or a `{"session_id": ...}` dict is also accepted).

Errors are raised as `EmuError` (with `status` and `detail` fields):
HTTP error codes, broken JSON, and `ok: false` act responses land here.
An invalid `locale` raises `ValueError` in the client (the request is not even sent).

### Agent loop example

```python
import sys
sys.path.insert(0, "docs/night-shift/ux-sim/emu")  # from the repo root
from client import (
    create_session, act_message, act_button, act_select,
    print_state_human, transcript, EmuError,
)

session = create_session("p1", "tr")          # persona + locale
print_state_human(session.state)              # read the first surface

try:
    state = act_message(session, "f.help")    # message turn
    print_state_human(state)

    state = act_button(session, "help:page:2")  # the id you saw in STATE
    print_state_human(state)

    state = act_select(session, "lang:pick", ["de"])
    print_state_human(state)
except EmuError as e:
    print(f"hata {e.status}: {e.detail}")

# Turn record (markdown) — save it as a report/artifact:
open("transcript.md", "w", encoding="utf-8").write(transcript(session))
```

Each `act_*` call returns the new `STATE_FULL` dict **and**
updates `session.state`; you do not need to call `state(session)`
separately each turn.

### `print_state_human(state)` output

Compact text the agent reads: server/channel/role header, `hint`,
timestamped messages (with bot mark), embed title + description +
fields + footer, and button/select lists **with id + label**
(marked `disabled`). Example (abridged):

```
Sunucu: Örnek Sunucu
Kanallar:
  #genel (id=1001) — Herkese açık
Roller: Kurucu, Moderatör, Üye
Not: Yardım ana sayfası açık; sayfa değiştirmek için buton kullan.
Mesajlar:
[2026-12-13 12:00] Kumiho (bot): Yardım
  Embed baslik: "Yardım"
  - buton id="help:page:1" etiket="Komutlar" style=primary
  - buton id="help:page:2" etiket="Sonraki" style=primary
  - select id="lang:pick" placeholder="Dil seç" secenekler: [Türkçe=tr, English=en]
```

`format_state_human(state)` returns the same text as a `str` **without printing it**
(for tests/report generation).

## Agent rules

1. **Use only ids from STATE.** Do not invent button/select ids;
   if it is not in the list, that control does not exist this turn.
2. **Do not click a `disabled` button.** Do not count it as an option
   when deciding.
3. **One turn = one act.** If the information needed for the decision is not in STATE, first
   refresh the state with `state(session)`, then act.
4. **Record every turn.** At the end of the task, save the `transcript(session)` output
   as a markdown artifact; reports are based on this record.
5. **Error = observation.** `EmuError` does not end the turn: read the
   error text/state and decide accordingly (e.g. wrong id → find the correct one in STATE).

## Tests

```
pytest tests/test_ux_emulator_client.py -q
```

With a mock transport: the contract (request path/body, envelope unwrapping, turn
record), error paths (HTTP error, broken JSON, `ok: false`), and the human
format are covered. No live server required.

## Fake ids and converter forms (FIX-R6-HA note)

Fake guild/role/channel/user ids are 4-digit (guild 3001, channels
2001-2004, roles 4001-4004, users 1001-1009, messages from 9701+).
discord.py's mention/id converters require 15-20 digit snowflakes
(`<@&([0-9]{15,20})>`, `<#([0-9]{15,20})>`, bare-id regex likewise), so
mention (`<@&4002>`, `<#2001>`) and bare-id (`4002`, `2001`) forms
cannot convert in emu and surface as ordinary converter errors
(RoleNotFound/ChannelNotFound). **Name forms are the emu-provable
path**: `Moderatör`, `duyurular`, category names, etc. convert through
the real converters (guild `_roles` dict + type-filtered channel
views). Member mentions/bare ids still resolve via the fake member
cache (get_member_named), which is member-converter behaviour, not a
snowflake path. On real Discord all three forms convert; do not
report mention/id-form failures in emu as product bugs.
