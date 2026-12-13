# UX-EVAL-R4 — Tur 4 doğrulama + erken-bitiş/kapanış kararı + FIXLIST-R4

Görev: 5 persona R4 raporunu (`persona-p1..p5-report-r4.md`) ve R3 fix turunu
(F1-R3..F4-R3 + Harness v4) kaynak kodla doğrulamak; **ürün kodu değiştirilmedi**
(bu dosya + WALKTHROUGH satırı dışında dokunma yok). Önce `git merge main`
yapıldı (STATE.md çakışması iki taraf korunarak çözüldü).

Sınıflar: **A** = gerçek kusur · **B** = persona yanılgısı (yüzey doğru/dürüst) ·
**C** = snapshot artefaktı (harness fixture/render eksikliği; ürün kusuru değil).
Şiddet: **1** bloklar · **2** sürttürür/yanıltır (iş tamamlanamaz ya da yanlış
anlaşılır) · **3** kozmetik.

## ERKEN BİTİŞ KARARI (önce sonuç)

**Kriter karşılanmadı — erken bitiş YOK.** A-sınıfı: **sev-1 = 0, sev-2 = 2**
(E4-1 `form sil` yanlış özeti — bare `cmd.sil.help` çakışması sürüyor;
E4-2 leveling `reward_add` vb. parametre açıklamalarının EN yüzeyde Türkçe
basması). Kriter "sev-1 = 0 VE sev-2 = 0" olduğundan döngü kapanmaz;
FIXLIST-R4'ün F1/F2 sev-2 kartları koşulup snapshot v5 ile yalnız etkilenen
görevlerin kısa tekrar koşusu önerilir.

R3 fix'leri büyük ölçüde gerçek: F1-R3 imza ve F4-R3 demet ürün kodunda
**DUZELDI**, F3-R3 rol hiyerarşisi ürün tarafında **DUZELDI** (yüzeyde görünmemesi
C — E4-19), F2-R3 bare-fallback örnekleri kesildi ama **mekanizma duruyor** →
**KISMEN** (E4-1 kanıtı). Harness v4 ilk-token fallback'i kaldırdı ve el-fixture'lar
doğru komuta ait; ancak modpanel onay bayraklarını ürünle ters basıyor (E4-21/C).

## SAYISAL ÖZET

- SURFACE-tr'de tam imza örnekleri: `f.log mod channel <state>` = 1,
  `f.giveaway end <message_id>` = 1, `f.market buy [esya]` = 1;
  kırpık `f.channel` imzası = 0 (F1-R3 teyidi).
- F2-R3 anahtarları üç dilde mevcut: `cmd.rage-set.help`,
  `cmd.leaderboard-xp.help`, `cmd.leaderboard-voice.help`,
  `cmd.wallet-profile.help` (tr/en/de birebir karşılıklarıyla).
- `form sil` hâlâ yanlış özeti basıyor: SURFACE-tr:2056
  "Belirtilen metin kanalını kalıcı olarak siler" (= bare `cmd.sil.help`).
- R4 puanları: P1 13/14 (R1 8, R2 9, R3 12) · P2 koşulan 5 kalemde 6/10
  (P2-1/P2-2/P2-5 dört turdur kısmi; taşınanlarla başarısız yok) ·
  P3 koşulan 3 işte 4/6 (tekrar kümesi R3 9/10; P3-7 yine 1/2) ·
  P4 tekrar kümesi 5/6 (R3 ile aynı, gerekçe daraldı) · P5 ana görevler
  14/14 %100 (R1/R2 %43, R3 %93).

---

## 1) R3 FIX REGRESYONU (F1-R3..F4-R3 + HARNESS V4)

| Madde | Durum | Kanıt (dosya:satır) |
|---|---|---|
| F1-R3 imza | **DUZELDI** | `main.py:374-380` `MyHelp.__init__` artık `show_parameter_descriptions=False` veriyor (gerekçe yorumu `:374-378`); böylece `HelpCommand.get_command_signature` tam parent zinciri + parametreleri basıyor. Snapshot gerçek `MyHelp` sınıfını sürüyor (`snapshot.py:513`), yani düzeltme yalnız kâğıt üstünde değil render yolunda da işliyor. SURFACE-tr: `f.log mod channel <state>` tam yol (1), `f.giveaway end <message_id>` (1), `f.market buy [esya]` (1); kesik `f.channel`/`f.set` imzası 0. P2/P3/P4/P5 dördü de alıntıyla teyit etti. |
| F2-R3 bare-fallback | **KISMEN** | Örnekler düzeldi: `cmd.rage-set.help` = "Bir üyenin rage puanını belirtilen değere ayarlar." (3 dil), `cmd.leaderboard-xp.help`/`cmd.leaderboard-voice.help` Türkçe alt özetler (P5-7 teyidi), `cmd.wallet-profile.help` mevcut — üçü de tr/en/de'de. **Ama mekanizma aynı:** aday üretimi parent varken de bare'i dener (`main.py:150-154`: grandparent → parent'lı → bare); koruma yalnız "parent'lı anahtar var mı"ya bağlı. `form sil`'de parent'lı anahtar (`cmd.form-sil.help`/`cmd.form.sil.help`) olmadığı için bare `cmd.sil.help` (metin kanalı silme) basılıyor → E4-1/sev2. Yani F2-R3 üç komutu kurtardı, sınıfı kurtarmadı. |
| F3-R3 rol hiyerarşisi | **DUZELDI** (ürün; yüzey C) | Denetim helper'ı `_role_above_bot` (`Commands/leveling.py:116-129`). İki kayıt yolu da denetliyor: komut yolu `leveling.py:956-967` (kaydetmeden `leveling.reward.above_bot_title/body` hata embed'i + `log.warning` izi), modal yolu `leveling.py:1708-1717` (`leveling.modal.reward_role_above_bot_msg`). Grant anında sessiz hata kalktı: `add_roles` başarısızsa `log.warning` (`:758-762`) **ve** kullanıcıya görünür bildirim (`:763-773`, `leveling.reward.grant_failed_msg`). Buna rağmen SURFACE'de "hiyerarşi" 0 isabet — snapshot hata dalını render etmiyor → E4-19/C. |
| F4-R3 küçük demet | **DUZELDI** | (a) `hedef_roller` örneği: `forms.create.param_hedef_roller` = "…rol ID'leri (virgülle ayrılmış, en fazla 5; ör. 123456789012345678)" (3 dil). (b) Davet etiketi: `setup.log.opt_invite_desc` = "…Üyelerin katılımı (davetli veya davetsiz) buraya yazılır" (F2-R2'nin davet yarısı kapandı; rol yarısı E4-6'da kısmen sürüyor). (c) `cmd.setup.help` TR = "Sunucu kurulum ve yönetim panelini açar."; `cmd.sync-roles.help` TR = "Kullanıcı rollerini veritabanıyla senkronize eder." (ASCII sürtünmesi gitti, P2-1 teyidi). (d) Modpanel aksiyon etiketi: `mod.action_label_warn` = "Uyarı" (+kick/ban/softban kardeşleri); `_mod_action_label` (`Commands/administration/moderation.py:2234-2237`) başlıkta kullanıyor (`:2254`) — panel formu artık "**Uyarı - alex**" (P3 teyidi). (e) Syntax legend: `help.syntax_legend` üç dilde + detay sayfası basıyor (`main.py:561`); metin zaten yumuşatılmış ("açılabilir ya da kullanım gösterilir") — kalıntısı E4-9/sev3. |
| Harness v4 | **KISMEN** | İlk-token fallback kalktı: `result_example` yalnız TAM nitelikli adı eşler, çok-kelimeli ad fixture'sızsa `[]` döner (`fixtures.py:580-600`). El-fixture'lar doğru komuta ait: `fixtures.py:321` `form olustur` kapanışı, `:322` `wallet deposit`, `:323` `market buy`, `:325` `room-setup` (P1 NV-1/NV-2, P5 P5-3 teyitleri). Panel içleri render ediliyor: `_modpanel_subviews` üye seçimi + modallar + akış-akış onaylar + undo ekranı (`snapshot.py:785-922`), giveaway panel içleri (`snapshot.py:1059+`). **Yeni kusur:** `_flows` listesindeki `irreversible` bayrakları ürünle ters (`snapshot.py:858-868` vs `moderation.py:2269,332,424`) → E4-21/C. Ayrıca hierarchy hata dalı ve bazı alt-komut fixture'ları hâlâ yok (E4-19/20/22). |

Özet: **DUZELDI 3 (F1, F3-ürün, F4) · KISMEN 2 (F2, Harness v4).** F2-R2'nin rol
tarafı da kısmen sürüyor (E4-6).

---

## 2) R4 BULGULARI

### A — gerçek kusur, sev-2 (erken-bitişi engelleyenler)

| ID | Persona+Görev | Kanıt | Minimal fix | Dosyalar |
|---|---|---|---|---|
| E4-1 | P5 kalan-2: `form sil` sayfası "metin kanalını kalıcı olarak siler" diyor | **A sev-2.** Kök neden F2-R3 ile aynı bare-fallback, yeni komutta tekrar: `form sil` (`Commands/forms.py:1294-1296`) için parent'lı anahtar yok (`cmd.form-sil.help`/`cmd.form.sil.help` üç dilde de tanımsız); aday üretimi bare'e düşüyor (`main.py:150-154`) ve bare `cmd.sil.help` = "Belirtilen metin kanalını kalıcı olarak siler" (tr) — bu, metin kanalı silme komutunun anahtarı. SURFACE-tr:2054-2056 aynen basıyor. Kullanıcı formunu silmekten vazgeçebilir ya da yanlış komuta yönelebilir (E3-2 `rage set` ile aynı sınıf/şiddet). Aynı sayfada örnek sonuç da yok (fixture eksik tarafı C). | `cmd.form-sil.help` ×3 dil ekle ("Bir formu ve sorularını veritabanından siler"); savunma olarak aday üretiminde parent varken bare'i yalnız anahtar başka bir üst-düzey komutta tanımlıysa atlama kuralını değerlendir. | `locales/*.json`, gerekirse `main.py:140-154` |
| E4-2 | P4-7R: EN yüzeyde `level reward_add` parametre açıklamaları Türkçe | **A sev-2.** Kök neden: `@app_commands.describe(level="Ödülün verileceği seviye", role="Seviyede verilecek rol")` sabit Türkçe string (`Commands/leveling.py:935`) — `locale_str` anahtarı değil. Aynı desen kardeşlerde de var: `reward_remove` (`:982`), çarpan komutları (`:1037`, `:1065`). EN sayfada sonuç örneği EN ("Role Reward Set") ama doldurulması gereken iki alan yalnız TR anlatılıyor (SURFACE-en:2918-2919). EN-only admin 0-bilgiyle alanı dolduramıyor. | Dört describe'ı `locale_str` anahtarlarına çek + anahtarları 3 dile ekle (örn. `leveling.reward.param_level/param_role`). | `Commands/leveling.py`, `locales/*.json` |

### A — gerçek kusur, sev-3

| ID | Persona+Görev | Kanıt | Minimal fix | Dosyalar |
|---|---|---|---|---|
| E4-3 | P5 kalan-3/6: `f.form_create` kısayol sayfası jenerik+EN; `form mesaj` özeti EN | **A sev-3.** İki ayrı eksik: (a) `form mesaj` için parent'lı anahtar yok (`cmd.form-mesaj.help` tanımsız) ve bare karşılığı da yok → özet EN docstring'e düşüyor (`Commands/forms.py:1351-1352` "Posts the form trigger message…"), SURFACE-tr:2015 aynen. (b) Kısayollar (`form_create`/`form_delete`/`form_send_message`, `forms.py:1428-1475`) açıklamaları sabit EN + parent'sız oldukları için `cmd.*.help` anahtarları da yok; detay fixture'ları jenerik cog şablonu (`fixtures.py:488` "form çalıştırıldı; sonuç gösterildi", SURFACE-tr:2077/2091/2105). Ana sayfa (`form olustur`) düzeldi; aynı komutun kısayol sayısı EN+jen
...[truncated 12128 chars]