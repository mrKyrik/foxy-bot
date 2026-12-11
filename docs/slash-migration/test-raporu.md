# Slash Komut Test Raporu (Bağımsız Test Ajanı)

- **Tarih:** 2026-12-11 15:41 (TSS, UTC+03)
- **Dal / commit:** `night/slash-test` @ `f036a0e`
- **Worktree:** `.worktrees/t_0563a0cd`
- **Kart:** t_0563a0cd — SLASH TEST (kod yazmayan bağımsız ajan)
- **Kural:** Bu turda **hiçbir üretim kodu değiştirilmedi**; yalnızca bu rapor yazıldı. Push / deploy / SSH kullanılmadı.

## 1. Kapsam ve yöntem

Kapsam, `night/slash-*` dallarının işaret ettiği kod tabanındaki tüm Discord slash (application) komutlarıdır. İnceleme üç katmanda yapıldı:

1. **Çalışan ağaç (runtime introspection):** Bot Discord'a bağlanmadan (`commands.Bot` + `load_extension`) yüklendi, `bot.tree` düğümleri ve parametreleri döküldü. 26 eklenti yüklendi; yalnızca `Commands.leveling` çevrimdışı koşumda yüklenemedi (nedeni: harness'ta `bot.db.init()` çağrılmadığı için bağlantı havuzu `None`; üretimde `main()` önce `bot.db.init()` yapıyor — `main.py:823`, gerçek kusur değil, harness sınırı). `leveling` modülünde zaten slash komut yok.
2. **Statik AST denetimi:** Her app komutunun dekoratörleri, ilk ifadesi, `defer`/`Embed` kullanımı ve parametre açıklamaları denetlendi.
3. **Regresyon:** `python -m pytest -q` (tam paket) ve slash/UX odaklı alt küme.

> **Sınır:** Discord API'sine canlı bağlantı (token yok; kart push/deploy/SSH'i yasaklıyor) kurulmadığından `tree.sync` sonucu ve Discord tarafındaki görünürlük **canlı doğrulanamadı**. Bu rapordaki sync bulguları kod yolu analizidir; canlı doğrulama ayrı bir deploy/kabul adımı gerektirir.

## 2. Özet

| Ölçüm | Sonuç |
|---|---|
| Slash kaydı (ağaç düğümü) | **13** (7 üst düzey + 6 alt komut) |
| Bunların içinde gerçek komut / grup | **11 komut + 2 grup** (`yetki`, `panel-yetki`) |
| Hybrid (prefix + slash) komut | **0** |
| Yalnız prefix olan üst düzey komut | **122** (toplam 214 komut yolu) |
| İsim çakışması | **Yok** (0 tekrar, 0 slash↔prefix çakışması) |
| Geçersiz ad / açıklama | **Yok** (adlar `^[-_\w]{1,32}$`, en uzun açıklama 64 karakter) |
| Otomatik `tree.sync` | **Yok** (yalnız manuel `f.sync`) |
| defer (ilk satır) | **0 / 11** komutta |
| Embed | **7 / 11** komutta |
| Parametre açıklaması | **0 / 22** parametrede (hepsi `…`) |
| pytest | **159 passed, 7 skipped, 0 failed** (14,4 sn) |

**Genel kanaat:** Kayıtların kendisi ve ad/açıklama metinleri sağlıklı; kırıklar kayıt katmanında değil, **çalışma zamanı davranışında**: yetki dekoratörü slash'ta etkisiz, hata yakalayıcı ölü kod, otomatik sync yok ve hiçbir komut defer etmiyor.

## 3. Komut bazlı kontrol listesi

Lejant: ✓ uygun · ✗ eksik/hatalı · — uygulanamaz

| # | Kayıt yolu | Slash kaydı | Açıklama (TR, açık) | Embed | defer ilk satır | Yetki | Param açıklaması |
|---|---|---|---|---|---|---|---|
| 1 | `/form_olustur` | ✓ | ✓ "Yeni bir özel form oluşturur" | ✗ düz metin | ✗ (`sorular = [...]`) | ~ runtime owner ✓ / Discord `default_permissions` ✗ | ✗ |
| 2 | `/form_sil` | ✓ | ✓ "Bir formu veritabanından siler" | ✗ düz metin | ✗ (DB `fetchone`) | ~ runtime owner ✓ / `default_permissions` ✗ | ✗ |
| 3 | `/form_mesaji_gonder` | ✓ | ✓ "Kullanıcıların formu doldurması için butonu veya menüyü gönderir" | ✓ | ✗ (DB `fetchone`) | ~ runtime owner ✓ / `default_permissions` ✗ | ✗ |
| 4 | `/yetki` (grup) | ✓ | ✓ "Komut yetkilerini yönetin" | — | — | alt komutlarda admin | — |
| 5 | `/yetki ekle` | ✓ | ✓ "Bir komutu kullanabilmesi için belirli bir role yetki verir" | ✗ düz metin | ✗ (DB `fetchone`) | administrator ✓ / owner+DB kontrolü ✗ (no-op) | ✗ |
| 6 | `/yetki kaldir` | ✓ | ✓ "Bir komutun yetkisini belirli bir rolden alır" | ✗ düz metin | ✗ (DB `fetchone`) | administrator ✓ / owner+DB kontrolü ✗ | ✗ |
| 7 | `/yetki listele` | ✓ | ✓ "Sunucudaki özelleştirilmiş komut yetkilerini listeler" | ✓ | ✗ (DB `fetchall`) | administrator ✓ / owner+DB kontrolü ✗ | — |
| 8 | `/komut-kapat` | ✓ | ✓ "Belirtilen komutu sunucu genelinde kapatır." | ✓ | ✗ (DB `execute`) | administrator ✓ / owner+DB kontrolü ✗ | ✗ |
| 9 | `/komut-ac` | ✓ | ✓ "Kapatılmış bir komutu sunucu genelinde tekrar aktif eder." | ✓ | ✗ (DB `execute`) | administrator ✓ / owner+DB kontrolü ✗ | ✗ |
| 10 | `/panel-yetki` (grup) | ✓ | ✓ "Web paneli erişim yetkilerini yönetin" | — | — | alt komutlarda admin | — |
| 11 | `/panel-yetki ekle` | ✓ | ✓ "Belirli bir role veya üyeye web panel yetkisi tanımlar." | ✓ | ✗ | administrator ✓ / owner+DB kontrolü ✗ | ✗ |
| 12 | `/panel-yetki sil` | ✓ | ✓ "Belirli bir rolün veya üyenin web panel yetkisini kaldırır." | ✓ | ✗ | administrator ✓ / owner+DB kontrolü ✗ | ✗ |
| 13 | `/panel-yetki listele` | ✓ | ✓ "Web panel yetkisi olan kişi ve rolleri listeler." | ✓ | ✗ | administrator ✓ / owner+DB kontrolü ✗ | — |

Yetki sütunundaki "~", komutun Discord arayüzünde herkese göründüğü ama çalışma anında `kumiho_app_check("owner")` ile reddedildiği anlamına gelir (bkz. K-04: ret mesajı kullanıcıya ulaşmıyor).

## 4. Kırık listesi (düzeltme yapılmadı — kod ajanlarına kart olarak dönmeli)

### K-01 — YÜKSEK: Otomatik slash senkronizasyonu yok
- **Kanıt:** `main.py:535-625` (`on_ready`) içinde `tree.sync` çağrısı yok. Repodaki tek çağrı `Commands/owner.py:200` (`f.sync`, yalnız o sunucuya `copy_global_to` + `sync(guild=...)`).
- **Etki:** Bot her açılışta komutları Discord'a senkronize etmiyor. Yeni/değişen/eklenen bir slash komutu, sahibi elle `f.sync` çalıştırana kadar Discord'da görünmez; farklı sunucularda farklı (eski) komut setleri kalır.
- **Öneri:** `setup_hook` veya ilk `on_ready` içinde `await bot.tree.sync()` (global) çağrısı; guild-scoped sync tercih edilecekse tüm sunucular için döngü ve yapılandırma anahtarı.

### K-02 — YÜKSEK: `f.sync` yetkisiz kullanıma açık
- **Kanıt:** `Commands/owner.py:194` — `@commands.command(name="sync")`, üzerinde `@commands.is_owner()` / `kumiho_check` yok.
- **Etki:** Sunucudaki herhangi bir üye `f.sync` çalıştırıp Discord komut senkronizasyonunu tetikleyebilir (rate-limit / komut görünürlüğü üzerinde kontrolsüz etki).
- **Öneri:** `@commands.is_owner()` veya `@kumiho_check("owner")` eklenmesi; mümkünse sync yalnız sahip DM/ konsol yolundan.

### K-03 — YÜKSEK: Slash komutlarında yetki dekoratörü etkisiz (no-op)
- **Kanıt:** `Commands/administration/permissions.py:25,60,86,114,135,158,182,196` — app komutlarında `@kumiho_check("owner")` kullanılmış. `kumiho_check` `commands.check` üretir (`core/checks.py:100-109`); `discord.app_commands.Command` ise yalnız `__discord_app_commands_checks__` okur (`discord/app_commands/commands.py`, `Command.__init__` → `self.checks = getattr(callback, '__discord_app_commands_checks__', [])`). `commands.check`'ın yazdığı `__commands_checks__` slash tarafında hiç okunmaz.
- **Etki:** `/yetki *`, `/komut-kapat`, `/komut-ac`, `/panel-yetki *` için amaçlanan sahip (owner) kontrolü ve `command_permissions` tablosuna dayalı DB yetkilendirmesi **slash üzerinden çalışmıyor**. Geriye yalnız Discord'un `default_permissions(administrator=True)` kapısı kalıyor; `command_permissions.is_enabled=0` ile kapatılan bir komut slash'ta kapanmıyor.
- **Öneri:** Bu 8 komutta `@kumiho_check(...)` → `@kumiho_app_check(...)` olarak değiştirilmeli (forms.py'deki doğru desen: `Commands/forms.py:659,754,772`).

### K-04 — YÜKSEK: `on_app_command_error` ölü kod; slash hataları kullanıcıya dönmüyor
- **Kanıt:** `main.py:751-763` — `@bot.event async def on_app_command_error(...)`. discord.py 2.7.1'de `Bot` üzerinde böyle bir event/hook yok (`hasattr(commands.Bot, "on_app_command_error") == False`); slash hataları `CommandTree.on_error` üzerinden yürür ve varsayılan uygulama yalnızca loglar (`discord/app_commands/tree.py:1133` ve `CommandTree.on_error` docstring'i).
- **Etki:** `kumiho_app_check` bir `CommandNotAllowed`/`CommandDisabled` (`CheckFailure`) fırlattığında kullanıcıya "yetkiniz yok" mesajı gitmiyor; Discord "Uygulama yanıt vermedi" gösteriyor. Bu, K-06 ile birleşince forms komutlarının yetkisiz kullanımını sessiz hataya çeviriyor.
- **Öneri:** `@bot.tree.error` (veya `bot.tree.on_error = handler`) kullanılması; handler'da `CheckFailure` için `ephemeral` yanıt.

### K-05 — ORTA: Hiçbir slash komutunda `defer` yok
- **Kanıt:** 11/11 komutun ilk ifadesi `defer` değil; tümü önce DB/`fetchone`/`execute` yapıp sonra `interaction.response.send_message` çağırıyor. Örnek: `Commands/forms.py:665-737` (`/form_olustur`: 3 ayrı DB yazımı + 11 parametre), `permissions.py:26-57`, `115-131`.
- **Etki:** Oracle çağrıları 3 saniyeyi aştığında interaction token'ı dolar; kullanıcı "Uygulama yanıt vermedi" görür, yazma işlemi tamamlanmış olsa bile geri bildirim kaybolur.
- **Öneri:** DB'ye dokunan tüm slash callback'lerinde ilk satır `await interaction.response.defer(ephemeral=True)`; sonuçlar `interaction.followup.send(...)` ile. (Modal açan yollar istisna.)

### K-06 — ORTA: `/form_*` komutlarında Discord tarafı yetki görünürlüğü yok
- **Kanıt:** `Commands/forms.py:658,753,771` — `@app_commands.default_permissions(...)` veya `guild_only` yok; yalnız runtime `@kumiho_app_check("owner")` var.
- **Etki:** Komutlar tüm üyelere görünür; kullanıcı çalıştırınca K-04 nedeniyle sessiz başarısızlık yaşar. Ayrıca `default_permissions` yokluğu, sunucu yöneticilerinin kanal/rol bazlı görünürlük ayarı yapmasını zorlaştırır.
- **Öneri:** Form yönetimi komutlarına `@app_commands.default_permissions(administrator=True)` (veya ürün kararına uygun rol) eklenmesi.

### K-07 — ORTA: Parametre açıklamaları boş (`…`)
- **Kanıt:** 9 komutta toplam 22 parametrenin tamamı `@app_commands.describe` içermiyor; Discord'da açıklama yerine `…` görünüyor. En kritik: `/form_olustur` 11 parametre (`form_id, baslik, form_turu, soru_1..5, hedef_kanal, hedef_roller, yayin_kanali`), `/yetki ekle|kaldir` (`komut_adi, rol`), `/panel-yetki ekle` (`hedef, seviye`).
- **Etki:** Özellikle çok parametreli form komutunda kullanıcı hangi alana ne yazacağını bilemiyor; `hedef_roller` "virgülle rol ID" gibi kurallar yalnız hata mesajında ortaya çıkıyor.
- **Öneri:** Her parametreye `@app_commands.describe(...)`; `form_turu` için mevcut `choices` korunmalı, `hedef_roller` açıklamasına biçim örneği eklenmeli.

### K-08 — DÜŞÜK: Embed kullanımı tutarsız
- **Kanıt:** Embed var: `/form_mesaji_gonder`, `/yetki listele`, `/komut-kapat`, `/komut-ac`, `/panel-yetki ekle|sil|listele`. Düz metin: `/form_olustur`, `/form_sil`, `/yetki ekle`, `/yetki kaldir` (`forms.py:738`, `forms.py:769`, `permissions.py:56`, `permissions.py:82`).
- **Etki:** Aynı komut ailesinde görsel dil farklı; başarı/hata geri bildirimi zayıf.
- **Öneri:** `core/embed.EmbedBuilder` ile standart başarı/hata embed'i (mevcut proje deseni).

### K-09 — DÜŞÜK: Adlandırma tutarsızlığı (çakışma değil)
- **Kanıt:** `form_olustur` (snake_case) ile `komut-kapat` / `panel-yetki` (kebab-case) aynı ağaçta. Discord kurallarına uygun (`^[-_\w]{1,32}$`, küçük harf), çakışma yok.
- **Etki:** Kullanıcı deneyimi ve dokümantasyon tutarlılığı.
- **Öneri:** Tek bir stil (öneri: mevcut Türkçe kebab-case) belirlenip yeni komutlarda uygulanması; mevcut adlar geriye dönük uyumluluk için değiştirilmemeli.

### K-10 — BİLGİ: Slash kapsamı dar; `night/slash-*` dalları ayrı bir migration içermiyor
- **Kanıt:** 11 slash komutu yalnızca `forms.py` ve `administration/permissions.py` içinde. `moderation`, `economy`, `leveling`, `fun`, `private_voice`, `tickets`, `suggestions`, `automod`, `giveaways`, `forums` modüllerinde **0** slash/hybrid komut. `night/slash-audit`, `-eglence`, `-ekonomi`, `-leveling`, `-moderasyon`, `-ozel-ses`, `-plan`, `-ticket-form`, `-test` dallarının tamamı aynı commit'i (`f036a0e`) gösteriyor; slash'a özgü ayrı commit yok.
- **Etki:** "Slash geçişi" fiilen yapılmamış; mevcut app komutları eski (form/yetki) komutlar. Prefix komutlarının slash karşılığı yok (0 hybrid, 122 üst düzey prefix).
- **Öneri:** Kapsam kararı ürün tarafında netleşmeli: ya slash politikası terk edilip mevcut app komutları kaldırılmalı (`.agents/AGENTS.md` "slash kullanılmayacak" diyorsa), ya da modül modül hybrid'e geçiş planlanmalı. İki politika aynı anda kodda duruyor.

### K-11 — DÜŞÜK: `guild_only` hiçbir komutta yok
- **Kanıt:** 13/13 düğümde `guild_only=False`; komutlar `interaction.guild` / `interaction.guild_id` kullanıyor (`permissions.py:37,72,151,169,179,193`; `forms.py:679,760,777`).
- **Etki:** DM bağlamında `interaction.guild` `None` olursa `AttributeError` riski (Discord varsayılan bağlamları ağırlıklı sunucu olsa da savunma yok).
- **Öneri:** Sunucuya bağlı komutlarda `@app_commands.guild_only()`.

## 5. `tree.sync` ve isim çakışması kontrolü

- **Sync yolu:** Yalnız `Commands/owner.py:195-205` — `f.sync` prefix komutu: `copy_global_to(guild=ctx.guild)` + `tree.sync(guild=ctx.guild)`. Global sync yok, açılışta otomatik sync yok (K-01), yetki kontrolü yok (K-02).
- **Kod yolu sağlığı:** `copy_global_to` + `guild=` sync çağrısı discord.py 2.7.1 API'siyle uyumlu; guild bağlamı dışında çağrılırsa `ctx.guild=None` nedeniyle yakalanan istisnaya düşer ve "Senkronizasyon hatası" mesajı döner.
- **Canlı doğrulama:** Yapılamadı (token yok; push/deploy/SSH yasak). `tree.sync`in Discord tarafında kaç komut döndürdüğü deploy sonrası `f.sync` çıktısıyla teyit edilmeli.
- **İsim çakışması:** **Yok.**
  - Ağaçta `(parent, name)` tekrarları: 0.
  - Üst düzey slash adı ile prefix komut adı kesişimi: 0 (iki ayrı isim alanı olsa da karışıklık yok).
  - Ad biçimi: 13/13 geçerli (`^[-_\w]{1,32}$`, küçük harf).
  - Açıklama uzunluğu: en uzun 64 karakter (Discord limiti 100), boş açıklama yok.
  - Parametre adları: 22/22 geçerli; parametre **açıklamaları** boş (K-07).

## 6. pytest regresyon sonuçları

```
$ python -m pytest -q
159 passed, 7 skipped, 735 warnings, 9 subtests passed in 14.44s
```

- **Kırık test yok (0 failed).**
- **7 skip:** Oracle wallet bulunmadığı için canlı DB testleri atlandı (`core/wallet/tnsnames.ora` yok → `DPY-4026`). Bu testler CI'da wallet/DB ile ayrıca koşmalı.
- **Slash/UX odaklı alt küme:** `tests/test_moderation_defer_order.py`, `tests/test_discord_ux.py`, `tests/test_command_docstrings.py` → **13 passed**.
- **Kapsam boşluğu (test eksiği, kod kusuru değil):** Mevcut testler slash yetkilendirmesini, `tree.sync` çağrısını ve `on_app_command_error` yolunu kapsamıyor. K-03/K-04 bu yüzden regresyonda görünmüyor. Öneri: `tests/test_slash_permissions.py` (app komut dekoratörlerinin `kumiho_app_check` olduğunu ve `__discord_app_commands_checks__` ürettiğini doğrulayan statik test) + sync çağrısı için kod yolu testi.

## 7. Düzeltme kartları için önerilen sıra

1. **K-04** (hata yakalayıcı) — kullanıcıya dönen sessiz hataları kapatır, diğer bulguların etkisini görünür kılar.
2. **K-03** (yetki dekoratörü) — güvenlik açığı; `kumiho_check` → `kumiho_app_check`.
3. **K-01 + K-02** (sync) — komutların gerçekten görünmesi ve sync'in kötüye kullanılmaması.
4. **K-05** (defer) — DB gecikmesinde kullanıcı deneyimi.
5. **K-06 + K-07 + K-08** (görünürlük/parametre/embed) — UX tutarlılığı.
6. **K-10** — ürün kararı: slash politikası mı, prefix politikası mı?

## 8. Yeniden üretim

```bash
# Ağaç dökümü (Discord'a bağlanmadan)
python slash_introspect.py "<worktree-native-yolu>" > slash_tree.json

# Statik denetim
python slash_audit3.py "<worktree-native-yolu>" > slash_audit.json

# Regresyon
python -m pytest -q
python -m pytest -q -rs        # skip nedenleriyle
```

> Not: `slash_introspect.py` harness'ta `bot.db.init()` çağırmadığı için `Commands.leveling` yüklenemez; üretim sırası `main.py:823` (`bot.db.init()` → `load_cogs`) olduğundan bu bir üretim hatası değildir.
