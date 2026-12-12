# Slash Komut Denetim Raporu (Bağımsız Denetim)

- **Tarih:** 2026-12-11 15:5x (UTC+03)
- **Dal / Dayanak:** `night/slash-audit` @ `f036a0e` (worktree `t_be62b373`)
- **Kapsam:** `Commands/**` altındaki tüm slash (`app_commands`) tanımları + bunların prefix karşılıkları, `core/checks.py` yetki katmanı, `main.py` sync/hata yolları
- **Yöntem:** Salt-okunur kaynak incelemesi (AST taraması + elle okuma), `discord.py 2.7.1` kaynak doğrulaması. **Hiçbir üretim kodu değiştirilmedi.**
- **Tekrar üretim:** `python docs/slash-migration/supervisor_check.py --repo .` (bkz. `SUPERVISOR.md`)

## 0. Envanter (ölçülen)

| Metrik | Değer | Not |
|---|---|---|
| `Commands/` Python dosyası | 20 | 2 dosyada slash var: `administration/permissions.py`, `forms.py` |
| Slash üst düzey komut | 11 | 5 tek komut + 2 grup altında 6 alt komut |
| Slash grup | 2 | `/yetki`, `/panel-yetki` |
| Prefix üst düzey komut | 109 | `@commands.command` |
| Prefix grup | 13 | `db`, `log`, `automod`, `perk`, `farm`, `form`, `forum`, `rage`, `giveaway`, `level`, `nsfw`, `suggest`, `ticket` |
| Prefix alt komut | 41 | Grup altı toplam **150** prefix komut yüzeyi |
| `app_commands.describe` kullanımı | **0** | 11/11 slash komutta parametre açıklaması yok |
| Slash testi | **0** | `tests/` içinde `app_commands` referansı yok |

Slash yüzeyi tam listesi:

| Komut | Dosya:satır | Yetki (kodda amaçlanan) |
|---|---|---|
| `/yetki ekle` | `Commands/administration/permissions.py:23` | owner |
| `/yetki kaldir` | `permissions.py:58` | owner |
| `/yetki listele` | `permissions.py:84` | owner |
| `/komut-kapat` | `permissions.py:112` | owner |
| `/komut-ac` | `permissions.py:133` | owner |
| `/panel-yetki ekle` | `permissions.py:156` | owner |
| `/panel-yetki sil` | `permissions.py:180` | owner |
| `/panel-yetki listele` | `permissions.py:194` | owner |
| `/form_olustur` | `Commands/forms.py:665` | owner (`kumiho_app_check`) |
| `/form_sil` | `forms.py:756` | owner (`kumiho_app_check`) |
| `/form_mesaji_gonder` | `forms.py:774` | owner (`kumiho_app_check`) |

## 1. Öncelik özeti

| Öncelik | Adet | Konu |
|---|---|---|
| **P0** | 2 | Slash yetki kontrolleri hiç çalışmıyor; açılışta `tree.sync()` yok |
| **P1** | 5 | 3 sn/defer riski, `guild_only` yok, parametre açıklaması yok, izin anahtarı çakışması, genel hata yanıtsız |
| **P2** | 7 | Embed/ephemeral tutarsızlığı, isim/docstring, grup izinleri, çift bakım, test/cooldown/l10n eksikleri |

Açık maddeler (supervisor bu listeyi ilerleme göstergesi olarak okur):

- [ ] P0-1 Slash komutlarda `@kumiho_check` (prefix check) kullanımı — yetki kontrolü sessizce devre dışı
- [ ] P0-2 Açılışta `tree.sync()` yok — slash komutlar yalnız elle `f.sync` ile yayınlanıyor
- [ ] P1-1 11/11 slash komutta `defer` yok; `/form_mesaji_gonder` yanıtı 3 sn'yi aşabilir
- [ ] P1-2 Hiçbir slash komutta `guild_only` yok — DM'de hatalı davranış
- [ ] P1-3 `app_commands.describe` 0/11 — parametre açıklamaları eksik
- [ ] P1-4 İzin anahtarı `interaction.command.name` (leaf) — `/yetki ekle` ile `/panel-yetki ekle` çakışır
- [ ] P1-5 `on_app_command_error` genel hatada kullanıcıya yanıt vermiyor
- [ ] P2-1 Yanıt biçimi (embed/düz metin) tutarsız
- [ ] P2-2 `ephemeral` kullanımı tutarsız (yönetici mutasyonları public)
- [ ] P2-3 İsimlendirme (hyphen/underscore) ve slash docstringleri yanlış (`{prefix}` yazıyor)
- [ ] P2-4 Grup düzeyinde `default_permissions` yok
- [ ] P2-5 Prefix/slash çift bakım riski (150 prefix yüzeyi, forms oluşturma mantığı iki yerde)
- [ ] P2-6 Slash komutlar için regresyon testi yok
- [ ] P2-7 Slash komutlarda cooldown/rate-limit yok
- [ ] P2-8 Yerelleştirme (locale) yok; choices TR/EN karışık

---

## 2. P0 — Kritik

### P0-1. Slash komutlarda yetki kontrolü hiç çalışmıyor (ölü dekoratör)

**Kanıt:** `Commands/administration/permissions.py` içindeki 8 slash komutun tamamı `@kumiho_check("owner")` ile işaretli (`:25, :60, :86, :114, :135, :158, :182, :196`). Ancak:

- `core/checks.py:100-109` `kumiho_check`, `commands.check(predicate)` kullanır ve fonksiyona `__commands_checks__` alanı yazar (prefix komut mekanizması).
- `discord.py 2.7.1` `app_commands.Command.__init__` yalnız `__discord_app_commands_checks__` alanını okur (`discord/app_commands/commands.py`); `__commands_checks__` **hiç okunmaz**.
- Sonuç: slash çağrılarında `evaluate_kumiho_permissions` **çalışmaz**. `command_permissions` tablosundaki `is_enabled=0` ve rol atamaları slash komutlara uygulanmaz; `/komut-kapat` ile bir slash komutu kapatmak da etkisiz kalır (kapatma kaydı yazılır, kontrol edilmez).
- `permissions.py:2` `kumiho_app_check` import edilmiş ama kullanılmamış (flake8: `F401`). Yani doğru dekoratör bilinçli olarak eklenmiş, uygulanmamış.
- Geriye kalan tek koruma `@app_commands.default_permissions(administrator=True)`: bu bir **varsayılan**dur; sunucu yöneticisi Sunucu Ayarları → Entegrasyonlar üzerinden bu izni değiştirebilir. Bot tarafında ikinci bir kapı yok.

**Etki:** Yetki yönetimi slash tarafında kozmetik. `/yetki ekle` ile verilen roller slash'ta çalışmaz; panelden kapatılan komut slash'ta çalışmaya devam eder; sahibi olmayan yöneticiler tüm yetki komutlarını kullanabilir.

**Öneri:** 8 dekoratörü `@kumiho_app_check("owner")` yap; `kumiho_app_check` içinde `cmd_name` için `interaction.command.qualified_name` kullan (bkz. P1-4). Regresyon testi: sahte `Interaction` ile `CommandDisabled`/`CommandNotAllowed` fırlatıldığını doğrula.

### P0-2. Açılışta slash senkronizasyonu yok

**Kanıt:** `grep -rn "tree.sync"` yalnız `Commands/owner.py:199-200` (`f.sync`, Owner cog → `cog_check` ile owner-only) sonucunu verir. `main.py` `setup_hook` (`:446`) ve `on_ready` (`:535`) içinde `tree.sync()` / `copy_global_to` yok.

**Etki:**
- Yeni eklenen/değişen slash komutlar, bir owner `f.sync` çalıştırana kadar Discord'da görünmez (bayat komut ağacı).
- Silinen/yeniden adlandırılan komutlar Discord'da kalır.
- `f.sync` yalnız **guild-scope** senkronlar (`copy_global_to(guild=...)` + `sync(guild=...)`); global komutlar hiç senkronlanmaz, çok sunuculu kurulumda her sunucu için elle çalıştırma gerekir.

**Öneri:** `setup_hook` sonunda (cog'lar yüklendikten sonra) tek bir `await self.tree.sync()` çağrısı; yeniden başlatma sıklığına göre global sync rate-limit'i nedeniyle guild-scope sync tercih edilecekse bunu `GUILD_ID` env'i ile sınırla. Karar + uygulama ayrı bir iş kalemi olmalı (bu görev kod değiştirmiyor).

---

## 3. P1 — Yüksek

### P1-1. `defer` yok; `/form_mesaji_gonder` 3 sn sınırını aşabilir

**Kanıt:** 11 slash komutun hiçbirinde `interaction.response.defer(` yok (AST taraması). En riskli iki yol:

- `forms.py:774-816` `/form_mesaji_gonder`: DB okumaları → `channel.send(embed=..., view=...)` veya `ForumChannel.create_thread(...)` → **sonra** `interaction.response.send_message(...)`. Discord ilk yanıt için 3 sn verir; kanal/thread oluşturma + API gecikmesi bu bütçeyi aşabilir → "This interaction failed", üstelik form mesajı kanala gitmiş olur (yarı tamamlanmış işlem).
- `forms.py:665-751` `/form_olustur`: 3 DB yazımı (form + sorular + roller) + `add_view` + yanıt.

**Öneri:** İlk satırda `await interaction.response.defer(ephemeral=True)`; sonuçlar `interaction.followup.send(..., ephemeral=True)`.

### P1-2. `guild_only` yok — DM'de hatalı davranış

**Kanıt:** Hiçbir slash komutta `@app_commands.guild_only()` yok; `allowed_contexts` de kullanılmamış.

- `permissions.py` komutları `interaction.guild.id` kullanır (`:33, :68, :94, ...`) → DM'de `AttributeError` (genel hata yakalanır, kullanıcıya yanıt gitmez; bkz. P1-5).
- `forms.py` komutları `interaction.guild_id` (None) ile DB'ye gider → "form bulunamadı" gibi yanıltıcı mesaj.

**Öneri:** Tüm komutlara `@app_commands.guild_only()` (veya `allowed_contexts=AppCommandContext(guild=True, dm_channel=False)`).

### P1-3. Parametre açıklaması ve autocomplete eksik

**Kanıt:** `app_commands.describe` kullanımı **0**. Yalnız iki yerde `choices` var (`form_turu`, `seviye`). En ağır örnek `/form_olustur`: 11 parametre, `soru_1..soru_5`, `hedef_roller` (virgüllü ID listesi), `yayin_kanali` açıklamasız; kullanıcı hangi alanın hangi form türünde zorunlu olduğunu komuttan göremiyor (kural yalnız kod içinde).

`komut_adi` parametreleri (`/yetki ekle|kaldir`, `/komut-kapat|ac`) serbest metin; yazım hatası sessizce yanlış kayda yol açar. `form_id` için autocomplete var (`forms.py:740`), `komut_adi` için yok.

**Öneri:** Her parametreye `describe`; `komut_adi` için `@app_commands.autocomplete` ile `bot.tree.walk_commands()` üzerinden qualified ad listesi; `hedef_roller` yerine `discord.Role` parametresi (en fazla 5 rol Discord limitine uygun) veya ayrı `rol_2..5` alanları.

### P1-4. İzin anahtarı çakışması: `interaction.command.name` (leaf) kullanılıyor

**Kanıt:** `core/checks.py:119` → `cmd_name = interaction.command.name`. Alt komutlarda bu **yaprak ad**tır ("ekle", "sil", "listele"), qualified ad değil.

- `/yetki ekle` ve `/panel-yetki ekle` ikisi de `"ekle"` anahtarına düşer → biri için yazılan yetki diğerini de etkiler.
- `/komut-kapat komut_adi: "yetki ekle"` yazılsa bile karşılaştırma `"ekle"` ile yapılır; eşleşmez. `"ekle"` yazılsa iki grubu birlikte kapatır.
- `yetki_listele` çıktısı (`permissions.py:102`) kayıtları `/{cmd_name}` diye gösterir; prefix kayıtları için de slash öneki basar → yanıltıcı.

**Öneri:** `interaction.command.qualified_name` (örn. `"yetki ekle"`, `"form_sil"`) anahtar olarak kullan; `yetki ekle`/`komut-kapat` kayıtlarını bu biçime taşıyan tek seferlik migrasyon düşün; liste çıktısında komut tipine göre `f.` / `/` öneki seç.

### P1-5. Genel slash hatalarında kullanıcıya yanıt yok

**Kanıt:** `main.py:752-765`. `CommandDisabled`, `CommandNotAllowed` ve `app_commands.CheckFailure` dalları yanıt gönderiyor; **diğer tüm hatalarda** yalnız `log.error` var, `interaction.response` kullanılmıyor. Yanıtlanmayan interaction 3 sn sonra "This interaction failed" olarak düşer; kullanıcı ne olduğunu öğrenemez (ham hata sızdırmamak doğru, ama sessizlik de yanlış).

**Öneri:** Log'dan sonra `if not interaction.response.is_done(): await interaction.response.send_message("❌ Beklenmeyen bir hata oluştu, kayıt altına alındı.", ephemeral=True)`. Traceback log'da kalsın; kullanıcıya içerik sızmasın.

---

## 4. P2 — Orta / tutarlılık

### P2-1. Yanıt biçimi tutarsız (embed vs düz metin)

| Komut | Biçim |
|---|---|
| `/yetki ekle`, `/yetki kaldir` | düz metin (`permissions.py:43, :78`) |
| `/komut-kapat`, `/komut-ac`, `/panel-yetki *` | embed |
| `/form_olustur`, `/form_sil` | düz metin |
| `/form_mesaji_gonder` | düz metin yanıt + embed'li form mesajı |

**Öneri:** Tek karar: yönetici işlemleri için embed (başlık + renk + alanlar), hata için embed'siz kısa mesaj. Repo'da `EmbedBuilder` yardımcıları varsa onları kullan.

### P2-2. `ephemeral` tutarsız

- Mutasyon komutları public yanıtlıyor: `/yetki ekle` (`:43`), `/yetki kaldir` (`:78`), `/komut-kapat` (`:124`), `/komut-ac` (`:145`), `/panel-yetki ekle` (`:177`), `/panel-yetki sil` (`:192`). Yönetici konfigürasyonunun kanal geçmişine düşmesi gereksiz gürültü ve bilgi sızıntısıdır.
- `listele` komutları public, form komutları ephemeral.

**Öneri:** Mutasyonlar `ephemeral=True`; listeler için ürün kararı netleşsin (öneri: `ephemeral=True`, çünkü roller/kullanıcı listesi içeriyor).

### P2-3. İsimlendirme ve docstring kuralı

- Aynı dosyada iki stil: `komut-kapat` (hyphen) ve `form_olustur` (underscore). Discord her ikisini kabul eder; tutarlılık için tek stil (öneri: mevcut prefix adlarıyla eşleşen underscore).
- `permissions.py` docstringleri şablon: `"Execute the yetki_ekle command.\n**Usage:** `{prefix}yetki_ekle`"` — slash komut için yanlış kullanım yolu. Repo'nun `tests/test_command_docstrings.py` qualified-path kuralı slash komutlara uygulanmıyor.
- `form_olustur` docstringi de `{prefix}form_olustur` diyor; `form_sil`/`form_mesaji_gonder` doğru (`/form_sil <form_id>`).

**Öneri:** Slash docstringleri `**Kullanım:** `/yetki ekle <komut_adi> <@rol>`` biçiminde; `test_command_docstrings.py`'ye slash varyantı ekle.

### P2-4. Grup düzeyinde `default_permissions` yok

`app_commands.Group` tanımları (`permissions.py:21, :154`) izinsiz; `default_permissions` yalnız alt komutlarda. Discord istemcisinde grup görünürlüğü/alt komut görünürlüğü tutarsız olabilir; ayrıca grup nesnesi üzerinden izin yönetimi yapılamaz. **Öneri:** `app_commands.Group(..., default_permissions=discord.Permissions(administrator=True))` (API destekliyorsa) veya grupları `GroupCog` ile taşı.

### P2-5. Prefix/slash çift bakım riski

- Prefix yüzeyi **150** komut (13 grup), slash yüzeyi **11**. Migrasyon politikası (hybrid_command ile tek kaynak) belirlenmemiş; her yeni özellik iki yerde yazılıyor.
- Somut örnek: form oluşturma mantığı iki yerde — `Commands/administration/setup.py:809` (`FormSetupView` sihirbazı) ve `Commands/forms.py:716` (`/form_olustur`). Doğrulama kuralları (rol sayısı, kanal zorunluluğu, başlık kısaltma) kopyalanmış; biri değişince diğeri sürüklenir.
- İsim çakışması: prefix `f.form` grubu ile `/form_*` komutları aynı alanı yönetiyor.

**Öneri:** Ortak iş mantığını tek servis fonksiyonuna çıkar (`create_form(...)`), prefix ve slash yalnız kabuk olsun; migrasyon yol haritası `docs/slash-migration/` altında tutulsun.

### P2-6. Slash testi yok

`tests/` içinde `app_commands` / `form_olustur` referansı yok. P0-1 ve P1-4 gibi "sessizce çalışmayan" hatalar ancak testle yakalanır. **Öneri:** `tests/test_slash_checks.py`: (a) her app komutunun decorator listesinde `kumiho_app_check` var mı (AST), (b) her komutta `describe` var mı, (c) `guild_only` var mı, (d) `qualified_name` anahtar testi.

### P2-7. Cooldown / rate-limit yok

`/yetki listele` ve `/panel-yetki listele` her çağrıda DB taraması yapar; cooldown yalnız economy prefix komutlarında var (`Commands/economy.py:456`). **Öneri:** En azından listeleme komutlarına `@app_commands.checks.cooldown(1, 5.0)`.

### P2-8. Yerelleştirme yok

`name_localizations` / `description_localizations` hiç kullanılmamış; tüm metin Türkçe. Çok dilli sunucu hedeflenmiyorsa kabul edilebilir, ama `choices` içinde TR/EN karışık (`"Okuma (Read)"`, `"Yazma/Düzenleme (Write)"`) — tek dilde tutarlı olun.

---

## 5. Doğrulanan sağlam noktalar (yanlış alarm üretmemek için)

- **Grup kaydı çalışıyor:** `app_commands.Group` sınıf özniteliği olarak tanımlanmış; `discord.py 2.x` `CogMeta` + `Cog._inject` bunları otomatik olarak `bot.tree`'ye ekliyor (kaynak doğrulandı). Ayrıca `tree.add_command` çağrısı eksik diye "komutlar yok" demek yanlış olur — sorun yalnız **sync** (P0-2).
- `forms.py` komutları doğru dekoratörü (`kumiho_app_check`) kullanıyor; sorun `permissions.py` ile sınırlı.
- `form_id` autocomplete'i (`forms.py:740`) guild-scoped ve 25 seçenek sınırına uygun.
- CheckFailure hata işleyicisi `CommandDisabled`/`CommandNotAllowed` için ephemeral yanıt veriyor (generic dal hariç).
- `pytest`: 159 passed, 7 skipped (bu worktree'de, değişiklik öncesi taban).

## 6. Önerilen uygulama sırası

1. P0-1 (dekoratör + qualified_name) → P1-4 ile birlikte, tek küçük PR.
2. P0-2 (sync politikası) → karar + `setup_hook`.
3. P1-1/P1-2/P1-5 (defer, guild_only, generic hata) → tek PR.
4. P1-3 (describe/autocomplete) → UX PR'ı.
5. P2'ler → tutarlılık PR'ı + testler.

> Not: Bu görev kapsamı gereği **kod değiştirilmedi**; yukarıdakiler uygulama önerisidir. İlerleme `docs/slash-migration/SUPERVISOR.md` üzerinden izlenir; maddeler kapatıldıkça yukarıdaki kutular `[x]` yapılmalıdır.
