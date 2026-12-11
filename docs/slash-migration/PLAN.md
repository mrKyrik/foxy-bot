# Slash Göç Planı — Kumiho Bot

> Bu belge tüm prefix komutlarının slash komutlarına taşınması için ortak
> sözleşmeyi ve dilim bazlı checklist'i tanımlar. Her dilim kendi dalında
> (`night/slash-*`) kendi satırlarını işaretler; `night/slash-plan` dalında
> yalnızca bu iskelet bulunur.

## 1. Ortak sözleşme (her komut için zorunlu)

1. **Kayıt:** `app_commands` / hibrit kayıt, Türkçe ve açıklayıcı
   `description`, her parametre için `@app_commands.describe(...)`.
2. **Görsel yanıt:** `core.embed` standardı — `standard_embed`,
   `success_embed`, `error_embed`, `usage_embed`. Embed'ler başlık +
   açıklama + renk + bot avatarı + `Kumiho` footer + UTC timestamp taşır.
3. **Defer:** Etkileşimli her handler'ın ilk satırı `await ctx.defer(...)`
   (`interaction.response` 3 saniye penceresi); kullanıcıya özel yanıtlarda
   `ephemeral=True`. Prefix yolunda `ctx.defer()` no-op'tur.
4. **Yetki / autocomplete:** `kumiho_check(...)` korunur (hibrit komutlarda
   hem prefix hem slash yolunda çalışır). DB'den seçim yapılan parametreler
   (`form_id`, `suggestion_id`, `message_id`) autocomplete alır.
5. **Geriye dönük uyumluluk:** Prefix komut adları, alias'ları ve
   davranışları korunur; hiçbir komut silinmez.
6. **Regresyon testi:** Kayıt (runtime, gerçek `commands.Bot` üzerinde),
   defer sırası (AST) ve embed standardı (AST) testleri.

### Teknik karar

Komutlar `commands.hybrid_command` / `commands.hybrid_group` olarak yazılır:
tek implementasyon hem `/komut` hem `f.komut` yolunu besler, böylece prefix
davranışı birebir korunur. Slash ağacının Discord'a yansıması için
`main.py` → `KumihoBot.setup_hook` içinde `tree.sync()` çağrılır.

## 2. Dilim: ticket / form / forum / öneri / çekiliş

Kaynak dosyalar: `Commands/tickets.py`, `Commands/forms.py`,
`Commands/forums.py`, `Commands/suggestions.py`, `Commands/giveaways.py`.
Regresyon testi: `tests/test_slash_ticket_form.py`.

| # | Prefix komutu | Slash komutu | Kayıt | Embed | Defer | Yetki/Autocomplete | Prefix uyumu | Test |
|---|---------------|--------------|:-----:|:-----:|:-----:|:------------------:|:------------:|:----:|
| 1 | `f.ticket` | `/ticket` | ✅ | ✅ | ✅ | ✅ owner | ✅ (+`bilet`) | ✅ |
| 2 | `f.ticket setup` | `/ticket setup` | ✅ | ✅ | ✅ | ✅ owner | ✅ | ✅ |
| 3 | `f.ticket add <@üye>` | `/ticket add member:` | ✅ | ✅ | ✅ | ✅ owner + bilet ekibi | ✅ | ✅ |
| 4 | `f.ticket remove <@üye>` | `/ticket remove member:` | ✅ | ✅ | ✅ | ✅ owner + bilet ekibi | ✅ | ✅ |
| 5 | `f.form` | `/form` | ✅ | ✅ | ✅ | ✅ owner | ✅ (+`basvuru`,`app`) | ✅ |
| 6 | — | `/form_olustur` | ✅ | ✅ | ✅ | ✅ owner + seçenekler | ✅ (`f.form_olustur`) | ✅ |
| 7 | — | `/form_sil` | ✅ | ✅ | ✅ | ✅ owner + autocomplete | ✅ (`f.form_sil`) | ✅ |
| 8 | — | `/form_mesaji_gonder` | ✅ | ✅ | ✅ | ✅ owner + autocomplete | ✅ (`f.form_mesaji_gonder`) | ✅ |
| 9 | `f.forum` | `/forum` | ✅ | ✅ | ✅ | ✅ owner | ✅ | ✅ |
| 10 | `f.forum_olustur` | `/forum olustur` | ✅ | ✅ | ✅ | ✅ owner | ✅ (+`forumkur`,`createforum`) | ✅ |
| 11 | `f.forum_mesaj` | `/forum mesaj` | ✅ | ✅ | ✅ | ✅ owner | ✅ (+`forum_post`,`forumpost`) | ✅ |
| 12 | `f.forum_sil` | `/forum sil` | ✅ | ✅ | ✅ | ✅ owner | ✅ (+`forumkapat`,`deleteforum`) | ✅ |
| 13 | `f.suggest` | `/suggest` | ✅ | ✅ | ✅ | ✅ herkese açık (cooldown korundu) | ✅ (+`oneri`) | ✅ |
| 14 | `f.suggest <metin>` | `/suggest gonder metin:` | ✅ | ✅ | ✅ | ✅ herkese açık | ✅ | ✅ |
| 15 | `f.suggest channel <#kanal>` | `/suggest channel channel:` | ✅ | ✅ | ✅ | ✅ owner | ✅ | ✅ |
| 16 | `f.suggest approve <id>` | `/suggest approve suggestion_id:` | ✅ | ✅ | ✅ | ✅ owner + autocomplete | ✅ | ✅ |
| 17 | `f.suggest deny <id>` | `/suggest deny suggestion_id:` | ✅ | ✅ | ✅ | ✅ owner + autocomplete | ✅ | ✅ |
| 18 | `f.suggest consider <id>` | `/suggest consider suggestion_id:` | ✅ | ✅ | ✅ | ✅ owner + autocomplete | ✅ | ✅ |
| 19 | `f.giveaway` | `/giveaway` | ✅ | ✅ | ✅ | ✅ owner | ✅ (+`gway`,`cekilis`) | ✅ |
| 20 | `f.giveaway start` | `/giveaway start duration: prize:` | ✅ | ✅ | ✅ | ✅ owner | ✅ | ✅ |
| 21 | `f.giveaway end <id>` | `/giveaway end message_id:` | ✅ | ✅ | ✅ | ✅ owner + autocomplete | ✅ | ✅ |
| 22 | `f.giveaway reroll <id>` | `/giveaway reroll message_id:` | ✅ | ✅ | ✅ | ✅ owner + autocomplete | ✅ | ✅ |
| 23 | `f.giveaway list` | `/giveaway list` | ✅ | ✅ | ✅ | herkese açık | ✅ | ✅ |

**Dilim durumu: 23/23 komut tamam.** Doğrulama: `python -m pytest
tests/test_slash_ticket_form.py` (16 test, 119 alt test) ve tam paket
(`python -m pytest`) → 175 passed / 7 skipped.

## 3. Diğer dilimler (paralel dallar)

Aşağıdaki dilimler kendi dalında aynı sözleşmeyi uygular; bu belgedeki
satırları kendi PR'larında işaretlemeleri beklenir.

- [ ] `night/slash-moderasyon` — moderasyon komutları
- [ ] `night/slash-eglence` — eğlence komutları
- [ ] `night/slash-ekonomi` — ekonomi komutları
- [ ] `night/slash-leveling` — seviye komutları
- [ ] `night/slash-ozel-ses` — özel ses komutları
- [ ] `night/slash-audit` — denetim/yardım çıktıları
- [ ] `night/slash-test` — uçtan uca doğrulama

## 4. Bilinen kısıtlar

- Discord, alt komut gruplarına parametre koymaz; bu yüzden `/suggest`
  (çıplak) panel açar, öneri gönderme `/suggest gonder` alt komutundadır.
  Prefix `f.suggest <metin>` davranışı aynen korunur.
- Global `tree.sync()` Discord tarafından saatlik sınırlanabilir; hata
  durumunda bot açılışı düşmez, log'a yazılır.
- `giveaway start` parametreleri prefix uyumu için opsiyonel tanımlıdır;
  eksik parametrede kullanım embed'i döner.
