# I18N-4 — Admin sunucu dili ve geçiş politikası araştırması

> Durum: araştırma tamam (doc-only). Kod değişikliği bu kartta yapılmadı; §9 uygulama taslağı sonraki kartlara girdidir.
> Kapsam: adminin sunucu varsayılan dilini seçmesi (setup paneli + yetki), web panelden dil ayarı, ziyaretçi kullanıcının gördüğü dil, mevcut guild'ler için geçiş, log/settings DB etkisi.

## TASARIM BAŞKENTİ (değişmez, tüm I18N kartları)

- Tüm komut adları (prefix + slash) **İngilizce** kalacak; açıklamalar ve bot yanıtları kullanıcının dilinde olacak.
- Dil zinciri: **kullanıcı tercihi** (`/language` ile seçer) **> sunucu varsayılan dili** (admin seçer) **> İngilizce**.
- Slash'ta `interaction.locale`, kullanıcı tercihine otomatik kaydedilebilir (ayrıntı ve karar I18N-3'te; bu belgedeki tek temas §5.3).

**Bu belgenin tek cümlelik önerisi:** Sunucu dili, log/settings'e yeni bir küçük `guild_settings(guild_id, language)` tablosunda tutulur; Discord'da `f.setup` paneline yeni bir "Dil" alt görünümü, web'de `SettingsPage`'e bir blok eklenir; mevcut guild'ler geçişte sessizce EN'e düşmek yerine **`tr` olarak backfill edilir** ve tek seferlik çift dilli bir duyuru atılır.

---

## 1. Mevcut durum (kod kanıtlı)

| Konu | Bugünkü hâl | Kanıt |
|---|---|---|
| Bot dili | Tamamı sabit Türkçe; kodda `locale`/`language` kullanımı **sıfır** | repo geneli tarama: `interaction.locale`/`preferred_locale` kullanımı yok (yalnız `docs/slash-migration/supervisor_check.py:91-92,263-265` TR-only uyarısı) |
| Genel guild ayar tablosu | **Yok.** Her modül kendi tablosuna guild bazında yazıyor: `log_settings`, `db_log_settings`, `ticket_settings`, `level_settings`, `suggestion_config`, `private_voice_hubs`… | `core/database.py:52-74` (`TABLE_PRIMARY_KEYS`, hepsi `guild_id` anahtarlı) |
| `log_settings` ↔ `db_log_settings` | İkili senkron: Discord tarafı kanalları, web tarafı şalterleri taşıyor; her yazma ikisine de gidiyor (hata yutulup loglanıyor) | `Commands/administration/setup.py:58-62,80-84`; `web/api/main.py:1681-1693` |
| Reset davranışı | "Fabrika Ayarları" satırı **siliyor**: `DELETE FROM log_settings` + `db_log_settings` | `Commands/administration/setup.py:207-218` |
| Şema (DDL) | Bu tabloların `CREATE TABLE`'ı repoda yok (Oracle'da önceden var). Kolon ekleme deseni: açılışta idempotent `ALTER … ADD`, `ORA-00955` yutulur | `core/database.py:218-219,230-240` (`_ensure_channel_cache_columns`); istisna: `main.py:670-684` registry tablosu |
| Setup paneli girişi | `f.setup` prefix komutu, `@kumiho_check("owner")`; altında 9 seçenekli tek `Select` + her sistem için ayrı kalıcı (`timeout=None`) View | `Commands/administration/setup.py:1400-1413,1494-1521` |
| Web ayarları | `GET /api/settings/{guild}` (şalter+kanal+ticket birleşik), yazmalar `verify_write_access` ile | `web/api/main.py:1520-1575,1667-1731` |

Önemli sonuç: "sunucu dili" için doğal bir ev yok; ya mevcut bir modül tablosuna kolon eklenir ya yeni tablo açılır. §7'de tartışıp yeni tablo öneriliyor.

---

## 2. Admin sunucu dilini nasıl seçer — setup paneli entegrasyonu

### 2.1 Önerilen yüzey (yeni slash komutu yok)

1. `SetupDropdown`'a (`setup.py:1400-1413`, bugün 9 seçenek) tek seçenek eklenir: `🌐 Dil / Language`, `value="language"`. Discord `Select` üst sınırı 25 olduğu için alan sorunu yok; mevcut desen (`SetupMainView` → sistem View'ı) birebir izlenir.
2. Yeni `LanguageSetupView` (kalıcı, `timeout=None` — diğer tüm setup görünümleri gibi):
   - İki seçenekli `Select`: 🇬🇧 English / 🇹🇷 Türkçe; altında "Aktif dil: …" satırı (mevcut `LogToggleView`'deki `**Aktif Kanal:**` deseni, `setup.py:64-72`).
   - Callback: `defer` → `INSERT OR IGNORE INTO guild_settings` → `UPDATE language` → onay embed'i **yeni dilde** (değişimin kanıtı ekranda görülür) + tek satır çift dilli ipucu: *"Kişisel tercihiniz için `/language` · For your personal preference use `/language`"*.
3. Etiket/description metinleri, çözücü (resolver) hazır olduktan sonra adminin kendi dilinde render edilir. Geçiş döneminde etiket çift dilli kalabilir; bu, panelin kendi kendisini açıklayabilmesi için kabul edilebilir tek istisna.

### 2.2 Neden yeni komut değil

- GRUP kart serisinin ruhu komut slotlarını korumak; dil, zaten admin-only bir yapılandırma yüzeyi. `f.setup` tek giriş noktası olarak kalırsa yetki denetimi tek yerde toplanır (§3).
- `/language` kullanıcı komutu (I18N-3) ile ad çakışması da olmaz: biri kişisel tercih, biri sunucu varsayılanı; ikisi de aynı panelde görünür olursa kullanıcı karıştırabilir. Ayrım onay embed'inde tek cümleyle söylenir.

### 2.3 İlk seçimde öneri (seed)

Discord guild'inin kendi ayarı `guild.preferred_locale` (discord.py `Guild` alanı; `en-US`, `tr` vb. döner) admin paneli ilk açtığında **önerilen seçenek olarak işaretlenebilir** — Discord sunucu ayarlarında adminin zaten seçtiği topluluk dili budur, saygı duyulması ucuz bir kazanımdır. Ama sessizce uygulanmamalı: admin onayı + log kaydı (§7.4) şart. Karar sahibi: owner (§8).

---

## 3. Yetki sınırları — "sadece adminler", fiilen ne demek?

### 3.1 Discord tarafı: `f.setup` kapısı

`setup_cmd` `@kumiho_check("owner")` taşır (`setup.py:1511-1513`). Etiket "owner" ama fiilî kapsam `core/checks.py:20-98` (`evaluate_kumiho_permissions`) gereği:

1. Bot sahibi (`OWNER_ID` env) — her zaman geçer.
2. Sunucu sahibi (`guild.owner_id`) — her zaman geçer.
3. `command_permissions` tablosunda `setup` için özel rol/`is_enabled=0` kaydı varsa o — rol yoksa adım 4'e düşülür.
4. `guild_permissions.administrator` olan herkes.
5. Bunların hiçbiri yoksa reddedilir.

Yani bugün paneli **yönetici (Administrator) olan herkes + panelden `setup`'a rol atanmış kişiler** açabiliyor. **Öneri: dil görünümü bu kapının arkasında kalsın, yeni rol tanımı icat edilmesin.** "Sadece adminler" isteği mevcut davranışla zaten karşılanıyor.

⚠️ Mevcut zaaf (yeni görünümde tekrarlanmamalı): alt görünümlerin callback'leri kullanıcıyı yeniden denetlemiyor (`LogToggleView` vb. — `setup.py:53-97`). Panel mesajına her üye tıklayabilir; koruma yalnızca komutu çalıştıran kişinin yetkisine dayanıyor. Dil, tüm guild'i etkileyen tek tıklık bir yazma olduğu için yeni callback'te ucuz bir ikinci denetim önerilir: `evaluate_kumiho_permissions(..., "setup", "owner")` (veya en azından `interaction.user.guild_permissions.administrator`). Diğer görünümlerin sıkılaştırılması bu kartın kapsamı dışı, ayrı kart konusu.

### 3.2 Web tarafı: iki farklı kapı

| İşlem | Kapı | Kim | Kanıt |
|---|---|---|---|
| Ayarları **okuma** | `verify_guild_access` | Token'daki `allowed_guilds` içinde olan; guild sahibi ya da `panel_access_controls`'ta `read`/`write` atanmış kullanıcı/rol; hiçbiri yoksa varsayılan `read` | `web/api/main.py:300-351` |
| Ayarları **yazma** | `verify_write_access` | `guild_permission ∈ {write, owner}` | `web/api/main.py:353-356` |
| Owner-only | `verify_owner_access` | Yalnız guild sahibi | `web/api/main.py:358-361` |

Asimetri notu (kabul edilebilir, belgelemek yeterli):

- Discord'da Administrator olan ama panelde `read` kalan kişi dilini Discord'dan değiştirebilir, web'den değiştiremez.
- Panelde `write` rolü verilip Discord'da admin olmayan kişi web'den değiştirebilir, `f.setup`'ı açamaz (`setup`'a özel rol atanmadıysa).

İkisi de "yetkili" sayılır; dilden öte tüm ayarlar için geçerli mevcut model bu. **Dil için owner-only (`verify_owner_access`) önerilmez** — şalter/kanal yazan `write` kullanıcının dili de yazabilmesi tutarlıdır; Discord tarafındaki Administrator genişliğiyle de daha yakın durur. Okuma kapısı (`read`) yazma için asla yeterli olmamalı — §4'teki endpoint bu yüzden write kapısına bağlanır.

### 3.3 DM / guild dışı

Prefix `f.setup` guild dışında zaten anlamsız (guild tablosuna yazıyor); mevcut akışta DM'de `setup_cmd` guild'siz embed atar ama callback'ler `interaction.guild.id` varsayar — dil görünümü de yalnızca guild bağlamında çalışacak şekilde yazılmalı, DM'de graceful ret. Slash karşılığı bugün yok; eklenirse de aynı kural.

---

## 4. Web panelden dil ayarı ihtimali — evet, desene oturuyor

Mevcut desenle birebir uyumlu, yeni mimari gerekmez:

1. **Okuma:** `GET /api/settings/{guild_id}` yanıtına additive `"language": "en"|"tr"|null` alanı eklenir (eski dashboard alanları yok sayar; `web/api/main.py:1575`). `null` = hiç seçilmemiş → zincirde EN'e düşülür (§6'daki backfill sonrası var olan guild'lerde normalde `null` kalmaz).
2. **Yazma:** Yeni `POST /api/settings/language/{guild_id}` (mevcut toggle/channel/ticket POST'larının yanına, `web/api/main.py:1587,1667,1704`), `verify_write_access` ile. Payload `{ "language": "tr" }`; sunucu tarafında **whitelist doğrulaması** (`"en"|"tr"` dışında 400) — `TOGGLE_COLUMNS`/`CHANNEL_COLUMNS` whitelist deseninin aynısı (`web/api/main.py:1670-1671,1710-1711`). String kolon adını asla istemciden alma.
3. **UI:** `SettingsPage.jsx` (774 satır; bugün log şalterleri + private voice + ticket blokları) içine küçük bir "Sunucu Dili / Server Language" bloğu (iki butonlu seçim). `SettingsModal.jsx`'e eklemek şart değil; sayfa yeterli.
4. **Tek doğruluk kaynağı:** Web de Discord da aynı `guild_settings` tablosuna yazar (§7). `log_settings`/`db_log_settings`'deki ikili senkron borcu buraya taşınmaz — dil tek tabloda, tek satır.

Maliyet notu: dashboard bugün tamamı Türkçe sabit metinli (`SettingsPage.jsx` etiketleri). Dil ayarını web'e koymak, panelin kendisini çok dilli yapmaz; yalnızca botun guild varsayılanını değiştirir. **Panelin kendi dili ayrı iş** (I18N-1 mimari kartı) — bu kartta kapsam dışı, karışıklık olmasın diye panel bloğu çift dilli etiketle çıkar (§2.1'dekiyle aynı gerekçe).

---

## 5. Ziyaretçi hangi dili görür? — kullanıcının kendi tercihi mi, sunucu dili mi?

Tasarım başkenti zinciri net: kullanıcı tercihi > sunucu dili > EN. Ama Discord'da "görmek" tek tip değil; yüzey tipine göre kural değişmezse pratik sorunlar çıkar. Tartışma:

### 5.1 Bire bir yüzeyler (ephemeral yanıt, DM, prefix hata/cevap mesajları)

- **Kural önerisi: zincir aynen uygulanır.** Ziyaretçi kendi `/language` tercihini yaptıysa EN guild'de bile Türkçe görür; yapmadıysa guild dilini görür. Bu, başkentin zaten söylediği şey ve doğru olanı: tercihini beyan etmiş kişiyi sunucu dili ezmemelidir.
- Artı: TR kullanıcı yabancı guild'de botu kendi dilinde kullanabilir; guild'in dili yalnızca "henüz seçim yapmamışların" varsayılanı olur.
- Eksi: Aynı kanalda iki üye botun iki farklı dilde konuştuğunu görür. Prefix komut cevapları kanala herkese açık yazıldığı için bu çelişki görünür olur — ama bu, kişiselleştirmenin doğal bedeli; vazgeçmek zinciri bozar.

### 5.2 Herkese açık / paylaşılan yüzeyler (asıl tartışma burada)

Ticket paneli, başvuru formu embed'i, öneri paneli, seviye atlama duyurusu, çekiliş duyurusu, ses odası isimleri, **log kanalına giden embed'ler**: Discord tek mesaj gönderir, herkese aynı payload gider. Burada:

- **Kullanıcı tercihi baskın olamaz** — teknik olarak imkânsız (izleyici başına mesaj yok) ve akılcı da değil: paneli kim yenilerse (butona basan ilk kişi) dil herkes için değişirdi; kalıcı view'lar (`setup.py`'deki gibi `timeout=None`) her etkileşimde kendini yeniden çizdiği için dil titrerdi.
- **Öneri — "yüzey kuralı":** Paylaşılan yüzeylerde yalnızca **sunucu dili** (yoksa EN) kullanılır. Zincir bire bir yüzeyler için geçerlidir; paylaşılan yüzeyler zincirin istisnası değil, tanımıdır: orada "kullanıcı" tek kişi değildir.
- Log embed'leri de bu kategoridedir: log, personele yönelik ortak kayıttır; olayı tetikleyen üyenin tercihi log dilini belirlememeli (denetim tutarlılığı). §7.3.

### 5.3 `interaction.locale` otomatik kaydının zincire etkisi (I18N-3 ile kesişim)

Başkent: slash'ta `interaction.locale` alınıp kullanıcı tercihine kaydedilebilir. Bunun ziyaretçi davranışına sonucu: **hiç `/language` dememiş bir ziyaretçi bile ilk slash kullanımında Discord istemci diliyle kişisel tercih kazanır.** Etkiler:

- Artı: TR guild'de Discord'u İngilizce kullanan ziyaretçi, bot cevaplarını EN görür — kendi ortamına uyar.
- Eksi / dikkat: Bu, pratikte "sunucu dili"nin yalnızca prefix komutlarında ve hiç slash kullanmamış üyelerde devrede olması demek. Guild dilinin etkisi sanıldığından daralır; admin panelden dili `tr` yapsa bile üyelerin çoğu istemci dilini görür. Bu yanlış değil ama **adminin beklentisiyle çelişebilir** ("dili Türkçe yaptım, herkes İngilizce görüyor"). Panel onay metni bunu tek satırla açıklamalı (örn. *"Üyeler `/language` ile kendi dilini seçebilir"*).
- Karar burada değil (I18N-3); bu belge yalnızca admin beklentisi açısından bayrak koyar: otomatik kayıt uygulanırsa sunucu dili, §5.2'deki paylaşılan yüzeylerde hâlâ tek belirleyici olduğu için önemini korur.

### 5.4 Özet matris

| Yüzey | Kazanan dil | Gerekçe |
|---|---|---|
| Ephemeral slash yanıtı, hata mesajı | Kişisel tercih > guild > EN | Tek izleyici |
| DM yanıtları | Kişisel tercih > guild > EN | Tek izleyici; guild bağlamı yoksa kişisel > EN |
| Prefix komut cevabı (kanalda açık) | Kişisel tercih > guild > EN | Zincir; çelişki kabul edilir |
| Ticket/form/öneri panelleri, seviye & çekiliş duyurusu, oda isimleri | **Guild dili** > EN | Tek payload, çok izleyici |
| Log embed'leri (mod/msg/…) | **Guild dili** > EN | Ortak denetim kaydı, §7.3 |
| Setup paneli (adminin kendisi) | Komutu çalıştıranın zinciri | Admin kendi dilinde yönetmeli; ama panel, ayarlanacak dili temsil ettiği için onay embed'i yeni dilde (§2.1) |

---

## 6. Mevcut guild'ler için geçiş: varsayılan EN olursa ne olur?

### 6.1 Bugünkü gerçek

Bot bugün **tamamen Türkçe** ve mevcut guild'ler/kullanıcılar bu hâliyle alışmış durumda. Zincirin son halkası EN olduğu için, hiç ayar yapmamış bir guild'de satır yoksa dil EN'e düşer. Geçiş kartında hiçbir şey yapılmazsa:

- Mevcut TR guild'ler bir gecede EN'e döner: adminler `f.setup` panelini okuyamaz olur, üyeler şaşırır, "bot bozuldu" algısı ve terk riski.
- Kişisel tercih hiç kaydedilmemiş üyeler (hepsi — bugün tercih kavramı yok) korummasız kalır; zincirin ilk halkası geçiş anında boştur.

### 6.2 Önerilen politika: mevcut guild'leri `tr` backfill et

1. **Backfill (tek seferlik, idempotent):** i18n motoru canlıya çıkarken, bilinen tüm guild'lere `language='tr'` satırı yazılır. "Bilinen guild" = herhangi bir ayar tablosunda satırı olanlar (`log_settings ∪ db_log_settings ∪ ticket_settings ∪ level_settings ∪ suggestion_config ∪ private_voice_hubs`) **veya** botun o an üye olduğu guild'ler (`bot.guilds` açılış süpürmesi). İkisi birlikte en güvenlisi.
2. **Yeni guild'ler:** Satırı olmayan guild zincirde EN'e düşer (başkent gereği). İsteğe bağlı §2.3'teki `preferred_locale` önerisi admin ilk panelde görebilir.
3. **Tek seferlik işareti:** Backfill'in tekrar koşulup koşulmaması bir sürüm damgasıyla izlenmeli (örn. `guild_settings`'e dokunmayan, açılışta bir kez çalışan süpürme + log satırı; desen için `core/database.py:230-240` idempotent ensure örneği). Aksi hâlde her açılışta, yönetimin bilinçli EN seçtiği guild yanlışlıkla TR'ye çekilebilir — backfill yalnızca **satırı olmayan** guild'e yazdığı için bu zaten güvenli, ama yine de tek seferlik niyet loglanır.
4. **Kapsam dışı kalan guild'ler:** Hiçbir ayar satırı olmayan ve bot o an çevrimdışıyken çıkan guild backfill'i kaçırır — ama zaten botu fiilen kullanmayan guild'dir; EN görmesi kabul edilebilir, §8'e açık soru olarak not düşüldü.

Reddedilen alternatif: *"EN varsayılan kalsın, mevcutlar duyuruyla alışsın"* — sessiz dil değişimi, kullanıcının alıştığı arayüzü elinden alır; duyuru okunmasa bile etki olur. Backfill'in maliyeti tek `INSERT OR IGNORE` süpürmesidir; kazancı geçişin görünmez olmasıdır.

### 6.3 Geçiş mesajı (taslak)

Hedef: her guild'e **bir kez**, botun yazabildiği ilk uygun kanala. Kanal seçim sırası önerisi: sistem kanalı (`guild.system_channel`) varsa o; yoksa ayarlı mod log kanalı; yoksa guild sahibine DM. İzin yoksa sessizce geç (hata spam'i üretme). Metin çift dilli — mesajın kendisi de geçişin kanıtı:

> 🌐 **Dil seçimi geldi / Language selection is here**
> Bot artık **[Sunucu dili]** ile konuşacak; komut adları aynı kaldı, `/language` ile kendi dilinizi ayrıca seçebilirsiniz.
> The bot will now speak **[server language]**; command names stay the same, and you can pick your own language with `/language`.

Zamanlama: backfill ile **aynı dağıtımda** atılır; duyurudan önce EN cevaplar görmeye başlanmamalı (yani duyuru, yeni dil davranışının ilk görüldüğü andır). Kişisel tercihini erken ayarlayan küçük bir kitle için mesajdaki köprü cümlesi yeterlidir.

### 6.4 Saklı içerik çevrilmez — admin beklentisi yönetimi

Dil değişimi yalnızca **bundan sonra üretilecek** bot metinlerini etkiler. Zaten yazılmış TR içerik yerinde kalır:

- Hızlı kurulumla açılmış kanal isimleri (`setup.py:157-167`: "📝-mesaj-log" vb.) — yeni dilde hızlı kurulum tekrar çalıştırılırsa Discord'da kanal **yeniden adlandırılmaz**, yeni kategori/kanallar açılır (mükerrer riski). Belgede admini uyarmak gerekir; otomatik rename bu kartın işi değil.
- Ticket panel başlığı/açıklaması varsayılanları (`setup.py:338-340` TR) ve kayıtlı `panel_title`/`panel_desc` değerleri.
- Form başlıkları, öneri kanalı metinleri gibi DB'ye yazılmış kullanıcı/admin içerikleri.

Paneldeki dil onay embed'ine tek satır not önerisi: *"Mevcut kanallar ve kaydedilmiş metinler olduğu gibi kalır."*

---

## 7. Dil seçiminin log/settings DB'sine etkisi

### 7.1 Önerilen tablo: `guild_settings(guild_id PK, language VARCHAR2(10))`

| Ölçüt | Yeni `guild_settings` tablosu (önerilen) | `log_settings`'e kolon |
|---|---|---|
| Alan sahipliği | Dil, log modülünün değil guild'in ayarıdır; ticket/level tablolarıyla aynı desen (`core/database.py:64-67`) | Log reset'i (`DELETE FROM log_settings`, `setup.py:210`) dili de siler — kullanıcı logları sıfırlayıp dili kaybetmeyi beklemez |
| Senkron borcu | Tek tablo, tek yazıcı kuralı (Discord+web aynı tablo) | `log_settings`↔`db_log_settings` ikili senkronuna bir kolon daha; kanal kolonlarında görünen asimetri (`web/api/main.py:1704-1731` yalnız `log_settings`'e yazar) burada da tekrarlanır |
| Satır varlığı | `INSERT OR IGNORE … (guild_id)` deseni her yerde hazır (`setup.py:176`, `web/api/main.py:1682`) | Her modül satırı ayrı yaratıyor; dilin tek sahibi olmalı |
| `TABLE_PRIMARY_KEYS` kaydı | `guild_settings: [guild_id]` eklenir (`core/database.py:52-74`); Oracle MERGE upsert'i bu listeyi kullanıyor (`core/database.py:294`) | Değişiklik gerekmez |

Değer `VARCHAR2(10)`: Discord locale dizgileri (`en-US`, `en-GB`, `pt-BR`…) kısa; ama **kaydedilen değer normalize edilmiş kod olmalı** (`en`/`tr`), ham locale değil. Çözücü, `interaction.locale` veya `guild.preferred_locale` geldiğinde taban dil koduna indirger (bilinmeyen taban → zincirde bir alta düş). Böylece katalog anahtarı (I18N-1) ile depolanan değer hep aynı uzayda olur.

Şema oluşturma: repoda bu tabloların DDL'i yok (§1); yeni tabloda iki yol var — (a) açılışta `CREATE TABLE IF NOT EXISTS` + idempotent ensure (`main.py:670` deseni), (b) migration kartına bırakılan manuel DDL. **Bu belge yalnızca önerir; DDL kararı ve zamanlaması I18N-5 (göç planı) kartına aittir.** Var olan tablolara kolon eklenmeyecek olması, canlı Oracle'a dokunma yüzeyini en aza indirir.

### 7.2 Reset etkileşimi

- Log "Fabrika Ayarları" dili **silmez** (ayrı tablo = doğal bağışıklık). Bu bir özellik: admin logları sıfırlasa bile sunucu dili kalır; panel metninde belirtilirse sürpriz olmaz.
- Dilin kendi "sıfırla" davranışı gerekmez: varsayılana dönmek, adminin panelden EN seçmesiyle aynı şeydir. Satır silmek = EN'e düşmek, ama sessiz bir satır silme yolu bırakmamak daha iyidir (kazara reset → toplu dil değişimi).

### 7.3 Log kayıtlarına etkisi

- **Tarihsel loglar değişmez:** DB log satırları ve o an üretilmiş embed metinleri olay anındaki dilde kalır; geriye dönük çeviri yok (hem maliyetli hem denetim kaydının sadakati açısından yanlış).
- **Yeni log embed'leri:** §5.2 yüzey kuralı gereği guild dilinde yazılır — olayı tetikleyen üyenin kişisel tercihi loga sızmaz. Böylece log kanalı tek dilde tutarlı kalır.
- **Log satırına dil kolonu eklenmez:** Log satırları ağırlıklı kod/ID taşır; insan metni `details` alanında. Okuyucuya faydası olmayan bir kolon, her insert'e yük bindirir. Dil değişiminin kendisi olay olarak kaydedilir (aşağıda), satır bazında dil damgası gerekmez.

### 7.4 Dil değişiminin denetimi (audit)

Değişiklik, mevcut kanallarla loglanır; yeni audit tablosu gerekmez:

- Discord panelinden değişimde: ayarlıysa mod log kanalına *"Sunucu dili {eski} → {yeni} ({actor})"* embed'i (yeni dilde + çift dilli başlık).
- Web panelinden değişimde: aynı kayıt web tarafında da yazılmalı (aynı tabloya yazan iki yüzeyden biri sessiz kalırsa denetim eksik olur). Pratik yol: değişimi yapan yüzey, log embed'ini Discord botu üzerinden değil doğrudan kanalına yazamaz — web API bot token'ıyla mesaj atabildiği için (`web/api/main.py:1636-1637` REST deseni) mümkün; ama sadelik için ilk sürümde web değişimi yalnızca DB'ye yazıp loglamayı sonraki iyileştirmeye bırakmak da savunulabilir. §8 açık soru.
- Kayıt yoksa (log kanalı ayarlanmamış guild) değişiklik yine başarılı olur; loglama best-effort, akışı bloklamaz (mevcut senkron hata desenleriyle tutarlı: `setup.py:61-62`).

### 7.5 Performans / okuma yolu

Bugün her panel callback'i taze `fetchone` yapıyor; önbellek katmanı yok. Çözücü de etkileşim başına tek sorgu yapacak (`guild_settings` PK lookup'ı) — mevcut desenle aynı maliyet sınıfı. İleride önbellek eklenirse tek kural: **dil değişimi cache'i anında geçersiz kılar** (değişimi yapan callback kendi guild cache'ini düşürür), yoksa admin "yaptım ama olmadı" görür.

### 7.6 Kullanıcı tercihi tablosuyla ilişki (I18N-3)

İki tablo ayrıdır ve birbirine yazmaz:

- `guild_settings.language` — adminin seçtiği varsayılan; kullanıcı tablosuna **kopyalanmaz** (kopyalanırsa ziyaretçi guild diline kilitlenir, §5.1'deki esneklik ölür).
- Kullanıcı tablosu (I18N-3'ün konusu) — çözücünün ilk halkası; `interaction.locale` otomatik kaydı oraya yazılır (§5.3).
- Çözücü sırası: kullanıcı satırı → `guild_settings` satırı → EN. Satır yokluğu her düzeyde "bir alta düş" demektir; hata değil.

---

## 8. Karar gerektiren açık sorular (owner)

1. **Backfill kapsamı:** §6.2'deki gibi "herhangi bir ayar satırı olan + botun üye olduğu" guild'lerin tamamı `tr` mi? (Öneri: evet.)
2. **`guild.preferred_locale` seed'i:** Panelde önerilen seçenek olarak göstermek yeterli mi, yoksa yeni guild'de admin hiç seçmeden otomatik mi uygulanmalı? (Öneri: göster, uygulama onayla.)
3. **Yüzey kuralı (§5.2):** Paylaşılan yüzeylerde guild dilinin kazanması onayı — zincirin tek istisnası olarak standartlaştırılacak mı?
4. **Web'den değişimde audit logu:** İlk sürümde DB-only mi, yoksa REST ile mod log kanalına mesaj da ilk sürüme dahil mi?
5. **Geçiş duyurusu kanalı:** Sistem kanalı → mod log → sahip DM sırası uygun mu (§6.3)?
6. **`interaction.locale` otomatik kayıt** (I18N-3 kararı) uygulanırsa panel onay metnine §5.3'teki açıklama satırı eklenecek mi?

---

## 9. Uygulama taslağı (sonraki kartlara girdi — bu kartta kod yok)

Sıra önerisi (her adım kendi kartı; DDL adımı I18N-5 göç planına bağlanır):

1. **Çözücü + tablo:** `guild_settings` ensure (idempotent, `core/database.py:230-240` deseni), `TABLE_PRIMARY_KEYS` kaydı, `resolve_language(user_id, guild_id)` yardımcısı (kullanıcı → guild → `en`; bilinmeyen kod indirgeme). Test: zincir önceliği + satır yokluğu + normalize birim testleri.
2. **Discord paneli:** `SetupDropdown`'a "Dil" seçeneği + `LanguageSetupView` (§2.1), callback'te ikinci yetki denetimi (§3.1 uyarısı), onay embed'i yeni dilde. Test: yetkisiz üye tıklaması reddi, `INSERT OR IGNORE`→`UPDATE` akışı.
3. **Web:** `GET /api/settings/{guild}`'e `language` alanı + `POST /api/settings/language/{guild_id}` (`verify_write_access`, whitelist 400), `SettingsPage.jsx`'e dil bloğu. Test: `read` kullanıcısına 403, geçersiz dil 400, geçerli yazma 200 (mevcut settings test desenleriyle aynı).
4. **Backfill + duyuru:** Tek seferlik idempotent süpürme (§6.2) ve çift dilli duyuru (§6.3), aynı dağıtımda. Test: satırı olan guild `tr`, olmayan `en`; süpürme ikinci koşuda mevcut EN seçimini ezmez.
5. **Yüzey kuralı uygulaması:** Paylaşılan yüzey üreticileri guild dilini, bire bir yanıtlar zinciri kullanacak şekilde bağlanır (asıl i18n motoru I18N-1/2/3 kapsamı; burası yalnızca hangi çözümün çağrılacağını belirler).

---

*Araştırma kartı I18N-4 (t_847504b5). Kaynaklar: `Commands/administration/setup.py`, `core/checks.py`, `core/database.py`, `web/api/main.py`, `web/dashboard/src/pages/SettingsPage.jsx`, `main.py`. Push/deploy yok, ürün kodu değişmedi.*
