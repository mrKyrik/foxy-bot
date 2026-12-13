# UX-EVAL-R3 — Tur 3 doğrulama + erken-bitiş kararı + FIXLIST-R3

Görev: 5 persona R3 raporunu (`persona-p1..p5-report-r3.md`) ve R2 fix turunu
(F1-R2..F6-R2 + Harness v3) kaynak kodla doğrulamak; **ürün kodu değiştirilmedi**
(bu dosya + WALKTHROUGH satırı dışında dokunma yok). Önce `git merge main`
yapıldı (STATE.md çakışması iki taraf korunarak çözüldü).

Sınıflar: **A** = gerçek kusur · **B** = persona yanılgısı (yüzey doğru/dürüst) ·
**C** = snapshot artefaktı (harness fixture/render eksikliği; ürün kusuru değil).
Şiddet: **1** bloklar · **2** sürttürür/yanıltır (iş tamamlanamaz ya da yanlış
anlaşılır) · **3** kozmetik.

## ERKEN BİTİŞ KARARI (önce sonuç)

**Kriter karşılanmadı — erken bitiş YOK.** A-sınıfı: **sev-1 = 0, sev-2 = 3**
(E3-1 alt-komut imza kırpılması, E3-2 `rage set` yanlış özeti, E3-3 rol
hiyerarşisi denetimi yokluğu + sessiz grant hatası). Kriter "sev-1 = 0 VE
sev-2 = 0" olduğundan döngü kapanmaz; FIXLIST-R3'ün F1/F2/F3 sev-2 kartları
koşulup snapshot v4 ile yalnız etkilenen görevlerin kısa tekrar koşusu önerilir.
Zaman kapısı (14 Ara 12:00 ship) ayrıca durur; bu karar kalite kriteriyle ilgilidir.

R2 fix'leri büyük ölçüde gerçek: F1/F3/F4/F5/F6 ürün kodunda **DUZELDI**, F2
**KISMEN** (E3-6). Puan sıçramalarının (P3 9/14→13/14, P5 %43→%93, P4 4/8→7/8,
P1 9/14→12/14) nedeni kodla doğrulandı; kalan tavan artık fixture yanlışları
değil, dar bir grup gerçek yardım-yüzeyi kusuru + C-sınıfı fixture boşlukları.

## SAYISAL ÖZET

- SURFACE-tr/en'de "Açıklama yok."/"No description." = **0** (F1-R2 teyidi).
- "işlemi uygulandı ve #mod-log kanalına kaydedildi" şablonu = **0** (E2-7 gitti);
  yerine nötr "`{cmd}` çalıştırıldı; sonuç gösterildi" = 82 (tr) / 83 (en).
- "Örnek sonuç (statik fixture)" = **151** satır (tam-ad eşlemeli).
- `cmd.*.help` anahtarı TR=EN=DE **207'şer**, log/db alt kümesi 68 (iki dal birden);
  TR değeri EN ile birebir aynı olan `cmd.*.help` = **0**.
- İmza kırpılması: SURFACE-en'de `f.channel` imzası 3, `f.set` 2 sayfada tek başına
  (E3-1); kök neden canlı bot nesnesiyle repro edildi (aşağıda).
- R3 puanları: P1 12/14 (R1 8, R2 9) · P2 tekrar seti 7/10 (R2 5/10; toplam tablo
  rapor kuyruğu kesik olduğu için kısmen doğrulanamıyor, §5) · P3 13/14 (R1 8, R2 9;
  tekrar seti 4/10→5/10→**9/10**) · P4 tekrar seti 7/8 (R1 3/8, R2 4/8) · P5 13/14
  (R1/R2 6/14).

---

## 1) R2 FIX REGRESYONU (F1-R2..F6-R2)

| Madde | Durum | Kanıt (dosya:satır) |
|---|---|---|
| F1-R2 log/db açıklamaları | **DUZELDI** | `cmd.log-*.help` + `cmd.db-*.help` üç dilde mevcut (örn. `cmd.log-mod-channel.help`, `cmd.db-voice-join.help`, `cmd.log-warn.help` — TR/EN/DE). Grandparent çözümü doğru: `main.py:112-124` `_cmd_grandparent_name`, aday üretimi `main.py:127-141` önce `cmd.{grandparent}-{parent}-{name}.help`, sonra parent'lı (`.`/`-`), en son bare — `log warn` artık bare `cmd.warn.help`'e düşmüyor (ayrı `cmd.log-warn.help` var). SURFACE-tr/en "Açıklama yok." = 0. Kalıntı bare-fallback riski E3-2'de (`rage set`). |
| F2-R2 giriş/çıkış log etiketi | **KISMEN** | Rol tarafı tam: `setup.log.opt_role_desc` = "Kullanıcı rol alma/verme logları. Ayrılan üyenin rol dökümü buraya yazılır" (`locales/tr.json:1501`). Davet tarafı dar: `setup.log.opt_invite_desc` = "…Üyelerin davetle katılımı buraya yazılır" (`tr.json:1497`) — oysa **tüm** katılımlar (davet bulunamasa bile) aynı invite kanalına yazılır (`Events/invites.py:129-149`, `else` dalı `joined_no_invite_text` loglar ama embed'i yine `log_channel`'a gönderir). Davetsiz katılım etiketsiz kaldı → E3-6. |
| F3-R2 kategori haritası | **DUZELDI** | `main.py:85` `"Destek ve İletişim": "help.category_destek"`; anahtar `tr.json:576` / en / de. EN yüzeyde "Destek ve İletişim" = 0, "Support & Contact" = 6. **Parite testi var**: `tests/test_i18n_surfaces.py:255-272` tüm cog `category` literallerinin haritada olduğunu + her harita anahtarının 3 dilde çözündüğünü pinler; destek testi `:245-253`. |
| F4-R2 setup Karşılama durumu | **DUZELDI** | `_SYSTEM_STATUS_ORDER`'a `welcome` eklendi (`Commands/administration/setup.py:2010`); `_fetch_system_status` `welcome_settings` satırından predicate üretiyor (`setup.py:2178-2180`). Durum özeti 11/11 (P2-1/P4-2 teyidi). |
| F5-R2 küçük demet | **DUZELDI** (ürün; fixture bayatlığı E3-12) | (a) Ticket gövde buton adı güncel etikete çekildi: `ticket.setup_description` (tr/en "…**Destek Paneli Gönder**/**Send Support Panel**…") = `setup.ticket.send_panel_btn` (`tr.json:1615`, basan yer `setup.py:575`). (b) `special_role_required` ipucu cümlesi aldı (`tr.json:28`). (c) Cooldown çifte `**`: `duration_seconds` artık `{count} saniye` (`tr.json:128`), tek kalınlık `cooldown_body` sarmalından. (d) `leveling.rank.usage_line` TR = `{prefix}rank [@member]` (`tr.json:1778`). (e) Kalan XP: ürün kodu hesaplıyor (`Commands/leveling.py:854` `remaining=max(needed-xp,0)`; `xp_value` `tr.json:1779` "…{remaining} kaldı") — **ama statik rank fixture'ı bayat** → E3-12/C. (f) Setup voice embed alanları: `setup.py:2548-2556` hızlı/mevcut alanları gömüyor. |
| F6-R2 süre-dili + syntax legend | **DUZELDI** (bir fazlalık ile → E3-9) | `cmd.timeout.help` = "…Panel: `1d2h30m` bileşik · Komut: yalnız dakika." (tr, 3 dil); `mod.usage_timeout_desc` aynı cümle. Legend: `help.syntax_legend` (`tr.json:567`) + canlı yardım basıyor (`main.py:542`). Kalıntı: legend "boş bırakınca panel açılır" derken `/pay` ve `/market buy` boşta **hata** embed'i veriyor (`economy.py:2492-2502`, `:1416-1424`) → E3-9/sev3. |

Özet: **DUZELDI 5 · KISMEN 1 (F2-R2).**

---

## 2) HARNESS V3 DOĞRULAMA

| Kontrol | Sonuç | Kanıt |
|---|---|---|
| İlk-token fallback kalktı mı? | **Evet** | `fixtures.py:536-563` `result_example`: yalnız tam nitelikli ad eşleşir; çok-kelimeli ad fixture'sızsa `[]` (satır basılmaz); cog şablonu yalnız tek-kelimeli + denylist-dışı + nötr metinle. Denylist `fixtures.py:478-520`. |
| Yanlış eşleme örnekleri gitti mi? | **Evet** | `giveaway end` artık kazanan embed'i (`fixtures.py:287`); `leaderboard xp/voice` kendi tablosu (`:290-291`); her `wallet *` aynı satır yok — "alex Bakiyesi" SURFACE-tr'de **1** kez (`:259` yalnız `wallet` anahtarında). "kaydedildi" kalıbı 0 (yukarıda). |
| Panel içleri render ediliyor mu? | **Evet, dördü de** | Warn formu: `_modpanel_subviews`'a `warn` eklendi + `ReasonModal("warn")` (`snapshot.py:795,807`); SURFACE-tr "Warn - alex" = 1. Giveaway paneli: `_giveawaypanel_subviews` view+modal+confirm (`snapshot.py:987-1044`). Welcome modalı: setup alt görünümünde `WelcomeMessageModal` (`snapshot.py:966-978`). Purge onayı: akış-akış confirm summary (`snapshot.py:~830`, "toplu silinecek" SURFACE-tr = 1). Tur kapanışı (`snapshot.py:617-619`) ve setup kayıt-sonrası örnekler (9 panel, SURFACE-tr "Kayıt sonrası örnek" = 9) de var. |
| Kalan fixture boşlukları | C listesi §4 | `form olustur` kapanışı, alt-komut sonuçları, bayat rank fixture'ı, generic detay fixture'ları, alias sayfa fixture farkı, ModUndoView, AutoMod saved-örneği, ping çevrimdışı dalı, kanal_store kirlenmesi. |

---

## 3) R3 BULGULARI

| ID | Persona+Görev | Sınıf | Şid. | Kanıt (kod:satır + alıntı) | Minimal fix | Dosyalar |
|---|---|---|---|---|---|---|
| E3-1 | P4-5/P4-2, P2-2, P1-NV2: `f.log mod channel` → imza "f.channel", `f.log set` → "f.set", `market buy` → "f.buy" | **A** | **2** | Kök neden canlı repro ile doğrulandı: `MyHelp` (`main.py:357-366`) `show_parameter_descriptions`'ı kapatmıyor; discord.py `DefaultHelpCommand.get_command_signature` bu bayrak açıkken **yalnız** `clean_prefix + command.name` döner (parent zincirini atar). `send_command_help` imzayı buradan basıyor (`main.py:540-543`); başlık da çıplak `command.name` (`main.py:536`). Repro: bot yüklenip `get_command_signature(bot.get_command('log mod channel'))` çağrıldı → parent zinciri (`log mod`) sağlamken çıktı `f.channel`. SURFACE-en:3056,3150. Kullanıcı bu imzayı kopyalarsa yanlış komuta gider (`set`/`channel` birden çok grupta var). | `MyHelp.__init__`'te `show_parameter_descriptions=False` ver (imza tam yol + parametre basar) ya da `get_command_signature`'ı `qualified_name` ile override et; detay başlığına da tam yolu yaz. | `main.py` (+test) |
| E3-2 | P4-5 artık-not: `rage set` sayfası log-kanal metni basıyor, slash kullanımı üye puanı | **A** | **2** | `rage set` için `cmd.rage-set.help` yok; aday üretimi (`main.py:137-141`) bare `cmd.set.help`'e düşüyor ve o anahtar **log set**'in metni (`tr.json:787`: "Belirtilen log türünün kanalını ayarlar (türler: …)"). Gerçek komut üye rage puanı ayarlar (`Commands/fun.py:671-685`). SURFACE-en:3713-3720 çelişki aynen duruyor. F1-R2'nin `log warn` düzeltmesi bu kardeşi atlamış. | `cmd.rage-set.help` ×3 dil ekle; bare-fallback'i yalnız üst-düzey komutta kullanmayı değerlendir (aday üretiminde parent varken bare'e düşmeyi kes). | `locales/*.json`, gerekirse `main.py:127-141` |
| E3-3 | P5-4: botun veremeyeceği rolde hiyerarşi uyarısı yok | **A** | **2** | Doğrulandı: `leveling.py`'de `top_role` denetimi **0**. İki kayıt yolu da denetimsiz INSERT yapıyor: komut (`leveling.py:900-933`, yalnız level None/negatif kontrolü) ve modal (`leveling.py:1669`). Grant anında `add_roles` hatası yalnız `log.warning` (`leveling.py:740-746`) — kullanıcıya hiç bildirim yok; kayıt onayı ("Rol Ödülü Tanımlandı") rol botun üstünde olsa bile başarı diyor. Karşı örnek: economy perk satın alma rol hiyerarşisini denetliyor (`economy.py:766`). | `reward_add` (iki yolda da) rol `position >= bot.top_role` ise kaydetmeden uyarı/hata bas; grant hatasında en az bir kullanıcıya görünür not (log kanalı mesajı). | `Commands/leveling.py`, `locales/*.json` |
| E3-4 | P5-7/P1: `leaderboard xp/voice` alt özeti TR yüzeyde EN; `wallet profile` açıklaması EN | **A** | 3 | `cmd.leaderboard-xp.help`/`cmd.leaderboard-voice.help`/`cmd.wallet-profile.help` üç dilde de **yok** (yalnız `cmd.leaderboard.help` + `cmd.wallet-leaderboard.help` var); summary docstring fallback'ine düşüyor: "Show the XP leaderboard." (`leveling.py:1314`), "Show the voice-time leaderboard." (`:1341`), "Shows your economy profile." (`economy.py:2699`). | Üç anahtarı ×3 dil ekle (F4-R3 demeti). | `locales/*.json` |
| E3-5 | P1-NV1/NV2 + P5-V2: `hedef_roller` ve `market buy esya` ID biçimi örneksiz | **A** | 3 | Ürün ID bekliyor: form `re.findall(r'\d+', hedef_roller)` (`forms.py:1221`), buy `esya in SHOP_ITEMS` anahtarları ID'dir (`economy.py:1416`, slash autocomplete `_ac_shop_item` var ama prefix'te yok). Describe'lar örneksiz: `forms.create.param_hedef_roller` = "…rol ID'leri (virgülle ayrılmış, en fazla 5)" (`tr.json:2568`); `economy.param_buy_item` = "Satın alınacak eşya" (`tr.json:2101`). | İki describe'a örnek ID ekle ("ör. 123456789012345678"). | `locales/*.json` |
| E3-6 | P2-2: davetsiz katılım hâlâ etiketsiz | **A** | 3 | F2-R2 kalıntısı (§1): davet etiketi yalnız "davetle katılımı" diyor (`tr.json:1497`); gerçekte davetsiz katılım da aynı kanala yazılıyor (`Events/invites.py:129-149`). Çıkış tarafı tam (`tr.json:1501` + `Events/members.py:104-117`). | `opt_invite_desc` cümlesini "Üyelerin katılımı (davetli veya davetsiz) buraya yazılır" yap. | `locales/*.json` |
| E3-7 | P2-1 küçük: `f.setup` satırı "yonetim/acar" noktasız ASCII | **A** | 3 | `cmd.setup.help` TR = "Sunucu kurulum ve yonetim panelini acar." (`tr.json:696`) — aynı satırda komşu `cmd.sync-roles.help` da ASCII. | TR metinleri düzgün Türkçe'ye çek (iki satır). | `locales/tr.json` |
| E3-8 | P3-1 kalan-3: warn akışında etiket dili karışık ("Warn - alex", "`warn` işlemi") | **A** | 3 | Ürün tarafında aksiyon token'ı ham geçiyor: modal başlığı `action.capitalize()` (`moderation.py:2241`, anahtar `mod.modal_reason_title` = "{action} - {member}", `tr.json:2349`), onay özeti `action=self.action` (`moderation.py:2253`, `mod.summary_action_reason` `tr.json:2469`). TR panelde buton "Uyar" iken başlık/özet EN token basıyor. (Snapshot'ın akış başlıkları da ham action — harness etiketi, ikincil.) | Aksiyon başına yerelleştirilmiş etiket (örn. `mod.action_label_warn`) ya da özet/başlıkta TR eylem adı kullan. | `Commands/administration/moderation.py`, `locales/*.json` |
| E3-9 | P1-5(b): legend "boş bırakınca panel açılır" diyor; `/pay [kullanici] [miktar]` boşta hata veriyor; P3 kalan-4 aynı not | **A** | 3 | Legend mutlak: `help.syntax_legend` (`tr.json:567`). `/pay` boşta kullanım **hata** embed'i (`economy.py:2492-2502`), panel açmaz; aynı desen `market buy` (`economy.py:1416-1424`). Panel açan komutlarda doğru, hata verenlerde yanıltıcı. | Legend'i yumuşat: "boş bırakınca seçim/kullanım açılır **ya da kullanım gösterilir**" (3 dil) veya pay/buy'a panel dalı ekle (özellik — minimal olan metin). | `locales/*.json` |
| E3-10 | P2-1/P4-2: global kurulum kapanışı yok; durum özeti flip'lemiyor | **B** (+C) | 3 | Ürün tasarımı sistem-başına bağımsız; global "setup complete" ekranı yok, cevabı durum özeti veriyor (`setup.py:2178+` artık 11/11). Özetin hep başlangıç hâlini göstermesi snapshot'ın FakeDB başlangıç durumu (C tarafı); ürün kodu durum satırını kuruluysa ✅ basıyor (`setup.py:2189+`). Yüzey global kapanış vaat etmiyor. | Yok (istenirse özellik: "Sonraki sistem" zinciri). Harness: kurulu-durum örneği render'ı (§4). | — |
| E3-11 | P1-5(a) pay onay adımı; P3-7 "bu hafta" filtresi; P3 panel geçmiş butonu; P2-5 hazır "sorumlu yap" | **B** | 3 | Dördü de yüzeyde vaat edilmiyor: `/pay` doğrudan transfer + başarı embed'i (`economy.py:2538-2545`, kalan bakiye alanı dahil); `kayit liste` yalnız `user`+`limit` (`moderation.py:1841-1858`, tarih parametresi yok); ModPanelView 10 buton, geçmiş butonu yok (`moderation.py:2450-2459`) — geçmiş `kayit liste` komutunda, tarih filtresi yok; yetki yolları dokümante (`rol-ekle` komut başına / `panel-ekle` web). E2-16 hükmü aynen sürüyor. | Yok (özellik istenirse ayrı kartlar). | — |
| E3-12 | P1-4/V-2: rank örneğinde kalan XP yok ("XP 320/500"); P1-NV1/NV2 alt-komut sonuç yok; P5-3 `form olustur` kapanışı yok | **C** | 3 | Üçü de ürün kodunda **var**, fixture'da yok/bayat: kalan XP — ürün `leveling.py:854` basıyor ama fixture hâlâ eski (`fixtures.py:265` "XP 320/500", kalan yok). Alt-komutlar (`wallet deposit`, `market buy`) — çok-kelimeli fixture anahtarı yok, politika gereği `[]` (`fixtures.py:555-556`): yanlış kopya gitti, doğru sonuç gelmedi. `form olustur` — ürün kapanış embed'i var (`forms.created_title/body` `tr.json:1358-1359`; `forms.create.success_body` `:2577`) ama `RESULT_EXAMPLES`'ta anahtar yok → sayfa resultsuz. | Harness v4 fixture seti (§4): rank fixture'ını güncel metne çek; `form olustur`, `wallet deposit`, `market buy` el-fixture'ları ekle. | yalnız harness |
| E3-13 | P5-1/P5-2: `giveawaypanel`/`room-setup` detay sayfası jenerik fixture; P3-2/P3-7 alias sayfalar farklı fixture | **C** | 3 | `RESULT_EXAMPLES`'ta bu anahtarlar yok; tek-kelimeli oldukları için nötr cog şablonu basılıyor (`fixtures.py:559-563`, örn. "`giveawaypanel` çalıştırıldı; sonuç gösterildi."). Görevler Bölüm 4 panel ekranlarıyla tamamlandı ama detay sayfasından gelen kullanıcı jenerik satırla kalıyor. Alias: `f.warns` ve `f.kayit uyarilar` **aynı gövde** (`warns_prefix` → `self.warns`, `moderation.py:1815-1819`) ama fixture anahtarları ayrı (`fixtures.py:248` vs `:297`) → iki farklı örnek render; ürün tutarlı, yüzey fixture'ı ayrışıyor. `f.modlogs` da aynı desen (`:254` jenerik vs `:296` somut). | Harness v4: bu anahtarlara Bölüm 4 ile aynı kapanış fixture'ı; alias sayfalarda kanonik fixture'ı paylaş. | yalnız harness |
| E3-14 | P3 kalan-6: "Geri Al" ekranı iç akışlarda yok | **C** | 3 | Kodda var: `ModUndoView` (`moderation.py:2158-2176`, buton etiketi `mod.btn_undo`); kullanıldığı yerler ban/timeout/slowmode/clearwarn sonları (`:449-451`, `:726-728`, `:983-985`, `:1270-1272`). Onay metni "sonrası **Geri Al** seçeneği sunulacak" diyor ama snapshot `_modpanel_subviews` ModUndoView render etmiyor (import listesinde yok, `snapshot.py:774-782`). Kod snapshot'ı kaçırıyor, ürün vaat ettiğini yapıyor. | Harness v4: `_modpanel_subviews`'a ModUndoView örneği (summary + butonlar). | yalnız harness |
| E3-15 | P4-2(b): AutoMod alt görünümünde kayıt-sonrası örnek yok | **C** | 3 | Ürün kapanışı var: `setup.py:1806-1817` (başlık `setup.automod.saved_title` + bileşik gövde `saved_body_base` + koşullu satırlar). Snapshot `_setup_saved_example_rows` birebir `saved_body` anahtarı arıyor (`snapshot.py:890-891`); automod'da yalnız `saved_body_base` var → örnek basılmıyor (9 panelin biri bu yüzden eksik). | Harness v4: automod için `saved_body_base`(+dummy dolgu) dalı. | yalnız harness |
| E3-16 | P2-V1: ping "ölçülemiyor" metni v3'te yok | **C** | 3 | Ürün metni değişmedi: `utils.latency_unmeasured` = "ölçülemiyor" (`tr.json:2858`), kullanan yerler `utils.py:384-385,498-499`; tur demo aynı (`core/onboarding.py:333-340`). v3 yokluğu harness daraltması: `pin_fake_latency` bot latency'sini hep `0.042` sabitliyor (`fixtures.py:208-220`, çağrı `snapshot.py:457`) — çevrimdışı dalı render edilemez oldu. | Harness v4: latency-unmeasured dalını ayrıca render et (pin'siz ikinci tur örneği ya da statik satır). | yalnız harness |
| E3-17 | P4 kalan-4: EN yüzeyde "Giveaway panel entry" altında önce TR ticket paneli | **C** | 3 | Harness kirlenmesi: `render_callback` `channel_store.sent`'i temizlemeden okuyor (`snapshot.py:1064-1070`); temizlik yalnız ticket render'ından önce (`:1133`). Locale'ler arası aynı sahte sunucu yeniden kullanıldığı için TR koşusundaki ticket paneli, EN koşusunda giveaway başlığı altında ilk ekran olarak basılıyor. Ürün EN paneli doğru (`panel_ticket` EN entry ayrı, P4-2V teyitli). | Harness v4: her `render_callback` başında `channel_store.sent.clear()`. | yalnız harness |
| E3-18 | P1-V1: daily "Yarın tekrar gelin!" vs 37 saniye cooldown çelişkisi | **B/C** | 3 | İkisi de ayrı gerçek metinlerin yan yana okunması: başarı metni "…Yarın tekrar uğrayın." (`tr.json:1925`, 24s cooldown için doğru); 37s genel cooldown hata örneği (errors bölümü fixture'ı). Aynı ekranın çelişkisi değil; persona iki statik örneği peş peşe koştu. **** kalınlığı düzeldi (F5-R2 teyidi). | Yok. | — |
| E3-19 | P2 R3 raporu kuyruğu kesik | **C** (süreç) | 3 | `persona-p2-report-r3.md` dosya sonunda literal "...[truncated 8180 chars]" ile bitiyor; V1 yarım, V2 (yalnız-kanal varyasyonu) ve skor tablosu yok. 5 tekrar görevi + V1'in takılma nedeni mevcut ve kullanıldı; P2 toplam skoru bu yüzden tabloda tekrar-seti üzerinden verildi. Ürün bulgusu değil. | Raporun eksik kuyruğunu persona kartından tamamlat (opsiyonel, skor tablosu için). | rapor |

### Tema cevapları (kısaca)

- **İmza kırpılması:** Ürün kusuru (E3-1). Parent zinciri nesnede sağlam;
  kırpma `DefaultHelpCommand.get_command_signature`'ın
  `show_parameter_descriptions` bayrağından geliyor (`main.py:360-366` bayrağı
  kapatmıyor). Snapshot doğru render ediyor — canlı bot da aynı kırpık imzayı basar.
  Bu, "snapshot mı kaçırıyor" değil: repro canlı bot nesnesiyle alındı.
- **`f.warns` vs `f.kayit uyarilar`:** Aynı iş, aynı gövde (E3-13). İki sayfa
  iki ayrı komut kaydı (legacy shim `moderation.py:1815-1819`) olduğu için
  yardım sayfaları ayrı var; içerik farkı yalnız fixture anahtarlarından.
  Ürün tutarlılığı tam, fixture tutarlılığı yok → C.
- **"Geri Al" ekranı:** Kodda var (`ModUndoView`), snapshot render etmiyor → C (E3-14).
- **Rol hiyerarşisi uyarısı:** Gerçekten yok — hem kayıt anında hem grant anında
  (E3-3). Sessiz `log.warning` dışında kullanıcıya bildirim hiç yok.
- **`form olustur` kapanışı + `hedef_roller` biçimi:** Kapanış ürün metni var,
  fixture anahtarı yok → C (E3-12). ID biçimi ürün tarafında sayısal (`\d+`)
  ama describe örneksiz → A sev3 (E3-5).
- **Ping "ölçülemiyor":** Ürün metni yerinde (`tr.json:2858`); v3'ü harness'ın
  42ms pini kaldırdı → C (E3-16).
- **Kalan XP / pay onayı / leaderboard özet dili:** Kalan XP üründe var,
  fixture bayat → C. Pay onayı ürün tasarımında yok → B. Leaderboard alt
  özetlerinin EN kalması gerçek anahtar boşluğu → A sev3 (E3-4).

## 4) KÖK NEDENLER

- **K1 — Yardım imzası bayrağı.** F1-R2 özet anahtarlarını düzeltti ama detay
  sayfasının imza satırı (`main.py:542`) hâlâ discord.py varsayılanının çıplak
  `{name}` davranışında; iki seviye grubun altındaki her sayfa parentsiz imza
  basıyor. Özet-doğru/imza-yanlış bileşimi P4 için "yolu buldum, komutu yazamıyorum"
  sürtünmesi üretiyor.
- **K2 — Bare-fallback hâlâ dolaşımda.** Grandparent adayı eklendi ama
  aday zincirinin sonundaki bare `cmd.{name}.help` (`main.py:140-141`) hâlâ
  herhangi bir `set` alt-komutunu log-set metnine bağlayabiliyor. `rage-set`
  anahtarı hiç açılmamış; aynı ailede `leaderboard-xp/voice` ve `wallet-profile`
  anahtarları da açılmamış (docstring fallback'i EN basıyor).
- **K3 — Harness v3 "yanlış örnek yerine örnek yok" politikası doğru ama
  tamamlanmadı.** Çok-kelimeli komutlara el-fixture yazılmayan her yerde sayfa
  resultsuz kaldı (`form olustur`, `wallet deposit`, `market buy`); tek-kelimeli
  panel komutları (`giveawaypanel`, `room-setup`) nötr şablona düştü; alias
  sayfalar kanonik fixture'ı paylaşmıyor. Politika ürünü korudu, yüzey hâlâ
  bazı kapanışları gösteremiyor.
- **K4 — Snapshot render durum değişkenliği.** `channel_store.sent`
  locale'ler arası temizlenmediği için EN yüzey TR paneli miras aldı (E3-17);
  latency pini çevrimdışı dalını tamamen kapattı (E3-16); `_setup_saved_example_rows`
  anahtar-çifti varsayımı AutoMod bileşik gövdesini kaçırdı (E3-15).

## 5) SKOR ÖZETİ (persona R1/R2/R3)

| Persona | R1 | R2 | R3 | Not |
|---|---|---|---|---|
| P1 Acemi Üye | 8/14 | 9/14 | **12/14** | Tekrar: P1-1/3/7 Tamamlandı; kalan kısmi = E3-12 (C) + E3-9 (A3) |
| P2 Sunucu Sahibi | 7/14* | tekrar 5/10 | tekrar **7/10** | *R1 toplamı görev tablosundan (2T/3K/2B); R3 toplam tablosu rapor kuyruğu kesik (E3-19) — tekrar seti: P2-4/P2-7 Tamamlandı |
| P3 Moderatör | 8/14 | 9/14 | **13/14** | Tekrar seti 4/10→5/10→9/10; tek kısmi P3-7 = E3-11 (B) |
| P4 English Admin | tekrar 3/8 | tekrar 4/8 | tekrar **7/8** | P4-2 kısmi = E3-10 (B); E3-1/E3-2 rotalarında bloklamadı |
| P5 Etkinlik Yöneticisi | 6/14 (%43) | 6/14 (%43) | **13/14 (%93)** | Tek kısmi P5-3 = E3-12 (C) + E3-5 (A3) |

Trend: dört persona da monoton yükseldi; R3 sıçraması fixture/panel-içi
düzeltmelerinden (kodla doğrulandı). Kalan kısmi puanların dağılımı:
C sınıfı fixture boşlukları (E3-12/13) > B sınıfı ürün-olmayan-vadeler (E3-10/11)
> A sev3 metinleri; A sev2'ler (E3-1/2/3) persona görevlerini bloklamadı ama
kriter gereği kapanışı engelliyor.

## 6) FIXLIST-R3 (dosya-gruplu; paralel kartlara bölünebilir)

### F1-R3 [sev2] Alt-komut yardım imzası — E3-1
- Dosyalar: `main.py` (MyHelp), test `tests/test_i18n_surfaces.py` (imza pini)
- İş: `show_parameter_descriptions=False` ya da `get_command_signature` override
  ile tam nitelikli yol (`f.log mod channel`); detay başlığı da tam yol.
- Kart boyutu: yarım saat. Kabul: SURFACE'de alt-komut sayfalarında parent'lı imza.

### F2-R3 [sev2] Bare-fallback çakışması + eksik parent anahtarları — E3-2 (+E3-4 sev3 kısmı)
- Dosyalar: `locales/tr.json`, `locales/en.json`, `locales/de.json`; (gerekirse `main.py:127-141`)
- İş: `cmd.rage-set.help` ×3; aynı kartta sev3 anahtarlar: `cmd.leaderboard-xp.help`,
  `cmd.leaderboard-voice.help`, `cmd.wallet-profile.help` ×3. Tercihen bare adayı
  yalnız parent'sız komutta dene (kök önlem).
- Kart boyutu: 1 kart. Kabul: `rage set` sayfası rage puanını anlatır; TR `leaderboard xp`
  özeti Türkçe.

### F3-R3 [sev2] Rol hiyerarşisi denetimi — E3-3
- Dosyalar: `Commands/leveling.py`, `locales/*.json`
- İş: İki kayıt yolunda (komut `:900-933`, modal `:1655-1680`) rol bot rolünün
  üstündeyse kaydetmeden hata/uyarı; grant hatasında kullanıcıya görünür iz.
- Kart boyutu: 1 kart. Kabul: botun veremeyeceği rol seçiminde kayıt öncesi uyarı.

### F4-R3 [sev3] Küçük metin demeti — E3-5, E3-6, E3-7, E3-8, E3-9
- Dosyalar: `locales/*.json`, `Commands/administration/moderation.py` (E3-8)
- İş: (a) `hedef_roller` + `param_buy_item` describe'larına ID örneği; (b) davet
  etiketi davetsiz katılımı da kapsasın; (c) `cmd.setup.help`/`cmd.sync-roles.help`
  TR düzgün Türkçe; (d) modpanel aksiyon etiketi yerelleştirme (modal başlığı +
  onay özeti); (e) syntax legend ifadesi "panel ya da kullanım" yumuşatması.
- Kart boyutu: 1 kart, parçalanabilir.

### Harness v4 (ürün kartı DEĞİL — E3-12..E3-17)
1. `channel_store.sent` her render başında temizlensin (`snapshot.py:1064`).
2. El-fixture seti: `form olustur` (created kapanışı), `wallet deposit`,
   `market buy`, `giveawaypanel`, `room-setup`; rank fixture'ı güncel kalan-XP
   metnine çekilsin (`fixtures.py:265`).
3. Alias sayfalar kanonik fixture paylaşsın (`warns`≡`kayit uyarilar`,
   `modlogs`≡`kayit liste`).
4. `_modpanel_subviews`'a `ModUndoView` örneği; `_setup_saved_example_rows`'a
   AutoMod `saved_body_base` bileşik dalı; latency-unmeasured dalının ayrı render'ı.

## KAPSAM NOTU

Bu kartta yalnız `docs/night-shift/ux-sim/EVALUATION-R3.md` ve WALKTHROUGH
satırı yazıldı. Ürün kodu/test/snapshot'a dokunulmadı; commit yereldir, push yok.
İmza kırpılması kök nedeni canlı bot nesnesiyle repro edilerek doğrulandı
(`get_command_signature` çıktısı `f.channel`); SURFACE sayımları bu ağaçtaki
güncel v3 snapshot'ındandır.
