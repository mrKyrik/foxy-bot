# SLASH RAPORU — F1 (Eğlence/Araçlar) — 2026-12-11

## 1. Özet

- **Faz:** F1 — `Commands/fun.py`, `Commands/nsfw.py`, `Commands/utils.py`
- **Durum:** TAMAM (canlı Discord smoke hariç — token/push/deploy bu kartta yasak)
- **Dal:** `night/slash-eglence`
- **Kapsam:** PLAN.md §1.3 satır 11–60 (50 düğüm) + `/rage` grubunun `ver` eylemi ayrı alt komut olarak (51 ağaç düğümü)

## 2. Sayılar

| Ölçüm | Değer |
|---|---:|
| Envanterdeki düğüm (PLAN) | 50 |
| Kaydedilen slash düğümü | **51** (43 kök + 8 alt komut) |
| Slash callback (gövdeli komut) | **49** |
| Korunan prefix komut yüzeyi | **50** (43 üst düzey + 7 alt komut) |
| Yeni regresyon testi | **14** |
| Tam paket | **173 passed, 7 skipped, 0 failed** |

## 3. Değişen dosyalar

| Dosya | Değişiklik |
|---|---|
| `Commands/fun.py` | 35 kök slash komutu + `/rage` grubu (ver, listele, sil, ayarla); `build_fun_embed` fabrikası; `guild_only` (rage alt komutları, trivia) |
| `Commands/nsfw.py` | `/nsfw` grubu (nsfw=True) + bdsm/hentai/feet/rule34 alt komutları; `build_nsfw_embed`; hepsi ephemeral |
| `Commands/utils.py` | `/ping`, `/owners`, `/banner`, `/avatar`, `/about`, `/userinfo`; `build_utils_embed`; `guild_only` (banner/avatar/userinfo) |
| `tests/test_slash_eglence.py` | 14 test: parite, açıklama, defer, embed, yetki, guild_only/nsfw, çakışma, davranış smoke |
| `docs/slash-migration/PLAN.md` | F1 satır 11–60 işaretlendi (50 satır) |
| `docs/slash-migration/F1-eglence-raporu.md` | Bu rapor |

## 4. Doğrulama kanıtı

- [x] `python -m pytest -q` → `173 passed, 7 skipped` (başlangıç: 159 passed)
- [x] `python -m pytest tests/test_slash_eglence.py -q` → `14 passed`
- [x] Ağaç introspection (`commands.Bot` + `load_extension`, ağ yok): 43 kök, 51 düğüm, ad çakışması 0
- [x] Defer: 49/49 callback'in ilk çalıştırılabilir satırı `interaction.response.defer(...)`
- [x] Seçenek açıklaması: tüm seçeneklerde `app_commands.describe` dolu (boş 0)
- [x] `py_compile` üç dosyada temiz
- [ ] Canlı Discord smoke — token/deploy yasağı nedeniyle yapılmadı; deploy sonrası `f.sync` + tek tur elle doğrulama gerekir

Yeniden üretim:

```bash
python -m pytest tests/test_slash_eglence.py -q
python -m pytest -q
```

## 5. Riskler ve sapmalar

| # | Konu | Etki | Durum |
|---|---|---|---|
| 1 | PLAN §5.1 hibrit komut öngörüyor; kart talimatı ayrı `app_commands` kaydı istiyor | İki kayıt (prefix + slash) aynı davranışı paylaşmıyor; bakım maliyeti P2-5 olarak sürüyor | Kabul edildi — kullanıcı talimatı öncelikli; PLAN.md başına not düşüldü |
| 2 | `/rage` grubunda `ver` ayrı alt komut; prefix tarafında grubun kendisi | Düğüm sayısı 50 → 51 | Belgelenmiş sapma |
| 3 | `core/checks.py` `kumiho_app_check` yetki anahtarı olarak yaprak adı kullanıyor (denetim P1-4) | `/rage sil` gibi adlar başka gruplarla çakışabilir; şu an çakışma yok | Bu dilimde değiştirilmedi (core dosyası kapsam dışı) |
| 4 | Açılışta `tree.sync()` yok (denetim P0-2), `tree.on_error` yok (P0-1/P1-5) | Yeni slash komutlar `f.sync` çalıştırılana kadar görünmez; yetki reddi sessiz kalabilir | Kapsam dışı — main.py işi; kart yorumunda izlenecek |
| 5 | NSFW yanıtları ephemeral | Kanal geçmişinde troll yanıt birikmez; kullanıcı yalnız kendisi görür | Bilinçli karar |

## 6. Karar gerekenler

- **Canlı smoke:** deploy sonrası 51 slash düğümü için tek tur `f.sync` + örnek komut çalıştırma kimde? (Öneri: bot-deploy kartı.)
- **Prefix emekliliği:** F6 kapısı; bu rapor prefix'i koruyor.

## 7. Sonraki faz

- F2 (`economy.py`, `leveling.py`) — aynı desen: `app_commands` + `build_*_embed` + defer + test.
