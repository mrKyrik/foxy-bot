# EMU Protocol — UX emulator agent driver client

This directory is for agents that talk to a server that simulates the bot's
user surface **without live Discord**. The agent loop:

```
state oku -> karar ver -> act -> tekrar (state act yanıtında gelir)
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

### Read the state

```
GET /api/session/{id}/state
-> STATE
```

### Take an action (one act per turn)

```
POST /api/session/{id}/act
Body (birinden biri):
  {"type": "message", "content": "f.help"}
  {"type": "message", "content": "f.help", "channel_id": "dm"}
  {"type": "button", "button_id": "help:page:2"}
  {"type": "select", "select_id": "...", "values": ["..."]}
  {"type": "modal_submit", "modal_id": "...", "values": {...}}
-> {"ok": true, "state": STATE_FULL}
```

### Get the turn record

```
GET /api/session/{id}/transcript
-> markdown metin (tur tur kayıt)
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
state = s_client.act_message(s, "f.tur", channel_id="dm")  # EmuClient üzerinden de
```

In a DM turn, `ctx.guild is None` and the channel is the fake DM channel; button/select
turns also preserve the context in which the control was opened (DM/guild). Messages produced in
DM carry the `"channel_id": "dm"` and `"channel_name": "DM — Kumiho"`
fields; guild messages do not have these fields.

**DM davranışı gerçek kodun ürünüdür — kusurlar gizlenmez.**
`f.ping` ve `f.tur` DM'de normal çalışır; FIX-EMU-A2 sonrası
`f.help` DM'de tek yardım merkezi embed'i açar (yan etkisiz
cog_check, spam yok), `f.daily` tek "Sunucu Gerekli" embed'iyle
reddedilir. `@commands.guild_only()` komutlar (örn.
`f.rank`) callback'e hiç girmeden tek hata embed'iyle reddedilir.
Bilinmeyen
`channel_id` oturumu düşürmez: kullanıcı mesajı STATE'e eklenir,
bot yanıtı yazılmaz ve tur kaydı bunu not eder.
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

## Act tipleri: slash / mention / edit / reply (HE-2)

```python
state = act_slash(s, "ping")                     # /ping
state = act_slash(s, "pay", {"member": "alex", "amount": 10})
state = act_slash(s, "/modpanel")                # content formu da olur
state = act_mention(s, "f.help")                 # <@bot_id> f.help yazar
state = act_edit(s, "f.ping", message_id="m1")   # mesaj düzenleme
state = act_message(s, "f.ping", reply_to="m3")  # reply meta'sıyla mesaj
```

- **`slash`**: hybrid komut `/` formuyla çalışır; gerçek check/
  converter zinciri koşulur, STATE kullanıcı mesajı `/komut arg`
  şeklindedir ve transkript `slash interaction` der. (Emülatörde
  gateway interaction durumu yoktur; hybrid komutlarda prefix yolu
  ile aynı ürün davranışı üretilir.)
- **`mention`**: `<@bot_id> f.help` yazar. Bot id/mention STATE'te
  `bot: {"id", "name", "mention"}` alanında durur. Ürün prefix'i
  bugün yalnız `f.` olduğu için mention formu **sessizdir** — bu
  gerçek ürün davranışıdır; ürün `when_mentioned` eklerse act
  otomatik olarak çalışır hale gelir.
- **`edit`**: mesaj düzenlemedir. Üründe edit komutu tekrar
  çalıştırmaz (no-op); STATE'te hedef kullanıcı mesajı güncellenir
  ve `edited: true` alır, bot yanıtı **yazılmaz** (pinli davranış).
- **`reply_to`** (message act): kullanıcı mesajı `reply_to` alanını
  taşır ve dispatch reply meta'sıyla koşar.

Bekleyen modal tanımları STATE'te `"modals": {modal_id: {"title",
"fields": [{"key", "label", "custom_id", "index", "placeholder"}]}}`
olarak görünür; `modal_submit`'te `values` anahtarı olarak bu alan
anahtarlarından biri (ya da `"*"`) kullanılır. Select seçenekleri
`label`/`value` yanında `description` ve `emoji` de taşır;
ChannelSelect/RoleSelect seçenekleri fake sunucunun kanal/rolleriyle
dolar. Buton/select act'leri ayrıca `"message_id"` alabilir:
kontrol, açıldığı mesajdaki view'a bağlanır; durdurulmuş
(stopped) ya da devre dışı (disabled) kontrol çağrılamaz.
Ephemeral yanıtlar ayrı, `ephemeral: true` işaretli mesajlar olarak
STATE'e düşer; ana panel mesajını ezmez.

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
sys.path.insert(0, "docs/night-shift/ux-sim/emu")  # repo kökünden
from client import (
    create_session, act_message, act_button, act_select,
    print_state_human, transcript, EmuError,
)

session = create_session("p1", "tr")          # persona + locale
print_state_human(session.state)              # ilk yüzeyi oku

try:
    state = act_message(session, "f.help")    # mesaj turu
    print_state_human(state)

    state = act_button(session, "help:page:2")  # STATE'te gördüğün id
    print_state_human(state)

    state = act_select(session, "lang:pick", ["de"])
    print_state_human(state)
except EmuError as e:
    print(f"hata {e.status}: {e.detail}")

# Tur kaydı (markdown) — rapor/artefakt olarak sakla:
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
