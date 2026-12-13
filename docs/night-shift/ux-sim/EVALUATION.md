# UX-EVAL — Persona bulguları doğrulama + FIXLIST (kaynak erişimli değerlendirici)

Görev: 5 kor persona raporunu (`persona-p1..p5-report.md`) kaynak kodla tek tek doğrulamak, gerçek kusurları (A) ayırmak, persona yanılgısı (B) ve snapshot artefaktını (C) işaretlemek, fix kartlarına hazır FIXLIST üretmek. **Bu dosyada ürün kodu değişikliği yoktur; yalnız bu değerlendirme + WALKTHROUGH satırı.**

Sınıflar: **A** = gerçek kusur (kullanıcı yüzeyinde yanlış/eksik/çelişik bilgi veya bozuk akış) · **B** = persona yanılgısı (yüzey doğruydu) · **C** = snapshot artefaktı (üreteç o yüzeyi render etmedi; ürün kusuru değil, harness v2 notu).
Şiddet: **1** = günlük işi bloklar · **2** = sürttürür/yanıltır, iş tamamlanamaz ya da yanlış anlaşılır · **3** = kozmetik. **Şiddet-1 bulgu yoktur** — çekirdek akışların hiçbiri tamamen kırık değil; ama aşağıda 6 kök neden sev-2 düzeyinde çok sayıda yüzeyi kirletiyor.

## YÖNTEM + SAYISAL KAPSAM

- `Commands/` + `core/` altında `description=` içeren 424 satır tarandı: **91 TR literal, 51 EN literal, 51 katalog-anahtarı (`locale_str`/cmd.*), 221 çok-satırlı/diğer**. Yani literal açıklamaların ~142'si tek dile sabitlenmiş; hangisi doğruysa öteki dilde yanlış görünür.
- `cmd.*.help` anahtarı: TR=EN=DE **110'ar**, parite tam (eksik çeviri yok) — sorun anahtar *kapsaması* ve *isim uzayı* (aşağıda M1/M2).
- Dekoratör `name=` düğümü (alt sınır; çok satırlı tanımlar eksik sayılır): 249, farklı çıplak (bare) isim 156, **>1 düğüme sahip çıplak isim 64**.

### Kök neden birleştirmesi

**M1 — `cmd.<çıplak-isim>.help` düz isim uzayı + kapsam açığı.** Yardım özeti `_cmd_help_summary` (`main.py:98-105`) yalnız çıplak komut adıyla `cmd.{name}.help` arar; anahtar yoksa `short_doc`'a (description literaline/docstring'e) düşer. Discord slash çeviricisi `KumihoTranslator` (`main.py:589-614`) da aynı eksik anahtarda `None` döner → Discord orijinal literal dili korur. Sonuç: anahtarı olmayan her komut iki dilden birinde yanlış/tek dilde görünür. Örnek eksikler: `cmd.level.help`, `cmd.rank.help`, `cmd.language.help`, `cmd.form.help`, `cmd.set.help`, `cmd.reward_add.help`, `cmd.start.help`, `cmd.end.help` (110 anahtar / 156 çıplak isim; kapsanan çıplak isim yalnız 49).

**M2 — Çıplak isim çakışmaları (parent'siz anahtar).** Aynı çıplak isimde birden çok düğüm (64 isim; `add`×9, `remove`×9, `create`×7…) aynı `cmd.*.help` anahtarını paylaşır. Doğrudan kanıtlar: `cmd.liste.help` hem `kayit liste` (`Commands/administration/moderation.py:1832`) hem `yetki liste` (`Commands/administration/permissions.py:465`) için kullanılıyor; `cmd.olustur.help` = "Sunucuda yeni bir metin kanalı oluşturur" (kanal `olustur`, `moderation.py:1670`) ama `form olustur` detay sayfasında da bu metin çıkıyor (`Commands/forms.py:1150`); `cmd.leaderboard.help` = "en zengin üyeler" (`Commands/economy.py:2744` `wallet leaderboard`) ama üst düzey `leaderboard` grubu da (`Commands/leveling.py:1294`) aynı özeti alıyor. Registry'de çift *üst düzey* kayıt ayrıca var: iki ayrı cog'da `name="leaderboard"` (biri `wallet` alt komutu, biri hibrit grup) — bkz. E21.

**M3 — Docstring `.help` bypass'ı.** `send_command_help` (`main.py:461`): `command.help` doluysa yerelleştirilmiş özet yerine **docstring aynen** kullanılır. `send_group_help` (`main.py:424`) aynı şekilde `group.help` docstring'ini ham basar. Docstring'ler çoğunlukla İngilizce yazıldığı için kategori listesi TR iken detay sayfası EN çıkar (kanıt: `Commands/economy.py:1041` TR `description=` + `:1044` EN docstring `"Claims your daily reward."`). Aynı bypass iç notları da kullanıcıya sızdırır (`Commands/economy.py:1392`, `Commands/fun.py:1062`: "Prefix-only: no new hybrid node…100 global slash limit.").

**M4 — `help.*` TR değerleri çevrilmemiş.** `locales/tr.json`'da 33 `help.*` anahtarının **21'i EN ile birebir aynı**: `help.title`, `help.welcome_body`, `help.category_option_description` ("{count} commands in {category}."), `help.no_description`, `help.group_no_description`, `help.footer_hint`, `help.syntax_format` vb. (`main.py:371-372` landing bunları basar.)

**M5 — Kategori haritası eksik.** `_HELP_CATEGORY_KEYS` (`main.py:76-87`) 10 kategori eşler; cog kategorileri 9 tanedir ve yalnız **`Destek ve İletişim`** (`Commands/tickets.py:759,766`) haritada yoktur (`main.py:90-95` bilinmeyeni ham döndürür) → EN yardımda ham TR kategori adı.

**M6 — View'larda sabit/cihazsız (loc'suz) metinler.** (a) Sabit çift-dilli ya da tek-dilli literal dizeler: dil paneli başlığı/gövdesi (`Commands/administration/language.py:271,276,278`), `setup.language.*` (5 anahtar EN=TR çift dilli) ve `setup.main.opt_language_*` EN'de bile çift dilli (`locales/en.json`). (b) **`loc` geçilmeden kurulan view'lar**: `TicketSetupView/FormSetupView/ForumSetupView/GiveawaySetupView/LevelSetupView/VoiceSetupView/SuggestionSetupView/LogSetupView/AutoModSetupView` — 9 yerde `View(self.bot)` kalıbı (`Commands/tickets.py:896`, `formları…` bkz. E17) ve `_initial_loc(None)` varsayılanı TR (`Commands/administration/setup.py:14-20`). Embed gövdesi doğru dilde iken butonlar TR kalır. (c) Modpanel buton etiketleri sabit EN literal (`Commands/administration/moderation.py:2473-2541`: "Kick", "Mute/Unmute"…).

## BULGU TABLOSU

| ID | Persona+Görev | Sınıf | Şid. | Kanıt (kod:satır + rapor alıntısı) | Önerilen minimal fix (yalnız A) | Dokunulacak dosyalar |
|---|---|---|---|---|---|---|
| E1 | P1-6, P2-1, P3-1, P4-3: yardım açılışı TR sunucuda EN | **A** | 2 | `locales/tr.json` `help.title/welcome_body/category_option_description` = EN (21/33 aynı). Rapor: "❓ Interactive Help Center ❓", "16 commands in Gelişim ve Ekonomi", "Welcome! Use the selection box menu…" (`main.py:371-372` basar). Kök: M4. | 21 `help.*` TR çevirisi (tr.json yalnız). | `locales/tr.json` |
| E2 | P1-2/3/5, P3-2/6, P5-2/4: detay sayfasında EN açıklama (liste TR) | **A** | 2 | `main.py:461` docstring bypass'ı; `main.py:424` grup sayfası. Örn. `economy.py:1044` docstring EN; `leveling.py:866` grup docstring EN ("Open the setup panel for admins…"). Rapor: "`/daily`: Claims your daily reward." / "`f.level`: Open the setup panel…" Kök: M3 (+M1). | `send_command_help/send_group_help`'ta önce `cmd.*.help`/yerel özeti kullan, docstring'i yalnız anahtarsız fallback yap; ya da docstring'leri çeviri-anahtarına bağla. | `main.py` |
| E3 | P1-4, P4-7, P5-4: `level`/`rank`/`reward_add` tek-dil açıklama | **A** | 2 | `cmd.level.help`/`cmd.rank.help`/`cmd.reward_add.help` yok (110 anahtar listesinde yok). `leveling.py:863` level grup `description=` TR literal, `:866` docstring EN — TR'de EN görünür, EN'de grup özeti TR literal'e düşer. `reward_add`: `leveling.py:898` TR literal vs `:905` EN docstring. Kök: M1. | Eksik `cmd.*.help` anahtarlarını ekle (tr/en/de): level, rank, set, start, end, reward_add, channel vb. | `locales/tr.json`, `locales/en.json`, `locales/de.json` |
| E4a | P3-1, P4-6: warn detay sayfası "warn add/remove No description" | **C** | — | Snapshot `warn`'ı grup sayfası çizer (SURFACE-tr:1587-1592). Kodda üst-düzey `warn` hibrit komuttur (`moderation.py:1029-1047`, alt komutsu yok); `warn add/remove` gerçekte **log şalterleri**dir (`Commands/administration/settings.py:186-194` `log warn add/remove`, `db_settings.py:231-239`)._snapshot alt-komutları çıplak isimle düzleştiriyor._ | Harness v2: alt-komut sayfalarını parent yolu ile göster ya da yalnız üst-düzey komutları detay sayfasına al. | `docs/night-shift/ux-sim/snapshot.py` (fix kartı değil, harness notu) |
| E4b | P3-1, P4-6: gerçek `f.help warn` TR'de EN docstring | **A** | 3 | `moderation.py:1045` docstring `"Warn a user and record it in the database."` + `main.py:461` bypass. Rapor alıntısı P4-6'daki düz warn sayfasından: "The detailed warn page on its own is unhelpful — 'No comprehensive description provided.'" (o kısım E4a artefaktı; düz sayfa EN docstring'i gösterir). | E2 fix'i bunu da kapsar; ek olarak warn docstring'ini kısalt/çeviri-anahtarına bağla. | `main.py`, `Commands/administration/moderation.py` |
| E5 | P4-1, P4-2: dil paneli + setup dil satırı her dilde çift dilli | **A** | 2 | Sabit literal: `language.py:271` `"Şu an: …"`, `:276` `"Bir dil seç… / Pick a language…"`, `:278` title `"🌐 Dilin / Your language"`. `setup.language.*` 5 anahtar ve `setup.main.opt_language_*` EN'de de çift dilli (en.json'da EN=TR). Rapor P4-1: "🌐 Dilin / Your language", "Şu an: English (tercihin / your preference)…". Kök: M6a. (Tur *öncesi* dil kapısının çift dilli olması tasarım gereği — bkz. B3.) | Bu dizeleri `lang.*`/`setup.language.*` anahtarlarına al, EN değerleri tek-dilli yap; panel başlığını/gövdesini seçili dile göre bas. | `Commands/administration/language.py`, `locales/*.json`, `Commands/administration/setup.py` |
| E6 | P4-2, P2-4: ortamda "[internal detail hidden]" satırları | **C** | — | Snapshot scrub'ı: `snapshot.py:335-346` gizli-ad listesi, `:816-834` uygulama. Gerçek EN setup satırı: `setup.main.opt_automod_label` EN="AutoMod" (en.json). SURFACE-tr:311/400/448 kategori başlıkları da scrub yemiş. | Harness v2: scrub yalnız kod-benzeri bağlamda (backtick içi) uygula; render başlık/etiketlere dokunma. | `docs/night-shift/ux-sim/snapshot.py` (harness notu) |
| E7a | P2-1, P4-2: setup alt görünümleri ve kapanış yok | **C** (alt görünümler) + **A** (ana menüde durum/kapanış yok) | 3 (A kısmı) | 10 sistemin alt view'ı kodda var: `setup.py:2144-2182` (log/ticket/voice/level/form/suggestion/automod/forum/giveaway/language dalları). Snapshot yalnız ana menüyü render eder (snapshot STRINGS `panel_setup`). A kısmı: ana menü hangi sistemin kurulu olduğunu göstermez, global "bitti" kavramı yoktur (her sistem bağımsız). Rapor P2-1: "kurulumun bittiğini söyleyen kapanış mesajı yok". | Ana menü embed'ine sistem-durum özeti satırı (kurulu/kurulu değil) ekle; alt view'ların mevcut "saved/quick_done" embed'leri zaten var. | `Commands/administration/setup.py` |
| E8 | P2-2, P4-5: log tür adları TR token, detay "Safely performs…", alt komutlar "No description." | **A** | 2 | Tür anahtarları TR sabit: `settings.py:74-78` `{"mesaj","ses","uyari","ticket","mod","basvuru","davet","sunucu","rol"}` — EN admin de komuta TR token yazar, EN alias yok. Docstring `:72` EN + tür listesi TR. Alt-komut özetleri `cmd.set.help` yok → M1 fallback `help.no_description` (o da TR'de EN, E1). Rapor: "`log set` - Sets the channel… (types: mesaj, ses, uyari…)" / "Safely performs the log operation". | `log set` tür sözlüğüne EN alias ekle (message/voice/warning/…→aynı kolon), geçersiz-tür mesajında iki dili de listele; `cmd.set.help` anahtarı ekle. | `Commands/administration/settings.py`, `locales/*.json` |
| E9 | P2-2, P2-7, P4-5: "kaydedildi" onayı görünmüyor | **C** | — | Onay kodda var: `settings.py:88` `logsys.log_set_ok` ("✅ **{type} Log** kanalı başarıyla {channel} olarak ayarlandı."). Snapshot komut çalıştırmaz. Akış-akış tablo aşağıda (Tema 2). | — (harness v2: sabit sonuç örneklerini fixture'a ekle) | — |
| E10 | P2-3, P3-1, P4-6: modpanelde **Warn butonu yok** | **A** | 2 | `ModPanelView` 9 buton: `moderation.py:2473-2541` (Kick/Ban/Softban/Mute/Unmute/Unban/Purge/Nuke/Lock/Slowmode) — warn yok. Panel metni "aşağıdaki butonlardan seçin" der. Warn komutu ayrı var (`:1029`) ve sonuç embed'i var (`:1080-1092` `mod.warn_done_*`). Rapor P3-1: "Uyarı butonu yok… İki kapı da kapalıydı" (komut kapısı E4a artefaktı; gerçekte komut çalışır). | Panele "⚠️ Warn" butonu ekle: üye-select → `ReasonModal` → mevcut `_show_confirm`/warn kaydı + `warn_done` embed'i. Buton etiketlerini de `mod.*` anahtarlarına al (M6c, TR panelde EN etiket sorunu). | `Commands/administration/moderation.py`, `locales/*.json` |
| E11 | P3-5, P3-6, P3-1: panel içi akışlar (purge onayı, timeout modalı, sonuç mesajları) görünmüyor | **C** | — | Kodda var: `_show_confirm` `moderation.py:2037`, `ReasonModal:2225`, `TimeoutModal:2257` (dk+gerekçe→özet önce onay `:2294-2295`), `PurgeModal:2300` (`summary_purge:2326`), sonuçlar `timeout_done:715`, `purge_done:859`. Snapshot yalnız panel girişini render eder. Komut yolu `/purge` onaysız çalışır ve `amount=None`'da kullanım+panel embed'i döner (`:825-834`) — bu kısım tasarım gereği, bkz. B2. | — | — |
| E12 | P3-6: timeout süresi alanı EN adı "minutes", birim belirsiz | **A** | 3 | Kullanım docstring literal: `moderation.py:635` "`/timeout timeout user:@member minutes:10 reason:reason`". Slash parametre adı Discord'da `minutes` olarak kalır (describe yerelleşir ama parametre *adı* çevrilemez — `main.py:586-603`). Rapor: "süre alanının yanında birim yazmıyor… 'minutes' İngilizce kalmış". | Docstring kullanım satırına birim notu ekle ("minutes = dakika"); slash parametre açıklamasına da birim yaz (describe zaten locale_str). Kabul edilebilir sınır: parametre adı sabit. | `Commands/administration/moderation.py` |
| E13 | P3-3, P4-4: yetki/cooldown hatası yol gösterir ama "yetki kimde, nasıl alırım" demez | **A** | 3 | Metinler yerelleştirilmiş ama içerik ham: `errors.missing_permissions_body` = "…şu yetki(ler) gerekiyor: {perms}." + help ipucu; özel-rol varyantı `errors.permission_denied_body` rol adı bile saymaz. Örn. `kick_members` adı Discord ham çevirisiyle basılır. Rapor P3-3: "bu yetkinin kimde olduğunu… söylemiyor". | Hata embed'ine tek satır ekle: Discord yetki adını okunur etikete çevir (örn. kick_members→"Üyeleri At") ve "bu yetki şu role aitse yöneticinden iste" yönlendirmesi. | `locales/*.json`, hata embed'ini kuran yer (`main.py` hata yolu) |
| E14 | P4-4: cooldown hatası `f.help kick` diyor | **B/C** | — | Snapshot hata örnekleri tek fixture bağlamıyla (kick) render edildi; kodda ipucu komutu bağlama göre kurulur. Gerçek kusur kanıtı yok. | — | — |
| E15 | P2-4: **özel karşılama mesajı ayarı yüzeyi yok** | **A** | 2 | Karşılama sabit: `core/onboarding.py:177` `build_welcome_embed` sabit metin; kanal otomatik seçilir `:268` `pick_welcome_channel`. Ayarlanabilir welcome metni/kanalı anahtarı/kolonu **yok** (grep: `welcome_channel\|welcome_message\|set_welcome` 0 sonuç). Setup'ın 10 sistemi arasında karşılama yok (`setup.py:2144-2182`). Snapshot'ın kaçırdığı bir şey değil — yüzey üründe de yok. Rapor P2-4: "Başarısız… Ayar yüzeyine ulaşamadım". | Minimal: setup'a "Karşılama" sistemi — metin (varsayılan: mevcut sabit) + kanal seçimi, DB kolonu ile; `build_welcome_embed` guild ayarını okur. | `Commands/administration/setup.py`, `core/onboarding.py`, `core/database.py` (kolon), `locales/*.json` |
| E16 | P2-5: "sorumlu yardımcısı yap" hazır yolu yok | **B** | 3 | Yüzey doğru anlatır: `yetki rol-ekle` komut-başı yetki verir (`cmd.rol-ekle.help`), `yetki panel-ekle` web paneli içindir (`cmd.panel-ekle.help`). Persona'nın beklediği "tek seçimle moderatör yap" diye bir vaat yüzeyde yok. Not: yeni kart istenirse özellik olarak açılabilir. | — | — |
| E17 | P4-2, P5-2, P5-6: setup alt-view butonları EN sunucuda TR | **A** | 2 | View `loc`'suz kuruluyor: `Commands/tickets.py:896` `TicketSetupView(self.bot)`; aynı kalıp 9 yerde (`automod.py:320`, `forms.py:1078`, `forums.py:412`, `giveaways.py:341`, `leveling.py:895`, `private_voice.py:635`, `suggestions.py:340`, `tickets.py:896`, `settings.py:67`). `_initial_loc(None)` → `"tr"` (`setup.py:14-20`). SURFACE-en:3797-3800: embed EN iken butonlar "💾 Kaydet / ✨ Hızlı Kurulum / 📩 Destek Paneli Gönder". Doğru yol örneği: `setup.py:2150` dropdown'dan `loc=loc` ile açılır — yalnız doğrudan komut girişleri bozuk. Kök: M6b. | 9 kurulum noktasında çözülmüş `loc`'u view'a geçir (fonksiyon zaten `loc` hesaplıyor: ör. `tickets.py:882`). | yukarıdaki 9 dosya |
| E18 | P2-2: ticket metni "Web Dashboard üzerinden yapılandırılır" diyor, halbuki bot-içi setup var | **A** | 3 | `ticket.setup_description` (tr/en) Web Dashboard'a yönlendirir; ama `/ticket` grup komutu aynı embed'le `TicketSetupView`'i açar (`tickets.py:884-896`) ve `/setup` menüsünde de ticket sistemi vardır (`setup.py:2147-2150`). İki kapı aynı panel; açıklama yalnız web'i söyler → çelişki izlenimi. | Açıklamayı güncelle: "bu panelden veya Web Dashboard'dan". | `locales/tr.json`, `locales/en.json`, `locales/de.json` |
| E19 | P1-7: market/shop/store/pazar/econpanel çok kapı | **B** | 3 | Hepsi kasıtlı alias: `economy.py:1357-1358` market alias=[shop, store]; `:1386` econpanel alias=[marketpanel, pazar]. Registry'de **çift kayıt yok** — alias'lar ayrı düğüm değildir; yardımda `f.[market|shop|store]` diye köşeli listelenir. Persona kapıyı buldu. | — (istenirse yardım başlığına "dükkân" tek-çatı etiketi; şart değil) | — |
| E20 | P1-7: help detayında iç not "Prefix-only: no new hybrid node…100 global slash limit." | **A** | 3 | Docstring literal: `economy.py:1392` (econpanel), aynı kalıp `fun.py:1062`. `main.py:461` garantisiyle kullanıcıya çıkar. Kök: M3. | Bu notları docstring'den koda yorum olarak taşı; kullanıcı docstring'inde yalnız kullanım bırak. | `Commands/economy.py`, `Commands/fun.py` |
| E21 | P5-7, P4-7: `leaderboard` üç anlam (para / XP / ses) | **A** | 2 | (i) `economy.py:2744-2747` `wallet leaderboard` TR literal "en zengin üyeler" + `cmd.leaderboard.help` aynı metin; (ii) `leveling.py:1294-1305` üst-düzey `leaderboard` grubu çıplak çağrıda yalnız kullanım gösterir, tablolar `xp`/`voice` altındadır; (iii) tur: `core/onboarding.py:114` "`/leaderboard`: Sunucunun XP liderlik tablosu." — çıplak komut XP tablosu *göstermez*. Kategori listesinde üst-düzey gruba `cmd.leaderboard.help` (çıplak isim, M2) yapışır: SURFACE-en:159,410 "`f.leaderboard`: Lists the richest…". Rapor P5-7: "aynı komut için üç ayrı açıklama var". | `cmd.leaderboard.help`'i üst-düzey grubun anlamına çek ("XP ve ses süresi tabloları: /leaderboard xp|voice"); wallet alt-komutuna ayrı anahtar (parent'lı, E22 fix'i ile); tur satırını `/leaderboard xp` yap. | `locales/*.json`, `core/onboarding.py`, `main.py` (M2 fix) |
| E22 | P3-7: `kayit liste` ile `yetki liste` aynı açıklama | **A** | 2 | Tek anahtar `cmd.liste.help`="Sunucunun moderasyon işlem geçmişini listeler"; `moderation.py:1832` ve `permissions.py:465` ikisi de `name="liste"`; özet çıplak isimle çözülür (`main.py:100-104`). Yetki listesi sayfasında moderasyon-geçmişi metni görünür. Kök: M2. | Özet çözümünü parent'lı yap: `cmd.{parent}.{name}.help` önce, yoksa `cmd.{name}.help`. `cmd.yetki-liste.help`/`cmd.kayit-liste.help` anahtarları ekle. | `main.py`, `locales/*.json` |
| E23 | P5-3: `form olustur` açıklaması "metin kanalı oluşturur" ile çelişir | **A** | 2 | `cmd.olustur.help` (kanal) tek anahtar; form tarafı `forms.py:1152` EN literal "Creates a new custom form…". İki düğüm de `name="olustur"` (`forms.py:1150`, `moderation.py:1670`). Detay sayfası yanlış metni gösterir (SURFACE P5-3 alıntısı). Kök: M2+M3. | E22 parent'lı çözüm + `cmd.form-olustur.help` anahtarı. | `main.py`, `locales/*.json` |
| E24 | P5-3: `form_id`/`form_turu` değerleri yardım sayfasında yok | **A** | 3 | Rehberlik slash `describe` literal'lerinde var ama EN ve yalnız Discord istemcisinde görünür: `forms.py:1155-1172` (EN literal'ler + EN `Choice` adları). Önek yardım sayfası yalnız parametre adı listeler. Rapor: "form_id'ye ne yazacağım belli değil, form_turu değerleri yok". | Parametre açıklamalarını `locale_str` anahtarlarına al; seçim adlarını yerelleştir. | `Commands/forms.py`, `locales/*.json` |
| E25 | P5-6: çıplak `/suggest` bazen öneri gönderir bazen panel açar | **A** | 3 | Davranış kodda dallanır: `suggestions.py:330-349` — metin yoksa + `manage_guild` ise setup paneli, metin yoksa üyeye kullanım embed'i, metin varsa gönderim. Ama yardım metni (docstring `:323`) bu ayrımı söylemez. Rapor: "aynı komut bazen öneri gönderiyor, bazen panel açıyor". | Grup yardım metnine tek cümle ayrımı ekle (kullanım embed'i zaten var: üyeye gösteriliyor — yardım sayfasına da yansıt). | `Commands/suggestions.py` (docstring/help), `locales/*.json` |
| E26 | P5-5: `giveaway end [message_id]` köşelisi "isteğe bağlı" izlenimi; id kaynağı belirsiz | **A** | 3 | İmza `message_id: int = None` (`giveaways.py:431-432`) → üretilen imzada `[message_id]`; oysa eksikte kullanım hatası döner (`:440-445`). İd kaynağı kısmen var: başlatma onayı id alanını basar (`:419`) fakat `list` çıktısında id'nin göründüğü yardımda anlatılmaz (liste gövdesi `:580` civarı; yardım tarafında kanıt yok). | Parametreyi zorunlu işaretle ya da kullanım metninde "numara zorunlu — başlatma mesajındaki 'Mesaj ID' alanından alınır" de. | `Commands/giveaways.py`, `locales/*.json` |
| E27 | P5-4: `reward_add` TR sunucuda EN özet; rol-hiyerarşi uyarısı yok | **A** (özet) / **B** (uyarı beklentisi) | 3 | Özet: `cmd.reward_add.help` yok; TR literal `leveling.py:898` vs EN docstring `:905` — detay sayfası docstring'i basar (M1+M3): P5 "Defines a role reward for a level" + alan adları TR. Uyarı: kayıt yolu `:922-931` hiyerarşi denetimi yapmaz, başarı embed'i vardır — yüzeyde vaat yok (B). | `cmd.reward_add.help` ekle (E3 ile). Hiyerarşi uyarısı istenirse ayrı özellik kartı. | `locales/*.json` |
| E28 | P5-2: room-setup açıklaması EN docstring + iki yol (hızlı/mevcut kanal) ayrımı belirsiz | **A** | 3 | `private_voice.py:641-645` EN docstring detay sayfasına çıkar (M3); panelin kendisi iki alanı etiketleriyle gösterir (`:630-633` `voice.setup_quick/existing_field_*` yerelleştirilmiş) — yardım metni bunu özetlemiyor. Rapor P5-2 alıntısı birebir bu docstring. | Docstring'i özetle: hızlı kurulum = kategori+merkez kanal; mevcut kanal bağlama ne zaman. (`cmd.oda-kurulum.help` var; M3 fix'i çözer.) | `Commands/private_voice.py` |
| E29 | P1-1: turda "sonraki/bitir" yok, kapanış mesajı yok | **A** | 3 | `core/onboarding.py:319-324` kategori görünümünde yalnız `try_button`+`back_button`; tamamlama durumu/izleme yok, kapanış embed kurucusu yok (`build_*` listesinde done yok). Rapor P1-1: "tur bitti mi anlamadım". | Son kategoride "🎉 Tur tamam" varyantı + kategorilerde "sonraki" butonu (durum gerektirmez, sabit sıra). | `core/onboarding.py`, `locales/*.json` |
| E30 | P2-6: tur demosunda "Bot gecikmesi (canlı): ölçülemiyor" + "Çevrimiçi" çelişkisi | **C** | — | `core/onboarding.py:235-248`: sahte bot `latency=nan` → "ölçülemiyor" dalı; gerçek botta sonlu değer basılır. Durum satırı zaten doğruydu (P2-6 tamamlandı). | — | — |
| E31 | P4-7 + Tema 6: `[@üye]` yer tutucusu | **A** (çekirdek) + **B** (alt iddia) | 3 | `leveling.py:830` docstring her iki dilde de `[@üye]` sabitler; SURFACE-en'de de 2 kez geçer (TR:2 / EN:2). P4'ün "slash biçimi [member] diyor" alt iddiası **yanlış** (B) — aynı satırda ikisi de `[@üye]`. Genel desen: kullanım docstring'leri statik literaldir, `locale`'e göre parametre adı üretmez; çoğu komut tersine `@member` sabitler (`moderation.py:1047` vb.) → TR'de EN notasyon sızar. | Rank kullanımını yerelleştir: docstring yerine `t()` ile basılan kullanım satırı ya da parametre-adı üretimini locale'e bağla (en azından rank). | `Commands/leveling.py` |
| E32 | P1-1..5, P1-7, P5-1..7 (neredeyse tüm "kısmi"ler): çalıştırma sonucu/onay ekranı örnekleri yok | **C** | — | Snapshot yalnız yardım/tur/panel-girişi/hata/dil bölümlerini render eder (`snapshot.py` STRINGS §1-6); komut çalıştırmaz, modal/select sonrası akışları sürmez. Kodda onaylar mevcut — Tema 2 tablosuna bakınız. P5'in "snapshot'ın tamamında başlatıldı/kaydedildi yok" tespiti doğru ama ürün bulgusu değil. | Harness v2 notu: her komut için 1 statik sonuç-embed örneği (fixture) ekle — persona puanlarının "kısmi" tavanını kaldırır. | `docs/night-shift/ux-sim/snapshot.py`, `fixtures.py` (harness notu) |
| E33 | P1-4: turda "XP" açıklanmıyor | **A** | 3 | Tur seviye metinleri XP'yi tanımlamaz (`core/onboarding.py` kategori girdileri; `tour.*` anahtarlarında açıklama yok). | Seviye kategorisi intro'suna tek cümle: "XP = sohbet ettikçe biriken puan". | `core/onboarding.py`, `locales/*.json` |
| E34 | P4-3: yardımda kategori adı "Destek ve İletişim" EN'de ham TR | **A** | 3 | Kategori `tickets.py:759` TR literal; `_HELP_CATEGORY_KEYS`'te yok (`main.py:76-87`); `help.category_destek` anahtarı yok. Kök: M5. | Haritaya `"Destek ve İletişim": "help.category_destek"` + 3 dilde anahtar. | `main.py`, `locales/*.json` |
| E35 | P1-6: yardımda tur satırı 2. sayfada küçük | **B** | — | Satır yüzeyde var ve persona buldu: SURFACE-tr "`f.[tur|yardim-panel|rehber|baslangic]`: Yeni üyeler için…", `cmd.tur.help` yerelleştirilmiş. | — | — |
| E36 | P2-3 (tamamlandı): panel girişi ve butonlar doğru listelendi | — (doğrulama) | — | Snapshot panel girişi kodla birebir: `moderation.py:2473-2541` 9 buton. Warn eksikliği E10'dadır. | — | — |

### Persona yanılgıları (B) — kanıt özeti
- **B1 (E35/P1-1 keşif):** tur komutu yardımda var; persona buldu, yalnız sayfa-2'de.
- **B2 (E11/P3-5):** komut yolunda onaysız purge tasarım gereği; panel yolu onaylıdır ve panel giriş metni bunu söyler ("Yıkıcı işlemler onay aşamasından geçer"). Persona panel onayı metnini snapshot dışında göremedi (C tarafı E11).
- **B3 (E5/P1-1):** tur öncesi dil kapısı (`core/onboarding.py:413-455`) seçim *yapılmadan önceki* ekrandır; çift dilli olması kasıtlıdır. Kusur, seçim *sonrası* dil panelindedir (E5).
- **B4 (E14/P4-4):** cooldown ipucundaki `kick` adı fixture bağlamı artefaktıdır.
- **B5 (E16/P2-5, E27 uyarı kısmı, E19/P1-7):** yüzey vaat etmediği için "eksik" sayılamayan beklentiler.

## TEMA CEVAPLARI

### Tema 1 — Açıklama yerelleştirme boşlukları: SAYILAR
- `description=` literal (Commands+core, 424 satır): **91 TR, 51 EN**, 51 katalog-anahtarı, kalanı çok-satırlı. Literal olan her açıklama öteki dilde yanlış görünür (M1/M3 mekanizmalarıyla).
- `cmd.*.help`: 110 anahtar × 3 dil, **parite tam, çeviri hatası-eksik yok**; açık yalnız *kapsama* (156 çıplak ismin 49'u kapsanıyor; kalanı literal fallback).
- `help.*`: TR'de **21/33 anahtar EN ile aynı** (E1).
- `setup.*`: EN=TR **12/285** (5'i `setup.language.*` + 2 `setup.main.opt_language_*` çift-dilli; geri kalanı dil-nötr).
- `logsys.*`: 1/83 aynı (sağlıklı). Somut örnekler — dil paneli çift dilli sabit (E5), setup dil satırı çift dilli (E5), yardım kategorisi Destek ham TR (E34), log tür adları TR token (E8), ticket butonları `loc`'suz view'da TR (E17), `öneripanel` TR tek-cümle EN listede: `cmd.oneripanel.help` anahtarı yok, komutun TR literali EN listeye sızıyor (P4-3 alıntısı; M1 ailesi, E3 fix'ine girer).

### Tema 2 — "Kaydedildi/bitti" onayı: akış-akış
| Akış | Onay kodda var mı? | Kanıt |
|---|---|---|
| Log kanal seçimi (`log set`) | **Var** | `settings.py:88` `logsys.log_set_ok` — snapshot çalıştırmadığı için C (E9) |
| Uyarı verme | **Var** | `moderation.py:1080-1092` `mod.warn_done_title/body` + alanlar |
| Uyarı geçmişi boş/ dolu | **Var** | `_warns_embed` `moderation.py:1094-1127` (`warns_empty` / liste) |
| Öneri kanalı ayarı | **Var** | `suggestions.py:465-473` `channel_set_*` success embed |
| Seviye rol ödülü (`reward_add`) | **Var** | `leveling.py:927-931` `leveling.reward.added_*` |
| Çekiliş başlat/bitir | **Var** | `giveaways.py:411-423` started (id alanı `:419`), `:465-473` end_done |
| Ticket panel gönder / hızlı kurulum / özel kurulum | **Var** | `tickets.py:934-941` panel_sent; `setup.ticket.saved_*/quick_done_*` (setup.py akışı) |
| Kurulum (setup) genel kapanışı | Başlık başına var, **genel özet yok** | Her alt sistem kendi saved/quick_done embed'ini basar; ana menüde sistem-durum özeti yok (E7a-A) |
| Purge (panel) | **Var** (ön-onay + sonuç) | `PurgeModal:2300` → `summary_purge:2326` → `_show_confirm:2037`; sonuç `purge_done:859`. Komut yolu doğrudan çalışır (`:825-834` amount'suzda kullanım+panel) |
| Timeout (panel) | **Var** | `TimeoutModal:2257` → özet `:2294` → onay; sonuç `timeout_done:715` |
| Kayit (`kayit uyarilar` üyesiz) | **Var** (üye-seçmeli kullanım) | `moderation.py:1171-1181` usage embed + `MemberSelectView` — persona'nın "boş bırakırsam ne olur" belirsizliği burada çözülüyor ama yardım sayfası bunu söylemiyor (küçük A3 notu; E2 ailesi) |
| Form oluştur | **Var** | `forms.py:1279` civarı success embed (oluşturma sonucu) |
| Tur tamamlandı | **Yok** | E29 |

Sonuç: Persona'ların işaretlediği akışların neredeyse tamamında onay embed'i **kodda mevcut**; yokluk yalnız snapshot render kapsamındandır (E32). Gerçekte eksik olan: tur kapanışı (E29) ve setup ana-menü durum özeti (E7a).

### Tema 3 — Panel içleri
- **Modpanel:** 9 butonun tamamı kodda var (`moderation.py:2473-2541`); **Warn yok** — bu gerçek eksikliktir (E10, A/2), snapshot artefaktı değil. Buton sonrası akışların tamamı (select→modal→confirm→result) kodda var (E11).
- **Setup alt görünümleri:** 10 sistemin view'ı kodda (`setup.py:2144-2182`); yokluk snapshot'ındır (E7a-C).

### Tema 4 — Çakışan/tekrar eden açıklamalar + registry
- **shop/market/store/pazar/econpanel:** çift kayıt değil, kasıtlı alias'lar (`economy.py:1357-1358,1386`). B/3 (E19).
- **leaderboard üç anlam:** gerçek (E21, A/2) — üst-düzey grup + `wallet` alt-komutu aynı çıplak isim; `cmd.leaderboard.help` para metni üst-düzey gruba yapışıyor (M2); tur satırı çıplak komutu XP tablosu gibi sunuyor.
- **kayıt liste vs yetki liste aynı açıklama:** gerçek (E22, A/2) — tek `cmd.liste.help` anahtarı, iki `liste` düğümü.
- **form oluştur çelişkisi:** gerçek (E23, A/2) — tek `cmd.olustur.help` (kanal metni), iki `olustur` düğümü.
- Registry ikililiği: alias çoğulluğu dışında gerçek çakışma yalnız **`leaderboard`** (iki cog, biri üst-düzey biri alt-komut — Discord'da üst-düzey `/leaderboard` leveling grubudur; prefix `f.leaderboard` belirsizliği cog yükleme sırasına bağlıdır). 64 çıplak-isim çoğulluğu M2'nin kapsam ölçüsüdür; hepsi kullanıcıya yanlış metin basmaz ama özet/çeviri çözümü parent'sız olduğu için her biri adaydır.

### Tema 5 — P2-4 karşılama: hos geldin mesajı kurulum yüzeyi
Ürünün kendi karşılama mesajı vardır (`core/onboarding.py:177` sabit embed, `:268` otomatik kanal seçimi) ama **özelleştirilebilir metin/kanal ayarı yoktur**: setup'ın 10 sistemi arasında karşılama yer almaz, welcome için kolon/anahtar bulunmaz. Yani P2-4'ün "Başarısız"ı snapshot artefaktı değil, **gerçek yüzey eksikliğidir** (E15, A/2). Snapshot'ta görünen "[iç ayrıntı gizlendi] — Yeni üye karşılama olayları" satırı ise scrub artefaktıdır (E6) ve var olmayan bir ayara işaret etmez.

### Tema 6 — `[@üye]` yer tutucusu
Usage satırları **statik literaldir; locale'e göre parametre adı üretimi yoktur.** Kanıt: `leveling.py:830` iki dilde de `[@üye]` (SURFACE-tr:2, SURFACE-en:2). Ters yönde çoğu komut `@member` sabitler (`moderation.py:300,366,369,523,635…`) — TR yüzeyde EN notasyon görünür. P4'ün slash-biçiminin `[member]` olduğu iddiası yanlış (B); çekirdek bulgu (EN'de TR parametre adı) gerçektir (E31, sev3).

## KAPSAM NOTU / DOĞRULAMA
- Bu kartta yalnız `docs/night-shift/ux-sim/EVALUATION.md` yazıldı ve `docs/night-shift/WALKTHROUGH.md`'ye tek kayıt eklendi; ürün kodu/test/snapshot'a dokunulmadı.
- Sayılar tek seferlik tarama çıktılarındandır (yöntem yukarıda); dekoratör sayısı alt sınırdır (çok-satırlı tanımlar eksik).
- Persona alıntıları SURFACE ile birebir eşleşir; her bulgu koddaki karşılığıyla çapraz doğrulandı.

## FIXLIST (dosya-gruplu, paralel fix kartlarına bölünebilir — şiddet sıralı)

Her madde ayrı kart olabilir; çakışmayan dosyalar paraleldir. `locales/*.json` ortak dosyadır — birden çok kart aynı anda locale'e dokunursa anahtar-birleştirme entegratörde yapılır.

### F1 [sev2] Yardım özet çözümünü parent'lı yap + çakışan anahtarları ayır — E21, E22, E23
- Dosyalar: `main.py` (`_cmd_help_summary` + `KumihoTranslator`), `locales/*.json`
- İş: Önce `cmd.{parent}.{name}.help`, yoksa `cmd.{name}.help`. Yeni anahtarlar: `cmd.kayit-liste.help`, `cmd.yetki-liste.help`, `cmd.form-olustur.help`, `cmd.wallet-leaderboard.help`; mevcut `cmd.leaderboard.help` üst-düzey gruba bırakılıp metni düzeltilir.
- Tahmin: ~0.5 gün.

### F2 [sev2] Docstring `.help` bypass'ını kaldır — E2, E4b, E20, E28
- Dosyalar: `main.py` (`send_command_help:461`, `send_group_help:424`); iç notlar `Commands/economy.py:1392`, `Commands/fun.py:1062` yorum satırına.
- İş: Önce yerelleştirilmiş özet, docstring yalnız anahtarsız komutta fallback. (F1 ile aynı dosyada — birleşik kart önerilir.)
- Tahmin: ~0.25 gün.

### F3 [sev2] `help.*` TR çevirileri (21 anahtar) — E1
- Dosyalar: `locales/tr.json` (yalnız)
- İş: title, welcome_body, category_option_description, no/group_no_description, footer_hint, syntax_format, command_footer, group_footer, select_placeholder, prev/next/page, shortcut_aliases, available_subcommands, group_signature, category_commands_description, owner_only_category, only_owner_can_interact, no_category_description, no_summary.
- Tahmin: ~1 saat.

### F4 [sev2] Eksik `cmd.*.help` anahtarları — E3, E8 (kısmen)
- Dosyalar: `locales/*.json` (3 dil)
- İş: level, rank, language, form, set, reward_add, reward_remove, giveaway start/end/list, suggest channel, oneripanel vb. — fallback'e kalan kullanıcı-görünür düğümlerden ~25 anahtar.
- Tahmin: ~0.5 gün.

### F5 [sev2] Modpanele Warn butonu + buton etiketlerini yerelleştir — E10
- Dosyalar: `Commands/administration/moderation.py`, `locales/*.json`
- İş: Warn butonu (üye-select → `ReasonModal` kalıbı → mevcut kayıt + `warn_done` embed'i); 9 buton etiketi `mod.panel_btn_*` anahtarlarına.
- Tahmin: ~0.5 gün.

### F6 [sev2] View kurulumlarında `loc` geçir (9 nokta) — E17
- Dosyalar: `Commands/tickets.py:896`, `Commands/administration/settings.py:67`, `Commands/automod.py:320`, `Commands/forms.py:1078`, `Commands/forums.py:412`, `Commands/giveaways.py:341`, `Commands/leveling.py:895`, `Commands/private_voice.py:635`, `Commands/suggestions.py:340`
- İş: Her noktada zaten hesaplanmış `loc`'u view'a geçir.
- Tahmin: ~1 saat + spot test.

### F7 [sev2] Dil paneli + setup dil dizelerini tek-dilleştir — E5
- Dosyalar: `Commands/administration/language.py`, `Commands/administration/setup.py`, `locales/*.json`
- İş: `language.py:271,276,278` sabitlerini anahtara al; `setup.language.*` ve `setup.main.opt_language_*` EN değerlerini tek-dilli yap.
- Tahmin: ~0.25 gün.

### F8 [sev2] Log türlerine EN alias + `cmd.set.help` — E8
- Dosyalar: `Commands/administration/settings.py`, `locales/*.json`
- İş: `types` sözlüğüne message/voice/warning/application/invite/server/role alias'ları (aynı kolonlar); geçersiz-tür mesajı kullanıcının dilinde listelesin.
- Tahmin: ~1 saat.

### F9 [sev2] Özelleştirilebilir karşılama mesajı — E15 (özellik kartı)
- Dosyalar: `Commands/administration/setup.py`, `core/onboarding.py`, `core/database.py`, `locales/*.json`
- İş: Setup'a 11. sistem "Karşılama" (metin + kanal; varsayılan mevcut sabit metin/otomatik kanal); `build_welcome_embed`/`pick_welcome_channel` guild ayarını okur.
- Tahmin: ~1 gün.

### F10 [sev3] Kategori haritası + tur düzeltmeleri — E34, E21 (tur), E29, E33
- Dosyalar: `main.py`, `core/onboarding.py`, `locales/*.json`
- İş: `help.category_destek` + harita kaydı; tur `/leaderboard` → `/leaderboard xp`; son-kategori "tur tamam" varyantı + "sonraki" butonu (sabit sıra); seviye kategorisine XP açıklaması.
- Tahmin: ~0.5 gün.

### F11 [sev3] Küçük metin düzeltmeleri — E13, E18, E24, E25, E26, E31
- Dosyalar: `Commands/forms.py` (describe'lar `locale_str`e), `Commands/suggestions.py` (çıplak komut ayrımı), `Commands/giveaways.py` (end zorunluluk + list'te id), `Commands/leveling.py:830` (rank kullanımı yerelleştir), `locales/*.json` (yetki hatası okunur etiketi, `ticket.setup_description` güncellemesi), hata yolu `main.py`.
- Tahmin: ~0.5 gün (parça kartlara da bölünebilir).

### F12 [sev3] Setup ana menüsüne sistem-durum özeti — E7a
- Dosyalar: `Commands/administration/setup.py`
- İş: Ana menü embed'inde her sistem için kurulu/kurulu-değil işareti.
- Tahmin: ~0.25 gün.

### Harness v2 notları (ürün fix'i DEĞİL — E4a, E6, E9, E11, E30, E32)
1. Alt-komut detay sayfalarını parent yoluyla ayırt et (`log warn` şalter grubunu üst-düzey `warn` sanma).
2. Scrub yalnız backtick-içi/kod bağlamına; başlık/etiketlere dokunma.
3. Her komut için 1 statik sonuç embed'i fixture'ı — persona "kısmi" tavanının asıl nedeni.
4. Panel iç akışları (buton→modal→onay) en az modpanel+setup alt view'ları için render edilsin ya da bölüm "yalnız giriş" olduğunu belirtsin.
5. Sahte bot latency'sini sonlu başlat.
6. Hata örneklerini tek fixture komutuna bağlama.

