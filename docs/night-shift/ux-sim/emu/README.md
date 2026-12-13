# EMU Protokolü — UX emülatörü ajan sürücü istemcisi

Bu dizin, botun kullanıcı yüzeyini **canlı Discord olmadan** botu simüle
eden sunucuyla konuşan ajanlar içindir. Ajan döngüsü:

```
state oku -> karar ver -> act -> tekrar (state act yanıtında gelir)
```

Tüm parçalar aşağıdaki **sabit sözleşmeye** uyar; sunucu tarafı
(stdlib `http.server`, `127.0.0.1:8799`) ve bu istemci
(`client.py`, stdlib `urllib`) bu sözleşmenin iki ucudur.

## Sabit API sözleşmesi

### Oturum aç

```
POST /api/session
Body: {"persona_id": "...", "locale": "tr|en|de|fr"}
-> {"session_id": "...", "state": STATE}
```

### Durumu oku

```
GET /api/session/{id}/state
-> STATE
```

### Eylem yap (tur başına bir act)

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

### Tur kaydını al

```
GET /api/session/{id}/transcript
-> markdown metin (tur tur kayıt)
```

## DM bağlamı

Her oturumun kanallarında guild kanallarına ek olarak bir DM kanalı
vardır:

```json
{"id": "dm", "name": "DM — Kumiho", "topic": "", "type": "dm", "guild_id": null}
```

Persona DM'e mesaj atabilir; `channel_id` verilmeyen turlar varsayılan
guild kanalında çalışır (davranış değişmez):

```python
state = act_message(s, "f.help", channel_id="dm")
state = s_client.act_message(s, "f.tur", channel_id="dm")  # EmuClient üzerinden de
```

DM turunda `ctx.guild is None` ve kanal DM fake kanalıdır; buton/select
turları da kontrolün açıldığı bağlamı (DM/guild) korur. DM'de üretilen
mesajlar `"channel_id": "dm"` ve `"channel_name": "DM — Kumiho"`
etiketlerini taşır; guild mesajlarında bu alanlar yoktur.

**DM davranışı gerçek kodun ürünüdür — kusurlar gizlenmez.**
`f.ping` ve `f.tur` DM'de normal çalışır; `f.help` DM'de ekonomi
komutları için ayrı ayrı **12 adet** "❌ Sunucu Gerekli" hatası basıp
sonra gerçek yardım merkezini açar (hata spam'i aynen görünür,
sayısı/sırası ölçülür). `@commands.guild_only()` komutlar (örn.
`f.rank`) callback'e hiç girmeden tek hata embed'iyle reddedilir;
`f.daily` gibi economy komutlarında cog kontrolünün
"Sunucu Gerekli" mesajı + hata embed'i birlikte görünür. Bilinmeyen
`channel_id` oturumu düşürmez: kullanıcı mesajı STATE'e eklenir,
bot yanıtı yazılmaz ve tur kaydı bunu not eder.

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

## STATE şekli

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

- Buton/select id'leri **tur-kararlı deterministiktir**
  (örn. `tur:next`, `modpanel:warn`, `help:page:2`): aynı id aynı
  kontrolü temsil eder. Ajan, id'leri **STATE'te gördüğü şekliyle**
  kullanır; uydurmaz.
- `disabled: true` buton tıklanamaz — karar verirken atla.
- `hint` alanı varsa önce onu oku: sunucunun "şu an beklenen eylem"
  notudur.

## İstemci (`client.py`)

Stdlib-only (`urllib`). İki kullanım biçimi var:

1. **Modül fonksiyonları** (tek sunucu, varsayılan `http://127.0.0.1:8799`):
   `create_session(persona_id, locale)`, `state(session)`,
   `act_message(session, text)`, `act_button(session, button_id)`,
   `act_select(session, select_id, values)`,
   `act_modal(session, modal_id, values)`, `transcript(session)`,
   `print_state_human(state)`. `act_message`'a `channel_id="dm"`
   verilirse tur DM bağlamında çalışır (bkz. "DM bağlamı").
2. **`EmuClient` sınıfı**: `base_url` / `timeout` / enjekte edilebilir
   `transport` ile. Testler mock transport kullanır; ajan işi için
   gerekmez. `create_session` bir `EmuSession` döner
   (`session_id` + son bilinen `state`); bu nesneyi `session`
   argümanı olarak vermek yeterlidir (string id veya
   `{"session_id": ...}` sözlüğü de kabul edilir).

Hatalar `EmuError` olarak yükselir (`status` ve `detail` alanlarıyla):
HTTP hata kodu, bozuk JSON ve `ok: false` act yanıtları buraya düşer.
Geçersiz `locale` istemcide `ValueError` üretir (istek bile gitmez).

### Ajan döngüsü örneği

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

Her `act_*` çağrısı yeni `STATE_FULL` sözlüğünü döner **ve**
`session.state`'i günceller; tur başına ayrıca `state(session)`
çağırman gerekmez.

### `print_state_human(state)` çıktısı

Ajanın okuyacağı kompakt metin: sunucu/kanal/rol başlığı, `hint`,
zaman damgalı mesajlar (bot işaretiyle), embed başlık + açıklama +
alanlar + altbilgi ve **id + etiketleriyle** buton/select listeleri
(`disabled` işaretli). Örnek (kısaltılmış):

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

`format_state_human(state)` aynı metni **basmadan** `str` olarak
döndürür (test/rapor üretimi için).

## Ajan kuralları

1. **Sadece STATE'teki id'leri kullan.** Buton/select id'sini uydurma;
   listede yoksa o kontrol bu turda yok demektir.
2. **`disabled` butona tıklama.** Ajan kararı verirken onu seçenek
   sayma.
3. **Tek tur = tek act.** Karar için gerekli bilgi STATE'te yoksa önce
   `state(session)` ile durumu tazele, sonra eylem yap.
4. **Her turu kaydet.** Görev sonunda `transcript(session)` çıktısını
   markdown artefakt olarak sakla; raporlar bu kayda dayanır.
5. **Hata = gözlem.** `EmuError` turu bitirmez: hata metnini/state'i
   oku, kararını ona göre ver (örn. yanlış id → STATE'ten doğrusunu bul).

## Testler

```
pytest tests/test_ux_emulator_client.py -q
```

Mock transport ile: sözleşme (istek yolu gövdesi, zarf açma, tur
kaydı), hata yolları (HTTP hatası, bozuk JSON, `ok: false`) ve human
format kapsanır. Canlı sunucu gerektirmez.
