# Slash Dilimi Raporu — Özel Ses + AutoMod + Owner

- **Tarih:** 2026-12-11
- **Kart:** t_61ea7a93 — SLASH özel-ses: slash geçiş (embed+görsel+açıklama)
- **Dal:** `night/slash-ozel-ses` (worktree `t_61ea7a93`)
- **Kapsam:** `Commands/private_voice.py` (1), `Commands/automod.py` (8), `Commands/owner.py` (7) — toplam **16 düğüm**
- **Kural:** Push / deploy / SSH / `.env` / DB şeması yok. Yalnız bu dilimin dosyaları değişti.

## 1. Sonuç özeti

| Ölçüm | Sonuç |
|---|---|
| Hybrid'e çevrilen düğüm | 16/16 (2 grup kökü `hybrid_group`, 14 `hybrid_command`) |
| Slash ağacında görünen düğüm | 16 (7 owner + 8 automod + 1 private_voice) |
| Türkçe `description` | 16/16, 1–100 karakter |
| `app_commands.describe` | Parametreli tüm komutlarda (owner 6, automod 6) |
| `choices` | `automod` filtre komutlarında `Aç` / `Kapat` |
| İlk satır `ctx.defer(...)` | 16/16 (+ `ephemeral=True`) |
| Embed | `core/embed.py` fabrikaları: `standard_embed`, `success_embed`, `error_embed`, `usage_embed` |
| Prefix parite | Adlar ve tüm alias'lar korundu; hiçbir komut silinmedi |
| Regresyon testi | `tests/test_slash_ozel_ses.py` — 12 test |
| Tam paket | `py -3 -m pytest -q` → **171 passed, 7 skipped** |

## 2. Komut bazında

### `Commands/automod.py` — 8 düğüm

| Slash yolu | Değişim |
|---|---|
| `/automod` (grup) | Hybrid grup; panel embed'i + `AutoModSetupView`, ephemeral |
| `/automod antilink|antispam|antiprofanity|antizalgo` | Hybrid alt komut, `Aç/Kapat` choices, durum embed'i (yeşil/kırmızı) |
| `/automod whitelist` (alt grup) | Hybrid alt grup, kullanım embed'i |
| `/automod whitelist add|remove` | Hybrid alt komut, `domain` açıklaması, sonuç embed'i |

Yetki: `kumiho_check("owner")` korundu (hybrid komutlarda `Context` üzerinden slash yolunda da çalışır).
Dinleyiciler (`on_message`, `on_message_edit`) ve JSON ayar biçimi değişmedi.

### `Commands/owner.py` — 7 düğüm

| Slash yolu | Not |
|---|---|
| `/givemoney`, `/takemoney` | `target` + `amount`, geçersiz girişte `usage_embed`, başarıda bakiye embed'i |
| `/ecoban`, `/ecounban`, `/botban`, `/botunban` | `target`, yasak tabloları (bot_bans/eco_bans) korundu |
| `/sync` | Guild-scope sync; önce/sonra komut sayısı raporlanır |

Yetki: cog `cog_check` korundu. Slash yolunda ret yanıtı **ephemeral embed**, prefix yolunda eski `NotOwner` davranışı.
Alias'lar: `ecogive`, `mint`, `ecotake`, `economyban`, `economyunban`, `banbot`, `unbanbot`.

### `Commands/private_voice.py` — 1 düğüm

| Slash yolu | Not |
|---|---|
| `/oda-kurulum` | Hybrid komut; `VoiceSetupView` ephemeral embed ile açılır (`oda` alias'ı korundu) |

Görünümler (`PrivateVoiceView`, modallar, seçimler) değiştirilmedi.

## 3. Ortak altyapı

- `core/embed.py`: `standard_embed` / `success_embed` / `error_embed` / `usage_embed` / `bot_thumbnail`
  fabrikaları eklendi (diğer slash dilimleriyle **birebir aynı** içerik; çakışmasız birleşir).
  Renkler plan paletiyle aynı: yeşil `#2ECC71`, kırmızı `#E74C3C`, turuncu `#E67E22`, blurple `#5865F2`.
- Footer standardı `Kumiho • /<komut>`, her durum embed'inde UTC timestamp.
- Defer sonrası yanıtlar modül içi `_send()` ile: slash'te `interaction.followup.send(ephemeral=...)`,
  prefix'te `ctx.send(...)` — görünürlük iki yolda da doğru.
- `main.py` **değiştirilmedi**: global `tree.sync` ve slash hata yanıtı K-01/K-04 kapsamında
  `night/slash-*` düzeltme diliminin (t_cb4b53eb) işidir; bu dilim onu tekrar etmez.

## 4. Testler

`tests/test_slash_ozel_ses.py` (12 test):

1. **Kayıt:** üç cog gerçek `commands.Bot`'a yüklenir; 16 düğüm, Türkçe açıklamalar,
   `automod → whitelist → add/remove` hiyerarşisi doğrulanır.
2. **Parametre açıklamaları:** ağaçtaki her seçenek için `describe` dolu.
3. **Hybrid + prefix parite:** `HybridCommand` tipi ve alias kümeleri.
4. **AST sözleşmesi:** her handler'ın ilk satırı `defer`; gövdede doğrudan `discord.Embed` yok;
   yanıt `_send`/`_toggle` üzerinden.
5. **Davranış:** geçersiz miktar → kullanım embed'i + DB yazımı yok; geçerli miktar → `UPDATE economy`
   + başarı embed'i; `ecoban` → yasak tablosu; automod toggle geçersiz/geçerli (geçici JSON dizini).
6. **PLAN.md:** bu dilimin 16 satırı S1–S10 ☑.

Komut: `py -3 -m pytest tests/test_slash_ozel_ses.py -q` → **12 passed**.
Tam paket: `py -3 -m pytest -q` → **171 passed, 7 skipped** (Oracle wallet yok).

## 5. Bilinen sınırlar

- **Grup kökü slash'te çağrılamaz:** Discord, uygulama komutu gruplarının kökünü çalıştırmaz.
  `/automod` ve `/automod whitelist` panelleri prefix (`f.automod`) yolundan açılır; slash'te alt
  komutlar kullanılır. `fallback=` ile ek bir alt komut uydurmak envanteri (248 düğüm) bozacağı için
  tercih edilmedi; diğer dilimlerdeki `/level` grubu da aynı davranıştadır.
- **Canlı Discord doğrulaması yapılmadı:** kart push/deploy/SSH'i yasaklıyor. Kayıt ve davranış
  testleri çevrimdışı `commands.Bot` üzerinde doğrulandı; `tree.sync` çıktısı deploy sonrası `f.sync`
  ile teyit edilmeli.
