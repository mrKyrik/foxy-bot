# UX-EVAL-R5 — Tur 5 doğrulama (SON ÖLÇÜM) + R4 fix regresyonu + KAPANIŞ KARARI

Görev: 5 persona R5 raporunu (`persona-p1..p5-report-r5.md`) kaynak kodla
doğrulamak, R4 fix turunu (F1-R4..F5-R4 + Harness v5) regresyonda ölçmek ve
döngünün kapanıp kapanmayacağına **sayısal** karar vermek. **Ürün kodu
değiştirilmedi** (bu dosya + WALKTHROUGH satırı dışında dokunma yok). Önce
`git merge main` yapıldı (STATE.md çakışması iki taraf korunarak çözüldü,
merge commit bu dalda).

Sınıflar: **A** = gerçek kusur · **B** = persona yanılgısı / yüzeyde vaat
edilmeyen ürün özelliği beklentisi (yüzey dürüst) · **C** = snapshot artefaktı
(harness fixture/render eksikliği; ürün kusuru değil).
Şiddet: **1** bloklar · **2** sürttürür/yanıltır (iş tamamlanamaz ya da yanlış
anlaşılır) · **3** kozmetik.

## KAPANIŞ KARARI (önce sonuç)

**DÖNGÜ KAPANDI.** A-sınıfı: **sev-1 = 0, sev-2 = 0**, A sev-3 = 2.
Kriter ("sev-1 = 0 VE sev-2 = 0") karşılandı; FIXLIST-R5 yok. Kalanların
tamamı sev-3 ve ship'i bloklamaz — backlog listesi §4'te dosya-gruplu duruyor.

Gerekçe özeti:

- R4'ün iki sev-2 gerçek kusuru kapandı: E4-1 (`form sil` yanlış özeti —
  F1-R4 anahtarları + bare sertleştirmesi üretimde ve yüzeyde çalışıyor),
  E4-2 (leveling describe TR sabitleri — dört describe da `locale_str`).
- R5'te yeni A sev-1/sev-2 çıkmadı. Persona Kısmi'lerinin kökleri kaynakta
  tek tek doğrulandı: çoğu **C** (snapshot fixture/render eksikleri: daily
  eski fixture metni, suggest kapanışları, timeout undo ekranı, econpanel
  içleri, alex/4003 tekdüzeliği) ya da **B** (yüzeyin vaat etmediği özellik
  beklentileri: pay onayı, "bu hafta" filtresi, panel geçmiş butonu, global
  kurulum kapanışı — E3-11/E2-16 emsaliyle aynı sınıf).
- İki gerçek A sev-3 kaldı (§3, E5-A1/E5-A2): log/db şalter sayfalarında
  `<state>` kabul değerlerinin yazmaması ve setup'ta Kaydet [disabled]
  aktifleşme koşulunun metinde olmaması. İkisi de işi tamamlanamaz yapmıyor
  (hata metni `on/off` söylüyor; Kaydet düzenleme sonrası açılıyor).

## SAYISAL ÖZET

- Locale anahtar sayıları (flatten): TR 2911 · EN 2922 · DE 2922 (EN=DE birebir).
- SURFACE-tr: `form sil` doğru özeti 3 isabet, kanal-sil metni yalnız kendi
  sayfasında; hierarchy hata dalı 1; `Rol Ödülü Kaldırıldı` 1; `Form Silindi`
  2; ürün daily metni ("Bir sonraki ödül için yarın") **0** (fixture eski — E5-C1).
- SURFACE-en: leveling TR describe sızıntısı (`Ödülün verileceği seviye`) 0;
  `➕ Create Room` setup alt görünümünde var (SURFACE-en:4922), room-setup
  fixture'ında TR literal sürüyor (E5-C5).
- R5 puanları (ayrıntı §2): P1 13/14 sabit · P2 taşınanlarla 12/14 ·
  P3 koşulan 5/8 (tekrar kümesi gerekçesi değişti) · P4 tekrar 3/4 +
  varyasyon 4/4 · P5 ana görevler 14/14 %100 korundu. Hiçbir persona'da
  Başarısız görev yok.

---

## 1) R4 FIX REGRESYONU (F1-R4..F5-R4 + HARNESS V5)

| Madde | Durum | Kanıt (dosya:satır) |
|---|---|---|
| F1-R4 form anahtarları + bare sertleştirme | **DUZELDI** | Anahtarlar üç dilde var: `cmd.form-sil.help` (TR "Bir formu ve sorularını veritabanından siler"), `cmd.form-mesaj.help`, `cmd.form_create/form_delete/form_send_message.help`, artı `ticket-setup`/`category-permissions-sync`/`gamble-gamble` parent anahtarları (flatten ile doğrulandı). Mekanizma korunuyor: `_bare_help_should_skip` (`main.py:204-226` — parent'lı komutta leaf ≥2 nitelikli yolda geçiyorsa bare atlanır; kendi description'ı bare anahtara işaret eden kanal-sil deseni ve tekil leaf istisnası korunur) + `_cmd_help_key_candidates(..., skip_bare)` (`main.py:228-244`), iki tüketici bağlı (`_localized_cmd_help` `main.py:257-262`, slash translator `main.py:800-802`). Yüzey: SURFACE-tr'de `form sil` doğru özeti basıyor (örn. satır 602); "Belirtilen metin kanalını kalıcı olarak siler" yalnız `kanal sil` sayfasında (satır 2602). Kısayol describe'ları `locale_str` (`Commands/forms.py:1432,1462,1475` — R4FIX1 kaydı). |
| F2-R4 leveling describe `locale_str` | **DUZELDI** | Dört describe da anahtara çekildi: `reward_add` (`Commands/leveling.py:935-938`, `param_level`/`param_role`), `reward_remove` (`:985`), `multiplier_add` (`:1040-1043`), `multiplier_remove` (`:1071`). SURFACE-en:2926 "`level`: Level at which the reward is granted"; TR sabit metin EN yüzeyde 0 isabet (P4-7R Tamamlandı ile teyitli). Not: leveling'de başka sabit TR describe'lar sürüyor (`:1141,1165,1190,1231`) — F2-R4 kapsamı dört komuttu, bu turda persona teması yok; backlog'a sweep adayı olarak yazıldı (§4). |
| F3-R4 metin demeti | **DUZELDI** (ürün) / **KISMEN** (yüzey) | (a) `setup.log.opt_role_desc` TR = "…Bir üye sunucudan ayrıldığında üyenin ayrılışı ve rolleri buraya yazılır" → SURFACE-tr:4894 (P2-2 Tamamlandı). (b) `cmd.log-set.help` tür listesi → SURFACE-tr:721,2994. (c) `cmd.rol-ekle.help`/`cmd.panel-ekle.help` karşılıklı ayrım → SURFACE-tr:890,887 (P2-5 yol aynısı kapandı; tek-komut sınırı B5). (d) `help.syntax_legend` yeni metin ("…bazı komutlarda köşeli parantezli alanlar da fiilen zorunludur…") → SURFACE-tr:1073,1086. (e) `economy.param_deposit_amount` "half (yarısı)" → P1 teyidi. (f) `economy.daily_success_body` ürün metni yeni ("**{amount} coin** kazandınız! Bir sonraki ödül için yarın tekrar uğrayın." `locales/tr.json:1974`, çağrı `Commands/economy.py:1071-1072`) **ama fixture eski metni basmaya devam ediyor** (`fixtures.py:283,356,429`) → E5-C1. |
| F4-R4 durum satırı | **DUZELDI** | `core/onboarding.py:343-344`: gecikme ölçülemezse durum da `tour.demo_status_unknown` ("⚪ Ölçülemiyor" `locales/tr.json:600`) basıyor; ölçülen yol aynen. SURFACE-tr:1059 / SURFACE-en:1059 ("⚪ Unmeasured"). P2-6 çevrimdışı varyasyonu Kısmi→Tamamlandı. Kalıntısı yalnız yönlendirme metni yokluğu (E5-B8/sev3). |
| F5-R4 hub adı | **DUZELDI** (ürün) / **KISMEN** (yüzey) | `Commands/administration/setup.py:749` hub kanalı `t("setup.voice.hub_channel_name", loc)` ile açıyor; EN "➕ Create Room" (`locales/en.json:1659`), TR değer eski sabitle birebir. Setup alt görünümü EN artık doğru (SURFACE-en:4922; P4-2 ön satırı kapandı). **Ama** `room-setup` detay fixture'ı EN/DE kopyalarında TR literali koruyor (`fixtures.py:407,480`) — ürün değil harness kopyası → E5-C5. |
| Harness v5 | **DUZELDI** (kapsamı) | (1) Hata dalı render: hierarchy embed'i gerçek ürün helper'larıyla üretiliyor (`snapshot.py:1303-1325`, `leveling._err` + `leveling.reward.above_bot_*`) → SURFACE-tr:5162 "**❌ Rol Botun Üstünde**". (2) `level reward_remove` kapanış fixture'ı üç dilde (`fixtures.py` "level reward_remove" ×3) → SURFACE-tr:2957. (3) Confirm bayrakları ürünle hizalı: `_flows` (`snapshot.py:871-881`: kick True, ban False, softban True, warn True, timeout False, untimeout None, purge True, unban None, nuke True) = ürün paneli `irreversible=(action != "ban")` (`Commands/administration/moderation.py:2269`), TimeoutModal `:2312` False, PurgeModal `:2344` True, nuke `:2540` True. P3 teyidi: warn onayı artık dürüstçe "geri alınamaz", ban onayı undo ile uyumlu. (4) Form fixture'ları: `form sil`/`form mesaj` kapanışları + kısayol kanonik paylaşımı → SURFACE-tr "**🗑️ Form Silindi**" ×2, "**✅ Form Mesajı Gönderildi**" ×2 (P5 B1-B3 teyitleri). Kalan render eksikleri yeni C bulguları (E5-C3/C4/C6) — harness v5'in kendi maddeleri değil, sonraki backlog. |

Özet: **DUZELDI 3 (F1, F2, F4) · DUZELDI-ürün/KISMEN-yüzey 2 (F3-daily fixture, F5-fixture kopyası) · Harness v5 kapsamı DUZELDI.** Hiçbiri BOSLUK değil; iki KISMEN'in yüzey kalıntısı C sınıfı fixture güncellemesi.

---

## 2) R1 → R5 SKOR ÖZETİ (persona raporlarından, taşınanlar işaretli)

| Persona | R1 | R2 | R3 | R4 | R5 (bu tur) |
|---|---|---|---|---|---|
| P1 Acemi Üye (7 ana görev, 14 puan) | 8/14 | 9/14 | 12/14 | 13/14 | **13/14 sabit** — başarısız yok; R4'te kısmi kalan 4 görev yine kısmi (kökler E5-C1/C2, E5-B1) |
| P2 Sunucu Sahibi (7 ana, 14 puan) | 7/14 | — | — | 10/14* | **12/14** (taşınan P2-3/4/6/7 ile; bu tur koşulan tekrarlar 4/6, yeni varyasyonlar 2/4). P2-2 bu tur Tamamlandı'ya çıktı; P2-1/P2-5 beş turdur Kısmi (gerekçe daraldı) |
| P3 Moderatör | kısmi ağırlıklı | — | tekrar 9/10 | koşulan 4/6 | **koşulan 5/8**; tekrar kümesi (P3-7 + Geri Al) 2/4 → 2/4 (gerekçe değişti: vaat kalktı, imkân yok); P3-7 dört turdur 1/2 |
| P4 English Admin | karışık-dil sızıntıları | — | tekrar 7/8 | tekrar 5/6 | **tekrar subset 3/4** (P4-7R Kısmi→Tamamlandı, P4-2 sabit Kısmi) + yeni varyasyonlar 4/4 |
| P5 Etkinlik Yöneticisi (7 ana) | %43 (6/14) | %43 | %93 (13/14) | %100 (14/14) | **%100 korundu**; R4'teki tek Kısmi varyasyon (reward_remove) kapandı, yeni varyasyon V1 kısmi (E5-C4), V2 tam |

*R4 P2 toplamı EVALUATION-R4'teki koşulan-kalem hesabıdır; turlar arası payda farkına raporlardaki tablolar esas alındı.

---

## 3) R5 BULGULARI

### A — gerçek kusur

| ID | Persona+Görev | Şiddet | Kanıt | Minimal fix | Dosyalar |
|---|---|---|---|---|---|
| E5-A1 | P2-7 varyasyonu (yeni): `f.log mod channel <state>` sayfasında kabul değerleri yok | **A sev-3** | Help sayfası yalnız imzayı basıyor: "Yetkili kanal oluşturma/silme şalterini aç/kapat." + `f.log mod channel <state>` (SURFACE-tr, `f.log mod channel` bölümü). Özet "aç/kapat" derken kabul tokenları yalnız `on`/`off`: `_toggle_log` reddediyor (`Commands/administration/settings.py:103-108`), aynı desen `Commands/administration/db_settings.py:136-141`. Kurtarma yolu var: hata metni `logsys.invalid_state` = "❌ Geçersiz durum! Lütfen `on` veya `off` kullanın." (`locales/tr.json:3344`) — yanlış deneme durumu değiştirmeden doğru değeri öğretiyor; panel yolu da var. O yüzden sev-2 değil sev-3. | Şalter yapraklarına ortak parametre açıklaması: özet/docstring'e "(on/off)" ekle ya da `logsys` altında tek parametre metni anahtarı ×3 dil + yaprakların `help` metinlerine işle. | `Commands/administration/settings.py`, `db_settings.py`, `locales/*.json` |
| E5-A2 | P2-4 varyasyonu (yeni): Karşılama'da "💾 Kaydet [disabled]" aktifleşme koşulu yazmıyor | **A sev-3** | Ürün deseni: `WelcomeSetupView` Kaydet başlangıçta `disabled=True` (`Commands/administration/setup.py:2410`), kanal/metni düzenleyince `disabled=False` (`:2443`); aynı desen tüm setup görünümlerinde (örn. `:556/:583`). Snapshot başlangıç hâlini basıyor; yüzey "ne zaman açılır"ı söylemiyor. Çekirdek akış çalışıyor (P2 metni yazıp "✅ Karşılama ayarı kaydedildi" onayını gördü), tereddüt tek anlık. | Görünüm gövdesine tek satır ipucu (örn. setup ortak metnine "değişiklik yapınca Kaydet açılır") — tek anahtar ×3 dil, tüm setup görünümlerine ortak. | `Commands/administration/setup.py`, `locales/*.json` |

**A sev-1 = 0 · A sev-2 = 0 · A sev-3 = 2.**

### B — persona yanılgısı / vaat edilmeyen özellik beklentisi (sev-3, backlog)

| ID | Persona+Görev | Kanıt (ürün gerçeği) | Not |
|---|---|---|---|
| E5-B1 | P1-5: pay onay adımı yüzeyde yok | Üründe onay adımı **yok**: `/pay`, atomik UPDATE ile doğrudan transfer + başarı embed'i basıyor (`Commands/economy.py:2488` pay, başarı `:2539` `pay_success_title`); yüzey de onay vaat etmiyor. E3-11 emsaliyle B/sev3 — ürün özelliği kararı (anında ödeme), kusur değil. İstenirse ayrı özellik kartı: pay öncesi onay view'ı. | Snapshot da doğru basıyor; açık ekran moderasyon iç akışlarına ait. |
| E5-B2 | P3-7: "bu hafta" tarih filtresi yok | `kayit liste` yalnız `user` + `limit` alıyor (`Commands/administration/moderation.py:1832-1850` describe'ları); tarih aralığı parametresi üründe hiç yok. Liste tarihleri basıyor, kullanıcı gözle ayıklıyor. E3-11 ile aynı sınıf. | Özellik kartı adayı (limit yerine/yanına gün parametresi). |
| E5-B3 | P3 notu: panelde geçmiş/kayıt butonu yok (3 turdur) | `ModPanelView` butonları: Kick/Ban/Softban/Mute/Unban/Purge/Nuke/Lock/Slowmode/Warn (`Commands/administration/moderation.py:2498-2568`) — geçmiş butonu yok, yüzeyde de vaat edilmiyor. Geçmişe komut yoluyla ulaşılıyor (`kayit liste`/`kayit uyarilar`); P3-2 bu tur o yolla Tamamlandı. | Özellik kartı adayı (panelden "Geçmiş" butonu → `kayit uyarilar` yönlendirmesi). |
| E5-B4 | P2-1 / P4-2: global "kurulum tamam" kapanışı yok | Ürün tasarımı sistem-başına kapanış basıyor ("✅ Hızlı/Özel kurulum tamamlandı!"); bütünün cevabı durum özeti (`SetupMenuView` durum satırları). Global ekran yüzeyde vaat edilmiyor. E2-16/E3-10 emsali B/sev3. Durum özetinin hep başlangıç hâlini göstermesi kısmı C (E5-C8). | Özellik kartı adayı (tümü kuruluysa menüye tek satır özet). |
| E5-B5 | P2-5: "sorumlu yap" tek seferde yok | F3-R4 iki yolu metinde ayırdı (`cmd.panel-ekle.help`/`cmd.rol-ekle.help`, SURFACE-tr:887,890); ama `rol-ekle` bildirimi tek komut üzerinden: parametre tekil "`komut_adi`: Yetki verilecek komutun adı". Toplu atama üründe yok, yüzey vaat etmiyor. E3-11 emsali. | Özellik kartı adayı (rol-ekle'ye "tümü"/grup değeri). |
| E5-B6 | P3-1 varyasyonu: warn'da Geri Al yok | Warn onayı artık doğruyu söylüyor: panel `irreversible=(action != "ban")` (`moderation.py:2269`) → warn'da "⚠️ Bu işlem **geri alınamaz**" basılıyor; snapshot bayrağı da ürünle aynı (Harness v5). Geri Al imkânı warn için üründe yok — dürüst metin + olmayan özellik = B/sev3. (Timeout tarafı C3.) | İstenirse warn undo (clearwarn yolu hazır: `moderation.py:1251-1272`). |
| E5-B7 | P5-B4 / P3-3 notu: `reward_add` sayfasında ön hiyerarşi uyarısı yok | Sayfa yalnız alanları anlatıyor (`leveling.py:935-938` describe'ları); hiyerarşi denetimi kayıt anında ve reddedilince metni veriliyor (`leveling.py:956-967` `above_bot_*`, snapshot §5'te basılıyor). Ön-uyarı vaat edilmiyor; hata-anı metni yeterli ve yönlendirici ("Daha alçak bir rol seç."). E3-11'de de B idi; hata dalı artık yüzeyde olduğu için sürtünme azaldı. | İsteğe bağlı: describe'a tek satır sınır notu (A3 işiyle birlikte yapılabilir). |
| E5-B8 | P2-6 varyasyonu: çevrimdışı durumunda yönlendirme yok | Durum satırı düzeldi (F4-R4); tur embed'i yalnız gecikme + durum basıyor (`core/onboarding.py:343-344`), "ne yapmalıyım" metni üründe yok ama "çevrimdışı" da vaat edilmiyor — durum dürüstçe "⚪ Ölçülemiyor" diyor. B/sev3. | İsteğe bağlı tek satır (özellikle P2'nin "kime söylemeliyim" sorusu). |
| E5-B9 | P3-3 notu: hierarchy hata ekranında ❓ Yardım kontrolü yok | Diğer §5 hataları `build_error_message` ile yardım view'ı taşırken bu dal ürünün `_err` embed'iyle basılıyor (`snapshot.py:1315-1321` gerçek ürün helper'ı; ürün de yalnız footer komutu basıyor). Yüzey ürünü sadık basıyor; eksik ürün tarafında bir view eksikliği değil, embed'in footer'ındaki `/level reward_add` yönlendirmesi. B/sev3 kozmetik. | — (backlog'da düşük) |

### C — snapshot artefaktı (harness backlog'u, sev-3)

| ID | Persona+Görev | Kanıt | Minimal fix (harness) |
|---|---|---|---|
| E5-C1 | P1 V-1 / NV-R4-1: daily "Yarın tekrar gelin!" ↔ "37 saniye" çelişkisi | İki taraf da fixture: (a) başarı fixture'ı eski metni koruyor (`fixtures.py:283` TR, `:356` EN, `:429` DE — "hesabınıza eklendi. Yarın tekrar gelin!"), ürün metni F3-R4'te değişti (`economy.py:1070-1072`, `locales/tr.json:1974`). (b) 37 saniye, cooldown örneğinin sabit `retry_after=37` değeri (`snapshot.py:1295-1302`); ürün daily cooldown'ı 86400 sn (`economy.py:1066`) ve kalan süreyi `_fmt_cd` ile basıyor. Çelişki üründe yok. | `fixtures.py` daily girdileri ürün metniyle güncelle (×3 dil); cooldown örneğine "örnek değer" etiketi ya da günlük ölçekli süre. |
| E5-C2 | P1 V-2/NV-R5-1, P3-3: örnek kart/bakiye hep alex, rol hep <@&4003> | Fixture sunucusu tek üyeye sabit: `uye = FakeMember(..., "alex", ...)` (`fixtures.py:167`), `rol_uye = FakeRole(4003, "Üye")` (`:147`); wallet (`:284`), rank (`:290`) ve reward_add (`:319`, <@&4003>) fixture'ları aynı örnekleri basıyor. Hierarchy hata dalı da aynı `rol_uye`'yu kullanıyor (`snapshot.py:1314`) — hata/başarı aynı ID çakışması buradan. Ürün parametrik: wallet başlığı seçilen üyenin adıyla (`economy.py:868-880` `kullanici.display_name`), rank/reward argümanla çalışıyor. | İkinci örnek üye/rol ekle (örn. hata dalında farklı rol ID); fixture'lara "örnek üye" etiketi. |
| E5-C3 | P3-1 varyasyonu: timeout onayındaki "Geri Al sunulacak" vaadi yüzeyde karşılıksız | Üründe timeout undo **var**: `_undo_timeout` + `ModUndoView(cmd_name="untimeout")` (`moderation.py:703-728`); onay bayrağı da doğru (timeout False, `snapshot.py:876`). Ama snapshot modpanel iç akışları yalnız **ban** undo ekranını render ediyor (`snapshot.py:897-925` undo bloğu) — timeout undo kapanışı basılmıyor. Vaat üründe karşılıklı, ekran harness'ta eksik. | `_modpanel_subviews` undo bloğuna timeout undo ekranını da ekle (ban deseniyle). |
| E5-C4 | P5 V1-R5: `suggest approve/consider/deny/send` kapanış fixture'ı yok | Ürün kapanışı var: `_update_status` başarı embed'i basıyor (`Commands/suggestions.py:547-561` `update_success_title/body`); approve yolu `:584-586`. Fixture tarafında yalnız `suggest` ve `suggest channel` var (`fixtures.py:295,318`); dördünün de RESULT_EXAMPLES anahtarı 0. `reward_remove` asimetrisinin aynısı. | Ürün metinleriyle 4 kapanış fixture'ı (×3 dil) + PRIORITY_FIXTURES'a ekle. |
| E5-C5 | P5-B5, P4-2 kalıntısı: `room-setup` detayında kapanış satırı yok + EN/DE hub literali TR | Detay fixture'ı iki yolu özetleyip bitiyor (`fixtures.py:334` TR), "✅ Özel kurulum tamamlandı!" yalnız setup alt görünümünde. Komut yolu üründe paneli açıyor (`Commands/private_voice.py:637-648` `_open_room_setup_panel`) — kapanış setup akışında. EN/DE kopyalarındaki `➕ Oda Oluştur` literali fixture kopyası (`fixtures.py:407,480`); ürün EN değeri "➕ Create Room" (`setup.py:749`, `locales/en.json:1659`). | Fixture'a setup kapanış satırı ekle; EN/DE hub literalini ürün metniyle değiştir. |
| E5-C6 | P1 NV-R5-2: `pazar`/econpanel panel-içi ürün listesi ekranı yok | Snapshot yalnız panel girişini render ediyor (`snapshot.py:1193-1201` econpanel callback); giveaway/modpanel'deki gibi iç-akış render'ı yok. Ürün giriş metni butonları ve akışı vaat ediyor ("seçim, adedi ve onay panelden yapılır"), iç ekranlar üründe var. | `_econpanel_subviews`: Satın Al → ürün listesi adımını render et (giveaway deseni). |
| E5-C7 | P1 NV-R5-1(b): `/wallet` slash satırında `[kullanici]` görünmüyor | Ürün slash parametresi var: `wallet_group` callback'i `kullanici` alıyor + describe'ı bağlı (`Commands/economy.py:861-868`); aynı sayfada prefix imzası `[kullanici]`'yi basıyor. Slash satırı üretimi (`snapshot.py:682-707` `_slash_usage` + `_slash_map`) grup callback parametresini düşürüyor. | `_slash_map` eşlemesinde grup callback parametrelerini de al (ya da fallback: prefix imzasından parametre listesi). |
| E5-C8 | P2-1 / P4-2 kalıntısı: setup durum özeti hep başlangıç hâli | Snapshot setup alt görünümlerini başlangıç durumundaki sahte guild ile render ediyor; ürün durum özeti kayıt sonrası flip'liyor (`SetupMenuView` sistem-durum satırları, E3-10 kaydı). Global kapanış eksikliği B4, özetin donukluğu C. | Alt görünüm render'larında durum özetine "kayıt sonrası" ikinci hâl ya da dipnot. |

---

## 4) KAPANIŞ KARARI + BACKLOG

**Karar: DÖNGÜ KAPANDI.** Sayısal gerekçe: **A sev-1 = 0, A sev-2 = 0**
(kriter tuttu). R4'ün iki sev-2'si (E4-1, E4-2) regresyonda DUZELDI olarak
doğrulandı; R5 bulgularının hiçbiri ürün tarafında sev-1/sev-2 üretmedi —
Kısmi puanların tamamı sev-3 B/C köklerine ya da daralmış A sev-3'lere
dayanıyor. FIXLIST-R5 çıkarılmadı; aşağıdaki backlog ship'i bloklamaz,
sıralı ileride ele alınabilir.

### Backlog (sev-3, dosya-gruplu)

**Ürün (A)**
1. `Commands/administration/settings.py` + `db_settings.py` + `locales/*.json` — E5-A1: şalter yapraklarına `on/off` kabul değeri notu.
2. `Commands/administration/setup.py` + `locales/*.json` — E5-A2: Kaydet [disabled] ipucu satırı (ortak setup metni). Aynı kartta istenirse E5-B7 reward_add describe'ına tek satır hiyerarşi notu (`Commands/leveling.py`) ve E5-B8 çevrimdışı yönlendirme satırı (`core/onboarding.py`) küçük metinler olarak eklenebilir.

**Harness (C)**
3. `docs/night-shift/ux-sim/fixtures.py` — E5-C1 daily metinleri güncelle; E5-C2 ikinci örnek üye/rol; E5-C4 suggest 4 kapanışı; E5-C5 room-setup kapanışı + EN/DE hub literali.
4. `docs/night-shift/ux-sim/snapshot.py` — E5-C3 timeout undo render; E5-C6 econpanel iç akışı; E5-C7 wallet slash parametresi; E5-C8 durum özeti "sonrası" hâli etiketi.

**Özellik adayları (B — ürün kararı gerekir, kusur değil)**
5. E5-B1 pay onay view'ı · E5-B2 `kayit liste` gün filtresi · E5-B3 modpanel Geçmiş butonu · E5-B4 setup global kapanışı · E5-B5 `rol-ekle` toplu yetki · E5-B6 warn Geri Al (undo yolu hazır).

### Kapsam dışı gözlem

F2-R4'ün dört describe'ı kapandı ama leveling'de başka sabit Türkçe
describe'lar duruyor (`Commands/leveling.py:1141,1165,1190,1231,1310,1417,1442`).
Bu tur hiçbir persona bu sayfalara takılmadı; kapanış kararını etkilemez,
ileride EN yüzey sweep'ine adaydır.

---

*R5 persona raporları kaynak kodla doğrulandı; ürün kodu/test/snapshot
değiştirilmedi. Ship kapısı (merge zaten local main'de; push+deploy) kullanıcı
onayına sunulur — döngü kapanış şartı sağlandığı için yeni tur açılmaz.*
