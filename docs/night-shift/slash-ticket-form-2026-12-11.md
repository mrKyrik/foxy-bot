# Slash göçü — ticket / form / forum / öneri / çekiliş dilimi

**Tarih:** 2026-12-11
**Dal:** `night/slash-ticket-form`
**Kapsam:** `Commands/tickets.py`, `Commands/forms.py`, `Commands/forums.py`,
`Commands/suggestions.py`, `Commands/giveaways.py`

## Ne yapıldı

Beş dosyadaki **23 prefix komutu** hibrit (`commands.hybrid_command` /
`commands.hybrid_group`) komuta çevrildi. Tek implementasyon hem
`/komut` hem `f.komut` yolunu besliyor; hiçbir komut silinmedi, alias'lar
korundu.

Ortak altyapı (`core/embed.py`) genişletildi:

- `standard_embed`, `success_embed`, `error_embed`, `usage_embed`,
  `bot_thumbnail` — başlık + açıklama + renk + bot avatarı + `Kumiho` footer
  + UTC timestamp.
- Tüm komut yanıtları bu yardımcılarla üretiliyor; cümle/başlık dili Türkçe.

### Dilim envanteri

| Dosya | Komutlar | Slash karşılığı |
|-------|----------|-----------------|
| `Commands/tickets.py` | `ticket`, `ticket setup/add/remove` | `/ticket`, `/ticket setup/add/remove` |
| `Commands/forms.py` | `form`, `form_olustur`, `form_sil`, `form_mesaji_gonder` | `/form`, `/form_olustur`, `/form_sil`, `/form_mesaji_gonder` |
| `Commands/forums.py` | `forum`, `forum_olustur/mesaj/sil` | `/forum`, `/forum olustur/mesaj/sil` (+ prefix kısayolları korundu) |
| `Commands/suggestions.py` | `suggest`, `suggest channel/approve/deny/consider` | `/suggest`, `/suggest gonder/channel/approve/deny/consider` |
| `Commands/giveaways.py` | `giveaway`, `giveaway start/end/reroll/list` | `/giveaway`, `/giveaway start/end/reroll/list` |

### Defer / yetki / autocomplete

- Her handler'ın ilk satırı `await ctx.defer(ephemeral=True)`; prefix yolunda
  bu çağrı no-op (discord.py `Context.defer`).
- `kumiho_check(...)` korundu; hibrit komutlarda hem prefix hem slash
  yolunda çalıştığı `HybridCommand._check_can_run` davranışıyla doğrulandı.
- Autocomplete eklenen parametreler: `form_id` (`form_sil`,
  `form_mesaji_gonder`), `suggestion_id` (approve/deny/consider),
  `message_id` (giveaway end/reroll).

### Davranış düzeltmeleri (küçük, kapsam içi)

- `ticket add/remove`: bilet kanalı tespiti artık `active_tickets` kaydına da
  bakıyor. Önceki kod yalnızca `ticket-` öneki arıyordu; biletler
  `001-kullanıcı` biçiminde açıldığı için komut hiç çalışmıyordu.
- `tickets.py` modülü `discord.ext.tasks` importunu kendi yapıyor (tek başına
  import edilebilir hale geldi).
- `forms.py`: `form_olustur/form_sil/form_mesaji_gonder` artık prefix ile de
  çalışıyor (eskiden yalnızca slash'ti), `/form_sil` silmede form başlığını
  da gösteriyor.

### Slash görünürlüğü

`main.py` → `KumihoBot.setup_hook` içine `await self.tree.sync()` eklendi.
Bu olmadan hibrit komutlar Discord istemcisinde görünmüyordu (repoda sync
çağrısı yoktu). Hata durumunda yalnızca log'a yazılır, açılış düşmez.

## Doğrulama

- `python -m pytest tests/test_slash_ticket_form.py` → **21 passed, 119 alt test**
  - Kayıt: gerçek `commands.Bot` üzerine 5 extension yüklenir, slash ağacı ve
    prefix ağacı kontrol edilir, çift kayıt aranır.
  - Defer sırası + `ephemeral=True` (AST), doğrudan `send_message` yasağı.
  - Embed standardı (AST) + handler'ların gerçekten embed ürettiği (sahte
    ctx/db ile çalıştırma).
  - `main.py` içinde `tree.sync` varlığı (AST).
- `python -m pytest` (tam paket) → **180 passed, 7 skipped** (öncesi: 159 passed).

## Bilinen kısıtlar

- Discord alt komut gruplarına parametre koymaz: `/suggest` çıplak çağrıda
  panel açar, öneri gönderme `/suggest gonder metin:` alt komutundadır.
  Prefix `f.suggest <metin>` aynen çalışır.
- `giveaway start` parametreleri prefix uyumu için opsiyonel; eksik
  parametrede kullanım embed'i döner.
- Push / deploy / SSH / .env / DB şeması bu dilimde **yapılmadı**.
