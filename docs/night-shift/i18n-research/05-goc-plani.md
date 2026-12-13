# I18N-5 — Göç Planı: Envanter, İş Bölümü, Paralellik, Test Matrisi, Süre ve FINAL-5 Sıralaması

**Kart:** I18N-5 · **Tip:** Araştırma (doc-only, ürün kodu değişikliği yok) · **Tarih:** 2026-12-12
**Ölçüm tabanı:** Bu kartın worktree HEAD'i (bot Python kapsamı: `Commands/`, `core/`, `Events/`, `main.py`)
**Tasarım başkenti (tüm kartlarda sabit):** Komut adları (prefix + slash) İngilizce kalır; açıklamalar ve bot yanıtları kullanıcının dilinde olur. Dil zinciri: kullanıcı tercihi (`/language`) > sunucu varsayılanı (admin) > İngilizce. Slash'ta `interaction.locale` otomatik alınıp kullanıcı tercihine kaydedilebilir.

---

## 1. Envanter — ne çevrilecek, ne kadar?

### 1.1 Ölçüm yöntemi (tekrarlanabilir)

AST tabanlı tarama (bu kartta scratch probe ile koşuldu; ürün dosyası değiştirilmedi):

| Metrik | Tanım | Ne anlama gelir |
|---|---|---|
| `loc` | Dosya satır sayısı | Kapsam büyüklüğü |
| `strings` | Toplam string literal sayısı (AST `Constant`) | Üst sınır (SQL, log, doküman dahil) |
| `uf` (kullanıcı-yüzeyi proxy) | `title=/description=/content=/label=/placeholder=/help=/text=/name=/value=` parametreleri ile `.send(`, `respond(`, `Embed(`, `add_field(`, `set_footer(`, `Button(`, `Select(`, `TextInput(`, `Modal(` çağrılarında geçen string literal occurrence'ları | **Alt sınır**: değişkene aktarılarak helper'a verilen metinler (özellikle economy/moderation) burada görünmez |
| `trD` | Türkçe karakter (ğüşöçıİ) içeren **distinct** string'ler | Mevcut Türkçe metin yükü |
| `sentD` | Boşluk + ≥3 harf + ≥8 karakter içeren **distinct** string'ler | Geniş üst tahmin (log/SQL/docstring gürültüsü dahil ~%15-25 şişirir) |
| `emb/btn/vw/md/sel` | Embed/Button/View/Modal/Select sayımları (grep) | Yüzey tipleri |
| `hlp` | `help=/description=` geçişleri | Slash/prefix açıklama yüzeyi |

**Toplam:** 37 dosya, **19.492 satır**, 8.410 string literal, **uf = 2.192**, trD (dosya-toplamı) = 2.185, sentD (dosya-toplamı) = 3.235, embed çağrısı 172, help/description geçişi 395 (literal `description="…"`/`help="…"` biçiminde ayrıca 275 adet grep ile sayıldı).

**Planlama için anahtar sayısı:** uf alt sınırı (2.192 occurrence, yinelenen kısa etiketler dahil) ile sentD üst sınırı (3.135 repo-geneli distinct; log/SQL/docstring elenince ~2.500-2.800) arasında **~2.200-2.800 çevrilebilir anahtar** varsayılmalı. Distinct cümlelerin toplamı ~20.700 kelime / ~152 bin karakter (gürültü dahil); gerçek UI metni tahmini **15-18 bin kelime**. Kapasite planı **~2.500 anahtar** üzerinden yapılmalı; I18N-1'deki katalog biçimi (anahtar adlandırma, f-string parametreleri) kesinleşince bu sayı ±%20 netleşir.

### 1.2 Dosya bazında envanter (uf sırasına göre)

| Dosya | LOC | strings | uf | trD | sentD | emb | vw/md/sel | Not |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `Commands/administration/setup.py` | 1.525 | 721 | **392** | 246 | 323 | 45 | 32/10/16 | Kurulum sihirbazları; View/Modal/Select en yoğun dosya. `create_category("Kumiho Loglar", …)` gibi **Discord'da görünen kanal kategorisi adları** da burada — çeviri mi sabit mi kararı gerekir (bkz. §6). |
| `Commands/fun.py` | 1.976 | 1.137 | **310** | 235 | 480 | 21 | 0 | Oyun yanıtları; bir kısmı zaten İngilizce (`Cooldown active!…`). `Data/answers.json` bu worktree'de yok (runtime verisi) — liste içerikleri çeviri kapsamı dışı/aday ayrı. |
| `Commands/leveling.py` | 1.711 | 644 | **211** | 184 | 261 | 14 | 10/6/0 | Rank kartı metinleri + panel. |
| `Commands/forms.py` | 952 | 357 | **148** | 103 | 154 | 5 | 14/4/4 | Form akışları; **kullanıcı tanımlı** form başlık/soruları (`custom_forms` DB) çevrilmez, yalnızca bot iskeleti çevrilir. |
| `Commands/administration/moderation.py` | 1.781 | 753 | 139* | 229 | 275 | 0 | 6/10/0 | *uf eksik sayar: metinler değişken/helper üzerinden gidiyor. trD/sentD'ye göre gerçek yük ~139'dan büyük. |
| `Commands/utils.py` | 554 | 323 | 137 | 43 | 106 | 9 | 0 | Yardımcı komutlar; ayrıca cog-level hata yakalama (`MissingPermissions`…) burada. |
| `Commands/private_voice.py` | 798 | 306 | 123 | 113 | 156 | 3 | 10/4/4 | Özel oda panelleri/modalları. |
| `Commands/economy.py` | 2.702 | 1.514 | 115* | 304 | 420 | 0 | 0 | *uf belirgin eksik sayar (en büyük dosya, en çok string). `f"{wallet:,} coin"` gibi sayı biçimlendirmeleri yerelleştirme ister. Gerçek yük uf'dan ~2 katı. |
| `main.py` | 926 | 233 | 77 | 59 | 103 | 14 | 2 | **Yardım sistemi** (`MyHelp`/`HelpPagesView`, çoğunlukla İngilizce) + global `on_command_error` + sync taşma mantığı. |
| `Commands/administration/db_settings.py` | 322 | 215 | 68 | 62 | 71 | 2 | 0 | "`🟢 Açık`/`🔴 Kapalı`" şalter etiketleri gibi kısa durum metinleri (occurrence şişirir). |
| `Commands/administration/permissions.py` | 239 | 114 | 64 | 37 | 58 | 12 | 0 | `Choice(name="Okuma (Read)")` — Choice etiketleri yerelleştirilmeli, `value` sabit kalmalı. |
| `Commands/administration/settings.py` | 216 | 141 | 53 | 38 | 48 | 2 | 0 | |
| `Commands/tickets.py` | 815 | 249 | 44* | 62 | 109 | 0 | 6/2/0 | *Embed'ler büyük ölçüde helper/`setup.py` tarafında; bilet panel metinleri tickets+setup'a bölünmüş. |
| `Commands/automod.py` | 437 | 198 | 42 | 47 | 67 | 4 | 0 | `Choice(name="Aç"/"Kapat")`. |
| `Events/server.py` | 252 | 118 | 42 | 23 | 43 | 10 | 0 | Hoş geldin/log embed'leri. |
| `Commands/giveaways.py` | 528 | 202 | 37 | 67 | 81 | 0 | 0 | |
| `Events/voice.py` | 198 | 108 | 28 | 22 | 23 | 1 | 0 | |
| `Commands/owner.py` | 413 | 172 | 27 | 55 | 84 | 0 | 0 | Sahip komutları (düşük öncelik; yine de kataloglanmalı). |
| `Events/members.py` | 298 | 76 | 22 | 17 | 24 | 4 | 0 | Karşılama/ayrılma. |
| `Commands/suggestions.py` | 415 | 143 | 21* | 60 | 74 | 0 | 0 | *Helper üzerinden ağırlıklı. |
| `Commands/nsfw.py` | 159 | 58 | 19 | 10 | 33 | 2 | 0 | |
| `Events/messages.py` | 189 | 61 | 17 | 16 | 21 | 3 | 0 | Log mesajları. |
| `Commands/forums.py` | 257 | 90 | 15* | 42 | 51 | 0 | 0 | |
| `Events/applications.py` | 90 | 39 | 12 | 7 | 9 | 2 | 0 | |
| `Events/invites.py` | 121 | 44 | 11 | 9 | 12 | 1 | 0 | |
| `Commands/role_sync.py` | 105 | 32 | 6 | 10 | 14 | 2 | 0 | |
| `Events/moderation_events.py` | 92 | 31 | 5 | 9 | 9 | 1 | 0 | |
| `Events/offline_forms.py` | 102 | 20 | 1 | 7 | 11 | 0 | 2/0/0 | |
| `core/checks.py` | 140 | 31 | 1* | 12 | 14 | 0 | 0 | *Hata metinleri `raise` ile; uf yakalamaz ama hata yüzeyi olarak kritik (bkz. Faz 1). |
| `core/utils.py` | 105 | 24 | 1 | 6 | 6 | 0 | 0 | |
| `core/embeds.py` | 82 | 13 | 4 | 1 | 2 | 3 | 0 | `success/error/warning/info` tek giriş noktası — **en yüksek kaldıraçlı tek dosya** (footer `"Kumiho • /{command}"`). |
| `core/embed.py` | 200 | 26 | 0* | 12 | 12 | 12 | 0 | Builder sınıfı; metin taşımaz, Faz 0'da dil parametresi buraya bağlanır. |
| `core/database.py` | 646 | 202 | 0 | 32 | 73 | 0 | 0 | SQL/log — çeviri kapsamı **dışı** (sentD gürültüsünün ana kaynağı). |
| `core/logger.py` | 79 | 11 | 0 | 3 | 4 | 0 | 0 | Log — kapsam dışı. |
| `core/responses.py` | 59 | 3 | 0 | 3 | 3 | 0 | 2 | `respond/defer` sözleşmesi — Faz 0 kapanışı buradan geçer. |
| `core/__init__.py`, `Commands/administration/__init__.py` | 8 | 1 | 0 | 0 | 0 | 0 | 0 | Boş. |

Modül toplamları (uf): administration 716 · fun 310 · leveling 211 · forms 148 · utils 137 · private_voice 123 · economy 115* · main.py 77 · tickets 44* · automod 42 · Events/server 42 · giveaways 37 · voice 28 · owner 27 · members 22 · suggestions 21* · nsfw 19 · messages 17 · forums 15* · applications 12 · invites 11 · role_sync 6 · moderation_events 5 · core (toplam) ~5*.

### 1.3 Komut ve açıklama yüzeyi

- Decorator sayıları (grep): `@commands.command` 43 · `@commands.group` 4 · `@commands.hybrid_command` 69 · `@commands.hybrid_group` 9 · `app_commands.Group` 4 (gruplar ayrıca alt komut taşır).
- Üst-düzey slash toplamı **122**; Discord global limiti 100 olduğu için 22 komut guild kapsamına taşınıyor (`tests/test_slash_global_limit.py` bunu regresyon olarak kilitliyor: `global_top + overflow = 122`). Bu, FINAL-5 gruplama işinin gerekçesidir (§5).
- `description=/help=` geçişleri: AST taramasında 395, literal grep 275. Slash açıklamaları Discord'da **100 karakterle sınırlı** — çeviri uzunluğu riski burada da var (§4).
- `Choice(` + autocomplete geçişleri: 48 satır. Choice **etiketleri** çevrilir, `value`'lar sabit kalır (örn. `value="enable"`).
- Cog kategori adları (`category = "Eğlence ve Araçlar"` vb.) yardım panelinde görünür → katalog anahtarı olmalı; `main.py:687` ayrıca varsayılan `"Diğer"` kullanıyor.

### 1.4 Kapsam dışı (bilinçli olarak)

| Yüzey | Gerekçe |
|---|---|
| `web/` dashboard (~106 dosya, ~20,4k satır JS/JSX) | Ayrı ürün yüzeyi; kendi i18n'i (frontend) gerekir. Bu göç planı **bot** kapsamıdır; dashboard yalnızca `language` ayarının web'den de seçilebilmesi kararıyla kesişir (I18N-4). |
| Log/SQL/docstring metinleri | Kullanıcı görmez; `core/database.py` sentD'sinin çoğu buradan gelir. |
| Kullanıcı tanımlı içerik (form başlık/soru, bilet metinleri, sunucu kurulumunda isimler) | Bot çevirmez; yalnızca iskelet metinler çevrilir. |
| Sunucuda botun oluşturduğu kanal/kategori **adları** (`"Kumiho Loglar"`, `"🎫 Ticket Sistemi"`, `"TICKETLAR"`…) | Karar gerekir: çevrilmesi, mevcut sunuculardaki mevcut kanallarla eşleşmeyi bozar (`guild.get_channel(name=…)` aramaları). Öneri: **sabit tut**, yalnızca `reason=` alanlarını çevir. I18N-1'de kesinleştirilmeli. |
| `Data/answers.json` vb. veri listeleri | Runtime verisi; çevirisi ayrı veri işidir, bloklamaz. |
| Komut adları ve `value`/alias/internal key'ler | Tasarım başkenti gereği sabit. |

### 1.5 Riskli dilbilgisi noktaları (f-string parçaları)

Kod tabanı yoğun f-string kullanıyor (yalnız `Commands/economy.py`'de 195 interpolasyon). Çeviride kelime sırası değişen dillerde (örn. Almanca fiil sonda) parçalı f-string'ler kırılır. Katalog tasarımı **tam cümle anahtarları + `{placeholder}`** biçiminde olmalı (örn. `eco.insufficient: "…{balance}…"`); parçalı birleştirme (`"Merhaba " + name`) göç sırasında tek anahtara çekilmeli. Sayı biçimlendirme (`{wallet:,}`) yerelleştirme (binlik ayracı) ister — Faz 0'da tek helper (`fmt_num`) önerilir. Cogöl/tarih/süre biçimleri de aynı helper'a bağlanmalı.

---

## 2. İş bölümü — kaç kart, hangi sırayla?

Ölçü birimi: **1 kart ≈ 1 subagent, 1 worktree/branch, tek dosya/modül ağırlıklı diff** (mevcut gece vardiyası pratiği). Aynı dosyayı iki kartın düzenlemesi yasak; paralellik ancak dosya-disjoint işlerde olur.

### Faz 0 — Çekirdek (önce, seri kapı) · 1 kart

**I18N-C1 · Çekirdek altyapı** (bağımlılık: I18N-1 mimari + I18N-4 admin/sunucu dili kararları)

- Katalog yükleyici + `t(key, **params)` çözümleyici; dil zinciri (kullanıcı > sunucu > `en`) ve eksik anahtarda `en` fallback + log.
- `interaction.locale`'nin kullanıcı tercihine kaydedilmesi (slash yolunda otomatik; prefix'te zincirin sunucu halkası).
- Kalıcılık: kullanıcı dili + sunucu varsayılan dili (I18N-4 tasarımına göre tablo/sütun; `core/database.py`'deki `TABLE_PRIMARY_KEYS` desenine uygun — **DB şema değişikliği insan onaylı ayrı adımdır**, bu kart şema değişikliğini tek başına yapmaz).
- `/language` komutu (İngilizce ad, admin sunucu varsayılanı + kullanıcı kendi dilini seçer; I18N-3 UX kararlarıyla).
- `core/responses.py` + `core/embeds.py` + `core/embed.py` entegrasyonu: embed builder'lar anahtardan beslenebilir hale gelir; `fmt_num`/tarih helper'ı.
- Pseudo-locale test altyapısı (§4) ve katalog bütünlük testi (eksik anahtar/placeholder uyumsuzluğu CI'da kırılsın).

Bu faz bitmeden cog kartları başlamaz; ama Faz 0, FINAL-5 gruplama kartlarıyla **dosya-disjoint** olduğu sürece paralelde yürüyebilir (§5).

### Faz 1 — Yüzeyler (yardım / tur / hata) · 2 kart (paralel, Faz 0 sonrası)

| Kart | Dosyalar | Kapsam |
|---|---|---|
| **I18N-H1 · Yardım + hata yüzeyleri** | `main.py` (`MyHelp`, `HelpPagesView`, `on_command_error`, slash error handler), `core/checks.py` (`CommandDisabled`, `CommandNotAllowed` metinleri) | Yardım paneli (zaten ağırlıklı İngilizce — katalog ana dili `en` yapılırsa burası kaynak metin olur), kategori adları, tüm global hata dalları (CommandNotFound önerisi, BadArgument, MissingPermissions, cooldown, CheckFailure…). Kullanıcıya ham hata sızıntısı yasağı korunur. |
| **I18N-H2 · Tur / onboarding** | `/tur` (HelpTourView) + `Commands/administration/setup.py`'nin tur/lağlantı kısımları* | Tur adımları, setup sihirbazı iskelet metinleri. *setup.py tek dosya olduğu için H2 ile cog kartı çakışır; bu yüzden setup, Faz 2'de **tek kart** olarak ele alınır ve H2 yalnızca tur metinlerini (ayrı dosyadaysa) kapsar. Tur setup.py içindeyse H2 iptal olur, tur Faz 2'ye gömülür. |

Not: Cog'lara dağılmış `cog_error` handler'ları (örn. `fun.py`, `nsfw.py`, `economy.py`, `utils.py`'deki cooldown/yetki dalları) ait oldukları cog kartına gider (Faz 2); H1 yalnızca global handler + checks'i alır, çakışma olmaz.

### Faz 2 — Cog'lar (dosya başına kartlar) · ~10 kart, dalgalar hâlinde 3'er paralel

Sıra, envanter büyüklüğü + kullanıcı görünürlüğü ile: önce herkese açık günlük yüzeyler, sonra yönetim.

**Dalga A (büyük + görünür):**
1. `Commands/administration/setup.py` (uf 392 — tek başına en büyük; gerekirse iki alt kart: setup-log/ticket + setup-diğer, ama aynı dosya → **sıralı**, paralellik yok)
2. `Commands/fun.py` (uf 310 + sentD 480)
3. `Commands/leveling.py` (uf 211)

**Dalga B:**
4. `Commands/economy.py` (dosya en büyük; helper'a değişkenle giden metinler nedeniyle anahtar sayısı uf'un üstünde çıkacak — kart tahmini büyütülmeli)
5. `Commands/administration/moderation.py` (uf 139* ama trD 229; modalları dahil)
6. `Commands/forms.py` (uf 148; View/Modal yoğun)

**Dalga C:**
7. `Commands/private_voice.py` (123) + `Commands/utils.py` (137) — iki ayrı kart, paralel olabilir
8. `Commands/tickets.py` + `Commands/forums.py` + `Commands/suggestions.py` (banner/helper ortaklığından tickets tek kart; forums+suggestions ayrı kartlar)
9. `Commands/giveaways.py` + `Commands/automod.py` + `Commands/administration/db_settings.py` + `settings.py` + `permissions.py` (administration'ın kalanı; permissions Choice etiketleri kritik)
10. `Commands/owner.py` + `Commands/nsfw.py` + `Commands/role_sync.py` (küçükler tek kartta toplanabilir; dosyalar ayrı olduğu için tek subagent ardışık işler)

**Dalga D — Events (2 kart, paralel):**
11. `Events/server.py` + `members.py` + `messages.py` (karşılama/log)
12. `Events/voice.py` + `invites.py` + `applications.py` + `moderation_events.py` + `offline_forms.py`

### Faz 3 — Çeviriler (dil başına kartlar) · dil sayısı × 1-2 kart

- Kaynak katalog Faz 0-2'de çıkarılır (ana dil kararı I18N-1: öneri **`en` kaynak anahtar metni**, mevcut Türkçe metinler `tr` çevirisi olarak girer — kod tabanı zaten karışık TR/EN, kaynak dil `en` seçilirse `main.py` yardım metinleri yeniden yazılmaz).
- Her hedef dil için katalog dosyaları **dosya-disjoint** olduğundan diller paralel çevrilebilir. Kelime yükü dil başına ~15-18k kelime; kart başına bir dil (veya uzun dilde iki kart: cog gruplarına bölünerek).
- Çeviri kartlarında **gözden geçirme** şartı: otomatik üretim + ikinci bir kontrol geçişi (placeholder bütünlüğü, terim tutarlılığı — özellikle moderation/economy terimleri sözlüğe bağlanır).

### Faz 4 — Kapanış · 1-2 kart

- **I18N-F1 · Tam regresyon + smoke matrisi** (§4): her dilde her cog'dan en az bir komut, yardım, hata yolu; embed limit denetimi; komut adı envanterinin değişmediğinin kanıtı.
- **I18N-F2 (FINAL) · Merge sırası + canlı doğrulama** ana oturumda (push/deploy yalnızca FINAL kartıyla; mevcut kural aynen geçerli).

**Toplam kart sayısı:** Faz 0: 1 · Faz 1: 1-2 · Faz 2: ~11-12 · Faz 3: dil başına 1-2 (örn. 2 hedef dil = 2-4) · Faz 4: 2 → **toplam ~16-20 kart**. Paralel subagent sayısı **en fazla 3-4** (host yükü + review kapasitesi); dalgalar 3'er kartla.

---

## 3. Paralellik kuralları

1. **Faz 0 kapıdır:** Cog kartları Faz 0 merge'lenmeden (en azından katalog API'si + `respond/embed` sözleşmesi sabitlenmeden) başlamaz. Aksi hâlde 10 kart aynı API değişikliğine göre yazılmış olur.
2. **Dosya-disjoint kuralı:** Aynı dosyaya iki kart asla paralel açılmaz (setup.py, economy.py, moderation.py gibi büyük dosyalarda alt kartlar bile sıralı).
3. **Dallar arası çakışma yüzeyi:** `core/embeds.py`/`core/responses.py` sözleşmesi Faz 0'da kilitlenir; sonrası cog kartları yalnızca kendi dosyalarına dokunur.
4. **Çeviri kartları** katalog dosyalarıyla çalıştığı için kod kartlarıyla çakışmaz; ama çeviri, ilgili cog'un extraction'ı bitmeden başlayamaz → Faz 3, Faz 2'nin **ardından** dalga dalga (Dalga A cog'larının çevirisi, Dalga B extraction'ı sürerken başlayabilir).
5. Her kart: kendi dilinde (TR) brief, WALKTHROUGH kaydı, 429'da commit+block (guardian geri açar) — mevcut gece vardiyası protokolü aynen.

---

## 4. Test matrisi

Mevcut taban: `tests/` altında 32 dosya, 274 test fonksiyonu (2026-12-12'de 274 passed olarak doğrulanmış). Göç, bu sayıyı düşürmemeli; üstüne aşağıdaki i18n testleri eklenir. Her cog kartı, kendi yüzeyinin testlerini kart içinde yazar; Faz 4 hepsini tek matriste koşar.

| # | Test | Nerede | Kritik detay |
|---|---|---|---|
| T1 | Dil zinciri birim testleri: kullanıcı > sunucu > `en`; eksik anahtar → `en` + log | Faz 0 | Zincirin her halkası ayrı senaryo; `interaction.locale` kaydı (varsa kaydet, yoksa üzerine yazma politikası I18N-3). |
| T2 | Katalog bütünlüğü: her dilde her anahtar var, placeholder kümesi kaynakla birebir, kullanılmayan anahtar uyarısı | Faz 0 + her çeviri kartı | Placeholder uyumsuzluğu = test fail (sessiz `{count}` kaybı en sık hata). |
| T3 | Komut adı dondurma: 122 üst-düzey slash + prefix adları/alias'lar hash/list karşılaştırması, **dosya bazında değişmemeli** | Faz 0 (baz anlık görüntü) + FINAL | Tasarım başkenti regresyonu: çeviri kartı komut adını yanlışlıkla çevirirse yakalanır. |
| T4 | Embed limit denetimi: title ≤256, description ≤4096, alan adı ≤256, alan değeri ≤1024, footer ≤2048, toplam ≤6000 | Her cog kartı (kendi embed'leri) + Faz 4 toplu | **Uzun dil riski:** TR→DE tipik +%30-40 uzunluk. Özellikle leveling rank kartı, economy bakiye satırları, setup sihirbazı alanları. |
| T5 | UI limit denetimi: slash açıklaması ≤100, Select option label/description ≤100, Button label ≤80, Modal title ≤45, TextInput label ≤45 | Faz 1 + ilgili cog kartları | Discord API reddi sessizce değil, testte yakalanmalı. Uzun dillerde açıklama kırpma stratejisi (anlamlı kırpma, …) kararlaştırılmalı. |
| T6 | Pseudo-locale testi: katalog metinleri +%40 uzatılmış sahte dille render; embed/UI limitleri T4/T5'ten geçemezse fail | Faz 0 altyapısı, Faz 4 koşusu | Gerçek çeviriden önce taşma riski görünür olur; hedef dil sayısı artsa da maliyet sabit. |
| T7 | Her dilde smoke: her cog'dan ≥1 happy-path komut + yardım paneli + 1 hata yolu (yetki/cooldown/bad-arg) | Faz 4 | Yeni dil eklendiğinde bile koşulur (matris = cog × dil). |
| T8 | Hata yolu yerelleştirme: `on_command_error` dalları + cog `cog_error` + checks metinleri her dilde; ham exception metni kullanıcıya **sızmaz** | Faz 1 + cog kartları | `tests/test_webapi_error_leak.py` deseni Discord tarafına taşınır. |
| T9 | Sayı/tarih/süre biçimi: `{x:,}` binlik ayracı, süre (`5dk`/`5m`) dil başına | Faz 0 helper + economy/leveling kartları | Helper tek noktadan; cog'lar helper'ı kullanmadan formatlamaz. |
| T10 | Çok kelime sırası: fiil-sonda dillerde f-string parçalarının tek cümle anahtarına çekildiği örnekler (economy yetersiz bakiye, moderation onay metinleri) | İlgili cog kartları | §1.5'teki riskin kapanışı. |
| T11 | Mevcut regresyon: `pytest tests/` (274 test) + dashboard build (değişmediyse) | Her kart (kendi diff'iyle ilgili kısım) + Faz 4 tam | Özellikle `test_slash_global_limit.py` (122 toplamı kilitli), `test_command_docstrings.py` (açıklama değişimlerinde docstring sözleşmesi). |
| T12 | Geriye uyumluluk: dil ayarı olmayan kullanıcı/sunucu `en` (ve mevcut TR sunucular için `tr` varsayılanı kararı — I18N-4) ile aynen çalışır; DB'de dil sütunu yoksa fallback çökmez | Faz 0 | Şema geçişi canlıyı kırmamalı (mevcut `web_sessions` fallback deseni). |

---

## 5. FINAL-5 gruplama ile sıralama — **önce gruplama**

**Karar: FINAL-5 (slash gruplama) önce uygulanır, i18n göçü ondan sonra.** Gerekçeler:

1. **Aynı yüzey, iki kez dokunma:** Gruplama komut kayıtlarını (decorator'lar, grup/subcommand yapısı, `description=`/`help=` metinleri, Choice listeleri) değiştirir. i18n önce yapılırsa katalog anahtarları bir kez çıkarılıp gruplama sonrası ikinci kez taşınır — aynı dosyalarda iki büyük diff, iki kez çakışma/inceleme.
2. **Slot baskısı bugün gerçek:** 122 üst-düzey slash, 100 global limit; 22 komut guild-taşmasında (`test_slash_global_limit.py`). Gruplama bunu çözer; i18n'in getireceği `/language` gibi yeni komutlar da ancak gruplama sonrası rahat sığar. Ayrıca grup alt komutları ≤25/sınırlaması yeni bir tasarım kısıtı — i18n test matrisi (T3 komut dondurma anlık görüntüsü) **gruplama sonrası** alınmalı, yoksa görüntü iki kez güncellenir.
3. **Açıklama metinleri gruplamada yeniden yazılır:** `description=` alanları grup yapısıyla birlikte değişeceğinden, bunların yerelleştirme anahtarları ancak yapı sabitlenince anlamlı olur.
4. **İstisna — Faz 0 paraleli olabilir:** Çekirdek altyapı (katalog çözümleyici, dil zinciri, kalıcılık, `/language`, pseudo-locale) dosya-disjoint olduğu ölçüde gruplama kartlarıyla **eşzamanlı** yürüyebilir. Şart: `core/responses.py`/`embeds.py` sözleşmesi ve komut kayıtlarına dokunmayan çözüm mantığı. Faz 1 ve sonrası, gruplama merge'lenince başlar.

Alternatifin (önce i18n) maliyeti: her cog dosyasında extraction + regroup çakışması, katalog anahtar adlarının iki kez değişmesi, T3 anlık görüntüsünün iki kez alınması. Tek avantajı (kullanıcıya dilin erken gelmesi) bu maliyetle orantısız.

**Sıralı öneri:** GRUP uygulama kartları (FINAL-5) → paralel Faz 0 çekirdek → Faz 1 yüzeyler → Faz 2 cog dalgaları → Faz 3 çeviriler (dalgalarla çakışık) → Faz 4 FINAL.

---

## 6. Riskler

| Risk | Etki | Önlem |
|---|---|---|
| F-string parçalanması (kelime sırası) | Çeviride anlam bozukluğu, özellikle economy/moderation onay metinleri | Tam cümle anahtarı + placeholder disiplini (§1.5, T10); parçalı birleştirmeler extraction'da tek anahtara çekilir. |
| Uzun dillerde embed/UI taşması (DE vb. +%30-40) | Discord API reddi; bozuk/yitik yanıt | T4/T5 limit testleri + T6 pseudo-locale; açıklama kırpma stratejisi kararlaştırılmış olmalı. |
| Helper üzerinden giden metinlerin uf proxy'de görünmemesi (economy/moderation/tickets) | Anahtar sayısı ve kart süresi düşük tahmin edilir | Kart tahminleri trD/sentD'ye göre şişirildi (§2 notları); Faz 0 sonrası gerçek anahtar sayımı Faz 4 öncesi bir kez daha ölçülür. |
| DB'de oluşturulan kanal/kategori adlarının çevirilmesi | Mevcut sunuculardaki kanallar bulunamaz, çift kurulum | Adlar sabit (§1.4); yalnızca `reason=` çevrilir. Karar I18N-1'de kilitlenir. |
| Karışık kaynak dil (kod tabanı TR+EN karışık) | Katalog kaynak dili belirsizse anahtar metinleri iki kez yazılır | Öneri: kaynak `en`; TR, `tr` çevirisi olarak girer. I18N-1 kesinleştirmezse Faz 0 başlamaz. |
| Şema değişikliği (kullanıcı/sunucu dili kalıcılığı) | Canlı DB kırılması riski | Şema adımı insan onaylı, fallback'li geçiş (T12); `web_sessions` kartındaki desen izlenir. Bu araştırma kartı şemaya dokunmaz. |
| Dashboard unutulur | Discord dili ≠ web paneli dili tutarsızlığı | Kapsam dışı ilan edildi (§1.4); web i18n ayrı plan. En azından `/language` kararının web'e yansıması I18N-4'te netleşmeli. |
| Paralel kart çakışması (aynı dosya) | Merge çatışması, kayıp iş | Dosya-disjoint kuralı + dalga disiplini (§3). |
| Terim tutarsızlığı (aynı kavram farklı çeviri) | Kullanıcı güveni kaybı (öz. moderation/economy) | Faz 3'te terim sözlüğü; tek çeviri turu + gözden geçirme şartı. |
| 429 / gece vardiyası kesintileri | Kartlar yarım kalır | Mevcut protokol: commit + block + guardian (paused ise ana oturum açar). Her kart kendi içinde bağımsız kapanış verecek şekilde dilimlenir. |

---

## 7. Tahmini süre

Varsayım: 1 kart ≈ 1-3 saat subagent çalışması + inceleme/merge döngüsü; günde 3 paralel kart üzerinden ~2-3 dalga. Çeviri süreleri dil sayısına bağlıdır (aşağıda 2 hedef dil varsayımı; kaynak-TR ise hedefler `en` + 1 ek dil gibi okunur).

| Faz | Kart | Subagent-saati (tahmin) | Açıklama |
|---|---:|---|---|
| FINAL-5 gruplama (önce) | (mevcut GRUP planları) | — | Bu kartın kapsamında değil; sıra kararı §5. |
| Faz 0 çekirdek | 1 | 3-5 sa | Tasarım kararlarına (I18N-1/3/4) bağımlı; şema adımı hariç. |
| Faz 1 yüzeyler | 1-2 | 3-5 sa | Yardım paneli + hata dalları; tur setup.py içindeyse setup kartına gömülür. |
| Faz 2 cog'lar | ~11-12 | 15-25 sa | Büyük dosyalar (setup, fun, economy, moderation) tek başına 2-4 sa; küçükler toplamda hızlı. |
| Faz 3 çeviriler | dil başına 1-2 | dil başına 4-8 sa (üretim+gözden geçirme) | ~15-18k kelime/dil. Otomatik üretim ucuz, insan-tarzı gözden geçirme baskın maliyet. |
| Faz 4 kapanış | 2 | 4-6 sa | Matris koşusu + düzeltme turları + FINAL merge desteği (merge ana oturumda). |
| **Toplam (i18n kısmı)** | **~16-20 kart** | **~30-50 sa subagent + çeviri gözden geçirme** | **Takvim: ~3-5 gece dalgası** (3 paralel, her gece 2-3 dalga varsayımıyla). |

Belirsizlikler: anahtar sayısı ±%20, helper-üzerinden metinlerin gerçek yükü (Faz 2'de netleşir), hedef dil sayısı ve terim sözlüğü kararı. Süre **grup­lama sonrası** fiyatlanmalı; gruplama ertelenirse yukarıdaki Faz 2+ işi iki kez yapılır.

---

## 8. Sonuç — kart listesi özeti

| Sıra | Kart(lar) | Kapı |
|---|---|---|
| 0 | FINAL-5 gruplama uygulama kartları (GRUP netleşen planlar) | Mevcut GRUP zinciri |
| 0‖ | I18N-C1 çekirdek (gruplamayla paralel olabilir, dosya-disjoint şartıyla) | I18N-1 + I18N-4 kararları |
| 1 | I18N-H1 yardım+hata, I18N-H2 tur (setup.py dışıysa) | C1 merge |
| 2 | Cog dalgaları A-D (~11-12 kart, 3'er paralel, dosya-disjoint) | C1 + FINAL-5 |
| 3 | Dil başına çeviri kartları (Faz 2 dalgalarıyla çakışık başlayabilir) | İlgili cog extraction'ı |
| 4 | I18N-F1 matris/regresyon, I18N-F2 FINAL (ana oturum) | Tümü |

**Bu kartın çıktısı yalnızca bu belgedir.** Ürün kodu değişmedi, push/deploy yapılmadı; her adım `docs/night-shift/WALKTHROUGH.md`'ye yazıldı.
