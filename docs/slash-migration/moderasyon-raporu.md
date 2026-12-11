# SLASH RAPORU — Moderasyon dilimi — 2026-12-11

## 1. Özet

- **Dilim:** `Commands/administration/moderation.py` (PLAN §4.2 satır 119–140, 22 düğüm)
- **Durum:** TAMAM (yerel doğrulama; canlı Discord smoke yok — token/guild erişimi bu kartın kapsamı dışında)
- **Dal:** `night/slash-moderasyon` (push/deploy yapılmadı)
- **Kapsam dışı:** `Commands/moderation.py` bu repoda **yok**; kart metnindeki bu yol için yapılacak iş kalmadı. `automod.py` ve `permissions.py` ayrı dilim kartlarının konusudur.

## 2. Sayılar

| Ölçüm | Değer |
|---|---:|
| Kapsamdaki düğüm | 22 |
| Hibrit (`commands.hybrid_command`) | 22 |
| Prefix-only kalan | 0 |
| Slash ağacına kayıtlı yeni komut | 22 |
| Yeni regresyon testi | 28 |
| Tam test paketi | **187 passed, 7 skipped, 0 failed** |

## 3. Değişen dosyalar

| Dosya | Değişiklik |
|---|---|
| `Commands/administration/moderation.py` | 22 komut `commands.hybrid_command`'e taşındı; Türkçe `description` + `@app_commands.describe`; ilk satırda `ctx.defer(ephemeral=True)`; yanıtlar `core.embed` fabrikalarına (palet §3.3) çekildi; `slowmode` için autocomplete; panel/onay/modal görünümleri korundu |
| `core/embed.py` | Slice-standardı fabrikalar: `standard_embed`, `success_embed`, `error_embed`, `usage_embed`, `bot_thumbnail` (ticket/form dilimiyle **birebir aynı** içerik — merge'te çakışma üretmez) |
| `main.py` | `KumihoBot.setup_hook` içine `tree.sync()` bloğu (hibrit komutlar Discord'da görünsün) |
| `tests/test_slash_moderation.py` | Yeni regresyon paketi (28 test): runtime kayıt, defer sırası/ephemeral, embed standardı, palet sabitleri, `tree.sync`, sahte ctx ile handler çalıştırma |
| `tests/test_warns_panel_modlog_alias.py` | `make_ctx` yardımcısına `ctx.defer = AsyncMock()` eklendi (handler'lar artık ilk satırda defer ediyor; iddialar değişmedi) |
| `docs/slash-migration/PLAN.md` | §4.2 moderasyon checklist'i 220/220 ☑ + dilim notu |

## 4. Uygulanan sözleşme (S1–S10)

- **S1 Kayıt:** 22/22 komut `commands.hybrid_command`; adlar korundu (`kick`, `ban`, …, `modpanel`). `create_channel`/`delete_channel` gibi alt çizgili adlar Discord ad kuralına uygun.
- **S2 Açıklama:** Her komutta Türkçe `description` (12–60 karakter) ve her parametrede `@app_commands.describe` metni; docstring'ler `**Kullanım:** \`{prefix}…\` • \`/…\`` biçiminde.
- **S3 Defer:** 22 handler'ın tamamında ilk çalıştırılabilir satır `await ctx.defer(ephemeral=True)`. Prefix yolunda `Context.defer` no-op'tur (discord.py 2.7.1 kaynağı doğrulandı), davranış değişmez.
- **S4 Yetki/autocomplete:** `@kumiho_check("owner")` ve `@commands.bot_has_permissions(...)` korundu; `slowmode.seconds` autocomplete (`off`, `5`, `10`, `30`, `60`, `300` — `night/slash-plan` §6.3 autocomplete gereksinimi).
- **S5 Seçenek sözleşmesi:** `*args`, `Greedy`, özel converter yok; tüm parametreler Discord tiplerine uygun (`discord.Member`, `discord.TextChannel`, `discord.VoiceChannel`, `int`, `str`).
- **S6 Yanıt modeli:** `ctx.send` (etkileşimde followup'a yönlenir); ephemeral matrisi §3.5'e uygun (hata/onay/panel/kişisel veri → ephemeral).
- **S7 Embed:** Tüm handler yanıtları `core.embed` fabrikalarından; footer `Kumiho • /<komut>`, timestamp otomatik, bot avatarı thumbnail. Renkler tek kaynak: modül düzeyinde beş palet sabiti (`#2ECC71`, `#E74C3C`, `#E67E22`, `#5865F2`, `#95A5A6`).
- **S8 Prefix parite:** Adlar ve alias'lar korundu: `slowmode` → `yavasmod`, `slow`; `warns` → `warnlist`; `modlogs` → `history`, `modlog`; `modpanel` → `mod_panel`. Panel buton/modal/onay akışı ve `ModConfirmView._execute` çağrı imzaları değişmedi (`cog.purge(ctx, amount)`, `cog.softban(ctx, member, days=…, reason=…)`).
- **S9 Test:** `tests/test_slash_moderation.py` — 28 test; tam paket 187 passed.
- **S10 Kayıt:** PLAN §4.2 satır 119–140 işaretlendi; bu rapor eklendi.

## 5. Doğrulama kanıtı

- [x] `python -m pytest -q` → **187 passed, 7 skipped, 119 subtests passed, 0 failed**
- [x] `python -m unittest tests.test_slash_moderation` → **28 test OK**
- [x] Runtime kayıt (gerçek `commands.Bot`): `/kick, /ban, /unban, /softban, /timeout, /untimeout, /purge, /slowmode, /warn, /warns, /clearwarn, /vmute, /vunmute, /vdeafen, /vundeafen, /vdisconnect, /vmove, /create_channel, /delete_channel, /nuke, /modlogs, /modpanel` — 22 komut, tüm açıklama ve parametre açıklamaları dolu
- [x] `rg "@commands\.(command|group)\(" Commands/administration/moderation.py` → **eşleşme yok**
- [x] AST: 22/22 handler'da `defer` ilk yanıttan önce ve `ephemeral=True`
- [x] AST: 22/22 handler `core.embed` fabrikalarından en az birini kullanıyor; handler içinde `discord.Embed(` yok
- [x] `main.py` `setup_hook` içinde `tree.sync()` çağrısı var (AST testi)
- [ ] Canlı slash smoke (Discord'a bağlanma + guild) — **yapılmadı**, kart kapsamı dışı (token yok, push/deploy yasak)
- [ ] Global slash yayılım süresi gözlemi — canlı smoke ile birlikte yapılmalı

## 6. Riskler ve sapmalar

| # | Konu | Etki | Durum |
|---|---|---|---|
| 1 | `Commands/moderation.py` repoda yok | Kart metnindeki dosya kapsamı daraldı | Raporlandı; yapılacak iş yok |
| 2 | Canlı smoke yapılamadı | Slash yanıtlarının gerçek Discord'da görünümü doğrulanmadı | Deploy/guild erişimi olan kartta yapılmalı |
| 3 | `nuke`/`delete_channel` kanal silme sırası | Kanal silindikten sonra followup 404 verebilir | Yanıt silme öncesine alındı (kanal silinmeden `ctx.send`), ardından silme işlemi |
| 4 | Panel onay akışı + defer | `_panel_ctx` ile üretilen ctx prefix ctx'idir; `defer` no-op | Davranış öncekiyle aynı; panel testleri yeşil |
| 5 | Eski test yardımcısı | `make_ctx` defer içermiyordu | `ctx.defer = AsyncMock()` eklendi; iddialar zayıflatılmadı |
| 6 | `core/embed.py` iki dalda | ticket/form dilimi de aynı fabrikaları ekliyor | İçerik birebir aynı alındı; merge'te çakışma beklenmiyor |

## 7. Karar gerekenler

- Canlı smoke ve `tree.sync` doğrulaması için staging token + test guild'i olan bir karta ihtiyaç var.
- `modpanel` dışındaki yıkıcı komutlar (`kick`, `ban`, `nuke`, `purge`, `delete_channel`, `softban`) şu anda doğrudan çalışıyor; panelde onay var, slash'te yok. PLAN §3.5 "onay isteği" satırı yıkıcı işlemler için ephemeral onay öneriyor — bu kartta davranış değiştirilmedi (plan §0.3: geçiş sırasında davranış korunur). İstenirse ayrı kart açılmalı.

## 8. Sonraki adım

- `permissions.py` + `automod.py` dilimleri (F3'ün kalanı) ayrı kartlarda.
- Tüm dilimler birleştikten sonra `tests/test_slash_contract.py` / `test_slash_tree.py` (F0 iş paketi) ve canlı smoke matrisi.
