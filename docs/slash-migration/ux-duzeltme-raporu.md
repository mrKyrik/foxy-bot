# Slash UX Düzeltme Raporu (K-05..K-08)

Kaynak: `docs/slash-migration/test-raporu.md` (t_0563a0cd, commit 4ca17d9) bulguları K-05..K-08.
Kapsam: `Commands/forms.py`, `Commands/administration/permissions.py`. Push/deploy/SSH yapılmadı.

## K-05 — defer + followup (11 komut)

DB'ye dokunan 11 slash callback'inin ilk çalıştırılan satırı
`await interaction.response.defer(ephemeral=True)` oldu; tüm sonuç mesajları
`interaction.response.send_message(...)` yerine `interaction.followup.send(...)` ile gidiyor:

- forms.py: `form_olustur`, `form_sil`, `form_mesaji_gonder`
- permissions.py: `yetki_ekle`, `yetki_kaldir`, `yetki_listele`, `komut_kapat`,
  `komut_ac`, `panel_yetki_ekle`, `panel_yetki_sil`, `panel_yetki_listele`

Mesajlardaki orijinal `ephemeral=True` bayrakları korundu (eskiden herkese açık olan
başarı embed'lerinde bayrak eklenmedi). Autocomplete callback'ine (`form_id_autocompletion`)
ve modal açan yollara dokunulmadı.

## K-06 — default_permissions (forms.py)

`form_olustur`, `form_sil`, `form_mesaji_gonder` komutlarına
`@app_commands.default_permissions(administrator=True)` eklendi.
Runtime denetimi (`@kumiho_app_check("owner")`) aynen korundu.

## K-07 — parametre açıklamaları (@app_commands.describe, 22/22)

Tüm parametrelere Türkçe, ≤100 karakter açıklamalar eklendi:

- `/form_olustur` (11): form_id, baslik, form_turu, soru_1..soru_5, hedef_kanal,
  hedef_roller, yayin_kanali. `hedef_roller` açıklamasında virgülle ayrılmış rol ID
  biçimi örneği verildi (`123…,987…`).
- `yetki ekle` / `yetki kaldir` (komut_adi, rol), `komut-kapat` / `komut-ac` (komut_adi),
  `panel-yetki ekle` (hedef, seviye), `panel-yetki sil` (hedef),
  `form_sil` / `form_mesaji_gonder` (form_id).

## K-08 — embed standardizasyonu

Düz metin dönen 4 komut `core/embed.EmbedBuilder` ile standart embed'lere çevrildi
(metin içerikleri korundu; hata = kırmızı `❌ Hata`, başarı = yeşil):

- `form_olustur`: başarı + 6 doğrulama hatası
- `form_sil`: bulunamadı hatası + başarı
- `yetki ekle`: komut bulunamadı hatası + başarı
- `yetki kaldir`: rol bulunamadı hatası + başarı

Diğer komutlardaki mevcut embed'ler ve düz metinler (K-08 kapsamı dışı) değiştirilmedi.

## Doğrulama

- `python -m py_compile Commands/forms.py Commands/administration/permissions.py` — OK
- AST denetimi (elle): 11 komutta da ilk ifade `defer`, her komutta tam 1 defer,
  `response.send_message` kalmadı; 22 parametrenin tamamında describe var (hepsi ≤100 kr),
  3 form komutunda `default_permissions(administrator=True)` mevcut.
- `python -m pytest -q` — **159 passed, 7 skipped, 0 failed** (değişiklik öncesi baseline ile aynı).
  `tests/test_discord_ux.py` ve `tests/test_moderation_defer_order.py` tam paketin içinde geçti.

## Notlar

- defer, docstring'lerden önce ilk satıra konuldu (statik "ilk satır defer" denetimiyle uyumlu);
  docstring metinleri kaynakta korundu.
- Davranış değişikliği minimal: DB sorguları, doğrulama sırası ve Türkçe metinler aynı;
  yalnızca ilk yanıt zamanlaması (defer→followup), Discord UI'da komut görünürlüğü ve
  embed biçimi değişti.
